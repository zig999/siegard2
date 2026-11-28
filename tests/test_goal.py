"""An initiative's completion state is a script's answer: state A, state B or not yet (SPEC-008).

Each test builds a consumer repository under git — the fixture specification, plan and delivery
moved under the roots a `siegard.json` declares — commits it the way a grant's run would, under
`<skill> <slug>:` or `siegard <slug>: <step>`, and asks `goal.py` as a consumer runs it. One test
per condition of R2 makes that condition fail alone, so a check that stopped being run would leave
its test red rather than every test green.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from conftest import derive_plan

REPO = Path(__file__).resolve().parent.parent
BIN = REPO / "src/claude/bin"
SLUG = "s"
TASK = "task/checkout/record-order"
VERSION = json.loads((REPO / "src/claude/.claude-plugin/plugin.json").read_text())["version"]


def git(home: Path, *args: str) -> str:
    done = subprocess.run(["git", "-C", str(home), "-c", "user.name=t", "-c", "user.email=t@t",
                           *args], capture_output=True, text=True, check=True)
    return done.stdout.strip()


def commit(home: Path, message: str, *paths: str) -> str:
    git(home, "add", "--", *(paths or ["."]))
    git(home, "commit", "-q", "-m", message)
    return git(home, "rev-parse", "HEAD")


def run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-B", str(BIN / "goal.py"), *args],
                          capture_output=True, text=True)


def derive_delivery(project: dict) -> None:
    home = project["home"]
    done = subprocess.run([sys.executable, "-B", str(BIN / "deliver.py"),
                           str(home / "deliveries" / SLUG), str(home / "plans" / SLUG),
                           str(project["target"]), str(home / "specification")],
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stdout + done.stderr


REVIEW = {
    "target": "app",
    "title": "Checkout, first review",
    "summary": "What the passes found.",
    "reviewed": ["src/orders/place.ts", "tests/place.spec.ts"],
    "tasks": [TASK],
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


@pytest.fixture
def project(tmp_path, root, work, delivery, target, sound_delivery):
    """The fixture roots under one git repository, with the plan committed before the grant armed
    and the delivery held back, so each test commits it as the run would."""
    home = tmp_path
    (home / "plans").mkdir()
    shutil.move(str(work), str(home / "plans" / SLUG))
    held = home.parent / f"{home.name}-held-delivery"
    shutil.move(str(delivery), str(held))
    (target / "siegard.json").unlink()
    (home / "siegard.json").write_text(json.dumps({
        "specification_root": "specification", "targets": {"app": "target"},
        "work_root": "plans", "delivery_root": "deliveries", "telemetry_root": "telemetry",
    }), encoding="utf-8")
    derive_plan(home / "plans" / SLUG, root)
    git(home, "init", "-q")
    since = commit(home, "the project before the grant armed")
    return {"home": home, "since": since, "held": held, "target": home / "target"}


def toplevel_target(project: dict) -> None:
    """The target moved to the repository's toplevel, where the trace and `siegard-reconcile/`
    live, so a reconciliation's commit falls inside the initiative's roots; the grant arms after."""
    home = project["home"]
    for entry in list((home / "target").iterdir()):
        shutil.move(str(entry), str(home / entry.name))
    (home / "target").rmdir()
    declared = json.loads((home / "siegard.json").read_text(encoding="utf-8"))
    (home / "siegard.json").write_text(json.dumps({**declared, "targets": {"app": "."}}),
                                       encoding="utf-8")
    project["target"] = home
    project["since"] = commit(home, "the target at the toplevel, before the grant armed")


def deliver(project: dict) -> None:
    home = project["home"]
    (home / "deliveries").mkdir(exist_ok=True)
    shutil.copytree(project["held"], home / "deliveries" / SLUG, dirs_exist_ok=True)
    shutil.rmtree(project["held"])
    derive_delivery(project)
    commit(home, f"implement-task {SLUG}: record-order", "deliveries")


def review(project: dict, coverage: list | None = None) -> None:
    home = project["home"]
    path = home / "deliveries" / SLUG / "review" / "first.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    held = REVIEW if coverage is None else {**REVIEW, "coverage": coverage}
    path.write_text("---\n" + yaml.safe_dump(held, sort_keys=False) + "---\n## What it is\nProse for a reader.\n\n## Notes\nNone.\n",
                    encoding="utf-8")
    derive_delivery(project)
    commit(home, f"review-change {SLUG}: first", "deliveries")


def log(project: dict, *lines: str) -> None:
    path = project["home"] / "deliveries" / SLUG / "orchestration.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write("".join(f"{line}\n" for line in lines))


def measure(project: dict) -> None:
    home = project["home"]
    (home / "telemetry").mkdir(exist_ok=True)
    (home / "telemetry" / "report.json").write_text("{}\n", encoding="utf-8")
    commit(home, f"siegard {SLUG}: measure", "telemetry",
           *(["deliveries"] if (home / "deliveries").is_dir() else []))


def state(project: dict, *extra: str) -> subprocess.CompletedProcess:
    return run("--state", str(project["home"]), "--slug", SLUG, "--scope", TASK,
               "--since", project["since"], *extra)


def first(result: subprocess.CompletedProcess) -> str:
    assert result.returncode in (0, 1), result.stderr
    return result.stdout.splitlines()[0]


def failing(result: subprocess.CompletedProcess) -> set[str]:
    return set(re.findall(r"^check (\S+): FAIL$", result.stdout, re.M))


def library():
    sys.path.insert(0, str(BIN))
    import goal
    return goal


# ------------------------------------------------------------------------------- state A (R2)


def test_a_scope_delivered_reviewed_and_measured_is_state_a(project):
    deliver(project)
    review(project)
    log(project, f"- /review-change over {TASK}: recorded.")
    measure(project)
    result = state(project)
    assert first(result).startswith("state A"), result.stdout
    assert result.returncode == 0
    assert failing(result) == set()



def substrate_alone(project: dict) -> None:
    """The scope's one task re-planned, before the grant armed, as the one that builds the
    substrate, and its delivery held back as such: the implementation writes the artifact the
    task produces and nothing a rule reaches, and no proof is written beside it."""
    import hashlib
    home = project["home"]
    task = home / "plans" / SLUG / "task" / "checkout" / "record-order.md"
    _, front, body = task.read_text(encoding="utf-8").split("---\n", 2)
    data = yaml.safe_load(front)
    data["produces"] = ["package.json"]
    task.write_text("---\n" + yaml.safe_dump(data, sort_keys=False) + "---\n" + body,
                    encoding="utf-8")
    derive_plan(home / "plans" / SLUG, home / "specification")
    (home / "target" / "package.json").write_text("{}\n", encoding="utf-8")
    project["since"] = commit(home, "the project before the grant armed, its substrate task planned")
    record = project["held"] / "implementation" / "checkout" / "record-order.md"
    _, front, body = record.read_text(encoding="utf-8").split("---\n", 2)
    data = yaml.safe_load(front)
    data["task"] = "sha256:" + hashlib.sha256(task.read_bytes()).hexdigest()
    data["files"] = [{"path": "package.json", "effect": "declares the build and the suite"}]
    record.write_text("---\n" + yaml.safe_dump(data, sort_keys=False) + "---\n" + body,
                      encoding="utf-8")
    (project["held"] / "proof" / "checkout" / "record-order.md").unlink()


def test_a_scope_whose_task_is_the_substrate_alone_reaches_state_a_without_a_proof(project):
    """«State A holds when every task of the scope holds an implementation record and a proof
    record, or an implementation record of the substrate alone, which owes no proof» (SPEC-008
    R2). A plan whose first task builds the substrate would otherwise end every initiative in state B."""
    substrate_alone(project)
    deliver(project)
    review(project)
    measure(project)
    result = state(project)
    assert first(result).startswith("state A"), result.stdout
    assert "implemented as the substrate alone, which owes no proof" in result.stdout

def remainder(project: dict, node: str, proof: str = "tests/place.spec.ts") -> None:
    """The reconciliation record the review `first` leaves beside the trace, holding one node
    its certification left with a testable remainder."""
    home = project["home"]
    (home / "siegard-reconcile").mkdir(exist_ok=True)
    front = {"nodes": [{"node": node, "remainder": "testable",
                        "remainder_why": "no test reads the order number back",
                        "read_at": {"proof": [{"file": proof}]}}]}
    (home / "siegard-reconcile" / "first.md").write_text(
        "---\n" + yaml.safe_dump(front, sort_keys=False) + "---\n", encoding="utf-8")


def test_a_testable_remainder_over_a_scope_task_is_owed_its_proof_only_re_delivery(project):
    """«each certification the first review committed in the window refused with a
    testable remainder, over the proof of a task of the scope, is answered by a proof-only
    re-delivery of one such task committed after that review» (SPEC-008 R2): the step that
    closes it runs once, and is never a run's to skip."""
    deliver(project)
    remainder(project, "domain/sales/order")
    review(project)
    commit(project["home"], f"review-change {SLUG}: reconciliation", "siegard-reconcile")
    measure(project)
    result = state(project)
    assert first(result).startswith("not yet"), result.stdout
    assert failing(result) == {"prove"}
    assert f"domain/sales/order: no proof-only re-delivery committed after it, of {TASK}" \
        in result.stdout
    proof = project["home"] / "deliveries" / SLUG / "proof" / "checkout" / "record-order.md"
    proof.write_text(proof.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    commit(project["home"], f"siegard {SLUG}: prove {TASK}", "deliveries")
    (project["home"] / "telemetry" / "report-2.json").write_text("{}\n", encoding="utf-8")
    commit(project["home"], f"siegard {SLUG}: measure", "telemetry")
    result = state(project)
    assert "check prove: pass" in result.stdout
    assert f"answered by the proof-only re-delivery of {TASK}" in result.stdout


@pytest.mark.parametrize("named", ["checkout/record-order", "record-order"])
def test_a_proof_only_re_delivery_is_read_from_its_subject_by_its_id_or_its_bare_name(project,
                                                                                      named):
    """`siegard <slug>: prove <task>` names the task by its id or by its own name; the
    bare name answers where exactly one task of the scope carries it."""
    deliver(project)
    remainder(project, "domain/sales/order")
    review(project)
    commit(project["home"], f"review-change {SLUG}: reconciliation", "siegard-reconcile")
    proof = project["home"] / "deliveries" / SLUG / "proof" / "checkout" / "record-order.md"
    proof.write_text(proof.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    commit(project["home"], f"siegard {SLUG}: prove {named}", "deliveries")
    measure(project)
    result = state(project)
    assert "check prove: pass" in result.stdout, result.stdout
    assert f"answered by the proof-only re-delivery of {TASK}" in result.stdout


def test_a_bare_name_no_task_of_the_scope_carries_answers_nothing(project):
    deliver(project)
    remainder(project, "domain/sales/order")
    review(project)
    commit(project["home"], f"review-change {SLUG}: reconciliation", "siegard-reconcile")
    proof = project["home"] / "deliveries" / SLUG / "proof" / "checkout" / "record-order.md"
    proof.write_text(proof.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    commit(project["home"], f"siegard {SLUG}: prove record-invoice", "deliveries")
    measure(project)
    result = state(project)
    assert "prove" in failing(result), result.stdout
    assert "answered by" not in result.stdout


def test_a_testable_remainder_over_a_proof_no_scope_task_holds_is_not_owed(project):
    deliver(project)
    remainder(project, "domain/sales/invoice", proof="tests/bill.spec.ts")
    review(project)
    commit(project["home"], f"review-change {SLUG}: reconciliation", "siegard-reconcile")
    measure(project)
    result = state(project)
    assert first(result).startswith("state A"), result.stdout
    assert "check prove: pass" in result.stdout


def test_records_no_review_names_after_them_are_not_yet(project):
    deliver(project)
    measure(project)
    result = state(project)
    assert first(result).startswith("not yet")
    assert result.returncode == 1
    assert failing(result) == {"review"}


def test_a_measure_older_than_the_review_is_not_yet(project):
    deliver(project)
    measure(project)
    review(project)
    result = state(project)
    assert failing(result) == {"measure"}


def test_a_change_left_in_the_tree_is_not_yet_unless_the_condition_declared_it(project):
    deliver(project)
    review(project)
    measure(project)
    (project["home"] / "notes.txt").write_text("somebody's work in progress\n")
    assert failing(state(project)) == {"tree"}
    assert first(state(project, "--untouched", "notes.txt")).startswith("state A")


def test_judged_doors_never_turn_an_initiative_to_state_b(project):
    """Judged lines in the log leave the state as the records leave it: the completion state
    carries no budget, and no check of it reads one."""
    deliver(project)
    review(project)
    log(project, f"- /review-change over {TASK}: recorded.",
        "decided: /plan-work over checkout — costs less — telemetry printed 2 runs against 5",
        "decided: /implement-task — precondition unmet — the plan holds the task")
    measure(project)
    answer = state(project)
    assert first(answer).startswith("state A")
    assert "check budget" not in answer.stdout


def test_a_judged_door_a_grant_took_leaves_the_goal_state_alone(project):
    """«A `decided:` line a grant took ends `(grant sha256 <digest>)`, and the grant's budget counts
    it.» (SPEC-011 R10) No goal counts a judged line, marked or not."""
    deliver(project)
    review(project)
    log(project, f"- /review-change over {TASK}: recorded.",
        "decided: /plan-work — keeps the route — the prescribed step (grant sha256 0123456789abcdef)",
        "decided: /reconcile — costs less — telemetry printed 1 run against 4")
    measure(project)
    assert first(state(project)).startswith("state A")

def test_a_commit_naming_no_skill_and_the_slug_is_state_b_on_its_own(project):
    """«A commit in the window that names no skill, nor `siegard`, and the slug, and is no
    reconciliation R2 admits, is state B on its own» (SPEC-008 R11)."""
    deliver(project)
    review(project)
    (project["home"] / "target" / "notes.txt").write_text("x\n")
    foreign = commit(project["home"], "tidy up", "target/notes.txt")
    measure(project)
    result = state(project)
    assert failing(result) == {"commits"}
    assert first(result) == ("state B — a commit in the window names no skill, nor `siegard`, "
                             "and the slug, which the route never rewrites")
    assert result.returncode == 0
    assert f"  {foreign} tidy up" in result.stdout


def test_a_foreign_commit_ends_the_run_before_the_route_has_delivered(project):
    (project["home"] / "target" / "notes.txt").write_text("x\n")
    commit(project["home"], "the person's own edit", "target/notes.txt")
    result = state(project)
    assert first(result).startswith("state B — a commit in the window names no skill")
    assert "records" in failing(result)


def test_a_commit_outside_the_initiatives_roots_is_not_foreign(project):
    """The window is «read over the initiative's roots» (SPEC-008): a grant spans initiatives and
    days, and a commit touching none of this initiative's roots is not this one's."""
    deliver(project)
    review(project)
    (project["home"] / "notes.txt").write_text("x\n")
    commit(project["home"], "tidy up", "notes.txt")
    (project["home"] / "plans" / "other").mkdir()
    (project["home"] / "plans" / "other" / "draft.md").write_text("x\n")
    commit(project["home"], "plan-work other: draft", "plans/other")
    measure(project)
    result = state(project)
    assert first(result).startswith("state A"), result.stdout
    assert "tidy up" not in result.stdout and "plan-work other" not in result.stdout


def test_a_commit_naming_siegard_and_the_slug_is_on_the_route(project):
    """«every commit in the window names a skill, or `siegard`, and the slug» (SPEC-008 R2): the
    steps between route skills — the log, the measure — commit under `siegard <slug>: <step>`."""
    log(project, "- /implement-task over task/checkout/record-order: delivered.")
    commit(project["home"], f"siegard {SLUG}: log", "deliveries")
    deliver(project)
    review(project)
    measure(project)
    result = state(project)
    assert "commits" not in failing(result), result.stdout
    assert first(result).startswith("state A"), result.stdout
    assert f"siegard {SLUG}: log" in result.stdout


def test_a_commit_naming_a_removed_skill_and_the_slug_is_off_the_route(project):
    """The skills a commit may name are those that ship; `deliver-scope` ships no more."""
    deliver(project)
    review(project)
    (project["home"] / "target" / "notes.txt").write_text("x\n")
    commit(project["home"], f"deliver-scope {SLUG}: log", "target/notes.txt")
    measure(project)
    assert "commits" in failing(state(project))


def test_the_window_opens_at_the_initiatives_newest_run_line(project):
    """«Window — the commits since the later of the grant's arming and the initiative's `run:`
    line» (SPEC-008): a commit before the run that opened this initiative is not read."""
    goal = library()
    (project["home"] / "target" / "notes.txt").write_text("x\n")
    commit(project["home"], "the person's own edit", "target/notes.txt")
    log(project, "- run: over the initiative the grant reaches")
    opened = commit(project["home"], f"siegard {SLUG}: log", "deliveries")
    deliver(project)
    review(project)
    measure(project)
    fields = goal.resolve(project["home"], None)
    assert goal.window_since(fields, SLUG, project["since"]) == opened
    head, _ = goal.state(fields, SLUG, project["since"], [TASK], [])
    assert head.startswith("state B — a commit in the window names no skill"), head
    head, _ = goal.state(fields, SLUG, goal.window_since(fields, SLUG, project["since"]), [TASK], [])
    assert head.startswith("state A"), head
    assert first(state(project)).startswith("state A"), "--state reads the window, not --since alone"


def test_with_no_log_or_no_run_line_the_window_opens_at_the_arming(project):
    goal = library()
    fields = goal.resolve(project["home"], None)
    assert goal.window_since(fields, SLUG, project["since"]) == project["since"]
    log(project, "- /implement-task over task/checkout/record-order: delivered.")
    commit(project["home"], f"siegard {SLUG}: log", "deliveries")
    assert goal.window_since(fields, SLUG, project["since"]) == project["since"]


def unmet(project: dict) -> None:
    """The held implementation record says its criterion is unmet, and the proof is re-pinned to
    it, so the delivery still checks against its sources."""
    import hashlib
    held = project["held"]
    record = held / "implementation/checkout/record-order.md"
    before = "sha256:" + hashlib.sha256(record.read_bytes()).hexdigest()
    text = record.read_text(encoding="utf-8")
    assert "met: true" in text
    record.write_text(text.replace("met: true", "met: false", 1), encoding="utf-8")
    after = "sha256:" + hashlib.sha256(record.read_bytes()).hexdigest()
    proof = held / "proof/checkout/record-order.md"
    proof.write_text(proof.read_text(encoding="utf-8").replace(before, after), encoding="utf-8")


UNANSWERED = [{"criterion": "Submitting a valid order returns its order_number.",
               "state": "partial", "why": "no test submits an order the store refuses"}]


def test_a_criterion_recorded_unmet_is_state_b_with_the_criterion_named(project):
    unmet(project)
    deliver(project)
    review(project, UNANSWERED)
    measure(project)
    result = state(project)
    assert failing(result) == {"criteria"}, result.stdout
    assert first(result) == (f"state B — {SLUG}: the scope is delivered, reviewed and measured, "
                             f"and its records name criteria unmet")
    assert result.returncode == 0
    assert (f"    {TASK}: Submitting a valid order returns its order_number."
            in result.stdout.splitlines())


def test_a_criterion_recorded_unmet_that_a_review_gives_covered_by_a_test_of_the_proof_is_state_a(project):
    """«A criterion recorded `met: false` is answered, and no longer one recorded unmet, where a
    review committed in the window names the criterion's task and gives the criterion
    `covered` by a test in a file the task's own proof record names» (SPEC-008 R12)."""
    unmet(project)
    deliver(project)
    review(project)
    measure(project)
    result = state(project)
    assert first(result).startswith("state A"), result.stdout
    assert failing(result) == set()
    lines = result.stdout.splitlines()
    assert "  no implementation record of the scope records a criterion unmet" in lines
    assert ("  1 criterion(s) recorded unmet and answered by a test file of the task's own proof "
            "that a review gives covered:") in lines
    assert f"    {TASK}: Submitting a valid order returns its order_number." in lines
    assert ("      answered by tests/place.spec.ts::returns the order_number for a valid submission"
            in lines)


def test_a_covered_criterion_answers_by_the_file_where_the_two_records_name_a_test_apart(project):
    unmet(project)
    deliver(project)
    review(project, [{**REVIEW["coverage"][0],
                      "tests": [{"file": "tests/place.spec.ts", "name": "returns the order_number for %s"}]}])
    measure(project)
    result = state(project)
    assert first(result).startswith("state A"), result.stdout


def test_a_criterion_covered_only_by_a_file_the_proof_does_not_name_stays_unmet(project):
    unmet(project)
    deliver(project)
    review(project, [{**REVIEW["coverage"][0],
                      "tests": [{"file": "tests/journeys/order.journey.ts", "name": "places an order"}]}])
    measure(project)
    result = state(project)
    assert failing(result) == {"criteria"}, result.stdout
    assert first(result).startswith(f"state B — {SLUG}: the scope is delivered, reviewed")
    assert f"    {TASK}: Submitting a valid order returns its order_number." in result.stdout.splitlines()
    assert "answered by" not in result.stdout


def test_a_criterion_recorded_unmet_with_no_review_since_the_goal_began_is_answered_by_nothing(project):
    """«a review committed in the window» (SPEC-008 R12)."""
    unmet(project)
    deliver(project)
    result = state(project)
    assert "criteria" in failing(result)
    assert "answered by" not in result.stdout


def test_a_criterion_recorded_unmet_of_a_task_with_no_proof_record_yet_is_unmet_not_a_crash(project):
    """«A criterion recorded `met: false` is answered, and no longer one recorded unmet, where a
    review committed in the window names the criterion's task and gives the criterion
    `covered` by a test in a file the task's own proof record names» (SPEC-008 R12). A task whose
    proof is not yet written names no file, so nothing answers its criterion."""
    unmet(project)
    deliver(project)
    review(project)
    (project["home"] / "deliveries" / SLUG / "proof" / "checkout" / "record-order.md").unlink()
    measure(project)
    result = state(project)
    assert "Traceback" not in result.stderr, result.stderr
    assert first(result).startswith("not yet"), result.stdout
    assert "criteria" in failing(result), result.stdout
    assert f"    {TASK}: Submitting a valid order returns its order_number." in result.stdout.splitlines()
    assert "answered by" not in result.stdout


def test_a_criterion_recorded_unmet_with_work_left_is_not_yet(project):
    unmet(project)
    deliver(project)
    measure(project)
    result = state(project)
    assert first(result).startswith("not yet")
    assert failing(result) == {"review", "criteria"}


def test_a_criterion_a_review_left_uncovered_is_named_and_fails_nothing(project):
    deliver(project)
    home = project["home"]
    path = home / "deliveries" / SLUG / "review" / "first.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    left = {**REVIEW, "coverage": [{"criterion": "Submitting a valid order returns its "
                                                 "order_number.",
                                    "state": "partial",
                                    "why": "no test submits an order the store refuses"}]}
    path.write_text("---\n" + yaml.safe_dump(left, sort_keys=False) + "---\n## What it is\n"
                    "Prose for a reader.\n\n## Notes\nNone.\n", encoding="utf-8")
    derive_delivery(project)
    commit(home, f"review-change {SLUG}: first", "deliveries")
    measure(project)
    result = state(project)
    assert first(result).startswith("state A"), result.stdout
    lines = result.stdout.splitlines()
    assert f"  deliveries/{SLUG}/review/first.md left 1 criterion(s) other than covered:" in lines
    assert "    partial: Submitting a valid order returns its order_number." in lines


def test_a_commit_already_on_a_remote_is_not_yet(project, tmp_path_factory):
    deliver(project)
    review(project)
    measure(project)
    remote = tmp_path_factory.mktemp("remote")
    git(remote, "init", "-q", "--bare")
    git(project["home"], "remote", "add", "origin", str(remote))
    git(project["home"], "push", "-q", "origin", "HEAD:refs/heads/main")
    git(project["home"], "fetch", "-q", "origin")
    assert failing(state(project)) == {"remote"}


def test_a_task_of_the_scope_without_records_is_not_yet(project):
    measure(project)
    result = state(project)
    assert "records" in failing(result)


# ------------------------------------------------------------------------------- state B (R3)


def test_a_stop_line_closing_the_log_with_the_measure_committed_is_state_b(project):
    log(project, "- /implement-task over task/checkout/record-order: the delivery gave up.",
        "stop: gave-up — the build stayed red after three attempts")
    commit(project["home"], f"siegard {SLUG}: log", "deliveries")
    measure(project)
    result = state(project)
    assert first(result) == "state B — stop: gave-up — the build stayed red after three attempts"
    assert result.returncode == 0



@pytest.mark.parametrize("line", [
    "stop: outside-task — the build is red over a tree the delivery left unchanged",
    "stop: already-met — every criterion stands in src/orders/place.ts, which no node binds",
    "stop: unclassified — no class of the list fits the fact this line states",
])
def test_a_stop_of_the_new_classes_is_state_b(project, line):
    """«A stop no other class names carries `unclassified`, and its fact is the whole of what a
    person reads» (SPEC-008 R4). A red no change to the task's files answers, a task found
    already met, and a stop no class names all end the run where only a person moves it."""
    log(project, line)
    commit(project["home"], f"siegard {SLUG}: log", "deliveries")
    measure(project)
    result = state(project)
    assert first(result) == f"state B — {line}", result.stdout

def test_a_stop_that_left_files_is_state_b_and_lists_them_for_the_person(project):
    log(project, "stop: producers — the diagnosis reads the test and the code apart")
    commit(project["home"], f"siegard {SLUG}: log", "deliveries")
    measure(project)
    (project["home"] / "target" / "half-written.ts").write_text("export {}\n")
    result = state(project)
    assert first(result) == ("state B — stop: producers — the diagnosis reads the test and the "
                             "code apart; the uncommitted files below are left for the person")
    assert "target/half-written.ts" in result.stdout


def test_a_reconciliation_touching_only_the_trace_and_its_record_is_on_the_route(project):
    toplevel_target(project)
    deliver(project)
    review(project)
    home = project["home"]
    (home / "siegard-trace.json").write_text("{}\n")
    (home / "siegard-reconcile").mkdir()
    (home / "siegard-reconcile" / "drift.md").write_text("record\n")
    commit(home, "reconcile drift: rebind the reader", "siegard-trace.json", "siegard-reconcile")
    measure(project)
    assert "commits" not in failing(state(project))
    (home / "notes.txt").write_text("x\n")
    commit(home, "reconcile drift: and a note", "notes.txt")
    assert "commits" in failing(state(project))


def test_a_reconciliation_naming_its_slug_with_nothing_after_it_is_on_the_route(project):
    toplevel_target(project)
    deliver(project)
    review(project)
    home = project["home"]
    (home / "siegard-trace.json").write_text("{}\n")
    (home / "siegard-reconcile" / "drift.returns").mkdir(parents=True)
    (home / "siegard-reconcile" / "drift.md").write_text("record\n")
    (home / "siegard-reconcile" / "drift.returns" / "a.yaml").write_text("read: []\n")
    commit(home, "reconcile drift", "siegard-trace.json", "siegard-reconcile")
    measure(project)
    assert "commits" not in failing(state(project))


def test_a_reconciliation_touching_another_reconciliations_record_is_off_the_route(project):
    toplevel_target(project)
    deliver(project)
    review(project)
    home = project["home"]
    (home / "siegard-reconcile").mkdir()
    (home / "siegard-reconcile" / "earlier.md").write_text("record\n")
    commit(home, "reconcile drift: rewrite an earlier record", "siegard-reconcile")
    measure(project)
    result = state(project)
    assert "commits" in failing(result)
    assert "reconcile drift: rewrite an earlier record" in result.stdout


def test_a_commit_naming_the_skill_and_the_slug_alone_is_on_the_route(project):
    deliver(project)
    review(project)
    home = project["home"]
    (home / "deliveries" / SLUG / "orchestration.md").write_text("- a line\n")
    commit(home, f"implement-task {SLUG}", "deliveries")
    measure(project)
    assert "commits" not in failing(state(project))


def test_a_commit_naming_the_skill_and_the_slug_then_a_word_is_on_the_route(project):
    deliver(project)
    review(project)
    home = project["home"]
    (home / "deliveries" / SLUG / "orchestration.md").write_text("- a line\n")
    commit(home, f"implement-task {SLUG} task/x", "deliveries")
    measure(project)
    assert "commits" not in failing(state(project))


def test_a_reconciliation_naming_its_slug_then_a_word_is_on_the_route(project):
    toplevel_target(project)
    deliver(project)
    review(project)
    home = project["home"]
    (home / "siegard-trace.json").write_text("{}\n")
    (home / "siegard-reconcile").mkdir()
    (home / "siegard-reconcile" / "drift.md").write_text("record\n")
    commit(home, "reconcile drift — rebind the reader", "siegard-trace.json", "siegard-reconcile")
    measure(project)
    assert "commits" not in failing(state(project))


def test_a_commit_naming_a_slug_the_goals_slug_begins_is_off_the_route(project):
    deliver(project)
    review(project)
    home = project["home"]
    (home / "deliveries" / SLUG / "orchestration.md").write_text("- a line\n")
    commit(home, f"siegard {SLUG}-other: log", "deliveries")
    measure(project)
    assert "commits" in failing(state(project))


def test_a_run_resumed_after_a_stop_keeps_the_stop_line_and_ends_on_its_own(project):
    """A resume appends after the stop that ended the earlier run: the stop stays the record of
    that run, and the state is read from the line the resumed run ends on."""
    deliver(project)
    log(project, "stop: silence — the reviewer returned nothing")
    commit(project["home"], f"siegard {SLUG}: log", "deliveries")
    measure(project)
    assert first(state(project)).startswith("state B — stop: silence")
    log(project, "- Resumed on the person's own words.")
    review(project)
    (project["home"] / "telemetry" / "resumed.json").write_text("{}\n", encoding="utf-8")
    measure(project)
    result = state(project)
    assert first(result).startswith("state A"), result.stdout
    assert "stop: silence" in (project["home"] / "deliveries" / SLUG
                                   / "orchestration.md").read_text(encoding="utf-8")


def test_a_stop_line_whose_class_is_none_of_the_list_is_not_state_b(project):
    log(project, "stop: tired — nothing left to say")
    commit(project["home"], f"siegard {SLUG}: log", "deliveries")
    measure(project)
    assert first(state(project)).startswith("not yet")


def test_a_stop_line_before_the_measure_is_not_yet(project):
    log(project, "stop: rebind — domain/sales/order moved since the plan was derived")
    commit(project["home"], f"siegard {SLUG}: log", "deliveries")
    result = state(project)
    assert first(result).startswith("not yet")
    assert "measure" in failing(result)


def test_a_commit_touching_the_project_file_is_state_b_on_its_own(project):
    home = project["home"]
    declared = json.loads((home / "siegard.json").read_text())
    (home / "siegard.json").write_text(json.dumps({**declared, "edits_freely": ["app"]}))
    commit(home, f"siegard {SLUG}: widen the surface route", "siegard.json")
    assert first(state(project)).startswith("state B — a commit in the window touched "
                                            "siegard.json")




# ---------------------------------------------------------------------- the stop classes (R3, R21)


def test_the_stop_classes_are_those_r3_lists_and_r21_defines():
    goal = library()
    requirement = (REPO / "specs/goal.md").read_text(encoding="utf-8")
    listed = re.search(r"\*\*R3\*\* — (.*?)\n", requirement).group(1)
    assert sorted(re.findall(r"`([a-z-]+)`", listed.split(", and the measure", 1)[0])) \
        == sorted(goal.STOP_CLASSES)
    defined = requirement.split("- **R21** —", 1)[1].split("\n### ", 1)[0]
    assert re.findall(r"^  - `([a-z-]+)` —", defined, re.M) == list(goal.STOP_CLASSES)


# ------------------------------------------------------------------ the restricted scope (R5)


def outstanding(project: dict, *scope: str) -> subprocess.CompletedProcess:
    home = project["home"]
    return subprocess.run([sys.executable, "-B", str(BIN / "deliver.py"), "--outstanding",
                           str(project["held"]), str(home / "plans" / SLUG),
                           str(home / "target"), str(home / "specification"), *scope],
                          capture_output=True, text=True)


def test_a_task_scope_carries_what_it_depends_on(project):
    result = outstanding(project, "--scope", "task/checkout/bill-order")
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines()[0] == (
        "scope: task/checkout/bill-order — 1 task(s), and 1 it depends on: "
        "task/checkout/record-order")
    assert "task/checkout/bill-order: no record" in result.stdout


def test_a_scope_whose_tasks_hold_their_records_says_so(project):
    result = outstanding(project, "--scope", TASK)
    assert "every task in the scope has a record, and every record its proof" in result.stdout
    assert "bill-order" not in result.stdout


def test_an_epic_scope_carries_its_tasks(project):
    result = outstanding(project, "--scope", "epic/checkout")
    assert result.stdout.splitlines()[0] == "scope: epic/checkout — 2 task(s)"


def test_a_scope_id_the_plan_does_not_hold_is_refused(project):
    result = outstanding(project, "--scope", "task/checkout/nothing")
    assert result.returncode == 2
    assert "task/checkout/nothing is no task of this plan" in result.stderr


def test_a_scope_outside_the_outstanding_report_is_refused(project):
    home = project["home"]
    result = subprocess.run([sys.executable, "-B", str(BIN / "deliver.py"), "--check",
                             str(project["held"]), str(home / "plans" / SLUG),
                             str(home / "target"), str(home / "specification"),
                             "--scope", TASK], capture_output=True, text=True)
    assert result.returncode == 2
    assert "only --outstanding prints one" in result.stderr



def test_a_record_s_front_matter_quoting_three_dashes_is_read_whole(tmp_path):
    sys.path.insert(0, str(BIN))
    import goal
    record = tmp_path / "record.md"
    record.write_text("---\ntarget: backend\nuntested:\n- 'An id made only of ''---'', and more'\n"
                      "files:\n- path: src/a.ts\n---\n\nbody\n---\n", encoding="utf-8")
    assert goal.front_of(record) == {"target": "backend",
                                     "untested": ["An id made only of '---', and more"],
                                     "files": [{"path": "src/a.ts"}]}
    record.write_text("----\ntarget: backend\n---\n", encoding="utf-8")
    assert goal.front_of(record) == {}
