#!/usr/bin/env python3
"""Derive the plan graph from the markdown plan nodes, and refuse what breaks it.

The path is the identity. `inventory/<slug>.md` and `epic/<slug>.md` are two-part nodes;
`task/<epic>/<slug>.md` sits under the epic its path names. No node carries an id, a type or an
epic field, so none of the three can disagree with where the file sits — the kind this script
validates against is read from the path.

**The schema decides one file; this script decides what needs two — and what needs the
specification.** Per-node validation is `schemas/plan-node.json` applied as written. On top run
the checks no per-file schema can express: a task's epic exists, dependencies resolve and close
no cycle, every node a task implements or an epic covers exists in the specification, an epic's
covered nodes are each implemented by a task under it or declared uncovered (never neither, never
both), a task's `## Notes` naming a specification node outside its epic's covers carries the
caller's decision line beside it (never silence), and no task persists an `UNSTATED, from the
specification —` entry — that class is transient: the fact is decided into the specification and
disclosed in its decision log during planning, so a task still carrying one is a plan that
skipped the route. `intake/` under the work root holds the material the planning read: kept for
`sources` to point at, never validated.

**The specification is read through spec.py's own pipeline, and each node a task implements is
anchored where the derivation read it.** Every `implements` edge of a live plan's plan.json
carries the digest of that specification node as it stood when the plan was derived — the text
the binder cut the task against. The specification moves while a plan is live: a fact decided
during planning and a corrective increment each write into it. `--check` reports a task whose
implemented node no longer computes to its anchor as MOVED, and deliver.py reads the same anchors
through `anchors` and refuses a record over that task, so no delivery answers a node as the binder
never read it. The anchor guards delivery, not derivation: a derivation writes the digests as the
specification stands, so a MOVED task goes through the binder again before the next derivation,
and a derivation run to clear the report is the report suppressed. A specification that does not
hold together is a refusal to run: fix it with spec.py first.

**A `closure.md` at the work root marks the plan closed.** A closed plan is history: every
structural check still runs — corrupted history is refused — but the specification is never
touched, because history must stay checkable after it moves on, breaks, or disappears. Each
task's `implements` stands as the historical record of which nodes the work addressed. The marker
itself is prose for the reviewer, kept like `intake/` and never validated as a node; the
specification root becomes optional, and when given it is ignored. A closed plan's derivation
writes no anchor, and `--check` compares a closed index with its anchors set aside — the closure's
own re-derivation is the seal, and a closed plan never reports MOVED.

**plan.json is derived, never edited.** It is refused entirely while the plan has problems: an
index over a broken plan reports a shape nobody decided. `--check` compares and never repairs.

**`--unplanned` reads across initiatives, which is the one question no other form can ask.**
Every other form here opens one initiative, and closure is total inside it: an epic's covered
nodes are each implemented by a task or declared uncovered. What that leaves unanswered is the
node no initiative ever covered — never planned rather than planned and left — and the answer
lives above any single plan, in the directory the initiatives sit in. So this form alone takes
that parent rather than one initiative, reads every directory under it, closed ones included,
and reports the specification's nodes that appear in no `implements`, no `covers` and no
`uncovered` anywhere.

An initiative `/siegard-archive` removed from the tree is read too, from git, at the commit before
its removal: history survives only there, by that skill's own statement, and a plan that named a
node before it was archived planned that node. Read from disk alone, this form would report every
node such a plan covered as one nothing ever planned — and on a project that archives, that is
most of what it would say. Where git does not hold the tree, or holds no such removal, the report
says so in one line rather than listing a count that is a ceiling as though it were the answer.

It is a query and never a check: it exits 0 over whatever it finds. A node no plan has named is
an ordinary state of a specification that describes more than the work has reached — a Domain
Model element the work has not needed yet is not a defect, and a form that refused over one
would report a floor as a finding, every run, until somebody switched it off. The listing is by
class for the same reason: what a reader acts on is a rule or a contract nothing has planned,
and seeing those separately from elements is what makes them visible. Nothing here is a
threshold, a ratio or a score.

Declared dependencies: PyYAML, jsonschema.

Usage:  plan.py <work-root> [<specification-root>]
                                                        validate everything, then write plan.json
        plan.py --check <work-root> [<specification-root>]
                                                        validate and compare; write nothing
        plan.py --node <file> <work-root>
                                                        validate one file (cross-node checks and
                                                        specification checks do not run, so the
                                                        specification root is refused)
        plan.py --standard <file> --against DIR <work-root> [<specification-root>]
                                                        also reconcile what the project's own
                                                        standard presupposes against DIR and the
                                                        tasks' `produces`; the two flags travel
                                                        together
        The specification root is required while the plan is live, and ignored once closure.md
        marks it closed.
        plan.py --notes <work-root>
                                                        a query, never a check: every classified
                                                        note standing in the plan — one line per
                                                        task with its BLOCKING and UNDERDETERMINED
                                                        counts, one per epic with its `uncovered`
                                                        count, and the totals — live or closed,
                                                        no specification root, exit 0 always
        plan.py --unplanned <work-root-parent> <specification-root>
                                                        a query, never a check: which nodes of the
                                                        specification no initiative under that
                                                        directory has ever named — live, closed,
                                                        or archived out of the tree and read back
                                                        from git — listed by class, exit 0 always
        plan.py --contract <branch> [--fields a,b | --without a,b]
                                                        print one self-contained slice of
                                                        plan-node.json — a `$defs` entry, or every
                                                        property one `kind` value admits — with
                                                        every `$ref` inlined; stands alone, needs
                                                        no root. What a subagent is handed in
                                                        place of the whole file. `--fields` keeps
                                                        only the named properties and `--without`
                                                        drops them, so a judge reads the fields it
                                                        writes and not the branch around them; a
                                                        name the branch does not declare is
                                                        refused, never dropped in silence
        plan.py --help
                                                        print this text and stop
Exit:   0 sound (and, with --check, current)
        1 problems, or --check and plan.json is stale
        2 cannot run (including a specification that does not hold together)
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

CANNOT_RUN = 2

try:
    import yaml
    from jsonschema import Draft202012Validator
except ImportError:  # pragma: no cover - exercised by the environment, not the suite
    print("cannot run: PyYAML and jsonschema are required (pip install pyyaml jsonschema)",
          file=sys.stderr)
    raise SystemExit(CANNOT_RUN)

import project
import spec

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
PLAN_CONTRACT = PLUGIN_ROOT / "schemas" / "plan-node.json"
PLAN_GRAPH_CONTRACT = PLUGIN_ROOT / "schemas" / "plan.json"
PLAN_FILE = "plan.json"
CLOSURE_FILE = "closure.md"

KINDS = ("inventory", "epic", "task")
HEADINGS = ["## What it is", "## Notes"]
DECISION_OPENING = "Decision, beyond the covers — "
BLOCKING_OPENING = "BLOCKING, from the specification —"
UNDERDETERMINED_OPENING = "UNDERDETERMINED, from the specification —"
UNSTATED_OPENING = "UNSTATED, from the specification —"

SLUG = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def id_of(relative: Path) -> str | None:
    """The identifier this path computes to, or None where it computes to nothing."""
    if relative.suffix != ".md":
        return None
    parts = relative.with_suffix("").parts
    if len(parts) == 2 and parts[0] in ("inventory", "epic"):
        pass
    elif len(parts) == 3 and parts[0] == "task":
        pass
    else:
        return None
    if not all(SLUG.fullmatch(p) for p in parts[1:]):
        return None
    return "/".join(parts)


def contract() -> Draft202012Validator:
    """The plan-node validator. The per-kind field table the contract carries needs no second
    reading here: `propertyNames` fires through the validator itself."""
    if not PLAN_CONTRACT.is_file():
        raise FileNotFoundError(f"{PLAN_CONTRACT} is missing; nothing can be validated without it")
    return Draft202012Validator(json.loads(PLAN_CONTRACT.read_text(encoding="utf-8")))


def resolve_refs(node: object, schema: dict, seen: frozenset[str] = frozenset()) -> object:
    """spec.py's, which is the one home of the rule — see its docstring. Delegated rather than
    copied: two copies of one rule drift apart the first time one is corrected and the other is
    not, and the import graph reaches spec.py from this file and deliver.py alike."""
    return spec.resolve_refs(node, schema, seen)


def contract_branch(schema: dict, branch: str) -> dict | None:
    """spec.py's; see there."""
    return spec.contract_branch(schema, branch)


def contract_branches(schema: dict) -> list[str]:
    """spec.py's; see there."""
    return spec.contract_branches(schema)


def project_branch(sliced: dict, keep: set[str] | None, drop: set[str] | None) -> dict:
    """One branch narrowed to the fields a subagent actually writes.

    A judge is handed the contract so that what it returns is what the validator will apply, and
    every field beyond the ones it writes is text that cannot change a single decision it makes —
    the binder decides `implements` and reads a whole task branch to do it. Narrowing is a
    projection of the same schema, computed here rather than quoted by whoever spawns the
    subagent, so there is no second copy of the contract to drift.

    `required` is filtered with the properties: a required name the slice no longer carries would
    describe a shape this slice cannot satisfy. Each example is projected the same way. What
    projects to nothing is dropped rather than printed empty — an empty example teaches nothing,
    and an empty `required` reads as a branch that requires nothing, which is a different claim
    from a slice that carries none of what the branch requires.
    """
    names = set(sliced.get("properties", {}))
    wanted = (names & keep) if keep is not None else (names - (drop or set()))
    narrowed = dict(sliced)
    narrowed["properties"] = {name: value for name, value in sliced["properties"].items()
                              if name in wanted}
    if "required" in narrowed:
        required = [name for name in sliced["required"] if name in wanted]
        if required:
            narrowed["required"] = required
        else:
            narrowed.pop("required")
    examples = [{k: v for k, v in example.items() if k in wanted}
                for example in sliced.get("examples", []) if isinstance(example, dict)]
    examples = [example for example in examples if example]
    if examples:
        narrowed["examples"] = examples
    else:
        narrowed.pop("examples", None)
    return narrowed


def print_contract_branch(schema_path: Path, branch: str, keep: set[str] | None = None,
                          drop: set[str] | None = None) -> int:
    """`--contract`'s own body: read the schema, slice it, print the slice — or refuse, naming
    every branch that schema does answer for. `--fields` and `--without` narrow the slice to what
    one subagent writes, and a name the branch does not declare is refused rather than dropped
    in silence: a typo that quietly widened the slice would be the drift the narrowing exists to
    end."""
    if not schema_path.is_file():
        print(f"cannot run: {schema_path} is missing; nothing can be sliced without it",
              file=sys.stderr)
        return CANNOT_RUN
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    sliced = contract_branch(schema, branch)
    if sliced is None:
        available = ", ".join(contract_branches(schema))
        print(f"cannot run: {branch} is not a branch of {schema_path.name}; one of {available}",
              file=sys.stderr)
        return CANNOT_RUN
    if keep is not None or drop is not None:
        declared = set(sliced.get("properties", {}))
        named = keep if keep is not None else drop
        unknown = sorted(named - declared)
        if unknown:
            print(f"cannot run: {branch} declares no {', '.join(unknown)}; it declares "
                  f"{', '.join(sorted(declared))}", file=sys.stderr)
            return CANNOT_RUN
        sliced = project_branch(sliced, keep, drop)
    print(json.dumps(sliced, indent=2, ensure_ascii=False))
    return 0


# The shape guard has one home, in spec.py: a list field read defensively, so that a string
# where a list belongs reports once from the schema instead of once per character.
listed = spec.listed


def implements_of(front: dict) -> set[str]:
    """Just the specification node identities this task implements, read defensively."""
    return {ref for ref in listed(front, "implements") if isinstance(ref, str)}


def node_problems(front, kind: str, validator) -> list[str]:
    """Everything wrong with one plan node on its own: the schema, applied as written."""
    if not isinstance(front, dict):
        return [f"frontmatter is a {type(front).__name__}, not a mapping"]
    if any(not isinstance(key, str) for key in front):
        return ["frontmatter carries a non-string key"]

    if "kind" in front:
        return ["carries `kind`, which the validator supplies from the path; a node that stated "
                "its own kind could disagree with where it sits, and the path is the identity"]

    problems: list[str] = []
    data = {**front, "kind": kind}
    for error in validator.iter_errors(data):
        where = ".".join(str(part) for part in error.absolute_path) or "frontmatter"
        problems.append(f"{where}: {error.message}")
    return problems


def body_problems(body: str) -> list[str]:
    headings = spec.headings_of(body)
    if headings != HEADINGS:
        return [f"body headings are {headings if headings else 'absent'}; "
                f"every plan node carries exactly {HEADINGS}"]
    return []


def notes_of(body: str) -> str:
    """The text under `## Notes`, as composed. Absent — a shape body_problems already
    reported — it reads as empty."""
    lines = body.splitlines()
    for at, line in enumerate(lines):
        if line.rstrip() == "## Notes":
            return "\n".join(lines[at + 1:])
    return ""


def notes_opening(notes: str, opening: str) -> list[str]:
    """Every entry of one task's `## Notes` standing under one classified opening, verbatim.

    The opening is the whole of what marks a note's class. The plan writes each one literally so
    that something other than a reader can find it, and this is where those literals live — beside
    the decision opening a validator already knows, rather than in the prose of whichever prompt
    happens to mention them.

    Nothing here refuses a task that carries one. A blocking note's stop belongs to whoever is
    about to write source over it, and a second gate would only ever fire on a state that stop
    already refuses; an underdetermined note travels to whoever writes the tests, and refuses
    nothing anywhere. What reading them mechanically ends is the same for both: a set the skills
    describe in words — which tasks would stop, which entries the test-author is handed — was
    assembled by eye from files a script could read.
    """
    return [line for line in (raw.strip() for raw in notes.splitlines())
            if line.startswith(opening)]


def blocking_notes_of(notes: str) -> list[str]:
    """The standing `BLOCKING, from the specification —` entries: the ones only a person settles,
    and the one class that stops a delivery before it writes."""
    return notes_opening(notes, BLOCKING_OPENING)


def underdetermined_notes_of(notes: str) -> list[str]:
    """The standing `UNDERDETERMINED, from the specification —` entries: each names an
    implementation that satisfies every criterion as written and that the specification refuses,
    and excluding it is the test-author's work — so the set is handed over whole, by a reading
    rather than by eye."""
    return notes_opening(notes, UNDERDETERMINED_OPENING)


def unstated_notes_problems(nid: str, notes: str) -> list[str]:
    """A persisted `UNSTATED, from the specification —` entry is refused outright. The class is
    transient by contract: an unstated fact is settled during planning — decided into the
    specification and disclosed in its decision log, or reclassified — and a task file still
    carrying one is a plan that skipped the route, which would otherwise read exactly like one
    that ran it."""
    return [f"{nid}: ## Notes carries `{entry}`; the unstated class never persists — the fact "
            f"is decided into the specification and disclosed in its decision log during "
            f"planning, and the task is re-implemented against the extended base"
            for entry in notes_opening(notes, UNSTATED_OPENING)]


def named_in(line: str, spec_ids: set[str]) -> set[str]:
    """Every specification node one line of prose names by identifier. A name matches whole: an
    identifier inside a longer path or slug is that construct's name, never this one's."""
    return {ref for ref in spec_ids
            if re.search(rf"(?<![a-z0-9/-]){re.escape(ref)}(?![a-z0-9/-])", line)}


def beyond_covers_problems(nid: str, notes: str, covers: set[str],
                           spec_ids: set[str]) -> list[str]:
    """A task's `## Notes` naming a specification node outside its epic's covers carries the
    caller's decision beside it — a `Decision, beyond the covers — ` line naming that node.
    Growing the claim or moving the task erases the condition through the re-implementation;
    standing is the decision that persists; silence is what this check refuses."""
    named: set[str] = set()
    decided: set[str] = set()
    for raw in notes.splitlines():
        line = raw.strip()
        if not line:
            continue
        beyond = {ref for ref in named_in(line, spec_ids) if ref not in covers}
        (decided if line.startswith(DECISION_OPENING) else named).update(beyond)
    return [f"{nid}: ## Notes names {ref}, which the epic's covers do not claim, and no "
            f"`{DECISION_OPENING.rstrip()}` line names it; a claim beyond the covers never "
            f"travels alone — grow the claim and re-implement, move the task and re-implement, "
            f"or stand and record the decision beside the note"
            for ref in sorted(named - decided)]


def references(front: dict, kind: str) -> list[tuple[str, str, str]]:
    """Every reference this node declares: (target, edge kind, locator). `depends_on` stays
    inside the plan; `implements` and `covers` point at the specification. Declared, never
    inferred — and read defensively, because this also runs over nodes the schema has already
    reported."""
    refs: list[tuple[str, str, str]] = []

    def add(target, edge_kind: str, at: str) -> None:
        if isinstance(target, str) and target:
            refs.append((target, edge_kind, at))

    if kind == "task":
        for index, target in enumerate(listed(front, "depends_on")):
            add(target, "depends_on", f"depends_on[{index}]")
        for index, target in enumerate(listed(front, "implements")):
            add(target, "implements", f"implements[{index}]")
    if kind == "epic":
        for index, target in enumerate(listed(front, "covers")):
            add(target, "covers", f"covers[{index}]")
    return refs


def dependency_problems(nodes: dict[str, dict]) -> list[str]:
    """Dependencies resolve inside the plan and close no cycle — a loop has no startable task."""
    problems: list[str] = []
    edges: dict[str, list[str]] = {}
    for nid in sorted(nodes):
        if nodes[nid]["kind"] != "task":
            continue
        edges[nid] = []
        for index, target in enumerate(listed(nodes[nid]["front"], "depends_on")):
            if not isinstance(target, str):
                continue  # the schema already reported the shape
            if target == nid:
                problems.append(f"{nid}: depends_on[{index}] names itself")
            elif target not in nodes:
                problems.append(f"{nid}: depends_on[{index}] names {target}, "
                                f"which the plan does not hold")
            else:
                edges[nid].append(target)

    state: dict[str, int] = {}  # 1 visiting, 2 done
    def walk(nid: str, trail: list[str]) -> None:
        state[nid] = 1
        for target in edges.get(nid, []):
            if state.get(target) == 1:
                cycle = trail[trail.index(target):] + [target]
                problems.append(f"{' -> '.join(cycle)}: depends_on closes a cycle; "
                                f"a dependency loop has no startable task")
            elif target not in state:
                walk(target, trail + [target])
        state[nid] = 2

    for nid in sorted(edges):
        if nid not in state:
            walk(nid, [nid])
    return problems


def epic_problems(nid: str, front: dict, nodes: dict[str, dict],
                  spec_ids: set[str] | None) -> list[str]:
    """One epic against its tasks, in both directions: every covered specification node is
    implemented by a task under the epic or declared uncovered — never neither, never both — and
    every node a task implements sits in the epic's covers, because a reference outside the
    claim is scope the plan does not declare."""
    problems: list[str] = []
    slug = nid.split("/")[1]
    covers = [t for t in listed(front, "covers") if isinstance(t, str)]

    implemented_below: set[str] = set()
    for tid in sorted(nodes):
        if nodes[tid]["kind"] != "task" or nodes[tid]["epic"] != slug:
            continue
        for index, target in enumerate(listed(nodes[tid]["front"], "implements")):
            if not isinstance(target, str):
                continue  # the schema already reported the shape
            implemented_below.add(target)
            if target not in covers:
                problems.append(f"{tid}: implements[{index}] names {target}, which {nid} does "
                                f"not cover; a reference outside the epic's claim is scope the "
                                f"plan does not declare — grow `covers`, or move the task")

    declared_uncovered: set[str] = set()
    for index, entry in enumerate(listed(front, "uncovered")):
        if not isinstance(entry, dict) or not isinstance(entry.get("node"), str):
            continue  # the schema already reported the shape
        node_ref = entry["node"]
        if node_ref in declared_uncovered:
            # Every sibling reference array carries `uniqueItems`; this one cannot, because its
            # entries are objects and two `why`s make two distinct objects over one node.
            problems.append(f"{nid}: uncovered[{index}].node names {node_ref}, which an earlier "
                            f"entry already declares; one node is left uncovered for one reason")
        declared_uncovered.add(node_ref)
        if spec_ids is not None and node_ref not in spec_ids:
            problems.append(f"{nid}: uncovered[{index}].node names {node_ref}, "
                            f"which the specification does not hold")
        if node_ref not in covers:
            problems.append(f"{nid}: uncovered[{index}].node names {node_ref}, which `covers` "
                            f"does not claim; uncovered declares the deliberate remainder "
                            f"of covers")
        elif node_ref in implemented_below:
            problems.append(f"{nid}: uncovered[{index}].node names {node_ref}, which a task "
                            f"under this epic implements; the declaration contradicts the plan")

    for node_ref in covers:
        if node_ref not in implemented_below and node_ref not in declared_uncovered:
            problems.append(f"{nid}: covers names {node_ref}, which no task under it implements "
                            f"and uncovered does not declare; a covered node reaches a task or "
                            f"a stated why, never neither — implement it in a task under this "
                            f"epic, or declare it in `uncovered` with a why")
    return problems


def substrate_problems(nodes: dict[str, dict], named: str, tree: Path) -> list[str]:
    """Every artifact the project's own standard presupposes, held against this plan and the tree
    it plans over. A rule of a standard is a condition over a file that exists and can never ask
    for one, so an artifact a registry needs and a tree does not hold is work no rule can demand
    and no epic covers — the specification holds no node for a manifest, and it should not. What
    makes it the plan's business anyway is what happens downstream: a delivery refuses to write
    source over the absence, so a plan that leaves it unplanned is a plan whose every task stops
    on a condition only the plan can end.

    The reconciliation runs both ways. It might seem that a task may produce an artifact no
    standard presupposes — creating a file is ordinary work, and refusing it would make the plan
    relitigate what a registry never asked about. That reading mistakes what the field does.
    `produces` is not a description of output: it is the declaration that buys three exemptions, and a plan that hands them to
    ordinary work has disarmed them without deciding to. `deliver.py --outstanding` treats the
    declaring task as substrate and offers it ahead of every task that is not; `/implement-task`
    reads the same field as a yes-or-no and drops the check that the tree holds what the registry
    presupposes; and a record whose files no rule reaches owes the install alone rather than the
    build and the suite. The schema says `Ordinary work declares none`, and prose is worth little
    against a field whose misuse nothing refuses.

    So the check is here rather than sharper wording somewhere: what a registry presupposes and
    what a task declares are both data this function already holds, and their disagreement is
    decidable. It refuses nothing a genuine substrate task does — substrate is exactly what a
    registry presupposes, so the two sets coincide by construction — and it costs a plan nothing
    it was not already paying, running only where `--standard --against` runs and never over a plan
    already closed.

    `deliver` is imported here rather than at the top because it imports this module. How a
    standard is read has one home, and reaching it from inside the function is what lets both
    scripts use that home without a cycle at import time.
    """
    import deliver
    data, found = deliver.load_standard(Path(named), deliver.standard_contract())
    if data is None:
        return [f"{named}: {problem}" for problem in found] + [
            f"the plan is not reconciled against {named}: a registry that does not hold together "
            f"presupposes nothing anybody can check"]

    produced = {path for node in nodes.values() if node["kind"] == "task"
                for path in listed(node["front"], "produces") if isinstance(path, str)}
    presupposed = {entry["path"] for entry in listed(data, "presupposes")
                   if isinstance(entry, dict) and isinstance(entry.get("path"), str)}
    problems: list[str] = []
    for tid in sorted(nodes):
        if nodes[tid]["kind"] != "task":
            continue
        for path in listed(nodes[tid]["front"], "produces"):
            if not isinstance(path, str) or path in presupposed:
                continue
            problems.append(
                f"{tid}: produces {path}, which {named} presupposes nowhere. `produces` names the "
                f"substrate a registry needs and no rule can ask for, and declaring it takes three "
                f"exemptions this task has no use for: deliver.py --outstanding offers it ahead of "
                f"every task that is not building substrate, /implement-task drops the check that "
                f"the tree holds what the registry presupposes, and a record whose files no rule "
                f"reaches owes the install alone instead of the build and the suite. Ordinary work "
                f"declares none — drop {path} from `produces`, or name it in {named}'s "
                f"`presupposes` if that is what it really is")
    for entry in listed(data, "presupposes"):
        if not isinstance(entry, dict) or not isinstance(entry.get("path"), str):
            continue  # the registry's own contract already reported the shape
        where = entry["path"]
        if (tree / where).exists() or where in produced:
            continue
        rules = ", ".join(r for r in listed(entry, "rules") if isinstance(r, str))
        problems.append(
            f"{named} presupposes {where}, which {tree} does not hold and no task produces; "
            f"{rules} cannot be applied to anything this plan delivers, and /implement-task "
            f"refuses to write source while it is absent — so every task here stops until one of "
            f"them declares {where} in `produces`")
    return problems


def cross_problems(nodes: dict[str, dict], spec_nodes: dict[str, dict] | None) -> list[str]:
    """The rules that need to see more than one node at once — or the specification. With
    spec_nodes=None the plan is closed: every internal rule still runs, and every rule that would
    open today's specification is skipped, because a closed plan answers to the specification it
    read, not to today's."""
    problems: list[str] = []
    spec_ids = None if spec_nodes is None else set(spec_nodes)
    for nid in sorted(nodes):
        node, front = nodes[nid], nodes[nid]["front"]
        if node["kind"] == "task" and f"epic/{node['epic']}" not in nodes:
            problems.append(f"{nid}: sits under epic `{node['epic']}`, and "
                            f"epic/{node['epic']} does not exist; the path names an epic "
                            f"the plan does not hold")
        for target, edge_kind, at in references(front, node["kind"]):
            if (edge_kind in ("implements", "covers") and spec_ids is not None
                    and target not in spec_ids):
                problems.append(f"{nid}: {at} names {target}, "
                                f"which the specification does not hold")
        if node["kind"] == "task":
            problems.extend(unstated_notes_problems(nid, node.get("notes", "")))
            epic_node = nodes.get(f"epic/{node['epic']}")
            if spec_ids is not None and epic_node is not None:
                covers = {t for t in listed(epic_node["front"], "covers")
                          if isinstance(t, str)}
                problems.extend(beyond_covers_problems(
                    nid, node.get("notes", ""), covers, spec_ids))
        if node["kind"] == "epic":
            problems.extend(epic_problems(nid, front, nodes, spec_ids))
    problems.extend(dependency_problems(nodes))
    return problems


def collect(root: Path, validator) -> tuple[dict[str, dict], list[str]]:
    """Every node in the plan, and everything wrong with the files as files."""
    nodes: dict[str, dict] = {}
    problems: list[str] = []
    for path in sorted(root.rglob("*.md")):
        relative = path.relative_to(root)
        if relative.parts[0] == "intake":
            continue  # the material the planning read: kept for sources, never validated
        if relative.parts == (CLOSURE_FILE,):
            continue  # the closure marker: it says the plan is closed, and is never a node
        nid = id_of(relative)
        if nid is None:
            problems.append(f"{relative.as_posix()}: not inventory/<slug>.md, epic/<slug>.md "
                            f"or task/<epic>/<slug>.md; the path is the identity and this one "
                            f"computes to none")
            continue
        front, body, unreadable = spec.parse_node(path)
        if front is None:
            problems.append(f"{nid}: {unreadable}")
            continue
        kind = relative.parts[0]
        epic = relative.with_suffix("").parts[1] if kind == "task" else None
        problems += [f"{nid}: {p}" for p in node_problems(front, kind, validator)]
        problems += [f"{nid}: {p}" for p in body_problems(body)]
        if isinstance(front, dict):
            nodes[nid] = {"front": front, "kind": kind, "epic": epic}
            if kind == "task":
                nodes[nid]["notes"] = notes_of(body)
    return nodes, problems


def print_notes(root: Path, validator) -> int:
    """Every classified note standing in the plan, as counts a reader opens by node — the
    readers are the same ones every other caller uses, so what prints here is what the validator
    would classify. A query over a live or a closed plan alike: a closure says the work is over,
    and these are what it leaves standing."""
    nodes, _ = collect(root, validator)
    totals = {"blocking": 0, "underdetermined": 0, "uncovered": 0}
    for nid in sorted(nodes):
        node = nodes[nid]
        if node["kind"] == "task":
            blocking = len(blocking_notes_of(node.get("notes", "")))
            under = len(underdetermined_notes_of(node.get("notes", "")))
            if blocking or under:
                print(f"{nid}: blocking {blocking}, underdetermined {under}")
            totals["blocking"] += blocking
            totals["underdetermined"] += under
        elif node["kind"] == "epic":
            uncovered = len([e for e in listed(node["front"], "uncovered")
                             if isinstance(e, (dict, str))])
            if uncovered:
                print(f"{nid}: uncovered {uncovered}")
            totals["uncovered"] += uncovered
    print(f"notes standing: blocking {totals['blocking']}, underdetermined "
          f"{totals['underdetermined']}, uncovered {totals['uncovered']}"
          + (" (closed plan)" if (root / CLOSURE_FILE).is_file() else ""))
    return 0


def load_base(root: Path) -> tuple[dict[str, dict], list[str]]:
    """The specification, read through spec.py's own pipeline — never through a derived index
    that could be stale."""
    validators = spec.contracts()
    nodes, problems = spec.collect(root, validators)
    return nodes, sorted(set(problems + spec.cross_problems(nodes, root)))


def derive(nodes: dict[str, dict], spec_nodes: dict[str, dict] | None = None) -> dict:
    """The plan graph a sound plan derives to. Sorted throughout, so identical input is
    byte-identical output. With the specification loaded — a live plan — each `implements` edge
    carries the digest of the node it points at, as read now; a closed plan's carries none."""
    out_nodes, out_edges = [], []
    for nid in sorted(nodes):
        node, front = nodes[nid], nodes[nid]["front"]
        entry = {
            "id": nid,
            "kind": node["kind"],
            "file": f"{nid}.md",
            "title": front.get("title", ""),
            "summary": front.get("summary", ""),
        }
        if node["kind"] == "task":
            entry["epic"] = node["epic"]
        out_nodes.append(entry)
        for target, edge_kind, at in references(front, node["kind"]):
            edge = {"from": nid, "to": target, "kind": edge_kind, "at": at}
            if (edge_kind == "implements" and spec_nodes is not None
                    and target in spec_nodes):
                edge["digest"] = spec_nodes[target]["digest"]
            out_edges.append(edge)
    out_edges.sort(key=lambda e: (e["from"], e["at"], e["to"]))
    return {"contract_version": "siegard-plan/3", "nodes": out_nodes, "edges": out_edges}


def unanchored(graph: dict) -> dict:
    """The graph with every edge's anchor set aside: what the plan nodes alone decide."""
    edges = [{k: v for k, v in edge.items() if k != "digest"}
             for edge in graph.get("edges", []) if isinstance(edge, dict)]
    return {**graph, "edges": edges}


def anchors(work: Path, nodes: dict[str, dict],
            spec_nodes: dict[str, dict] | None) -> tuple[dict[tuple[str, str], str], list[str]]:
    """The anchors the committed index holds, keyed by (task, implemented node), and the STALE
    problems that make them unreadable. The index satisfies its schema, its edges with anchors set
    aside are what the nodes derive to, and on a live plan (spec_nodes given) every `implements`
    edge carries its anchor — an index derived without anchors guards nothing, and
    reading it as current would deliver against nodes nobody pinned. The one reader both
    `--check` and deliver.py hold the index through."""
    target = work / PLAN_FILE
    rerun = "run plan.py over the specification to derive it"
    if not target.is_file():
        return {}, [f"STALE: {target} does not exist; the plan has never been derived — {rerun}"]
    try:
        stored = json.loads(target.read_text(encoding="utf-8"))
        schema = json.loads(PLAN_GRAPH_CONTRACT.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as broken:
        return {}, [f"STALE: {target} does not parse ({broken}) — {rerun}"]
    broken = sorted(Draft202012Validator(schema).iter_errors(stored), key=str)
    if broken:
        return {}, [f"STALE: {target} does not satisfy {PLAN_GRAPH_CONTRACT.name}: "
                    f"{broken[0].message} — {rerun}"]
    if unanchored(stored)["edges"] != unanchored(derive(nodes))["edges"]:
        return {}, [f"STALE: {target} holds edges that are not what the plan nodes derive to — "
                    f"{rerun}"]
    held = stored_anchors(stored)
    bare = [f"{edge['from']} implements {edge['to']}" for edge in stored["edges"]
            if edge["kind"] == "implements" and "digest" not in edge]
    if bare and spec_nodes is not None:
        return {}, [f"STALE: {target} predates the anchor — {len(bare)} implements edge(s) carry "
                    f"no digest, first {bare[0]}; an unanchored index cannot say whether a node "
                    f"moved after the binder read it — {rerun}"]
    return held, []


def stored_anchors(stored: object) -> dict[tuple[str, str], str]:
    """Every anchor an index holds, keyed by (task, implemented node) — read defensively, because
    `--check` reads them from an index it is about to call stale."""
    edges = stored.get("edges") if isinstance(stored, dict) else None
    return {(e["from"], e["to"]): e["digest"] for e in edges or []
            if isinstance(e, dict) and e.get("kind") == "implements"
            and isinstance(e.get("from"), str) and isinstance(e.get("to"), str)
            and isinstance(e.get("digest"), str)}


def moved(held: dict[tuple[str, str], str],
          spec_nodes: dict[str, dict]) -> dict[str, list[str]]:
    """Each task whose implemented node no longer computes to its anchor, with those nodes."""
    out: dict[str, list[str]] = {}
    for (task, node), digest in sorted(held.items()):
        current = spec_nodes.get(node)
        if current is not None and current["digest"] != digest:
            out.setdefault(task, []).append(node)
    return out


NAMED_BY = ("implements", "covers")


def naming_on_disk(parent: Path, validator) -> tuple[dict[str, set[str]], list[str], list[str]]:
    """How every initiative under this directory names each specification node — by the fields
    that name it — with the initiatives read and the ones that could not be.

    Kept per field rather than as one set, because the three ways a plan names a node are three
    different statements: a task implementing it and an epic covering it both say the work reaches
    it; an epic declaring it `uncovered` says somebody looked and wrote down why not. A reader that
    merged them would report the third as the first.

    An initiative whose files do not parse is named rather than skipped in silence: its nodes are
    unreadable, so every node it would have accounted for reads as unplanned, and a reader who is
    not told which plan went unread cannot tell that from the truth."""
    how: dict[str, set[str]] = {}
    read: list[str] = []
    unreadable: list[str] = []
    for initiative in sorted(p for p in parent.iterdir() if p.is_dir()):
        if not any((initiative / kind).is_dir() for kind in KINDS):
            continue  # not an initiative: a sibling directory the work root happens to hold
        nodes, problems = collect(initiative, validator)
        if problems:
            unreadable.append(initiative.name)
        read.append(initiative.name)
        for node in nodes.values():
            note_naming(how, node["front"])
    return how, read, unreadable


def note_naming(how: dict[str, set[str]], front: dict) -> None:
    """Record, into `how`, every specification node this plan node's frontmatter names, and by
    which field."""
    for field in NAMED_BY:
        for ref in listed(front, field):
            if isinstance(ref, str):
                how.setdefault(ref, set()).add(field)
    for entry in listed(front, "uncovered"):
        if isinstance(entry, dict) and isinstance(entry.get("node"), str):
            how.setdefault(entry["node"], set()).add("uncovered")


def named_anywhere(parent: Path, validator) -> tuple[set[str], list[str], list[str]]:
    """Every specification node any initiative under this directory names, the initiatives read,
    and the ones that could not be — `naming_on_disk` flattened, for a reader that asks only
    whether a node was named at all. A node an epic declared uncovered counts: an epic that looked
    at a node and said why it is not being built has planned over it, and reporting it as never
    planned would send a reader back to a decision somebody already made and wrote down."""
    how, read, unreadable = naming_on_disk(parent, validator)
    return set(how), read, unreadable


def naming_archived(parent: Path) -> tuple[dict[str, set[str]], list[str], int, str | None]:
    """How every initiative archived out of this tree named each specification node, read from
    git at the commit before `/siegard-archive` removed it — with the slugs read, how many of
    their files could not be parsed, and the reason nothing could be read where that is the case.

    The removal is found by the closure marker's deletion, because that marker is the one file
    every archived initiative had and every live one lacks. A slug standing on disk again is left
    to the disk reading: the tree is the current statement of that plan, and history is not."""
    # A work root whose every initiative was archived holds no file, so git holds no directory
    # for it and it is absent from the tree; its history is still in the repository around it.
    anchor = parent
    while not anchor.exists() and anchor != anchor.parent:
        anchor = anchor.parent
    home = project.toplevel_of(anchor)
    rel = os.path.relpath(parent.resolve(), home.resolve()).replace(os.sep, "/")
    prefix = "" if rel == "." else rel + "/"
    marker = re.compile(r"^" + re.escape(prefix) + r"([^/]+)/" + re.escape(CLOSURE_FILE) + r"$")

    def git(*args: str) -> subprocess.CompletedProcess | None:
        try:
            return subprocess.run(["git", "-C", str(home), *args], capture_output=True, text=True)
        except OSError:
            return None

    inside = git("rev-parse", "--is-inside-work-tree")
    if inside is None:
        return {}, [], 0, "git is not on this machine"
    if inside.returncode != 0:
        return {}, [], 0, f"git does not hold {parent}"
    log = git("log", "--diff-filter=D", "--format=%H", "--name-only", "--",
              f"{prefix}*/{CLOSURE_FILE}")
    if log is None or log.returncode != 0:
        return {}, [], 0, f"{home} holds no commit yet, so nothing has been archived out of it"

    removed: dict[str, str] = {}
    commit = None
    for line in log.stdout.splitlines():
        if not line:
            continue
        if re.fullmatch(r"[0-9a-f]{40}", line):
            commit = line
            continue
        found = marker.match(line)
        if found and commit and found.group(1) not in removed:
            removed[found.group(1)] = commit  # the most recent removal is listed first
    how: dict[str, set[str]] = {}
    read: list[str] = []
    unparsed = 0
    for slug, at in sorted(removed.items()):
        if (parent / slug).is_dir():
            continue
        before = f"{at}^"
        tree = git("ls-tree", "-r", "--name-only", before, "--",
                   f"{prefix}{slug}/epic", f"{prefix}{slug}/task")
        if tree is None or tree.returncode != 0:
            continue
        read.append(slug)
        for path in tree.stdout.splitlines():
            if not path.endswith(".md"):
                continue
            shown = git("show", f"{before}:{path}")
            if shown is None or shown.returncode != 0:
                unparsed += 1
                continue
            fence = spec.FENCE.match(shown.stdout)
            try:
                front = spec.load_yaml(fence.group(1)) if fence else None
            except yaml.YAMLError:
                front = None
            if not isinstance(front, dict):
                unparsed += 1
                continue
            note_naming(how, front)
    return how, read, unparsed, None


def archived_named(parent: Path) -> tuple[set[str], list[str], int, str | None]:
    """`naming_archived` flattened: every node an archived initiative named, however it named it."""
    how, read, unparsed, no_git = naming_archived(parent)
    return set(how), read, unparsed, no_git


def unplanned(parent: Path, specification: Path, validator) -> int:
    """Which specification nodes no initiative has ever named. A query: it exits 0 over whatever
    it finds, and states no threshold."""
    spec_nodes, problems = load_base(specification)
    if problems:
        for problem in problems:
            print(problem, file=sys.stderr)
        print(f"cannot run: the specification at {specification} does not hold together "
              f"({len(problems)} problem(s) above); fix it with spec.py before reading coverage "
              f"over it", file=sys.stderr)
        return CANNOT_RUN

    named, read, unreadable = named_anywhere(parent, validator)
    from_git, archived, unparsed, no_git = archived_named(parent)
    named |= from_git
    # A decision log beside a node is not a node any plan implements, and a context descriptor
    # names a context rather than stating a fact — neither is a thing a task delivers, so neither
    # is missing when nothing planned it.
    considered = {nid: node for nid, node in spec_nodes.items()
                  if node["cls"] not in ("log", "context")}
    missing = sorted(nid for nid in considered if nid not in named)

    print(f"{len(read)} initiative(s) read under {parent}"
          + (f" — {', '.join(read)}" if read else "")
          + f"; {len(considered)} node(s) of the specification, {len(considered) - len(missing)} "
          f"named by some plan")
    if no_git is not None:
        print(f"  initiatives archived out of this tree, if any, were not read: {no_git}; a node "
              f"such a plan named is counted below as one nothing planned")
    else:
        print(f"  {len(archived)} archived initiative(s) read from git at the commit before each "
              f"was removed" + (f" — {', '.join(archived)}" if archived else "")
              + (f"; {unparsed} of their file(s) could not be parsed and name nothing here"
                 if unparsed else ""))
    if unreadable:
        print(f"  {len(unreadable)} of them do not hold together and were read for what they "
              f"state anyway ({', '.join(unreadable)}); run plan.py over each — a node they name "
              f"and this could not read is counted below as one nothing planned")
    if not missing:
        print("every node of the specification has been named by some plan")
        return 0

    print(f"\n{len(missing)} node(s) no plan has named:")
    for cls in sorted({considered[nid]["cls"] for nid in missing}):
        rows = [nid for nid in missing if considered[nid]["cls"] == cls]
        print(f"  {cls} ({len(rows)})")
        for nid in rows:
            print(f"    {nid}")
    print("\nA node nothing has planned is not a defect: a specification describes more than the "
          "work has reached, and what to do about any line above is a person's to decide.")
    return 0


def check_single(root: Path, named: str, validator) -> int:
    path = Path(named)
    if not path.is_absolute():
        path = (root / named) if (root / named).is_file() else Path.cwd() / named
    try:
        relative = path.resolve().relative_to(root.resolve())
    except ValueError:
        print(f"cannot run: {named} is not under {root}", file=sys.stderr)
        return CANNOT_RUN
    if relative.parts and relative.parts[0] == "intake":
        print(f"{relative.as_posix()}: sits under intake/, which holds the material the "
              f"planning read and is never validated")
        return 0
    if relative.parts == (CLOSURE_FILE,):
        print(f"{relative.as_posix()}: marks the plan closed and is never validated as a node")
        return 0
    nid = id_of(relative)
    if nid is None:
        print(f"{relative.as_posix()}: the path computes to no identifier")
        return 1
    if not path.is_file():
        print(f"cannot run: {path} does not exist", file=sys.stderr)
        return CANNOT_RUN
    front, body, unreadable = spec.parse_node(path)
    if front is None:
        print(f"{nid}: {unreadable}")
        return 1
    problems = node_problems(front, relative.parts[0], validator)
    problems += body_problems(body)
    for problem in problems:
        print(f"{nid}: {problem}")
    if problems:
        return 1
    print(f"{nid}: sound on its own. Cross-node checks and specification checks did not run; "
          f"they run on the whole plan.")
    return 0


def main() -> int:
    args = sys.argv[1:]
    if "--help" in args:
        # The docstring is this script's one home of what it does and how it is called,
        # so `--help` prints that rather than a second copy of it that could drift.
        print(__doc__.strip())
        return 0
    verify = "--check" in args
    read_unplanned = "--unplanned" in args
    read_notes = "--notes" in args
    args = [a for a in args if a not in ("--check", "--unplanned", "--notes")]
    if read_notes:
        if verify or read_unplanned or len(args) != 1 or any(a.startswith("--") for a in args):
            print("cannot run: expected --notes <work-root>, on its own", file=sys.stderr)
            return CANNOT_RUN
        work = Path(args[0])
        if not work.is_dir():
            print(f"cannot run: work root {work} is not a directory", file=sys.stderr)
            return CANNOT_RUN
        try:
            validator = contract()
        except (FileNotFoundError, json.JSONDecodeError, KeyError) as broken:
            print(f"cannot run: {broken}", file=sys.stderr)
            return CANNOT_RUN
        return print_notes(work, validator)
    single = None
    if "--node" in args:
        at = args.index("--node")
        if at + 1 >= len(args):
            print("cannot run: --node takes a file", file=sys.stderr)
            return CANNOT_RUN
        single = args[at + 1]
        del args[at:at + 2]
    if "--contract" in args:
        at = args.index("--contract")
        if at + 1 >= len(args):
            print("cannot run: --contract takes a branch name", file=sys.stderr)
            return CANNOT_RUN
        branch = args[at + 1]
        del args[at:at + 2]
        keep = drop = None
        for flag in ("--fields", "--without"):
            if flag not in args:
                continue
            at = args.index(flag)
            if at + 1 >= len(args):
                print(f"cannot run: {flag} takes a comma-separated list of field names",
                      file=sys.stderr)
                return CANNOT_RUN
            named = {name.strip() for name in args[at + 1].split(",") if name.strip()}
            del args[at:at + 2]
            if not named:
                print(f"cannot run: {flag} names no field", file=sys.stderr)
                return CANNOT_RUN
            if flag == "--fields":
                keep = named
            else:
                drop = named
        if keep is not None and drop is not None:
            print("cannot run: --fields and --without are two ways to say the same thing, and "
                  "naming both says two", file=sys.stderr)
            return CANNOT_RUN
        if verify or single is not None or args:
            print("cannot run: --contract stands alone, beside --fields or --without",
                  file=sys.stderr)
            return CANNOT_RUN
        return print_contract_branch(PLAN_CONTRACT, branch, keep, drop)
    named = against = None
    for flag in ("--standard", "--against"):
        if flag in args:
            at = args.index(flag)
            if at + 1 >= len(args):
                print(f"cannot run: {flag} takes "
                      f"{'a file' if flag == '--standard' else 'a directory'}", file=sys.stderr)
                return CANNOT_RUN
            value = args[at + 1]
            del args[at:at + 2]
            if flag == "--standard":
                named = value
            else:
                against = value
    if (named is None) != (against is None):
        print("cannot run: --standard and --against travel together; a registry is reconciled "
              "against the tree this plan plans over, and neither half decides anything alone",
              file=sys.stderr)
        return CANNOT_RUN
    if named is not None and single is not None:
        print("cannot run: --node validates one file, and what a standard presupposes is a fact "
              "about the whole plan", file=sys.stderr)
        return CANNOT_RUN
    if read_unplanned:
        if verify or single is not None or named is not None:
            print("cannot run: --unplanned is a query over every initiative under one directory, "
                  "and --check, --node and --standard each answer about one plan", file=sys.stderr)
            return CANNOT_RUN
        if len(args) != 2 or any(a.startswith("--") for a in args):
            print("cannot run: expected --unplanned <work-root-parent> <specification-root>; the "
                  "first is the directory the initiatives sit in, not one initiative",
                  file=sys.stderr)
            return CANNOT_RUN
        parent, specification = Path(args[0]), Path(args[1])
        for where, what in ((parent, "work root"), (specification, "specification root")):
            if not where.is_dir():
                print(f"cannot run: {what} {where} is not a directory", file=sys.stderr)
                return CANNOT_RUN
        if any((parent / kind).is_dir() for kind in KINDS):
            print(f"cannot run: {parent} holds {'/'.join(KINDS)} directories of its own, so it is "
                  f"one initiative rather than the directory they sit in; name its parent — this "
                  f"form asks what no single plan can answer", file=sys.stderr)
            return CANNOT_RUN
        try:
            validator = contract()
        except (FileNotFoundError, json.JSONDecodeError, KeyError) as broken:
            print(f"cannot run: {broken}", file=sys.stderr)
            return CANNOT_RUN
        return unplanned(parent, specification, validator)

    if single is not None:
        if verify or len(args) != 1 or any(a.startswith("--") for a in args):
            print("cannot run: expected --node <file> <work-root>; one file is validated against "
                  "its contract and the work root it sits under, and nothing else is opened",
                  file=sys.stderr)
            return CANNOT_RUN
        work = Path(args[0])
        if not work.is_dir():
            print(f"cannot run: work root {work} is not a directory", file=sys.stderr)
            return CANNOT_RUN
        try:
            validator = contract()
        except (FileNotFoundError, json.JSONDecodeError, KeyError) as broken:
            print(f"cannot run: {broken}", file=sys.stderr)
            return CANNOT_RUN
        return check_single(work, single, validator)

    if len(args) not in (1, 2) or any(a.startswith("--") for a in args):
        print("cannot run: expected [--check] "
              "[--standard <file> --against <target-source-root>] "
              "<work-root> [<specification-root>], or --node <file> <work-root>",
              file=sys.stderr)
        return CANNOT_RUN
    work = Path(args[0])
    if not work.is_dir():
        print(f"cannot run: work root {work} is not a directory", file=sys.stderr)
        return CANNOT_RUN
    closed = (work / CLOSURE_FILE).is_file()
    if closed and named is not None:
        print(f"cannot run: {work} is closed, and what a standard presupposes is a question about "
              f"work still to be cut. A closed plan answers to the tree it planned over, not to "
              f"today's; reopening it on an artifact nobody built then would make history refuse "
              f"to validate for a reason history cannot act on", file=sys.stderr)
        return CANNOT_RUN
    specification = Path(args[1]) if len(args) == 2 else None
    if not closed:
        if specification is None:
            print("cannot run: a live plan validates against its specification; name the "
                  "specification root", file=sys.stderr)
            return CANNOT_RUN
        if not specification.is_dir():
            print(f"cannot run: specification root {specification} is not a directory",
                  file=sys.stderr)
            return CANNOT_RUN

    try:
        validator = contract()
    except (FileNotFoundError, json.JSONDecodeError, KeyError) as broken:
        print(f"cannot run: {broken}", file=sys.stderr)
        return CANNOT_RUN

    if closed:
        spec_nodes = None  # a closed plan never opens today's specification
    else:
        spec_nodes, spec_problems = load_base(specification)
        if spec_problems:
            for problem in spec_problems:
                print(problem, file=sys.stderr)
            print(f"cannot run: the specification at {specification} does not hold together "
                  f"({len(spec_problems)} problem(s) above); fix it with spec.py before "
                  f"planning over it", file=sys.stderr)
            return CANNOT_RUN

    nodes, problems = collect(work, validator)
    problems += cross_problems(nodes, spec_nodes)
    if named is not None:
        tree = Path(against)
        if not tree.is_dir():
            print(f"cannot run: target source root {tree} is not a directory", file=sys.stderr)
            return CANNOT_RUN
        problems += substrate_problems(nodes, named, tree)
    if problems:
        for problem in sorted(set(problems)):
            print(problem)
        print(f"\n{len(set(problems))} problem(s) over {len(nodes)} node(s). "
              f"plan.json is not derived over a plan that does not hold together.")
        return 1

    plan = derive(nodes, spec_nodes)
    try:
        plan_contract = json.loads(PLAN_GRAPH_CONTRACT.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as broken:
        print(f"cannot run: {PLAN_GRAPH_CONTRACT} does not parse: {broken}", file=sys.stderr)
        return CANNOT_RUN
    broken = sorted(Draft202012Validator(plan_contract).iter_errors(plan), key=str)
    if broken:  # a derivation this script produced and cannot ship is a defect in this script
        print(f"cannot run: the derived plan does not satisfy {PLAN_GRAPH_CONTRACT.name}: "
              f"{broken[0].message}", file=sys.stderr)
        return CANNOT_RUN
    text = json.dumps(plan, indent=2, ensure_ascii=False) + "\n"
    target = work / PLAN_FILE

    if verify:
        if not target.is_file():
            print(f"STALE: {target} does not exist; the plan has never been derived")
            return 1
        stored_text = target.read_text(encoding="utf-8")
        try:
            stored = json.loads(stored_text)
        except json.JSONDecodeError:
            stored = None
        # A moved node is reported even beside a stale index: the edges the nodes still declare
        # keep the anchor the last derivation wrote, and a planning run mid-edit is exactly where
        # a task has to learn its node moved before the derivation refreshes the anchor.
        current = {(e["from"], e["to"]) for e in plan["edges"] if e["kind"] == "implements"}
        held = {key: digest for key, digest in stored_anchors(stored).items() if key in current}
        shifted = {} if spec_nodes is None else moved(held, spec_nodes)
        for task, refs in shifted.items():
            for ref in refs:
                print(f"MOVED: {task} implements {ref}, whose text moved since the plan was "
                      f"derived — re-run /plan-work over this slug; the binder reads the node as "
                      f"it stands")
        if (stored_text != text and (
                not isinstance(stored, dict)
                or json.dumps(stored, indent=2, ensure_ascii=False) + "\n" != stored_text
                or unanchored(stored) != unanchored(plan))):
            print(f"STALE: {target} is not what the nodes derive to. Run without --check to "
                  f"rewrite it; do not edit it, because every fact in it is read from a node "
                  f"file or from the specification")
            return 1
        _, stale = anchors(work, nodes, spec_nodes)
        if stale:
            for line in stale:
                print(line)
            return 1
        if shifted:
            return 1
        print(f"plan checked: {target} matches {len(plan['nodes'])} node(s)")
        return 0

    target.write_text(text, encoding="utf-8")
    by_kind = [f"{count} {kind}" for kind in KINDS
               if (count := sum(1 for n in nodes.values() if n["kind"] == kind))]
    tasks = [n for n in nodes.values() if n["kind"] == "task"]
    implemented = sum(len(implements_of(n["front"])) for n in tasks)
    unique = len({ref for n in tasks for ref in implements_of(n["front"])})
    print(f"derived {target}: {len(plan['nodes'])} node(s), {len(plan['edges'])} edge(s), "
          f"contract {plan['contract_version']}")
    print(f"  {', '.join(by_kind) or 'no nodes'}; {implemented} specification node reference(s) "
          f"implemented ({unique} unique)" + ("; closed" if closed else ""))
    return 0


if __name__ == "__main__":
    # A reader that stops early — `| head` — ends this quietly, as it ends any command-line
    # tool, never as a traceback and a failing exit over output that was sound.
    import signal
    if hasattr(signal, "SIGPIPE"):
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    raise SystemExit(main())
