"""What the delivery validator refuses, and why each refusal exists.

Every test here is a rule somebody could otherwise satisfy by leaving something out. The
totality checks are the heart of it — a record answers every criterion its task states and every
specification node its task implements — because an omission is invisible in the record that
omits it and reads as work that went fine. The rest holds the seams: a record answers a task
that exists, a proof stands beside an implementation, nothing is delivered before what it builds
on, and no pin outlives the plan it read.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pytest
import yaml

import deliver
from conftest import STANDARD, derive_plan, task_pin_of

REPO = Path(__file__).resolve().parent.parent


def problems_of(delivery: Path, work: Path, target: Path, root: Path,
                derived: bool = False, reviewing: set[str] | None = None) -> list[str]:
    """Everything the validator would report over this delivery, in one list. The plan is
    derived first, as a planning run leaves it, unless the test already derived it — `derived`
    — and moved something since. Every review the delivery holds is validated as the review
    being written, as `--review` names it, unless `reviewing` names which — the empty set is
    the delivery read with every review as history."""
    validator = deliver.contract()
    names = deliver.pass_names()
    if not derived:
        derive_plan(work, root)
    plan_nodes, plan_problems = deliver.load_plan(work, root)
    assert plan_problems == [], f"the fixture plan does not hold together: {plan_problems}"
    nodes, found = deliver.collect(delivery, validator, names)
    if reviewing is None:
        reviewing = {nid for nid, node in nodes.items() if node["kind"] == "review"}
    return found + deliver.cross_problems(nodes, plan_nodes, work, names, delivery, target,
                                          reviewing=reviewing)


def said(problems: list[str], fragment: str) -> None:
    assert any(fragment in p for p in problems), \
        f"nothing reported {fragment!r}; what was reported was {problems}"


# ------------------------------------------------------------------- the sound case


def test_the_sound_delivery_holds_together(delivery, work, root, target, sound_delivery):
    assert problems_of(delivery, work, target, root) == []


def test_it_derives_the_index_it_promises(delivery, work, root, sound_delivery):
    validator = deliver.contract()
    names = deliver.pass_names()
    nodes, _ = deliver.collect(delivery, validator, names)
    graph = deliver.derive(nodes, names)
    assert graph["contract_version"] == "siegard-delivery/2"
    assert [n["id"] for n in graph["nodes"]] == ["implementation/checkout/record-order",
                                                 "proof/checkout/record-order"]
    kinds = {(e["from"], e["kind"], e["to"]) for e in graph["edges"]}
    assert ("implementation/checkout/record-order", "implements",
            "task/checkout/record-order") in kinds, "the path is what names the task answered"
    assert ("implementation/checkout/record-order", "encodes",
            "domain/sales/order") in kinds, "a fact in the source traces to the specification node"
    assert ("proof/checkout/record-order", "proves",
            "implementation/checkout/record-order") in kinds


def test_the_derivation_is_byte_stable(delivery, work, root, sound_delivery):
    validator = deliver.contract()
    names = deliver.pass_names()
    nodes, _ = deliver.collect(delivery, validator, names)
    once = json.dumps(deliver.derive(nodes, names), indent=2, ensure_ascii=False)
    twice = json.dumps(deliver.derive(nodes, names), indent=2, ensure_ascii=False)
    assert once == twice, "identical input must be byte-identical output, or --check is noise"


def test_the_index_satisfies_its_own_contract(repo, delivery, work, root, sound_delivery):
    from jsonschema import Draft202012Validator
    validator = deliver.contract()
    names = deliver.pass_names()
    nodes, _ = deliver.collect(delivery, validator, names)
    schema = json.loads((repo / "src/claude/schemas/delivery.json").read_text(encoding="utf-8"))
    broken = [e.message for e in Draft202012Validator(schema).iter_errors(
        deliver.derive(nodes, names))]
    assert broken == [], f"the derived delivery does not satisfy its contract: {broken}"


# --------------------------------------------------------------- the files as files


def test_a_path_that_computes_to_no_identifier_is_refused(delivery, work, root, target, sound_delivery):
    (delivery / "notes.md").write_text("---\ntitle: x\n---\n", encoding="utf-8")
    said(problems_of(delivery, work, target, root), "the path is the identity and this one computes to none")


def test_run_holds_material_and_is_never_a_node(delivery, work, root, target, sound_delivery):
    (delivery / "run" / "first").mkdir(parents=True)
    (delivery / "run" / "first" / "notes.md").write_text("not a node\n", encoding="utf-8")
    assert problems_of(delivery, work, target, root) == [], \
        "run/ holds what the commands printed; validating it as a node would refuse a log"


def test_the_orchestration_log_is_a_marker_and_never_a_node(delivery, work, root, target,
                                                             sound_delivery):
    """/deliver-scope appends its run to orchestration.md at the delivery root and promises the
    validator keeps it the way plan.py keeps closure.md. A marker the validator refused would be
    dropped by the first run that met the refusal, and the run's own decisions with it."""
    (delivery / deliver.ORCHESTRATION_FILE).write_text(
        "plan-work checkout: commit abc1234 — planned.\n", encoding="utf-8")
    assert problems_of(delivery, work, target, root) == []
    (delivery / "implementation" / deliver.ORCHESTRATION_FILE).write_text("stray\n",
                                                                         encoding="utf-8")
    said(problems_of(delivery, work, target, root),
         f"implementation/{deliver.ORCHESTRATION_FILE}: not implementation/")


def test_the_body_carries_exactly_two_headings(delivery, work, root, target, sound_delivery,
                                               write_delivery):
    path = delivery / "proof/checkout/record-order.md"
    path.write_text(path.read_text(encoding="utf-8").replace("## Notes", "## Findings"),
                    encoding="utf-8")
    said(problems_of(delivery, work, target, root), "body headings are")


def test_a_status_field_does_not_exist(delivery, work, root, target, sound_delivery, write_delivery):
    front = {"title": "Proof", "summary": "What proves it.", "status": "done",
             "tests": [{"file": "t.spec.ts", "name": "n", "proves": "p", "fails_when": "f"}]}
    write_delivery("proof/checkout/record-order", front)
    said(problems_of(delivery, work, target, root),
         "Additional properties are not allowed ('status' was unexpected)")


# ------------------------------------------------------------------ against the plan


def test_a_record_for_a_task_the_plan_does_not_hold(delivery, work, root, target, sound_delivery,
                                                    write_delivery):
    write_delivery("implementation/checkout/ship-order", {
        "title": "Ship", "summary": "Ship it.", "task": "sha256:" + "0" * 64,
        "files": [{"path": "src/ship.ts", "effect": "ships"}],
        "criteria": [{"criterion": "c", "met": True, "how": "h"}],
        "nodes": [{"node": "domain/sales/order", "how": "read only"}],
    })
    said(problems_of(delivery, work, target, root), "which the plan does not hold as a task")


def test_a_criterion_the_record_leaves_unanswered(delivery, work, root, target, sound_delivery,
                                                  write_plan):
    task = work / "task/checkout/record-order.md"
    task.write_text(task.read_text(encoding="utf-8").replace(
        "- Submitting a valid order returns its order_number.",
        "- Submitting a valid order returns its order_number.\n"
        "- A non-positive total is refused."), encoding="utf-8")
    said(problems_of(delivery, work, target, root), "cannot be read as complete")


def test_a_criterion_the_task_does_not_state(delivery, work, root, target, sound_delivery,
                                            write_delivery):
    front = json_front(delivery, "implementation/checkout/record-order")
    front["criteria"].append({"criterion": "Something nobody wrote.", "met": True, "how": "h"})
    write_delivery("implementation/checkout/record-order", front)
    said(problems_of(delivery, work, target, root), "which the task does not state")


def test_an_implemented_node_the_record_passes_over(delivery, work, root, target, sound_delivery,
                                                     write_delivery):
    front = json_front(delivery, "implementation/checkout/record-order")
    front["nodes"] = []
    write_delivery("implementation/checkout/record-order", front)
    problems = problems_of(delivery, work, target, root)
    said(problems, "the specification going unanswered in code")
    # The corrective act, not only the cost: two repairs are legitimate here and they live in
    # different roots, so a message naming neither leaves the reader to guess which.
    said(problems, "answer it in `nodes`, or update the task's `implements` through /plan-work")


def test_a_node_the_task_never_implemented(delivery, work, root, target, sound_delivery, write_delivery):
    front = json_front(delivery, "implementation/checkout/record-order")
    front["nodes"].append({"node": "domain/sales/invoice", "how": "read only"})
    write_delivery("implementation/checkout/record-order", front)
    said(problems_of(delivery, work, target, root), "which the task does not implement")


def test_nothing_is_delivered_before_what_it_builds_on(delivery, work, root, target, sound_delivery,
                                                       write_delivery):
    """bill-order builds on record-order. Remove record-order's record and the dependency is
    what has to be delivered first — with no status field to ask, the records are how that is
    known."""
    (delivery / "implementation/checkout/record-order.md").unlink()
    (delivery / "proof/checkout/record-order.md").unlink()
    write_delivery("implementation/checkout/bill-order", {
        "title": "Bill", "summary": "Raise the bill.",
        "task": task_pin_of(work, "task/checkout/bill-order"),
        "files": [{"path": "src/bill.ts", "effect": "bills"}],
        "criteria": [{"criterion": "Recording an order twice produces one invoice.",
                      "met": True, "how": "idempotent on order_number"}],
        "nodes": [{"node": "domain/sales/invoice", "how": "the invoice shape"}],
    })
    found = problems_of(delivery, work, target, root)
    said(found, "the dependency is what has to be delivered first")


def test_a_pin_that_outlived_its_task(delivery, work, root, target, sound_delivery, write_plan):
    """The record answers one task, so only that task moving disturbs it."""
    task = work / "task/checkout/record-order.md"
    task.write_text(task.read_text(encoding="utf-8").replace(
        "summary: Persist a placed order.", "summary: Persist a placed order, once."),
        encoding="utf-8")
    said(problems_of(delivery, work, target, root), "as it stands")


def test_another_task_moving_leaves_a_record_alone(delivery, work, root, target, sound_delivery,
                                                   write_plan):
    """Pinning the plan's index made every record in the root stale the moment any unrelated task
    was added, and no entry point owns re-pinning records it was forbidden to read."""
    write_plan("epic/shipping", {"title": "Shipping", "summary": "Later.",
                                 "covers": ["domain/sales/order"]})
    write_plan("task/shipping/ship-order", {
        "title": "Ship order", "summary": "Ship it.",
        "objective": "A recorded order ships once.",
        "criteria": ["A recorded order ships once."],
        "implements": ["domain/sales/order"],
    })
    assert problems_of(delivery, work, target, root) == []


# ----------------------------------------------------------------- the anchor


def move(write, nid: str) -> None:
    """Rewrite one fixture specification node's text, leaving the specification sound."""
    if nid == "domain/sales/order":
        write(nid, {"type": "aggregate-root", "attributes": [
            {"name": "order_number", "type": "string", "required": True},
            {"name": "total", "type": "decimal", "required": True},
            {"name": "placed_by", "type": "string", "required": False}]})
    else:
        write(nid, {"type": "value-object", "attributes": [
            {"name": "amount", "type": "decimal", "required": True},
            {"name": "currency", "type": "string", "required": False}]})


def test_a_task_whose_node_moved_waits_on_a_re_bind(delivery, work, root, target,
                                                    sound_delivery, write):
    derive_plan(work, root)
    move(write, "domain/sales/invoice")
    nodes, _ = deliver.collect(delivery, deliver.contract(), deliver.pass_names())
    plan_nodes, plan_problems = deliver.load_plan(work, root)
    assert plan_problems == []
    report = deliver.outstanding_report(nodes, plan_nodes, target)
    assert ("task/checkout/bill-order: no record; waits on a re-bind: domain/sales/invoice moved "
            "since the plan was derived (/plan-work over this slug)") in report, report
    assert "deliverable now: none" in report, \
        "a task whose node moved after the binder read it is not deliverable now"


def test_a_record_over_a_task_whose_node_moved_is_refused(delivery, work, root, target,
                                                          sound_delivery, write):
    derive_plan(work, root)
    move(write, "domain/sales/order")
    found = problems_of(delivery, work, target, root, derived=True)
    said(found, "implementation/checkout/record-order: answers task/checkout/record-order, which "
                "implements domain/sales/order, whose text moved since the plan was derived")
    assert all("bill-order" not in p for p in found), found


def test_a_stale_index_cannot_be_delivered_against(delivery, work, root, target, sound_delivery):
    _, never = deliver.load_plan(work, root)
    assert any("STALE" in p and "never been derived" in p for p in never), never

    index = derive_plan(work, root)
    graph = json.loads(index.read_text(encoding="utf-8"))
    for edge in graph["edges"]:
        edge.pop("digest", None)
    index.write_text(json.dumps(graph, indent=2) + "\n", encoding="utf-8")
    _, bare = deliver.load_plan(work, root)
    assert any("predates the anchor" in p for p in bare), bare

    graph["edges"] = graph["edges"][1:]
    index.write_text(json.dumps(graph, indent=2) + "\n", encoding="utf-8")
    _, short = deliver.load_plan(work, root)
    assert any("STALE" in p and "not what the plan nodes derive to" in p for p in short), short


def test_a_closed_plan_delivery_ignores_the_anchors(delivery, work, root, target,
                                                    sound_delivery, write):
    derive_plan(work, root)
    move(write, "domain/sales/order")
    (work / "closure.md").write_text("Closed.\n", encoding="utf-8")
    plan_nodes, plan_problems = deliver.load_plan(work, None)
    assert plan_problems == []
    assert all("moved" not in node for node in plan_nodes.values())
    (work / "plan.json").unlink()
    assert deliver.load_plan(work, None)[1] == [], "a closed plan's index is never read"
    nodes, found = deliver.collect(delivery, deliver.contract(), deliver.pass_names())
    assert found + deliver.cross_problems(nodes, plan_nodes, work, deliver.pass_names(),
                                          delivery, target, closed=True) == []


def test_a_proof_without_an_implementation(delivery, work, root, target, sound_delivery):
    (delivery / "implementation/checkout/record-order.md").unlink()
    said(problems_of(delivery, work, target, root), "what a proof holds up has to exist first")


def rewrite_proof(delivery: Path, write_delivery, **test_fields) -> None:
    """The sound proof again, with its one test carrying whatever the caller adds."""
    import hashlib
    written = delivery / "implementation/checkout/record-order.md"
    write_delivery("proof/checkout/record-order", {
        "title": "Proof for recording a placed order",
        "summary": "What proves the recorded order.",
        "implementation": "sha256:" + hashlib.sha256(written.read_bytes()).hexdigest(),
        "tests": [{"file": "tests/place.spec.ts",
                   "name": "returns the order_number for a valid submission",
                   "proves": "Submitting a valid order returns its order_number.",
                   "fails_when": "place() answers with anything but the stored order_number",
                   **test_fields}],
    })


def test_a_proof_may_name_a_helper_it_changed_in_files(delivery, work, root, target,
                                                      sound_delivery, write_delivery):
    """SPEC-004 R16: a path the proof changed that holds no test its `tests` names is named in
    its `files`, so the review handed the records' file set reads it."""
    import hashlib
    written = delivery / "implementation/checkout/record-order.md"
    write_delivery("proof/checkout/record-order", {
        "title": "Proof for recording a placed order",
        "summary": "What proves the recorded order.",
        "implementation": "sha256:" + hashlib.sha256(written.read_bytes()).hexdigest(),
        "tests": [{"file": "tests/place.spec.ts",
                   "name": "returns the order_number for a valid submission",
                   "proves": "Submitting a valid order returns its order_number.",
                   "fails_when": "place() answers with anything but the stored order_number"}],
        "files": [{"path": "tests/order.test-support.ts",
                   "effect": "builds the valid submission every test of the order places"}],
    })
    assert problems_of(delivery, work, target, root) == []


def test_a_test_may_demonstrate_a_node_its_task_implements(delivery, work, root, target,
                                                           sound_delivery, write_delivery):
    """The claim a review certifies: this test would fail if the node's fact stopped holding."""
    rewrite_proof(delivery, write_delivery, demonstrates="domain/sales/order")
    assert problems_of(delivery, work, target, root) == []


def test_a_test_may_not_demonstrate_a_node_its_task_does_not_implement(delivery, work, root,
                                                                       target, sound_delivery,
                                                                       write_delivery):
    """A proof answers its own task, and a review would certify this claim into a binding the
    trace decides by running that test — so a node the plan never gave the task is ground the
    proof cannot claim."""
    rewrite_proof(delivery, write_delivery, demonstrates="rules/sales/invoice-immutable")
    said(problems_of(delivery, work, target, root), "which this task does not implement")


def test_a_demonstrates_must_be_a_node_identity(delivery, work, root, target, sound_delivery,
                                                write_delivery):
    rewrite_proof(delivery, write_delivery, demonstrates="not a node identity")
    said(problems_of(delivery, work, target, root), "demonstrates")


def test_a_proof_carrying_no_demonstrates_is_the_ordinary_case(delivery, work, root, target,
                                                               sound_delivery):
    """A proof with no `demonstrates` validates: a task may implement only nodes no finite test
    decides, and the claim is the author's to make, never the validator's to demand."""
    assert problems_of(delivery, work, target, root) == []


# ------------------------------------------------------------------------ the review


def review_front(work: Path, root: Path, **overrides) -> dict:
    front = {
        "title": "Checkout, first review",
        "summary": "What the passes found.",
        "reviewed": ["src/orders/place.ts", "tests/place.spec.ts"],
        "tasks": ["task/checkout/record-order"],
        "passes": [
            {"pass": "coverage"},
            {"pass": "conformance"},
            {"pass": "standard", "missing": "this project has authored no standard"},
            {"pass": "failures", "missing": "no run was captured"},
        ],
        "coverage": [{"criterion": "Submitting a valid order returns its order_number.",
                      "state": "covered",
                      "tests": [{"file": "tests/place.spec.ts",
                                 "name": "returns the order_number for a valid submission"}]}],
        "unpaired": [],
    }
    front.update(overrides)
    return front


def set_pass(front: dict, name: str, **fields) -> None:
    """Rewrite one pass entry, found by its name. Never by index: a pass inserted before it would
    silently rewrite the wrong entry, and the test would keep passing while asserting something
    else."""
    for entry in front["passes"]:
        if entry["pass"] == name:
            entry.clear()
            entry["pass"] = name
            entry.update(fields)
            return
    raise AssertionError(f"the fixture holds no {name} pass entry")


def test_a_review_that_answers_for_every_pass_holds(delivery, work, root, target, sound_delivery,
                                                    write_delivery):
    write_delivery("review/first", review_front(work, root))
    assert problems_of(delivery, work, target, root) == []


def test_a_pass_left_unanswered_is_refused(delivery, work, root, target, sound_delivery,
                                           write_delivery):
    front = review_front(work, root)
    front["passes"] = front["passes"][:2]
    write_delivery("review/first", front)
    said(problems_of(delivery, work, target, root), "passes names no entry for `failures`")


def test_a_finding_cannot_claim_a_pass_that_did_not_run(delivery, work, root, target, sound_delivery,
                                                        write_delivery):
    front = review_front(work, root)
    front["findings"] = [{"pass": "failures", "file": "src/orders/place.ts",
                          "where": "line 3", "cause": "code",
                          "evidence": "expected the stated refusal, got a generic error",
                          "cost": "the refusal is unproven"}]
    write_delivery("review/first", front)
    said(problems_of(delivery, work, target, root), "a pass that did not run found nothing")


def test_a_cause_belongs_to_the_failures_pass_and_nowhere_else(delivery, work, root, target,
                                                               sound_delivery, write_delivery):
    front = review_front(work, root)
    front["findings"] = [{"pass": "conformance", "file": "src/orders/place.ts",
                          "where": "line 3", "cause": "code",
                          "evidence": "return refuse('ORDER_TOTAL_INVALID')",
                          "cost": "the code became the home of the refusal code"}]
    write_delivery("review/first", front)
    said(problems_of(delivery, work, target, root), "states `cause` outside the failures pass")


def test_a_failure_finding_without_a_cause(delivery, work, root, target, sound_delivery, write_delivery,
                                           run_dir):
    front = review_front(work, root)
    set_pass(front, "failures")
    front["run"] = "run/first"
    front["failures_counted"] = 1
    front["findings"] = [{"pass": "failures", "file": "tests/place.spec.ts",
                          "where": "line 8",
                          "evidence": "expected 409, got 500",
                          "cost": "the refusal answers the wrong way"}]
    write_delivery("review/first", front)
    said(problems_of(delivery, work, target, root), "states no `cause`")


def test_a_count_that_disagrees_with_the_findings(delivery, work, root, target, sound_delivery,
                                                  write_delivery, run_dir):
    run_dir()
    front = review_front(work, root)
    set_pass(front, "failures")
    front["run"] = "run/first"
    front["failures_counted"] = 3
    front["findings"] = [{"pass": "failures", "file": "tests/place.spec.ts",
                          "where": "line 8", "cause": "code",
                          "evidence": "expected 409, got 500",
                          "cost": "the refusal answers the wrong way"}]
    write_delivery("review/first", front)
    problems = problems_of(delivery, work, target, root)
    said(problems, "how a failure goes unexamined while the record still looks complete")
    # The obvious repair here is the forbidden one, so the message names it as forbidden rather
    # than leaving the reader to reach for the count.
    said(problems, "never lower the count or drop a finding to make the two agree")


def test_a_pass_that_ran_and_recorded_nothing_of_what_it_read(delivery, work, root, target,
                                                              sound_delivery, write_delivery):
    front = review_front(work, root)
    del front["coverage"]
    write_delivery("review/first", front)
    said(problems_of(delivery, work, target, root), "the coverage pass ran and `coverage` is absent")


def test_a_review_written_before_unpaired_existed_is_receipted_and_never_refused(
        delivery, work, root, target, sound_delivery, write_delivery):
    """Every review written before the field existed records no `unpaired`, and a field that
    became required would refuse a consumer's whole delivery root the day the framework updates.
    So absence is a receipt: what such a review did not do is read its test set in the other
    direction, and the receipt says so once, where a reader can act on it."""
    front = review_front(work, root)
    del front["unpaired"]
    write_delivery("review/first", front)
    assert problems_of(delivery, work, target, root) == []
    nodes, _ = deliver.collect(delivery, deliver.contract(), deliver.pass_names())
    lines = deliver.unread_unpaired(nodes)
    assert len(lines) == 1 and "records no `unpaired` list" in lines[0], lines


def test_a_review_carrying_unpaired_earns_no_such_receipt(delivery, work, root, target,
                                                          sound_delivery, write_delivery):
    write_delivery("review/first", review_front(work, root))
    nodes, _ = deliver.collect(delivery, deliver.contract(), deliver.pass_names())
    assert deliver.unread_unpaired(nodes) == []


def test_an_empty_unpaired_list_is_an_answer_and_not_an_omission(delivery, work, root, target,
                                                                 sound_delivery, write_delivery):
    write_delivery("review/first", review_front(work, root, unpaired=[]))
    assert problems_of(delivery, work, target, root) == []


def test_a_test_bearing_on_no_criterion_is_recorded_with_what_it_asserts(delivery, work, root,
                                                                         target, sound_delivery,
                                                                         write_delivery):
    """Never a verdict on the test: it may prove a sibling task's criterion, and what says which
    is what it asserts."""
    front = review_front(work, root, unpaired=[
        {"test": {"file": "tests/place.spec.ts", "name": "emits order.placed on the bus"},
         "asserts": "that placing an order publishes an order.placed event, which no criterion "
                    "of the tasks under this review states"}])
    write_delivery("review/first", front)
    assert problems_of(delivery, work, target, root) == []


def test_an_unpaired_entry_naming_no_assertion_is_refused(delivery, work, root, target,
                                                          sound_delivery, write_delivery):
    """A bare path says a test went unpaired and leaves a reader no way to tell a proof of a
    sibling's criterion from a proof of a fact nobody stated."""
    front = review_front(work, root, unpaired=[
        {"test": {"file": "tests/place.spec.ts", "name": "emits order.placed on the bus"}}])
    write_delivery("review/first", front)
    assert problems_of(delivery, work, target, root) != []


def test_unpaired_outside_a_coverage_pass_is_refused(delivery, work, root, target,
                                                     sound_delivery, write_delivery):
    front = review_front(work, root)
    front["passes"] = [{"pass": "coverage", "missing": "no proof record named a test"}
                       if entry["pass"] == "coverage" else entry
                       for entry in front["passes"]]
    del front["coverage"]
    write_delivery("review/first", front)
    said(problems_of(delivery, work, target, root),
         "`unpaired` is present and the coverage pass did not run")


def test_a_criterion_the_coverage_pass_left_out(delivery, work, root, target, sound_delivery,
                                                write_delivery):
    front = review_front(work, root)
    front["coverage"] = [{"criterion": "Something nobody wrote.", "state": "covered"}]
    write_delivery("review/first", front)
    said(problems_of(delivery, work, target, root), "an omitted criterion reads as one that passed")


def test_a_review_of_a_task_nothing_delivered(delivery, work, root, target, sound_delivery,
                                              write_delivery):
    front = review_front(work, root)
    front["tasks"] = ["task/checkout/bill-order"]
    front["coverage"] = [{"criterion": "Recording an order twice produces one invoice.",
                          "state": "uncovered", "why": "nothing exercises it"}]
    write_delivery("review/first", front)
    said(problems_of(delivery, work, target, root), "a review of a task nothing delivered has no subject")


def test_a_run_the_delivery_root_does_not_hold(delivery, work, root, target, sound_delivery,
                                               write_delivery):
    front = review_front(work, root)
    set_pass(front, "failures")
    front["run"] = "run/nowhere"
    front["failures_counted"] = 0
    write_delivery("review/first", front)
    said(problems_of(delivery, work, target, root), "which the delivery root does not hold")


# ------------------------------------------------ what a review says about its run


def test_a_failure_may_land_in_a_file_the_change_never_touched(delivery, work, root, target,
                                                               sound_delivery, write_delivery,
                                                               run_dir):
    """The passes that scan a file set are held to it. The failures pass is not: its subject is a
    captured run, and a change breaks tests it never touched. Refusing to record that would refuse
    the most useful thing a run says."""
    run_dir()
    front = review_front(work, root)
    set_pass(front, "failures")
    front["run"] = "run/first"
    front["failures_counted"] = 1
    front["findings"] = [{"pass": "failures", "file": "src/cart/total.spec.ts", "where": "line 4",
                          "cause": "code", "evidence": "expected 1, got 0",
                          "cost": "an area the change never touched now fails"}]
    write_delivery("review/first", front)
    assert problems_of(delivery, work, target, root) == []


def test_a_failure_may_name_no_file_at_all(delivery, work, root, target, sound_delivery, write_delivery,
                                           run_dir):
    """A command that could not be found, or a step that was terminated, is located by the step's
    own name because no file is its subject."""
    run_dir("not_found")
    front = review_front(work, root)
    set_pass(front, "failures")
    front["run"] = "run/first"
    front["failures_counted"] = 1
    front["findings"] = [{"pass": "failures", "where": "the suite step", "cause": "setup",
                          "evidence": "command not found: pnpm",
                          "cost": "nothing was proved about this code at all"}]
    write_delivery("review/first", front)
    assert problems_of(delivery, work, target, root) == []


def test_a_scanning_pass_still_may_not_leave_the_file_set(delivery, work, root, target, sound_delivery,
                                                          write_delivery):
    front = review_front(work, root)
    front["findings"] = [{"pass": "conformance", "file": "src/cart/total.ts", "where": "line 4",
                          "evidence": "x", "cost": "y"}]
    write_delivery("review/first", front)
    said(problems_of(delivery, work, target, root), "which `reviewed` does not list")


def test_a_review_cannot_report_no_failures_over_a_run_that_failed(delivery, work, root, target,
                                                                   sound_delivery,
                                                                   write_delivery, run_dir):
    """The hole this closes: every fact a review states about a run used to be the reviewer's own,
    so a record could claim the pass ran and counted nothing over a run that failed."""
    run_dir()
    front = review_front(work, root)
    set_pass(front, "failures")
    front["run"] = "run/first"
    front["failures_counted"] = 0
    write_delivery("review/first", front)
    said(problems_of(delivery, work, target, root), "and this review counted no failures")


def test_the_failures_pass_does_not_read_a_run_that_passed(delivery, work, root, target, sound_delivery,
                                                           write_delivery, run_dir):
    run_dir("passed")
    front = review_front(work, root)
    set_pass(front, "failures")
    front["run"] = "run/first"
    front["failures_counted"] = 1
    front["findings"] = [{"pass": "failures", "file": "src/orders/place.ts", "where": "line 4",
                          "cause": "code", "evidence": "x", "cost": "y"}]
    write_delivery("review/first", front)
    said(problems_of(delivery, work, target, root), "a pass that should not have been asked for")


def test_a_run_directory_the_runner_did_not_write(delivery, work, root, target, sound_delivery,
                                                  write_delivery):
    (delivery / "run" / "first").mkdir(parents=True)
    front = review_front(work, root)
    set_pass(front, "failures")
    front["run"] = "run/first"
    front["failures_counted"] = 1
    front["findings"] = [{"pass": "failures", "file": "src/orders/place.ts", "where": "line 4",
                          "cause": "code", "evidence": "x", "cost": "y"}]
    write_delivery("review/first", front)
    said(problems_of(delivery, work, target, root), "holds no run.json")


def test_the_coverage_pass_cannot_run_without_a_task(delivery, work, root, target, sound_delivery,
                                                    write_delivery):
    front = review_front(work, root)
    del front["tasks"]
    write_delivery("review/first", front)
    said(problems_of(delivery, work, target, root), "pairing tests with criteria nobody wrote")


# ------------------------------- what an implementation discloses about the standard


def disclosed(delivery: Path, work: Path, ref: dict, **overrides) -> dict:
    """The sound implementation record, plus a standard and one disclosed departure from it."""
    front = json_front(delivery, "implementation/checkout/record-order")
    front["standard"] = ref
    front["divergences"] = [{"cites": "ARC-01", "file": "src/orders/place.ts",
                             "departure": "place() constructs the store rather than receiving it.",
                             "why": "no factory exists for this module yet, and adding one reaches "
                                    "past this task"}]
    front.update(overrides)
    return front


def repin_proof(delivery: Path, write_delivery) -> None:
    """The proof pins the implementation, so rewriting one rewrites the other."""
    import hashlib
    front = json_front(delivery, "proof/checkout/record-order")
    written = (delivery / "implementation/checkout/record-order.md").read_bytes()
    front["implementation"] = "sha256:" + hashlib.sha256(written).hexdigest()
    write_delivery("proof/checkout/record-order", front)


def test_a_disclosed_departure_from_a_standard_rule_holds(delivery, work, root, target, sound_delivery,
                                                          write_delivery, write_standard,
                                                          run_dir):
    run_dir("passed", "build")
    write_delivery("implementation/checkout/record-order",
                   disclosed(delivery, work, write_standard(), run="run/build"))
    repin_proof(delivery, write_delivery)
    assert problems_of(delivery, work, target, root) == []


def test_an_implementation_may_depart_from_a_rule_a_tool_decides(delivery, work, root, target,
                                                                 sound_delivery, write_delivery,
                                                                 write_standard, run_dir):
    """The asymmetry that matters: a review may not judge a rule a tool decides, and a record may
    depart from one — it obeys the whole standard, and the run will show the tool's own failure."""
    run_dir("passed", "build")
    front = disclosed(delivery, work, write_standard(), run="run/build")
    front["divergences"][0]["cites"] = "PRH-01"
    write_delivery("implementation/checkout/record-order", front)
    repin_proof(delivery, write_delivery)
    assert problems_of(delivery, work, target, root) == []


def test_a_disclosure_citing_a_rule_the_standard_does_not_declare(delivery, work, root, target,
                                                                  sound_delivery, write_delivery,
                                                                  write_standard):
    front = disclosed(delivery, work, write_standard())
    front["divergences"][0]["cites"] = "ZZZ-99"
    write_delivery("implementation/checkout/record-order", front)
    repin_proof(delivery, write_delivery)
    said(problems_of(delivery, work, target, root), "which standard.yaml does not declare")


def test_a_disclosure_hung_on_a_file_the_rule_does_not_reach(delivery, work, root, target, sound_delivery,
                                                             write_delivery, write_standard):
    """ARC-02's scope is src/routes/ and the departure sits under src/orders/."""
    front = disclosed(delivery, work, write_standard())
    front["divergences"][0]["cites"] = "ARC-02"
    write_delivery("implementation/checkout/record-order", front)
    repin_proof(delivery, write_delivery)
    said(problems_of(delivery, work, target, root), "which that rule's scope does not reach")


def test_a_disclosure_citing_a_rule_with_no_standard_named(delivery, work, root, target, sound_delivery,
                                                           write_delivery):
    front = disclosed(delivery, work, {"at": "x.yaml", "pin": "sha256:" + "0" * 64})
    del front["standard"]
    write_delivery("implementation/checkout/record-order", front)
    repin_proof(delivery, write_delivery)
    said(problems_of(delivery, work, target, root), "this record names no standard")


def test_a_disclosure_naming_a_file_the_record_did_not_write(delivery, work, root, target, sound_delivery,
                                                             write_delivery, write_standard):
    front = disclosed(delivery, work, write_standard())
    front["divergences"][0]["file"] = "src/elsewhere.ts"
    write_delivery("implementation/checkout/record-order", front)
    repin_proof(delivery, write_delivery)
    said(problems_of(delivery, work, target, root), "which `files` does not list")


@pytest.mark.parametrize("departure, fragment", [
    ({"departure": "d.", "why": "w."},
     "names neither"),
    ({"departure": "d.", "why": "w.", "from": "a convention", "cites": "ARC-01",
      "file": "src/orders/place.ts"},
     "names both"),
    ({"departure": "d.", "why": "w.", "cites": "ARC-01"},
     "names no `file`"),
    ({"departure": "d.", "why": "w.", "file": "src/orders/place.ts"},
     "cites no rule"),
])
def test_a_departure_departs_from_exactly_one_thing(delivery, work, root, target, sound_delivery,
                                                    write_delivery, write_standard,
                                                    departure, fragment):
    front = disclosed(delivery, work, write_standard(), divergences=[departure])
    write_delivery("implementation/checkout/record-order", front)
    repin_proof(delivery, write_delivery)
    said(problems_of(delivery, work, target, root), fragment)


def test_an_implementation_pin_is_never_reverified_against_the_live_standard(
        delivery, work, root, target, sound_delivery, write_delivery, write_standard, run_dir):
    """The pin is a citation of what was read when the record was written, not a standing
    guarantee — like a task's `implements`, it is never mechanically reverified against the file
    as it stands today. A project free to keep evolving its own registry cannot retroactively
    invalidate a record written against an earlier version of it."""
    run_dir("passed", "build")
    ref = write_standard()
    write_delivery("implementation/checkout/record-order",
                   disclosed(delivery, work, ref, run="run/build"))
    path = target / ref["at"]
    path.write_text(path.read_text(encoding="utf-8") + "\n# edited after the record\n",
                    encoding="utf-8")
    repin_proof(delivery, write_delivery)
    assert problems_of(delivery, work, target, root) == []


# ------------------------------------------- a task the plan leaves ungoverned


def test_a_task_that_binds_nothing_can_be_delivered(delivery, work, root, target, sound_plan,
                                                    write_plan, write_delivery):
    """plan-work cuts such a task deliberately — scaffolding is real work, and the plan says why in
    its own `rationale`. The record answers for no bound node because there is none to answer for,
    and before this the contract made that record impossible to write at all."""
    write_plan("task/checkout/scaffold", {
        "title": "Scaffold", "summary": "Set the toolchain up.",
        "objective": "The project builds and its suite runs.",
        "criteria": ["The suite runs and reports."],
        "rationale": "No base node governs the toolchain; the plan decided this cut itself."})
    write_delivery("implementation/checkout/scaffold", {
        "title": "Scaffold", "summary": "The toolchain this project builds with.",
        "task": task_pin_of(work, "task/checkout/scaffold"),
        "files": [{"path": "package.json", "effect": "declares the build and the suite"}],
        "criteria": [{"criterion": "The suite runs and reports.", "met": True,
                      "how": "the suite script runs the runner over the test tree"}]})
    assert problems_of(delivery, work, target, root) == []


def scaffold_task(work, write_plan) -> None:
    write_plan("task/checkout/scaffold", {
        "title": "Scaffold", "summary": "Set the toolchain up.",
        "objective": "The project builds and its suite runs.",
        "criteria": ["The suite runs and reports."],
        "rationale": "No base node governs the toolchain; the plan decided this cut itself."})


def scaffold_record(work, **changed) -> dict:
    return {"title": "Scaffold", "summary": "The toolchain this project builds with.",
            "task": task_pin_of(work, "task/checkout/scaffold"),
            "files": [], "stands": ["package.json"],
            "criteria": [{"criterion": "The suite runs and reports.", "met": True,
                          "how": "package.json declares the script that runs the runner"}],
            **changed}


def test_a_task_that_implements_no_node_is_delivered_by_a_record_that_stands(
        delivery, work, root, target, sound_delivery, write_plan, write_delivery):
    """«A task that implements no node is held to no binding: its record carries `stands` over the
    files that hold the fact and no `nodes`» (SPEC-004 R20). Before this the contract made that
    record impossible: `stands` required `nodes`, and a task with no node has none to give."""
    scaffold_task(work, write_plan)
    (target / "package.json").write_text("{}\n", encoding="utf-8")
    write_delivery("implementation/checkout/scaffold", scaffold_record(work))
    assert problems_of(delivery, work, target, root) == []


def test_a_task_that_implements_no_node_still_stands_only_where_the_tree_holds_the_file(
        delivery, work, root, target, sound_delivery, write_plan, write_delivery):
    scaffold_task(work, write_plan)
    write_delivery("implementation/checkout/scaffold", scaffold_record(work))
    said(problems_of(delivery, work, target, root),
         "says the implementation stands at package.json, and")


def test_a_task_that_implements_no_node_and_stands_writes_no_file(
        delivery, work, root, target, sound_delivery, write_plan, write_delivery):
    scaffold_task(work, write_plan)
    (target / "package.json").write_text("{}\n", encoding="utf-8")
    write_delivery("implementation/checkout/scaffold", scaffold_record(
        work, files=[{"path": "package.json", "effect": "rewrote it"}]))
    said(problems_of(delivery, work, target, root), "files")


def test_a_task_that_implements_a_node_still_owes_its_nodes_where_it_stands(
        delivery, work, root, target, sound_delivery, write_plan, write_delivery):
    """The exemption is the task's, not the record's: leaving `nodes` out over a task that
    implements one is a node the specification goes unanswered for."""
    stand(work, delivery, target, write_plan, write_delivery, ["src/orders/place.ts"])
    record = json_front(delivery, "implementation/checkout/record-order")
    record.pop("nodes")
    write_delivery("implementation/checkout/record-order", record)
    said(problems_of(delivery, work, target, root), "does not say how the source answers to it")


# ---------------------------------------------------- the proof and its subject


def test_a_proof_left_behind_by_a_rewritten_implementation(delivery, work, root, target, sound_delivery,
                                                           write_delivery):
    """A re-delivery that rewrites the implementation and leaves the proof alone would otherwise
    validate clean, with tests claiming to prove criteria the source now satisfies another way."""
    front = json_front(delivery, "implementation/checkout/record-order")
    front["files"][0]["effect"] = "persists a submitted order through the new store"
    write_delivery("implementation/checkout/record-order", front)
    said(problems_of(delivery, work, target, root), "the proof has not")


def test_a_proof_rewritten_alone_over_a_standing_implementation_validates(delivery, work, root,
                                                                          target, sound_delivery,
                                                                          write_delivery):
    """The pin's asymmetry is one-way by design, and proof-only re-delivery stands on it: a proof
    rewritten whole while the implementation record did not move restamps the same pin and
    validates — the sanctioned route when a sibling task's legitimate delivery falsifies an
    assertion that claimed more than this task's criteria establish."""
    import hashlib
    written = delivery / "implementation/checkout/record-order.md"
    write_delivery("proof/checkout/record-order", {
        "title": "Proof for recording a placed order, re-proven",
        "summary": "The proof rewritten whole against the tree as it now stands.",
        "implementation": "sha256:" + hashlib.sha256(written.read_bytes()).hexdigest(),
        "tests": [{"file": "tests/place.spec.ts",
                   "name": "returns the order_number for a valid submission",
                   "proves": "Submitting a valid order returns its order_number.",
                   "fails_when": "the adapter this task ships stops implementing the store "
                                 "interface — scoped by interface, no longer by directory count"}],
    })
    assert problems_of(delivery, work, target, root) == []




# ------------------------------------------------------- the project's own standard


def standard_review(work: Path, root: Path, ref: dict, **overrides) -> dict:
    front = review_front(work, root)
    set_pass(front, "standard")
    front["standard"] = ref
    front.update(overrides)
    return front


def green_review(work: Path, root: Path, ref: dict, run_dir, **overrides) -> dict:
    """A review against the fixture standard — which declares commands — over the run those
    commands owe it, green: the run is recorded, and the failures pass did not run because there
    was no failure to read, which is what its entry says."""
    run_dir("passed", "first")
    front = standard_review(work, root, ref, run="run/first", **overrides)
    set_pass(front, "failures", missing="run/first passed; there was no failure to read")
    return front


def test_a_review_against_a_standard_holds(delivery, work, root, target, sound_delivery,
                                           write_delivery, write_standard, run_dir):
    front = green_review(work, root, write_standard(), run_dir)
    front["findings"] = [{"pass": "standard", "file": "src/orders/place.ts",
                          "where": "line 12, the constructor", "cites": "ARC-01",
                          "evidence": "constructor(private readonly store: PostgresStore)",
                          "cost": "the entry point cannot be exercised without a live store"}]
    write_delivery("review/first", front)
    assert problems_of(delivery, work, target, root) == []


def test_a_clean_standard_pass_says_what_it_was_clean_over(delivery, work, root, target,
                                                           sound_delivery, write_delivery,
                                                           write_standard, run_dir):
    """No findings at all is a real result: the copy and its pin are what the set of rules in
    scope derives from, so the record needs no list of them to be answerable."""
    write_delivery("review/first", green_review(work, root, write_standard(), run_dir))
    assert problems_of(delivery, work, target, root) == []


def test_the_standard_must_be_there_to_be_checked(delivery, work, root, target, sound_delivery,
                                                  write_delivery, write_standard):
    ref = write_standard()
    (target / ref["at"]).unlink()
    write_delivery("review/first", standard_review(work, root, ref))
    said(problems_of(delivery, work, target, root), "does not exist")


def test_a_standard_spelled_from_the_wrong_anchor_is_handed_its_spelling(
        delivery, work, root, target, sound_delivery, write_delivery, tmp_path):
    """Four records in one consumer window spelled the standard's path from the repository root,
    and the bare `does not exist` sent each into its own fix-and-rerun cycle. The refusal walks
    the target's ancestors and hands the corrected spelling, so the class ends in one cycle."""
    import hashlib
    from conftest import STANDARD
    outside = tmp_path / "standards" / "standard.yaml"
    outside.parent.mkdir()
    outside.write_text(yaml.safe_dump(STANDARD, sort_keys=False), encoding="utf-8")
    ref = {"at": "standards/standard.yaml",
           "pin": "sha256:" + hashlib.sha256(outside.read_bytes()).hexdigest()}
    write_delivery("review/first", standard_review(work, root, ref))
    problems = problems_of(delivery, work, target, root)
    said(problems, "does not resolve inside")
    said(problems, "never to the repository around it")
    said(problems, "`../standards/standard.yaml`")


def test_the_deliverable_line_names_the_worktree_route_and_its_counterfeit():
    """The parallel door is printed at the one moment a caller learns the set holds more than
    one — and beside it, why the tempting substitute (one general-purpose agent per task) is not
    that route: an agent cannot spawn the two producers, so implementation and proof land in one
    context. A consumer window measured exactly that pattern and paid every proof twice."""
    line = deliver.deliverable_line(["task/a/x", "task/a/y"], False)
    assert "one git worktree each" in line
    assert "general-purpose agent" in line
    assert "cannot spawn the two producers" in line
    single = deliver.deliverable_line(["task/a/x"], False)
    assert "worktree" not in single, "a set of one holds no parallel route to offer"


def test_a_standard_that_does_not_hold_together(delivery, work, root, target, sound_delivery,
                                                write_delivery, write_standard):
    from conftest import STANDARD
    broken = {**STANDARD, "rules": [{**STANDARD["rules"][0], "decided_by": "tool"}]}
    write_delivery("review/first", standard_review(work, root, write_standard(broken)))
    said(problems_of(delivery, work, target, root), "'tool' is a required property")


def test_a_review_pin_is_never_reverified_against_the_live_standard(
        delivery, work, root, target, sound_delivery, write_delivery, write_standard, run_dir):
    """Same discipline as an implementation's: the pin is a citation of what this review read
    when it was written, never mechanically reverified against the file as it stands today."""
    ref = write_standard()
    path = target / ref["at"]
    path.write_text(path.read_text(encoding="utf-8") + "\n# edited after the review\n",
                    encoding="utf-8")
    write_delivery("review/first", green_review(work, root, ref, run_dir))
    assert problems_of(delivery, work, target, root) == []



def test_a_finding_citing_a_rule_a_tool_decides(delivery, work, root, target, sound_delivery,
                                                write_delivery, write_standard):
    front = standard_review(work, root, write_standard())
    front["findings"] = [{"pass": "standard", "file": "src/orders/place.ts", "where": "line 3",
                          "cites": "PRH-01", "evidence": "console.log(order)", "cost": "y"}]
    write_delivery("review/first", front)
    said(problems_of(delivery, work, target, root), "says a tool decides")


def test_a_finding_citing_a_rule_the_standard_does_not_declare(delivery, work, root, target,
                                                               sound_delivery, write_delivery,
                                                               write_standard):
    front = standard_review(work, root, write_standard())
    front["findings"] = [{"pass": "standard", "file": "src/orders/place.ts", "where": "line 3",
                          "cites": "ZZZ-99", "evidence": "x", "cost": "y"}]
    write_delivery("review/first", front)
    said(problems_of(delivery, work, target, root), "which standard.yaml does not declare")



def test_a_finding_hung_on_a_rule_that_does_not_govern_the_file(delivery, work, root, target,
                                                                sound_delivery, write_delivery,
                                                                write_standard):
    """ARC-02's scope is src/routes/ and the finding names a file under src/orders/."""
    front = standard_review(work, root, write_standard())
    front["findings"] = [{"pass": "standard", "file": "src/orders/place.ts", "where": "line 12",
                          "cites": "ARC-02", "evidence": "x", "cost": "y"}]
    write_delivery("review/first", front)
    said(problems_of(delivery, work, target, root), "which that rule's scope does not reach")


def test_a_finding_against_a_file_the_rule_does_not_reach(delivery, work, root, target, sound_delivery,
                                                          write_delivery, write_standard):
    """ARC-01's scope is src/, and the finding names a test file that `reviewed` does list."""
    front = standard_review(work, root, write_standard())
    front["findings"] = [{"pass": "standard", "file": "tests/place.spec.ts", "where": "line 3",
                          "cites": "ARC-01", "evidence": "x", "cost": "y"}]
    write_delivery("review/first", front)
    said(problems_of(delivery, work, target, root), "which that rule's scope does not reach")


def test_the_standard_and_its_pass_agree(delivery, work, root, target, sound_delivery, write_delivery,
                                         write_standard):
    front = review_front(work, root)          # the standard pass records itself as not run
    front["standard"] = write_standard()
    write_delivery("review/first", front)
    said(problems_of(delivery, work, target, root), "`standard` is present and the standard pass did not run")


def test_a_finding_outside_the_file_set(delivery, work, root, target, sound_delivery, write_delivery,
                                        write_standard):
    front = standard_review(work, root, write_standard())
    front["findings"] = [{"pass": "standard", "file": "src/nowhere.ts", "where": "line 1",
                          "cites": "ARC-01", "evidence": "x", "cost": "y"}]
    write_delivery("review/first", front)
    said(problems_of(delivery, work, target, root), "which `reviewed` does not list")


def test_a_review_records_which_passes_ran_in_the_index(delivery, work, root, sound_delivery,
                                                        write_delivery, write_standard):
    """The derivation emits every pass the contract allows. Before a review reached a fixture,
    delivery.json's own enum held three names and this path exited as a defect in the script."""
    write_delivery("review/first", standard_review(work, root, write_standard()))
    validator = deliver.contract()
    names = deliver.pass_names()
    nodes, _ = deliver.collect(delivery, validator, names)
    graph = deliver.derive(nodes, names)
    entry = next(n for n in graph["nodes"] if n["kind"] == "review")
    assert entry["ran"] == ["coverage", "conformance", "standard"], \
        "the index names the passes that ran, in the order the contract declares them"
    from jsonschema import Draft202012Validator
    schema = json.loads((REPO / "src/claude/schemas/delivery.json").read_text(encoding="utf-8"))
    assert [e.message for e in Draft202012Validator(schema).iter_errors(graph)] == []


# ----------------------------------------------------------------- what remains open


def test_the_outstanding_report_derives_what_no_field_records(delivery, work, root, target,
                                                              sound_delivery):
    validator = deliver.contract()
    names = deliver.pass_names()
    nodes, _ = deliver.collect(delivery, validator, names)
    plan_nodes, _ = deliver.load_plan(work, root)
    report = deliver.outstanding_report(nodes, plan_nodes, target)
    assert "task/checkout/bill-order: no record" in report
    about = [line for line in report.splitlines() if line.startswith("task/checkout/record-order:")]
    assert about == ["task/checkout/record-order: never reviewed — no review names it"], \
        "a task with a record and a proof is not outstanding; the one line naming it is the " \
        "receipt that no review names it, which bars nothing"


def test_the_outstanding_report_names_the_set_a_caller_may_take_now(delivery, work, root, target,
                                                                   sound_delivery):
    """The subtraction the handoff used to describe in words. One task is delivered, the other
    declares it builds on it, so nothing is deliverable — and saying so is the answer, not a gap."""
    validator = deliver.contract()
    nodes, _ = deliver.collect(delivery, validator, deliver.pass_names())
    plan_nodes, _ = deliver.load_plan(work, root)
    report = deliver.outstanding_report(nodes, plan_nodes, target)
    assert "deliverable now: task/checkout/bill-order" in report, report

    (delivery / "implementation/checkout/record-order.md").unlink()
    (delivery / "proof/checkout/record-order.md").unlink()
    nodes, _ = deliver.collect(delivery, validator, deliver.pass_names())
    report = deliver.outstanding_report(nodes, plan_nodes, target)
    assert "deliverable now: task/checkout/record-order — no record, nothing they wait on" \
        in report, report
    assert "task/checkout/bill-order" not in report.splitlines()[-2], \
        "a task waiting on one with no record is not deliverable now"


def test_an_implementation_without_its_proof_is_reported(delivery, work, root, target,
                                                         sound_delivery):
    (delivery / "proof/checkout/record-order.md").unlink()
    validator = deliver.contract()
    names = deliver.pass_names()
    nodes, _ = deliver.collect(delivery, validator, names)
    plan_nodes, _ = deliver.load_plan(work, root)
    assert "no proof record holds it up" in deliver.outstanding_report(nodes, plan_nodes, target)



def test_only_the_substrate_alone_is_counted_delivered_without_a_proof(
        delivery, work, root, target, sound_delivery, write_plan, write_delivery, write_standard):
    """«A task delivered as the substrate alone — it declares `produces`, and nothing it wrote is
    a file a rule of its standard reaches — owes no proof. Every other task owes one, a task that
    built the substrate and also wrote a file a rule reaches included.» (SPEC-004 R23) The same
    task, the same `produces`: the record that wrote the manifest alone is the substrate and the
    report counts it delivered; the one that also wrote source a rule reaches is named unproven."""
    task = json_front(work, "task/checkout/record-order")
    task["produces"] = ["package.json"]
    write_plan("task/checkout/record-order", task)
    (target / "package.json").write_text("{}\n", encoding="utf-8")
    record = json_front(delivery, "implementation/checkout/record-order")
    record["task"] = task_pin_of(work, "task/checkout/record-order")
    record["standard"] = write_standard()
    (delivery / "proof/checkout/record-order.md").unlink()
    derive_plan(work, root)
    plan_nodes, _ = deliver.load_plan(work, root)

    def report(files: list[str]) -> list[str]:
        record["files"] = [{"path": path, "effect": "written"} for path in files]
        write_delivery("implementation/checkout/record-order", record)
        nodes, _ = deliver.collect(delivery, deliver.contract(), deliver.pass_names())
        return deliver.outstanding_report(nodes, plan_nodes, target,
                                          ["task/checkout/record-order"]).splitlines()

    alone = report(["package.json"])
    assert "task/checkout/record-order: implemented as the substrate alone, which owes no proof" \
        in alone, alone
    assert "every task in the scope has a record, and every record its proof" in alone, alone

    beside = report(["package.json", "src/orders/place.ts"])
    assert any(line.startswith("task/checkout/record-order: implemented, and no proof record "
                               "holds it up") for line in beside), beside
    assert not any("substrate alone" in line for line in beside), beside
    assert "every task in the scope has a record, and every record its proof" not in beside

def test_a_standing_blocking_note_is_named_where_a_caller_chooses(delivery, work, root, target,
                                                                 sound_delivery, write_plan):
    """The one refusal the plan's index cannot hold, said where a caller picks a task rather than
    two commands later. It is named, never refused: this exits 0, and the stop stays the skill's."""
    write_plan("task/checkout/bill-order", {
        "title": "Bill order", "summary": "Raise the bill for a recorded order.",
        "objective": "A recorded order produces exactly one invoice.",
        "criteria": ["Recording an order twice produces one invoice."],
        "implements": ["domain/sales/invoice"],
    }, body="## What it is\nProse for a reader.\n\n## Notes\n"
            "BLOCKING, from the specification — the criterion asserts a refund exceeding the "
            "cap rules/sales/refund-cap states.\n")
    validator = deliver.contract()
    nodes, _ = deliver.collect(delivery, validator, deliver.pass_names())
    plan_nodes, _ = deliver.load_plan(work, root)
    report = deliver.outstanding_report(nodes, plan_nodes, target)
    assert "1 standing BLOCKING note(s), which only a person settles" in report, report
    assert "the criterion asserts a refund exceeding the cap" in report, \
        "the entry is quoted, so a caller learns what it concedes without opening the file"
    assert "deliverable now: none" in report, report


def test_an_underdetermined_note_is_quoted_and_bars_nothing(delivery, work, root, target,
                                                            sound_delivery, write_plan):
    """The entries /implement-task hands to the test author, read by a script instead of collected
    by eye — and they are not a stop: the task stays deliverable, because the note is the tests'
    to exclude, not a person's to settle."""
    write_plan("task/checkout/bill-order", {
        "title": "Bill order", "summary": "Raise the bill for a recorded order.",
        "objective": "A recorded order produces exactly one invoice.",
        "criteria": ["Recording an order twice produces one invoice."],
        "implements": ["domain/sales/invoice"],
    }, body="## What it is\nProse for a reader.\n\n## Notes\n"
            "UNDERDETERMINED, from the specification — a bill of zero lines satisfies every "
            "criterion and the invoice definition refuses it.\n")
    validator = deliver.contract()
    nodes, _ = deliver.collect(delivery, validator, deliver.pass_names())
    plan_nodes, _ = deliver.load_plan(work, root)
    report = deliver.outstanding_report(nodes, plan_nodes, target)
    assert "1 UNDERDETERMINED note(s) the proof must exclude" in report, report
    assert "a bill of zero lines satisfies every criterion" in report, report
    assert "deliverable now: task/checkout/bill-order" in report, \
        "an underdetermined note travels with the task and stops nothing"


# --------------------------------------------------------------- a closed plan, and the CLI


def test_a_closed_plan_is_delivered_against_without_the_base(delivery, work, root, target,
                                                             sound_delivery):
    """A closed plan is history, and it validates without opening today's base — the same rule
    plan.py applies, inherited here because the plan is read through it. The pin stops being a
    currency constraint and stands as the anchor naming what the binding read."""
    (work / "closure.md").write_text("The initiative is over.\n", encoding="utf-8")
    nodes, problems = deliver.load_plan(work, None)
    assert problems == [], problems
    assert "task/checkout/record-order" in nodes
    validator = deliver.contract()
    names = deliver.pass_names()
    found, _ = deliver.collect(delivery, validator, names)
    assert deliver.cross_problems(found, nodes, work, names, delivery, target) == []


def test_the_cli_derives_checks_and_reports(delivery, work, root, target, sound_delivery):
    import subprocess
    import sys
    script = REPO / "src/claude/bin/deliver.py"

    def invoke(*args):
        return subprocess.run([sys.executable, "-B", str(script), *args, str(delivery),
                               str(work), str(target), str(root)], capture_output=True, text=True)

    derive_plan(work, root)
    stale = invoke("--check")
    assert stale.returncode == 1 and "STALE" in stale.stdout, \
        "an index that has never been derived is stale, not sound"

    derived = invoke()
    assert derived.returncode == 0, derived.stderr
    assert "contract siegard-delivery/2" in derived.stdout
    assert (delivery / "delivery.json").is_file()

    assert invoke("--check").returncode == 0, "what was just derived must read as current"

    by_hand = json.loads((delivery / "delivery.json").read_text(encoding="utf-8"))
    assert by_hand["contract_version"] == "siegard-delivery/2"

    outstanding = invoke("--outstanding")
    assert outstanding.returncode == 0, outstanding.stderr
    assert "task/checkout/bill-order" in outstanding.stdout


def test_a_planned_initiative_with_no_delivery_root_yet_has_every_task_outstanding(
        work, root, target, sound_plan, tmp_path):
    """An initiative planned and never delivered has no delivery root: the first `--outstanding`
    of `/implement-task` reads it as empty and lists every task, writing nothing. `--check` still
    refuses it, since there is no delivery to validate."""
    import subprocess
    import sys
    absent = tmp_path / "never-delivered"
    derive_plan(work, root)

    def invoke(*args):
        return subprocess.run([sys.executable, "-B", str(REPO / "src/claude/bin/deliver.py"),
                               *args, str(absent), str(work), str(target), str(root)],
                              capture_output=True, text=True)

    outstanding = invoke("--outstanding")
    assert outstanding.returncode == 0, outstanding.stdout + outstanding.stderr
    assert "task/checkout/record-order: no record" in outstanding.stdout
    assert "task/checkout/bill-order: no record" in outstanding.stdout
    assert "deliverable now: task/checkout/record-order" in outstanding.stdout
    assert not absent.exists(), "a report writes nothing"
    refused = invoke("--check")
    assert refused.returncode == 2 and "is not a directory" in refused.stderr


def test_a_task_re_planned_after_its_delivery_is_owed_again_never_a_refused_report(
        delivery, work, root, target, sound_delivery):
    """A re-bind or a reworded criterion moves the pin a delivered task's record holds. The
    validation refuses the record, and the outstanding report says the task is owed a delivery
    again — the next step of the route — instead of refusing every task with it."""
    import subprocess
    import sys
    task = work / "task/checkout/record-order.md"
    task.write_text(task.read_text(encoding="utf-8").replace(
        "Persist a placed order.", "Persist a placed order, once."), encoding="utf-8")
    derive_plan(work, root)

    def invoke(*args):
        return subprocess.run([sys.executable, "-B", str(REPO / "src/claude/bin/deliver.py"),
                               *args, str(delivery), str(work), str(target), str(root)],
                              capture_output=True, text=True)

    assert invoke("--check").returncode == 1, "the moved pin is still a problem of the delivery"
    outstanding = invoke("--outstanding")
    assert outstanding.returncode == 0, outstanding.stdout + outstanding.stderr
    assert ("task/checkout/record-order: its record answers the task before it changed: "
            "deliver it again against the task as it stands") in outstanding.stdout
    assert "deliverable now: task/checkout/record-order" in outstanding.stdout

    task.write_text(task.read_text(encoding="utf-8").replace(
        "## Notes\nNone.", "## Notes\nBLOCKING, from the specification — the scope bills an order twice, "
        "and the specification bills it once."), encoding="utf-8")
    derive_plan(work, root)
    outstanding = invoke("--outstanding")
    assert outstanding.returncode == 0, outstanding.stdout + outstanding.stderr
    assert "1 standing BLOCKING note(s), which only a person settles" in outstanding.stdout, \
        "a re-plan that leaves the task blocked is said as the stop it is, never as a refusal"


def test_the_cli_refuses_a_plan_that_does_not_hold(delivery, work, root, target, sound_delivery):
    import subprocess
    import sys
    (work / "epic/checkout.md").unlink()
    done = subprocess.run([sys.executable, "-B", str(REPO / "src/claude/bin/deliver.py"),
                           str(delivery), str(work), str(target), str(root)],
                          capture_output=True, text=True)
    assert done.returncode == 2, done.stdout
    assert "fix it with plan.py before" in done.stderr


def test_the_cli_needs_the_specification_while_the_plan_is_live(delivery, work, root, target,
                                                                 sound_delivery):
    import subprocess
    import sys
    done = subprocess.run([sys.executable, "-B", str(REPO / "src/claude/bin/deliver.py"),
                           str(delivery), str(work), str(target)], capture_output=True, text=True)
    assert done.returncode == 2
    assert "name the specification root" in done.stderr


def test_a_captured_run_reaches_a_review(delivery, work, root, target, sound_delivery, write_delivery):
    """The whole chain the review skill describes: the runner writes evidence to disk, the review
    points at it by directory, and the validator holds the two together."""
    import subprocess
    import sys
    captured = subprocess.run(
        [sys.executable, "-B", str(REPO / "src/claude/bin/run.py"), str(delivery),
         "--run", "first", "--cwd", str(REPO), "--timeout-seconds", "20",
         "--step", "suite=python3 -c 'raise SystemExit(1)'"],
        capture_output=True, text=True)
    assert captured.returncode == 1, captured.stderr
    record = json.loads((delivery / "run/first/run.json").read_text(encoding="utf-8"))
    assert record["run"] == "run/first" and record["outcome"] == "failed"

    front = review_front(work, root)
    set_pass(front, "failures")
    front["run"] = record["run"]
    front["failures_counted"] = 1
    front["findings"] = [{"pass": "failures", "file": "tests/place.spec.ts",
                          "where": "line 8", "cause": "code",
                          "evidence": "expected the stated refusal, got a generic error",
                          "cost": "the refusal answers the wrong way",
                          "correction": "answer with the refusal the bound rule names"}]
    write_delivery("review/first", front)
    assert problems_of(delivery, work, target, root) == []


# ------------------------------------------------------------------------- fixtures


@pytest.fixture
def run_dir(delivery: Path, target: Path):
    """A captured run, as the runner writes one. The validator opens it, so a bare directory is
    not a run."""
    def put(outcome: str = "failed", slug: str = "first",
            steps: tuple[str, ...] = ("install", "lint", "test"),
            commands: dict[str, str] | None = None, cwd: Path | None = None,
            contract: str = "siegard-run/2") -> Path:
        # The step names and the commands are the registry's, because that is the join the whole
        # split hangs on: a rule names the step that decides it, the runner records the outcome
        # and the command under that name, and a record is held to having covered it under that
        # command, from the target. A fixture inventing a name, a command or a directory of its
        # own would be a run nothing could be checked against.
        declared = {c["step"]: c["command"] for c in STANDARD["commands"]}
        declared.update(commands or {})
        recorded, stopped = [], False
        for name in steps:
            if stopped:
                said = "not_run"
            elif name == steps[-1]:
                said = outcome
            else:
                said = "passed"
            attempted = said != "not_run"
            recorded.append({"name": name, "command": declared.get(name, "true"),
                             "outcome": said,
                             "exit_code": 0 if said == "passed" else 1,
                             "output": f"{name}.log" if attempted else None,
                             "started_at": "2026-01-01T00:00:00.000+00:00" if attempted else None,
                             "ended_at": "2026-01-01T00:00:01.000+00:00" if attempted else None})
            stopped = stopped or said not in ("passed",)
        where = delivery / "run" / slug
        where.mkdir(parents=True, exist_ok=True)
        (where / "run.json").write_text(json.dumps({
            "contract_version": contract, "run": f"run/{slug}", "cwd": str(cwd or target),
            "timeout_seconds": 20, "outcome": outcome,
            "failed_step": None if outcome == "passed" else steps[-1],
            "steps": recorded,
            "combined_output": "run.log"}, indent=2), encoding="utf-8")
        return where
    return put


def json_front(delivery: Path, did: str) -> dict:
    """One node's frontmatter, read back so a test can change exactly one field of it."""
    import re

    import yaml
    text = (delivery / f"{did}.md").read_text(encoding="utf-8")
    return yaml.safe_load(re.match(r"^---\n(.*?)\n---\n", text, re.S).group(1))



# ------------------------------------------- what a proof may disclose, and what it produces

def proof_disclosing(delivery: Path, ref: dict, **overrides) -> dict:
    """The sound proof, plus the standard it read and one disclosed departure from it. The rules
    about how a project writes its tests reach files no implementation ever lists, so until the
    proof carried these two fields a rule the tests could not satisfy had nowhere to be said."""
    front = json_front(delivery, "proof/checkout/record-order")
    front["standard"] = ref
    front["divergences"] = [{"cites": "TST-01", "file": "tests/place.spec.ts",
                             "departure": "the spec constructs the store rather than standing one "
                                          "in through the interface.",
                             "why": "no stand-in exists for it yet, and writing one reaches past "
                                    "what this task proves"}]
    front.update(overrides)
    return front


def test_a_proof_may_disclose_a_departure_from_a_standard_rule(delivery, work, root, target,
                                                               sound_delivery, write_delivery,
                                                               write_standard, run_dir):
    run_dir("passed", "suite")
    write_delivery("proof/checkout/record-order",
                   proof_disclosing(delivery, write_standard(), run="run/suite"))
    assert problems_of(delivery, work, target, root) == []


def test_a_proof_departure_sits_in_a_file_its_tests_list(delivery, work, root, target, sound_delivery,
                                                         write_delivery, write_standard):
    """The implementation's rule, applied to what a proof writes: a departure sits in a file this
    record says it wrote, and for a proof that is `tests` rather than `files`."""
    front = proof_disclosing(delivery, write_standard())
    front["divergences"][0]["file"] = "tests/elsewhere.spec.ts"
    write_delivery("proof/checkout/record-order", front)
    said(problems_of(delivery, work, target, root), "which `tests` does not list")


def test_a_proof_citing_a_rule_the_standard_does_not_declare(delivery, work, root, target, sound_delivery,
                                                             write_delivery, write_standard):
    front = proof_disclosing(delivery, write_standard())
    front["divergences"][0]["cites"] = "ZZZ-99"
    write_delivery("proof/checkout/record-order", front)
    said(problems_of(delivery, work, target, root), "which standard.yaml does not declare")


def test_a_proof_citing_a_rule_with_no_standard_named(delivery, work, root, target, sound_delivery,
                                                      write_delivery):
    front = proof_disclosing(delivery, {"at": "x.yaml", "pin": "sha256:" + "0" * 64})
    del front["standard"]
    write_delivery("proof/checkout/record-order", front)
    said(problems_of(delivery, work, target, root), "this record names no standard")


def produces(work: Path, delivery: Path, write_plan, write_delivery, paths: list[str]) -> None:
    """The fixture task, plus the artifacts it says its delivery must create — repinned, because
    a task rewritten under a record that pinned it is exactly what the pin exists to catch."""
    front = json_front(work, "task/checkout/record-order")
    front["produces"] = paths
    write_plan("task/checkout/record-order", front)
    record = json_front(delivery, "implementation/checkout/record-order")
    record["task"] = task_pin_of(work, "task/checkout/record-order")
    write_delivery("implementation/checkout/record-order", record)
    repin_proof(delivery, write_delivery)


def test_a_task_that_produces_an_artifact_is_held_to_writing_it(delivery, work, root, target,
                                                                sound_delivery, write_plan,
                                                                write_delivery):
    """The claim that ends the stop is held to what was written. Without this a substrate task
    could be delivered having created nothing, and every task after it would stop on an absence
    this one was cut to end — with a record saying it had been."""
    produces(work, delivery, write_plan, write_delivery, ["package.json"])
    said(problems_of(delivery, work, target, root), "the task says it produces package.json")


def test_a_task_that_produces_what_the_record_wrote_holds(delivery, work, root, target, sound_delivery,
                                                          write_plan, write_delivery):
    (target / "src" / "orders").mkdir(parents=True)
    (target / "src" / "orders" / "place.ts").write_text("export {};\n", encoding="utf-8")
    produces(work, delivery, write_plan, write_delivery, ["src/orders/place.ts"])
    assert problems_of(delivery, work, target, root) == []


def test_what_a_task_produces_stands_in_the_target(delivery, work, root, target, sound_delivery,
                                                   write_plan, write_delivery):
    """`files` listing the artifact is the record's claim; the tree is what the next delivery
    refuses on. A record claiming an artifact the target does not hold is the claim outliving
    the thing, and every later task stops on an absence this record says was ended."""
    produces(work, delivery, write_plan, write_delivery, ["src/orders/place.ts"])
    said(problems_of(delivery, work, target, root),
         "the task says it produces src/orders/place.ts, `files` lists it, and")
    said(problems_of(delivery, work, target, root), "does not hold it")


def stand(work: Path, delivery: Path, target: Path, write_plan, write_delivery,
          task_stands: list[str], record_stands: list[str] | None = None,
          files: list[dict] | None = None, encoded: bool = False, on_disk: bool = True) -> None:
    """The fixture task rewritten as a proof task over an implementation that already stands,
    and its record rewritten to match — repinned, and the proof repinned under it."""
    if on_disk:
        (target / "src" / "orders").mkdir(parents=True, exist_ok=True)
        (target / "src" / "orders" / "place.ts").write_text("export {};\n", encoding="utf-8")
    front = json_front(work, "task/checkout/record-order")
    front["stands"] = task_stands
    write_plan("task/checkout/record-order", front)
    record = json_front(delivery, "implementation/checkout/record-order")
    record["task"] = task_pin_of(work, "task/checkout/record-order")
    record["stands"] = task_stands if record_stands is None else record_stands
    record["files"] = files or []
    for entry in record["nodes"]:
        if encoded:
            entry["encoded_at"] = ["src/orders/place.ts"]
        else:
            entry.pop("encoded_at", None)
    write_delivery("implementation/checkout/record-order", record)
    repin_proof(delivery, write_delivery)


def test_a_task_whose_implementation_stands_is_delivered_by_a_record_that_wrote_nothing(
        delivery, work, root, target, sound_delivery, write_plan, write_delivery):
    """A node a finite test decides is owed that test wherever one can be written, and the
    implementation may have been delivered long before it was: the record says where it stands,
    writes nothing, and binds nothing."""
    stand(work, delivery, target, write_plan, write_delivery, ["src/orders/place.ts"])
    assert problems_of(delivery, work, target, root) == []


def test_a_record_standing_elsewhere_than_its_task_says_is_refused(delivery, work, root, target,
                                                                    sound_delivery, write_plan,
                                                                    write_delivery):
    stand(work, delivery, target, write_plan, write_delivery, ["src/orders/place.ts"],
          record_stands=["src/orders/bill.ts"])
    said(problems_of(delivery, work, target, root),
         "the task says its implementation stands at src/orders/place.ts and this record says "
         "src/orders/bill.ts")


def test_a_proof_task_delivered_as_source_is_refused(delivery, work, root, target,
                                                     sound_delivery, write_plan, write_delivery):
    """A record answering a task that `stands` and writing no `stands` of its own is source
    written under a proof task — the one thing that task was cut not to do."""
    stand(work, delivery, target, write_plan, write_delivery, ["src/orders/place.ts"],
          record_stands=[], files=[{"path": "src/orders/place.ts", "effect": "rewrote it"}],
          encoded=True)
    said(problems_of(delivery, work, target, root), "and this record says nothing")


def test_a_record_that_stands_writes_no_file_and_encodes_nothing(delivery, work, root, target,
                                                                 sound_delivery, write_plan,
                                                                 write_delivery):
    """No source was written, so nothing is bound: an `encoded_at` would restamp the trace over
    bytes no judge read, and a `files` entry would be a write the task never owed."""
    stand(work, delivery, target, write_plan, write_delivery, ["src/orders/place.ts"],
          files=[{"path": "src/orders/place.ts", "effect": "rewrote it"}])
    said(problems_of(delivery, work, target, root), "files")
    stand(work, delivery, target, write_plan, write_delivery, ["src/orders/place.ts"],
          encoded=True)
    said(problems_of(delivery, work, target, root), "encoded_at")


def test_an_implementation_that_stands_where_the_target_holds_nothing_is_refused(
        delivery, work, root, target, sound_delivery, write_plan, write_delivery):
    stand(work, delivery, target, write_plan, write_delivery, ["src/orders/gone.ts"])
    said(problems_of(delivery, work, target, root),
         "says the implementation stands at src/orders/gone.ts, and")


def test_a_review_that_did_not_read_where_the_implementation_stands_is_refused(
        delivery, work, root, target, sound_delivery, write_plan, write_delivery):
    """The proof's node is certified against the standing file; a review that never read it
    cleared nothing, so the certification it would carry rests on nobody's reading."""
    stand(work, delivery, target, write_plan, write_delivery, ["src/orders/place.ts"])
    write_delivery("review/first", review_front(work, root, reviewed=["tests/place.spec.ts"]))
    said(problems_of(delivery, work, target, root),
         "`reviewed` does not list src/orders/place.ts, where implementation/checkout/"
         "record-order says the implementation stands")
    write_delivery("review/first", review_front(work, root))
    assert problems_of(delivery, work, target, root) == []


def found_standing(delivery: Path, target: Path, write_delivery,
                   record_stands: list[str]) -> None:
    """The fixture task left as the plan wrote it, carrying no `stands`, and its record rewritten
    as a delivery that found the work already standing — repinned, the proof repinned under it."""
    (target / "src" / "orders").mkdir(parents=True, exist_ok=True)
    (target / "src" / "orders" / "place.ts").write_text("export {};\n", encoding="utf-8")
    record = json_front(delivery, "implementation/checkout/record-order")
    record["stands"] = record_stands
    record["files"] = []
    for entry in record["nodes"]:
        entry.pop("encoded_at", None)
    write_delivery("implementation/checkout/record-order", record)
    repin_proof(delivery, write_delivery)


def test_a_record_found_standing_where_the_plan_said_nothing_is_sound(
        delivery, work, root, target, sound_delivery, write_delivery):
    """«A task whose delivery finds its implementation already standing carries `stands` in its
    implementation record instead» (SPEC-004 R18). The configurator shape of 2026-11-08: the EDG-07
    sweep task changed one test, its three nodes already held in the rate-limit source, and the
    delivery stopped for a person to plan `stands` the trace had already decided."""
    found_standing(delivery, target, write_delivery, ["src/orders/place.ts"])
    assert problems_of(delivery, work, target, root) == []


def test_a_record_found_standing_still_names_a_file_the_target_holds(
        delivery, work, root, target, sound_delivery, write_delivery):
    found_standing(delivery, target, write_delivery, ["src/orders/gone.ts"])
    said(problems_of(delivery, work, target, root),
         "says the implementation stands at src/orders/gone.ts, and")


def test_a_proof_task_builds_no_substrate_and_always_implements_a_node():
    """`stands` is a proof task's mark: what it proves is a node's fact, so a task without
    `implements` has nothing to demonstrate, and one that also `produces` would be building the
    substrate under a task that writes no source."""
    import jsonschema
    schema = json.loads((Path(deliver.__file__).resolve().parent.parent / "schemas"
                         / "plan-node.json").read_text(encoding="utf-8"))
    validator = jsonschema.Draft202012Validator(schema)
    task = {"kind": "task", "title": "Prove it", "summary": "The proof of one fact.",
            "objective": "The fact is decided by a test.", "criteria": ["one assertion"],
            "stands": ["src/orders/place.ts"], "implements": ["domain/sales/order"],
            "sources": ["intake/scope.md"]}
    assert list(validator.iter_errors(task)) == []
    assert list(validator.iter_errors({k: v for k, v in task.items() if k != "implements"}))
    assert list(validator.iter_errors(dict(task, produces=["package.json"])))


def test_the_substrate_barrier_is_named_because_no_edge_can_carry_it(delivery, work, root, target,
                                                                    sound_delivery, write_plan):
    """The one thing `waits on` cannot say. The task producing what every rule needs takes no
    dependency edge — an edge from every other task to it would be a fact somebody kept true by
    hand — so nothing in the graph shows that every other delivery stops before it writes."""
    front = json_front(work, "task/checkout/record-order")
    front["produces"] = ["package.json", "tsconfig.json"]
    write_plan("task/checkout/record-order", front)
    write_plan("task/checkout/tidy-logs", {
        "title": "Tidy logs", "summary": "Scaffolding the specification does not govern.",
        "objective": "The service logs through one configured logger.",
        "criteria": ["Every module logs through the configured logger."],
        "rationale": "The scope asked for it and no node holds it.",
    })
    (delivery / "implementation/checkout/record-order.md").unlink()
    (delivery / "proof/checkout/record-order.md").unlink()
    (target / "tsconfig.json").write_text("{}\n", encoding="utf-8")

    validator = deliver.contract()
    nodes, _ = deliver.collect(delivery, validator, deliver.pass_names())
    plan_nodes, _ = deliver.load_plan(work, root)
    report = deliver.outstanding_report(nodes, plan_nodes, target)
    assert "produces the substrate every other delivery waits on" in report, report
    assert "  package.json: ABSENT" in report, report
    assert "  tsconfig.json: stands" in report, \
        "existence is the whole of the question, and the half that stands is said too"
    assert "deliverable now: task/checkout/record-order —" in report, report
    assert "the task(s) building what the tree does not hold" in report, report
    assert "task/checkout/tidy-logs: no record" in report, \
        "the task is still outstanding and the report still says so"
    assert "deliverable now: task/checkout/record-order, task/checkout/tidy-logs" not in report, \
        "a task that waits on nothing still stops on an absent substrate, and the set says so"


def test_a_substrate_the_tree_already_holds_bars_nothing(delivery, work, root, target,
                                                         sound_delivery, write_plan):
    """`produces` is not a standing barrier: once the artifacts stand, the task is one task."""
    front = json_front(work, "task/checkout/record-order")
    front["produces"] = ["package.json"]
    write_plan("task/checkout/record-order", front)
    (delivery / "implementation/checkout/record-order.md").unlink()
    (delivery / "proof/checkout/record-order.md").unlink()
    (target / "package.json").write_text("{}\n", encoding="utf-8")

    validator = deliver.contract()
    nodes, _ = deliver.collect(delivery, validator, deliver.pass_names())
    plan_nodes, _ = deliver.load_plan(work, root)
    report = deliver.outstanding_report(nodes, plan_nodes, target)
    assert "produces the substrate" not in report, report
    assert "no record, nothing they wait on" in report, report


def test_the_outstanding_report_names_the_standard_this_root_remembers(delivery, work, root,
                                                                       target, sound_delivery,
                                                                       write_delivery,
                                                                       write_standard):
    """A delivery written against no rules and one written against rules nobody handed over
    produce the same clean output, and only the root can tell them apart."""
    write_delivery("implementation/checkout/record-order",
                   disclosed(delivery, work, write_standard()))
    repin_proof(delivery, write_delivery)
    validator = deliver.contract()
    nodes, _ = deliver.collect(delivery, validator, deliver.pass_names())
    plan_nodes, _ = deliver.load_plan(work, root)
    report = deliver.outstanding_report(nodes, plan_nodes, target)
    assert "standard.yaml (target app): pinned by 1 record(s)" in report
    assert "an invocation naming no standard now writes source" in report


# ------------------------------- what a record captured, and what it was allowed to install

def test_a_record_over_a_run_that_did_not_pass(delivery, work, root, target, sound_delivery,
                                               write_delivery, write_standard, run_dir):
    """The mirror of the review's rule, and the reason both exist. A review's run that passed is
    refused — there was no failure to diagnose. A delivery's run that failed is refused — the
    record claims what the run denied. Neither erases anything: the failed run keeps its directory,
    and the runner refuses to let a later one take its name."""
    run_dir("failed", "build")
    write_delivery("implementation/checkout/record-order",
                   disclosed(delivery, work, write_standard(), run="run/build"))
    repin_proof(delivery, write_delivery)
    said(problems_of(delivery, work, target, root), "run again under a name of its own")


def test_a_record_naming_a_run_the_runner_never_wrote(delivery, work, root, target, sound_delivery,
                                                      write_delivery, write_standard):
    (delivery / "run" / "build").mkdir(parents=True)
    write_delivery("implementation/checkout/record-order",
                   disclosed(delivery, work, write_standard(), run="run/build"))
    repin_proof(delivery, write_delivery)
    said(problems_of(delivery, work, target, root), "is not a run this framework captured")


def test_a_package_the_standard_does_not_authorize(delivery, work, root, target, sound_delivery,
                                                   write_delivery, write_standard, run_dir):
    """The allowlist is where a human's approval of a package lives — the only place it survives
    the session it was given in. A delivery that could install past it would make it decorative."""
    run_dir("passed", "build")
    write_delivery("implementation/checkout/record-order",
                   disclosed(delivery, work, write_standard(), run="run/build",
                             installed=["left-pad"]))
    repin_proof(delivery, write_delivery)
    said(problems_of(delivery, work, target, root), "which standard.yaml does not "
                                            "authorize")


def test_a_package_the_standard_authorizes(delivery, work, root, target, sound_delivery, write_delivery,
                                           write_standard, run_dir):
    run_dir("passed", "build")
    write_delivery("implementation/checkout/record-order",
                   disclosed(delivery, work, write_standard(), run="run/build",
                             installed=["pino"]))
    repin_proof(delivery, write_delivery)
    assert problems_of(delivery, work, target, root) == []


def test_packages_installed_against_no_standard_at_all(delivery, work, root, target, sound_delivery,
                                                       write_delivery):
    front = json_front(delivery, "implementation/checkout/record-order")
    front["installed"] = ["pino"]
    write_delivery("implementation/checkout/record-order", front)
    repin_proof(delivery, write_delivery)
    said(problems_of(delivery, work, target, root), "the names resolve against nothing")


def test_a_standard_that_declares_commands_is_owed_a_run(delivery, work, root, target, sound_delivery,
                                                         write_delivery, write_standard):
    """Source handed over having never been executed is the state this arrangement exists to end.
    A registry saying how the project is installed and checked is one whose delivery could be run,
    and a delivery that could be and was not is refused rather than reported."""
    front = json_front(delivery, "implementation/checkout/record-order")
    front["standard"] = write_standard()
    write_delivery("implementation/checkout/record-order", front)
    repin_proof(delivery, write_delivery)
    said(problems_of(delivery, work, target, root), "captured no run")


def without_commands() -> dict:
    """The fixture registry before it declared how the project is checked: the same rules, none
    of them decided by a tool, and no command."""
    from conftest import STANDARD
    earlier = {k: v for k, v in STANDARD.items() if k not in ("commands", "dependencies")}
    earlier["rules"] = [r for r in STANDARD["rules"] if r["decided_by"] == "reading"]
    return earlier


def test_a_step_declared_after_the_record_was_written_is_not_owed_by_it(
        delivery, work, root, target, sound_delivery, write_delivery, write_standard):
    """SPEC-007 R3. A record pins the registry it read; a step the registry declares later is
    owed by the records written later. Holding the earlier ones to it would refuse every record
    of a project the moment it declares how it is checked, and the project's only way past the
    refusal would be to withdraw the declaration."""
    front = json_front(delivery, "implementation/checkout/record-order")
    front["standard"] = write_standard(without_commands())
    write_delivery("implementation/checkout/record-order", front)
    repin_proof(delivery, write_delivery)
    assert problems_of(delivery, work, target, root) == [], "no command declared, nothing owed"

    write_standard()  # the registry gains install, lint and test; the record's pin stays
    deliver._STANDARDS.clear()  # one invocation reads a registry once; this is a second one
    problems = problems_of(delivery, work, target, root)
    assert not any("captured no run" in p for p in problems), problems


def test_a_record_written_after_the_step_was_declared_still_owes_it(
        delivery, work, root, target, sound_delivery, write_delivery, write_standard):
    """The exemption is the pin's, not the registry's: a record pinning the registry as it stands
    is held to every step it declares."""
    write_standard(without_commands())
    front = json_front(delivery, "implementation/checkout/record-order")
    front["standard"] = write_standard()
    write_delivery("implementation/checkout/record-order", front)
    repin_proof(delivery, write_delivery)
    said(problems_of(delivery, work, target, root), "captured no run")


def test_the_receipt_names_the_records_pinning_an_earlier_registry(
        delivery, work, root, target, sound_delivery, write_delivery, write_standard):
    """A record owed nothing because its registry moved is named, so the absence of a refusal
    over a record that captured no run is read and never silent."""
    front = json_front(delivery, "implementation/checkout/record-order")
    front["standard"] = write_standard(without_commands())
    write_delivery("implementation/checkout/record-order", front)
    repin_proof(delivery, write_delivery)
    write_standard()
    deliver._STANDARDS.clear()
    report = declared_report(delivery, work, root, target, "standard.yaml")
    assert ("target app: 1 record(s) pin an earlier version of standard.yaml "
            "(implementation/checkout/record-order)") in report, report
    assert "owes the run that version declared" in report


def with_lint(command: str) -> dict:
    """The fixture registry with its `lint` step declared under another command."""
    import copy
    later = copy.deepcopy(STANDARD)
    for step in later["commands"]:
        if step["step"] == "lint":
            step["command"] = command
    return later


def test_a_command_changed_after_the_record_was_written_is_not_held_against_its_run(
        delivery, work, root, target, sound_delivery, write_delivery, write_standard, run_dir):
    """SPEC-007 R3 over a command rather than a step. The plan is live, so a finding would be a
    refusal, never a receipt."""
    run_dir("passed", "build")
    write_delivery("implementation/checkout/record-order",
                   disclosed(delivery, work, write_standard(), run="run/build"))
    repin_proof(delivery, write_delivery)
    write_standard(with_lint("eslint ."))
    deliver._STANDARDS.clear()
    problems = problems_of(delivery, work, target, root)
    assert not any("where the registry declares" in p for p in problems), problems


def test_a_record_pinning_the_registry_as_it_stands_is_held_to_its_commands(
        delivery, work, root, target, sound_delivery, write_delivery, write_standard, run_dir):
    run_dir("passed", "build")
    write_delivery("implementation/checkout/record-order",
                   disclosed(delivery, work, write_standard(with_lint("eslint .")),
                             run="run/build"))
    repin_proof(delivery, write_delivery)
    said(problems_of(delivery, work, target, root),
         "run run/build step lint ran `true` where the registry declares `eslint .`")


def test_a_moved_registry_still_holds_the_run_to_the_target(
        delivery, work, root, target, sound_delivery, write_delivery, write_standard, run_dir,
        tmp_path):
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    run_dir("passed", "build", cwd=elsewhere)
    write_delivery("implementation/checkout/record-order",
                   disclosed(delivery, work, write_standard(), run="run/build"))
    repin_proof(delivery, write_delivery)
    write_standard(with_lint("eslint ."))
    deliver._STANDARDS.clear()
    said(problems_of(delivery, work, target, root),
         f"run run/build ran in {elsewhere}, not the target")


def test_what_each_kind_owes_differs_by_when_it_is_written(delivery, work, root, target, sound_delivery,
                                                           write_delivery, write_standard,
                                                           run_dir):
    """An implementation is written before any test exists, so it owes the checks that do not need
    one; a proof is written after, so it owes them all. A registry whose only command is the suite
    therefore owes the implementation nothing and the proof a run."""
    from conftest import STANDARD
    suite_only = {k: v for k, v in STANDARD.items() if k != "dependencies"}
    suite_only["rules"] = [r for r in STANDARD["rules"] if r["decided_by"] == "reading"]
    suite_only["commands"] = [{"step": "test", "command": "true", "timeout_seconds": 60,
                                "role": "suite"}]
    ref = write_standard(suite_only, name="suite-only.yaml")

    front = json_front(delivery, "implementation/checkout/record-order")
    front["standard"] = ref
    write_delivery("implementation/checkout/record-order", front)
    repin_proof(delivery, write_delivery)
    assert problems_of(delivery, work, target, root) == [], "the implementation owes no run here"

    proof = json_front(delivery, "proof/checkout/record-order")
    proof["standard"] = ref
    write_delivery("proof/checkout/record-order", proof)
    said(problems_of(delivery, work, target, root), "proof/checkout/record-order")

    run_dir("passed", "suite")
    proof["run"] = "run/suite"
    write_delivery("proof/checkout/record-order", proof)
    assert problems_of(delivery, work, target, root) == []


# ------------------------------------------------- every path has one anchor


def test_no_path_field_admits_an_absolute_path():
    """`produces`, `files[].path` and `reviewed[]` are compared to each other and to the
    registry's scopes by spelling, so all of them are stated against one anchor — the target
    source root — and an absolute path is refused at the contract, not discovered as a
    comparison that never matches."""
    from jsonschema import Draft202012Validator
    delivery = json.loads((REPO / "src/claude/schemas/delivery-node.json").read_text())
    plan_node = json.loads((REPO / "src/claude/schemas/plan-node.json").read_text())
    cases = {
        "files[].path": delivery["$defs"]["writtenFile"]["properties"]["path"],
        "reviewed[]": delivery["properties"]["reviewed"]["items"],
        "produces[]": plan_node["properties"]["produces"]["items"],
    }
    for name, schema in cases.items():
        judge = Draft202012Validator(schema)
        assert judge.is_valid("src/routes/case.ts"), f"{name} refuses an ordinary relative path"
        assert not judge.is_valid("/etc/passwd"), f"{name} admits an absolute path"


def test_the_written_file_path_states_its_anchor():
    """The anchor is load-bearing prose: three fields compare by spelling, and the contract is
    where the spelling's root is stated once."""
    delivery = json.loads((REPO / "src/claude/schemas/delivery-node.json").read_text())
    stated = delivery["$defs"]["writtenFile"]["properties"]["path"]["description"]
    assert "relative to the target source root" in stated.lower()


def test_a_record_answering_one_node_twice_is_refused(delivery, work, root, target,
                                                      sound_delivery, write_delivery):
    """The guard was here and nothing exercised it. It matters beyond the contradiction it names:
    `trace.py --bind-record --replace` folds a record's answers in order, so a record answering one
    node twice would have the second fold drop the first's files inside a single invocation. What
    keeps that from reaching the trace is this refusal, one script earlier."""
    front = yaml.safe_load(
        re.match(r"^---\n(.*?)\n---\n",
                 (delivery / "implementation/checkout/record-order.md").read_text(
                     encoding="utf-8"), re.S).group(1))
    front["nodes"] = front["nodes"] + [{
        "node": "domain/sales/order",
        "encoded_at": ["src/orders/place.ts"],
        "how": "said a second time, with a different reason"}]
    write_delivery("implementation/checkout/record-order", front)
    said(problems_of(delivery, work, target, root),
         "nodes answers for `domain/sales/order` 2 times")


# ------------------------------------------------------------- --contract (branch extraction)

def test_a_defs_branch_is_sliced_self_contained():
    """A `$defs` entry comes back as its own object, with an internal `$ref` inlined rather than
    left dangling — a slice that still pointed into the file it was sliced from would not be a
    slice."""
    schema = json.loads((REPO / "src/claude/schemas/delivery-node.json").read_text())
    sliced = deliver.contract_branch(schema, "finding")
    assert sliced["required"] == ["pass", "where", "evidence", "cost"]
    assert "$ref" not in json.dumps(sliced["properties"]["pass"])
    assert sliced["properties"]["pass"]["enum"] == ["coverage", "conformance", "failures",
                                                    "standard"]


def test_a_kind_branch_carries_only_what_that_kind_admits():
    """An `implementation` slice names the fields that kind's `propertyNames` enum allows, and no
    others — a reviewer handed this instead of the whole file cannot mistake a `proof`-only field
    for one of its own."""
    schema = json.loads((REPO / "src/claude/schemas/delivery-node.json").read_text())
    sliced = deliver.contract_branch(schema, "implementation")
    assert sliced["kind"] == "implementation"
    assert "task" in sliced["properties"] and "files" in sliced["properties"]
    assert "reviewed" not in sliced["properties"], \
        "reviewed belongs to the review kind, not implementation"


def test_an_unknown_branch_names_every_branch_that_exists():
    schema = json.loads((REPO / "src/claude/schemas/delivery-node.json").read_text())
    assert deliver.contract_branch(schema, "no-such-branch") is None
    branches = deliver.contract_branches(schema)
    assert "finding" in branches and "implementation" in branches


def test_contract_cli_prints_a_branch_and_refuses_an_unknown_one():
    import subprocess
    import sys
    script = REPO / "src/claude/bin/deliver.py"
    result = subprocess.run([sys.executable, "-B", str(script), "--contract", "coverageEntry"],
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    printed = json.loads(result.stdout)
    assert printed["properties"]["state"]["enum"] == \
        ["covered", "partial", "uncovered", "unauditable"]

    refused = subprocess.run([sys.executable, "-B", str(script), "--contract", "no-such-branch"],
                             capture_output=True, text=True)
    assert refused.returncode == 2
    assert "no-such-branch is not a branch of any contract this script slices" in refused.stderr
    assert "delivery-node.json:" in refused.stderr


def contract(*args: str) -> subprocess.CompletedProcess:
    import subprocess as _sp
    import sys as _sys
    return _sp.run([_sys.executable, "-B", str(REPO / "src/claude/bin/deliver.py"),
                    "--contract", *args], capture_output=True, text=True)


def test_contract_slices_the_registry_as_well_as_the_delivery_node():
    """A registry is the artifact a human authors by hand, and until this printed it the only
    home of what `commands[]` or a rule may declare was a file under the plugin's own schemas,
    which a person with the question had to know was there."""
    for branch, marker in (("command", "timeout_seconds"), ("rule", "decided_by"),
                           ("presupposition", "path"), ("dependency", "")):
        out = contract(branch)
        assert out.returncode == 0, f"--contract {branch}: {out.stderr}"
        assert out.stdout.strip().startswith("{"), f"--contract {branch} printed nothing"
        assert marker in out.stdout, f"--contract {branch} is not the registry's branch"
    proof = contract("proof")
    assert proof.returncode == 0 and "implementation" in proof.stdout


def test_contract_with_no_branch_lists_every_one_it_answers_for():
    """A caller who knows the flag and not the names is the ordinary case, and a refusal is a
    poor way to learn them."""
    out = contract()
    assert out.returncode == 0, out.stderr
    for name in ("delivery-node.json", "standard.json", "proof", "command"):
        assert name in out.stdout
    assert "plan.py --contract" in out.stdout, \
        "the index names where the other contracts are printed, or it is a dead end"


def test_an_unknown_branch_is_refused_naming_every_contract_sliced():
    out = contract("nosuchbranch")
    assert out.returncode == 2
    assert "delivery-node.json:" in out.stderr and "standard.json:" in out.stderr


def test_a_branch_carries_no_pointer_into_a_file_its_reader_was_not_given():
    """A slice is pasted whole into a delegation's prompt, so a `$ref` surviving in it points at
    a file that reader does not have — the exact problem `--contract` exists to remove. Draft
    2020-12 admits keywords beside a `$ref`, and a field written that way must inline all the
    same, with the siblings winning: they are the more specific statement."""
    import subprocess
    import sys
    script = REPO / "src/claude/bin/deliver.py"
    for branch in ("proof", "finding", "implementation", "review", "coverageEntry"):
        out = subprocess.run([sys.executable, "-B", str(script), "--contract", branch],
                             capture_output=True, text=True)
        assert out.returncode == 0, out.stderr
        assert "$ref" not in out.stdout, f"--contract {branch} leaves a dangling pointer"
    proof = subprocess.run([sys.executable, "-B", str(script), "--contract", "proof"],
                           capture_output=True, text=True).stdout
    assert "domain|rules|scenarios|contracts" in proof, \
        "`demonstrates` shares specNodeRef's shape; the slice has to carry it"
    assert "offered as the proof of" in proof, "the sibling description must survive the inline"


def test_contract_stands_alone():
    import subprocess
    import sys
    script = REPO / "src/claude/bin/deliver.py"
    combined = subprocess.run(
        [sys.executable, "-B", str(script), "--contract", "finding", "--check"],
        capture_output=True, text=True)
    assert combined.returncode == 2
    assert "--contract stands alone" in combined.stderr


# ------------------------------------------------------------- --standard --reading (item 2)

def test_reading_excludes_every_tool_decided_rule(target, write_standard):
    ref = write_standard()
    path = target / ref["at"]
    import subprocess
    import sys
    script = REPO / "src/claude/bin/deliver.py"
    result = subprocess.run(
        [sys.executable, "-B", str(script), "--standard", str(path), "--reading"],
        capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    printed = json.loads(result.stdout)
    ids = {r["id"] for r in printed}
    assert ids == {"ARC-01", "ARC-02", "TST-01"}, ids
    assert "PRH-01" not in ids, "a tool-decided rule reached a reading judgment"


def test_for_narrows_to_rules_whose_scope_the_named_paths_reach(target, write_standard):
    ref = write_standard()
    path = target / ref["at"]
    import subprocess
    import sys
    script = REPO / "src/claude/bin/deliver.py"
    result = subprocess.run(
        [sys.executable, "-B", str(script), "--standard", str(path), "--reading",
         "--for", "src/orders/place.ts"],
        capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    ids = {r["id"] for r in json.loads(result.stdout)}
    assert ids == {"ARC-01"}, \
        f"src/orders/place.ts is not under src/routes, so ARC-02 should not reach it: {ids}"


def test_for_over_several_paths_unions_what_each_reaches(target, write_standard):
    ref = write_standard()
    path = target / ref["at"]
    import subprocess
    import sys
    script = REPO / "src/claude/bin/deliver.py"
    result = subprocess.run(
        [sys.executable, "-B", str(script), "--standard", str(path), "--reading",
         "--for", "src/orders/place.ts", "--for", "src/routes/order.ts"],
        capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    ids = {r["id"] for r in json.loads(result.stdout)}
    assert ids == {"ARC-01", "ARC-02"}, ids


def test_for_without_reading_has_no_effect_and_is_refused():
    import subprocess
    import sys
    script = REPO / "src/claude/bin/deliver.py"
    result = subprocess.run(
        [sys.executable, "-B", str(script), "--standard", "whatever.yaml", "--for", "a.ts"],
        capture_output=True, text=True)
    assert result.returncode == 2
    assert "--for narrows --reading" in result.stderr


def test_reading_refuses_alongside_against():
    import subprocess
    import sys
    script = REPO / "src/claude/bin/deliver.py"
    result = subprocess.run(
        [sys.executable, "-B", str(script), "--standard", "whatever.yaml", "--reading",
         "--against", "."],
        capture_output=True, text=True)
    assert result.returncode == 2
    assert "--reading stands with --standard and --for at most" in result.stderr


# ------------------------------------------------ a review and its reconciliation record


def traced(target: Path) -> None:
    (target / "siegard-trace.json").write_text(json.dumps(
        {"specification": "specs", "bindings": []}) + "\n", encoding="utf-8")


def reconciliation_record(target: Path, name: str, files: list[str]) -> str:
    folder = target / "siegard-reconcile"
    folder.mkdir(exist_ok=True)
    front = {"contract_version": "siegard-reconcile/3", "title": name, "summary": "a review's",
             "target": "backend",
             "files": [{"path": p, "change": "written by the delivery"} for p in files],
             "nodes": []}
    (folder / f"{name}.md").write_text(
        "---\n" + yaml.safe_dump(front, sort_keys=False) + "---\n\n## What it is\n\nA review's fold.\n",
        encoding="utf-8")
    return f"siegard-reconcile/{name}.md"


def test_a_review_over_a_traced_target_naming_no_record_validates_and_is_receipted(
        delivery, work, root, target, sound_delivery, write_delivery):
    """Every review written before the field existed names none, and a field that became
    required would refuse a consumer's whole delivery root the day the framework updates. So the
    absence is said, never refused: the review judged the plan's nodes alone."""
    traced(target)
    write_delivery("review/first", review_front(work, root))
    assert problems_of(delivery, work, target, root) == []
    nodes, _ = deliver.collect(delivery, deliver.contract(), deliver.pass_names())
    receipt = deliver.unreconciled_reviews(nodes, target)
    assert len(receipt) == 1 and receipt[0].startswith("review/first: ")
    assert "judged the plan's nodes alone" in receipt[0]


def test_a_review_naming_its_record_draws_no_receipt(delivery, work, root, target, sound_delivery,
                                                     write_delivery):
    traced(target)
    front = review_front(work, root)
    front["reconciliation"] = reconciliation_record(target, "first", front["reviewed"])
    write_delivery("review/first", front)
    nodes, _ = deliver.collect(delivery, deliver.contract(), deliver.pass_names())
    assert deliver.unreconciled_reviews(nodes, target) == []


def test_a_review_over_an_untraced_target_owes_no_record(delivery, work, root, target,
                                                         sound_delivery, write_delivery):
    write_delivery("review/first", review_front(work, root))
    assert problems_of(delivery, work, target, root) == []
    nodes, _ = deliver.collect(delivery, deliver.contract(), deliver.pass_names())
    assert deliver.unreconciled_reviews(nodes, target) == [], \
        "nothing has been bound in this target, so there was no collateral to judge"


def test_the_named_record_holds_and_covers_the_reviewed_set(delivery, work, root, target,
                                                            sound_delivery, write_delivery):
    traced(target)
    front = review_front(work, root)
    front["reconciliation"] = reconciliation_record(target, "first", front["reviewed"])
    write_delivery("review/first", front)
    assert problems_of(delivery, work, target, root) == []


def test_a_record_over_a_different_file_set_judged_a_different_change(delivery, work, root, target,
                                                                      sound_delivery,
                                                                      write_delivery):
    traced(target)
    front = review_front(work, root)
    front["reconciliation"] = reconciliation_record(target, "first",
                                                    ["src/orders/place.ts", "src/orders/x.ts"])
    write_delivery("review/first", front)
    problems = problems_of(delivery, work, target, root)
    said(problems, "accounts for none of tests/place.spec.ts")
    said(problems, "accounts for src/orders/x.ts, which `reviewed` does not list")


def test_a_record_that_does_not_exist_is_refused(delivery, work, root, target, sound_delivery,
                                                 write_delivery):
    traced(target)
    front = review_front(work, root)
    front["reconciliation"] = "siegard-reconcile/first.md"
    write_delivery("review/first", front)
    said(problems_of(delivery, work, target, root), "does not exist")


def test_a_record_named_over_a_conformance_pass_that_did_not_run(delivery, work, root, target,
                                                                sound_delivery, write_delivery):
    front = review_front(work, root)
    set_pass(front, "conformance", missing="the specification root was not supplied")
    front["reconciliation"] = reconciliation_record(target, "first", front["reviewed"])
    write_delivery("review/first", front)
    said(problems_of(delivery, work, target, root),
         "`reconciliation` is present and the conformance pass did not run")


# ------------------------------------------------------------ the record's own target


def declare_targets(target: Path, **more: str) -> None:
    """Rewrite the target's project file to declare `app` (the fixture's root) plus the given
    keys, each a directory created under it — the shape of a project delivering into several
    target source roots from one delivery root."""
    import json
    import subprocess
    for path in more.values():
        (target / path).mkdir(parents=True, exist_ok=True)
    (target / "siegard.json").write_text(
        json.dumps({"targets": {"app": ".", **more}}), encoding="utf-8")
    # The project file is read at the target's git toplevel, the way trace.py reads it; a
    # consumer's targets all sit under one repository, and so do this fixture's.
    subprocess.run(["git", "init", "-q", str(target)], check=True, capture_output=True)


def second_target_record(home: Path, work: Path, write_delivery, **overrides) -> None:
    """The fixture plan's other task, delivered into a second target root `web` — its files, its
    standard and its key all spelled from that root."""
    import hashlib
    registry = home / "web" / "standard.yaml"
    # Only the suite step: an implementation record owes a run for every other step, and this
    # record's question is where its standard resolves, not whether it ran.
    registry.write_text(yaml.safe_dump({
        **{k: v for k, v in STANDARD.items() if k != "dependencies"},
        "commands": [STANDARD["commands"][2]],
        "rules": [r for r in STANDARD["rules"] if r["decided_by"] == "reading"]},
        sort_keys=False), encoding="utf-8")
    pin = "sha256:" + hashlib.sha256(registry.read_bytes()).hexdigest()
    write_delivery("implementation/checkout/bill-order", {
        "target": "web",
        "title": "Bill a recorded order",
        "summary": "The invoice raised once per recorded order.",
        "task": task_pin_of(work, "task/checkout/bill-order"),
        "standard": {"at": "standard.yaml", "pin": pin},
        "files": [{"path": "src/billing/bill.ts", "effect": "raises exactly one invoice"}],
        "criteria": [{"criterion": "Recording an order twice produces one invoice.",
                      "met": True, "how": "bill() is idempotent over the order_number"}],
        "nodes": [{"node": "domain/sales/invoice", "encoded_at": ["src/billing/bill.ts"],
                   "how": "the invoice's shape is what bill() persists"}],
        **overrides,
    })


def test_a_delivery_reaching_two_targets_validates_whole_under_either(
        delivery, work, root, target, sound_delivery, write_delivery):
    declare_targets(target, web="web")
    second_target_record(target, work, write_delivery)
    assert problems_of(delivery, work, target, root) == []
    assert problems_of(delivery, work, target / "web", root) == []


def test_a_record_is_resolved_at_its_own_target_and_never_the_invocations(
        delivery, work, root, target, sound_delivery, write_delivery):
    """The second record's standard exists only under `web`; spelled from there it resolves, and
    the invocation naming `app` changes nothing about that."""
    declare_targets(target, web="web")
    second_target_record(target, work, write_delivery)
    assert not (target / "standard.yaml").is_file()
    assert problems_of(delivery, work, target, root) == []


def test_a_target_the_project_does_not_declare(delivery, work, root, target, sound_delivery,
                                              write_delivery):
    declare_targets(target, web="web")
    second_target_record(target, work, write_delivery, target="mobile")
    problems = problems_of(delivery, work, target, root)
    said(problems, "implementation/checkout/bill-order: names target mobile, which siegard.json's "
                   "`targets` does not declare (declared: app, web)")


def test_a_record_without_a_target_is_refused_by_the_contract(
        delivery, work, root, target, sound_delivery, write_delivery):
    front = yaml.safe_load(
        (delivery / "implementation/checkout/record-order.md").read_text(encoding="utf-8")
        .split("---\n")[1])
    del front["target"]
    path = delivery / "implementation/checkout/record-order.md"
    path.write_text(f"---\n{yaml.safe_dump(front, sort_keys=False)}---\n"
                    + path.read_text(encoding="utf-8").split("---\n", 2)[2], encoding="utf-8")
    said(problems_of(delivery, work, target, root), "'target' is a required property")


def test_a_project_file_nobody_wrote_resolves_no_target(delivery, work, root, target,
                                                        sound_delivery):
    (target / "siegard.json").unlink()
    problems = problems_of(delivery, work, target, root)
    said(problems, f"no project file at {target / 'siegard.json'}")
    said(problems, "names target app, which siegard.json's `targets` does not declare "
                   "(declared: none)")


def test_a_standard_spelled_from_the_wrong_root_is_corrected_against_the_records_own_target(
        delivery, work, root, target, sound_delivery, write_delivery):
    """A record under `web` that spelled its registry from the repository around it — `web/…` —
    is told the spelling from its own root, not from the root the invocation named."""
    declare_targets(target, web="web")
    second_target_record(target, work, write_delivery)
    path = delivery / "implementation/checkout/bill-order.md"
    path.write_text(path.read_text(encoding="utf-8")
                    .replace("at: standard.yaml", "at: web/standard.yaml"), encoding="utf-8")
    (target / "web/web").mkdir()
    (target / "web/web/standard.yaml").write_bytes(b"")  # exists, so the ancestor walk is what
    (target / "web/web/standard.yaml").unlink()          # finds it — not a file under web/web
    problems = problems_of(delivery, work, target, root)
    said(problems, f"web/standard.yaml: does not resolve inside {target / 'web'}")
    said(problems, "from the target that is spelled `standard.yaml`")


def test_the_standards_receipt_says_which_target_pins_each(
        delivery, work, root, target, sound_delivery, write_delivery, write_standard):
    """Two roots may hold a registry under the same relative path; the receipt keeps them apart."""
    declare_targets(target, web="web")
    second_target_record(target, work, write_delivery)
    ref = write_standard()
    path = delivery / "implementation/checkout/record-order.md"
    front = yaml.safe_load(path.read_text(encoding="utf-8").split("---\n")[1])
    front["standard"] = ref
    body = path.read_text(encoding="utf-8").split("---\n", 2)[2]
    path.write_text(f"---\n{yaml.safe_dump(front, sort_keys=False)}---\n{body}", encoding="utf-8")
    validator = deliver.contract()
    nodes, found = deliver.collect(delivery, validator, deliver.pass_names())
    assert found == []
    receipt = deliver.standards_held(nodes, target)
    assert "standard.yaml (target app): pinned by 1 record(s)" in "\n".join(receipt)
    assert "standard.yaml (target web): pinned by 1 record(s)" in "\n".join(receipt)


def declared_report(delivery, work, root, target, standard):
    """`--outstanding`'s report over a root, after the project file declares `standard` for its
    one target — or declares nothing where it is `...`."""
    declared = {"targets": {"app": "."}}
    if standard is not ...:
        declared["standard"] = standard
    (target / "siegard.json").write_text(json.dumps(declared), encoding="utf-8")
    nodes, _ = deliver.collect(delivery, deliver.contract(), deliver.pass_names())
    plan_nodes, _ = deliver.load_plan(work, root)
    return deliver.outstanding_report(nodes, plan_nodes, target)


def test_records_pinning_no_standard_where_the_project_declares_one_are_reported(
        delivery, work, root, target, sound_delivery):
    report = declared_report(delivery, work, root, target, "standard.yaml")
    assert ("target app: 2 record(s) pin no standard while siegard.json declares standard.yaml"
            in report)
    assert "implementation/checkout/record-order" in report


def test_a_project_declaring_none_is_not_told_its_records_pin_none(
        delivery, work, root, target, sound_delivery):
    assert "pin no standard" not in declared_report(delivery, work, root, target, None)


def test_a_project_declaring_nothing_says_nothing_of_records_pinning_none(
        delivery, work, root, target, sound_delivery):
    assert "pin no standard" not in declared_report(delivery, work, root, target, ...)


def test_a_record_pinning_another_registry_than_the_declared_one_is_reported(
        delivery, work, root, target, sound_delivery, write_delivery, write_standard):
    write_delivery("implementation/checkout/record-order",
                   disclosed(delivery, work, write_standard()))
    repin_proof(delivery, write_delivery)
    report = declared_report(delivery, work, root, target, "other.yaml")
    assert "record(s) pin standard.yaml, not the other.yaml siegard.json declares" in report


def test_a_record_pinning_the_declared_registry_is_not_reported(
        delivery, work, root, target, sound_delivery, write_delivery, write_standard):
    write_delivery("implementation/checkout/record-order",
                   disclosed(delivery, work, write_standard()))
    repin_proof(delivery, write_delivery)
    report = declared_report(delivery, work, root, target, "standard.yaml")
    assert "record(s) pin standard.yaml, not the" not in report
    assert "implementation/checkout/record-order" not in report


def test_a_record_pinning_none_is_reported_and_never_refused(
        delivery, work, root, target, sound_delivery):
    """An invocation may name another registry on purpose, and a record written before a
    declaration changed is not wrong for having been written."""
    declared_report(delivery, work, root, target, "standard.yaml")
    assert problems_of(delivery, work, target, root) == []


# ------------------------------- a run is held to its commands and its directory, not its names


def test_a_step_run_under_another_command_than_the_registrys(delivery, work, root, target,
                                                             sound_delivery, write_delivery,
                                                             write_standard, run_dir):
    """A run whose `lint` passed says a step called lint exited 0; the rule `lint` decides needs
    the registry's lint to have — and the only thing tying the two is the command string the
    runner wrote beside the outcome. `--step lint="echo X"` validating is the name standing in
    for the command."""
    run_dir("passed", "build", commands={"lint": "echo X"})
    write_delivery("implementation/checkout/record-order",
                   disclosed(delivery, work, write_standard(), run="run/build"))
    repin_proof(delivery, write_delivery)
    said(problems_of(delivery, work, target, root),
         "run run/build step lint ran `echo X` where the registry declares `true`")


def test_a_command_is_compared_by_what_the_shell_reads(delivery, work, root, target,
                                                       sound_delivery, write_delivery,
                                                       write_standard, run_dir):
    """The runner records `shlex.join` of what it split; the registry spells the command by
    hand. A quoting difference is not a different command."""
    run_dir("passed", "build", commands={"lint": "'true'"})
    write_delivery("implementation/checkout/record-order",
                   disclosed(delivery, work, write_standard(), run="run/build"))
    repin_proof(delivery, write_delivery)
    assert problems_of(delivery, work, target, root) == []


def test_a_run_from_outside_the_target_is_refused(delivery, work, root, target, sound_delivery,
                                                  write_delivery, write_standard, run_dir,
                                                  tmp_path):
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    run_dir("passed", "build", cwd=elsewhere)
    write_delivery("implementation/checkout/record-order",
                   disclosed(delivery, work, write_standard(), run="run/build"))
    repin_proof(delivery, write_delivery)
    said(problems_of(delivery, work, target, root),
         f"run run/build ran in {elsewhere}, not the target")


def test_a_run_from_the_same_path_under_another_checkout_is_the_target(
        delivery, work, root, target, sound_delivery, write_delivery, run_dir, tmp_path):
    """A git worktree carries the whole tree at another toplevel, and the parallel route the
    module docstring describes captures every run there. The target is held by its path within
    the project, so a run from `<other checkout>/web` is a run in the target `web`."""
    import hashlib
    declare_targets(target, web="web")
    second_target_record(target, work, write_delivery)
    registry = target / "web" / "standard.yaml"
    front = json_front(delivery, "implementation/checkout/bill-order")
    data = yaml.safe_load(registry.read_text(encoding="utf-8"))
    data["commands"] = [{"step": "lint", "command": "true", "timeout_seconds": 60}]
    registry.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
    front["standard"] = {"at": "standard.yaml",
                         "pin": "sha256:" + hashlib.sha256(registry.read_bytes()).hexdigest()}
    front["run"] = "run/web-build"
    write_delivery("implementation/checkout/bill-order", front)
    worktree = tmp_path / "wt-bill-order" / "web"
    worktree.mkdir(parents=True)
    run_dir("passed", "web-build", steps=("lint",), cwd=worktree)
    assert problems_of(delivery, work, target, root) == []
    run_dir("passed", "web-build", steps=("lint",), cwd=tmp_path / "wt-bill-order")
    said(problems_of(delivery, work, target, root), "not the target")


def test_a_step_the_caller_added_beyond_the_registry_stands(delivery, work, root, target,
                                                            sound_delivery, write_delivery,
                                                            write_standard, run_dir):
    """The registry says what must run, not what may: a caller's own step under a name the
    registry does not declare is held to nothing."""
    run_dir("passed", "build", steps=("install", "lint", "smoke", "test"),
            commands={"smoke": "echo smoke"})
    write_delivery("implementation/checkout/record-order",
                   disclosed(delivery, work, write_standard(), run="run/build"))
    repin_proof(delivery, write_delivery)
    assert problems_of(delivery, work, target, root) == []


# ------------------------------------------------- a review over a registry declaring commands


def test_a_review_over_a_registry_declaring_commands_owes_a_run(delivery, work, root, target,
                                                                sound_delivery, write_delivery,
                                                                write_standard):
    """The review is the one run over the whole change. Over a registry that declares how the
    project is checked, a review naming no run read the change and never built it."""
    write_delivery("review/first", standard_review(work, root, write_standard()))
    said(problems_of(delivery, work, target, root),
         "declares the step(s) install, lint, test and this review captured no run")


def test_a_review_written_before_the_registry_declared_its_steps_owes_no_run(
        delivery, work, root, target, sound_delivery, write_delivery, write_standard):
    """SPEC-007 R3 holds a review as it holds a delivery's record: the steps it is held to are
    the ones the registry declared when the review was written."""
    write_delivery("review/first", standard_review(work, root, write_standard(without_commands())))
    assert problems_of(delivery, work, target, root) == []
    write_standard()
    deliver._STANDARDS.clear()
    problems = problems_of(delivery, work, target, root)
    assert not any("captured no run" in p for p in problems), problems


def test_a_review_records_its_green_run_and_the_failures_pass_says_it_passed(
        delivery, work, root, target, sound_delivery, write_delivery, write_standard, run_dir):
    """A run in which everything passed is the one case where the failures pass does not run,
    and the run is still recorded: the entry says the run passed, which is what was missing."""
    write_delivery("review/first", green_review(work, root, write_standard(), run_dir))
    assert problems_of(delivery, work, target, root) == []


def test_a_review_recording_a_red_run_it_did_not_read(delivery, work, root, target,
                                                      sound_delivery, write_delivery,
                                                      write_standard, run_dir):
    """A run that did not pass reported something, and the failures pass is what reads it."""
    run_dir("failed", "first")
    front = standard_review(work, root, write_standard(), run="run/first")
    set_pass(front, "failures", missing="no run was captured")
    write_delivery("review/first", front)
    said(problems_of(delivery, work, target, root),
         "run/first ended `failed` and the failures pass did not run")


def test_a_reviews_green_run_that_skipped_a_registry_step(delivery, work, root, target,
                                                          sound_delivery, write_delivery,
                                                          write_standard, run_dir):
    run_dir("passed", "first", steps=("install", "test"))
    front = standard_review(work, root, write_standard(), run="run/first")
    set_pass(front, "failures", missing="run/first passed; there was no failure to read")
    write_delivery("review/first", front)
    said(problems_of(delivery, work, target, root),
         "run/first passed having run only install, test; nothing decided the rules lint own")


def test_a_reviews_run_is_held_to_the_registrys_commands(delivery, work, root, target,
                                                         sound_delivery, write_delivery,
                                                         write_standard, run_dir):
    run_dir("passed", "first", commands={"test": "echo X"})
    front = standard_review(work, root, write_standard(), run="run/first")
    set_pass(front, "failures", missing="run/first passed; there was no failure to read")
    write_delivery("review/first", front)
    said(problems_of(delivery, work, target, root),
         "review/first: run run/first step test ran `echo X` where the registry declares `true`")


# ----------------------------------------------------- four prose stops, now refusals


def blocked_task(work: Path, delivery: Path, write_plan, write_delivery) -> None:
    """The fixture task with a standing blocking note, and its record repinned to it."""
    front = json_front(work, "task/checkout/record-order")
    write_plan("task/checkout/record-order", front,
               body="## What it is\nProse for a reader.\n\n## Notes\n"
                    "BLOCKING, from the specification — the criterion asserts an order with no "
                    "lines, which domain/sales/order refuses.\n")
    record = json_front(delivery, "implementation/checkout/record-order")
    record["task"] = task_pin_of(work, "task/checkout/record-order")
    write_delivery("implementation/checkout/record-order", record)
    repin_proof(delivery, write_delivery)


def test_a_record_over_a_blocked_task_is_refused(delivery, work, root, target, sound_delivery,
                                                 write_plan, write_delivery):
    """Writing source past a blocking note encodes the contradiction as though the business had
    decided it. The record is refused quoting the entry and naming both doors, the way the stale
    pin refusal hands its three ways out."""
    blocked_task(work, delivery, write_plan, write_delivery)
    found = problems_of(delivery, work, target, root)
    said(found, "whose ## Notes carries `BLOCKING, from the specification — the criterion "
                "asserts an order with no lines")
    said(found, "`/plan-work`, re-cutting the scope")
    said(found, "`/analyse`, amending the specification")


def test_a_review_over_fewer_files_than_its_tasks_records_wrote(delivery, work, root, target,
                                                                sound_delivery, write_delivery):
    """`reviewed` cut to one file derived before: every pass was clean over a set nobody
    delivered. The set is the caller's to state, and the validator holds it to the records."""
    write_delivery("review/first", review_front(work, root, reviewed=["src/orders/place.ts"],
                                                unpaired=[]))
    said(problems_of(delivery, work, target, root),
         "review/first: `reviewed` does not list tests/place.spec.ts, which "
         "proof/checkout/record-order says it wrote in `tests`")



def owed_review_lines(delivery: Path, work: Path, target: Path, root: Path) -> list[str]:
    validator = deliver.contract()
    nodes, _ = deliver.collect(delivery, validator, deliver.pass_names())
    plan_nodes, _ = deliver.load_plan(work, root)
    report = deliver.outstanding_report(nodes, plan_nodes, target)
    return [line for line in report.splitlines() if "owed a review" in line]


def test_a_review_written_before_its_task_wrote_another_file_is_owed_never_refused(
        delivery, work, root, target, sound_delivery, write_delivery):
    """«a task some review names and none answers as it stands is owed a review, and a review
    written before the task or its records changed is never refused for it» (SPEC-004 R22). A
    proof-only re-delivery writes a helper after the first review; the delivery holds together,
    the outstanding report names the review owed, and the second review that lists the helper
    settles it — while the first stays refused wherever it is the review being written."""
    write_delivery("review/first", review_front(work, root))
    proof = json_front(delivery, "proof/checkout/record-order")
    proof["files"] = [{"path": "tests/support/orders.ts", "effect": "builds a submitted order"}]
    write_delivery("proof/checkout/record-order", proof)
    (target / "tests/support").mkdir(parents=True, exist_ok=True)
    (target / "tests/support/orders.ts").write_text("export const order = {};\n", encoding="utf-8")

    assert problems_of(delivery, work, target, root, reviewing=set()) == []
    said(problems_of(delivery, work, target, root, derived=True),
         "review/first: `reviewed` does not list tests/support/orders.ts, which "
         "proof/checkout/record-order says it wrote in `files`")
    assert owed_review_lines(delivery, work, target, root) == [
        "task/checkout/record-order: owed a review — no review answers it as it stands: "
        "review/first does not list tests/support/orders.ts, which proof/checkout/record-order "
        "names"]

    write_delivery("review/again", review_front(work, root, reviewed=[
        "src/orders/place.ts", "tests/place.spec.ts", "tests/support/orders.ts"]))
    assert problems_of(delivery, work, target, root, reviewing=set()) == []
    assert problems_of(delivery, work, target, root, derived=True,
                       reviewing={"review/again"}) == []
    assert owed_review_lines(delivery, work, target, root) == [], \
        "one review answering the task as it stands is the whole of what the task is owed"


def test_a_path_deleted_or_outside_the_target_is_no_file_a_review_owes(
        delivery, work, root, target, sound_delivery, write_delivery):
    """«A path the records name that the target source root no longer holds — a file the delivery
    deleted — or that lies outside that root has no bytes a review reads: no review is held to
    list it, and the review's report names it as not read.» (SPEC-004 R22) The record names both
    as R16 asks; the review lists what the root holds, and neither `--review` nor `--outstanding`
    holds it to more — while a file the root does hold, left out, is still refused."""
    implementation = json_front(delivery, "implementation/checkout/record-order")
    implementation["files"] = [*implementation["files"],
                               {"path": "src/orders/legacy.ts", "effect": "deleted"},
                               {"path": "../CLAUDE.md", "effect": "names Node 24"}]
    write_delivery("implementation/checkout/record-order", implementation)
    repin_proof(delivery, write_delivery)
    assert not (target / "src/orders/legacy.ts").exists()
    write_delivery("review/first", review_front(work, root))

    assert problems_of(delivery, work, target, root, reviewing={"review/first"}) == []
    assert owed_review_lines(delivery, work, target, root) == []

    (target / "src/orders").mkdir(parents=True, exist_ok=True)
    (target / "src/orders/legacy.ts").write_text("export {};\n", encoding="utf-8")
    said(problems_of(delivery, work, target, root, derived=True, reviewing={"review/first"}),
         "review/first: `reviewed` does not list src/orders/legacy.ts, which "
         "implementation/checkout/record-order says it wrote in `files`")


def test_a_review_over_criteria_its_task_no_longer_states_is_owed_never_refused(
        delivery, work, root, target, sound_delivery, write_plan, write_delivery):
    """A re-plan rewords a reviewed task's criterion and the task is delivered again against it:
    the review answered the words it was handed, and is history. The task is owed a review, and
    the review being written is held to the criterion as it now reads."""
    write_delivery("review/first", review_front(work, root))
    reworded = "Submitting a valid order returns its order_number, once."
    task = json_front(work, "task/checkout/record-order")
    task["criteria"] = [reworded]
    write_plan("task/checkout/record-order", task)
    record = json_front(delivery, "implementation/checkout/record-order")
    record["task"] = task_pin_of(work, "task/checkout/record-order")
    record["criteria"][0]["criterion"] = reworded
    write_delivery("implementation/checkout/record-order", record)
    proof = json_front(delivery, "proof/checkout/record-order")
    proof["tests"][0]["proves"] = reworded
    write_delivery("proof/checkout/record-order", proof)
    repin_proof(delivery, write_delivery)

    assert problems_of(delivery, work, target, root, reviewing=set()) == []
    found = problems_of(delivery, work, target, root, derived=True)
    said(found, f"review/first: the review names a task stating the criterion `{reworded}`, and "
                f"coverage answers for no such criterion")
    said(found, "review/first: coverage answers for `Submitting a valid order returns its "
                "order_number.`, which no task this review names states")
    assert owed_review_lines(delivery, work, target, root) == [
        f"task/checkout/record-order: owed a review — no review answers it as it stands: "
        f"review/first answers no criterion `{reworded}`"]


def test_the_cli_holds_the_review_it_names_and_admits_the_rest(delivery, work, root, target,
                                                               sound_delivery, write_delivery):
    """`--review` names the review being written; without it every review is history, and with
    it the named one is held to its tasks as they stand. A name the delivery does not hold, or
    one beside the outstanding report, cannot run."""
    import subprocess
    import sys
    write_delivery("review/first", review_front(work, root, reviewed=["src/orders/place.ts"],
                                                unpaired=[]))
    derive_plan(work, root)

    def invoke(*args):
        return subprocess.run([sys.executable, "-B", str(REPO / "src/claude/bin/deliver.py"),
                               *args, str(delivery), str(work), str(target), str(root)],
                              capture_output=True, text=True)

    written = invoke()
    assert written.returncode == 0, written.stdout + written.stderr
    assert invoke("--check").returncode == 0, invoke("--check").stdout
    held = invoke("--check", "--review", "first")
    assert held.returncode == 1
    assert "review/first: `reviewed` does not list tests/place.spec.ts" in held.stdout
    absent = invoke("--check", "--review", "second")
    assert absent.returncode == 2 and "--review names review/second" in absent.stderr
    beside = invoke("--outstanding", "--review", "first")
    assert beside.returncode == 2 and "--review holds the review being written" in beside.stderr
    outstanding = invoke("--outstanding", "--scope", "task/checkout/record-order")
    assert outstanding.returncode == 0, outstanding.stdout + outstanding.stderr
    assert ("task/checkout/record-order: owed a review — no review answers it as it stands: "
            "review/first does not list tests/place.spec.ts, which proof/checkout/record-order "
            "names") in outstanding.stdout
    assert "every task in the scope has a record, and every record its proof" \
        in outstanding.stdout.splitlines(), \
        "an owed review bars no delivery, and the line a goal reads still stands"

def dependent(work: Path, write_delivery) -> None:
    write_delivery("implementation/checkout/bill-order", {
        "title": "Bill", "summary": "Raise the bill.",
        "task": task_pin_of(work, "task/checkout/bill-order"),
        "files": [{"path": "src/bill.ts", "effect": "bills"}],
        "criteria": [{"criterion": "Recording an order twice produces one invoice.",
                      "met": True, "how": "idempotent on order_number"}],
        "nodes": [{"node": "domain/sales/invoice", "how": "the invoice shape"}],
    })


def test_nothing_builds_on_a_dependency_nobody_proved(delivery, work, root, target,
                                                      sound_delivery, write_delivery):
    """An implementation without its proof is source nobody executed under a record saying it
    stands; a dependent written over it builds on a claim."""
    (delivery / "proof/checkout/record-order.md").unlink()
    dependent(work, write_delivery)
    said(problems_of(delivery, work, target, root),
         "builds on task/checkout/record-order, which is implemented and no proof record holds up")
    (delivery / "implementation/checkout/bill-order.md").unlink()
    validator = deliver.contract()
    nodes, _ = deliver.collect(delivery, validator, deliver.pass_names())
    plan_nodes, _ = deliver.load_plan(work, root)
    report = deliver.outstanding_report(nodes, plan_nodes, target)
    assert "task/checkout/bill-order: no record; waits on task/checkout/record-order" in report, \
        report
    assert "nothing that builds on it is deliverable until one does" in report, report


def test_a_substrate_delivered_alone_is_built_on_without_a_proof(delivery, work, root, target,
                                                                 sound_delivery, write_plan,
                                                                 write_delivery):
    """The exemption is `substrate_only`'s: a task that produced the artifacts every rule needs
    and wrote nothing a test can reach has no suite to prove, and holding it to one would hold it
    to the suite the registry held back."""
    write_plan("task/checkout/scaffold", {
        "title": "Scaffold", "summary": "Set the toolchain up.",
        "objective": "The project builds and its suite runs.",
        "criteria": ["The suite runs and reports."],
        "produces": ["package.json"],
        "rationale": "No base node governs the toolchain; the plan decided this cut itself."})
    bill = json_front(work, "task/checkout/bill-order")
    bill["depends_on"] = ["task/checkout/scaffold"]
    write_plan("task/checkout/bill-order", bill)
    (target / "package.json").write_text("{}\n", encoding="utf-8")
    write_delivery("implementation/checkout/scaffold", {
        "title": "Scaffold", "summary": "The toolchain this project builds with.",
        "task": task_pin_of(work, "task/checkout/scaffold"),
        "files": [{"path": "package.json", "effect": "declares the build and the suite"}],
        "criteria": [{"criterion": "The suite runs and reports.", "met": True,
                      "how": "the suite script runs the runner over the test tree"}]})
    dependent(work, write_delivery)
    assert problems_of(delivery, work, target, root) == []


def test_a_red_suite_attempt_the_proof_does_not_name(delivery, work, root, target,
                                                     sound_delivery, write_delivery, run_dir):
    """The diagnosis of a red attempt otherwise lives only in the conversation that made it. A
    reader meeting the run directory beside the proof is owed the sentence that says why."""
    run_dir("failed", "checkout-record-order-suite")
    run_dir("passed", "checkout-record-order-suite-2")
    found = problems_of(delivery, work, target, root)
    said(found, "proof/checkout/record-order: ## Notes names none of "
                "run/checkout-record-order-suite, which ran this task's suite and did not pass")
    assert not any("suite-2" in p for p in found), "the green attempt is owed nothing"
    front = json_front(delivery, "proof/checkout/record-order")
    write_delivery("proof/checkout/record-order", front,
                   body="## What it is\nProse for a reader.\n\n## Notes\n"
                        "run/checkout-record-order-suite failed at test: the fixture order "
                        "carried no order_number.\n")
    assert problems_of(delivery, work, target, root) == []


def test_another_tasks_suite_is_not_this_proofs(delivery, work, root, target, sound_delivery,
                                                run_dir):
    run_dir("failed", "checkout-record-order-again-suite")
    run_dir("failed", "checkout-bill-order-suite")
    assert problems_of(delivery, work, target, root) == []


# ------------------------------------------------ over a closed plan, receipts and not refusals


def test_the_six_findings_are_receipts_over_a_closed_plan(delivery, work, root, target,
                                                          sound_delivery, write_delivery,
                                                          run_dir):
    """A closed plan takes no further record, so a refusal there stops no writer. The finding is
    printed as a receipt and the exit stays what it was; a live plan is refused. The review's
    file set is held where `--review` names it as the review being written."""
    import subprocess
    import sys
    run_dir("failed", "checkout-record-order-suite")
    write_delivery("review/first", review_front(work, root, reviewed=["src/orders/place.ts"],
                                                unpaired=[]))
    script = REPO / "src/claude/bin/deliver.py"
    derive_plan(work, root)
    live = subprocess.run([sys.executable, "-B", str(script), "--review", "first", str(delivery), str(work),
                           str(target), str(root)], capture_output=True, text=True)
    assert live.returncode == 1
    assert "## Notes names none of run/checkout-record-order-suite" in live.stdout
    assert "`reviewed` does not list tests/place.spec.ts" in live.stdout

    (work / deliver.plan.CLOSURE_FILE).write_text("Closed.\n", encoding="utf-8")
    closed = subprocess.run([sys.executable, "-B", str(script), "--review", "first", str(delivery), str(work),
                             str(target)], capture_output=True, text=True)
    assert closed.returncode == 0, closed.stdout + closed.stderr
    assert closed.stdout.count("a receipt, never a refusal: the plan is closed") == 2, \
        closed.stdout
    assert "## Notes names none of run/checkout-record-order-suite" in closed.stdout
    assert "`reviewed` does not list tests/place.spec.ts" in closed.stdout
    checked = subprocess.run([sys.executable, "-B", str(script), "--check", "--review", "first", str(delivery),
                              str(work), str(target)], capture_output=True, text=True)
    assert checked.returncode == 0 and "a receipt, never a refusal" in checked.stdout


def test_a_live_proof_naming_a_test_the_target_does_not_hold_is_refused(delivery, work, root,
                                                                        target, sound_delivery):
    """«A proof's `tests` name files its target source root holds while its plan is live»
    (SPEC-004 R17): a test that moved is proved again, and the refusal names the path."""
    (target / "tests/place.spec.ts").rename(target / "tests/moved.spec.ts")
    found = problems_of(delivery, work, target, root)
    said(found, f"proof/checkout/record-order: names 1 test file(s) {target} does not hold — "
                f"tests/place.spec.ts; a proof answers the tests as they ran")
    assert any("--write-proof --replace" in p for p in found)
    (target / "tests/moved.spec.ts").rename(target / "tests/place.spec.ts")
    assert problems_of(delivery, work, target, root) == []


def test_a_closed_proof_naming_a_test_the_target_does_not_hold_is_a_receipt(delivery, work,
                                                                            root, target,
                                                                            sound_delivery):
    import subprocess
    import sys
    (target / "tests/place.spec.ts").unlink()
    derive_plan(work, root)
    (work / deliver.plan.CLOSURE_FILE).write_text("Closed.\n", encoding="utf-8")
    script = REPO / "src/claude/bin/deliver.py"
    derived = subprocess.run([sys.executable, "-B", str(script), str(delivery), str(work),
                              str(target)], capture_output=True, text=True)
    assert derived.returncode == 0, derived.stdout + derived.stderr
    checked = subprocess.run([sys.executable, "-B", str(script), "--check", str(delivery),
                              str(work), str(target)], capture_output=True, text=True)
    assert checked.returncode == 0, checked.stdout + checked.stderr
    assert ("proof/checkout/record-order: names 1 test file(s)" in checked.stdout
            and "a receipt, never a refusal: the plan is closed" in checked.stdout), checked.stdout


# ------------------------------------------------------------- findings counted by field


def test_a_kind_belongs_to_the_conformance_pass_and_nowhere_else(delivery, work, root, target,
                                                                 sound_delivery, write_delivery):
    """`kind` is the conformance judge's word, copied onto its finding so the record counts by
    where a repair would go. On another pass's finding it names a question that pass never
    asked. A conformance finding without it is a record written before the field existed, and
    the validator leaves that to `--findings` to count rather than refusing the root."""
    front = review_front(work, root)
    front["findings"] = [{"pass": "conformance", "file": "src/orders/place.ts",
                          "where": "line 3", "kind": "unstated",
                          "evidence": "return refuse('ORDER_TOTAL_INVALID')",
                          "cost": "the code became the home of the refusal code"},
                         {"pass": "conformance", "file": "src/orders/place.ts",
                          "where": "line 9",
                          "evidence": "// an order is refused when its total is zero",
                          "cost": "prose restates the node"}]
    write_delivery("review/first", front)
    assert problems_of(delivery, work, target, root) == []
    set_pass(front, "standard")
    front["standard"] = {"at": "standards/example.yaml", "pin": "0" * 64}
    front["findings"] = [{"pass": "standard", "file": "src/orders/place.ts", "where": "line 3",
                          "cites": "NAM-01", "kind": "restates",
                          "evidence": "const x = 1", "cost": "the name says nothing"}]
    write_delivery("review/first", front)
    said(problems_of(delivery, work, target, root), "states `kind` outside the conformance pass")


def test_findings_are_counted_by_the_fields_the_record_carries(tmp_path: Path):
    """The counts are a reading of the record and never of the evidence: pass, kind, rule, cause
    and file are fields, and a conformance finding with no `kind` is the record's own gap,
    counted apart rather than guessed into a group."""
    import subprocess
    import sys
    record = tmp_path / "review" / "first.md"
    record.parent.mkdir()
    front = {
        "target": "app", "title": "t", "summary": "s",
        "reviewed": ["src/a.ts", "src/b.ts", "tests/a.spec.ts"],
        "tasks": ["task/checkout/record-order"],
        "passes": [{"pass": "coverage"}, {"pass": "conformance"}, {"pass": "standard"},
                   {"pass": "failures"}],
        "findings": [
            {"pass": "conformance", "file": "src/a.ts", "where": "l1", "kind": "unstated",
             "evidence": "e", "cost": "c"},
            {"pass": "conformance", "file": "src/a.ts", "where": "l2", "kind": "unstated",
             "evidence": "e", "cost": "c"},
            {"pass": "conformance", "file": "src/b.ts", "where": "l3", "kind": "restates",
             "evidence": "e", "cost": "c"},
            {"pass": "conformance", "file": "src/b.ts", "where": "l4", "evidence": "e", "cost": "c"},
            {"pass": "standard", "file": "src/a.ts", "where": "l5", "cites": "MNT-03",
             "evidence": "e", "cost": "c"},
            {"pass": "standard", "file": "src/b.ts", "where": "l6", "cites": "MNT-03",
             "evidence": "e", "cost": "c"},
            {"pass": "standard", "file": "src/b.ts", "where": "l7", "cites": "TST-01",
             "evidence": "e", "cost": "c"},
            {"pass": "failures", "file": "tests/a.spec.ts", "where": "l8", "cause": "code",
             "evidence": "e", "cost": "c"},
        ],
    }
    record.write_text("---\n" + yaml.safe_dump(front, sort_keys=False) + "---\n## What it is\nP.\n\n"
                      "## Notes\nNone.\n", encoding="utf-8")
    done = subprocess.run([sys.executable, "-B", str(REPO / "src/claude/bin/deliver.py"),
                           "--findings", str(record)], capture_output=True, text=True)
    assert done.returncode == 0, done.stdout + done.stderr
    lines = done.stdout.splitlines()
    assert lines[0] == "first.md: 8 finding(s) over 3 reviewed file(s)"
    assert "  by pass: conformance 4, standard 3, failures 1" in lines
    assert "  conformance by kind: unstated 2, restates 1; 1 carrying no `kind`" in lines
    assert "  standard by rule cited: MNT-03 2, TST-01 1" in lines
    assert "  failures by cause: code 1" in lines
    assert "  by file: src/b.ts 4, src/a.ts 3, tests/a.spec.ts 1" in lines
    assert "never which route any takes" in done.stdout
    not_a_review = tmp_path / "implementation.md"
    not_a_review.write_text("---\ntitle: t\n---\n", encoding="utf-8")
    refused = subprocess.run([sys.executable, "-B", str(REPO / "src/claude/bin/deliver.py"),
                              "--findings", str(not_a_review)], capture_output=True, text=True)
    assert refused.returncode == 2 and "reads a review record" in refused.stderr


def test_findings_relay_every_disagreement_the_proofs_recorded(tmp_path: Path):
    """SPEC-004 R29: a disagreement the test author recorded under `contested` reaches the person
    whole, under its task, from the script — never as a reader's summary. A task with no proof
    relays nothing, and a proof that does not parse is named as not read."""
    import subprocess
    import sys
    root = tmp_path
    record = root / "review" / "first.md"
    record.parent.mkdir()
    tasks = ["task/checkout/record-order", "task/checkout/cancel-order",
             "task/checkout/substrate", "task/checkout/broken"]
    front = {"target": "app", "title": "t", "summary": "s", "reviewed": ["src/a.ts"],
             "tasks": tasks, "passes": [{"pass": "conformance"}], "findings": []}
    record.write_text("---\n" + yaml.safe_dump(front, sort_keys=False) + "---\nP.\n",
                      encoding="utf-8")
    contested = [{"what": "Events written earlier keep the deleted order's lines.",
                  "why": "The rule says nothing of it is kept; the earlier events carry it.\n"
                         "I believe this needs an explicit decision."},
                 {"what": "A second point.", "why": "A second reason."}]
    proofs = root / "proof" / "checkout"
    proofs.mkdir(parents=True)
    (proofs / "record-order.md").write_text(
        "---\n" + yaml.safe_dump({"title": "p", "contested": contested}, sort_keys=False)
        + "---\nP.\n", encoding="utf-8")
    (proofs / "cancel-order.md").write_text("---\ntitle: p\n---\nP.\n", encoding="utf-8")
    (proofs / "broken.md").write_text("---\ntitle: [unclosed\n---\nP.\n", encoding="utf-8")
    done = subprocess.run([sys.executable, "-B", str(REPO / "src/claude/bin/deliver.py"),
                           "--findings", str(record)], capture_output=True, text=True)
    assert done.returncode == 0, done.stdout + done.stderr
    out = done.stdout
    assert ("2 disagreement(s) the proofs recorded under `contested`, each the person's to "
            "settle — the review neither settles nor ranks them:") in out, out
    assert ("  task/checkout/record-order:\n"
            "    what: Events written earlier keep the deleted order's lines.\n"
            "    why: The rule says nothing of it is kept; the earlier events carry it.\n"
            "I believe this needs an explicit decision.") in out, "whole, never shortened"
    assert "    what: A second point.\n    why: A second reason." in out
    assert "cancel-order" not in out and "substrate" not in out, \
        "a proof with nothing contested, and a task with no proof, relay nothing"
    assert "task/checkout/broken: proof/checkout/broken.md does not parse" in out, out


def test_findings_print_nothing_more_where_no_proof_contests(tmp_path: Path):
    import subprocess
    import sys
    record = tmp_path / "review" / "first.md"
    record.parent.mkdir()
    front = {"target": "app", "title": "t", "summary": "s", "reviewed": ["src/a.ts"],
             "tasks": ["task/checkout/record-order"], "passes": [{"pass": "conformance"}],
             "findings": []}
    record.write_text("---\n" + yaml.safe_dump(front, sort_keys=False) + "---\nP.\n",
                      encoding="utf-8")
    done = subprocess.run([sys.executable, "-B", str(REPO / "src/claude/bin/deliver.py"),
                           "--findings", str(record)], capture_output=True, text=True)
    assert done.returncode == 0
    assert "disagreement" not in done.stdout
    assert done.stdout.rstrip().endswith("whether it takes one"), done.stdout


# ------------------------------------------------- the writers: records from a producer's return


IMPLEMENTATION_RETURN = {
    "title": "Record a placed order",
    "summary": "The entry point that persists a valid order.",
    "files": [{"path": "src/orders/place.ts",
               "effect": "persists a submitted order and answers with its order_number"}],
    "criteria": [{"criterion": "Submitting a valid order returns its order_number.",
                  "met": True,
                  "how": "place() returns the persisted order_number unchanged"}],
    "nodes": [{"node": "domain/sales/order",
               "encoded_at": ["src/orders/place.ts"],
               "how": "the order's identity and attributes are the shape place() persists"}],
    "inferences": [{"inferred": "an order with no line items is refused",
                    "from": "the order's total is the sum over its lines"}],
}

PROOF_RETURN = {
    "title": "Proof for recording a placed order",
    "summary": "What proves the recorded order.",
    "tests": [{"file": "tests/place.spec.ts",
               "name": "returns the order_number for a valid submission",
               "proves": "Submitting a valid order returns its order_number.",
               "fails_when": "place() answers with anything but the stored order_number"}],
}

TASK = "task/checkout/record-order"


def writer(*args) -> "subprocess.CompletedProcess":
    import subprocess
    import sys
    return subprocess.run([sys.executable, "-B", str(REPO / "src/claude/bin/deliver.py"),
                           *[str(a) for a in args]], capture_output=True, text=True)


def transcript_of(path: Path, *assistant_blocks: list[dict]) -> Path:
    """A delegation's transcript as the harness writes one: a user turn, then assistant turns."""
    entries = [{"type": "user", "message": {"role": "user", "content": "write the source"}}]
    entries += [{"type": "assistant", "message": {"role": "assistant", "content": blocks}}
                for blocks in assistant_blocks]
    path.write_text("".join(json.dumps(e) + "\n" for e in entries), encoding="utf-8")
    return path


def reply_of(path: Path, mapping: dict) -> Path:
    """A transcript whose final reply is the mapping as YAML, after a tool call it made earlier."""
    return transcript_of(path, [{"type": "tool_use", "name": "Read", "input": {}}],
                         [{"type": "text", "text": yaml.safe_dump(mapping, sort_keys=False)}])


def pin_line(done) -> str:
    return next(line.split()[1] for line in done.stdout.splitlines()
                if line.strip().startswith("pin "))


@pytest.fixture
def planned(root, work, sound_plan, delivery, target):
    """The fixture plan, derived, with an empty delivery root: what the writers meet on a first
    delivery."""
    derive_plan(work, root)
    return work / "task/checkout/record-order.md"


def test_the_implementation_writer_stamps_the_target_and_the_task_pin(
        tmp_path, planned, delivery, work, root, target):
    done = writer("--write-implementation", delivery, TASK, "--target", "app",
                  "--task-file", planned, "--from", reply_of(tmp_path / "a.jsonl",
                                                             IMPLEMENTATION_RETURN))
    assert done.returncode == 0, done.stdout + done.stderr
    written = delivery / "implementation/checkout/record-order.md"
    assert f"wrote {written}" in done.stdout
    front = json_front(delivery, "implementation/checkout/record-order")
    assert front["target"] == "app"
    assert front["task"] == task_pin_of(work, TASK), "the pin is the task file's own bytes"
    assert "standard" not in front and "run" not in front, \
        "a project naming no standard and capturing no run writes a record saying neither"
    assert front["inferences"] == IMPLEMENTATION_RETURN["inferences"], \
        "the producer's fields pass through as returned"
    body = written.read_text(encoding="utf-8").split("---\n", 2)[2]
    assert body == ("## What it is\nThe entry point that persists a valid order.\n\n"
                    "## Notes\nNone.\n"), "the body defaults to the summary and the literal None."
    assert pin_line(done) == deliver.pin_of(written), "the pin printed is the file's own"
    assert writer("--node", written, delivery).returncode == 0


def test_the_implementation_writer_refuses_a_criterion_the_task_does_not_state(
        tmp_path, planned, delivery, work, root, target):
    """The writer holds a record to the task it pins before it writes, as `--outstanding` does
    after: a criterion cut short in the return — a `#` the YAML read as a comment — is a record the
    next check refuses, so it is never written."""
    text = yaml.safe_dump(IMPLEMENTATION_RETURN, sort_keys=False).replace(
        "criterion: Submitting a valid order returns its order_number.",
        "criterion: Submitting a valid order returns its #order_number.")
    reply = transcript_of(tmp_path / "a.jsonl", [{"type": "tool_use", "name": "Read", "input": {}}],
                          [{"type": "text", "text": text}])
    done = writer("--write-implementation", delivery, TASK, "--target", "app",
                  "--task-file", planned, "--from", reply)
    assert done.returncode == 1, done.stdout + done.stderr
    assert ("criteria answers for `Submitting a valid order returns its`, which the task does not "
            "state") in done.stdout
    assert ("the task states the criterion `Submitting a valid order returns its order_number.`, "
            "and this record answers for no such criterion") in done.stdout
    assert not (delivery / "implementation/checkout/record-order.md").exists()


def test_the_pair_written_by_the_writers_holds_together_whole(tmp_path, planned, delivery, work,
                                                              root, target):
    assert writer("--write-implementation", delivery, TASK, "--target", "app",
                  "--task-file", planned, "--from", reply_of(tmp_path / "a.jsonl",
                                                             IMPLEMENTATION_RETURN)
                  ).returncode == 0
    done = writer("--write-proof", delivery, TASK, "--target", "app",
                  "--from", reply_of(tmp_path / "b.jsonl", PROOF_RETURN))
    assert done.returncode == 0, done.stdout + done.stderr
    front = json_front(delivery, "proof/checkout/record-order")
    assert front["implementation"] == deliver.pin_of(
        delivery / "implementation/checkout/record-order.md"), \
        "the proof pins the implementation record as it stands on disk"
    assert "task" not in front
    assert pin_line(done) == deliver.pin_of(delivery / "proof/checkout/record-order.md")
    assert problems_of(delivery, work, target, root, derived=True) == []


def test_the_writers_stamp_the_standard_and_the_run_and_write_the_notes_given(
        tmp_path, planned, delivery, work, root, target, write_standard, run_dir):
    ref = write_standard()
    run_dir("passed", "checkout-record-order-build", steps=("install", "lint"))
    run_dir("passed", "checkout-record-order-suite")
    done = writer("--write-implementation", delivery, TASK, "--target", "app",
                  "--task-file", planned, "--run", "run/checkout-record-order-build",
                  "--standard", "standard.yaml", "--standard-file", target / "standard.yaml",
                  "--what", "The entry point for a placed order.",
                  "--note", "The install step ran first; nothing was added to the manifest.",
                  "--note", "No rule was departed from.",
                  "--from", reply_of(tmp_path / "a.jsonl", IMPLEMENTATION_RETURN))
    assert done.returncode == 0, done.stdout + done.stderr
    front = json_front(delivery, "implementation/checkout/record-order")
    assert front["standard"] == ref, "the standard is its path from the target and its pin"
    assert front["run"] == "run/checkout-record-order-build"
    body = (delivery / "implementation/checkout/record-order.md").read_text(
        encoding="utf-8").split("---\n", 2)[2]
    assert body == ("## What it is\nThe entry point for a placed order.\n\n"
                    "## Notes\nThe install step ran first; nothing was added to the manifest.\n"
                    "No rule was departed from.\n")
    done = writer("--write-proof", delivery, TASK, "--target", "app",
                  "--run", "run/checkout-record-order-suite",
                  "--standard", "standard.yaml", "--standard-file", target / "standard.yaml",
                  "--from-text", (tmp_path / "proof.yaml").write_text(
                      yaml.safe_dump(PROOF_RETURN, sort_keys=False), encoding="utf-8")
                  and tmp_path / "proof.yaml")
    assert done.returncode == 0, done.stdout + done.stderr
    front = json_front(delivery, "proof/checkout/record-order")
    assert front["standard"] == ref and front["run"] == "run/checkout-record-order-suite"
    assert problems_of(delivery, work, target, root, derived=True) == []


def test_the_writer_reads_a_file_s_bytes_as_the_return(tmp_path, planned, delivery, work, root,
                                                       target):
    given = tmp_path / "return.yaml"
    given.write_text(yaml.safe_dump(IMPLEMENTATION_RETURN, sort_keys=False), encoding="utf-8")
    done = writer("--write-implementation", delivery, TASK, "--target", "app",
                  "--task-file", planned, "--from-text", given)
    assert done.returncode == 0, done.stdout + done.stderr
    assert json_front(delivery, "implementation/checkout/record-order")["files"] == \
        IMPLEMENTATION_RETURN["files"]


def test_an_empty_list_in_a_return_is_read_as_absent_and_said(tmp_path, planned, delivery,
                                                               work, root, target):
    """A list with nothing in it states nothing; refusing it sends a delegation back over no
    content, which is how returns came to be edited by hand to pass."""
    assert writer("--write-implementation", delivery, TASK, "--target", "app",
                  "--task-file", planned, "--from", reply_of(tmp_path / "a.jsonl",
                                                             IMPLEMENTATION_RETURN)
                  ).returncode == 0
    done = writer("--write-proof", delivery, TASK, "--target", "app", "--from",
                  reply_of(tmp_path / "b.jsonl", {**PROOF_RETURN, "divergences": [],
                                                  "contested": []}))
    assert done.returncode == 0, done.stdout + done.stderr
    assert "`contested: []` read as absent" in done.stdout
    front = json_front(delivery, "proof/checkout/record-order")
    assert "divergences" not in front and "contested" not in front


STANDING_FILE = "src/orders/place.ts"


def bind_standing(target: Path, root: Path, node: str) -> None:
    """Bind one node to the standing file through the trace's own writer."""
    import subprocess
    import sys
    done = subprocess.run([sys.executable, "-B", str(REPO / "src/claude/bin/trace.py"), "--bind",
                           str(target), str(root), node, STANDING_FILE],
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stdout + done.stderr


@pytest.fixture
def standing(tmp_path, target) -> Path:
    """A return for an implementation that stands at the standing file, and that file — in one
    repository holding the delivery root and the target, as a consumer's does, so the writer
    resolves the target's key from the project file at its toplevel."""
    import subprocess
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True, capture_output=True)
    (tmp_path / "siegard.json").write_text(json.dumps({"targets": {"app": "target"}}),
                                           encoding="utf-8")
    source = target / STANDING_FILE
    source.parent.mkdir(parents=True, exist_ok=True)
    source.write_text("export const place = () => 1\n", encoding="utf-8")
    mapping = {**IMPLEMENTATION_RETURN, "stands": [STANDING_FILE], "files": [],
               "nodes": [{"node": "domain/sales/order",
                          "how": "the order's identity is the shape place() persists"}]}
    given = tmp_path / "return.yaml"
    given.write_text(yaml.safe_dump(mapping, sort_keys=False), encoding="utf-8")
    return given


def write_standing(delivery, planned, standing) -> "subprocess.CompletedProcess":
    return writer("--write-implementation", delivery, TASK, "--target", "app",
                  "--task-file", planned, "--from-text", standing)


def test_a_record_that_stands_over_a_task_implementing_no_node_names_a_file_the_tree_lacks(
        planned, delivery, work, root, target, standing, write_plan):
    front = json_front(work, "task/checkout/record-order")
    front.pop("implements")
    front["rationale"] = "No base node governs this file; the plan decided this cut itself."
    write_plan("task/checkout/record-order", front)
    other = json_front(work, "task/checkout/bill-order")
    other["implements"] = sorted({*other["implements"], "domain/sales/order"})
    write_plan("task/checkout/bill-order", other)
    derive_plan(work, root)
    mapping = yaml.safe_load(standing.read_text(encoding="utf-8"))
    mapping.pop("nodes")
    mapping["stands"] = ["src/orders/nowhere.ts"]
    standing.write_text(yaml.safe_dump(mapping, sort_keys=False), encoding="utf-8")
    done = write_standing(delivery, planned, standing)
    assert done.returncode == 1 and "src/orders/nowhere.ts is no file" in done.stdout
    assert not (delivery / "implementation/checkout/record-order.md").exists()


def test_a_record_that_stands_over_a_task_implementing_no_node_is_written_without_reading_the_trace(
        planned, delivery, work, root, target, standing, write_plan):
    """«A task that implements no node is held to no binding: its record carries `stands` over the
    files that hold the fact and no `nodes`, and the writer reads no trace for it» (SPEC-004 R20):
    no binding was written for the file, and none is asked for."""
    front = json_front(work, "task/checkout/record-order")
    front.pop("implements")
    front["rationale"] = "No base node governs this file; the plan decided this cut itself."
    write_plan("task/checkout/record-order", front)
    other = json_front(work, "task/checkout/bill-order")
    other["implements"] = sorted({*other["implements"], "domain/sales/order"})
    write_plan("task/checkout/bill-order", other)
    derive_plan(work, root)
    mapping = yaml.safe_load(standing.read_text(encoding="utf-8"))
    mapping.pop("nodes")
    standing.write_text(yaml.safe_dump(mapping, sort_keys=False), encoding="utf-8")
    done = write_standing(delivery, planned, standing)
    assert done.returncode == 0, done.stdout + done.stderr
    written = json_front(delivery, "implementation/checkout/record-order")
    assert written["stands"] == [STANDING_FILE] and written["files"] == []
    assert "nodes" not in written


def test_a_record_that_stands_keeps_the_empty_file_list_its_contract_requires(
        planned, delivery, work, root, target, standing):
    """`files` is required on an implementation and holds nothing where it carries `stands`; the
    empty list is that statement, so it is not read as absent."""
    bind_standing(target, root, "domain/sales/order")
    done = write_standing(delivery, planned, standing)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "read as absent" not in done.stdout
    front = json_front(delivery, "implementation/checkout/record-order")
    assert front["files"] == [] and front["stands"] == [STANDING_FILE]


SECOND_STANDING_FILE = "src/orders/bill.ts"


def bind_file(target: Path, root: Path, node: str, path: str) -> None:
    """Bind one node to one file through the trace's own writer."""
    import subprocess
    import sys
    done = subprocess.run([sys.executable, "-B", str(REPO / "src/claude/bin/trace.py"), "--bind",
                           str(target), str(root), node, path],
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stdout + done.stderr


def two_standing(work, root, target, standing, write_plan, implements: list[str]) -> None:
    """The fixture task implementing `implements`, and a return standing at both standing files
    and answering each node."""
    front = json_front(work, "task/checkout/record-order")
    front["implements"] = implements
    write_plan("task/checkout/record-order", front)
    derive_plan(work, root)
    (target / SECOND_STANDING_FILE).write_text("export const bill = () => 1\n", encoding="utf-8")
    mapping = yaml.safe_load(standing.read_text(encoding="utf-8"))
    mapping["stands"] = [STANDING_FILE, SECOND_STANDING_FILE]
    mapping["nodes"] = [{"node": node, "how": "it stands at the standing files"}
                        for node in implements]
    standing.write_text(yaml.safe_dump(mapping, sort_keys=False), encoding="utf-8")


def test_a_record_that_stands_where_its_files_hold_its_nodes_between_them_is_written(
        planned, delivery, work, root, target, standing, write_plan):
    """«the files hold the implementation together, and no file need hold all of it» (SPEC-004
    R26): each node bound to one standing file, no file bound to both, and the record stands."""
    two_standing(work, root, target, standing, write_plan,
                 ["domain/sales/order", "domain/sales/invoice"])
    bind_file(target, root, "domain/sales/order", STANDING_FILE)
    bind_file(target, root, "domain/sales/invoice", SECOND_STANDING_FILE)
    done = write_standing(delivery, planned, standing)
    assert done.returncode == 0, done.stdout + done.stderr
    front = json_front(delivery, "implementation/checkout/record-order")
    assert front["stands"] == [STANDING_FILE, SECOND_STANDING_FILE]


def test_a_record_that_stands_where_a_node_is_bound_to_none_of_its_files_is_refused(
        planned, delivery, work, root, target, standing, write_plan):
    """«a node the task implements bound to no `stands` file ... makes the implementation not
    stand» (SPEC-004 R26)."""
    two_standing(work, root, target, standing, write_plan,
                 ["domain/sales/order", "domain/sales/invoice"])
    bind_file(target, root, "domain/sales/order", STANDING_FILE)
    bind_file(target, root, "domain/sales/order", SECOND_STANDING_FILE)
    done = write_standing(delivery, planned, standing)
    assert done.returncode == 1
    assert ("the trace binds domain/sales/invoice to no file `stands` names "
            f"({STANDING_FILE}, {SECOND_STANDING_FILE})") in done.stdout
    assert "domain/sales/order to no file" not in done.stdout
    assert not (delivery / "implementation/checkout/record-order.md").exists()


def stand_at_only(standing: Path, files: list[str]) -> None:
    mapping = yaml.safe_load(standing.read_text(encoding="utf-8"))
    mapping["stands"] = files
    standing.write_text(yaml.safe_dump(mapping, sort_keys=False), encoding="utf-8")


def test_a_node_bound_to_a_current_file_the_list_omits_is_answered_by_naming_that_file(
        planned, delivery, work, root, target, standing, write_plan):
    """«A node the task implements that the trace binds to a file whose binding is current is
    answered without a door: the refusal names that file, and the implementation stands where
    `stands` names it.» (SPEC-004 R20) No door is printed, and the list that adds the file is
    written."""
    two_standing(work, root, target, standing, write_plan,
                 ["domain/sales/order", "domain/sales/invoice"])
    bind_file(target, root, "domain/sales/order", STANDING_FILE)
    bind_file(target, root, "domain/sales/invoice", SECOND_STANDING_FILE)
    stand_at_only(standing, [STANDING_FILE])
    done = write_standing(delivery, planned, standing)
    assert done.returncode == 1
    assert (f"it binds domain/sales/invoice to {SECOND_STANDING_FILE}, each current"
            in done.stdout)
    assert "door:" not in done.stdout
    assert not (delivery / "implementation/checkout/record-order.md").exists()
    stand_at_only(standing, [STANDING_FILE, SECOND_STANDING_FILE])
    again = write_standing(delivery, planned, standing)
    assert again.returncode == 0, again.stdout + again.stderr


def test_a_node_bound_only_to_files_that_moved_has_the_ordinary_reconciliation_as_its_door(
        planned, delivery, work, root, target, standing, write_plan):
    """«A node bound only to files that moved has the ordinary reconciliation over those files as
    its door, and an adoption is the door only for a node the trace binds to no file.» (SPEC-004
    R20)"""
    two_standing(work, root, target, standing, write_plan,
                 ["domain/sales/order", "domain/sales/invoice"])
    bind_file(target, root, "domain/sales/order", STANDING_FILE)
    bind_file(target, root, "domain/sales/invoice", SECOND_STANDING_FILE)
    (target / SECOND_STANDING_FILE).write_text("export const bill = () => 2\n", encoding="utf-8")
    stand_at_only(standing, [STANDING_FILE])
    done = write_standing(delivery, planned, standing)
    assert done.returncode == 1
    assert f"it binds domain/sales/invoice only to {SECOND_STANDING_FILE}, each out of date" \
        in done.stdout
    assert f"door: /reconcile — files: {SECOND_STANDING_FILE}" in done.stdout
    assert "an adoption" not in done.stdout


def test_a_file_another_implemented_node_has_out_of_date_is_not_offered(
        planned, delivery, work, root, target, standing, write_plan):
    """The file named is one the same list can carry without a drift of its own."""
    two_standing(work, root, target, standing, write_plan,
                 ["domain/sales/order", "domain/sales/invoice"])
    bind_file(target, root, "domain/sales/order", STANDING_FILE)
    bind_file(target, root, "domain/sales/invoice", SECOND_STANDING_FILE)
    bind_file(target, root, "domain/sales/order", SECOND_STANDING_FILE)
    (target / SECOND_STANDING_FILE).write_text("export const bill = () => 2\n", encoding="utf-8")
    bind_file(target, root, "domain/sales/invoice", SECOND_STANDING_FILE)
    stand_at_only(standing, [STANDING_FILE])
    done = write_standing(delivery, planned, standing)
    assert done.returncode == 1
    assert "each current" not in done.stdout


def test_a_record_that_stands_over_a_file_bound_to_none_of_its_nodes_is_refused(
        planned, delivery, work, root, target, standing, write_plan):
    """«a `stands` file bound to no node the task implements ... makes the implementation not
    stand» (SPEC-004 R26), even where another node binds that file."""
    two_standing(work, root, target, standing, write_plan, ["domain/sales/order"])
    bind_file(target, root, "domain/sales/order", STANDING_FILE)
    bind_file(target, root, "domain/sales/invoice", SECOND_STANDING_FILE)
    done = write_standing(delivery, planned, standing)
    assert done.returncode == 1
    assert (f"the trace binds {SECOND_STANDING_FILE} to no node the task implements"
            in done.stdout)
    assert f"the trace binds {STANDING_FILE} to no node" not in done.stdout
    assert not (delivery / "implementation/checkout/record-order.md").exists()


def test_a_record_that_stands_where_the_trace_binds_its_node_to_nothing_is_refused(
        planned, delivery, work, root, target, standing):
    """«a node the task implements bound to no `stands` file ... makes the implementation not
    stand» (SPEC-004 R26)."""
    done = write_standing(delivery, planned, standing)
    assert done.returncode == 1
    assert (f"the trace binds domain/sales/order to no file `stands` names ({STANDING_FILE})"
            in done.stdout)
    assert not (delivery / "implementation/checkout/record-order.md").exists()


HELD_TEST_FILE = "tests/support/issuer.ts"


def declare_tests_and_stand_at(tmp_path: Path, target: Path, standing: Path,
                               files: list[str]) -> None:
    """The project declares every `.ts` under the target's `tests/` as a test, the test support
    file exists, and the return stands at `files`."""
    (tmp_path / "siegard.json").write_text(json.dumps(
        {"targets": {"app": "target"},
         "tests": {"app": [{"under": "tests", "suffix": ".ts", "nested": True}]}}),
        encoding="utf-8")
    held = target / HELD_TEST_FILE
    held.parent.mkdir(parents=True, exist_ok=True)
    held.write_text("export const refuse = (name: string) => { throw new Error(name) }\n",
                    encoding="utf-8")
    stand_at_only(standing, files)


def test_a_record_that_stands_at_a_declared_test_holding_an_unbound_node_is_a_deliverys(
        planned, delivery, work, root, target, standing, tmp_path):
    """«A node the task implements that the trace binds to no file, where a `stands` file is a
    declared test, has no adoption to bind it, since a declared test is never adopted as source:
    the record writer writes the record as a delivery's, the `stands` files under `files` and
    each node's `encoded_at` naming them, and the review that follows judges each pair the
    delivery's bind stamps.» (SPEC-004 R20) A source file beside the test goes with it."""
    declare_tests_and_stand_at(tmp_path, target, standing, [HELD_TEST_FILE, STANDING_FILE])
    done = write_standing(delivery, planned, standing)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "no adoption can bind it" in done.stdout and "door:" not in done.stdout
    front = json_front(delivery, "implementation/checkout/record-order")
    assert "stands" not in front
    assert [f["path"] for f in front["files"]] == [HELD_TEST_FILE, STANDING_FILE]
    assert front["nodes"][0]["encoded_at"] == [HELD_TEST_FILE, STANDING_FILE]


def test_a_record_that_stands_at_a_declared_test_where_the_trace_holds_its_node_still_stands(
        planned, delivery, work, root, target, standing, tmp_path):
    """Only a node bound to no file at all has no route: one bound elsewhere is answered by the
    refusal R20 already writes, and the record keeps `stands`."""
    declare_tests_and_stand_at(tmp_path, target, standing, [HELD_TEST_FILE])
    bind_standing(target, root, "domain/sales/order")
    done = write_standing(delivery, planned, standing)
    assert done.returncode == 1
    assert "no adoption can bind it" not in done.stdout
    assert f"it binds domain/sales/order to {STANDING_FILE}" in done.stdout


def test_a_record_that_stands_at_no_declared_test_still_hands_the_adoption(
        planned, delivery, work, root, target, standing, tmp_path):
    """Source an adoption can read keeps the adoption as its door, tests declared or not."""
    declare_tests_and_stand_at(tmp_path, target, standing, [STANDING_FILE])
    done = write_standing(delivery, planned, standing)
    assert done.returncode == 1 and "no adoption can bind it" not in done.stdout
    assert f"door: /reconcile, an adoption — files: {STANDING_FILE}" in done.stdout


def test_a_record_that_stands_over_a_file_changed_since_its_node_was_bound_is_refused(
        planned, delivery, work, root, target, standing):
    bind_standing(target, root, "domain/sales/order")
    (target / STANDING_FILE).write_text("export const place = () => 2\n", encoding="utf-8")
    done = write_standing(delivery, planned, standing)
    assert done.returncode == 1
    assert "code drift on domain/sales/order on src/orders/place.ts" in done.stdout
    assert f"/reconcile over {STANDING_FILE}" in done.stdout
    assert not (delivery / "implementation/checkout/record-order.md").exists()


def test_a_record_that_stands_over_a_node_moved_since_the_file_was_read_is_refused(
        planned, delivery, work, root, target, standing):
    bind_standing(target, root, "domain/sales/order")
    node = root / "domain/sales/order.md"
    node.write_text(node.read_text(encoding="utf-8").replace(
        "Prose for a reader.", "Prose restated for a reader.", 1), encoding="utf-8")
    done = write_standing(delivery, planned, standing)
    assert done.returncode == 1
    assert "moved drift on domain/sales/order" in done.stdout


def test_a_record_that_stands_is_written_where_only_another_nodes_binding_is_out_of_date(
        planned, delivery, work, root, target, standing):
    """«A binding of a node the task does not implement to one of those files is never that
    refusal» (SPEC-004 R26): the review that follows reads that binding."""
    bind_standing(target, root, "domain/sales/invoice")
    (target / STANDING_FILE).write_text("export const place = () => 2\n", encoding="utf-8")
    bind_standing(target, root, "domain/sales/order")
    done = write_standing(delivery, planned, standing)
    assert done.returncode == 0, done.stdout + done.stderr
    assert (delivery / "implementation/checkout/record-order.md").is_file()


def test_a_record_found_standing_over_nodes_the_trace_binds_nowhere_names_the_adoption(
        planned, delivery, work, root, target, standing, write_plan):
    """«the record writer refuses the record and names the reconciliation that would write them —
    an adoption over those files whose candidates are the task's nodes bound to none of them»
    (SPEC-004 R20). The productorder shape of 2026-11-06: two nodes bound to nothing, a delivery
    that then invented a change so the writer would admit a record. The door is printed whole, and
    once the adoption binds the candidates the same return is written."""
    two_standing(work, root, target, standing, write_plan,
                 ["domain/sales/order", "domain/sales/invoice"])
    done = write_standing(delivery, planned, standing)
    assert done.returncode == 1
    assert (f"door: /reconcile, an adoption — files: {STANDING_FILE} {SECOND_STANDING_FILE} — "
            f"candidates: domain/sales/order domain/sales/invoice") in done.stdout
    assert not (delivery / "implementation/checkout/record-order.md").exists()
    bind_file(target, root, "domain/sales/order", STANDING_FILE)
    bind_file(target, root, "domain/sales/invoice", SECOND_STANDING_FILE)
    done = write_standing(delivery, planned, standing)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "door:" not in done.stdout


def test_a_record_found_standing_with_one_node_unbound_names_only_that_candidate(
        planned, delivery, work, root, target, standing, write_plan):
    """The partymgmt shape of 2026-11-08: the files bound to the task's domain nodes and not to
    two of its rules. An ordinary reconciliation judges a file against the nodes already bound to
    it and could not bind the rules; the adoption names exactly the nodes bound nowhere."""
    two_standing(work, root, target, standing, write_plan,
                 ["domain/sales/order", "domain/sales/invoice"])
    bind_file(target, root, "domain/sales/order", STANDING_FILE)
    bind_file(target, root, "domain/sales/order", SECOND_STANDING_FILE)
    done = write_standing(delivery, planned, standing)
    assert done.returncode == 1
    assert (f"door: /reconcile, an adoption — files: {STANDING_FILE} {SECOND_STANDING_FILE} — "
            f"candidates: domain/sales/invoice") in done.stdout


def test_the_adoption_door_also_names_a_node_bound_to_files_the_stands_files_extend(
        planned, delivery, work, root, target, standing, write_plan):
    """«an adoption is the door only for a node the trace binds to no file» (SPEC-004 R20) holds
    for what makes the door; once an adoption is the door, a node bound to other files whose
    binding is current rides it, so a file that extends a set of files the node already holds is
    bound to it by the judges' reading instead of being answered by naming one of the others."""
    two_standing(work, root, target, standing, write_plan,
                 ["domain/sales/order", "domain/sales/invoice"])
    (target / "src/orders/other.ts").write_text("export const other = () => 1\n", encoding="utf-8")
    bind_file(target, root, "domain/sales/invoice", "src/orders/other.ts")
    done = write_standing(delivery, planned, standing)
    assert done.returncode == 1
    assert (f"door: /reconcile, an adoption — files: {STANDING_FILE} {SECOND_STANDING_FILE} — "
            f"candidates: domain/sales/order domain/sales/invoice") in done.stdout
    assert "each current: name at least one of them in `stands`" in done.stdout


def test_a_node_an_adoption_over_the_same_files_left_held_by_none_is_not_offered_again(
        planned, delivery, work, root, target, standing, write_plan):
    """«A node the adoption leaves bound to none of the files is a stop, and the person's»
    (SPEC-004 R20): the adoption already read it, so the writer names that and hands no door."""
    import subprocess
    two_standing(work, root, target, standing, write_plan,
                 ["domain/sales/order", "domain/sales/invoice"])
    bind_file(target, root, "domain/sales/order", STANDING_FILE)
    top = subprocess.run(["git", "-C", str(target), "rev-parse", "--show-toplevel"],
                         capture_output=True, text=True, check=True).stdout.strip()
    record = Path(top) / "siegard-reconcile" / "adopt-orders.md"
    record.parent.mkdir(exist_ok=True)
    record.write_text(yaml.safe_dump({
        "adopted": True,
        "files": [{"path": STANDING_FILE}, {"path": SECOND_STANDING_FILE}],
        "unheld": [{"node": "domain/sales/invoice", "how": "every judge answered `nowhere`"}],
    }), encoding="utf-8")
    record.write_text("---\n" + record.read_text(encoding="utf-8") + "---\n", encoding="utf-8")
    done = write_standing(delivery, planned, standing)
    assert done.returncode == 1
    assert "door:" not in done.stdout
    assert ("the adoption siegard-reconcile/adopt-orders.md over those files read it and no file "
            "holds it") in done.stdout
    assert not (delivery / "implementation/checkout/record-order.md").exists()


def test_a_record_found_standing_over_a_moved_binding_names_an_ordinary_reconciliation(
        planned, delivery, work, root, target, standing):
    """«or an ordinary one where every node is bound and a binding moved» (SPEC-004 R20)."""
    bind_standing(target, root, "domain/sales/order")
    (target / STANDING_FILE).write_text("export const place = () => 2\n", encoding="utf-8")
    done = write_standing(delivery, planned, standing)
    assert done.returncode == 1
    assert f"door: /reconcile — files: {STANDING_FILE}" in done.stdout
    assert "an adoption" not in done.stdout


def test_a_stands_file_bound_to_no_node_of_the_task_hands_no_door(
        planned, delivery, work, root, target, standing, write_plan):
    """A file the trace binds to no node the task implements is no `stands` file: the return
    answers again without it, and no reconciliation is handed for it."""
    two_standing(work, root, target, standing, write_plan, ["domain/sales/order"])
    bind_file(target, root, "domain/sales/order", STANDING_FILE)
    bind_file(target, root, "domain/sales/invoice", SECOND_STANDING_FILE)
    done = write_standing(delivery, planned, standing)
    assert done.returncode == 1
    assert "door:" not in done.stdout


def test_a_return_read_from_a_rendered_notification_is_refused(tmp_path, planned, delivery):
    """The notification that relays a reply renders it, and `>` becomes `&gt;`; a record written
    from that text names tests the suite does not hold."""
    rendered = yaml.safe_dump(IMPLEMENTATION_RETURN, sort_keys=False).replace(
        "persists", "persists &gt; ")
    given = tmp_path / "rendered.yaml"
    given.write_text(rendered, encoding="utf-8")
    done = writer("--write-implementation", delivery, TASK, "--target", "app",
                  "--task-file", planned, "--from-text", given)
    assert done.returncode == 1
    assert "&gt;" in done.stdout and "Name the transcript with --from" in done.stdout
    assert not (delivery / "implementation/checkout/record-order.md").exists()


def test_a_return_file_named_as_a_transcript_points_to_from_text(tmp_path, planned, delivery):
    """`--from` reads a subagent's transcript. A file holding the return itself, named there, is
    refused with the flag that reads it; a transcript that is one keeps the transcript's own
    refusal."""
    given = tmp_path / "return.yaml"
    given.write_text(yaml.safe_dump(IMPLEMENTATION_RETURN, sort_keys=False), encoding="utf-8")
    done = writer("--write-implementation", delivery, TASK, "--target", "app",
                  "--task-file", planned, "--from", given)
    assert done.returncode != 0
    said = done.stdout + done.stderr
    assert "holds no assistant message" in said
    assert "read with --from-text, not --from" in said
    transcript = tmp_path / "agent.jsonl"
    transcript.write_text('{"type": "user", "message": {"role": "user", "content": "go"}}\n',
                          encoding="utf-8")
    done = writer("--write-implementation", delivery, TASK, "--target", "app",
                  "--task-file", planned, "--from", transcript)
    said = done.stdout + done.stderr
    assert "holds no assistant message" in said and "--from-text" not in said
    assert not (delivery / "implementation/checkout/record-order.md").exists()


def test_a_return_that_does_not_parse_goes_back_to_its_producer(tmp_path, planned, delivery):
    """`files` is a list in the contract: its line alone does not say what `a: b` was meant to
    be, so nothing is quoted and the producer answers again."""
    given = tmp_path / "broken.yaml"
    given.write_text("title: Record a placed order\nfiles: a: b\n", encoding="utf-8")
    done = writer("--write-implementation", delivery, TASK, "--target", "app",
                  "--task-file", planned, "--from-text", given)
    assert done.returncode == 1
    assert "never repaired by hand" in done.stdout
    assert "read quoted whole" not in done.stdout


def colon_in_text(mapping: dict) -> str:
    """The return as a producer writes it when code it quotes holds `: ` and it leaves the value
    plain: the shape that broke 151 replies in the consumers' transcripts."""
    text = yaml.safe_dump(mapping, sort_keys=False, width=1000)
    return text.replace("how: place() returns the persisted order_number unchanged",
                        "how: place() returns { order_number: stored } unchanged").replace(
        "proves: Submitting a valid order returns its order_number.",
        'proves: "Submitting a valid order returns its order_number." The answer reads '
        '{ order_number: stored }.')


def test_a_text_value_holding_a_colon_is_read_quoted_and_said(tmp_path, planned, delivery,
                                                              work, root, target):
    """«Where it does not parse, each line whose key the record's contract types as a string, and
    whose single-line value does not stand alone as a string, has that value quoted whole, and
    the return is read again; the writer names each line it quoted and repairs nothing else.»
    (SPEC-004 R27)"""
    text = colon_in_text(IMPLEMENTATION_RETURN)
    with pytest.raises(yaml.YAMLError):
        yaml.safe_load(text)
    given = tmp_path / "implementation.yaml"
    given.write_text(text, encoding="utf-8")
    done = writer("--write-implementation", delivery, TASK, "--target", "app",
                  "--task-file", planned, "--from-text", given)
    assert done.returncode == 0, done.stdout + done.stderr
    line = 1 + text.split("\n").index(
        "  how: place() returns { order_number: stored } unchanged")
    assert f"the value on line(s) {line} held `: `" in done.stdout
    assert "read quoted whole" in done.stdout
    front = json_front(delivery, "implementation/checkout/record-order")
    assert front["criteria"][0]["how"] == "place() returns { order_number: stored } unchanged"
    assert front["nodes"] == IMPLEMENTATION_RETURN["nodes"], "every other value is as returned"
    proof = tmp_path / "proof.yaml"
    proof.write_text(colon_in_text(PROOF_RETURN), encoding="utf-8")
    done = writer("--write-proof", delivery, TASK, "--target", "app", "--from-text", proof)
    assert done.returncode == 0, done.stdout + done.stderr
    assert json_front(delivery, "proof/checkout/record-order")["tests"][0]["proves"] == (
        '"Submitting a valid order returns its order_number." The answer reads '
        '{ order_number: stored }.')
    assert problems_of(delivery, work, target, root, derived=True) == []


def test_a_return_that_parses_is_read_as_written(tmp_path, planned, delivery):
    """Nothing is quoted in a return that parses: a value that stands alone is the producer's,
    whatever it holds."""
    mapping = {**IMPLEMENTATION_RETURN, "summary": "'quoted: as the producer chose'"}
    given = tmp_path / "return.yaml"
    given.write_text(yaml.safe_dump(mapping, sort_keys=False), encoding="utf-8")
    done = writer("--write-implementation", delivery, TASK, "--target", "app",
                  "--task-file", planned, "--from-text", given)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "read quoted whole" not in done.stdout
    assert json_front(delivery, "implementation/checkout/record-order")["summary"] == \
        "'quoted: as the producer chose'"


@pytest.mark.parametrize("tail, refusal", [
    ("</invoke>\n", "never repaired by hand"),
    ("Wait: the mapping above is wrong. Corrected mapping below.\n", "'Wait'"),
])
def test_text_after_the_mapping_is_refused_though_a_value_was_quoted(tmp_path, planned,
                                                                      delivery, tail, refusal):
    """«A return that still does not parse, that opens with a code fence, or that carries text
    before or after its mapping is refused, and the producer answers again.» (SPEC-004 R27) A
    tail that parses once quoted reads as a key the contract does not admit, and is refused
    naming it."""
    given = tmp_path / "return.yaml"
    given.write_text(colon_in_text(IMPLEMENTATION_RETURN) + tail, encoding="utf-8")
    done = writer("--write-implementation", delivery, TASK, "--target", "app",
                  "--task-file", planned, "--from-text", given)
    assert done.returncode == 1
    assert refusal in done.stdout, done.stdout
    assert not (delivery / "implementation/checkout/record-order.md").exists()


def test_a_second_mapping_after_the_first_is_refused_once_quoted(tmp_path, planned, delivery):
    """A reply holding two mappings, one key given twice, is two answers: the second reading
    refuses the key given twice rather than keep the last."""
    text = colon_in_text(IMPLEMENTATION_RETURN)
    given = tmp_path / "return.yaml"
    given.write_text(text + text.replace("Record a placed order", "Record an order"),
                     encoding="utf-8")
    done = writer("--write-implementation", delivery, TASK, "--target", "app",
                  "--task-file", planned, "--from-text", given)
    assert done.returncode == 1
    assert "never repaired by hand" in done.stdout


def test_lines_inside_a_block_scalar_are_left_as_written():
    text = ("title: t\nsummary: >-\n  how: a: b\n  stays: x: y\ncriteria:\n"
            "  - criterion: c\n    met: true\n    how: a { k: v } b\n")
    repaired, quoted = deliver.quoted_text_values(text, deliver.text_keys("implementation"))
    assert quoted == [8]
    assert yaml.safe_load(repaired)["summary"] == "how: a: b stays: x: y"
    assert yaml.safe_load(repaired)["criteria"][0]["how"] == "a { k: v } b"


def test_the_text_keys_are_the_contracts_strings():
    """Read from the contract, never listed here: a key the contract retypes leaves the set."""
    keys = deliver.text_keys("implementation")
    assert {"how", "effect", "inferred", "from", "summary", "title"} <= keys
    assert not {"files", "criteria", "met", "encoded_at", "nodes"} & keys
    assert {"proves", "fails_when", "name"} <= deliver.text_keys("proof")


def test_a_return_opening_with_a_fence_is_refused_and_nothing_is_written(tmp_path, planned,
                                                                         delivery):
    fenced = "```yaml\n" + yaml.safe_dump(IMPLEMENTATION_RETURN, sort_keys=False) + "```\n"
    transcript = transcript_of(tmp_path / "a.jsonl", [{"type": "text", "text": fenced}])
    done = writer("--write-implementation", delivery, TASK, "--target", "app",
                  "--task-file", planned, "--from", transcript)
    assert done.returncode == 1, done.stdout + done.stderr
    assert "the return opens with a code fence" in done.stdout
    assert not (delivery / "implementation/checkout/record-order.md").exists()
    given = tmp_path / "return.yaml"
    given.write_text(fenced, encoding="utf-8")
    done = writer("--write-implementation", delivery, TASK, "--target", "app",
                  "--task-file", planned, "--from-text", given)
    assert done.returncode == 1 and "opens with a code fence" in done.stdout


def test_the_implementation_writer_reads_a_delivered_hand_back(tmp_path, planned, delivery):
    """The writers read a return through the same reader a saved return goes through, so a
    producer that answers by hand-back is written from the call's `message`."""
    transcript = tmp_path / "a.jsonl"
    entries = [{"type": "user", "message": {"role": "user", "content": "write the source"}},
               {"type": "assistant", "message": {"role": "assistant", "content": [
                   {"type": "tool_use", "id": "hand", "name": "SubagentHandback",
                    "input": {"message": yaml.safe_dump(IMPLEMENTATION_RETURN,
                                                        sort_keys=False)}}]}},
               {"type": "user", "message": {"role": "user", "content": [
                   {"type": "tool_result", "tool_use_id": "hand", "content": "delivered"}]},
                "toolUseResult": {"success": True, "message": "Report delivered to your caller."}}]
    transcript.write_text("".join(json.dumps(e) + "\n" for e in entries), encoding="utf-8")
    done = writer("--write-implementation", delivery, TASK, "--target", "app",
                  "--task-file", planned, "--from", transcript)
    assert done.returncode == 0, done.stdout + done.stderr
    front = json_front(delivery, "implementation/checkout/record-order")
    assert front["inferences"] == IMPLEMENTATION_RETURN["inferences"]


def test_a_transcript_ending_in_a_tool_call_is_refused(tmp_path, planned, delivery):
    transcript = transcript_of(tmp_path / "a.jsonl",
                               [{"type": "text", "text": "reading"},
                                {"type": "tool_use", "name": "Read", "input": {}}])
    done = writer("--write-implementation", delivery, TASK, "--target", "app",
                  "--task-file", planned, "--from", transcript)
    assert done.returncode == 2
    assert "has not answered yet" in done.stderr
    assert not (delivery / "implementation/checkout/record-order.md").exists()


@pytest.mark.parametrize("key,value", [("target", "app"), ("task", "sha256:" + "0" * 64),
                                       ("run", "run/first"),
                                       ("standard", {"at": "standard.yaml",
                                                     "pin": "sha256:" + "0" * 64})])
def test_a_return_carrying_a_key_the_caller_stamps_is_refused_naming_it(tmp_path, planned,
                                                                        delivery, key, value):
    done = writer("--write-implementation", delivery, TASK, "--target", "app",
                  "--task-file", planned, "--from", reply_of(tmp_path / "a.jsonl",
                                                             {**IMPLEMENTATION_RETURN,
                                                              key: value}))
    assert done.returncode == 1, done.stdout + done.stderr
    assert f"the return carries `{key}`, which the caller stamps" in done.stdout
    assert not (delivery / "implementation/checkout/record-order.md").exists()


def test_a_proof_return_carrying_the_implementation_pin_is_refused(tmp_path, planned, delivery):
    assert writer("--write-implementation", delivery, TASK, "--target", "app",
                  "--task-file", planned, "--from", reply_of(tmp_path / "a.jsonl",
                                                             IMPLEMENTATION_RETURN)
                  ).returncode == 0
    done = writer("--write-proof", delivery, TASK, "--target", "app",
                  "--from", reply_of(tmp_path / "b.jsonl",
                                     {**PROOF_RETURN, "implementation": "sha256:" + "0" * 64}))
    assert done.returncode == 1
    assert "the return carries `implementation`, which the caller stamps" in done.stdout


def test_a_return_the_contract_refuses_writes_nothing(tmp_path, planned, delivery):
    done = writer("--write-implementation", delivery, TASK, "--target", "app",
                  "--task-file", planned, "--from", reply_of(tmp_path / "a.jsonl",
                                                             {**IMPLEMENTATION_RETURN,
                                                              "status": "done"}))
    assert done.returncode == 1
    assert "Additional properties are not allowed ('status' was unexpected)" in done.stdout
    assert "was not written" in done.stdout
    assert not (delivery / "implementation/checkout/record-order.md").exists()


def test_an_existing_record_is_refused_without_replace(tmp_path, planned, delivery):
    transcript = reply_of(tmp_path / "a.jsonl", IMPLEMENTATION_RETURN)
    first = writer("--write-implementation", delivery, TASK, "--target", "app",
                   "--task-file", planned, "--from", transcript)
    assert first.returncode == 0
    again = writer("--write-implementation", delivery, TASK, "--target", "app",
                   "--task-file", planned, "--from", transcript)
    assert again.returncode == 2
    assert "exists; a record is rewritten whole" in again.stderr
    replaced = writer("--write-implementation", delivery, TASK, "--target", "app",
                      "--task-file", planned, "--from", transcript, "--replace")
    assert replaced.returncode == 0, replaced.stdout + replaced.stderr
    assert "replaced " in replaced.stdout


def test_a_proof_naming_no_red_suite_attempt_is_refused_naming_the_runs(tmp_path, planned,
                                                                        delivery, run_dir):
    assert writer("--write-implementation", delivery, TASK, "--target", "app",
                  "--task-file", planned, "--from", reply_of(tmp_path / "a.jsonl",
                                                             IMPLEMENTATION_RETURN)
                  ).returncode == 0
    run_dir("failed", "checkout-record-order-suite")
    run_dir("passed", "checkout-record-order-suite-2")
    transcript = reply_of(tmp_path / "b.jsonl", PROOF_RETURN)
    done = writer("--write-proof", delivery, TASK, "--target", "app", "--from", transcript)
    assert done.returncode == 1, done.stdout + done.stderr
    assert "## Notes names none of run/checkout-record-order-suite, which ran this task's " \
           "suite and did not pass" in done.stdout
    assert not (delivery / "proof/checkout/record-order.md").exists()
    done = writer("--write-proof", delivery, TASK, "--target", "app", "--from", transcript,
                  "--note", "run/checkout-record-order-suite failed with cause code: place() "
                            "answered the order's id, and the source was written again.")
    assert done.returncode == 0, done.stdout + done.stderr


def test_a_proof_over_no_implementation_record_is_refused(tmp_path, planned, delivery):
    done = writer("--write-proof", delivery, TASK, "--target", "app",
                  "--from", reply_of(tmp_path / "b.jsonl", PROOF_RETURN))
    assert done.returncode == 2
    assert "a proof pins the implementation record beside it, which is written first" \
        in done.stderr


def test_a_record_over_a_red_run_is_refused_before_it_is_written(tmp_path, planned, delivery,
                                                                 run_dir):
    run_dir("failed", "checkout-record-order-build", steps=("install", "lint"))
    done = writer("--write-implementation", delivery, TASK, "--target", "app",
                  "--task-file", planned, "--run", "run/checkout-record-order-build",
                  "--from", reply_of(tmp_path / "a.jsonl", IMPLEMENTATION_RETURN))
    assert done.returncode == 1
    assert "ended `failed` at the step `lint`, and this record was written anyway" in done.stdout
    assert not (delivery / "implementation/checkout/record-order.md").exists()


def test_replacing_the_implementation_receipts_the_proof_it_leaves_behind(tmp_path, planned,
                                                                          delivery):
    assert writer("--write-implementation", delivery, TASK, "--target", "app",
                  "--task-file", planned, "--from", reply_of(tmp_path / "a.jsonl",
                                                             IMPLEMENTATION_RETURN)
                  ).returncode == 0
    assert writer("--write-proof", delivery, TASK, "--target", "app",
                  "--from", reply_of(tmp_path / "b.jsonl", PROOF_RETURN)).returncode == 0
    old = json_front(delivery, "proof/checkout/record-order")["implementation"]
    revised = {**IMPLEMENTATION_RETURN, "summary": "The entry point, revised."}
    done = writer("--write-implementation", delivery, TASK, "--target", "app",
                  "--task-file", planned, "--replace",
                  "--from", reply_of(tmp_path / "c.jsonl", revised))
    assert done.returncode == 0, done.stdout + done.stderr
    assert f"proof/checkout/record-order pins {old}, which this record no longer is" \
        in done.stdout
    assert "--write-proof --replace" in done.stdout
    assert writer("--write-proof", delivery, TASK, "--target", "app", "--replace",
                  "--from", reply_of(tmp_path / "d.jsonl", PROOF_RETURN)).returncode == 0
    same = writer("--write-implementation", delivery, TASK, "--target", "app",
                  "--task-file", planned, "--replace",
                  "--from", reply_of(tmp_path / "e.jsonl", revised))
    assert same.returncode == 0 and "no longer is" not in same.stdout, \
        "a rewrite to the same bytes leaves the restamped proof's pin standing"


def test_the_writer_s_invocation_is_held_whole(tmp_path, planned, delivery):
    transcript = reply_of(tmp_path / "a.jsonl", IMPLEMENTATION_RETURN)
    given = tmp_path / "return.yaml"
    given.write_text("title: t\n", encoding="utf-8")
    cases = [
        (("--write-implementation", delivery, TASK, "--task-file", planned,
          "--from", transcript), "--target names the key"),
        (("--write-implementation", delivery, TASK, "--target", "app",
          "--from", transcript), "--task-file names the task's own file"),
        (("--write-implementation", delivery, TASK, "--target", "app", "--task-file", planned),
         "exactly one of --from"),
        (("--write-implementation", delivery, TASK, "--target", "app", "--task-file", planned,
          "--from", transcript, "--from-text", given), "exactly one of --from"),
        (("--write-implementation", delivery, TASK, "--target", "app", "--task-file", planned,
          "--from", transcript, "--standard", "standard.yaml"), "both or neither"),
        (("--write-implementation", delivery, "checkout/record-order", "--target", "app",
          "--task-file", planned, "--from", transcript), "is not task/<epic>/<slug>"),
        (("--write-proof", delivery, TASK, "--target", "app", "--task-file", planned,
          "--from", transcript), "drop --task-file"),
        (("--write-implementation", delivery, TASK, "--target", "app", "--task-file", planned,
          "--from", transcript, "--check"), "is not an option of the writer"),
        (("--write-implementation", "--write-proof", delivery, TASK), "stand alone"),
    ]
    for args, said_what in cases:
        done = writer(*args)
        assert done.returncode == 2, (args, done.stdout, done.stderr)
        assert said_what in done.stderr, (args, done.stderr)
    assert not (delivery / "implementation").exists()


# ------------------------------------------------- a step that rewrites the form (SPEC-007 R5)


def with_fix() -> dict:
    """The fixture registry with a formatter that writes declared beside its checks."""
    from conftest import STANDARD
    commands = list(STANDARD["commands"])
    commands.insert(1, {"step": "format-fix", "command": "true", "timeout_seconds": 60,
                        "role": "fix"})
    return {**STANDARD, "commands": commands}


def test_a_record_whose_run_skipped_the_fix_step_is_refused(
        delivery, work, root, target, sound_delivery, write_delivery, write_standard, run_dir):
    """«owes it as it owes a check» (SPEC-007 R5): the build line runs it, and a record pointing
    at a run without it was not built the way its registry says."""
    run_dir("passed", "build", steps=("install", "lint"))
    write_delivery("implementation/checkout/record-order",
                   disclosed(delivery, work, write_standard(with_fix()), run="run/build"))
    repin_proof(delivery, write_delivery)
    said(problems_of(delivery, work, target, root), "nothing decided the rules format-fix own")
    run_dir("passed", "build-2", steps=("install", "format-fix", "lint"))
    write_delivery("implementation/checkout/record-order",
                   disclosed(delivery, work, write_standard(with_fix()), run="run/build-2"))
    repin_proof(delivery, write_delivery)
    assert not any("format-fix" in p for p in problems_of(delivery, work, target, root))


def test_a_review_is_never_held_to_the_fix_step(delivery, work, root, target, sound_delivery,
                                                write_delivery, write_standard, run_dir):
    """«it runs neither at setup nor in a review's or a reconciliation's run» (SPEC-007 R5): a
    review reads the tree a delivery left and writes nothing into it."""
    write_delivery("review/first", green_review(work, root, write_standard(with_fix()), run_dir))
    assert problems_of(delivery, work, target, root) == []


def never_reviewed_lines(delivery: Path, work: Path, target: Path, root: Path) -> list[str]:
    validator = deliver.contract()
    nodes, _ = deliver.collect(delivery, validator, deliver.pass_names())
    plan_nodes, _ = deliver.load_plan(work, root)
    report = deliver.outstanding_report(nodes, plan_nodes, target)
    return [line for line in report.splitlines() if "never reviewed" in line]


def test_a_delivered_task_no_review_names_is_reported_as_never_reviewed(
        delivery, work, root, target, sound_delivery, write_delivery):
    """«A delivered task no review names is reported as never reviewed beside the outstanding
    tasks, and refused nowhere» (SPEC-004 R22). The productcatalog shape of 2026-11-08: status said
    nothing blocked while one delivered task had never been reviewed, and the person had to ask
    "o review já rodou sobre as tarefas?"."""
    assert never_reviewed_lines(delivery, work, target, root) == [
        "task/checkout/record-order: never reviewed — no review names it"]
    assert problems_of(delivery, work, target, root) == [], "the line refuses nothing"
    write_delivery("review/first", review_front(work, root))
    assert never_reviewed_lines(delivery, work, target, root) == []


# --------------------------------------------------------------------- red suite attempts

SUITE = "checkout-record-order-suite"



def proof_citing_run(delivery, write_delivery, run_name, notes=""):
    written = delivery / "implementation/checkout/record-order.md"
    write_delivery("proof/checkout/record-order", {
        "title": "Proof for recording a placed order",
        "summary": "What proves the recorded order.",
        "implementation": "sha256:" + hashlib.sha256(written.read_bytes()).hexdigest(),
        "run": f"run/{run_name}",
        "tests": [{"file": "tests/place.spec.ts",
                   "name": "returns the order_number for a valid submission",
                   "proves": "Submitting a valid order returns its order_number.",
                   "fails_when": "place() answers with anything but the stored order_number"}],
    }, body=f"## Notes\n{notes}\n" if notes else "## What it is\nProof.\n")


def unnamed_red_runs(problems):
    return [p for p in problems if "ran this task's suite and did not pass" in p]


@pytest.fixture
def seeded_red_runs(delivery, work, root, target, sound_delivery, write_delivery, run_dir):
    def go(cited, reds, notes=""):
        for name in [cited] + list(reds):
            run_dir(outcome="passed" if name == cited else "failed", slug=name)
        proof_citing_run(delivery, write_delivery, cited, notes)
        return unnamed_red_runs(problems_of(delivery, work, target, root))
    return go


def test_a_red_attempt_after_the_run_a_proof_cites_does_not_invalidate_it(seeded_red_runs):
    """The case of 2026-11-16: the proof cites `-suite`; the re-delivery's `-suite-2` ended red and
    stopped before writing a record."""
    assert seeded_red_runs(SUITE, [f"{SUITE}-2"]) == []


def test_a_red_attempt_before_the_cited_run_is_owed_until_named(seeded_red_runs):
    found = seeded_red_runs(f"{SUITE}-3", [SUITE, f"{SUITE}-2"])
    assert len(found) == 1 and f"run/{SUITE}," in found[0] and f"run/{SUITE}-2" in found[0]


def test_naming_the_earlier_red_attempts_clears_them(seeded_red_runs):
    notes = f"{SUITE} red: code. {SUITE}-2 red: test."
    assert seeded_red_runs(f"{SUITE}-3", [SUITE, f"{SUITE}-2"], notes) == []


def test_only_the_red_attempt_before_the_cited_run_is_owed(seeded_red_runs):
    found = seeded_red_runs(f"{SUITE}-2", [SUITE, f"{SUITE}-3"])
    assert len(found) == 1
    owed = found[0].split("names none of ", 1)[1].split(", which", 1)[0]
    assert owed == f"run/{SUITE}", owed


def test_a_proof_citing_no_run_owes_every_red_attempt(delivery, work, root, target,
                                                         sound_delivery, run_dir):
    run_dir(outcome="failed", slug=SUITE)
    run_dir(outcome="failed", slug=f"{SUITE}-2")
    assert len(unnamed_red_runs(problems_of(delivery, work, target, root))) == 1


def test_a_proof_citing_a_run_outside_the_suite_names_owes_every_red_attempt(
        delivery, work, root, target, sound_delivery, write_delivery, run_dir):
    run_dir(outcome="passed", slug="first")
    run_dir(outcome="failed", slug=SUITE)
    proof_citing_run(delivery, write_delivery, "first")
    assert len(unnamed_red_runs(problems_of(delivery, work, target, root))) == 1


def test_the_proof_writer_applies_the_same_red_attempt_rule(delivery, run_dir):
    """`--write-proof` calls red_run_problems too: a new record citing `-suite-3` owes `-suite-2`
    (named or refused), and one citing `-suite` owes nothing for a later `-suite-2`."""
    run_dir(outcome="passed", slug=SUITE)
    run_dir(outcome="failed", slug=f"{SUITE}-2")
    run_dir(outcome="passed", slug=f"{SUITE}-3")
    body = "## Notes\nnothing\n"
    assert deliver.red_run_problems("proof/checkout/record-order", body, delivery, f"run/{SUITE}") == []
    owed = deliver.red_run_problems("proof/checkout/record-order", body, delivery, f"run/{SUITE}-3")
    assert len(owed) == 1 and f"run/{SUITE}-2" in owed[0]
    named = f"## Notes\n{SUITE}-2 red: test.\n"
    assert deliver.red_run_problems("proof/checkout/record-order", named, delivery, f"run/{SUITE}-3") == []


def test_the_implementer_return_is_written_verbatim_outside_the_tree(tmp_path, delivery):
    """«`/implement-task` hands the red to the test author only where every path is one, with the
    implementer's return in the record's place» (SPEC-004 R24, validation 11): the return is the
    transcript's final reply alone, written where no commit of the tree can take it."""
    import subprocess
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    reply = yaml.safe_dump(IMPLEMENTATION_RETURN, sort_keys=False)
    transcript = transcript_of(tmp_path / "implementer.jsonl",
                               [{"type": "text", "text": "a first attempt, long superseded"}],
                               [{"type": "tool_use", "name": "Write", "input": {}}],
                               [{"type": "text", "text": reply}])
    done = writer("--implementer-return", delivery, TASK, "--from", transcript)
    assert done.returncode == 0, done.stdout + done.stderr
    written = tmp_path / ".git/siegard/returns/delivery/checkout/record-order.md"
    assert f"wrote {written}" in done.stdout
    assert written.read_text(encoding="utf-8") == reply, "the final reply, byte for byte"
    assert "superseded" not in written.read_text(encoding="utf-8"), "no earlier turn"
    status = subprocess.run(["git", "-C", str(tmp_path), "status", "--porcelain",
                             "--untracked-files=all"], capture_output=True, text=True).stdout
    assert "returns" not in status, "the reply is never a pending change of the tree"
    again = writer("--implementer-return", delivery, TASK, "--from", transcript)
    assert again.returncode == 0, "a re-entered implementer's reply overwrites the earlier one"


def test_the_implementer_return_refuses_what_it_cannot_place(tmp_path, delivery):
    reply = transcript_of(tmp_path / "implementer.jsonl",
                          [{"type": "text", "text": yaml.safe_dump(IMPLEMENTATION_RETURN)}])
    outside = writer("--implementer-return", delivery, TASK, "--from", reply)
    assert outside.returncode == 2 and "not inside a git repository" in outside.stderr
    import subprocess
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    assert writer("--implementer-return", delivery, "checkout/record-order", "--from",
                  reply).returncode == 2, "the task is named as task/<epic>/<slug>"
    assert writer("--implementer-return", delivery, TASK).returncode == 2, "--from is required"
    unfinished = transcript_of(tmp_path / "busy.jsonl",
                               [{"type": "tool_use", "name": "Write", "input": {}}])
    busy = writer("--implementer-return", delivery, TASK, "--from", unfinished)
    assert busy.returncode == 2 and not (tmp_path / ".git/siegard/returns").exists(), \
        "a transcript that ends on a tool call holds no reply, and nothing is written"
