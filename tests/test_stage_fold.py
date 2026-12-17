"""The staged reconciliation and the mechanical fold: `--stage` and `--fold`.

Two halves, and each exists to take a hand off a wheel. `--stage` computes what every judgment
needs before any judgment runs — the node set per file, a pack restating each set's node text
byte for byte, the batch's candidate index, and the pairs whose re-judgment would buy a second
reading of text that did not move. `--fold` writes the record from the delegations' saved returns
by rules that ask for no judgment, which is why every rule is a test here: a fold applied by a
context that could misremember one between node forty and node eighty is exactly what these two
forms replace.

The omission guard is the half that carries the risk, so it is tested live: a pair is omittable
only while the binding computes at the file's content and no record holds an open finding against
it, and both halves are recomputed at bind time — a record whose omission claim went stale
between staging and binding refuses whole.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest
import yaml

import trace

REPO = Path(__file__).resolve().parent.parent
TRACE_PY = Path(trace.__file__)
FIXTURE = REPO / "tests" / "fixtures" / "spec-model"

NODE = "domain/troubleshooting/case"
OTHER = "domain/troubleshooting/evidence"
FILE = "src/orders/place.ts"
SECOND = "src/orders/bill.ts"


def run(*args) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-B", str(TRACE_PY), *map(str, args)],
                          capture_output=True, text=True)


@pytest.fixture
def consumer(tmp_path: Path) -> Path:
    """A consumer repository with two files bound and one of them drifted: NODE is bound to both
    files, OTHER to the first alone, and the first file then changes — so its pairs are stale
    while (NODE, SECOND) still computes."""
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True, capture_output=True)
    spec_root = tmp_path / "specs"
    shutil.copytree(FIXTURE, spec_root)
    shutil.rmtree(spec_root / "projections", ignore_errors=True)
    target = tmp_path / "backend"
    (target / "src/orders").mkdir(parents=True)
    (target / FILE).write_text("export function place() {}\n", encoding="utf-8")
    (target / SECOND).write_text("export function bill() {}\n", encoding="utf-8")
    (tmp_path / "siegard.json").write_text(json.dumps(
        {"specification_root": "specs", "targets": {"backend": "backend"}}) + "\n",
        encoding="utf-8")
    assert run("--bind", target, spec_root, NODE, FILE, SECOND).returncode == 0
    assert run("--bind", target, spec_root, OTHER, FILE).returncode == 0
    with (target / FILE).open("a", encoding="utf-8") as drifted:
        drifted.write("// drift\n")
    return tmp_path


def staged(consumer: Path, slug: str = "round", files: list[str] | None = None):
    workspace = consumer / f"ws-{slug}"
    done = run("--stage", consumer / "backend", consumer / "specs", slug, workspace,
               *(files or [FILE, SECOND]))
    return done, workspace


def audited(consumer: Path, slug: str = "round"):
    """Staged as an audit, so both files are judged and the wave holds two delegations."""
    workspace = consumer / f"ws-{slug}"
    done = run("--stage", consumer / "backend", consumer / "specs", slug, workspace,
               FILE, SECOND, "--audit")
    return done, workspace


def manifest_of(workspace: Path) -> dict:
    return json.loads((workspace / "manifest.json").read_text(encoding="utf-8"))


def save_return(consumer: Path, slug: str, given: str, front: dict) -> Path:
    path = consumer / "siegard-reconcile" / f"{slug}.returns" / (given.replace("/", "__")
                                                                 + ".yaml")
    path.write_text(yaml.safe_dump(front, sort_keys=False), encoding="utf-8")
    return path


def clean_return(nodes: list[str], **rest) -> dict:
    front = {"read": [{"node": node, "held_at": "the declaration, line 1",
                       "evidence": "export function place() {}"} for node in nodes]}
    front.update(rest)
    return front


PREMISE = {"title": "Hand drift on order placement",
           "summary": "place() gained a line by hand; the human states the behavior is correct.",
           "said": "reconcile it, the behavior is right",
           "target": "backend",
           "files": [{"path": FILE, "change": "carries a stray line; behavior unchanged"},
                     {"path": SECOND, "change": "unchanged; reconciled at its current content"}]}


def premised(consumer: Path, front: dict | None = None) -> Path:
    path = consumer / "premise.yaml"
    path.write_text(yaml.safe_dump(front or PREMISE, sort_keys=False), encoding="utf-8")
    return path


def folded(consumer: Path, slug: str = "round", premise: dict | None = None):
    record = consumer / "siegard-reconcile" / f"{slug}.md"
    done = run("--fold", consumer / "backend", consumer / f"ws-{slug}",
               premised(consumer, premise), record)
    return done, record


# ---------------------------------------------------------------- --stage


def test_stage_assigns_the_stale_pairs_and_omits_the_current_unowed_one(consumer):
    done, workspace = staged(consumer)
    assert done.returncode == 0, done.stdout + done.stderr
    manifest = manifest_of(workspace)
    assert manifest["files"] == {FILE: {"nodes": [NODE, OTHER], "also": [],
                                        "pack": str(workspace / "packs"
                                                    / (FILE.replace("/", "__") + ".md"))}}
    assert manifest["all_current"] == [SECOND]
    assert [(entry["node"], entry["file"]) for entry in manifest["omitted"]] == [(NODE, SECOND)]


def test_the_pack_restates_each_node_byte_for_byte_and_names_its_source(consumer):
    _, workspace = staged(consumer)
    pack = Path(manifest_of(workspace)["files"][FILE]["pack"]).read_text(encoding="utf-8")
    for node in (NODE, OTHER):
        source = consumer / "specs" / f"{node}.md"
        assert source.read_text(encoding="utf-8").rstrip("\n") in pack, \
            "a pack is a reading copy; anything less than the node's own text is a summary"
        assert str(source) in pack, "a doubted line needs the one authority to open"
    assert "digest: sha256:" in pack


def test_the_candidate_index_names_every_assigned_node_with_its_files(consumer):
    _, workspace = staged(consumer)
    index = (workspace / "candidates.txt").read_text(encoding="utf-8")
    assert f"{NODE} — bound in this batch to: {FILE}" in index
    assert f"{OTHER} — bound in this batch to: {FILE}" in index


def test_a_taken_slug_is_a_stop_for_the_record_and_the_returns_alike(consumer):
    assert staged(consumer, "taken")[0].returncode == 0
    again, _ = staged(consumer, "taken")
    assert again.returncode == 2
    assert "already exists" in again.stderr


def test_two_files_one_return_name_would_share_is_a_stop_naming_both(consumer):
    for given in ("src/x/b__c.ts", "src/x__b/c.ts"):
        (consumer / "backend" / given).parent.mkdir(parents=True, exist_ok=True)
        (consumer / "backend" / given).write_text("export {}\n", encoding="utf-8")
    done, workspace = staged(consumer, files=[FILE, "src/x/b__c.ts", "src/x__b/c.ts"])
    assert done.returncode == 2
    assert "src/x/b__c.ts and src/x__b/c.ts share the pack and return name" in done.stderr, \
        "one return would stand for both files, and one of them would be bound unread"
    assert not workspace.exists()


def test_a_file_the_trace_binds_nothing_to_is_staged_under_unbound(consumer):
    loose = consumer / "backend/src/orders/loose.ts"
    loose.write_text("export {}\n", encoding="utf-8")
    done, workspace = staged(consumer, files=[FILE, SECOND, "src/orders/loose.ts"])
    assert done.returncode == 0
    assert manifest_of(workspace)["unbound"] == ["src/orders/loose.ts"]


def test_an_orphaned_binding_is_excluded_from_the_judgment_and_named(consumer):
    (consumer / "specs" / f"{OTHER}.md").unlink()
    done, workspace = staged(consumer)
    assert done.returncode == 1
    assert "not sound" in done.stdout + done.stderr, \
        "the fixture's specification references evidence; deleting it must break soundness " \
        "before staging, which is the situate stop — this test needs a node nothing references"


def test_a_current_pair_with_an_open_owed_finding_is_never_omitted(consumer, tmp_path):
    record = consumer / "siegard-reconcile" / "earlier.md"
    record.parent.mkdir(exist_ok=True)
    front = {"contract_version": "siegard-reconcile/3",
             "title": "Earlier round", "summary": "found against and never cleared.",
             "target": "backend",
             "files": [{"path": SECOND, "change": "judged earlier"}],
             "nodes": [{"node": NODE, "conforms": False,
                        "how": "the file states a cap no node holds",
                        "observed_at": [SECOND]}]}
    record.write_text(f"---\n{yaml.safe_dump(front, sort_keys=False)}---\n", encoding="utf-8")
    done, workspace = staged(consumer)
    assert done.returncode == 0
    manifest = manifest_of(workspace)
    assert manifest["omitted"] == [], \
        "a bind covered the pair's only symptom once; omitting it would do it again"
    assert manifest["files"][SECOND]["nodes"] == [NODE]


def test_an_audit_stages_every_standing_claim_and_omits_nothing(consumer):
    workspace = consumer / "ws-audit"
    done = run("--stage", consumer / "backend", consumer / "specs", "audit", workspace,
               FILE, SECOND, "--audit")
    assert done.returncode == 0, done.stdout + done.stderr
    manifest = manifest_of(workspace)
    assert manifest["audit"] is True
    assert manifest["omitted"] == [], \
        "an audit is the deliberate re-judgment of exactly the pairs the omission guard skips"
    assert manifest["files"][SECOND]["nodes"] == [NODE], \
        "the current, unowed pair is the one an audit exists to hand a judge"
    assert "staged as an audit" in done.stdout


def test_an_audit_stages_no_candidate_tier(consumer):
    """A candidate lets a judge attribute a fact its own nodes do not hold to a node another file
    carries. An audit asks whether one claim stands, and both answers a candidate separates release
    that same claim — binding the node that does hold the fact is a delivery's act, which no
    reconciliation performs. So the tier buys a better sentence about an outcome it cannot change,
    at the price of every candidate node a judge opens to write it, and an audit stages none."""
    workspace = consumer / "ws-audit"
    done = run("--stage", consumer / "backend", consumer / "specs", "audit", workspace,
               FILE, SECOND, "--audit")
    assert done.returncode == 0, done.stdout + done.stderr
    assert not (workspace / "candidates.txt").exists(), \
        "an audit writes no candidate index; there is nothing for a prompt to hand over"
    assert manifest_of(workspace)["candidates"] == {}
    assert "no candidate index" in done.stdout


def test_the_ordinary_route_still_stages_the_candidate_tier(consumer):
    """The opposite reason keeps it here: a misattribution reported as a gap is a false finding, a
    false finding blocks its node, and undoing one costs a fresh delegation over the whole file."""
    _, workspace = staged(consumer)
    assert (workspace / "candidates.txt").is_file()
    assert manifest_of(workspace)["candidates"] != {}


def test_an_audits_record_says_it_was_one(consumer):
    workspace = consumer / "ws-audit"
    run("--stage", consumer / "backend", consumer / "specs", "audit", workspace,
        FILE, SECOND, "--audit")
    save_return(consumer, "audit", FILE, clean_return([NODE, OTHER]))
    save_return(consumer, "audit", SECOND, clean_return([NODE]))
    record = consumer / "siegard-reconcile" / "audit.md"
    done = run("--fold", consumer / "backend", workspace, premised(consumer), record)
    assert done.returncode == 0, done.stdout + done.stderr
    front = yaml.safe_load(record.read_text(encoding="utf-8").split("---")[1])
    assert "Staged as an audit" in front["notes"], \
        "a later reader must know a clean answer here re-read standing claims on purpose"
    assert "pairs_omitted" not in front


def test_audit_is_a_mode_of_stage_alone(consumer):
    done = run("--check", consumer / "backend", "--audit")
    assert done.returncode == 2
    assert "--audit is a mode of --stage" in done.stderr


# ---------------------------------------------------------------- --rank


def test_rank_states_both_accretion_axes_as_counts(consumer):
    done = run("--encodes", "--rank", consumer / "backend")
    assert done.returncode == 0, done.stdout + done.stderr
    assert "files by bindings held" in done.stdout
    assert "nodes by files bound" in done.stdout
    assert f"2  backend/{FILE}" in done.stdout, "place.ts holds two bindings"
    assert f"2  {NODE}" in done.stdout, "the case node is bound to both files"
    assert "3 binding pair(s) over 2 file(s) and 2 node(s)" in done.stdout


def test_rank_holds_the_tail_back_and_all_lists_every_row(consumer):
    spec_root, target = consumer / "specs", consumer / "backend"
    for n in range(20):
        path = f"src/orders/extra{n:02d}.ts"
        (target / path).write_text(f"export const x{n} = {n};\n", encoding="utf-8")
        assert run("--bind", target, spec_root, OTHER, path).returncode == 0
    held = run("--encodes", "--rank", target)
    assert "more; --all lists every one" in held.stdout
    everything = run("--encodes", "--rank", target, "--all")
    assert "more; --all lists every one" not in everything.stdout
    assert "extra19.ts" in everything.stdout


def test_rank_is_a_mode_of_encodes_alone(consumer):
    done = run("--check", consumer / "backend", "--rank")
    assert done.returncode == 2
    assert "--rank is a mode of --encodes" in done.stderr


def test_rank_counts_only_the_named_targets_files(consumer, tmp_path):
    sibling = consumer / "elsewhere"
    (sibling / "src").mkdir(parents=True)
    (sibling / "src/other.ts").write_text("export {}\n", encoding="utf-8")
    assert run("--bind", consumer / "backend", consumer / "specs", OTHER,
               "../elsewhere/src/other.ts").returncode != 0, \
        "a path outside the target cannot be bound, so the fixture stays two-file"
    done = run("--encodes", "--rank", consumer / "backend")
    assert "elsewhere" not in done.stdout


# ---------------------------------------------------------------- --fold


def test_a_clean_return_clears_its_nodes_and_the_how_quotes_the_reading(consumer):
    staged(consumer)
    save_return(consumer, "round", FILE, clean_return([NODE, OTHER]))
    done, record = folded(consumer)
    assert done.returncode == 0, done.stdout + done.stderr
    front = yaml.safe_load(record.read_text(encoding="utf-8").split("---")[1])
    entries = {entry["node"]: entry for entry in front["nodes"]}
    assert entries[NODE]["conforms"] is True
    assert entries[NODE]["encoded_at"] == [FILE]
    assert "export function place() {}" in entries[NODE]["how"]
    assert [(e["node"], e["file"]) for e in front["pairs_omitted"]] == [(NODE, SECOND)]
    assert run("--reconciliation", record).returncode == 0
    assert run("--bind-record", consumer / "backend", consumer / "specs",
               record).returncode == 0


def test_an_unattributed_finding_holds_every_node_of_its_file_and_marks_the_uncontested_collateral(
        consumer):
    staged(consumer)
    front = clean_return([NODE])
    front["read"].append({"node": OTHER, "held_at": "nowhere",
                          "evidence": "nothing in the file states the evidence shape"})
    front["findings"] = [{"where": "the last line", "evidence": "// drift",
                          "cost": "prose carrying a fact no node holds",
                          "kind": "contradicts"}]
    save_return(consumer, "round", FILE, front)
    done, record = folded(consumer)
    assert done.returncode == 0, done.stdout + done.stderr
    entries = {entry["node"]: entry
               for entry in yaml.safe_load(record.read_text(encoding="utf-8")
                                           .split("---")[1])["nodes"]}
    assert entries[NODE]["conforms"] is False and entries[NODE].get("collateral") is True, \
        "nothing contested this node's own substance; the mark is what tells a reader so"
    assert entries[OTHER]["conforms"] is False and "collateral" not in entries[OTHER], \
        "a fact held nowhere is a substantive answer, not collateral"


def test_an_unstated_finding_blocks_no_binding_and_lands_in_its_own_list(consumer):
    """The class this contract exists for. A fact no node holds is the specification's, not the
    pair's: no rebind reaches it, so holding a binding hostage to it waits on a thing that never
    comes. The node its judge read it beside still binds on its own reading."""
    staged(consumer)
    front = clean_return([NODE, OTHER])
    front["findings"] = [{"where": "line 9", "evidence": "const DEFAULT = 'unavailable';",
                          "cost": "which ending an unclassified status resolves to lives only here",
                          "kind": "unstated", "node": NODE}]
    save_return(consumer, "round", FILE, front)
    done, record = folded(consumer)
    assert done.returncode == 0, done.stdout + done.stderr
    front_out = yaml.safe_load(record.read_text(encoding="utf-8").split("---")[1])
    assert [e["node"] for e in front_out["nodes"] if e["conforms"] is False] == [], \
        "an unstated fact is not a contradiction; it blocks no node"
    assert front_out["unstated"] == [{
        "file": FILE, "where": "line 9", "evidence": "const DEFAULT = 'unavailable';",
        "cost": "which ending an unclassified status resolves to lives only here"}], \
        "it lands keyed by file: a fact no node holds has no node to be about"
    assert "Unstated: 1 fact(s)" in front_out["notes"]


def test_text_restating_a_held_fact_blocks_no_binding_and_lands_in_its_own_list(consumer):
    """A comment saying a node's fact while the code holds it too is prose, not a contradiction:
    the pair conforms and binds, and the record lists the text for the route that removes it —
    and `--owed` lists it for as long as the quoted text is in the file."""
    path = consumer / "backend" / FILE
    path.write_text(path.read_text(encoding="utf-8") + "// a case opens on an alert\n",
                    encoding="utf-8")
    staged(consumer)
    front = clean_return([NODE, OTHER])
    front["findings"] = [{"where": "line 2", "evidence": "// a case opens on an alert",
                          "cost": "the rule is said again in prose beside the code that holds it",
                          "kind": "restates", "node": NODE}]
    save_return(consumer, "round", FILE, front)
    done, record = folded(consumer)
    assert done.returncode == 0, done.stdout + done.stderr
    front_out = yaml.safe_load(record.read_text(encoding="utf-8").split("---")[1])
    assert [e["node"] for e in front_out["nodes"] if e["conforms"] is False] == []
    assert front_out["restates"] == [{
        "file": FILE, "where": "line 2", "evidence": "// a case opens on an alert",
        "cost": "the rule is said again in prose beside the code that holds it", "node": NODE}]
    assert "Restates: 1 place(s)" in front_out["notes"]
    assert run("--reconciliation", record).returncode == 0
    assert run("--bind-record", consumer / "backend", consumer / "specs", record).returncode == 0
    owed = run("--owed", consumer / "backend")
    assert "1 place(s) the records name where text in the source restates" in owed.stdout
    assert f"{FILE} — line 2 ({NODE})" in owed.stdout


def test_an_unstated_finding_is_routed_on_its_word_not_on_naming_a_node(consumer):
    """Its judge named the node it stood beside — where it read the fact, not what the fact
    belongs to. Routing on `node` instead of on `kind` is exactly the fold that put a
    specification gap onto whichever node shared its file."""
    staged(consumer)
    front = clean_return([NODE, OTHER])
    front["findings"] = [{"where": "line 4", "evidence": "throw new NotResolvedError();",
                          "cost": "what the call answers when it cannot resolve is stated nowhere",
                          "kind": "unstated"}]
    save_return(consumer, "round", FILE, front)
    done, record = folded(consumer)
    assert done.returncode == 0, done.stdout + done.stderr
    front_out = yaml.safe_load(record.read_text(encoding="utf-8").split("---")[1])
    assert all(e["conforms"] is True for e in front_out["nodes"]), \
        "naming no node makes it collateral only when it is a contradiction"
    assert len(front_out["unstated"]) == 1


def test_a_finding_naming_a_batch_node_lands_on_it_wherever_its_own_judge_stood(consumer):
    staged(consumer)
    front = clean_return([NODE, OTHER])
    front["findings"] = [{"where": "line 2", "evidence": "// drift",
                          "cost": "states a fact differently from the node",
                          "kind": "contradicts", "node": NODE}]
    save_return(consumer, "round", FILE, front)
    done, record = folded(consumer)
    assert done.returncode == 0
    entries = {entry["node"]: entry
               for entry in yaml.safe_load(record.read_text(encoding="utf-8")
                                           .split("---")[1])["nodes"]}
    assert entries[NODE]["conforms"] is False and "// drift" in entries[NODE]["how"]
    assert entries[OTHER]["conforms"] is True, "a named finding lands on its node and nowhere else"


def test_a_finding_naming_a_node_outside_the_batch_blocks_nothing_and_lands_in_notes(consumer):
    staged(consumer)
    front = clean_return([NODE, OTHER])
    front["findings"] = [{"where": "line 1", "evidence": "export function place() {}",
                          "cost": "a fact a sibling context governs", "kind": "contradicts",
                          "node": "rules/troubleshooting/case-transitions"}]
    save_return(consumer, "round", FILE, front)
    done, record = folded(consumer)
    assert done.returncode == 0
    front = yaml.safe_load(record.read_text(encoding="utf-8").split("---")[1])
    assert all(entry["conforms"] for entry in front["nodes"])
    assert "rules/troubleshooting/case-transitions" in front["notes"]
    assert "owed a route of its own" in front["notes"]


def test_a_fact_that_left_one_of_two_files_blocks_the_node_and_hands_the_release_route(consumer):
    with (consumer / "backend" / SECOND).open("a", encoding="utf-8") as drifted:
        drifted.write("// drift too\n")
    staged(consumer)
    save_return(consumer, "round", FILE, clean_return([NODE, OTHER]))
    second = {"read": [{"node": NODE, "held_at": "nowhere",
                        "evidence": "nothing in the file answers for the case"}]}
    save_return(consumer, "round", SECOND, second)
    done, record = folded(consumer)
    assert done.returncode == 0, done.stdout + done.stderr
    entries = {entry["node"]: entry
               for entry in yaml.safe_load(record.read_text(encoding="utf-8")
                                           .split("---")[1])["nodes"]}
    assert entries[NODE]["conforms"] is False
    assert sorted(entries[NODE]["observed_at"]) == [SECOND, FILE]
    assert "`--release ... --node` naming that pair alone" in entries[NODE]["how"], \
        "the pair that stopped holding the fact has exactly one exit, and the record names it"
    assert "collateral" not in entries[NODE], "a fact that left a file is substance, not collateral"


def binding_of(consumer: Path, node: str) -> dict:
    return next(e for e in json.loads((consumer / "siegard-trace.json").read_text(
        encoding="utf-8"))["bindings"] if e["node"] == node)


def file_digest(consumer: Path, given: str) -> str:
    return "sha256:" + hashlib.sha256((consumer / "backend" / given).read_bytes()).hexdigest()


def test_a_sibling_read_nowhere_leaves_the_holders_bound_and_a_release_owed(consumer):
    """«A reconciliation binds each pair on its own file's judgment» (SPEC-005 R10): the file
    that still holds the fact is bound, and the one read nowhere stays as it stood, its release
    handed to a person with the invocation ready."""
    with (consumer / "backend" / SECOND).open("a", encoding="utf-8") as drifted:
        drifted.write("// drift too\n")
    staged(consumer)
    save_return(consumer, "round", FILE, clean_return([NODE, OTHER]))
    save_return(consumer, "round", SECOND, {"read": [{
        "node": NODE, "held_at": "nowhere. The file bills; it opens no case",
        "evidence": "export function bill() {}"}]})
    done, record = folded(consumer)
    assert done.returncode == 0, done.stdout + done.stderr
    front = yaml.safe_load(record.read_text(encoding="utf-8").split("---\n")[1])
    assert front["contract_version"] == "siegard-reconcile/11"
    [entry] = [e for e in front["nodes"] if e["node"] == NODE]
    assert entry["conforms"] is False
    assert entry["encoded_at"] == [FILE]
    assert sorted(entry["observed_at"]) == sorted([FILE, SECOND])
    gate = run("--reconciliation", record)
    assert gate.returncode == 0, gate.stdout + gate.stderr

    before = {f["path"]: f["digest"] for f in binding_of(consumer, NODE)["files"]}
    bound = run("--bind-record", consumer / "backend", consumer / "specs", record)
    assert bound.returncode == 0, bound.stdout + bound.stderr
    after = {f["path"]: f["digest"] for f in binding_of(consumer, NODE)["files"]}
    assert after[f"backend/{FILE}"] == file_digest(consumer, FILE), "the holder is bound"
    assert after[f"backend/{SECOND}"] == before[f"backend/{SECOND}"], \
        "the pair read nowhere stays as it stood until a person releases it"
    assert "a release is owed, and it is a person's decision" in bound.stdout
    assert (f"{NODE}: {SECOND} read `nowhere`, still held in {FILE} — to release those pairs "
            f"alone, run trace.py --release {consumer / 'backend'} {SECOND} --node {NODE}") \
        in bound.stdout
    assert f"node(s) of {record.name} the judgment did not clear" not in bound.stdout, \
        "a node bound on its holders is not one this bind wrote none of"


UNREAD = "src/orders/refund.ts"


def bound_outside_the_set(consumer: Path) -> str:
    """NODE bound to a third file no reconciliation of these tests reads, and its stamp."""
    (consumer / "backend" / UNREAD).write_text("export function refund() {}\n", encoding="utf-8")
    assert run("--bind", consumer / "backend", consumer / "specs", NODE, UNREAD).returncode == 0
    return {f["path"]: f for f in binding_of(consumer, NODE)["files"]}[f"backend/{UNREAD}"]


def test_the_handed_release_drops_the_pair_read_nowhere_and_no_file_outside_the_set(consumer):
    """«the file that stopped holding it is a release a person decides» (SPEC-005 R10): the
    invocation the receipt hands drops that pair alone — a file the node is bound to outside the
    reconciled set keeps its binding and the stamp it had, and the holder stays bound."""
    third = bound_outside_the_set(consumer)
    with (consumer / "backend" / SECOND).open("a", encoding="utf-8") as drifted:
        drifted.write("// drift too\n")
    staged(consumer)
    save_return(consumer, "round", FILE, clean_return([NODE, OTHER]))
    save_return(consumer, "round", SECOND, {"read": [{
        "node": NODE, "held_at": "nowhere. The file bills; it opens no case",
        "evidence": "export function bill() {}"}]})
    _, record = folded(consumer)
    bound = run("--bind-record", consumer / "backend", consumer / "specs", record)
    assert bound.returncode == 0, bound.stdout + bound.stderr
    other = binding_of(consumer, OTHER)
    released = run("--release", consumer / "backend", SECOND, "--node", NODE)
    assert released.returncode == 0, released.stdout + released.stderr
    files = {f["path"]: f for f in binding_of(consumer, NODE)["files"]}
    assert sorted(files) == [f"backend/{FILE}", f"backend/{UNREAD}"]
    assert files[f"backend/{UNREAD}"] == third, "a file nobody read keeps the stamp it had"
    assert f"read `nowhere` in {record.name}" in released.stdout
    assert binding_of(consumer, OTHER) == other, "another node's binding is not this release's"


def test_a_node_no_file_of_the_set_holds_is_handed_its_release_too(consumer):
    """A node read `nowhere` on every file of the set binds none of them, and the bind hands the
    release of each pair it still claims rather than leaving it as it stood with no door."""
    bound_outside_the_set(consumer)
    with (consumer / "backend" / SECOND).open("a", encoding="utf-8") as drifted:
        drifted.write("// drift too\n")
    staged(consumer)
    save_return(consumer, "round", FILE, {"read": [
        {"node": NODE, "held_at": "nowhere. The file places; it opens no case",
         "evidence": "export function place() {}"},
        {"node": OTHER, "held_at": "the declaration, line 1",
         "evidence": "export function place() {}"}]})
    save_return(consumer, "round", SECOND, {"read": [{
        "node": NODE, "held_at": "nowhere. The file bills; it opens no case",
        "evidence": "export function bill() {}"}]})
    _, record = folded(consumer)
    bound = run("--bind-record", consumer / "backend", consumer / "specs", record)
    assert bound.returncode == 0, bound.stdout + bound.stderr
    assert (f"{NODE}: {SECOND}, {FILE} read `nowhere`, no file of the set holds it — to release "
            f"those pairs alone, run trace.py --release {consumer / 'backend'} {SECOND} {FILE} "
            f"--node {NODE}") in bound.stdout
    released = run("--release", consumer / "backend", FILE, SECOND, "--node", NODE)
    assert released.returncode == 0, released.stdout + released.stderr
    assert [f["path"] for f in binding_of(consumer, NODE)["files"]] == [f"backend/{UNREAD}"]


def test_a_pair_no_record_reads_nowhere_is_never_released(consumer):
    """A release rests on a judgment that the file does not carry the node's fact: with no
    record reading the pair `nowhere`, or a file the node is not bound to, the whole call is
    refused and the trace is left as it was."""
    trace_file = consumer / "siegard-trace.json"
    before = trace_file.read_text(encoding="utf-8")
    refused = run("--release", consumer / "backend", SECOND, "--node", NODE)
    assert refused.returncode == 1
    assert f"backend/{SECOND}: no reconciliation record reads it `nowhere` for {NODE}" \
        in refused.stdout
    refused = run("--release", consumer / "backend", SECOND, "--node", OTHER)
    assert refused.returncode == 1
    assert f"{SECOND}: {OTHER} is not bound to it" in refused.stdout
    assert trace_file.read_text(encoding="utf-8") == before
    twice = run("--release", consumer / "backend", SECOND, "--node", NODE, "--node", OTHER)
    assert twice.returncode != 0 and "--release takes one --node" in twice.stderr


def test_a_finding_against_the_node_binds_none_of_its_files(consumer):
    """R10 binds a holder only where nothing stands against the node: a contradiction in a
    sibling, or an unattributed finding on a file bound to it, holds every pair as it stood."""
    with (consumer / "backend" / SECOND).open("a", encoding="utf-8") as drifted:
        drifted.write("// drift too\n")
    staged(consumer)
    save_return(consumer, "round", FILE, clean_return([NODE, OTHER]))
    save_return(consumer, "round", SECOND, {
        "read": [{"node": NODE, "held_at": "nowhere", "evidence": "export function bill() {}"}],
        "findings": [{"file": SECOND, "where": "line 1", "evidence": "export function bill() {}",
                      "cost": "a bill opens a case the node forbids", "kind": "contradicts",
                      "node": NODE}]})
    done, record = folded(consumer)
    assert done.returncode == 0, done.stdout + done.stderr
    [entry] = [e for e in yaml.safe_load(record.read_text(encoding="utf-8").split("---\n")[1])
               ["nodes"] if e["node"] == NODE]
    assert entry["conforms"] is False and "encoded_at" not in entry

    taint_slug = "tainted"
    staged(consumer, slug=taint_slug)
    save_return(consumer, taint_slug, FILE, clean_return(
        [NODE, OTHER], findings=[{"file": FILE, "where": "line 2", "evidence": "// drift",
                                  "cost": "says a fact no node holds", "kind": "contradicts"}]))
    save_return(consumer, taint_slug, SECOND, {"read": [{
        "node": NODE, "held_at": "nowhere", "evidence": "export function bill() {}"}]})
    done, record = folded(consumer, slug=taint_slug)
    assert done.returncode == 0, done.stdout + done.stderr
    [entry] = [e for e in yaml.safe_load(record.read_text(encoding="utf-8").split("---\n")[1])
               ["nodes"] if e["node"] == NODE]
    assert entry["conforms"] is False and "encoded_at" not in entry


def test_a_record_encoding_a_path_it_did_not_observe_is_refused(consumer):
    with (consumer / "backend" / SECOND).open("a", encoding="utf-8") as drifted:
        drifted.write("// drift too\n")
    staged(consumer)
    save_return(consumer, "round", FILE, clean_return([NODE, OTHER]))
    save_return(consumer, "round", SECOND, {"read": [{
        "node": NODE, "held_at": "nowhere", "evidence": "export function bill() {}"}]})
    _, record = folded(consumer)
    text = record.read_text(encoding="utf-8")
    front = yaml.safe_load(text.split("---\n")[1])
    for entry in front["nodes"]:
        if entry["node"] == NODE:
            entry["observed_at"] = [SECOND]
    record.write_text("---\n" + yaml.safe_dump(front, sort_keys=False) + "---\n"
                      + text.split("---\n", 2)[2], encoding="utf-8")
    gate = run("--reconciliation", record)
    assert gate.returncode == 1
    assert (f"{NODE}: encoded_at names {FILE}, which its observed_at does not") in gate.stdout


def test_a_fact_held_nowhere_with_no_finding_binds_nothing_and_says_why(consumer):
    staged(consumer)
    front = clean_return([NODE])
    front["read"].append({"node": OTHER, "held_at": "nowhere",
                          "evidence": "nothing in the file states the evidence shape"})
    save_return(consumer, "round", FILE, front)
    done, record = folded(consumer)
    assert done.returncode == 0
    entries = {entry["node"]: entry
               for entry in yaml.safe_load(record.read_text(encoding="utf-8")
                                           .split("---")[1])["nodes"]}
    assert entries[OTHER]["conforms"] is False
    assert "no named file holds this fact now" in entries[OTHER]["how"], \
        "clearing by silence would rebind a file the judge just read the fact out of"


def test_a_return_short_one_node_is_a_delegation_to_run_again(consumer):
    staged(consumer)
    save_return(consumer, "round", FILE, clean_return([NODE]))
    done, _ = folded(consumer)
    assert done.returncode == 1
    assert OTHER in done.stdout and "run again" in done.stdout, \
        "a fold that filled the gap itself would clear the missing node by silence"


def test_a_return_answering_for_a_node_it_was_never_handed_is_refused(consumer):
    staged(consumer)
    front = clean_return([NODE, OTHER])
    front["read"].append({"node": "rules/troubleshooting/case-transitions",
                          "held_at": "line 1", "evidence": "export function place() {}"})
    save_return(consumer, "round", FILE, front)
    done, _ = folded(consumer)
    assert done.returncode == 1
    assert "never answered for in `read`" in done.stdout


def test_a_return_giving_a_key_twice_is_refused_by_name(consumer):
    staged(consumer)
    path = save_return(consumer, "round", FILE, clean_return([NODE, OTHER]))
    first = yaml.safe_dump(clean_return([NODE]), sort_keys=False)
    path.write_text(first + path.read_text(encoding="utf-8"), encoding="utf-8")
    done, record = folded(consumer)
    assert done.returncode == 1
    assert "`read` is given twice" in done.stdout, \
        "a plain load keeps the second block and drops the first without a word"
    assert not record.exists()


def test_the_pack_header_hands_the_judge_the_spelling_a_finding_echoes(consumer):
    _, workspace = staged(consumer)
    pack = Path(manifest_of(workspace)["files"][FILE]["pack"]).read_text(encoding="utf-8")
    assert f"# named in a finding's `file` as: {FILE} — copy this spelling" in pack, \
        "a judge handed only the resolved path composes the spelling, and under a target root " \
        "holding its own `src/` the toplevel's spelling and the target's differ"


def test_a_finding_spelled_from_the_toplevel_is_refused_naming_the_targets_spelling(consumer):
    staged(consumer)
    front = clean_return([NODE, OTHER])
    front["findings"] = [{"file": f"backend/{FILE}", "where": "line 2", "evidence": "// drift",
                          "cost": "states a fact differently from the node",
                          "kind": "contradicts", "node": NODE}]
    save_return(consumer, "round", FILE, front)
    done, _ = folded(consumer)
    assert done.returncode == 1
    assert f"a finding names backend/{FILE}, and this subagent read {FILE}, which is the " \
           f"spelling its pack header hands it" in done.stdout


def transcript_of(path: Path, *assistant_blocks: list[dict]) -> Path:
    entries = [{"type": "user", "message": {"role": "user", "content": "judge the pack"}}]
    entries += [{"type": "assistant", "message": {"role": "assistant", "content": blocks}}
                for blocks in assistant_blocks]
    path.write_text("".join(json.dumps(e) + "\n" for e in entries), encoding="utf-8")
    return path


def test_save_return_copies_the_delegation_s_final_reply_byte_for_byte(consumer):
    _, workspace = staged(consumer)
    reply = yaml.safe_dump(clean_return([NODE, OTHER]), sort_keys=False).replace(
        "export function place() {}", "if (a < b && c) -> place()")
    transcript = transcript_of(consumer / "agent.jsonl",
                               [{"type": "tool_use", "name": "Read", "input": {}}],
                               [{"type": "text", "text": reply}])
    done = run("--save-return", consumer / "backend", workspace, FILE, transcript)
    assert done.returncode == 0, done.stdout + done.stderr
    saved = consumer / "siegard-reconcile" / "round.returns" / "src__orders__place.ts.yaml"
    assert saved.read_text(encoding="utf-8") == reply, \
        "the transcript holds what the delegation wrote; a notification holds it re-rendered"
    assert folded(consumer)[0].returncode == 0


def test_a_fenced_reply_is_saved_as_written_and_the_fold_refuses_it_by_name(consumer):
    """The saved return is the reply's bytes and nothing else, so a fence the judge wrote stays;
    the fold reads what was saved, finds no YAML, and names the delegation to run again — it never
    strips the fence and reads a return nobody wrote."""
    _, workspace = staged(consumer)
    reply = "```yaml\n" + yaml.safe_dump(clean_return([NODE, OTHER]), sort_keys=False) + "```\n"
    transcript = transcript_of(consumer / "agent.jsonl", [{"type": "text", "text": reply}])
    assert run("--save-return", consumer / "backend", workspace, FILE, transcript).returncode == 0
    saved = consumer / "siegard-reconcile" / "round.returns" / "src__orders__place.ts.yaml"
    assert saved.read_text(encoding="utf-8") == reply
    done, record = folded(consumer)
    assert done.returncode == 1, done.stdout + done.stderr
    assert f"{FILE}: the return does not parse" in done.stdout
    assert not record.exists()


def test_save_returns_finds_each_return_by_the_pack_its_prompt_names(consumer):
    """`--save-returns` saves a wave whole: each pending return from the transcript whose
    spawning prompt names that file's pack, the later of two that name one, verbatim; a
    transcript that has not answered leaves its return pending, and one naming no pack is read
    for nothing."""
    _, workspace = staged(consumer)
    pack = manifest_of(workspace)["files"][FILE]["pack"]
    agents = consumer / "agents"
    agents.mkdir()
    first = yaml.safe_dump(clean_return([NODE, OTHER]), sort_keys=False)
    later = first.replace("export function place() {}", "export function place(): void {}")

    def spawned(name: str, prompt: str, *blocks: list[dict]) -> Path:
        path = transcript_of(agents / name, *blocks)
        entries = path.read_text(encoding="utf-8").splitlines()
        entries[0] = json.dumps({"type": "user", "message": {"role": "user", "content": prompt}})
        path.write_text("\n".join(entries) + "\n", encoding="utf-8")
        return path

    older = spawned("a.jsonl", f"file = {FILE}; pack = {pack}", [{"type": "text", "text": first}])
    newer = spawned("b.jsonl", f"pack = {pack}", [{"type": "text", "text": later}])
    os.utime(older, (1, 1))
    spawned("c.jsonl", "pack = /elsewhere/packs/other.md", [{"type": "text", "text": "x"}])
    done = run("--save-returns", consumer / "backend", workspace, agents)
    assert done.returncode == 0, done.stdout + done.stderr
    saved = consumer / "siegard-reconcile" / "round.returns" / "src__orders__place.ts.yaml"
    assert saved.read_text(encoding="utf-8") == later, \
        "the subagent ran twice over one pack, and the answer that came last is the one saved"
    assert "saved 1 return(s)" in done.stdout
    assert "0 pending" in done.stdout
    assert newer.is_file()


def test_save_returns_leaves_a_subagent_that_has_not_answered_pending(consumer):
    _, workspace = staged(consumer)
    pack = manifest_of(workspace)["files"][FILE]["pack"]
    agents = consumer / "agents"
    agents.mkdir()
    path = transcript_of(agents / "a.jsonl", [{"type": "tool_use", "name": "Read", "input": {}}])
    lines = path.read_text(encoding="utf-8").splitlines()
    lines[0] = json.dumps({"type": "user", "message": {"role": "user", "content": f"pack = {pack}"}})
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    done = run("--save-returns", consumer / "backend", workspace, agents)
    assert done.returncode == 0, done.stdout + done.stderr
    assert f"have not answered yet: {FILE}" in done.stdout
    assert not (consumer / "siegard-reconcile" / "round.returns"
                / "src__orders__place.ts.yaml").exists()


def spawned_for(path: Path, pack: str, *blocks: list[dict]) -> Path:
    """A subagent transcript whose spawning prompt names the pack, as the harness writes one."""
    made = transcript_of(path, *blocks)
    entries = made.read_text(encoding="utf-8").splitlines()
    entries[0] = json.dumps({"type": "user", "message": {"role": "user", "content": f"pack = {pack}"}})
    made.write_text("\n".join(entries) + "\n", encoding="utf-8")
    return made


def test_wait_returns_at_once_for_a_wave_whose_returns_have_all_arrived(consumer):
    """R36: `--wait` is one command that ends on the receipt reading `0 pending` for the wave."""
    _, workspace = staged(consumer)
    pack = manifest_of(workspace)["files"][FILE]["pack"]
    agents = consumer / "agents"
    agents.mkdir()
    reply = yaml.safe_dump(clean_return([NODE, OTHER]), sort_keys=False)
    spawned_for(agents / "a.jsonl", pack, [{"type": "text", "text": reply}])
    done = run("--save-returns", consumer / "backend", workspace, agents, "--wait", 1)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "wave 1: 1 of 1 saved, 0 pending" in done.stdout
    assert "wave 1 closed" in done.stdout and "this command saved 1 return(s)" in done.stdout
    assert (consumer / "siegard-reconcile" / "round.returns" / "src__orders__place.ts.yaml").is_file()


def test_wait_ends_open_and_names_what_is_pending_once_within_has_passed(consumer):
    _, workspace = staged(consumer)
    pack = manifest_of(workspace)["files"][FILE]["pack"]
    agents = consumer / "agents"
    agents.mkdir()
    spawned_for(agents / "a.jsonl", pack, [{"type": "tool_use", "name": "Read", "input": {}}])
    done = run("--save-returns", consumer / "backend", workspace, agents, "--wait", 1,
               "--within", "0.4")
    assert done.returncode == 1, done.stdout + done.stderr
    assert f"1 pending: {FILE}" in done.stdout
    assert "wave 1 open after" in done.stdout and "this command saved 0 return(s)" in done.stdout
    assert not (consumer / "siegard-reconcile" / "round.returns"
                / "src__orders__place.ts.yaml").exists()


def test_wait_saves_a_return_that_arrives_while_it_holds_the_command(consumer):
    _, workspace = staged(consumer)
    pack = manifest_of(workspace)["files"][FILE]["pack"]
    agents = consumer / "agents"
    agents.mkdir()
    spawned_for(agents / "a.jsonl", pack, [{"type": "tool_use", "name": "Read", "input": {}}])
    waiting = subprocess.Popen(
        [sys.executable, "-B", str(TRACE_PY), "--save-returns", str(consumer / "backend"),
         str(workspace), str(agents), "--wait", "1", "--within", "30"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    time.sleep(0.6)
    reply = yaml.safe_dump(clean_return([NODE, OTHER]), sort_keys=False)
    spawned_for(agents / "a.jsonl", pack, [{"type": "text", "text": reply}])
    out, err = waiting.communicate(timeout=60)
    assert waiting.returncode == 0, out + err
    assert "wave 1 closed" in out and "this command saved 1 return(s)" in out


def test_wait_refuses_a_wave_the_staging_did_not_cut_and_a_mode_that_is_not_the_save(consumer):
    _, workspace = staged(consumer)
    agents = consumer / "agents"
    agents.mkdir()
    absent = run("--save-returns", consumer / "backend", workspace, agents, "--wait", 2)
    assert absent.returncode == 2 and "names none of them" in absent.stderr
    elsewhere = run("--check", consumer / "backend", "--wait", 1)
    assert elsewhere.returncode == 2 and "--wait is a mode of --save-returns" in elsewhere.stderr
    alone = run("--save-returns", consumer / "backend", workspace, agents, "--within", "5")
    assert alone.returncode == 2 and "--within is a mode of --wait" in alone.stderr


def test_save_return_refuses_a_delegation_that_has_not_answered(consumer):
    _, workspace = staged(consumer)
    transcript = transcript_of(consumer / "agent.jsonl",
                               [{"type": "text", "text": "reading"},
                                {"type": "tool_use", "name": "Read", "input": {}}])
    done = run("--save-return", consumer / "backend", workspace, FILE, transcript)
    assert done.returncode == 2
    assert "has not answered yet" in done.stderr
    assert not (consumer / "siegard-reconcile" / "round.returns"
                / "src__orders__place.ts.yaml").exists()


def handback_transcript(path: Path, *handbacks: tuple[str, bool | None],
                        after: list[dict] | None = None) -> Path:
    """A delegation's transcript as the harness writes a hand-back: each `(message, delivered)`
    is a `SubagentHandback` call followed by its result — `success` as given, or no result at all
    where `delivered` is None — and `after` is an assistant turn written once the calls were made."""
    entries = [{"type": "user", "message": {"role": "user", "content": "judge the pack"}},
               {"type": "assistant", "message": {"role": "assistant", "content": [
                   {"type": "tool_use", "id": "read", "name": "Read", "input": {}}]}}]
    for n, (message, delivered) in enumerate(handbacks):
        entries.append({"type": "assistant", "message": {"role": "assistant", "content": [
            {"type": "tool_use", "id": f"hand-{n}", "name": "SubagentHandback",
             "input": {"message": message}}]}})
        if delivered is not None:
            said = ("Report delivered to your caller." if delivered
                    else "The report was not delivered.")
            entries.append({"type": "user",
                            "message": {"role": "user", "content": [
                                {"type": "tool_result", "tool_use_id": f"hand-{n}",
                                 "content": [{"type": "text", "text": json.dumps(
                                     {"success": delivered, "message": said})}]}]},
                            "toolUseResult": {"success": delivered, "message": said}})
    if after is not None:
        entries.append({"type": "assistant", "message": {"role": "assistant", "content": after}})
    path.write_text("".join(json.dumps(e) + "\n" for e in entries), encoding="utf-8")
    return path


def test_save_return_copies_a_delivered_hand_back_s_message_byte_for_byte(consumer):
    """A delegation that hands back ends in the hand-back call: its answer is the call's
    `message`, which the harness delivered to the caller, not a final text it never wrote."""
    _, workspace = staged(consumer)
    reply = yaml.safe_dump(clean_return([NODE, OTHER]), sort_keys=False).replace(
        "export function place() {}", "if (a < b && c) -> place()")
    transcript = handback_transcript(consumer / "agent.jsonl", (reply, True))
    done = run("--save-return", consumer / "backend", workspace, FILE, transcript)
    assert done.returncode == 0, done.stdout + done.stderr
    saved = consumer / "siegard-reconcile" / "round.returns" / "src__orders__place.ts.yaml"
    assert saved.read_text(encoding="utf-8") == reply
    assert folded(consumer)[0].returncode == 0


def test_save_return_reads_the_hand_back_and_never_the_text_written_after_it(consumer):
    """Text a delegation writes after its delivered hand-back reached no caller; saving it would
    put a sentence nobody asked for where the fold reads the judgment."""
    _, workspace = staged(consumer)
    reply = yaml.safe_dump(clean_return([NODE, OTHER]), sort_keys=False)
    transcript = handback_transcript(
        consumer / "agent.jsonl", (reply, True),
        after=[{"type": "text", "text": "I've sent the report to the calling agent."}])
    assert run("--save-return", consumer / "backend", workspace, FILE,
               transcript).returncode == 0
    saved = consumer / "siegard-reconcile" / "round.returns" / "src__orders__place.ts.yaml"
    assert saved.read_text(encoding="utf-8") == reply


def test_save_return_reads_the_last_hand_back_the_harness_delivered(consumer):
    _, workspace = staged(consumer)
    reply = yaml.safe_dump(clean_return([NODE, OTHER]), sort_keys=False)
    transcript = handback_transcript(consumer / "agent.jsonl",
                                     ("read: []", True), ("not yaml at all", False), (reply, True))
    assert run("--save-return", consumer / "backend", workspace, FILE,
               transcript).returncode == 0
    saved = consumer / "siegard-reconcile" / "round.returns" / "src__orders__place.ts.yaml"
    assert saved.read_text(encoding="utf-8") == reply


@pytest.mark.parametrize("delivered", [False, None], ids=["refused", "unanswered"])
def test_save_return_refuses_a_hand_back_the_harness_never_delivered(consumer, delivered):
    _, workspace = staged(consumer)
    reply = yaml.safe_dump(clean_return([NODE, OTHER]), sort_keys=False)
    transcript = handback_transcript(consumer / "agent.jsonl", (reply, delivered))
    done = run("--save-return", consumer / "backend", workspace, FILE, transcript)
    assert done.returncode == 2
    assert "holds no delivered hand-back" in done.stderr
    assert "has not answered yet" in done.stderr
    assert not (consumer / "siegard-reconcile" / "round.returns"
                / "src__orders__place.ts.yaml").exists()


def test_save_return_refuses_a_delivered_hand_back_carrying_no_text(consumer):
    _, workspace = staged(consumer)
    transcript = handback_transcript(consumer / "agent.jsonl", ("  \n", True))
    done = run("--save-return", consumer / "backend", workspace, FILE, transcript)
    assert done.returncode == 2
    assert "delivered hand-back carries no text in `message`" in done.stderr


def test_save_return_refuses_a_file_the_staging_never_asked_about(consumer):
    _, workspace = staged(consumer)
    transcript = transcript_of(consumer / "agent.jsonl", [{"type": "text", "text": "read: []"}])
    done = run("--save-return", consumer / "backend", workspace, "src/orders/stray.ts",
               transcript)
    assert done.returncode == 2
    assert "neither a staged file nor a node staged for certification" in done.stderr


def test_save_return_reports_what_the_wave_still_waits_for_from_disk(consumer):
    """The one count of pending returns is read from the returns directory, by the names the
    manifest's waves spell: the harness delivers several notifications in one turn and some inside
    the turn that spawned the wave, so a tally the session keeps undercounts what arrived."""
    _, workspace = audited(consumer)
    reply = yaml.safe_dump(clean_return([NODE, OTHER]), sort_keys=False)
    transcript = transcript_of(consumer / "agent.jsonl", [{"type": "text", "text": reply}])
    done = run("--save-return", consumer / "backend", workspace, FILE, transcript)
    assert done.returncode == 0, done.stdout + done.stderr
    assert f"wave 1: 1 of 2 saved, 1 pending: {SECOND}" in done.stdout
    reply = yaml.safe_dump(clean_return([NODE]), sort_keys=False)
    transcript = transcript_of(consumer / "agent2.jsonl", [{"type": "text", "text": reply}])
    done = run("--save-return", consumer / "backend", workspace, SECOND, transcript)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "wave 1: 2 of 2 saved, 0 pending" in done.stdout
    assert "the fold will refuse it" not in done.stdout


def test_save_return_counts_the_staging_where_the_manifest_cuts_no_waves(consumer):
    _, workspace = audited(consumer)
    manifest = manifest_of(workspace)
    del manifest["waves"]
    (workspace / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    reply = yaml.safe_dump(clean_return([NODE, OTHER]), sort_keys=False)
    transcript = transcript_of(consumer / "agent.jsonl", [{"type": "text", "text": reply}])
    done = run("--save-return", consumer / "backend", workspace, FILE, transcript)
    assert done.returncode == 0, done.stdout + done.stderr
    assert f"staging: 1 of 2 saved, 1 pending: {SECOND}" in done.stdout


def test_save_return_says_when_the_fold_will_refuse_what_it_saved(consumer):
    """Saved is the whole claim the pending count makes; a return the fold will refuse is saved,
    counted, and named now — by the fold's own rule — while the delegation can still run again
    inside its wave. The bytes stay as written."""
    _, workspace = audited(consumer)
    reply = "```yaml\n" + yaml.safe_dump(clean_return([NODE, OTHER]), sort_keys=False) + "```\n"
    transcript = transcript_of(consumer / "agent.jsonl", [{"type": "text", "text": reply}])
    done = run("--save-return", consumer / "backend", workspace, FILE, transcript)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "the fold will refuse it: the return does not parse" in done.stdout
    assert "a subagent to run again with its prompt fixed" in done.stdout
    assert f"wave 1: 1 of 2 saved, 1 pending: {SECOND}" in done.stdout
    saved = consumer / "siegard-reconcile" / "round.returns" / "src__orders__place.ts.yaml"
    assert saved.read_text(encoding="utf-8") == reply
    reply = yaml.safe_dump(clean_return([NODE]), sort_keys=False)
    transcript = transcript_of(consumer / "agent2.jsonl", [{"type": "text", "text": reply}])
    done = run("--save-return", consumer / "backend", workspace, FILE, transcript)
    assert "the fold will refuse it: read: no entry for" in done.stdout


def test_save_return_accepts_a_certification_by_the_name_the_wave_spells(consumer):
    """The staging receipt and the manifest's waves name a certification `certify__<node>`; what
    a receipt lists is what the save accepts, beside the bare node identity. The refusal it
    foretells is the certification's own rule, never a file's."""
    registry_deciding(consumer)
    proof_at(consumer)
    ask = certifying(consumer, {"node": NODE, "proof": [PROOF], "step": "lint"})
    done = run("--stage", consumer / "backend", consumer / "specs", "round", consumer / "ws",
               FILE, SECOND, "--certify", ask)
    assert done.returncode == 0, done.stdout + done.stderr
    reply = yaml.safe_dump(COVERED, sort_keys=False)
    transcript = transcript_of(consumer / "agent.jsonl", [{"type": "text", "text": reply}])
    done = run("--save-return", consumer / "backend", consumer / "ws", f"certify__{NODE}",
               transcript)
    assert done.returncode == 0, done.stdout + done.stderr
    saved = (consumer / "siegard-reconcile" / "round.returns"
             / ("certify__" + NODE.replace("/", "__") + ".yaml"))
    assert saved.read_text(encoding="utf-8") == reply
    assert "the fold will refuse it" not in done.stdout
    assert f"wave 1: 1 of 3 saved, 2 pending: {SECOND}, {FILE}" in done.stdout
    elsewhere = {"certified": [{"node": NODE, "state": "covered",
                                "tests": [{"file": "tests/other.spec.ts"}]}]}
    transcript = transcript_of(consumer / "agent2.jsonl",
                               [{"type": "text", "text": yaml.safe_dump(elsewhere)}])
    done = run("--save-return", consumer / "backend", consumer / "ws", NODE, transcript)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "replaced" in done.stdout and "the fold will refuse it" in done.stdout


def test_a_missing_return_names_the_delegation_owed(consumer):
    staged(consumer)
    done, _ = folded(consumer)
    assert done.returncode == 1
    assert FILE in done.stdout and "no return at" in done.stdout


def test_a_return_nobody_staged_is_refused(consumer):
    staged(consumer)
    save_return(consumer, "round", FILE, clean_return([NODE, OTHER]))
    save_return(consumer, "round", "src/orders/stray.ts", clean_return([NODE]))
    done, _ = folded(consumer)
    assert done.returncode == 1
    assert "no staged file explains" in done.stdout


def test_the_premise_accounts_for_every_staged_file_and_widens_nothing(consumer):
    staged(consumer)
    save_return(consumer, "round", FILE, clean_return([NODE, OTHER]))
    short = dict(PREMISE, files=[PREMISE["files"][0]])
    done, _ = folded(consumer, premise=short)
    assert done.returncode == 1 and SECOND in done.stdout
    wide = dict(PREMISE, files=PREMISE["files"]
                + [{"path": "src/orders/stray.ts", "change": "never staged"}])
    done, _ = folded(consumer, premise=wide)
    assert done.returncode == 1 and "never staged" in done.stdout


def test_a_premise_no_one_vouched_for_cannot_fold(consumer):
    """A premise rests on the person's own words, quoted, or on the review whose delivery wrote
    the files — one of them, as a field. A summary that says "the person states" is not one."""
    staged(consumer)
    save_return(consumer, "round", FILE, clean_return([NODE, OTHER]))
    unvouched = {k: v for k, v in PREMISE.items() if k != "said"}
    done, record = folded(consumer, premise=unvouched)
    assert done.returncode == 1 and not record.exists()
    assert "carries exactly one of `said`" in done.stdout
    both = {**PREMISE, "delivered": "round-review"}
    done, _ = folded(consumer, premise=both)
    assert done.returncode == 1


def test_the_record_carries_the_words_its_premise_rests_on(consumer):
    staged(consumer)
    save_return(consumer, "round", FILE, clean_return([NODE, OTHER]))
    done, record = folded(consumer)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "said: reconcile it, the behavior is right" in record.read_text(encoding="utf-8")


def test_a_premise_naming_a_target_the_project_file_does_not_declare_cannot_fold(consumer):
    """The same mistake `--reconciliation` refuses on the record it would have written, caught
    one step earlier: a bad `target` here never becomes a file on disk that a human then has to
    hand-edit to fix."""
    staged(consumer)
    save_return(consumer, "round", FILE, clean_return([NODE, OTHER]))
    misnamed = dict(PREMISE, target="backend/src")
    done, record = folded(consumer, premise=misnamed)
    assert done.returncode == 1, done.stdout + done.stderr
    assert "backend/src" in done.stdout
    assert "does not declare" in done.stdout
    assert not record.is_file()


CONSTRAINT = "constraints/asynchronous-events"


def registry_deciding(consumer: Path, *constraints: str) -> None:
    """A registry whose `lint` step decides the named constraints, declared for the backend
    target. Read by trace.py defensively — deliver.py is what holds it to its contract."""
    (consumer / "standard.yaml").write_text(yaml.safe_dump({
        "contract_version": "siegard-standard/1", "standard": "backend", "summary": "a test's",
        "rules": [], "commands": [{"step": "lint", "command": "npm run lint",
                                   "timeout_seconds": 60, "decides": list(constraints)}]}),
        encoding="utf-8")
    declared = json.loads((consumer / "siegard.json").read_text(encoding="utf-8"))
    declared["standard"] = {"backend": "standard.yaml"}
    (consumer / "siegard.json").write_text(json.dumps(declared) + "\n", encoding="utf-8")


def test_stage_hands_no_judge_a_pair_a_registry_step_decides(consumer):
    """A constraint the registry's step decides is answered by running that step, not by a
    reading that would re-decide it at a model's recall and at the price of the whole file's
    delegation. The staging separates the pair and hands the caller the run to capture."""
    target = consumer / "backend"
    assert run("--bind", target, consumer / "specs", CONSTRAINT, FILE).returncode == 0
    with (target / FILE).open("a", encoding="utf-8") as drifted:
        drifted.write("// more drift\n")
    registry_deciding(consumer, CONSTRAINT)
    done, workspace = staged(consumer)
    assert done.returncode == 0, done.stdout + done.stderr
    manifest = manifest_of(workspace)
    assert manifest["mechanical"] == [{"node": CONSTRAINT, "file": FILE, "steps": ["lint"],
                                       "decided_by": "step"}]
    assert CONSTRAINT not in manifest["files"][FILE]["nodes"], \
        "a pair a run decides is not also read by a judge"
    assert "decided by a run, not by a judge" in done.stdout
    assert "--run round --cwd" in done.stdout and '--step lint=' in done.stdout


def test_stage_separates_nothing_where_the_project_declares_no_registry(consumer):
    done, workspace = staged(consumer)
    assert done.returncode == 0, done.stdout + done.stderr
    assert manifest_of(workspace)["mechanical"] == []
    assert "decided by a run" not in done.stdout


def test_a_node_whose_text_moved_goes_back_to_a_judge(consumer):
    """A step decided the constraint as the node then stated it, and nothing asked it about the
    sentence that replaced it. The same guard holds for a certified test."""
    target = consumer / "backend"
    assert run("--bind", target, consumer / "specs", CONSTRAINT, FILE).returncode == 0
    with (target / FILE).open("a", encoding="utf-8") as drifted:
        drifted.write("// more drift\n")
    registry_deciding(consumer, CONSTRAINT)
    node_file = consumer / "specs" / f"{CONSTRAINT}.md"
    node_file.write_text(node_file.read_text(encoding="utf-8").replace(
        "## Description", "## Description\n\nA sentence the bind never saw.\n"), encoding="utf-8")
    done, workspace = staged(consumer)
    assert done.returncode == 0, done.stdout + done.stderr
    manifest = manifest_of(workspace)
    assert manifest["mechanical"] == []
    assert CONSTRAINT in manifest["files"][FILE]["nodes"]


# ---------------------------------------------------------------- --certify


PROOF = "tests/place.spec.ts"


def certifying(consumer: Path, *entries: dict) -> Path:
    path = consumer / "certify.yaml"
    path.write_text(yaml.safe_dump(list(entries), sort_keys=False), encoding="utf-8")
    return path


def proof_at(consumer: Path) -> Path:
    path = consumer / "backend" / PROOF
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("it('holds', () => {})\n", encoding="utf-8")
    return path


def save_certification(consumer: Path, slug: str, node: str, front: dict) -> Path:
    path = (consumer / "siegard-reconcile" / f"{slug}.returns"
            / ("certify__" + node.replace("/", "__") + ".yaml"))
    path.write_text(yaml.safe_dump(front, sort_keys=False), encoding="utf-8")
    return path


COVERED = {"certified": [{"node": NODE, "state": "covered", "tests": [{"file": PROOF}]}]}


def test_stage_certify_refuses_what_it_cannot_judge(consumer):
    """A node no named file encodes has no reading here to ride, a proof that is not there is a
    test nobody can open, and a step the registry does not declare is one no run answers for.
    Each is refused before anything is written, and all of them at once."""
    registry_deciding(consumer)
    proof_at(consumer)
    ask = certifying(consumer,
                     {"node": "domain/troubleshooting/hypothesis", "proof": [PROOF], "step": "lint"},
                     {"node": NODE, "proof": ["tests/missing.spec.ts"], "step": "lint"},
                     {"node": OTHER, "proof": [PROOF], "step": "suite"})
    done = run("--stage", consumer / "backend", consumer / "specs", "round", consumer / "ws",
               FILE, SECOND, "--certify", ask)
    assert done.returncode == 2, done.stdout + done.stderr
    assert "domain/troubleshooting/hypothesis is bound to none of the named files" in done.stderr
    assert "tests/missing.spec.ts" in done.stderr and "does not exist" in done.stderr
    assert "declares no step `suite`" in done.stderr
    assert not (consumer / "siegard-reconcile" / "round.returns").exists()


def test_stage_certify_stages_the_pack_and_never_omits_the_certified_nodes_pairs(consumer):
    """The certification rides a fresh reading of the node against the file, so the pair (NODE,
    SECOND) — current, unowed, and omittable on any other staging — is judged here."""
    registry_deciding(consumer)
    proof_at(consumer)
    ask = certifying(consumer, {"node": NODE, "proof": [PROOF], "step": "lint"})
    done = run("--stage", consumer / "backend", consumer / "specs", "round", consumer / "ws",
               FILE, SECOND, "--certify", ask)
    assert done.returncode == 0, done.stdout + done.stderr
    manifest = manifest_of(consumer / "ws")
    assert manifest["omitted"] == []
    assert manifest["files"][SECOND]["nodes"] == [NODE]
    [entry] = manifest["certify"]
    assert entry["node"] == NODE and entry["proof"] == [PROOF] and entry["step"] == "lint"
    assert Path(entry["pack"]).is_file()
    pack = Path(entry["pack"]).read_text(encoding="utf-8")
    assert f"=== {NODE}" in pack and "would the proof below fail" in pack
    assert str((consumer / "backend" / PROOF).resolve()) in pack
    assert "1 certification(s) staged" in done.stdout
    assert "certify__<node with '/' as '__'>.yaml" in done.stdout


def test_certify_is_a_mode_of_stage_and_never_of_an_audit(consumer):
    """An audit re-examines standing claims over a tree nothing changed; a certification is a
    claim about a test a delivery just wrote. A review is where that delivery's claim is settled,
    so a review takes one."""
    registry_deciding(consumer)
    proof_at(consumer)
    ask = certifying(consumer, {"node": NODE, "proof": [PROOF], "step": "lint"})
    done = run("--stage", consumer / "backend", consumer / "specs", "audited", consumer / "wsa",
               FILE, "--certify", ask, "--audit")
    assert done.returncode == 2 and "never of an audit" in done.stderr

    done = run("--stage", consumer / "backend", consumer / "specs", "reviewed", consumer / "wsr",
               FILE, "--certify", ask, "--review")
    assert done.returncode == 0, done.stdout + done.stderr
    [entry] = manifest_of(consumer / "wsr")["certify"]
    assert entry["node"] == NODE and Path(entry["pack"]).is_file()

    done = run("--check", consumer / "backend", "--certify", ask)
    assert done.returncode == 2


def staged_with_certification(consumer: Path):
    registry_deciding(consumer)
    proof_at(consumer)
    ask = certifying(consumer, {"node": NODE, "proof": [PROOF], "step": "lint"})
    done = run("--stage", consumer / "backend", consumer / "specs", "round", consumer / "ws-round",
               FILE, SECOND, "--certify", ask)
    assert done.returncode == 0, done.stdout + done.stderr
    save_return(consumer, "round", FILE, clean_return([NODE, OTHER]))
    save_return(consumer, "round", SECOND, clean_return([NODE]))


def test_fold_writes_a_certification_where_the_auditor_covered_and_the_node_cleared(consumer):
    staged_with_certification(consumer)
    save_certification(consumer, "round", NODE, COVERED)
    done, record = folded(consumer)
    assert done.returncode == 0, done.stdout + done.stderr
    front = yaml.safe_load(record.read_text(encoding="utf-8").split("---\n")[1])
    assert front["contract_version"] == "siegard-reconcile/11"
    [entry] = [e for e in front["nodes"] if e["node"] == NODE]
    assert entry["conforms"] is True
    assert entry["decided_by"] == "test" and entry["step"] == "lint" and entry["proof"] == [PROOF]
    assert f"Certified {NODE} as decided by step `lint`" in front["notes"]
    gate = run("--reconciliation", record)
    assert gate.returncode == 0, gate.stdout + gate.stderr
    bound = run("--bind-record", consumer / "backend", consumer / "specs", record)
    assert bound.returncode == 0, bound.stdout + bound.stderr
    trace_entry = [e for e in json.loads((consumer / "siegard-trace.json")
                                         .read_text(encoding="utf-8"))["bindings"]
                   if e["node"] == NODE][0]
    assert trace_entry["decided_by"] == "test"
    assert [p["path"] for p in trace_entry["proof"]] == [f"backend/{PROOF}"]


def test_the_certification_pins_what_the_auditor_cited_not_what_was_offered(consumer):
    """A human may offer more tests than bear on the fact. Pinning the whole offer would let an
    edit to a file the auditor never cited lapse a certification no reading of it supported."""
    registry_deciding(consumer)
    proof_at(consumer)
    bystander = consumer / "backend" / "tests/bystander.spec.ts"
    bystander.write_text("it('bears on nothing here', () => {})\n", encoding="utf-8")
    ask = certifying(consumer, {"node": NODE, "step": "lint",
                                "proof": [PROOF, "tests/bystander.spec.ts"]})
    assert run("--stage", consumer / "backend", consumer / "specs", "round",
               consumer / "ws-round", FILE, SECOND, "--certify", ask).returncode == 0
    save_return(consumer, "round", FILE, clean_return([NODE, OTHER]))
    save_return(consumer, "round", SECOND, clean_return([NODE]))
    save_certification(consumer, "round", NODE, COVERED)

    done, record = folded(consumer)
    assert done.returncode == 0, done.stdout + done.stderr
    [entry] = [e for e in yaml.safe_load(record.read_text(encoding="utf-8").split("---\n")[1])
               ["nodes"] if e["node"] == NODE]
    assert entry["proof"] == [PROOF], "the offered bystander is not what the auditor certified"

    assert run("--bind-record", consumer / "backend", consumer / "specs",
               record).returncode == 0
    bystander.write_text("it('renamed, and still bears on nothing', () => {})\n",
                         encoding="utf-8")
    check = run("--check", consumer / "backend")
    assert check.returncode == 0, \
        f"an edit to a test the auditor never cited lapsed the certification:\n{check.stdout}"
    assert "no drift" in check.stdout


def test_fold_records_a_refused_certification_as_reading_not_as_absence(consumer):
    """A refusal is said structurally, the way a cleared node's `encoded_at` is. Left as absence
    it would read exactly like a reconciliation that never asked — and the bind would carry a
    standing certification past the judgment that just refused it."""
    staged_with_certification(consumer)
    save_certification(consumer, "round", NODE, PARTIAL_TESTABLE)
    done, record = folded(consumer)
    assert done.returncode == 0, done.stdout + done.stderr
    front = yaml.safe_load(record.read_text(encoding="utf-8").split("---\n")[1])
    [entry] = [e for e in front["nodes"] if e["node"] == NODE]
    assert entry["conforms"] is True
    assert entry["decided_by"] == "reading"
    assert "step" not in entry and "proof" not in entry
    assert entry["remainder"] == "testable"
    assert entry["remainder_why"] == "one input, an order with no lines, against one refusal"
    assert f"Certification of {NODE} did not hold: the auditor answered `partial`" in front["notes"]
    assert "refusal half" in front["notes"]
    assert "The remainder is testable: one input, an order with no lines" in front["notes"]
    assert run("--reconciliation", record).returncode == 0


PARTIAL_TESTABLE = {"certified": [
    {"node": NODE, "state": "partial", "tests": [{"file": PROOF}],
     "why": "the refusal half of the fact goes unexercised",
     "remainder": "testable",
     "remainder_why": "one input, an order with no lines, against one refusal"}]}


def test_a_short_certification_says_whether_a_test_could_close_the_rest_or_is_refused(consumer):
    """Left optional, a return without it would read like a fact nobody could classify, and the
    one list `--owed` builds from the field would be short exactly where a test would pay."""
    staged_with_certification(consumer)
    save_certification(consumer, "round", NODE, {"certified": [
        {"node": NODE, "state": "uncovered", "why": "nothing in the set places an order"}]})
    done, _ = folded(consumer)
    assert done.returncode == 1
    assert f"certification of {NODE}" in done.stdout and "remainder" in done.stdout


@pytest.mark.parametrize("state, rest", [
    ("covered", {"tests": [{"file": PROOF}]}),
    ("unauditable", {"why": "the node names no outcome a reader can look for"}),
])
def test_a_covered_or_unauditable_certification_carries_no_remainder(consumer, state, rest):
    """A covered fact has nothing left; an unreadable one has nothing the auditor read. A
    remainder over either is a claim about a fact the return does not support."""
    staged_with_certification(consumer)
    save_certification(consumer, "round", NODE, {"certified": [
        dict({"node": NODE, "state": state, "remainder": "testable",
              "remainder_why": "an assertion over a fact this state does not admit"}, **rest)]})
    done, _ = folded(consumer)
    assert done.returncode == 1
    assert f"certification of {NODE}" in done.stdout and "remainder" in done.stdout


def test_an_untestable_remainder_is_recorded_and_the_remainder_never_reaches_the_trace(consumer):
    """The record carries both answers; the trace carries neither. What decides the binding is
    `reading`, and the trace already says so — the remainder is a fact about the node that
    `--owed` reads from the corpus, never a field a bind stamps."""
    staged_with_certification(consumer)
    save_certification(consumer, "round", NODE, {"certified": [
        {"node": NODE, "state": "partial", "tests": [{"file": PROOF}],
         "why": "identity across the two files goes unexercised",
         "remainder": "untestable",
         "remainder_why": "the same case naming the same aggregate in both files is a fact about "
                          "where the code sits, and no finite read through the entry points "
                          "closes it"}]})
    done, record = folded(consumer)
    assert done.returncode == 0, done.stdout + done.stderr
    front = yaml.safe_load(record.read_text(encoding="utf-8").split("---\n")[1])
    [entry] = [e for e in front["nodes"] if e["node"] == NODE]
    assert entry["decided_by"] == "reading" and entry["remainder"] == "untestable"
    assert "The remainder is untestable:" in front["notes"]
    bound = run("--bind-record", consumer / "backend", consumer / "specs", record)
    assert bound.returncode == 0, bound.stdout + bound.stderr
    declared = json.loads((consumer / "siegard-trace.json").read_text(encoding="utf-8"))
    text = json.dumps(declared)
    assert "remainder" not in text and "untestable" not in text
    [binding] = [b for b in declared["bindings"] if b["node"] == NODE]
    assert "decided_by" not in binding or binding["decided_by"] != "test"


def test_fold_holds_a_certification_off_a_node_the_judgment_refused(consumer):
    """The auditor may find the test sound while the reading finds the source wrong. Both are
    recorded; the certification is not written, because a test-decided binding rests on a
    reading that cleared the node."""
    staged_with_certification(consumer)
    save_return(consumer, "round", FILE, clean_return([NODE, OTHER], findings=[
        {"where": "line 1", "evidence": "export function place() {}", "kind": "contradicts",
         "cost": "states a cap no node holds", "node": NODE}]))
    save_certification(consumer, "round", NODE, COVERED)
    done, record = folded(consumer)
    assert done.returncode == 0, done.stdout + done.stderr
    front = yaml.safe_load(record.read_text(encoding="utf-8").split("---\n")[1])
    [entry] = [e for e in front["nodes"] if e["node"] == NODE]
    assert entry["conforms"] is False and "decided_by" not in entry
    assert f"Certification of {NODE} held" in front["notes"] and "is not written" in front["notes"]


def test_fold_refuses_a_certification_return_that_is_missing_or_off_its_ask(consumer):
    staged_with_certification(consumer)
    done, _ = folded(consumer)
    assert done.returncode == 1
    assert f"certification of {NODE}: no return at" in done.stdout

    save_certification(consumer, "round", NODE, {"certified": [
        {"node": NODE, "state": "covered", "tests": [{"file": "tests/other.spec.ts"}]}]})
    done, _ = folded(consumer)
    assert done.returncode == 1
    assert "tests/other.spec.ts is not among the proof offered" in done.stdout

    save_certification(consumer, "round", NODE, {"certified": [
        {"node": OTHER, "state": "covered", "tests": [{"file": PROOF}]}]})
    done, _ = folded(consumer)
    assert done.returncode == 1
    assert f"this subagent was handed {NODE} alone" in done.stdout


# ---------------------------------------------------------------- --fold --run


def captured_run(consumer: Path, slug: str = "round", outcome: str = "passed",
                 step: str = "lint", cwd: Path | None = None) -> Path:
    """A run as bin/run.py writes one, under the returns directory where the decision put it."""
    where = consumer / "siegard-reconcile" / f"{slug}.returns" / "run" / slug
    where.mkdir(parents=True, exist_ok=True)
    (where / "run.json").write_text(json.dumps({
        "contract_version": "siegard-run/2", "run": f"run/{slug}",
        "cwd": str((cwd or (consumer / "backend")).resolve()), "timeout_seconds": 60,
        "outcome": outcome, "failed_step": None if outcome == "passed" else step,
        "steps": [{"name": step, "command": "npm run lint", "outcome": outcome,
                   "exit_code": 0 if outcome == "passed" else 1, "output": "lint.log",
                   "started_at": "2026-09-08T10:00:00Z", "ended_at": "2026-09-08T10:00:01Z"}],
        "combined_output": "run.log"}), encoding="utf-8")
    return where


def staged_mechanical(consumer: Path):
    """CONSTRAINT bound to FILE and decided by the registry's `lint` step; NODE and OTHER still
    read by a judge, so one staging carries both tiers."""
    assert run("--bind", consumer / "backend", consumer / "specs", CONSTRAINT,
               FILE).returncode == 0
    with (consumer / "backend" / FILE).open("a", encoding="utf-8") as drifted:
        drifted.write("// more drift\n")
    registry_deciding(consumer, CONSTRAINT)
    done, workspace = staged(consumer)
    assert done.returncode == 0, done.stdout + done.stderr
    save_return(consumer, "round", FILE, clean_return([NODE, OTHER]))
    return workspace


def test_the_fold_answers_the_mechanical_tier_from_the_run(consumer):
    staged_mechanical(consumer)
    where = captured_run(consumer)
    record = consumer / "siegard-reconcile" / "round.md"
    done = run("--fold", consumer / "backend", consumer / "ws-round", premised(consumer),
               record, "--run", where)
    assert done.returncode == 0, done.stdout + done.stderr
    front = yaml.safe_load(record.read_text(encoding="utf-8").split("---\n")[1])
    [entry] = [e for e in front["nodes"] if e["node"] == CONSTRAINT]
    assert entry["conforms"] is True
    assert entry["encoded_at"] == [FILE]
    assert "every step the registry named for it passed" in entry["how"]
    assert "`lint` passed" in entry["how"]
    assert "No judge read this pair" in entry["how"]
    assert "were decided by run/round rather than by a judge" in front["notes"]
    assert run("--reconciliation", record).returncode == 0
    assert run("--bind-record", consumer / "backend", consumer / "specs",
               record).returncode == 0


def test_a_red_step_binds_nothing_and_says_which_step_answered(consumer):
    staged_mechanical(consumer)
    where = captured_run(consumer, outcome="failed")
    record = consumer / "siegard-reconcile" / "round.md"
    done = run("--fold", consumer / "backend", consumer / "ws-round", premised(consumer),
               record, "--run", where)
    assert done.returncode == 0, done.stdout + done.stderr
    front = yaml.safe_load(record.read_text(encoding="utf-8").split("---\n")[1])
    [entry] = [e for e in front["nodes"] if e["node"] == CONSTRAINT]
    assert entry["conforms"] is False
    assert entry["observed_at"] == [FILE]
    assert "did not pass" in entry["how"] and "`lint` failed (exit 1)" in entry["how"]
    assert run("--reconciliation", record).returncode == 0


def test_a_mechanical_tier_with_no_run_refuses_and_names_the_step(consumer):
    staged_mechanical(consumer)
    done, _ = folded(consumer)
    assert done.returncode == 1
    assert "1 pair(s) are decided by a run and none was given" in done.stdout
    assert "lint" in done.stdout


def test_a_run_over_another_tree_or_missing_the_step_is_refused(consumer):
    staged_mechanical(consumer)
    record = consumer / "siegard-reconcile" / "round.md"
    elsewhere = captured_run(consumer, slug="round", cwd=consumer)
    done = run("--fold", consumer / "backend", consumer / "ws-round", premised(consumer),
               record, "--run", elsewhere)
    assert done.returncode == 1 and "two runs" in done.stdout
    captured_run(consumer, step="typecheck")
    done = run("--fold", consumer / "backend", consumer / "ws-round", premised(consumer),
               record, "--run", consumer / "siegard-reconcile/round.returns/run/round")
    assert done.returncode == 1 and "holds no step named lint" in done.stdout
    assert not record.exists()


def test_a_run_over_content_that_has_since_moved_is_refused(consumer):
    """The run proved the tree as it stood. Binding what stands now on the strength of it would
    stamp a claim over bytes the run never saw."""
    staged_mechanical(consumer)
    where = captured_run(consumer)
    (consumer / "backend" / FILE).write_text("export function place() { return 2 }\n",
                                             encoding="utf-8")
    done = run("--fold", consumer / "backend", consumer / "ws-round", premised(consumer),
               consumer / "siegard-reconcile" / "round.md", "--run", where)
    assert done.returncode == 1
    assert "changed since the staging" in done.stdout
    assert "a fresh invocation under a new slug" in done.stdout


def test_a_run_nothing_reads_is_refused(consumer):
    staged(consumer)
    save_return(consumer, "round", FILE, clean_return([NODE, OTHER]))
    where = captured_run(consumer)
    done = run("--fold", consumer / "backend", consumer / "ws-round", premised(consumer),
               consumer / "siegard-reconcile" / "round.md", "--run", where)
    assert done.returncode == 2
    assert "no pair of this staging is decided by a run" in done.stderr


def test_run_is_a_mode_of_fold(consumer):
    done = run("--stage", consumer / "backend", consumer / "specs", "x", consumer / "wsx",
               FILE, "--run", consumer / "anywhere")
    assert done.returncode == 2 and "--run is a mode of --fold" in done.stderr


def test_a_file_whose_every_pair_a_run_decides_is_neither_judged_nor_unbound(consumer):
    """It gets no judge and no pack, and the record still accounts for it — through the nodes the
    run answered, never under `unbound`, which would claim the trace binds it nothing."""
    third = "src/orders/ship.ts"
    (consumer / "backend" / third).write_text("export function ship() {}\n", encoding="utf-8")
    assert run("--bind", consumer / "backend", consumer / "specs", CONSTRAINT,
               third).returncode == 0
    (consumer / "backend" / third).write_text("export function ship() { return 1 }\n",
                                              encoding="utf-8")
    registry_deciding(consumer, CONSTRAINT)
    done, workspace = staged(consumer, files=[FILE, SECOND, third])
    assert done.returncode == 0, done.stdout + done.stderr
    manifest = manifest_of(workspace)
    assert third not in manifest["files"] and third not in manifest["unbound"]
    assert manifest["answered_by_run"] == [third]

    save_return(consumer, "round", FILE, clean_return([NODE, OTHER]))
    where = captured_run(consumer)
    premise = dict(PREMISE, files=PREMISE["files"] + [{"path": third, "change": "unchanged"}])
    record = consumer / "siegard-reconcile" / "round.md"
    done = run("--fold", consumer / "backend", workspace, premised(consumer, premise), record,
               "--run", where)
    assert done.returncode == 0, done.stdout + done.stderr
    front = yaml.safe_load(record.read_text(encoding="utf-8").split("---\n")[1])
    assert third in [f["path"] for f in front["files"]]
    assert third not in (front.get("unbound") or [])
    [entry] = [e for e in front["nodes"] if e["node"] == CONSTRAINT]
    assert entry["encoded_at"] == [third]


def staged_across_both_tiers(consumer: Path):
    """CONSTRAINT bound to SECOND over an earlier text of the node and to FILE over the text as it
    stands, both files drifted: the run decides (CONSTRAINT, FILE), and (CONSTRAINT, SECOND) goes to
    a judge because its node side moved. One node, one pair in each tier."""
    target = consumer / "backend"
    assert run("--bind", target, consumer / "specs", CONSTRAINT, SECOND).returncode == 0
    node_file = consumer / "specs" / f"{CONSTRAINT}.md"
    node_file.write_text(node_file.read_text(encoding="utf-8").replace(
        "## Description", "## Description\n\nA sentence the first bind never saw.\n"),
        encoding="utf-8")
    trace_file = consumer / "siegard-trace.json"
    trace = json.loads(trace_file.read_text(encoding="utf-8"))
    current = "sha256:" + hashlib.sha256(node_file.read_bytes()).hexdigest()
    [entry] = [e for e in trace["bindings"] if e["node"] == CONSTRAINT]
    entry["digest"] = current
    entry["files"].append({"path": f"backend/{FILE}", "digest": file_digest(consumer, FILE),
                           "node_digest": current})
    trace_file.write_text(json.dumps(trace, indent=2) + "\n", encoding="utf-8")
    for given in (FILE, SECOND):
        with (target / given).open("a", encoding="utf-8") as drifted:
            drifted.write("// more drift\n")
    registry_deciding(consumer, CONSTRAINT)
    done, workspace = staged(consumer)
    assert done.returncode == 0, done.stdout + done.stderr
    manifest = manifest_of(workspace)
    assert manifest["mechanical"] == [{"node": CONSTRAINT, "file": FILE, "steps": ["lint"],
                                       "decided_by": "step"}]
    assert CONSTRAINT in manifest["files"][SECOND]["nodes"]
    save_return(consumer, "round", FILE, clean_return([NODE, OTHER]))
    return workspace


def test_a_node_a_run_answers_on_one_file_and_a_judge_on_another_folds_to_one_entry(consumer):
    """«A reconciliation binds each pair on its own file's judgment» (SPEC-005 R10), and a record
    holds one entry per node: the run's file and the judge's file land on the same entry."""
    staged_across_both_tiers(consumer)
    save_return(consumer, "round", SECOND, clean_return([NODE, CONSTRAINT]))
    where = captured_run(consumer)
    record = consumer / "siegard-reconcile" / "round.md"
    done = run("--fold", consumer / "backend", consumer / "ws-round", premised(consumer),
               record, "--run", where)
    assert done.returncode == 0, done.stdout + done.stderr
    front = yaml.safe_load(record.read_text(encoding="utf-8").split("---\n")[1])
    [entry] = [e for e in front["nodes"] if e["node"] == CONSTRAINT]
    assert entry["conforms"] is True
    assert entry["encoded_at"] == sorted([FILE, SECOND])
    assert "`lint` passed" in entry["how"] and f"{SECOND}: held at" in entry["how"]
    assert run("--reconciliation", record).returncode == 0
    assert run("--bind-record", consumer / "backend", consumer / "specs",
               record).returncode == 0


def test_a_red_run_holds_back_the_judged_file_of_its_node_too(consumer):
    staged_across_both_tiers(consumer)
    save_return(consumer, "round", SECOND, clean_return([NODE, CONSTRAINT]))
    where = captured_run(consumer, outcome="failed")
    record = consumer / "siegard-reconcile" / "round.md"
    done = run("--fold", consumer / "backend", consumer / "ws-round", premised(consumer),
               record, "--run", where)
    assert done.returncode == 0, done.stdout + done.stderr
    front = yaml.safe_load(record.read_text(encoding="utf-8").split("---\n")[1])
    [entry] = [e for e in front["nodes"] if e["node"] == CONSTRAINT]
    assert entry["conforms"] is False and "encoded_at" not in entry
    assert entry["observed_at"] == sorted([FILE, SECOND])
    assert "did not pass" in entry["how"]
    assert run("--reconciliation", record).returncode == 0


def test_a_finding_on_the_judged_file_holds_back_the_files_the_run_answered(consumer):
    staged_across_both_tiers(consumer)
    save_return(consumer, "round", SECOND, clean_return([NODE, CONSTRAINT], findings=[
        {"where": "line 1", "evidence": "export function bill() {}", "kind": "contradicts",
         "cost": "bills synchronously", "node": CONSTRAINT}]))
    where = captured_run(consumer)
    record = consumer / "siegard-reconcile" / "round.md"
    done = run("--fold", consumer / "backend", consumer / "ws-round", premised(consumer),
               record, "--run", where)
    assert done.returncode == 0, done.stdout + done.stderr
    front = yaml.safe_load(record.read_text(encoding="utf-8").split("---\n")[1])
    [entry] = [e for e in front["nodes"] if e["node"] == CONSTRAINT]
    assert entry["conforms"] is False and "encoded_at" not in entry
    assert entry["observed_at"] == sorted([FILE, SECOND])
    assert "bills synchronously" in entry["how"] and "`lint` passed" in entry["how"]
    assert run("--reconciliation", record).returncode == 0


def registry_deciding_twice(consumer: Path, constraint: str) -> None:
    """Two steps declaring one constraint, which is a registry saying each decides a part."""
    (consumer / "standard.yaml").write_text(yaml.safe_dump({
        "contract_version": "siegard-standard/1", "standard": "backend", "summary": "a test's",
        "rules": [],
        "commands": [{"step": "lint", "command": "npm run lint", "timeout_seconds": 60,
                      "decides": [constraint]},
                     {"step": "test", "command": "npm test", "timeout_seconds": 60,
                      "decides": [constraint]}]}), encoding="utf-8")
    declared = json.loads((consumer / "siegard.json").read_text(encoding="utf-8"))
    declared["standard"] = {"backend": "standard.yaml"}
    (consumer / "siegard.json").write_text(json.dumps(declared) + "\n", encoding="utf-8")


def two_step_run(consumer: Path, slug: str, lint: str, test: str) -> Path:
    where = consumer / "siegard-reconcile" / f"{slug}.returns" / "run" / slug
    where.mkdir(parents=True, exist_ok=True)
    step = lambda name, cmd, outcome: {
        "name": name, "command": cmd, "outcome": outcome,
        "exit_code": 0 if outcome == "passed" else 1, "output": f"{name}.log",
        "started_at": "2026-09-08T10:00:00Z", "ended_at": "2026-09-08T10:00:01Z"}
    (where / "run.json").write_text(json.dumps({
        "contract_version": "siegard-run/2", "run": f"run/{slug}",
        "cwd": str((consumer / "backend").resolve()), "timeout_seconds": 60,
        "outcome": "passed" if lint == test == "passed" else "failed",
        "failed_step": None if lint == test == "passed" else "lint",
        "steps": [step("lint", "npm run lint", lint), step("test", "npm test", test)],
        "combined_output": "run.log"}), encoding="utf-8")
    return where


def staged_two_step(consumer: Path):
    assert run("--bind", consumer / "backend", consumer / "specs", CONSTRAINT,
               FILE).returncode == 0
    with (consumer / "backend" / FILE).open("a", encoding="utf-8") as drifted:
        drifted.write("// more drift\n")
    registry_deciding_twice(consumer, CONSTRAINT)
    done, workspace = staged(consumer)
    assert done.returncode == 0, done.stdout + done.stderr
    save_return(consumer, "round", FILE, clean_return([NODE, OTHER]))
    return done, workspace


def test_a_constraint_two_steps_decide_names_both_and_needs_both(consumer):
    """A registry naming two steps for one constraint is saying each decides a part — a lint that
    finds no forbidden import, and a test that finds no second implementer. Keyed by name alone
    one would win by its position in the file and the other's evidence would never be run."""
    done, workspace = staged_two_step(consumer)
    [entry] = manifest_of(workspace)["mechanical"]
    assert entry["steps"] == ["lint", "test"]
    assert "every one of them has to pass" in done.stdout

    record = consumer / "siegard-reconcile" / "round.md"
    half = two_step_run(consumer, "round", lint="failed", test="passed")
    partial = run("--fold", consumer / "backend", workspace, premised(consumer), record,
                  "--run", half)
    assert partial.returncode == 0, partial.stdout + partial.stderr
    [node] = [e for e in yaml.safe_load(record.read_text(encoding="utf-8").split("---\n")[1])
              ["nodes"] if e["node"] == CONSTRAINT]
    assert node["conforms"] is False, "one green step beside one red leaves the constraint half " \
                                      "answered, which is not answered"
    assert "`lint` failed" in node["how"] and "`test` passed" in node["how"]
    assert "only where every step the registry named for it passes" in node["how"]


def test_a_constraint_two_steps_decide_clears_when_both_pass(consumer):
    done, workspace = staged_two_step(consumer)
    record = consumer / "siegard-reconcile" / "round.md"
    both = two_step_run(consumer, "round", lint="passed", test="passed")
    done = run("--fold", consumer / "backend", workspace, premised(consumer), record,
               "--run", both)
    assert done.returncode == 0, done.stdout + done.stderr
    [node] = [e for e in yaml.safe_load(record.read_text(encoding="utf-8").split("---\n")[1])
              ["nodes"] if e["node"] == CONSTRAINT]
    assert node["conforms"] is True and node["encoded_at"] == [FILE]
    assert "every step the registry named for it passed" in node["how"]


def test_a_run_from_another_reconciliation_is_refused(consumer):
    """The digests bound [stage, fold] and say nothing about [run, stage]. The staging creates the
    returns directory empty and refuses a taken slug, so a run under it necessarily postdates the
    staging — which is the other half of the guard, and without it a run captured before the very
    edit being reconciled clears the node while its `how` says otherwise."""
    staged_mechanical(consumer)
    valid = captured_run(consumer)
    elsewhere = consumer / "elsewhere" / "run" / "old"
    elsewhere.mkdir(parents=True)
    (elsewhere / "run.json").write_text((valid / "run.json").read_text(encoding="utf-8"),
                                        encoding="utf-8")
    done = run("--fold", consumer / "backend", consumer / "ws-round", premised(consumer),
               consumer / "siegard-reconcile" / "round.md", "--run", elsewhere)
    assert done.returncode == 2, done.stdout + done.stderr
    assert "does not sit under" in done.stderr
    assert "may predate the very edit being reconciled" in done.stderr


def test_a_run_whose_command_is_not_the_registrys_is_refused(consumer):
    """A step name is worth what the command behind it does. `--step lint="echo nothing"` records
    a step called lint that passed, and the fold would otherwise read it as the registry's lint."""
    staged_mechanical(consumer)
    where = captured_run(consumer)
    record = json.loads((where / "run.json").read_text(encoding="utf-8"))
    record["steps"][0]["command"] = "echo I am not the registry lint"
    (where / "run.json").write_text(json.dumps(record), encoding="utf-8")
    done = run("--fold", consumer / "backend", consumer / "ws-round", premised(consumer),
               consumer / "siegard-reconcile" / "round.md", "--run", where)
    assert done.returncode == 1, done.stdout + done.stderr
    assert "the registry declares" in done.stdout and "did something else" in done.stdout


def test_a_malformed_run_record_is_refused_by_name_and_never_by_traceback(consumer):
    staged_mechanical(consumer)
    where = captured_run(consumer)
    for shape, expected in (("[1, 2, 3]", "not a run record"),
                            ('"hello"', "not a run record"),
                            ('{"cwd": "x", "steps": 5}', "not a list")):
        (where / "run.json").write_text(shape, encoding="utf-8")
        done = run("--fold", consumer / "backend", consumer / "ws-round", premised(consumer),
                   consumer / "siegard-reconcile" / "round.md", "--run", where)
        assert done.returncode in (1, 2), done.stdout + done.stderr
        assert "Traceback" not in done.stderr, f"{shape} crashed instead of refusing"
        assert expected in done.stdout + done.stderr, f"{shape}: {done.stdout}{done.stderr}"


def test_a_plain_file_named_run_is_still_a_stray(consumer):
    staged_mechanical(consumer)
    captured_run(consumer)
    strays = consumer / "siegard-reconcile" / "round.returns"
    import shutil as _shutil
    _shutil.rmtree(strays / "run")
    (strays / "run").write_text("not a directory\n", encoding="utf-8")
    done = run("--fold", consumer / "backend", consumer / "ws-round", premised(consumer),
               consumer / "siegard-reconcile" / "round.md")
    assert done.returncode == 1
    assert "which no staged file explains" in done.stdout


def test_a_node_edited_between_the_staging_and_the_fold_refuses(consumer):
    """The pack header calls its digest the one the bind will stamp, and the bind reads the node
    fresh. A node edited in between is one every judge read in its old wording while the trace
    goes on to assert the new one — and no later `--check` can tell, because the bind stamped it."""
    done, workspace = staged(consumer)
    assert done.returncode == 0
    save_return(consumer, "round", FILE, clean_return([NODE, OTHER]))
    node_file = consumer / "specs" / f"{NODE}.md"
    node_file.write_text(node_file.read_text(encoding="utf-8")
                         + "\n### A rule invented after the staging\n", encoding="utf-8")
    folded_done, record = folded(consumer)
    assert folded_done.returncode == 1, folded_done.stdout + folded_done.stderr
    assert "moved in the specification since the staging read it" in folded_done.stdout
    assert not record.exists()


def test_a_mechanical_pairs_node_edited_between_the_staging_and_the_fold_refuses(consumer):
    """A pair the run answers reaches no pack, and the same guard holds it. The staging separated
    it because a step decides the fact as the node then stated it; a node edited before the fold
    is one the run never answered, and folding it would write a record saying the step passed over
    the fact as it now stands and a bind stamping a wording nothing looked at."""
    staged_mechanical(consumer)
    captured_run(consumer)
    node_file = consumer / "specs" / f"{CONSTRAINT}.md"
    node_file.write_text(node_file.read_text(encoding="utf-8")
                         + "\n### A clause invented after the staging\n", encoding="utf-8")
    record = consumer / "siegard-reconcile" / "round.md"
    done = run("--fold", consumer / "backend", consumer / "ws-round", premised(consumer), record,
               "--run", consumer / "siegard-reconcile" / "round.returns" / "run" / "round")
    assert done.returncode == 1, done.stdout + done.stderr
    assert CONSTRAINT in done.stdout
    assert "moved in the specification since the staging read it" in done.stdout
    assert not record.exists()


def test_the_staging_pins_the_node_text_of_every_pair_it_separated(consumer):
    """The manifest's `node_digests` is what the fold recomputes against, so a node reaching the
    staging only through the mechanical tier is the case no pack makes visible."""
    workspace = staged_mechanical(consumer)
    manifest = manifest_of(workspace)
    assert CONSTRAINT in manifest["node_digests"], \
        "a pair no pack restated is still a pair the fold has to hold to its text"
    node_file = consumer / "specs" / f"{CONSTRAINT}.md"
    expected = "sha256:" + hashlib.sha256(node_file.read_bytes()).hexdigest()
    assert manifest["node_digests"][CONSTRAINT] == expected
    assert CONSTRAINT not in manifest["files"][FILE]["nodes"], \
        "and it is pinned without ever being handed a judge"


def test_a_pair_whose_node_moved_is_never_omitted_as_current(consumer):
    """The omission borrows an earlier judgment, and a pair has two sides. Comparing only the
    file's bytes let a node whose text moved be omitted as current — the same pair `--check` was
    calling `moved` at that moment — so the reconciliation staged no judge and bound nothing."""
    node_file = consumer / "specs" / f"{NODE}.md"
    node_file.write_text(node_file.read_text(encoding="utf-8")
                         + "\n### A rule added after the bind\n", encoding="utf-8")
    drift = run("--check", consumer / "backend")
    assert "the specification moved since this bind" in drift.stdout

    done, workspace = staged(consumer, files=[SECOND])
    assert done.returncode == 0, done.stdout + done.stderr
    manifest = manifest_of(workspace)
    assert manifest["omitted"] == [], \
        "--check calls the pair moved; --stage may not call it current in the same breath"
    assert manifest["files"][SECOND]["nodes"] == [NODE]


def test_a_record_omitting_a_pair_whose_node_moved_is_refused_at_bind(consumer):
    done, workspace = staged(consumer)
    assert done.returncode == 0
    save_return(consumer, "round", FILE, clean_return([NODE, OTHER]))
    folded_done, record = folded(consumer)
    assert folded_done.returncode == 0, folded_done.stdout + folded_done.stderr
    node_file = consumer / "specs" / f"{NODE}.md"
    node_file.write_text(node_file.read_text(encoding="utf-8")
                         + "\n### Moved after the fold\n", encoding="utf-8")
    bound = run("--bind-record", consumer / "backend", consumer / "specs", record)
    assert bound.returncode == 1, bound.stdout + bound.stderr
    assert "stale on the node's own side" in bound.stdout


def test_an_omission_over_a_pair_the_corpus_answers_both_ways_says_so(consumer):
    """`--owed` states that which of two judgments is current cannot be settled mechanically. The
    omission may still take the clearance — that is the same reading `--owed` reports by — but its
    reason may not claim no record holds a finding against the pair, because one does."""
    home = consumer / "siegard-reconcile"
    home.mkdir(exist_ok=True)
    for slug, conforms, field in (("found", False, "observed_at"), ("cleared", True, "encoded_at")):
        front = {"contract_version": "siegard-reconcile/5", "title": slug, "summary": "s.",
                 "target": "backend", "files": [{"path": SECOND, "change": "judged"}],
                 "nodes": [{"node": NODE, "conforms": conforms, "how": "h", field: [SECOND]}]}
        (home / f"{slug}.md").write_text(f"---\n{yaml.safe_dump(front, sort_keys=False)}---\n",
                                         encoding="utf-8")
    done, workspace = staged(consumer)
    assert done.returncode == 0, done.stdout + done.stderr
    [entry] = manifest_of(workspace)["omitted"]
    assert entry["file"] == SECOND
    assert "the corpus answers it both ways" in entry["reason"]
    assert "no record holds an open finding" not in entry["reason"]


def test_the_certification_contracts_own_examples_pass_the_gate():
    from jsonschema import Draft202012Validator
    schema = json.loads((REPO / "src/claude/schemas/certification-return.json")
                        .read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)
    assert schema["examples"]
    for example in schema["examples"]:
        assert [] == [error.message for error in validator.iter_errors(example)]


def test_the_return_contracts_own_examples_pass_the_gate_that_will_judge_real_returns():
    from jsonschema import Draft202012Validator
    schema = json.loads((REPO / "src/claude/schemas/conformance-return.json")
                        .read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)
    for example in schema["examples"]:
        assert [] == [error.message for error in validator.iter_errors(example)]


# ---------------------------------------------------------------- the omission guard at bind


def test_an_omitted_pair_that_went_stale_before_the_bind_refuses_the_record_whole(consumer):
    staged(consumer)
    save_return(consumer, "round", FILE, clean_return([NODE, OTHER]))
    done, record = folded(consumer)
    assert done.returncode == 0
    with (consumer / "backend" / SECOND).open("a", encoding="utf-8") as moved:
        moved.write("// late edit\n")
    done = run("--bind-record", consumer / "backend", consumer / "specs", record)
    assert done.returncode == 1
    assert "stale" in done.stdout and "owed a judge" in done.stdout
    assert "nothing was bound" in done.stdout


def test_a_record_omitting_a_pair_it_never_declared_is_still_refused(consumer):
    staged(consumer)
    save_return(consumer, "round", FILE, clean_return([NODE, OTHER]))
    done, record = folded(consumer)
    assert done.returncode == 0
    text = record.read_text(encoding="utf-8")
    front = yaml.safe_load(text.split("---")[1])
    del front["pairs_omitted"]
    record.write_text(f"---\n{yaml.safe_dump(front, sort_keys=False)}---\n", encoding="utf-8")
    done = run("--bind-record", consumer / "backend", consumer / "specs", record)
    assert done.returncode == 1
    assert "answers for the pair nowhere" in done.stdout, \
        "an omission is said under pairs_omitted or the strict rule stands; silence is neither"


def test_a_pair_both_answered_and_omitted_is_a_contradiction_the_accounting_refuses(consumer):
    staged(consumer)
    save_return(consumer, "round", FILE, clean_return([NODE, OTHER]))
    done, record = folded(consumer)
    assert done.returncode == 0
    front = yaml.safe_load(record.read_text(encoding="utf-8").split("---")[1])
    front["pairs_omitted"].append({"node": NODE, "file": FILE,
                                   "reason": "also answered above"})
    record.write_text(f"---\n{yaml.safe_dump(front, sort_keys=False)}---\n", encoding="utf-8")
    done = run("--reconciliation", record)
    assert done.returncode == 1
    assert "judged or omitted, never both" in done.stdout


def test_a_v1_record_in_the_corpus_is_still_read_by_owed(consumer):
    record = consumer / "siegard-reconcile" / "old-round.md"
    record.parent.mkdir(exist_ok=True)
    front = {"contract_version": "siegard-reconcile/1",
             "title": "An earlier era", "summary": "written before pairs could be omitted.",
             "target": "backend",
             "files": [{"path": FILE, "change": "judged under the earlier contract"}],
             "nodes": [{"node": OTHER, "conforms": False,
                        "how": "found against and never cleared",
                        "observed_at": [FILE]}]}
    record.write_text(f"---\n{yaml.safe_dump(front, sort_keys=False)}---\n", encoding="utf-8")
    done = run("--owed", consumer / "backend")
    assert done.returncode == 1
    assert "old-round.md" in done.stdout, \
        "the corpus is append-only; a version bump that silenced old records would erase the " \
        "only home their findings have"


# ---------------------------------------------------------------- --review


def review_staged(consumer: Path, *extra, slug: str = "first-review", files=None):
    workspace = consumer / f"ws-{slug}"
    done = run("--stage", consumer / "backend", consumer / "specs", slug, workspace,
               *(files or [FILE, SECOND]), "--review", *extra)
    return done, workspace


def test_a_review_stages_every_pair_nobody_judged_and_keeps_the_candidate_tier(consumer):
    """A delivery's own bind stamped its nodes over these exact bytes without anyone reading them,
    so an omission by current digests alone would hand a review's judge every binding except the
    ones the review exists to re-read; here every pair was stamped by hand, and none is omitted.
    And a misattribution here is a false finding against a collateral node the delivery never
    claimed, so the tier an audit drops stays."""
    done, workspace = review_staged(consumer)
    assert done.returncode == 0, done.stdout + done.stderr
    manifest = manifest_of(workspace)
    assert manifest["review"] is True and manifest["audit"] is False
    assert manifest["omitted"] == []
    assert manifest["files"][SECOND]["nodes"] == [NODE], \
        "the pair the delivery's own bind left current is exactly what a review re-reads"
    assert (workspace / "candidates.txt").is_file()
    assert manifest["candidates"] != {}
    assert "staged by a review" in done.stdout


def test_the_plans_nodes_reach_no_pack_and_every_one_is_in_the_candidate_index(consumer):
    """SPEC-005 R14: a file's judge is handed the nodes the trace binds to that file and no
    others. The plan's nodes are candidates — every one is in the index, a bound one beside the
    files it is bound to and an unbound one apart — and no return answers for them. They are
    never bound: a binding the review wrote would be a claim no implementation record made."""
    third = "domain/troubleshooting/hypothesis"
    done, workspace = review_staged(consumer, "--node", third, "--node", NODE)
    assert done.returncode == 0, done.stdout + done.stderr
    manifest = manifest_of(workspace)
    assert manifest["also"] == [third, NODE]
    for given in (FILE, SECOND):
        assert manifest["files"][given]["also"] == []
        pack = Path(manifest["files"][given]["pack"]).read_text(encoding="utf-8")
        assert f"=== {third}" not in pack and "(beside)" not in pack
        assert f"=== {NODE}\n" in pack, "a plan node the trace binds to the file stays its own"
    index = (workspace / "candidates.txt").read_text(encoding="utf-8")
    assert f"{third} — a node of the plan under review; bound in this batch to no file" in index
    assert index.count(f"{NODE} — ") == 1 and f"{NODE} — bound in this batch to:" in index
    assert ("1 plan node(s) bound to no file of the batch, in the candidate index, in no pack"
            in done.stdout), "a plan node bound to a file of the batch is in that file's pack"
    save_return(consumer, "first-review", FILE, clean_return([NODE, OTHER]))
    save_return(consumer, "first-review", SECOND, clean_return([NODE]))
    record = consumer / "siegard-reconcile" / "first-review.md"
    done = run("--fold", consumer / "backend", workspace, premised(consumer), record)
    assert done.returncode == 0, done.stdout + done.stderr
    front = yaml.safe_load(record.read_text(encoding="utf-8").split("---")[1])
    assert third not in {entry["node"] for entry in front["nodes"]}
    assert "Staged by a review" in front["notes"] and third in front["notes"]
    assert f"the plan's node(s) {third} were in the candidate index and in no pack" in front["notes"]
    assert f"{NODE} were in the candidate index" not in front["notes"]
    assert run("--bind-record", consumer / "backend", consumer / "specs",
               record).returncode == 0
    trace_now = json.loads((consumer / "siegard-trace.json").read_text(encoding="utf-8"))
    assert third not in {entry["node"] for entry in trace_now["bindings"]}
    assert run("--check", consumer / "backend").stdout.count("without a rebind") == 0, \
        "the drifted file's collateral binding was restamped by the review's own bind"


def test_a_return_that_answers_a_plan_node_is_a_delegation_to_run_again(consumer):
    """A plan node is a candidate: answered in `read` or named under `nowhere`, it is an answer
    outside the subagent's set, and the fold refuses the return rather than folding around it."""
    third = "domain/troubleshooting/hypothesis"
    _, workspace = review_staged(consumer, "--node", third)
    record = consumer / "siegard-reconcile" / "first-review.md"
    for answered in (clean_return([NODE, third]), clean_return([NODE], nowhere=[third])):
        save_return(consumer, "first-review", FILE, clean_return([NODE, OTHER]))
        save_return(consumer, "first-review", SECOND, answered)
        done = run("--fold", consumer / "backend", workspace, premised(consumer), record)
        assert done.returncode == 1
        assert f"read: {third} is not in this subagent's node set" in done.stdout
        assert not record.exists()


def test_a_file_the_trace_binds_nothing_to_is_judged_over_no_node_of_its_own(consumer):
    """Outside a review an untraced file is reported and skipped. A review with a plan reads it,
    over no node of its own: the file is part of the change, its judge still raises what it
    states that no node holds, and the plan's nodes sit in the index beside it. Being judged and
    being unbound are two facts, and the file carries both — the record owes `unbound` for every
    named file no node accounts for, and a staging that dropped the file from `unbound` because
    a judge read it would compose a record its own contract refuses."""
    third = "domain/troubleshooting/hypothesis"
    untraced = "src/orders/new.ts"
    (consumer / "backend" / untraced).write_text("export const x = 1;\n", encoding="utf-8")
    done, workspace = review_staged(consumer, "--node", third, files=[FILE, untraced])
    assert done.returncode == 0, done.stdout + done.stderr
    manifest = manifest_of(workspace)
    assert manifest["unbound"] == [untraced]
    assert manifest["files"][untraced] == {"nodes": [], "also": [],
                                           "pack": manifest["files"][untraced]["pack"]}
    assert "=== " not in Path(manifest["files"][untraced]["pack"]).read_text(encoding="utf-8")
    assert "1 file(s) the trace binds nothing to, 1 of them judged over no node of their own" \
        in done.stdout
    save_return(consumer, "first-review", FILE, clean_return([NODE, OTHER]))
    save_return(consumer, "first-review", untraced, clean_return(
        [], findings=[{"node": NODE, "kind": "contradicts", "where": "line 1",
                            "evidence": "export const x = 1;", "cost": "the case is misnamed"}]))
    premise = dict(PREMISE, files=[PREMISE["files"][0],
                                   {"path": untraced, "change": "new, written by the delivery"}])
    record = consumer / "siegard-reconcile" / "first-review.md"
    done = run("--fold", consumer / "backend", workspace, premised(consumer, premise), record)
    assert done.returncode == 0, done.stdout + done.stderr
    front = yaml.safe_load(record.read_text(encoding="utf-8").split("---")[1])
    assert front["unbound"] == [untraced]
    assert {entry["path"] for entry in front["files"]} == {FILE, untraced}
    case = next(entry for entry in front["nodes"] if entry["node"] == NODE)
    assert case["conforms"] is False and untraced in case["how"], \
        "a finding the untraced file's judge raised against a batch node lands on that node"
    assert case["observed_at"] == [FILE], "and the untraced file is bound from nowhere"
    assert run("--reconciliation", record).returncode == 0
    _, workspace = review_staged(consumer, slug="no-plan-nodes", files=[FILE, untraced])
    assert manifest_of(workspace)["unbound"] == [untraced], \
        "with nothing to read it against, the untraced file is reported as ever"


def test_a_plan_node_the_specification_does_not_hold_is_refused(consumer):
    done, _ = review_staged(consumer, "--node", "domain/troubleshooting/absent")
    assert done.returncode == 2
    assert "holds no node domain/troubleshooting/absent" in done.stderr


def test_a_context_descriptor_is_refused_as_a_plan_node(consumer):
    """A descriptor carries no operative claim and no return contract can spell it, so a judge
    handed one returns what the fold must refuse — refused here, before a pack is written."""
    assert (consumer / "specs" / "domain" / "troubleshooting" / "_context.md").is_file()
    done, workspace = review_staged(consumer, "--node", "domain/troubleshooting/_context")
    assert done.returncode == 2
    assert "domain/troubleshooting/_context is a context descriptor" in done.stderr
    assert not workspace.exists()


def test_review_and_node_are_modes_of_stage_and_exclude_audit(consumer):
    done = run("--check", consumer / "backend", "--review")
    assert done.returncode == 2 and "--review is a mode of --stage" in done.stderr
    done = run("--check", consumer / "backend", "--node", NODE)
    assert done.returncode == 2 and "--node is a mode of --stage, --release or --carry" in done.stderr
    done = run("--stage", consumer / "backend", consumer / "specs", "audit-with-node",
               consumer / "ws-audit-with-node", FILE, "--audit", "--node", NODE)
    assert done.returncode == 2 and "never of an audit" in done.stderr
    done = run("--stage", consumer / "backend", consumer / "specs", "both",
               consumer / "ws-both", FILE, "--review", "--audit")
    assert done.returncode == 2 and "two stagings" in done.stderr


def test_nodes_named_on_an_ordinary_staging_join_the_candidate_index_and_bind_nowhere(consumer):
    """A node written since the bind is a candidate the person names: the staging records it,
    with its digest, and the candidate index lists it apart from the bound ones; no pack holds it,
    so no judge answers for it and no fold binds it."""
    named = "rules/troubleshooting/alert-opens-case"
    done = run("--stage", consumer / "backend", consumer / "specs", "with-node",
               consumer / "ws-with-node", FILE, "--node", named)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "1 node(s) named as written since the bind join the candidate index" in done.stdout
    manifest = manifest_of(consumer / "ws-with-node")
    assert list(manifest["named"]) == [named] and manifest["named"][named]
    assert all(named not in meta["nodes"] + meta["also"] for meta in manifest["files"].values())
    index = (consumer / "ws-with-node" / "candidates.txt").read_text(encoding="utf-8")
    assert f"{named} — named by the caller as written since the bind" in index
    unknown = run("--stage", consumer / "backend", consumer / "specs", "unknown-node",
                  consumer / "ws-unknown-node", FILE, "--node", "rules/troubleshooting/nothing")
    assert unknown.returncode == 2 and "holds no node" in unknown.stderr


# ------------------------------------------------------ judged, and the review's omission


def trace_of(consumer: Path) -> dict:
    return json.loads((consumer / "siegard-trace.json").read_text(encoding="utf-8"))


def entry_of(consumer: Path, node: str, given: str) -> dict:
    stored = f"backend/{given}"
    binding = next(b for b in trace_of(consumer)["bindings"] if b["node"] == node)
    return next(f for f in binding["files"] if f["path"] == stored)


def reconciled(consumer: Path) -> None:
    """One ordinary reconciliation, bound: FILE's two pairs are judged and stamped from its
    record, and (NODE, SECOND) is omitted as current and keeps the stamp the hand bind wrote."""
    done, _ = staged(consumer)
    assert done.returncode == 0, done.stdout + done.stderr
    save_return(consumer, "round", FILE, clean_return([NODE, OTHER]))
    done, record = folded(consumer)
    assert done.returncode == 0, done.stdout + done.stderr
    done = run("--bind-record", consumer / "backend", consumer / "specs", record)
    assert done.returncode == 0, done.stdout + done.stderr


def implementation_record(consumer: Path, node: str, given: str) -> Path:
    path = consumer / "delivery" / "implementation" / "checkout" / "record.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    front = yaml.safe_dump({
        "title": "Record a placed order", "summary": "What this delivery wrote.",
        "task": "sha256:" + "0" * 64,
        "files": [{"path": given, "effect": "persists the order"}],
        "criteria": [{"criterion": "It works.", "met": True, "how": "it does"}],
        "nodes": [{"node": node, "encoded_at": [given], "how": "place() persists it"}],
    }, sort_keys=False)
    path.write_text(f"---\n{front}---\n## What it is\nProse.\n\n## Notes\nNone.\n",
                    encoding="utf-8")
    return path


def omitted_pairs(workspace: Path) -> list[tuple[str, str]]:
    return [(entry["node"], entry["file"]) for entry in manifest_of(workspace)["omitted"]]


def test_a_hand_bind_marks_no_pair_judged(consumer):
    for binding in trace_of(consumer)["bindings"]:
        assert all("judged" not in held for held in binding["files"])
    reconciled(consumer)
    assert run("--bind", consumer / "backend", consumer / "specs", NODE, FILE).returncode == 0
    assert "judged" not in entry_of(consumer, NODE, FILE), \
        "a hand stamp is nobody's reading, and it replaces the entry a judgment wrote"
    assert entry_of(consumer, OTHER, FILE)["judged"] is True


def test_a_reconciliations_bind_marks_every_pair_it_stamped_as_judged(consumer):
    reconciled(consumer)
    assert entry_of(consumer, NODE, FILE)["judged"] is True
    assert entry_of(consumer, OTHER, FILE)["judged"] is True
    assert "judged" not in entry_of(consumer, NODE, SECOND), \
        "an omitted pair is not re-stamped, so it keeps what its last bind said"
    assert run("--check", consumer / "backend").returncode == 0


def test_an_implementation_records_bind_clears_judged(consumer):
    reconciled(consumer)
    done = run("--bind-record", consumer / "backend", consumer / "specs",
               implementation_record(consumer, NODE, FILE))
    assert done.returncode == 0, done.stdout + done.stderr
    assert "judged" not in entry_of(consumer, NODE, FILE)
    assert entry_of(consumer, OTHER, FILE)["judged"] is True


def test_a_review_omits_a_pair_a_judgment_cleared_at_these_bytes(consumer):
    reconciled(consumer)
    done, workspace = review_staged(consumer, slug="after-round")
    assert done.returncode == 0, done.stdout + done.stderr
    manifest = manifest_of(workspace)
    assert omitted_pairs(workspace) == [(NODE, FILE), (OTHER, FILE)]
    assert all(entry["reason"] == trace.CLEARED_BY_JUDGMENT for entry in manifest["omitted"])
    assert "cleared by a judgment at these bytes" in trace.CLEARED_BY_JUDGMENT
    assert manifest["all_current"] == [FILE], "a file whose every pair is omitted has no judge"
    assert manifest["files"] == {SECOND: {"nodes": [NODE], "also": [],
                                          "pack": manifest["files"][SECOND]["pack"]}}, \
        "the pair a hand stamped carries no judged, and goes to the judge"
    assert "2 pair(s) omitted as cleared by a judgment" in done.stdout

    save_return(consumer, "after-round", SECOND, clean_return([NODE]))
    record = consumer / "siegard-reconcile" / "after-round.md"
    done = run("--fold", consumer / "backend", workspace, premised(consumer), record)
    assert done.returncode == 0, done.stdout + done.stderr
    front = yaml.safe_load(record.read_text(encoding="utf-8").split("---")[1])
    assert [(e["node"], e["file"]) for e in front["pairs_omitted"]] == [(NODE, FILE),
                                                                         (OTHER, FILE)]
    done = run("--bind-record", consumer / "backend", consumer / "specs", record)
    assert done.returncode == 0, done.stdout + done.stderr
    assert entry_of(consumer, NODE, SECOND)["judged"] is True


def test_a_review_reads_the_deliverys_own_nodes_whatever_judged_says(consumer):
    reconciled(consumer)
    done, workspace = review_staged(consumer, "--node", NODE, slug="own-node")
    assert done.returncode == 0, done.stdout + done.stderr
    assert omitted_pairs(workspace) == [(OTHER, FILE)]
    assert manifest_of(workspace)["files"][FILE]["nodes"] == [NODE]


def test_a_review_omits_no_judged_pair_whose_file_moved(consumer):
    reconciled(consumer)
    with (consumer / "backend" / FILE).open("a", encoding="utf-8") as moved:
        moved.write("// the delivery's edit\n")
    _, workspace = review_staged(consumer, slug="file-moved")
    assert omitted_pairs(workspace) == []
    assert manifest_of(workspace)["files"][FILE]["nodes"] == [NODE, OTHER]


def test_a_review_omits_no_judged_pair_whose_node_moved(consumer):
    reconciled(consumer)
    node_file = consumer / "specs" / f"{OTHER}.md"
    node_file.write_text(node_file.read_text(encoding="utf-8")
                         + "\n### A rule added after the round\n", encoding="utf-8")
    _, workspace = review_staged(consumer, slug="node-moved")
    assert omitted_pairs(workspace) == [(NODE, FILE)]
    assert manifest_of(workspace)["files"][FILE]["nodes"] == [OTHER]


def test_a_review_omits_no_judged_pair_a_finding_stands_against(consumer):
    reconciled(consumer)
    declared = trace_of(consumer)
    for binding in declared["bindings"]:
        for held in binding["files"]:
            if binding["node"] == NODE and held["path"] == f"backend/{SECOND}":
                held["judged"] = True
    (consumer / "siegard-trace.json").write_text(json.dumps(declared, indent=2) + "\n",
                                                 encoding="utf-8")
    front = {"contract_version": "siegard-reconcile/5", "title": "Found", "summary": "s.",
             "target": "backend", "files": [{"path": SECOND, "change": "judged"}],
             "nodes": [{"node": NODE, "conforms": False, "how": "h", "observed_at": [SECOND]}]}
    (consumer / "siegard-reconcile" / "found.md").write_text(
        f"---\n{yaml.safe_dump(front, sort_keys=False)}---\n", encoding="utf-8")
    _, workspace = review_staged(consumer, slug="owed")
    assert (NODE, SECOND) not in omitted_pairs(workspace)
    assert manifest_of(workspace)["files"][SECOND]["nodes"] == [NODE]


def test_a_review_record_whose_omitted_pair_lost_judged_is_refused_at_bind(consumer):
    reconciled(consumer)
    _, workspace = review_staged(consumer, slug="lost-judged")
    save_return(consumer, "lost-judged", SECOND, clean_return([NODE]))
    record = consumer / "siegard-reconcile" / "lost-judged.md"
    done = run("--fold", consumer / "backend", workspace, premised(consumer), record)
    assert done.returncode == 0, done.stdout + done.stderr
    assert run("--bind", consumer / "backend", consumer / "specs", NODE, FILE).returncode == 0
    done = run("--bind-record", consumer / "backend", consumer / "specs", record)
    assert done.returncode == 1, done.stdout + done.stderr
    assert "no longer says a judgment cleared it" in done.stdout
    assert "nothing was bound" in done.stdout


def test_an_ordinary_staging_still_omits_a_current_pair_nobody_judged(consumer):
    """The narrowing is the review's alone: an ordinary reconciliation borrows the last stamp
    whoever wrote it, judged or not."""
    reconciled(consumer)
    _, workspace = staged(consumer, slug="again")
    assert omitted_pairs(workspace) == [(NODE, SECOND), (NODE, FILE), (OTHER, FILE)]


# ------------------------------------------------------ --review --demonstrated


def registry_with_suite(consumer: Path) -> None:
    """A registry declaring a `lint` step and one `role: suite` step — the step that proves the
    work, and the one a composed certification names."""
    (consumer / "standard.yaml").write_text(yaml.safe_dump({
        "contract_version": "siegard-standard/1", "standard": "backend", "summary": "a test's",
        "rules": [], "commands": [
            {"step": "lint", "command": "npm run lint", "timeout_seconds": 60, "decides": []},
            {"step": "test", "command": "npm test", "timeout_seconds": 60, "role": "suite"}]}),
        encoding="utf-8")
    declared = json.loads((consumer / "siegard.json").read_text(encoding="utf-8"))
    declared["standard"] = {"backend": "standard.yaml"}
    (consumer / "siegard.json").write_text(json.dumps(declared) + "\n", encoding="utf-8")


def proof_record(consumer: Path, *tests: dict) -> Path:
    path = consumer / "delivery" / "first" / "proof" / "cases" / "record-case.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    front = {"target": "backend", "title": "Proof of record-case", "summary": "Its tests.",
             "tests": list(tests)}
    path.write_text("---\n" + yaml.safe_dump(front, sort_keys=False) + "---\n"
                    "## What it is\nProse.\n\n## Notes\nNone.\n", encoding="utf-8")
    return path


CLAIM = {"file": PROOF, "name": "holds", "proves": "a case answers with its id",
         "fails_when": "the id is absent", "demonstrates": NODE}
NO_CLAIM = {"file": PROOF, "name": "holds", "proves": "a case answers with its id",
            "fails_when": "the id is absent"}


def test_a_review_composes_the_certification_from_the_proofs_claim(consumer):
    """«Every claim that a test demonstrates a node is carried to certification by the review that
    reads the proof» (SPEC-004 R13) — and a step a skill performed in prose was a step skipped:
    most reviews of proofs carrying a claim never staged one. The staging reads the records."""
    registry_with_suite(consumer)
    proof_at(consumer)
    record = proof_record(consumer, CLAIM)
    done = run("--stage", consumer / "backend", consumer / "specs", "round", consumer / "ws",
               FILE, SECOND, "--review", "--demonstrated", record)
    assert done.returncode == 0, done.stdout + done.stderr
    [entry] = manifest_of(consumer / "ws")["certify"]
    assert entry["node"] == NODE and entry["proof"] == [PROOF] and entry["step"] == "test"
    assert "1 certification(s) staged" in done.stdout


def test_a_composed_certification_needs_the_registrys_suite_step(consumer):
    """The step is the registry's to name and never this script's to guess: a certification with
    no step to run its proof is one nothing can ever answer for."""
    registry_deciding(consumer)
    proof_at(consumer)
    record = proof_record(consumer, CLAIM)
    done = run("--stage", consumer / "backend", consumer / "specs", "round", consumer / "ws",
               FILE, SECOND, "--review", "--demonstrated", record)
    assert done.returncode == 2, done.stdout + done.stderr
    assert "carrying `role: suite`" in done.stderr


def test_a_node_certified_by_hand_and_claimed_by_a_proof_is_refused_once(consumer):
    registry_with_suite(consumer)
    proof_at(consumer)
    record = proof_record(consumer, CLAIM)
    ask = certifying(consumer, {"node": NODE, "proof": [PROOF], "step": "test"})
    done = run("--stage", consumer / "backend", consumer / "specs", "round", consumer / "ws",
               FILE, SECOND, "--review", "--certify", ask, "--demonstrated", record)
    assert done.returncode == 2, done.stdout + done.stderr
    assert "one certification per node" in done.stderr


def test_a_test_carrying_no_claim_composes_no_certification(consumer):
    registry_with_suite(consumer)
    proof_at(consumer)
    record = proof_record(consumer, NO_CLAIM)
    done = run("--stage", consumer / "backend", consumer / "specs", "round", consumer / "ws",
               FILE, SECOND, "--review", "--demonstrated", record)
    assert done.returncode == 0, done.stdout + done.stderr
    assert not manifest_of(consumer / "ws").get("certify")


def test_demonstrated_is_a_mode_of_the_review_staging_alone(consumer):
    registry_with_suite(consumer)
    proof_at(consumer)
    record = proof_record(consumer, CLAIM)
    done = run("--stage", consumer / "backend", consumer / "specs", "round", consumer / "ws",
               FILE, "--demonstrated", record)
    assert done.returncode == 2
    assert "--demonstrated is a mode of --stage --review" in done.stderr


# ------------------------------------------------ the bytes a judge read, held to


def test_a_file_edited_between_the_staging_and_the_fold_refuses_on_every_tier(consumer):
    """Every judge read the file as the staging pinned it, and the bind stamps what is on disk.
    A file edited in between is one no judge read, whether or not a run stood beside them —
    and no later `--check` can tell, because the bind stamped the new digest itself."""
    done, workspace = staged(consumer)
    assert done.returncode == 0, done.stdout + done.stderr
    save_return(consumer, "round", FILE, clean_return([NODE, OTHER]))
    (consumer / "backend" / FILE).write_text("export function place() { return 2 }\n",
                                             encoding="utf-8")
    folded_done, record = folded(consumer)
    assert folded_done.returncode == 1, folded_done.stdout + folded_done.stderr
    assert FILE in folded_done.stdout and "changed since the staging" in folded_done.stdout
    assert "a fresh invocation under a new slug" in folded_done.stdout
    assert not record.exists()


def folded_clean(consumer: Path) -> Path:
    done, workspace = staged(consumer)
    assert done.returncode == 0, done.stdout + done.stderr
    save_return(consumer, "round", FILE, clean_return([NODE, OTHER]))
    folded_done, record = folded(consumer)
    assert folded_done.returncode == 0, folded_done.stdout + folded_done.stderr
    return record


def test_bind_record_with_the_workspace_refuses_a_file_that_moved_after_the_fold(consumer):
    """The fold checked the bytes; the bind is what stamps them, and the interval between the two
    is open. Given the workspace, the bind holds every staged file to the digest the staging
    read, and refuses the whole record before writing anything."""
    record = folded_clean(consumer)
    before = (consumer / "siegard-trace.json").read_text(encoding="utf-8")
    (consumer / "backend" / FILE).write_text("export function place() { return 3 }\n",
                                             encoding="utf-8")
    bound = run("--bind-record", consumer / "backend", consumer / "specs", record,
                "--workspace", consumer / "ws-round")
    assert bound.returncode == 1, bound.stdout + bound.stderr
    assert FILE in bound.stdout and "changed since the staging" in bound.stdout
    assert "nothing was bound" in bound.stdout
    assert (consumer / "siegard-trace.json").read_text(encoding="utf-8") == before


def test_bind_record_with_the_workspace_refuses_a_node_that_moved_after_the_fold(consumer):
    record = folded_clean(consumer)
    before = (consumer / "siegard-trace.json").read_text(encoding="utf-8")
    node_file = consumer / "specs" / f"{NODE}.md"
    node_file.write_text(node_file.read_text(encoding="utf-8").replace(
        "A customer problem submitted to the troubleshooting process.",
        "A customer problem submitted to the troubleshooting process. It is opened once."),
        encoding="utf-8")
    bound = run("--bind-record", consumer / "backend", consumer / "specs", record,
                "--workspace", consumer / "ws-round")
    assert bound.returncode == 1, bound.stdout + bound.stderr
    assert NODE in bound.stdout
    assert "moved in the specification since the staging" in bound.stdout
    assert (consumer / "siegard-trace.json").read_text(encoding="utf-8") == before


def test_bind_record_without_the_workspace_stamps_what_is_on_disk(consumer):
    """Stated so the difference is explicit: an implementation record has no workspace, and
    without one the bind reads each file fresh and stamps what stands — the guard is the
    workspace's, and only a caller that hands it over gets it."""
    record = folded_clean(consumer)
    (consumer / "backend" / FILE).write_text("export function place() { return 3 }\n",
                                             encoding="utf-8")
    bound = run("--bind-record", consumer / "backend", consumer / "specs", record)
    assert bound.returncode == 0, bound.stdout + bound.stderr


def test_workspace_is_a_mode_of_bind_record_and_names_the_manifest_it_needs(consumer):
    record = folded_clean(consumer)
    done = run("--check", consumer / "backend", "--workspace", consumer / "ws-round")
    assert done.returncode == 2 and "--workspace is a mode of --bind-record" in done.stderr
    done = run("--bind-record", consumer / "backend", consumer / "specs", record,
               "--workspace", consumer / "nowhere")
    assert done.returncode == 2 and "manifest.json" in done.stderr


def test_a_contradiction_naming_no_node_over_an_untraced_file_refuses_the_fold(consumer):
    """A finding naming no node holds every node of its file, and a file the trace binds
    nothing to has none: the finding would land nowhere and the record would carry no sign of
    it. A contradiction names the node it contradicts; over such a file, a fact no node holds
    is `unstated`, and that is the word the judge owes."""
    third = "domain/troubleshooting/hypothesis"
    untraced = "src/orders/new.ts"
    (consumer / "backend" / untraced).write_text("export const x = 1;\n", encoding="utf-8")
    done, workspace = review_staged(consumer, "--node", third, files=[FILE, untraced])
    assert done.returncode == 0, done.stdout + done.stderr
    save_return(consumer, "first-review", FILE, clean_return([NODE, OTHER]))
    finding = {"kind": "contradicts", "where": "line 1", "evidence": "export const x = 1;",
               "cost": "a constant no node names"}
    save_return(consumer, "first-review", untraced, clean_return([], findings=[finding]))
    premise = dict(PREMISE, files=[PREMISE["files"][0],
                                   {"path": untraced, "change": "new, written by the delivery"}])
    record = consumer / "siegard-reconcile" / "first-review.md"
    done = run("--fold", consumer / "backend", workspace, premised(consumer, premise), record)
    assert done.returncode == 1, done.stdout + done.stderr
    assert untraced in done.stdout and "line 1" in done.stdout
    assert "binds nothing to" in done.stdout and "`unstated`" in done.stdout
    assert not record.exists()

    save_return(consumer, "first-review", untraced,
                clean_return([], findings=[dict(finding, kind="unstated")]))
    done = run("--fold", consumer / "backend", workspace, premised(consumer, premise), record)
    assert done.returncode == 0, done.stdout + done.stderr
    front = yaml.safe_load(record.read_text(encoding="utf-8").split("---")[1])
    assert front["unstated"] == [{"file": untraced, "where": "line 1",
                                  "evidence": "export const x = 1;",
                                  "cost": "a constant no node names"}]


def test_the_staging_reads_the_corpus_once(consumer, monkeypatch):
    """One walk over `siegard-reconcile/` per staging: the omission guard and the both-ways
    reading are two questions of one corpus, and a second walk is a second reader of it."""
    walks: list[Path] = []
    original = trace.judged

    def counted(home: Path):
        walks.append(home)
        return original(home)

    monkeypatch.setattr(trace, "judged", counted)
    status = trace.stage(consumer / "backend", consumer / "specs", "once", consumer / "ws-once",
                         [FILE, SECOND])
    assert status == 0
    assert len(walks) == 1, f"the corpus was walked {len(walks)} time(s)"


# ---------------------------------------------------------------- adoption (SPEC-005)


RULE = "rules/troubleshooting/hypothesis-requires-evidence"
THIRD = "src/orders/index.ts"
KEPT_OUT = "src/orders/config.ts"
CANDIDATES = [NODE, OTHER, RULE]


@pytest.fixture
def adopting(tmp_path: Path) -> Path:
    """A consumer whose source no delivery wrote: no trace, four tracked files, a specification
    an analysis wrote from that source."""
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True, capture_output=True)
    spec_root = tmp_path / "specs"
    shutil.copytree(FIXTURE, spec_root)
    shutil.rmtree(spec_root / "projections", ignore_errors=True)
    target = tmp_path / "backend"
    (target / "src/orders").mkdir(parents=True)
    for given in (FILE, SECOND, THIRD, KEPT_OUT):
        (target / given).write_text(f"export const x = '{given}';\n", encoding="utf-8")
    (tmp_path / "siegard.json").write_text(json.dumps(
        {"specification_root": "specs", "targets": {"backend": "backend"}}) + "\n",
        encoding="utf-8")
    subprocess.run(["git", "-C", str(tmp_path), "add", "-A"], check=True)
    return tmp_path


def adopt_staged(consumer: Path, *extra, slug: str = "adopt-orders", files=None, nodes=None):
    workspace = consumer / f"ws-{slug}"
    node_args = [arg for node in (nodes or CANDIDATES) for arg in ("--node", node)]
    done = run("--stage", consumer / "backend", consumer / "specs", slug, workspace,
               *(files or [FILE, SECOND, THIRD]), "--adopt", *node_args, *extra)
    return done, workspace


def read_as(held: dict[str, str]) -> dict:
    return {"read": [{"node": node, "held_at": where,
                      "evidence": "export const x" if where != "nowhere" else "no construct"}
                     for node, where in held.items()]}


ADOPT_PREMISE = {"title": "Adopt the orders module",
                 "summary": "Source no delivery wrote, read against the nodes an analysis wrote "
                            "from it; the source did not change.",
                 "said": "reconcile it, the behavior is right",
           "target": "backend",
                 "files": [{"path": given, "change": "unchanged; adopted as it stands"}
                           for given in (FILE, SECOND, THIRD)]}


def adopted_record(adopting: Path, returns: dict[str, dict], slug: str = "adopt-orders"):
    for given, front in returns.items():
        save_return(adopting, slug, given, front)
    return folded(adopting, slug, ADOPT_PREMISE)


def test_an_adoption_stages_without_a_trace_and_reads_every_candidate_on_every_file(adopting):
    assert not (adopting / "siegard-trace.json").exists()
    done, workspace = adopt_staged(adopting, "--outside", KEPT_OUT)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "staged as an adoption — 3 candidate node(s)" in done.stdout
    manifest = manifest_of(workspace)
    assert manifest["adopt"] is True and manifest["outside"] == [KEPT_OUT]
    assert sorted(manifest["files"]) == sorted([FILE, SECOND, THIRD])
    assert all(sorted(meta["also"]) == sorted(CANDIDATES) for meta in manifest["files"].values())


def test_a_staging_without_a_trace_names_the_adoption_route(adopting):
    done = run("--stage", adopting / "backend", adopting / "specs", "plain", adopting / "ws",
               FILE)
    assert done.returncode == 2
    assert "an adoption (--adopt)" in done.stderr


@pytest.mark.parametrize("extra,said", [
    ((), "none was named"),
    (("--review",), "--adopt is its own staging"),
    (("--audit",), "--adopt is its own staging"),
])
def test_an_adoption_needs_candidates_and_is_no_other_staging(adopting, extra, said):
    nodes = [] if not extra else None
    workspace = adopting / "ws-bad"
    node_args = [arg for node in (CANDIDATES if nodes is None else nodes)
                 for arg in ("--node", node)]
    done = run("--stage", adopting / "backend", adopting / "specs", "bad", workspace, FILE,
               "--adopt", *node_args, *extra)
    assert done.returncode == 2
    assert said in done.stderr


def test_outside_belongs_to_an_adoption_and_never_to_the_file_set(adopting):
    done = run("--stage", adopting / "backend", adopting / "specs", "x", adopting / "ws-x", FILE,
               "--outside", KEPT_OUT)
    assert done.returncode == 2 and "--outside is a mode of --stage --adopt" in done.stderr
    done, _ = adopt_staged(adopting, "--outside", FILE)
    assert done.returncode == 2 and "is also in the file set" in done.stderr


def test_an_outside_set_with_no_file_judged_is_refused_naming_the_route(adopting):
    """An outside set is recorded by the adoption that judges the files it borders; a staging
    judging nothing would be a record of a judgment that never happened."""
    done = run("--stage", adopting / "backend", adopting / "specs", "x", adopting / "ws-x",
               "--adopt", "--node", NODE, "--outside", KEPT_OUT)
    assert done.returncode == 2
    assert "this staging judges no file" in done.stderr
    assert "named with the adoption of the context whose files it borders" in done.stderr


def test_the_fold_binds_each_adopted_node_to_the_files_that_hold_its_fact(adopting):
    """SPEC-005 R4: an adopted node binds the files whose judgment holds its fact and no others;
    a candidate no file holds is reported and bound to nothing, and a file holding no candidate
    is unbound."""
    staged_done, _ = adopt_staged(adopting, "--outside", KEPT_OUT)
    assert staged_done.returncode == 0, staged_done.stderr
    done, record = adopted_record(adopting, {
        FILE: read_as({NODE: "line 1", OTHER: "line 1", RULE: "nowhere"}),
        SECOND: read_as({NODE: "line 1", OTHER: "nowhere", RULE: "nowhere"}),
        THIRD: read_as({NODE: "nowhere", OTHER: "nowhere", RULE: "nowhere"}),
    })
    assert done.returncode == 0, done.stdout + done.stderr
    front = yaml.safe_load(record.read_text(encoding="utf-8").split("---")[1])
    assert front["contract_version"] == "siegard-reconcile/11"
    assert front["adopted"] is True and front["outside"] == [KEPT_OUT]
    by_node = {entry["node"]: entry for entry in front["nodes"]}
    assert by_node[NODE]["conforms"] and by_node[NODE]["encoded_at"] == sorted([FILE, SECOND])
    assert by_node[OTHER]["conforms"] and by_node[OTHER]["encoded_at"] == [FILE]
    assert RULE not in by_node, "a candidate no file holds answers for no pair"
    assert front["unheld"] == [{"node": RULE, "how": "read on 3 file(s), and every judge "
                                                   "answered `nowhere`: no file of the set "
                                                   "holds this fact"}]
    assert front["unbound"] == [THIRD], "a file no candidate was cleared in and no finding named"
    assert run("--reconciliation", record).returncode == 0
    bound = run("--bind-record", adopting / "backend", adopting / "specs", record)
    assert bound.returncode == 0, bound.stdout + bound.stderr
    trace_file = json.loads((adopting / "siegard-trace.json").read_text(encoding="utf-8"))
    assert {e["node"]: sorted(f["path"] for f in e["files"]) for e in trace_file["bindings"]} == {
        NODE: sorted([f"backend/{FILE}", f"backend/{SECOND}"]), OTHER: [f"backend/{FILE}"]}


def test_a_contradiction_against_a_candidate_leaves_it_unbound(adopting):
    adopt_staged(adopting)
    contradicted = read_as({NODE: "line 1", OTHER: "line 1", RULE: "nowhere"})
    contradicted["findings"] = [{"file": FILE, "where": "line 1", "node": OTHER,
                                 "kind": "contradicts", "evidence": "export const x",
                                 "cost": "the node says otherwise",
                                 "correction": "the source or the node"}]
    done, record = adopted_record(adopting, {
        FILE: contradicted,
        SECOND: read_as({NODE: "line 1", OTHER: "nowhere", RULE: "nowhere"}),
        THIRD: read_as({NODE: "nowhere", OTHER: "nowhere", RULE: "nowhere"}),
    })
    assert done.returncode == 0, done.stdout + done.stderr
    front = yaml.safe_load(record.read_text(encoding="utf-8").split("---")[1])
    by_node = {entry["node"]: entry for entry in front["nodes"]}
    assert by_node[OTHER]["conforms"] is False and by_node[OTHER]["observed_at"] == [FILE], \
        "a contradicted candidate names the files the finding was read in, and no others"
    assert by_node[NODE]["conforms"] is True


def test_a_bound_file_that_still_holds_a_node_another_bound_file_lost_is_named(adopting):
    adopt_staged(adopting)
    _, record = adopted_record(adopting, {
        FILE: read_as({NODE: "line 1", OTHER: "line 1", RULE: "nowhere"}),
        SECOND: read_as({NODE: "line 1", OTHER: "nowhere", RULE: "nowhere"}),
        THIRD: read_as({NODE: "nowhere", OTHER: "nowhere", RULE: "nowhere"}),
    })
    assert run("--bind-record", adopting / "backend", adopting / "specs", record).returncode == 0
    adopt_staged(adopting, slug="adopt-again", nodes=[NODE])
    done, again = adopted_record(adopting, {
        FILE: read_as({NODE: "nowhere"}),
        SECOND: read_as({NODE: "line 1"}),
        THIRD: read_as({NODE: "nowhere"}),
    }, slug="adopt-again")
    assert done.returncode == 0, done.stdout + done.stderr
    front = yaml.safe_load(again.read_text(encoding="utf-8").split("---")[1])
    entry = {e["node"]: e for e in front["nodes"]}[NODE]
    assert entry["conforms"] is False
    assert entry["observed_at"] == sorted([FILE, SECOND]), \
        "every file the trace binds the node to is named, the one still holding it too"
    assert f"still held in {SECOND}" in entry["how"]
    bound = run("--bind-record", adopting / "backend", adopting / "specs", again)
    assert bound.returncode == 0, bound.stdout + bound.stderr


def test_a_node_contradicted_in_one_file_while_its_bound_files_still_hold_it_binds_the_rest(
        adopting):
    """A contradiction in a file the node was never bound to, while every file it is bound to
    still holds it: the node is not released, every bound file is named so the bind can account
    for its pair, and the rest of the record is bound."""
    adopt_staged(adopting)
    _, record = adopted_record(adopting, {
        FILE: read_as({NODE: "line 1", OTHER: "line 1", RULE: "nowhere"}),
        SECOND: read_as({NODE: "line 1", OTHER: "nowhere", RULE: "nowhere"}),
        THIRD: read_as({NODE: "nowhere", OTHER: "nowhere", RULE: "nowhere"}),
    })
    assert run("--bind-record", adopting / "backend", adopting / "specs", record).returncode == 0
    adopt_staged(adopting, slug="adopt-again", nodes=[NODE, RULE])
    contradicted = read_as({NODE: "nowhere", RULE: "line 1"})
    contradicted["findings"] = [{"file": THIRD, "where": "line 1", "node": NODE,
                                 "kind": "contradicts", "evidence": "export const x",
                                 "cost": "the node says otherwise",
                                 "correction": "the source or the node"}]
    done, again = adopted_record(adopting, {
        FILE: read_as({NODE: "line 1", RULE: "nowhere"}),
        SECOND: read_as({NODE: "line 1", RULE: "nowhere"}),
        THIRD: contradicted,
    }, slug="adopt-again")
    assert done.returncode == 0, done.stdout + done.stderr
    front = yaml.safe_load(again.read_text(encoding="utf-8").split("---")[1])
    by_node = {e["node"]: e for e in front["nodes"]}
    assert by_node[NODE]["conforms"] is False
    assert by_node[NODE]["observed_at"] == sorted([FILE, SECOND, THIRD])
    bound = run("--bind-record", adopting / "backend", adopting / "specs", again)
    assert bound.returncode == 0, bound.stdout + bound.stderr
    trace_file = json.loads((adopting / "siegard-trace.json").read_text(encoding="utf-8"))
    files_of = {e["node"]: sorted(f["path"] for f in e["files"]) for e in trace_file["bindings"]}
    assert files_of[RULE] == [f"backend/{THIRD}"]
    assert files_of[NODE] == sorted([f"backend/{FILE}", f"backend/{SECOND}"])


def test_untraced_tells_the_four_states_apart_after_an_adoption(adopting):
    """SPEC-005 R5: bound, holds-nothing, outside, unsurveyed — one state per tracked file."""
    (adopting / "backend/src/orders/later.ts").write_text("x\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(adopting), "add", "-A"], check=True)
    adopt_staged(adopting, "--outside", KEPT_OUT)
    _, record = adopted_record(adopting, {
        FILE: read_as({NODE: "line 1", OTHER: "line 1", RULE: "nowhere"}),
        SECOND: read_as({NODE: "line 1", OTHER: "nowhere", RULE: "nowhere"}),
        THIRD: read_as({NODE: "nowhere", OTHER: "nowhere", RULE: "nowhere"}),
    })
    assert run("--bind-record", adopting / "backend", adopting / "specs", record).returncode == 0
    done = run("--untraced", adopting / "backend", "--all")
    assert done.returncode == 0, done.stdout + done.stderr
    assert "5 tracked file(s) under backend: 2 bound, 3 no binding names" in done.stdout
    assert "  1 holds-nothing:" in done.stdout and "  1 outside:" in done.stdout
    assert "  1 unsurveyed:" in done.stdout
    assert f"holds-nothing:\n  backend/{THIRD}" in done.stdout
    assert f"outside:\n  backend/{KEPT_OUT}" in done.stdout
    assert "unsurveyed:\n  backend/src/orders/later.ts" in done.stdout


def listed(report: str, state: str) -> list[str]:
    """The lines `--untraced --all` lists under one state."""
    return report.split(f"\n{state}:\n", 1)[1].split("\n\n", 1)[0].splitlines()


def test_a_submodule_is_kept_outside_and_never_handed_to_a_survey(adopting):
    """SPEC-005 R5: a submodule is one entry git tracks, holding no content of the repository —
    outside is the one state an adoption can move it to, and a survey is never handed it."""
    submodule = "vendor/kit"
    (adopting / "backend" / submodule).mkdir(parents=True)
    subprocess.run(["git", "-C", str(adopting), "update-index", "--add", "--cacheinfo",
                    f"160000,{'1' * 40},backend/{submodule}"], check=True)
    before = run("--untraced", adopting / "backend", "--all")
    assert f"  backend/{submodule}" in listed(before.stdout, "unsurveyed"), before.stdout

    area = run("--area", adopting / "backend", "vendor")
    assert area.returncode == 2 and "is a submodule" in area.stderr, area.stdout + area.stderr

    staged, workspace = adopt_staged(adopting, "--outside", KEPT_OUT, "--outside", submodule)
    assert staged.returncode == 0, staged.stdout + staged.stderr
    assert manifest_of(workspace)["outside"] == sorted([KEPT_OUT, submodule])
    _, record = adopted_record(adopting, {
        FILE: read_as({NODE: "line 1", OTHER: "line 1", RULE: "nowhere"}),
        SECOND: read_as({NODE: "line 1", OTHER: "nowhere", RULE: "nowhere"}),
        THIRD: read_as({NODE: "nowhere", OTHER: "nowhere", RULE: "nowhere"}),
    })
    assert run("--bind-record", adopting / "backend", adopting / "specs", record).returncode == 0
    after = run("--untraced", adopting / "backend", "--all")
    assert "  2 outside:" in after.stdout, after.stdout
    assert f"  backend/{submodule}" in listed(after.stdout, "outside")
    assert "  0 unsurveyed:" in after.stdout


def test_an_outside_path_nothing_tracks_and_nothing_holds_is_still_refused(adopting):
    done, _ = adopt_staged(adopting, "--outside", "src/orders/never.ts")
    assert done.returncode == 2 and "does not exist" in done.stderr


def test_outside_needs_adopted_in_the_contract():
    from jsonschema import Draft202012Validator
    schema = json.loads((REPO / "src/claude/schemas/reconciliation.json").read_text())
    base = {"contract_version": "siegard-reconcile/11", "title": "t", "summary": "s",
            "target": "backend", "files": [{"path": FILE, "change": "c"}],
            "nodes": [], "unbound": [FILE], "outside": [KEPT_OUT]}
    assert list(Draft202012Validator(schema).iter_errors(base))
    assert not list(Draft202012Validator(schema).iter_errors({**base, "adopted": True}))


def test_an_adoption_owes_only_what_was_found(adopting):
    """A candidate no file holds claims no pair, so `--owed` lists the finding against the
    contradicted candidate and nothing per file for the unheld one."""
    adopt_staged(adopting)
    contradicted = read_as({NODE: "line 1", OTHER: "line 1", RULE: "nowhere"})
    contradicted["findings"] = [{"file": FILE, "where": "line 1", "node": OTHER,
                                 "kind": "contradicts", "evidence": "export const x",
                                 "cost": "the node says otherwise",
                                 "correction": "the source or the node"}]
    _, record = adopted_record(adopting, {
        FILE: contradicted,
        SECOND: read_as({NODE: "line 1", OTHER: "nowhere", RULE: "nowhere"}),
        THIRD: read_as({NODE: "nowhere", OTHER: "nowhere", RULE: "nowhere"}),
    })
    assert run("--bind-record", adopting / "backend", adopting / "specs", record).returncode == 0
    owed = run("--owed", adopting / "backend")
    assert OTHER in owed.stdout
    assert RULE not in owed.stdout
    convergence = run("--convergence", adopting / "backend", adopting / "specs", adopting / "specs")
    assert "1 finding(s) past reconciliations left open" in convergence.stdout, convergence.stdout


def test_a_restating_comment_does_not_keep_a_candidate_unbound(adopting):
    adopt_staged(adopting)
    restated = read_as({NODE: "line 1", OTHER: "line 1", RULE: "nowhere"})
    restated["findings"] = [{"file": FILE, "where": "line 1", "node": OTHER, "kind": "restates",
                             "evidence": "// evidence is attached to a case",
                             "cost": "the fact is said again in prose"}]
    done, record = adopted_record(adopting, {
        FILE: restated,
        SECOND: read_as({NODE: "line 1", OTHER: "nowhere", RULE: "nowhere"}),
        THIRD: read_as({NODE: "nowhere", OTHER: "nowhere", RULE: "nowhere"}),
    })
    assert done.returncode == 0, done.stdout + done.stderr
    front = yaml.safe_load(record.read_text(encoding="utf-8").split("---")[1])
    by_node = {entry["node"]: entry for entry in front["nodes"]}
    assert by_node[OTHER]["conforms"] is True and by_node[OTHER]["encoded_at"] == [FILE]
    assert [e["file"] for e in front["restates"]] == [FILE]


def test_nowhere_with_a_reason_after_it_is_still_nowhere(adopting):
    """A judge writing `nowhere. The file does no ranking.` answered nowhere; binding the node to
    that file would stamp a claim its own judge denied."""
    adopt_staged(adopting)
    done, record = adopted_record(adopting, {
        FILE: read_as({NODE: "line 1", OTHER: "nowhere. The file declares no evidence.",
                       RULE: "Nowhere in this file."}),
        SECOND: read_as({NODE: "line 1", OTHER: "nowhere", RULE: "nowhere"}),
        THIRD: read_as({NODE: "nowhere", OTHER: "nowhere", RULE: "nowhere"}),
    })
    assert done.returncode == 0, done.stdout + done.stderr
    front = yaml.safe_load(record.read_text(encoding="utf-8").split("---")[1])
    cleared = {e["node"]: e["encoded_at"] for e in front["nodes"] if e["conforms"]}
    assert cleared == {NODE: sorted([FILE, SECOND])}
    assert sorted(e["node"] for e in front["unheld"]) == sorted([OTHER, RULE])


def named_nowhere(held: dict[str, str]) -> dict:
    """A return answering every candidate held `nowhere` by identity alone (SPEC-005 R12)."""
    front = read_as({node: where for node, where in held.items() if where != "nowhere"})
    front["nowhere"] = [node for node, where in held.items() if where == "nowhere"]
    return front


def test_a_node_read_beside_and_named_nowhere_folds_as_a_read_nowhere(adopting):
    """SPEC-005 R12: a candidate the file does not hold, named by identity alone, folds exactly as
    the same answer written as a `read` entry — never a holder, and still counted where it was
    judged, so the unheld candidate is read on every file and the file holding none is unbound."""
    adopt_staged(adopting)
    answers = {FILE: {NODE: "line 1", OTHER: "line 1", RULE: "nowhere"},
               SECOND: {NODE: "line 1", OTHER: "nowhere", RULE: "nowhere"},
               THIRD: {NODE: "nowhere", OTHER: "nowhere", RULE: "nowhere"}}
    done, record = adopted_record(adopting, {given: named_nowhere(held)
                                             for given, held in answers.items()})
    assert done.returncode == 0, done.stdout + done.stderr
    front = yaml.safe_load(record.read_text(encoding="utf-8").split("---")[1])
    by_node = {entry["node"]: entry for entry in front["nodes"]}
    assert by_node[NODE]["conforms"] and by_node[NODE]["encoded_at"] == sorted([FILE, SECOND])
    assert by_node[OTHER]["conforms"] and by_node[OTHER]["encoded_at"] == [FILE]
    assert front["unheld"] == [{"node": RULE, "how": "read on 3 file(s), and every judge "
                                                   "answered `nowhere`: no file of the set "
                                                   "holds this fact"}]
    assert front["unbound"] == [THIRD]
    assert run("--reconciliation", record).returncode == 0
    adopt_staged(adopting, slug="written-out")
    _, written_out = adopted_record(adopting, {given: read_as(held)
                                               for given, held in answers.items()},
                                    slug="written-out")
    def answered(path: Path) -> tuple:
        said = yaml.safe_load(path.read_text(encoding="utf-8").split("---")[1])
        return said["nodes"], said["unheld"], said["unbound"]
    assert answered(record) == answered(written_out), \
        "the bare identity and the `read` entry are one answer, and fold to one record"


def test_a_bound_node_named_nowhere_is_a_delegation_to_run_again(consumer):
    """A bound pair read nowhere is quoted into the record a release is decided from; a bare name
    quotes nothing, so the return is refused rather than folded around."""
    staged(consumer)
    save_return(consumer, "round", FILE, clean_return([NODE], nowhere=[OTHER]))
    done, record = folded(consumer)
    assert done.returncode == 1
    assert f"nowhere: {OTHER} is bound to {FILE}" in done.stdout and "run again" in done.stdout
    assert not record.exists()


def test_a_node_answered_in_read_and_in_nowhere_is_refused(adopting):
    adopt_staged(adopting)
    twice = read_as({NODE: "line 1", OTHER: "line 1", RULE: "nowhere"})
    twice["nowhere"] = [RULE]
    done, record = adopted_record(adopting, {
        FILE: twice,
        SECOND: named_nowhere({NODE: "line 1", OTHER: "nowhere", RULE: "nowhere"}),
        THIRD: named_nowhere({NODE: "nowhere", OTHER: "nowhere", RULE: "nowhere"}),
    })
    assert done.returncode == 1
    assert f"read: {RULE} appears 2 times" in done.stdout
    assert not record.exists()


def test_the_pack_marks_every_node_read_beside_the_files_bindings(adopting):
    _, workspace = adopt_staged(adopting)
    pack = Path(manifest_of(workspace)["files"][FILE]["pack"]).read_text(encoding="utf-8")
    headers = [line for line in pack.splitlines() if line.startswith("=== ")]
    assert headers == [f"=== {node} (beside)" for node in CANDIDATES]
    assert "named under `nowhere`, by identity alone" in pack


def test_a_pack_with_nothing_read_beside_offers_no_bare_answer(consumer):
    for done, workspace in (staged(consumer, slug="plain"),
                            review_staged(consumer, "--node", "domain/troubleshooting/hypothesis")):
        assert done.returncode == 0, done.stdout + done.stderr
        pack = Path(manifest_of(workspace)["files"][FILE]["pack"]).read_text(encoding="utf-8")
        assert "(beside)" not in pack and "`nowhere`, by identity alone" not in pack


def test_a_later_adoption_that_finds_a_candidate_unheld_closes_its_earlier_finding(adopting):
    adopt_staged(adopting, slug="first")
    contradicted = read_as({NODE: "line 1", OTHER: "line 1", RULE: "nowhere"})
    contradicted["findings"] = [{"file": FILE, "where": "line 1", "node": OTHER,
                                 "kind": "contradicts", "evidence": "// evidence belongs to a case",
                                 "cost": "the rule is said in prose", "correction": "remove it"}]
    _, first = adopted_record(adopting, {
        FILE: contradicted,
        SECOND: read_as({NODE: "line 1", OTHER: "nowhere", RULE: "nowhere"}),
        THIRD: read_as({NODE: "nowhere", OTHER: "nowhere", RULE: "nowhere"}),
    }, slug="first")
    assert run("--bind-record", adopting / "backend", adopting / "specs", first).returncode == 0
    assert OTHER in run("--owed", adopting / "backend").stdout
    (adopting / "backend" / FILE).write_text("export const y = 1;\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(adopting), "add", "-A"], check=True)
    staged_done, _ = adopt_staged(adopting, slug="second", files=[FILE], nodes=[OTHER])
    assert staged_done.returncode == 0, staged_done.stdout + staged_done.stderr
    premise = dict(ADOPT_PREMISE, files=[{"path": FILE, "change": "a comment removed"}])
    save_return(adopting, "second", FILE, read_as({NODE: "line 1", OTHER: "nowhere"}))
    done, second = folded(adopting, "second", premise)
    assert done.returncode == 0, done.stdout + done.stderr
    assert run("--bind-record", adopting / "backend", adopting / "specs", second).returncode == 0
    owed = run("--owed", adopting / "backend")
    assert owed.returncode == 0, owed.stdout
    assert "no bind closed" not in owed.stdout, "the later unheld reading closed the finding"
    assert "1 pair(s) the records answer both ways" in owed.stdout


def test_an_adoption_certifies_a_candidate_no_trace_binds_yet(adopting):
    """A certification rides the reading that decides whether a candidate is bound at all, so an
    adoption takes one for a node the trace does not hold yet, and the bind writes it as decided
    by the test from the first binding it ever has."""
    registry_deciding(adopting)
    proof_at(adopting)
    subprocess.run(["git", "-C", str(adopting), "add", "-A"], check=True)
    ask = certifying(adopting, {"node": NODE, "proof": [PROOF], "step": "lint"})
    staged_done, _ = adopt_staged(adopting, "--certify", ask)
    assert staged_done.returncode == 0, staged_done.stdout + staged_done.stderr
    save_certification(adopting, "adopt-orders", NODE, COVERED)
    done, record = adopted_record(adopting, {
        FILE: read_as({NODE: "line 1", OTHER: "line 1", RULE: "nowhere"}),
        SECOND: read_as({NODE: "line 1", OTHER: "nowhere", RULE: "nowhere"}),
        THIRD: read_as({NODE: "nowhere", OTHER: "nowhere", RULE: "nowhere"}),
    })
    assert done.returncode == 0, done.stdout + done.stderr
    front = yaml.safe_load(record.read_text(encoding="utf-8").split("---")[1])
    [entry] = [e for e in front["nodes"] if e["node"] == NODE]
    assert entry["conforms"] is True and entry["decided_by"] == "test"
    assert run("--reconciliation", record).returncode == 0
    bound = run("--bind-record", adopting / "backend", adopting / "specs", record)
    assert bound.returncode == 0, bound.stdout + bound.stderr
    trace_entry = [e for e in json.loads((adopting / "siegard-trace.json")
                                         .read_text(encoding="utf-8"))["bindings"]
                   if e["node"] == NODE][0]
    assert trace_entry["decided_by"] == "test"


def test_an_adoption_refuses_to_certify_a_node_it_does_not_read(adopting):
    registry_deciding(adopting)
    proof_at(adopting)
    subprocess.run(["git", "-C", str(adopting), "add", "-A"], check=True)
    ask = certifying(adopting, {"node": "domain/troubleshooting/hypothesis", "proof": [PROOF],
                                "step": "lint"})
    done, _ = adopt_staged(adopting, "--certify", ask)
    assert done.returncode == 2
    assert "is no candidate of this adoption" in done.stderr


def test_an_empty_findings_list_says_what_an_absent_one_says(consumer):
    """A judge writing `findings: []` found nothing, exactly as one omitting the key; refusing it
    would buy a second delegation over the same bytes for the same answer."""
    staged(consumer)
    save_return(consumer, "round", FILE, clean_return([NODE, OTHER], findings=[]))
    done, record = folded(consumer)
    assert done.returncode == 0, done.stdout + done.stderr
    front = yaml.safe_load(record.read_text(encoding="utf-8").split("---")[1])
    assert all(entry["conforms"] for entry in front["nodes"])


# ---------------------------------------------------------- adoption over a ledger (SPEC-005 R8)


LEDGER_MATERIAL = """---
contract_version: siegard-survey/1
target: backend
files:
  - src/orders/place.ts
  - src/orders/bill.ts
  - src/orders/index.ts
---

## Facts
- A case is opened and carries a status. `src/orders/place.ts` (`place`).
- A hypothesis needs evidence before it is accepted. `src/orders/bill.ts` (`bill`).
- Evidence is attached to a case. `src/orders/place.ts` (`place`), `src/orders/bill.ts` (`bill`).
- The module re-exports its routes. `src/orders/index.ts`.

## Answers
None.

## Vocabularies
None.

## Upstream artifacts
None.

## Outside the domain
None.

## Observed and not decided here
None.
"""


def ledgered(adopting: Path) -> Path:
    survey = adopting / "siegard-survey" / "adopt-orders"
    survey.mkdir(parents=True)
    (survey / "orders.md").write_text(LEDGER_MATERIAL, encoding="utf-8")
    lines = LEDGER_MATERIAL.split("\n")
    at = {key: n for n, line in enumerate(lines, start=1)
          for key in ("opened", "hypothesis", "attached", "re-exports") if key in line}
    front = {"contract_version": "siegard-ledger/1", "material": ["orders.md"], "entries": [
        {"at": f"orders.md:{at['opened']}", "node": NODE},
        {"at": f"orders.md:{at['hypothesis']}", "node": RULE},
        {"at": f"orders.md:{at['attached']}", "node": OTHER},
        {"at": f"orders.md:{at['re-exports']}", "outside": "module wiring"}]}
    path = survey / "ledger.md"
    path.write_text("---\n" + yaml.safe_dump(front, sort_keys=False) + "---\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(adopting), "add", "-A"], check=True)
    return path


def test_a_ledger_hands_each_file_the_candidates_its_own_facts_landed_in(adopting):
    ledger = ledgered(adopting)
    workspace = adopting / "ws-ledger"
    done = run("--stage", adopting / "backend", adopting / "specs", "adopt-orders", workspace,
               "--adopt", "--ledger", ledger)
    assert done.returncode == 0, done.stdout + done.stderr
    manifest = manifest_of(workspace)
    assert manifest["ledger"] == str(ledger)
    assert sorted(manifest["files"]) == [SECOND, FILE], "index.ts, which no fact names, is not judged"
    assert manifest["files"][FILE]["also"] == sorted([NODE, OTHER])
    assert manifest["files"][SECOND]["also"] == sorted([OTHER, RULE])
    assert manifest["unbound"] == [SECOND, FILE, THIRD] or THIRD in manifest["unbound"]
    pack = Path(manifest["files"][FILE]["pack"]).read_text(encoding="utf-8")
    assert f"=== {NODE}" in pack and f"=== {OTHER}" in pack and f"=== {RULE}" not in pack
    index = (workspace / "candidates.txt").read_text(encoding="utf-8")
    assert f"{RULE} — a candidate of this adoption, read against: {SECOND}" in index
    assert "3 candidate node(s) from the ledger, 4 pair(s) over 2 file(s) (2 at most on one file)" \
        in done.stdout


def test_a_ledger_adoption_folds_and_binds_per_file(adopting):
    ledger = ledgered(adopting)
    workspace = adopting / "ws-adopt-orders"
    done = run("--stage", adopting / "backend", adopting / "specs", "adopt-orders", workspace,
               "--adopt", "--ledger", ledger)
    assert done.returncode == 0, done.stderr
    premise = dict(ADOPT_PREMISE, files=[{"path": given, "change": "adopted as it stands"}
                                         for given in (FILE, SECOND, THIRD)])
    save_return(adopting, "adopt-orders", FILE, read_as({NODE: "line 1", OTHER: "line 1"}))
    save_return(adopting, "adopt-orders", SECOND, read_as({OTHER: "nowhere", RULE: "line 1"}))
    done, record = folded(adopting, "adopt-orders", premise)
    assert done.returncode == 0, done.stdout + done.stderr
    front = yaml.safe_load(record.read_text(encoding="utf-8").split("---")[1])
    by_node = {e["node"]: e for e in front["nodes"]}
    assert by_node[NODE]["encoded_at"] == [FILE]
    assert by_node[OTHER]["encoded_at"] == [FILE], "read nowhere in bill.ts, held in place.ts"
    assert by_node[RULE]["encoded_at"] == [SECOND]
    assert front["unbound"] == [THIRD], "a file no fact names is in the set, judged by nobody"
    assert run("--bind-record", adopting / "backend", adopting / "specs", record).returncode == 0
    untraced = run("--untraced", adopting / "backend")
    assert "1 holds-nothing" in untraced.stdout


def test_a_named_file_outside_the_ledger_s_areas_is_refused(adopting):
    ledger = ledgered(adopting)
    done = run("--stage", adopting / "backend", adopting / "specs", "x", adopting / "ws-x",
               KEPT_OUT, "--adopt", "--ledger", ledger)
    assert done.returncode == 2 and "is not a file the ledger's material read" in done.stderr


def test_ledger_with_stage_is_a_mode_of_adopt(adopting):
    ledger = ledgered(adopting)
    done = run("--stage", adopting / "backend", adopting / "specs", "x", adopting / "ws-x", FILE,
               "--ledger", ledger)
    assert done.returncode == 2 and "is a mode of --adopt" in done.stderr


def test_an_adoption_refuses_a_ledger_with_an_open_line(adopting):
    """SPEC-005 R8: an open line is a fact the analysis has not answered yet, so no judge is
    handed its candidates until it is."""
    ledger = ledgered(adopting)
    front = yaml.safe_load(ledger.read_text(encoding="utf-8").split("---")[1])
    front["entries"].append({"at": front["entries"][0]["at"], "open": "who may open a case"})
    ledger.write_text("---\n" + yaml.safe_dump(front, sort_keys=False) + "---\n", encoding="utf-8")
    done = run("--stage", adopting / "backend", adopting / "specs", "x", adopting / "ws-x",
               "--adopt", "--ledger", ledger)
    assert done.returncode == 2
    assert "no line of it is left open" in done.stderr and "open: orders.md:" in done.stderr


def test_an_adoption_refuses_a_ledger_over_prose_material(adopting):
    """SPEC-005 R8: prose names no area, so an adoption over it would judge nothing and say so
    nowhere."""
    ledger = ledgered(adopting)
    agenda = ledger.parent / "agenda.md"
    agenda.write_text("Cases are opened by an operator.\n", encoding="utf-8")
    front = yaml.safe_load(ledger.read_text(encoding="utf-8").split("---")[1])
    front["material"].append("agenda.md")
    front["digests"] = {"agenda.md": trace.spec.digest_of(agenda)}
    front["entries"].append({"at": "agenda.md:1", "node": NODE})
    ledger.write_text("---\n" + yaml.safe_dump(front, sort_keys=False) + "---\n", encoding="utf-8")
    done = run("--stage", adopting / "backend", adopting / "specs", "x", adopting / "ws-x",
               "--adopt", "--ledger", ledger)
    assert done.returncode == 2
    assert "not survey or intent material: agenda.md" in done.stderr


def test_a_pair_stamped_against_an_earlier_node_text_is_never_omitted(consumer):
    """The omission guard reads the pair's own stamp, not the entry's: a file a later bind left
    at the node's earlier text is owed a judge even while the entry's digest is current."""
    node_file = consumer / "specs" / f"{NODE}.md"
    node_file.write_text(node_file.read_text(encoding="utf-8") + "\nMoved.\n", encoding="utf-8")
    third = "src/orders/ship.ts"
    (consumer / "backend" / third).write_text("export function ship() {}\n", encoding="utf-8")
    assert run("--bind", consumer / "backend", consumer / "specs", NODE, third).returncode == 0
    done, workspace = staged(consumer, files=[SECOND])
    assert done.returncode == 0, done.stdout + done.stderr
    manifest = manifest_of(workspace)
    assert manifest["omitted"] == [], "(NODE, SECOND) computes at the file but not at the node's text it was stamped against"
    assert NODE in manifest["files"][SECOND]["nodes"]


def declare_tests(consumer: Path) -> None:
    declared = json.loads((consumer / "siegard.json").read_text(encoding="utf-8"))
    declared["tests"] = {"backend": [{"under": "tests", "suffix": ".spec.ts", "nested": True}]}
    (consumer / "siegard.json").write_text(json.dumps(declared) + "\n", encoding="utf-8")


def test_an_adoption_refuses_a_declared_test_in_its_file_set_and_hands_the_certification(adopting):
    """SPEC-005 R6: a declared test is never adopted as source. The refusal names the route the
    test does have — a certification's proof — in the shape `--certify` takes."""
    proof_at(adopting)
    subprocess.run(["git", "-C", str(adopting), "add", "-A"], check=True)
    declare_tests(adopting)
    done, _ = adopt_staged(adopting, files=[FILE, SECOND, PROOF])
    assert done.returncode == 2
    assert f"{PROOF} is a declared test" in done.stderr
    assert f"proof: [{PROOF}]" in done.stderr


def test_an_adoption_still_certifies_a_declared_test_offered_as_proof(adopting):
    registry_deciding(adopting)
    proof_at(adopting)
    subprocess.run(["git", "-C", str(adopting), "add", "-A"], check=True)
    declare_tests(adopting)
    ask = certifying(adopting, {"node": NODE, "proof": [PROOF], "step": "lint"})
    done, _ = adopt_staged(adopting, "--certify", ask)
    assert done.returncode == 0, done.stdout + done.stderr


def test_a_test_an_earlier_adoption_judged_stays_holds_nothing_once_tests_are_declared(adopting):
    """The chain reads what a record says before what the declaration says: a test a record
    judged or kept out is read as that record read it, and no record is rewritten."""
    proof_at(adopting)
    subprocess.run(["git", "-C", str(adopting), "add", "-A"], check=True)
    staged, _ = adopt_staged(adopting, files=[FILE, SECOND, THIRD, PROOF])
    assert staged.returncode == 0, staged.stdout + staged.stderr
    for given, front in {
        FILE: read_as({NODE: "line 1", OTHER: "line 1", RULE: "nowhere"}),
        SECOND: read_as({NODE: "line 1", OTHER: "nowhere", RULE: "line 1"}),
        THIRD: read_as({NODE: "nowhere", OTHER: "nowhere", RULE: "nowhere"}),
        PROOF: read_as({NODE: "nowhere", OTHER: "nowhere", RULE: "nowhere"}),
    }.items():
        save_return(adopting, "adopt-orders", given, front)
    premise = dict(ADOPT_PREMISE, files=ADOPT_PREMISE["files"] + [
        {"path": PROOF, "change": "unchanged; adopted as it stands"}])
    done, record = folded(adopting, "adopt-orders", premise)
    assert done.returncode == 0, done.stdout + done.stderr
    assert run("--bind-record", adopting / "backend", adopting / "specs", record).returncode == 0
    declare_tests(adopting)
    done = run("--untraced", adopting / "backend", "--all")
    assert done.returncode == 0, done.stdout + done.stderr
    assert f"holds-nothing:\n  backend/{THIRD}\n  backend/{PROOF}" in done.stdout
    assert "  0 uncertified:" in done.stdout


def test_a_file_one_adoption_kept_outside_and_another_judged_holds_nothing(adopting):
    """«a file more than one of these describes is in the first of them» (SPEC-005 R5): judged
    by one adoption and kept outside by another, a file holds nothing — the judgment is read
    before the exclusion, and neither record is rewritten."""
    staged_done, _ = adopt_staged(adopting, "--outside", KEPT_OUT)
    assert staged_done.returncode == 0, staged_done.stdout + staged_done.stderr
    done, record = adopted_record(adopting, {
        FILE: read_as({NODE: "line 1", OTHER: "line 1", RULE: "nowhere"}),
        SECOND: read_as({NODE: "line 1", OTHER: "nowhere", RULE: "nowhere"}),
        THIRD: read_as({NODE: "nowhere", OTHER: "nowhere", RULE: "nowhere"}),
    })
    assert done.returncode == 0, done.stdout + done.stderr
    assert run("--bind-record", adopting / "backend", adopting / "specs", record).returncode == 0
    staged_done, _ = adopt_staged(adopting, slug="adopt-config", files=[KEPT_OUT])
    assert staged_done.returncode == 0, staged_done.stdout + staged_done.stderr
    save_return(adopting, "adopt-config", KEPT_OUT,
                read_as({NODE: "nowhere", OTHER: "nowhere", RULE: "nowhere"}))
    premise = dict(ADOPT_PREMISE, files=[{"path": KEPT_OUT,
                                          "change": "unchanged; adopted as it stands"}])
    done, _ = folded(adopting, "adopt-config", premise)
    assert done.returncode == 0, done.stdout + done.stderr
    done = run("--untraced", adopting / "backend", "--all")
    assert done.returncode == 0, done.stdout + done.stderr
    assert f"holds-nothing:\n  backend/{KEPT_OUT}\n  backend/{THIRD}" in done.stdout
    assert f"outside:\n  backend/{KEPT_OUT}" not in done.stdout


# ---------------------------------------------------------------- the waves


def test_the_staging_cuts_the_delegations_into_waves_and_the_receipt_lists_them(consumer):
    """"No larger than the harness runs at once" was a sentence in three skills, and a sentence
    sizes nothing: the staging cuts the list, the manifest carries it, and the receipt prints
    it, so a session dispatches what it reads rather than what it estimates."""
    done, workspace = staged(consumer)
    assert done.returncode == 0, done.stdout + done.stderr
    manifest = manifest_of(workspace)
    assert manifest["concurrency"] == 20
    assert manifest["waves"] == [[FILE]], "the second file is current and unowed; no judge, no wave"
    assert "dispatch in 1 wave(s) of at most 20 subagent(s)" in done.stdout
    assert f"wave 1: 1 — {FILE}" in done.stdout


def test_a_narrower_concurrency_cuts_more_waves_in_the_staged_order(consumer):
    workspace = consumer / "ws-narrow"
    done = run("--stage", consumer / "backend", consumer / "specs", "narrow", workspace,
               FILE, SECOND, "--audit", "--concurrency", "1")
    assert done.returncode == 0, done.stdout + done.stderr
    assert manifest_of(workspace)["waves"] == [[SECOND], [FILE]], \
        "the waves follow the manifest's own order, which is the files sorted"
    assert "wave 2: 1 — " + FILE in done.stdout


def test_a_missing_return_names_the_wave_that_has_not_finished(consumer):
    workspace = consumer / "ws-narrow"
    run("--stage", consumer / "backend", consumer / "specs", "narrow", workspace,
        FILE, SECOND, "--audit", "--concurrency", "1")
    save_return(consumer, "narrow", FILE, clean_return([NODE, OTHER]))
    done, _ = folded(consumer, "narrow")
    assert done.returncode == 1
    assert f"{SECOND}: no return at" in done.stdout and "(wave 1 has not finished)" in done.stdout


def test_concurrency_is_a_whole_number_and_a_mode_of_stage_alone(consumer):
    workspace = consumer / "ws-bad"
    zero = run("--stage", consumer / "backend", consumer / "specs", "bad", workspace, FILE,
               "--concurrency", "0")
    assert zero.returncode == 2 and "at least 1" in zero.stderr
    elsewhere = run("--check", consumer / "backend", "--concurrency", "3")
    assert elsewhere.returncode == 2 and "a mode of --stage" in elsewhere.stderr


# ------------------------------------------------ a refusal is pinned at what it was read at


def test_the_staging_pins_each_offered_proof_s_digest_on_the_certification(consumer):
    """What the auditor is about to read is taken now, by digest, so that a refusal can say what
    it was read at and a later staging can tell an unchanged pair from one that moved."""
    staged_with_certification(consumer)
    [ask] = manifest_of(consumer / "ws-round")["certify"]
    [pin] = ask["proof_digests"]
    assert pin["file"] == PROOF
    import hashlib
    assert pin["digest"] == "sha256:" + hashlib.sha256(
        (consumer / "backend" / PROOF).read_bytes()).hexdigest()


def test_a_refused_certification_is_pinned_at_the_node_and_proof_digests_it_was_read_at(consumer):
    """A refusal written as `reading` plus a remainder could be any reading of any bytes; with
    `read_at` it is this reading of these bytes, and a staging that finds the same bytes can name
    this record rather than pay the reading again. The bytes are compared, never the answer."""
    staged_with_certification(consumer)
    manifest = manifest_of(consumer / "ws-round")
    save_certification(consumer, "round", NODE, PARTIAL_TESTABLE)
    done, record = folded(consumer)
    assert done.returncode == 0, done.stdout + done.stderr
    front = yaml.safe_load(record.read_text(encoding="utf-8").split("---\n")[1])
    assert front["contract_version"] == "siegard-reconcile/11"
    [entry] = [e for e in front["nodes"] if e["node"] == NODE]
    assert entry["read_at"] == {"node": manifest["node_digests"][NODE],
                                "proof": manifest["certify"][0]["proof_digests"]}
    assert run("--reconciliation", record).returncode == 0


def test_a_covered_certification_carries_no_read_at(consumer):
    """A certification that held is pinned by the trace at what the auditor cited; a second pin
    on the record would be a second home for the same digest."""
    staged_with_certification(consumer)
    save_certification(consumer, "round", NODE, COVERED)
    done, record = folded(consumer)
    assert done.returncode == 0, done.stdout + done.stderr
    [entry] = [e for e in yaml.safe_load(record.read_text(encoding="utf-8").split("---\n")[1])
               ["nodes"] if e["node"] == NODE]
    assert "read_at" not in entry and entry["decided_by"] == "test"


# ------------------------------------------------------------- --owed --plan


def test_owed_kept_to_a_plan_lists_only_the_nodes_its_tasks_implement(consumer):
    """A closure reads what its own plan leaves owed. The filter is the derived index's
    `implements` edges, never a reading of the tasks, and a node the plan never named is not
    its debt whatever its state."""
    staged_with_certification(consumer)
    save_certification(consumer, "round", NODE, PARTIAL_TESTABLE)
    done, record = folded(consumer)
    assert done.returncode == 0, done.stdout + done.stderr
    assert run("--bind-record", consumer / "backend", consumer / "specs", record).returncode == 0
    work = consumer / "work" / "checkout"
    work.mkdir(parents=True)
    (work / "plan.json").write_text(json.dumps({
        "contract_version": "siegard-plan/3",
        "nodes": [{"id": "task/checkout/record-order", "kind": "task", "epic": "checkout"}],
        "edges": [{"from": "task/checkout/record-order", "to": OTHER, "kind": "implements",
                   "at": "implements[0]"}]}), encoding="utf-8")
    everything = run("--owed", consumer / "backend")
    assert NODE in everything.stdout
    kept = run("--owed", consumer / "backend", "--plan", work)
    assert "0 of 1 node(s) owed a test are implemented by a task of checkout" in kept.stdout
    assert "would close it" not in kept.stdout
    (work / "plan.json").write_text(json.dumps({
        "contract_version": "siegard-plan/3",
        "nodes": [{"id": "task/checkout/record-order", "kind": "task", "epic": "checkout"}],
        "edges": [{"from": "task/checkout/record-order", "to": NODE, "kind": "implements",
                   "at": "implements[0]"}]}), encoding="utf-8")
    kept = run("--owed", consumer / "backend", "--plan", work)
    assert "1 of 1 node(s) owed a test are implemented by a task of checkout" in kept.stdout
    assert f"  {NODE} [" in kept.stdout
    missing = run("--owed", consumer / "backend", "--plan", consumer / "work" / "nowhere")
    assert missing.returncode == 2 and "plan.py is what writes it" in missing.stderr


# ---------------------------------------------------------------- --rewrite


REWRITE = {"pattern": r"(from\s*'\.{1,2}/[^']*?)(?<!\.js)'", "replacement": r"\1.js'",
           "steps": ["build"]}
PINNED = {FILE: "import { a } from './a';\nexport function place() {}\n",
          SECOND: "import { b } from '../b';\nexport function bill() {}\n"}
PROOF_TEXT = "import { place } from '../src/orders/place';\ntest('place', () => place());\n"


def git(consumer: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(consumer), "-c", "user.name=t", "-c", "user.email=t@t",
                    *args], check=True, capture_output=True)


def rewritten_by_hand(given: str) -> str:
    return PINNED[given].replace("';", ".js';")


@pytest.fixture
def carried(tmp_path: Path) -> Path:
    """A consumer whose bound files were committed at the text the trace pins and then changed
    by one mechanical rewrite alone: a `.js` suffix on every relative module specifier. NODE is
    bound to both files, OTHER to the first, and the registry declares the `build` step."""
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True, capture_output=True)
    spec_root = tmp_path / "specs"
    shutil.copytree(FIXTURE, spec_root)
    shutil.rmtree(spec_root / "projections", ignore_errors=True)
    target = tmp_path / "backend"
    (target / "src/orders").mkdir(parents=True)
    for given, text in PINNED.items():
        (target / given).write_text(text, encoding="utf-8")
    (tmp_path / "siegard.json").write_text(json.dumps(
        {"specification_root": "specs", "targets": {"backend": "backend"},
         "standard": {"backend": "standard.yaml"}}) + "\n", encoding="utf-8")
    (tmp_path / "standard.yaml").write_text(yaml.safe_dump({
        "contract_version": "siegard-standard/1", "standard": "backend", "summary": "a test's",
        "rules": [], "commands": [{"step": "build", "command": "npm run build",
                                   "timeout_seconds": 60},
                                  {"step": "test", "command": "npm test",
                                   "timeout_seconds": 60}]}), encoding="utf-8")
    assert run("--bind", target, spec_root, NODE, FILE, SECOND).returncode == 0
    assert run("--bind", target, spec_root, OTHER, FILE).returncode == 0
    git(tmp_path, "add", "-A")
    git(tmp_path, "commit", "-qm", "bound")
    for given in PINNED:
        (target / given).write_text(rewritten_by_hand(given), encoding="utf-8")
    git(tmp_path, "commit", "-qam", "rewrite specifiers")
    (tmp_path / "rewrite.yaml").write_text(yaml.safe_dump(REWRITE), encoding="utf-8")
    return tmp_path


def staged_rewrite(consumer: Path, slug: str = "round", *extra):
    workspace = consumer / f"ws-{slug}"
    done = run("--stage", consumer / "backend", consumer / "specs", slug, workspace, FILE, SECOND,
               "--rewrite", consumer / "rewrite.yaml", *extra)
    return done, workspace


def build_run(consumer: Path, slug: str = "round", outcome: str = "passed",
              name: str | None = None) -> Path:
    where = consumer / "siegard-reconcile" / f"{slug}.returns" / "run" / (name or slug)
    where.mkdir(parents=True, exist_ok=True)
    (where / "run.json").write_text(json.dumps({
        "contract_version": "siegard-run/2", "run": f"run/{name or slug}",
        "cwd": str((consumer / "backend").resolve()), "timeout_seconds": 60,
        "outcome": outcome, "failed_step": None if outcome == "passed" else "build",
        "steps": [{"name": "build", "command": "npm run build", "outcome": outcome,
                   "exit_code": 0 if outcome == "passed" else 1, "output": "build.log",
                   "started_at": "2026-10-20T10:00:00Z", "ended_at": "2026-10-20T10:00:01Z"}],
        "combined_output": "run.log"}), encoding="utf-8")
    return where


REWRITE_PREMISE = {"title": "Relative specifiers gain .js",
                   "summary": "A build migration rewrote every relative module specifier; the "
                              "human states no behavior changed.",
                   "said": "reconcile it, the behavior is right",
           "target": "backend",
                   "files": [{"path": FILE, "change": "specifiers rewritten; no behavior change"},
                             {"path": SECOND, "change": "specifiers rewritten; no behavior change"}]}


def fold_rewrite(consumer: Path, where: Path | None, slug: str = "round",
                 premise: dict | None = None):
    record = consumer / "siegard-reconcile" / f"{slug}.md"
    done = run("--fold", consumer / "backend", consumer / f"ws-{slug}",
               premised(consumer, premise or REWRITE_PREMISE), record,
               *(["--run", where] if where is not None else []))
    return done, record


def front_of(record: Path) -> dict:
    return yaml.safe_load(record.read_text(encoding="utf-8").split("---\n")[1])


def test_a_declared_rewrite_carries_the_pairs_it_reproduces_without_a_judge(carried):
    done, workspace = staged_rewrite(carried)
    assert done.returncode == 0, done.stdout + done.stderr
    manifest = manifest_of(workspace)
    assert manifest["files"] == {}, "a pair the rewrite reproduces is handed no judge"
    assert manifest["answered_by_rewrite"] == sorted([FILE, SECOND])
    assert {(e["node"], e["file"]) for e in manifest["rewritten"]} == \
        {(NODE, FILE), (OTHER, FILE), (NODE, SECOND)}
    assert all(len(e["pinned_at"]) == 40 for e in manifest["rewritten"])
    assert "the declared rewrite reproduces 3 pair(s) over 2 file(s)" in done.stdout
    assert "--step build=" in done.stdout

    folded_now, record = fold_rewrite(carried, build_run(carried))
    assert folded_now.returncode == 0, folded_now.stdout + folded_now.stderr
    front = front_of(record)
    assert front["contract_version"] == "siegard-reconcile/11"
    assert front["rewritten"]["pattern"] == REWRITE["pattern"]
    assert front["rewritten"]["steps"] == ["build"]
    assert front["rewritten"]["run"] == "run/round"
    by_node = {entry["node"]: entry for entry in front["nodes"]}
    assert by_node[NODE]["conforms"] is True and by_node[NODE]["encoded_at"] == sorted([FILE, SECOND])
    assert by_node[OTHER]["encoded_at"] == [FILE]
    assert "carried by the declared rewrite" in by_node[NODE]["how"]
    assert "No judge read" in by_node[NODE]["how"]
    assert "not a judgment's" in front["notes"]
    assert run("--reconciliation", record).returncode == 0
    bound = run("--bind-record", carried / "backend", carried / "specs", record,
                "--workspace", workspace)
    assert bound.returncode == 0, bound.stdout + bound.stderr
    assert run("--check", carried / "backend").returncode == 0
    assert "judged" not in binding_of(carried, NODE)["files"][0], \
        "a carried pair keeps the `judged` it held, and a hand bind held none"


def test_a_pair_the_rewrite_does_not_reproduce_is_judged_and_named(carried):
    target = carried / "backend"
    (target / SECOND).write_text(rewritten_by_hand(SECOND) + "export const cap = 1;\n",
                                 encoding="utf-8")
    done, workspace = staged_rewrite(carried)
    assert done.returncode == 0, done.stdout + done.stderr
    manifest = manifest_of(workspace)
    assert manifest["files"][SECOND]["nodes"] == [NODE]
    assert {(e["node"], e["file"]) for e in manifest["rewritten"]} == {(NODE, FILE), (OTHER, FILE)}
    assert f"{SECOND} — {NODE}: the rewrite of its pinned text is not its text as it stands" \
        in done.stdout
    save_return(carried, "round", SECOND, clean_return([NODE]))
    folded_now, record = fold_rewrite(carried, build_run(carried))
    assert folded_now.returncode == 0, folded_now.stdout + folded_now.stderr
    by_node = {entry["node"]: entry for entry in front_of(record)["nodes"]}
    assert by_node[NODE]["conforms"] is True
    assert by_node[NODE]["encoded_at"] == sorted([FILE, SECOND]), \
        "the carried pair sits among the holders the judge cleared"
    assert run("--reconciliation", record).returncode == 0


def test_a_rewrite_carries_no_pair_whose_node_moved_or_that_owes_a_finding(carried):
    node_file = carried / "specs" / f"{OTHER}.md"
    node_file.write_text(node_file.read_text(encoding="utf-8").replace(
        "## Description", "## Description\n\nA sentence the bind never saw.\n"), encoding="utf-8")
    record = carried / "siegard-reconcile" / "earlier.md"
    record.parent.mkdir(exist_ok=True)
    front = {"contract_version": "siegard-reconcile/3",
             "title": "Earlier round", "summary": "found against and never cleared.",
             "target": "backend",
             "files": [{"path": SECOND, "change": "judged earlier"}],
             "nodes": [{"node": NODE, "conforms": False,
                        "how": "the file states a cap no node holds",
                        "observed_at": [SECOND]}]}
    record.write_text(f"---\n{yaml.safe_dump(front, sort_keys=False)}---\n", encoding="utf-8")
    done, workspace = staged_rewrite(carried)
    assert done.returncode == 0, done.stdout + done.stderr
    manifest = manifest_of(workspace)
    assert {(e["node"], e["file"]) for e in manifest["rewritten"]} == {(NODE, FILE)}
    assert manifest["files"][FILE]["nodes"] == [OTHER]
    assert manifest["files"][SECOND]["nodes"] == [NODE]
    assert "its node's text moved since the bind" in done.stdout
    assert "an open finding stands against the pair" in done.stdout


def test_a_rewrite_whose_pinned_text_git_does_not_hold_carries_nothing(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True, capture_output=True)
    spec_root = tmp_path / "specs"
    shutil.copytree(FIXTURE, spec_root)
    shutil.rmtree(spec_root / "projections", ignore_errors=True)
    target = tmp_path / "backend"
    (target / "src/orders").mkdir(parents=True)
    (target / FILE).write_text(PINNED[FILE], encoding="utf-8")
    (tmp_path / "siegard.json").write_text(json.dumps(
        {"specification_root": "specs", "targets": {"backend": "backend"},
         "standard": {"backend": "standard.yaml"}}) + "\n", encoding="utf-8")
    (tmp_path / "standard.yaml").write_text(yaml.safe_dump({
        "contract_version": "siegard-standard/1", "standard": "backend", "summary": "a test's",
        "rules": [], "commands": [{"step": "build", "command": "npm run build",
                                   "timeout_seconds": 60}]}), encoding="utf-8")
    assert run("--bind", target, spec_root, NODE, FILE).returncode == 0
    (target / FILE).write_text(rewritten_by_hand(FILE), encoding="utf-8")
    (tmp_path / "rewrite.yaml").write_text(yaml.safe_dump(REWRITE), encoding="utf-8")
    done = run("--stage", target, spec_root, "round", tmp_path / "ws-round", FILE,
               "--rewrite", tmp_path / "rewrite.yaml")
    assert done.returncode == 0, done.stdout + done.stderr
    manifest = manifest_of(tmp_path / "ws-round")
    assert manifest["rewritten"] == [] and manifest["files"][FILE]["nodes"] == [NODE]
    assert "git holds no text of it at the digest the binding pinned" in done.stdout
    assert "it reproduces no pair of this set" in done.stdout


def test_a_red_step_carries_no_rewritten_pair(carried):
    staged_rewrite(carried)
    done, record = fold_rewrite(carried, build_run(carried, outcome="failed"))
    assert done.returncode == 1
    assert "the declared rewrite's step(s) `build` did not pass" in done.stdout
    assert "without the rewrite, which hands each pair a judge" in done.stdout
    assert not record.exists()
    missing, _ = fold_rewrite(carried, None)
    assert missing.returncode == 1
    assert "3 pair(s) are carried by a declared rewrite a run answers and none was given" \
        in missing.stdout
    passed, record = fold_rewrite(carried, build_run(carried, name="round-again"))
    assert passed.returncode == 0, passed.stdout + passed.stderr
    assert front_of(record)["rewritten"]["run"] == "run/round-again"


def test_the_bind_refuses_a_rewritten_pair_the_file_no_longer_reproduces(carried):
    staged_rewrite(carried)
    done, record = fold_rewrite(carried, build_run(carried))
    assert done.returncode == 0, done.stdout + done.stderr
    trace_before = (carried / "siegard-trace.json").read_text(encoding="utf-8")
    (carried / "backend" / SECOND).write_text(rewritten_by_hand(SECOND) + "// edited\n",
                                               encoding="utf-8")
    bound = run("--bind-record", carried / "backend", carried / "specs", record)
    assert bound.returncode == 1
    assert f"rewritten pair {NODE} over {SECOND}: the declared rewrite of the text at" \
        in bound.stdout
    assert (carried / "siegard-trace.json").read_text(encoding="utf-8") == trace_before


def test_a_rewritten_proof_keeps_its_certification_live(carried):
    target = carried / "backend"
    (target / "tests").mkdir()
    (target / PROOF).write_text(PROOF_TEXT, encoding="utf-8")
    git(carried, "add", "-A")
    git(carried, "commit", "-qm", "the proof, before the rewrite")
    declared = json.loads((carried / "siegard-trace.json").read_text(encoding="utf-8"))
    for entry in declared["bindings"]:
        if entry["node"] == NODE:
            entry.update({"decided_by": "test", "step": "test",
                          "proof": [{"path": f"backend/{PROOF}",
                                     "digest": file_digest(carried, PROOF)}]})
    (carried / "siegard-trace.json").write_text(json.dumps(declared, indent=2) + "\n",
                                                encoding="utf-8")
    (target / PROOF).write_text(PROOF_TEXT.replace("place';", "place.js';"), encoding="utf-8")
    git(carried, "commit", "-qam", "the proof's specifiers rewritten")
    assert "1 proof over 1 binding(s): decided by a test whose text changed" in run("--check", target).stdout
    done, workspace = staged_rewrite(carried)
    assert done.returncode == 0, done.stdout + done.stderr
    assert manifest_of(workspace)["rewritten_proofs"][0]["file"] == PROOF
    assert "1 certified test(s) of theirs are reproduced too" in done.stdout
    folded_now, record = fold_rewrite(carried, build_run(carried))
    assert folded_now.returncode == 0, folded_now.stdout + folded_now.stderr
    assert front_of(record)["rewritten"]["proofs"][0]["node"] == NODE
    bound = run("--bind-record", carried / "backend", carried / "specs", record,
                "--workspace", workspace)
    assert bound.returncode == 0, bound.stdout + bound.stderr
    assert f"{NODE} stays decided by step `test`" in bound.stdout
    binding = binding_of(carried, NODE)
    assert binding["decided_by"] == "test"
    assert binding["proof"][0]["digest"] == file_digest(carried, PROOF)
    assert run("--check", target).returncode == 0


def test_a_rewritten_pair_is_neither_a_clearance_nor_a_finding_in_the_corpus(carried):
    staged_rewrite(carried)
    done, record = fold_rewrite(carried, build_run(carried))
    assert done.returncode == 0, done.stdout + done.stderr
    found, cleared, unreadable = trace.judged(carried)
    assert unreadable == []
    assert not any(record.name in names for names in found.values())
    assert not any(record.name in names for names in cleared.values()), \
        "a carried pair was read by no judge, and a clearance would close a later finding"


def test_a_rewrite_names_registry_steps_and_rides_no_other_staging(carried):
    (carried / "rewrite.yaml").write_text(yaml.safe_dump({**REWRITE, "steps": ["lint"]}),
                                          encoding="utf-8")
    done, _ = staged_rewrite(carried)
    assert done.returncode == 2 and "the registry declares no step `lint`" in done.stderr
    (carried / "rewrite.yaml").write_text(yaml.safe_dump({**REWRITE, "steps": []}),
                                          encoding="utf-8")
    done, _ = staged_rewrite(carried, "round-2")
    assert done.returncode == 2 and "`steps` names one or more registry steps" in done.stderr
    (carried / "rewrite.yaml").write_text(yaml.safe_dump(REWRITE), encoding="utf-8")
    for mode in ("--audit", "--review"):
        done, _ = staged_rewrite(carried, f"round{mode}", mode)
        assert done.returncode == 2 and "--rewrite is a mode of --stage over drift" in done.stderr


def test_an_adoption_a_delivery_names_binds_its_candidate_beside_a_file_s_own_nodes(adopting):
    """«A delivery that finds its task already met by source names the adoption itself» (SPEC-005
    R3): files a delivery wrote, bound to other nodes, and a task node bound to none of them. The
    partymgmt shape of 2026-11-08: an ordinary reconciliation read the unbound rules as candidates
    only and bound neither. The adoption reads the candidate beside each file's own nodes, binds
    it where the judgment holds it, and leaves an intact binding already there unjudged and as it
    was."""
    adopt_staged(adopting)
    _, first = adopted_record(adopting, {
        FILE: read_as({NODE: "line 1", OTHER: "nowhere", RULE: "nowhere"}),
        SECOND: read_as({NODE: "nowhere", OTHER: "nowhere", RULE: "nowhere"}),
        THIRD: read_as({NODE: "nowhere", OTHER: "nowhere", RULE: "nowhere"}),
    })
    assert run("--bind-record", adopting / "backend", adopting / "specs", first).returncode == 0
    staged, workspace = adopt_staged(adopting, slug="epic-task-stands", files=[FILE, SECOND],
                                     nodes=[RULE])
    assert staged.returncode == 0, staged.stdout + staged.stderr
    manifest = manifest_of(workspace)
    assert manifest["files"][FILE]["also"] == [RULE]
    save_return(adopting, "epic-task-stands", FILE, read_as({RULE: "line 1"}))
    save_return(adopting, "epic-task-stands", SECOND, read_as({RULE: "nowhere"}))
    premise = {**ADOPT_PREMISE, "title": "Bind the task's rule where its delivery found it",
               "said": "deliver the scope end to end",
               "files": [{"path": given, "change": "unchanged; read for the task's candidate"}
                         for given in (FILE, SECOND)]}
    done, record = folded(adopting, "epic-task-stands", premise)
    assert done.returncode == 0, done.stdout + done.stderr
    front = yaml.safe_load(record.read_text(encoding="utf-8").split("---")[1])
    by_node = {entry["node"]: entry for entry in front["nodes"]}
    assert by_node[RULE]["conforms"] and by_node[RULE]["encoded_at"] == [FILE]
    bound = run("--bind-record", adopting / "backend", adopting / "specs", record)
    assert bound.returncode == 0, bound.stdout + bound.stderr
    trace_file = json.loads((adopting / "siegard-trace.json").read_text(encoding="utf-8"))
    held = {e["node"]: sorted(f["path"] for f in e["files"]) for e in trace_file["bindings"]}
    assert held[RULE] == [f"backend/{FILE}"]
    assert held[NODE] == [f"backend/{FILE}"]


def test_a_certification_refused_for_a_file_set_names_the_files_the_trace_binds_the_node_to(
        consumer):
    """Read on 2026-11-09 over the sales consumers: this refusal met 13 stagings in 9 sessions,
    and each session found the bound file again by hand or asked the person which to name. The
    trace already knows it, so the refusal says it: OTHER is bound to FILE alone."""
    registry_deciding(consumer)
    proof_at(consumer)
    ask = certifying(consumer, {"node": OTHER, "proof": [PROOF], "step": "lint"})
    done = run("--stage", consumer / "backend", consumer / "specs", "named", consumer / "ws-n",
               SECOND, "--certify", ask)
    assert done.returncode == 2, done.stdout + done.stderr
    assert (f"{OTHER} is bound to none of the named files; a certification rides the reading of "
            f"a file that encodes the node, so name one the trace binds it to; the trace binds "
            f"it to {FILE}") in done.stderr


# ------------------------------------- a release on two blind readings (SPEC-005 R10)


def read_nowhere_in_second(consumer: Path) -> Path:
    """NODE held in FILE and read `nowhere` in SECOND, folded: the shape the partymgmt and
    productcatalog traces held 1,194 times on 2026-11-09 — a binding the code no longer backs,
    while the node stays bound to a file that does."""
    with (consumer / "backend" / SECOND).open("a", encoding="utf-8") as drifted:
        drifted.write("// drift too\n")
    staged(consumer)
    save_return(consumer, "round", FILE, clean_return([NODE, OTHER]))
    save_return(consumer, "round", SECOND, {"read": [{
        "node": NODE, "held_at": "nowhere. The file bills; it opens no case",
        "evidence": "export function bill() {}"}]})
    done, record = folded(consumer)
    assert done.returncode == 0, done.stdout + done.stderr
    return record


def second_reading(consumer: Path, given: str, front: dict) -> Path:
    path = (consumer / "siegard-reconcile" / "round.returns"
            / ("release__" + given.replace("/", "__") + ".yaml"))
    path.write_text(yaml.safe_dump(front, sort_keys=False), encoding="utf-8")
    return path


def test_a_pair_read_nowhere_twice_is_released_by_the_bind_and_its_holder_kept(consumer):
    """«the file that stopped holding it is released by the bind where a second judgment, blind
    to the first, also reads the fact nowhere in it and the node stays bound to a file whose
    binding is current» (SPEC-005 R10). Validated on 2026-11-09: two blind judges over 30 such
    pairs confirmed 28, split on 2, and read the fact held in none."""
    record = read_nowhere_in_second(consumer)
    staging = run("--stage-release", consumer / "backend", consumer / "specs", record,
                  consumer / "ws-release")
    assert staging.returncode == 0, staging.stdout + staging.stderr
    assert "staged a second reading of 1 pair(s) over 1 file(s)" in staging.stdout
    manifest = json.loads((consumer / "ws-release" / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["release"] is True and manifest["files"][SECOND]["also"] == [NODE]
    pack = Path(manifest["files"][SECOND]["pack"]).read_text(encoding="utf-8")
    assert f"=== {NODE} (beside)" in pack and "read `nowhere`" not in pack.split("===")[1], \
        "the second judge is told nothing of the first reading"
    second_reading(consumer, SECOND, {"read": [], "nowhere": [NODE]})
    bound = run("--bind-record", consumer / "backend", consumer / "specs", record)
    assert bound.returncode == 0, bound.stdout + bound.stderr
    files = {f["path"] for f in binding_of(consumer, NODE)["files"]}
    assert files == {f"backend/{FILE}"}, "the pair read nowhere twice is gone, the holder bound"
    assert f"{NODE}: backend/{SECOND} (second reading: release__" in bound.stdout
    assert "a release is owed, and it is a person's decision" not in bound.stdout


@pytest.mark.parametrize("answer", [
    {"read": [{"node": NODE, "held_at": "the case opens at line 2",
               "evidence": "export function bill() {}"}]},
    {"read": [{"node": NODE, "held_at": "part of it: the refusal branch",
               "evidence": "export function bill() {}"}]},
])
def test_a_second_reading_that_finds_the_fact_leaves_the_release_to_the_person(consumer, answer):
    """«where the second judgment reads it held in whole or in part ... the release is a person's
    to decide» (SPEC-005 R10)."""
    record = read_nowhere_in_second(consumer)
    second_reading(consumer, SECOND, answer)
    bound = run("--bind-record", consumer / "backend", consumer / "specs", record)
    assert bound.returncode == 0, bound.stdout + bound.stderr
    assert f"backend/{SECOND}" in {f["path"] for f in binding_of(consumer, NODE)["files"]}
    assert "a release is owed, and it is a person's decision" in bound.stdout


def test_no_second_reading_leaves_the_release_to_the_person(consumer):
    record = read_nowhere_in_second(consumer)
    bound = run("--bind-record", consumer / "backend", consumer / "specs", record)
    assert bound.returncode == 0, bound.stdout + bound.stderr
    assert f"backend/{SECOND}" in {f["path"] for f in binding_of(consumer, NODE)["files"]}
    assert "a release is owed, and it is a person's decision" in bound.stdout


def test_a_node_no_current_file_holds_is_never_released_by_the_bind(consumer):
    """«or no other file bound to the node is current, the release is a person's to decide»
    (SPEC-005 R10): read nowhere on every file of the set, the node keeps no holder, so neither
    the staging nor the bind releases anything, whatever the second reading says."""
    with (consumer / "backend" / SECOND).open("a", encoding="utf-8") as drifted:
        drifted.write("// drift too\n")
    staged(consumer)
    save_return(consumer, "round", FILE, {"read": [
        {"node": NODE, "held_at": "nowhere. The file places; it opens no case",
         "evidence": "export function place() {}"},
        {"node": OTHER, "held_at": "the declaration, line 1",
         "evidence": "export function place() {}"}]})
    save_return(consumer, "round", SECOND, {"read": [{
        "node": NODE, "held_at": "nowhere. The file bills; it opens no case",
        "evidence": "export function bill() {}"}]})
    _, record = folded(consumer)
    staging = run("--stage-release", consumer / "backend", consumer / "specs", record,
                  consumer / "ws-release")
    assert staging.returncode == 0, staging.stdout + staging.stderr
    assert "staged a second reading of 0 pair(s)" in staging.stdout
    assert "no other file bound to the node is current" in staging.stdout
    second_reading(consumer, SECOND, {"read": [], "nowhere": [NODE]})
    second_reading(consumer, FILE, {"read": [], "nowhere": [NODE]})
    bound = run("--bind-record", consumer / "backend", consumer / "specs", record)
    assert bound.returncode == 0, bound.stdout + bound.stderr
    assert {f["path"] for f in binding_of(consumer, NODE)["files"]} == {
        f"backend/{FILE}", f"backend/{SECOND}"}


def test_a_second_reading_is_saved_beside_the_record_and_a_later_fold_reads_past_it(consumer):
    """`--save-return` into a release staging names the return `release__<file>`, the one name
    the bind reads, and a fold of the same slug run again does not take it for a stray."""
    record = read_nowhere_in_second(consumer)
    run("--stage-release", consumer / "backend", consumer / "specs", record,
        consumer / "ws-release")
    transcript = consumer / "t.jsonl"
    reply = yaml.safe_dump({"read": [], "nowhere": [NODE]}, sort_keys=False)
    transcript.write_text(json.dumps({"type": "assistant", "message": {"content": [
        {"type": "text", "text": reply}]}}) + "\n", encoding="utf-8")
    saved = run("--save-return", consumer / "backend", consumer / "ws-release", SECOND, transcript)
    assert saved.returncode == 0, saved.stdout + saved.stderr
    assert (consumer / "siegard-reconcile" / "round.returns"
            / ("release__" + SECOND.replace("/", "__") + ".yaml")).is_file()
    again = run("--fold", consumer / "backend", consumer / "ws-round", premised(consumer, None),
                consumer / "siegard-reconcile" / "round-again.md")
    assert "which no staged file explains" not in again.stdout
