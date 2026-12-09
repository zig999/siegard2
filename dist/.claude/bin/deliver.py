#!/usr/bin/env python3
"""Derive the delivery graph from the markdown delivery nodes, and refuse what breaks it.

The path is the identity. `implementation/<epic>/<slug>.md` and `proof/<epic>/<slug>.md` sit at
the path of the task they answer — `task/<epic>/<slug>` — and `review/<slug>.md` names one
review. No node carries an id, a type or a task field, so none of the three can disagree with
where the file sits, and the task a record answers is not something anybody types.

**The schema decides one file; this script decides what needs two — and what needs the plan.**
Per-node validation is `schemas/delivery-node.json` applied as written, plus the contradictions
one file can hold: a finding attributed to a pass that did not run, a `cause` on a pass that is
not the failures pass or missing from one that is, and a coverage or run reference that
disagrees with whether its pass ran. On top of that run the checks no per-file schema can
express: the task exists, a proof sits beside an implementation, every criterion of the task is
answered exactly once and nothing else is, every specification node the task implements is
answered, the plan pin matches the plan as it stands, and no task is delivered before the tasks
it declares it builds on. `run/` under the delivery root holds what the commands printed: kept
for a review to point at, never validated as a node. `orchestration.md` under the delivery root is
a run's log — a marker, never a node, kept the way plan.py keeps `closure.md`; `--log` writes its
lines and `--next` reads them.

**The plan is read through plan.py's own pipeline, and its plan.json for the one fact no node
file holds.** The nodes are collected and checked afresh, never taken from the index; what the
index alone carries is the anchor — the digest of each specification node a task implements, as
the derivation read it — and it is read through `plan.anchors`, the same reader `plan.py --check`
holds it through. An index whose edges are not what the nodes derive to, or a live one carrying no
anchors, is stale, and a delivery validated against a stale index reports a soundness nobody has;
both are a refusal to run, as a plan that does not hold together is: fix it with plan.py first. A
task whose implemented node no longer computes to its anchor waits on a re-bind in
`--outstanding`, and a record over it is refused — the node moved after the binder read it, and a
delivery against it answers text nobody cut the task from. A closed plan's index is never read.
The pin each record carries is the SHA-256 of its own task's file, so
`sha256sum <work-root>/task/<epic>/<slug>.md` computes the same value by hand — a record answers
one task, and that is what it is held to.

**The two records a delivery writes are written here, from the producer's return.** A record the
caller composes by hand is a record whose pins and shape depend on the session that typed it; the
writer makes the record a function of the return, the task file, the standard and the run. The
return is the subagent's final reply — read from its transcript, or from a file holding the
same bytes — parsed as one YAML mapping, and what the invocation knows is stamped on it: the
target by key, the pin of the task file on an implementation and of the implementation record on
a proof, the standard's path and pin where one was named, and the run where one was captured. A
return carrying a key the caller stamps is refused naming the key, because the producer answers
for what it decided and the invocation answers for what it knows, and one value with two authors
is one nobody can hold either to. The body is the writer's as well — `## What it is` from the
`--what` lines, or the return's `summary`; `## Notes` from the `--note` lines, or the literal
`None.` — and the record is validated as `--node` validates one, a proof held besides to the red
suite attempts beside it, before a byte is written. An existing record is rewritten only under
`--replace`, whole; an implementation rewritten under a proof that pinned the earlier text prints
a receipt naming the proof, never a refusal, since rewriting that proof is the next step.

**There is no status here.** What is delivered is what has a record, and the record's presence
in git is the whole of that state — this script stores nothing about progress and no node
carries a field for it. `--outstanding` answers the question a status field would have answered,
from the tasks that have no record and the four things a delivery stops on — the dependencies
they declare, the substrate a task of this plan produces and the tree does not hold, a standing
`BLOCKING, from the specification —` note only a person settles, and an implemented node that
moved since the plan was derived, which a re-bind settles — so the answer is
derived from the files every time and can never be stale or wrong. It names the deliverable set
rather than leaving it to be subtracted by eye, and the report itself refuses nothing. The stops
it names are held where a record is validated: a record over a task whose `## Notes` still
carries a blocking note is refused, quoting the entry and naming both ways out of it, a record
over a task whose implemented node moved is refused naming the node, and a task
waits on a dependency until that dependency is delivered and proven — or delivered the substrate
alone, which no proof can hold up. A dependency delivered and never proven is source nobody
executed under a record saying it stands.

**A run is held to what it ran, never to the names it ran under.** A record that points at a run
is held to the registry's steps by name, by command and by working directory: each owed step
passed, the command it ran is the command the registry declares under that name — compared as
`bin/run.py` records it, one string per step, both sides normalised the same way — and the run's
`cwd` is the target source root. A step the caller added beyond the registry stands; one the
registry declares under a different command is a step nobody decided the rule under. The
working directory is held by its path within the project: the target root itself, or the same
path under another checkout of the project, which is what a git worktree is. A target that is its
project's whole tree has no path within it to hold, and the check says nothing there.

**Over a closed plan, the checks that hold a record to what stands beside it are receipts.** A
plan `closure.md` marks closed takes no further record — nothing delivers into it again — so a
refusal there stops no writer and only hides the index of a finished initiative behind a fact
nobody remains to settle. Seven findings are receipted over a closed plan, printed with the index
and refused over a live one: a run's step under a command the registry does not declare under
that name, or a run from outside the target; a review naming no run over a registry declaring
commands; a review's green run that skipped a step the registry declares; the file set of the
review `--review` names narrower than what its tasks' records wrote; a dependency delivered and
never proven; a red suite attempt the proof's `## Notes` does not name; and a proof naming a
test its target no longer holds. No delivery node carries a contract version
of its own, so the plan's closure is the one fact that separates a record nobody will write
again from one being written now. Every other refusal holds over a closed plan as over a live
one.

**A review answers for its tasks as they stood when it was written.** It carries no pin, and
nothing rewrites it: a record rewritten after it — a re-delivery writing a file it was never
handed — or a criterion reworded after it leaves it answering a change that no longer stands.
That is the next review's to answer, never a refusal of this one: «a task some review names and
none answers as it stands is owed a review, and a review written before the task or its records
changed is never refused for it» (SPEC-004 R22). `--outstanding` names each task some review
names and none answers — every file its records name listed, every criterion it states answered
where the coverage pass ran — with what each review falls short of. The review being written is
the one held to its tasks as they stand: `--review <name>` names it, and its file set and its
coverage are refused where they fall short of what the records and the plan hold now.

**A deliverable set holding more than one task may be delivered in parallel, one git worktree
each — and this script is where that is said, because reading this report is where somebody
learns the set holds more than one.** No orchestrator ships for it: every guarantee holds per
worktree because each delivery is the ordinary `/implement-task` path, unvaried, and the parts
that are not a skill's are a person's, with two named exceptions below. The tempting substitute —
one general-purpose agent per task, handed the whole delivery — is not a variation of this route
but its undoing: a subagent cannot spawn the two producers, so the implementation and its proof
are written in one context and agree by construction — a parallel pass paid in full whose every
proof is then paid again through the ordinary route. Three preconditions: the plan is committed,
since a worktree sees commits and never trees; the tasks come from this set, so nothing in the
batch depends on anything else in it; and a task expected to install a package is delivered
alone, because the manifest is everybody's file and two deliveries editing it concurrently is the
one conflict no disjointness prevents.

One absence to expect rather than diagnose: a worktree carries commits and never gitignored
files, so an artifact the registry presupposes and git ignores — an `.env`, a credential file —
is absent in every fresh worktree, and the substrate check refuses each delivery before it
writes. That refusal is correct; reading this sentence first is cheaper than reading it K times.
`.worktreeinclude` at the repository root is the harness's own mechanism for carrying such files
into every new worktree; `--worktreeinclude` derives its lines from the same `presupposes` the
substrate check already reads, so the two can never name a different set. Writing the file with
those lines is still the consumer's act — a hand-added line for something no registry declares
stands untouched, and only running the flag with `--write` changes the file at all.

The first named exception is `role: prepare`: a command a registry declares to provision what one
worktree cannot share with another running the same suite concurrently — a test database schema
chief among them. It runs once per worktree, before `install`, and it is the consumer's own
command exactly as `install` and `suite` already are — this framework composes none of them and
authorizes no package, only the roles that order what the registry already named. The second is
`install` itself, run once up front instead of retyped from memory:

    git worktree add -b batch/<task> ../wt-<task> <base>   one per task
    per worktree:  deliver.py --worktreeinclude <standard> \
                        <target-source-root> --write        run from the new worktree's root
    per worktree:  run.py --step prepare=... --step install=...
                                                             the roles this registry declared, if any
    per worktree:  /implement-task <task>                  the ordinary invocation
    per worktree:  commit the delivery                     the orchestrator's act, never the skill's
    merge the branches, sequentially, resolving as below
    deliver.py <roots>                                     rederives delivery.json
    trace.py --bind-record ... <each record>               recomposes the trace's union
    /review-change over the union of the file sets         the integration gate
    git worktree remove; the branches are disposable

Exactly two files conflict and both are derived — `delivery.json` and `siegard-trace.json`. Take
either side; the content is disposable and the rederivation above is what completes the
resolution. Name the files that conflicted in the merge commit's message — the resolution is
mechanical and leaves the merge looking clean, so that message is the only place the fact of the
conflict survives, and how often this route conflicts is a number worth being able to read back.
**Never merge either by hand**: a hand-merged index is an index somebody authored, and
`--check` on both is what says the reconciliation is done. A conflict in *source* is a different
finding — the two tasks were not independent, so abort that branch's merge and re-deliver its task
alone on the integrated tree, because a file hand-merged between two deliveries is a file neither
record describes. A worktree that failed is discarded: its task stays recordless, `--outstanding`
reports it again, and nothing in the base repository has to be undone. Discard the checkout,
never the evidence: commit what the worktree holds and keep its branch unmerged before removing
it — an unmerged branch costs nothing until deliberately deleted, and its `run/` directories are
the captured record of the red attempts. A worktree removed uncommitted takes those captures with
it, and a run whose capture is gone did not happen. The commit is the orchestrator's act, exactly
as every commit on this route is.

Two limits, both real. The union is only exercised at the review — two tasks that each passed
alone are not a change that passes together, and the run that finds it is `/review-change`'s, at
the end. And the route buys wall-clock and isolation, never model cost: each invocation still pays
its own full reading.

**A project's own standard is the project's, and it stays in the project's own tree.** A record
names it by its own path relative to the target source root — the root `siegard.json`'s `targets`
declares under the key the record's `target` carries — and pins the SHA-256 of its text as read
when the record was written. Nothing is copied: this is
the same discipline `files[].path` already holds code to. The pin is a citation, not a standing
guarantee — like a task's `implements`, it is read once and never mechanically reverified against
the file as it stands today, so an old record stays held to the text it actually read even after
the project's registry moves on. What the pin does not do is freeze the rules: every citation a
record makes — a finding's `cites`, a departure's `cites` — resolves against the registry as it
stands, so a rule's id is permanent. Renaming a rule is declaring a new rule and retiring the old
one, and a registry that reused an id under a different statement would have every earlier record
citing it re-read against words nobody wrote at the time. `--standard <file>` validates a registry
on its own, which is what a consumer runs before any review reads it.

**delivery.json is derived, never edited.** It is refused entirely while the delivery has
problems: an index over a broken delivery reports a shape nobody decided. `--check` compares and
never repairs. This script answers pointed questions itself (`--outstanding`) and never reads
delivery.json to do it: both the index and the report derive from the nodes by the same
pipeline, so neither can disagree with the other, and neither can be stale. Nothing a standard
decides reaches the index, so the derivation stays a function of the delivery root alone.

Declared dependencies: PyYAML, jsonschema.

Usage:  deliver.py <delivery-root> <work-root> <target-source-root> [<specification-root>]
                                                        validate everything, then write
                                                        delivery.json
        deliver.py --check <delivery-root> <work-root> <target-source-root> [<specification-root>]
                                                        validate and compare; write nothing
        deliver.py [--check] --review <review-name> <delivery-root> <work-root> <target-source-root> [<specification-root>]
                                                        the same, with review/<review-name> — the
                                                        review being written — held besides to
                                                        every file its tasks' records name and
                                                        every criterion its tasks state
        deliver.py --outstanding <delivery-root> <work-root> <target-source-root> [<specification-root>] [--scope <id>]...
                                                        validate, then print every task with no
                                                        record, what each waits on, and the set
                                                        deliverable now; write nothing. Each
                                                        --scope names an epic/<name> or a
                                                        task/<epic>/<name> of the plan, and the
                                                        report answers only those tasks and every
                                                        task they depend on, transitively — «A
                                                        scope restricted to an epic or a set of
                                                        tasks carries with it every task of the
                                                        same plan it depends on that holds no
                                                        record, transitively» (SPEC-008 R5)
        deliver.py --next <project-root> --slug <slug> [--target <key>] [--ask <file>] [--since <commit>]
        deliver.py --next <delivery-root> [--target <key>] [--ask <file>] [--since <commit>]
                                                        print, as JSON, the one step the
                                                        initiative takes next — a door, a step
                                                        that is no door as its command, the stop
                                                        its log ends on, or the end — from disk
                                                        and git alone; write nothing. --since is
                                                        the grant's arming, from which a run's
                                                        `run:` line is read. Of several
                                                        deliverable tasks it names the first in
                                                        the plan's id order
        deliver.py --log <project-root> [--slug <slug>] --line <text> [--target <key>]
                                                        append one line to the initiative's
                                                        orchestration.md, or, without --slug, a
                                                        `met: <token> — <fact>` line to the
                                                        project's own, which takes no other; refuse a door line the
                                                        commit check would refuse and a stop line
                                                        whose class is none of blocking, silence,
                                                        rebind, producers, gave-up,
                                                        infrastructure, project-file,
                                                        pending-change, specification,
                                                        contradiction, stands, analyse,
                                                        outside-task, already-met, unclassified
        deliver.py --node <file> <delivery-root>
                                                        validate one file (cross-node checks,
                                                        plan checks and standard checks do not
                                                        run, so no other root is taken)
        deliver.py --write-implementation <delivery-root> task/<epic>/<slug> --target <key> --task-file <file> [--run run/<name>] [--standard <at> --standard-file <file>] (--from <transcript> | --from-text <file>) [--note "..."]... [--what "..."]... [--replace]
                                                        write implementation/<epic>/<slug>.md
                                                        from the task-implementer's return —
                                                        the final reply of the transcript, or
                                                        the file's bytes — with the target, the
                                                        task's pin, the standard's path and pin
                                                        and the run stamped on; validated as
                                                        --node validates it, and written only
                                                        while sound. An existing record is
                                                        refused without --replace; prints the
                                                        path and the pin of the file written
        deliver.py --write-proof <delivery-root> task/<epic>/<slug> --target <key> [--run run/<name>] [--standard <at> --standard-file <file>] (--from <transcript> | --from-text <file>) [--note "..."]... [--what "..."]... [--replace]
                                                        write proof/<epic>/<slug>.md from the
                                                        test-author's return the same way, with
                                                        the pin of the implementation record
                                                        beside it stamped on; refused while a
                                                        red suite attempt is not named in the
                                                        --note lines
        deliver.py --implementer-return <delivery-root> task/<epic>/<slug> --from <transcript>
                                                        write the task-implementer's final reply,
                                                        verbatim, outside the tree — under the
                                                        repository's git common directory, at
                                                        siegard/returns/<delivery-root name>/
                                                        <epic>/<slug>.md — and print its path:
                                                        what the test-author is handed in the
                                                        implementation record's place where a
                                                        build red only a test answers runs the
                                                        proof ahead of the record
        deliver.py --standard <file> [--against DIR] [--specification DIR]
                                                        validate one project standard on its own;
                                                        stands alone, needs no root. With a tree
                                                        named, also say whether it holds what the
                                                        registry presupposes — exit 1 while any
                                                        of it is absent. With a specification root
                                                        named, also resolve every constraint a
                                                        step `decides` — exit 1 while one names a
                                                        node the specification does not hold — and
                                                        say which constraints no step decides
        deliver.py --standard <file> --reading [--for <path> ...]
                                                        print only the rules this registry marks
                                                        `decided_by: reading`, as JSON — narrowed,
                                                        with one or more --for, to the ones whose
                                                        scope reaches at least one named path.
                                                        What a reading judgment is handed in place
                                                        of the whole registry
        deliver.py --standard <file> --tests <target-source-root>
                                                        write the rules whose scope meets a test
                                                        scope siegard.json declares for that
                                                        target, and the artifacts they presuppose,
                                                        under the git common directory, and print
                                                        the path: what the test-author is handed
                                                        in place of the whole registry
        deliver.py --standard <file> --reach --for <path> [--for <path> ...]
                                                        print, per named path, the rules of this
                                                        registry that reach it — those a reading
                                                        decides and those a tool does, apart — and
                                                        then every path no rule reaches, with how
                                                        many of the set that is. A fact about the
                                                        registry, never a finding: it decides
                                                        nothing and exits 0 over every registry
                                                        that holds together
        deliver.py --check-record <record> <target-source-root>
                                                        validate one source check record — the
                                                        reading /check-source leaves beside the
                                                        trace over files no task delivered — and
                                                        every citation it makes, against the
                                                        registry it pins
        deliver.py --findings <review>
                                                        print one review's findings as counts —
                                                        by pass; the conformance ones by `kind`,
                                                        the standard ones by the rule cited, the
                                                        failures by `cause`; and by file — so a
                                                        reader sees how many go where before
                                                        reading any one. Stands alone, reads the
                                                        record and nothing else, decides nothing:
                                                        which route a group deserves, or whether
                                                        it deserves one, stays the person's
        deliver.py --recurring <delivery-root> <target> <standard>
                                                        print each rule of the standard that the
                                                        target's past reviews cite — every review
                                                        of every initiative beside the delivery
                                                        root whose `target` is the one named —
                                                        as `<rule> — cited in <n> of <m> reviews
                                                        of target <key> — <statement>`, most cited
                                                        first; nothing where no review cites one.
                                                        Orders what a delivery's producers read
                                                        first and decides nothing else
        deliver.py --standing <delivery-root> <target> <target-source-root> [--rule <id>]... [--file <path>]...
                                                        print the standard findings of the
                                                        target's past reviews whose quoted lines
                                                        the review's commit held and the file still
                                                        holds, grouped by file, most first, each
                                                        with its rule, review, first quoted line
                                                        and correction — after one line counting
                                                        those that stand, changed, sit in removed
                                                        files, or quote nothing decidable. A
                                                        report: it ranks and refuses nothing
        deliver.py --unrecorded <target-source-root> <record> [<record> ...]
                                                        print every path the working tree
                                                        changed under the target source root —
                                                        against HEAD, untracked included — that
                                                        none of the named records names, outside
                                                        the framework's own roots; exit 1 while
                                                        any is. What a delivery runs over its own
                                                        records before it validates, since the
                                                        tree it started from was clean
        deliver.py --test-owner <delivery-root> <task> <test> [<test> ...]
                                                        for a suite red on a test this delivery's
                                                        test-author did not write: per test —
                                                        `<file>` or `<file>::<name>`, relative to
                                                        the task's target source root — every
                                                        other task's proof naming it, that proof's
                                                        plan live or closed, the files the task's
                                                        implementation record shares with the
                                                        owner's, and the exit a red the diagnosis
                                                        reads as `test` takes: `rewrite` (a file
                                                        shared), `adopt` (none shared and every
                                                        owning plan closed), or `re-deliver` over
                                                        each live owner sharing none. A query: it
                                                        exits 0 over any answer
        deliver.py --red-guard hold|check|restore <target-source-root>
                                                        hold a proof-only re-delivery that goes on
                                                        as the task's re-delivery to the tests it
                                                        already holds: `hold` records every path
                                                        pending under the target with its bytes,
                                                        under the repository's git directory;
                                                        `check` exits 1 naming each path the
                                                        target declares as a test that changed
                                                        since the hold; `restore` puts each such
                                                        path back as the hold found it
        deliver.py --worktreeinclude <file> <target-source-root> [--write]
                                                        print every `presupposes` path, joined
                                                        onto the target source root, as
                                                        `.worktreeinclude` lines — the artifacts a
                                                        fresh worktree needs carried in because git
                                                        never carries a gitignored file across one.
                                                        `--write` merges the missing ones into
                                                        `.worktreeinclude` in the current directory
                                                        instead of printing; a line already there,
                                                        hand-written or not, is left alone
        deliver.py --contract <branch>
                                                        print one self-contained slice of
                                                        delivery-node.json — a `$defs` entry, or
                                                        every property one `kind` value admits —
                                                        with every `$ref` inlined; stands alone,
                                                        needs no root. What a subagent is handed
                                                        in place of the whole file
        The target source root is the one this invocation delivers into. Every record names its
        own by key, and resolves its `standard` reference and its paths at the root `siegard.json`
        declares under that key — read from the project file at the target's git toplevel, so a
        delivery whose records reach several targets validates whole under any one of them. The
        specification root is required while the plan is live, and ignored once closure.md marks
        it closed — the same rule plan.py applies, because the plan is read through it.
        deliver.py --help
                                                        print this text and stop
Exit:   0 sound (and, with --check, current)
        1 problems, or --check and delivery.json is stale
        2 cannot run (including a plan that does not hold together)
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import functools
import shlex
import subprocess
import sys
from pathlib import Path, PurePosixPath

CANNOT_RUN = 2

try:
    import yaml
    from jsonschema import Draft202012Validator
except ImportError:  # pragma: no cover - exercised by the environment, not the suite
    print("cannot run: PyYAML and jsonschema are required (pip install pyyaml jsonschema)",
          file=sys.stderr)
    raise SystemExit(CANNOT_RUN)

import plan
import project
import spec

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
BIN = PLUGIN_ROOT / "bin"
DELIVERY_CONTRACT = PLUGIN_ROOT / "schemas" / "delivery-node.json"
DELIVERY_GRAPH_CONTRACT = PLUGIN_ROOT / "schemas" / "delivery.json"
STANDARD_CONTRACT = PLUGIN_ROOT / "schemas" / "standard.json"
DELIVERY_FILE = "delivery.json"
RUN_DIR = "run"
ORCHESTRATION_FILE = "orchestration.md"

KINDS = ("implementation", "proof", "review")
PAIRED = ("implementation", "proof")
HEADINGS = ["## What it is", "## Notes"]

SLUG = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def id_of(relative: Path) -> str | None:
    """The identifier this path computes to, or None where it computes to nothing."""
    if relative.suffix != ".md":
        return None
    parts = relative.with_suffix("").parts
    if len(parts) == 3 and parts[0] in PAIRED:
        pass
    elif len(parts) == 2 and parts[0] == "review":
        pass
    else:
        return None
    if not all(SLUG.fullmatch(p) for p in parts[1:]):
        return None
    return "/".join(parts)


def task_of(nid: str) -> str | None:
    """The task a paired record answers, read from its path — never from a field."""
    parts = nid.split("/")
    return f"task/{parts[1]}/{parts[2]}" if parts[0] in PAIRED else None


def contract() -> Draft202012Validator:
    """The delivery-node validator. The per-kind field table the contract carries needs no second
    reading here: `propertyNames` fires through the validator itself."""
    if not DELIVERY_CONTRACT.is_file():
        raise FileNotFoundError(
            f"{DELIVERY_CONTRACT} is missing; nothing can be validated without it")
    return Draft202012Validator(json.loads(DELIVERY_CONTRACT.read_text(encoding="utf-8")))


def resolve_refs(node: object, schema: dict, seen: frozenset[str] = frozenset()) -> object:
    """spec.py's, which is the one home of the rule — see its docstring. Delegated rather than
    copied: two copies of one rule drift apart the first time one is corrected and the other is
    not, and the import graph reaches spec.py from this file and plan.py alike."""
    return spec.resolve_refs(node, schema, seen)


def contract_branch(schema: dict, branch: str) -> dict | None:
    """spec.py's; see there."""
    return spec.contract_branch(schema, branch)


def contract_branches(schema: dict) -> list[str]:
    """spec.py's; see there."""
    return spec.contract_branches(schema)


def sliceable() -> list[Path]:
    """The contracts this script slices, in the order a refusal offers them: what a delivery
    records, and what the project's own registry declares. Both are this script's to validate, so
    both are its to print — a registry is the artifact a person authors by hand, and what
    `commands[]` or a rule may declare is otherwise held only in a file under the plugin's own
    `schemas/`, which a person with the question would have to know was there."""
    return [DELIVERY_CONTRACT, STANDARD_CONTRACT]


def print_contract_index() -> int:
    """Every branch `--contract` answers for, by the contract it belongs to. A caller who knows
    the flag exists and not the names is the ordinary case, and a refusal is a poor way to learn
    them."""
    for path in sliceable():
        if not path.is_file():
            continue
        schema = json.loads(path.read_text(encoding="utf-8"))
        print(f"{schema.get('title', path.name)}  [{path.name}]")
        print(f"  {', '.join(contract_branches(schema))}")
    print("\nname one to print it whole, its `$ref`s resolved: deliver.py --contract <branch>")
    print("a plan node's contract is plan.py --contract")
    return 0


def print_contract_branch(schema_path: Path | None, branch: str) -> int:
    """`--contract`'s own body: find the contract that holds the branch, slice it, print the
    slice — or refuse, naming every branch each contract does answer for, because a refusal that
    only says "no" over a typo costs the same lookup twice.

    The branch is searched across the contracts this script owns rather than fixed to one, so a
    caller asking for `command` or `rule` reaches the registry's contract without having to know
    that a second schema exists. A name two of them held would be ambiguous, and none does —
    which is checked here rather than assumed."""
    paths = [schema_path] if schema_path is not None else sliceable()
    found = []
    for path in paths:
        if not path.is_file():
            continue
        schema = json.loads(path.read_text(encoding="utf-8"))
        sliced = contract_branch(schema, branch)
        if sliced is not None:
            found.append((path, sliced))
    if len(found) > 1:
        print(f"cannot run: {branch} is a branch of "
              f"{' and '.join(p.name for p, _ in found)}; the name is ambiguous and this script "
              f"will not pick one", file=sys.stderr)
        return CANNOT_RUN
    if not found:
        offered = "; ".join(f"{p.name}: {', '.join(contract_branches(json.loads(p.read_text(encoding='utf-8'))))}"
                            for p in paths if p.is_file())
        print(f"cannot run: {branch} is not a branch of any contract this script slices — "
              f"{offered}", file=sys.stderr)
        return CANNOT_RUN
    print(json.dumps(found[0][1], indent=2, ensure_ascii=False))
    return 0


@functools.lru_cache(maxsize=1)
def pass_names() -> tuple[str, ...]:
    """The passes a review answers for, read out of the contract rather than restated here. Read
    once: the file does not change under one invocation, and every caller wants the same list."""
    schema = json.loads(DELIVERY_CONTRACT.read_text(encoding="utf-8"))
    return tuple(schema["$defs"]["passName"]["enum"])


# The shape guard has one home, in spec.py: a list field read defensively, so that a string
# where a list belongs reports once from the schema instead of once per character.
listed = spec.listed


def texts(entries: list, field: str) -> list[str]:
    """The string values one field carries across a list of mappings, read defensively."""
    return [e[field] for e in entries
            if isinstance(e, dict) and isinstance(e.get(field), str)]


def ran_passes(front: dict, names: list[str]) -> set[str]:
    """The passes a review recorded as having run: an entry naming no missing input."""
    return {e["pass"] for e in listed(front, "passes")
            if isinstance(e, dict) and e.get("pass") in names and "missing" not in e}


def review_problems(front: dict, names: list[str]) -> list[str]:
    """One review against itself: the passes are total, and every field that depends on a pass
    having run agrees with whether it ran. A review reported as clean over a pass that never ran
    is the failure these checks refuse."""
    problems: list[str] = []
    entries = [e for e in listed(front, "passes") if isinstance(e, dict)]
    declared = [e["pass"] for e in entries if isinstance(e.get("pass"), str)]
    for name in names:
        if declared.count(name) == 0:
            problems.append(f"passes names no entry for `{name}`; every pass is answered for, "
                            f"and one that did not run says which input was missing")
        elif declared.count(name) > 1:
            problems.append(f"passes names `{name}` {declared.count(name)} times; "
                            f"a review records one answer per pass")

    ran = ran_passes(front, names)
    reviewed = [p for p in listed(front, "reviewed") if isinstance(p, str)]
    for index, finding in enumerate(listed(front, "findings")):
        if not isinstance(finding, dict) or not isinstance(finding.get("pass"), str):
            continue  # the schema already reported the shape
        name = finding["pass"]
        if name in names and name not in ran:
            problems.append(f"findings[{index}] is attributed to `{name}`, which did not run; "
                            f"a pass that did not run found nothing")
        # A pass that scans the file set is held to it. The failures pass is not: its subject is a
        # captured run, and a change breaks tests it never touched.
        if (name != "failures" and isinstance(finding.get("file"), str)
                and finding["file"] not in reviewed):
            problems.append(f"findings[{index}] is in {finding['file']}, which `reviewed` does "
                            f"not list; a finding outside the file set is a finding over "
                            f"something nobody said was under review")
        # Each of these fields belongs to exactly one pass, and both halves are held: a pass that
        # states nothing where its own field is required, and a pass that states another's.
        for field, owner, absent, foreign in (
                ("cause", "failures",
                 "a failure with no cause named is a failure nobody read",
                 "cause explains why a captured run failed and nothing else"),
                ("cites", "standard",
                 "a finding citing no rule is taste with a location attached",
                 "only a rule of the project's standard is cited, and only that pass reads one")):
            if name == owner and field not in finding:
                problems.append(f"findings[{index}] belongs to the {owner} pass and states no "
                                f"`{field}`; {absent}")
            if name != owner and field in finding:
                problems.append(f"findings[{index}] states `{field}` outside the {owner} pass; "
                                f"{foreign}")
        # `kind` is the conformance pass's and only one half is held: a conformance finding
        # without it is a record written before the field reached the contract, and
        # `--findings` counts those apart rather than this refusing the root that holds them.
        if name != "conformance" and "kind" in finding:
            problems.append(f"findings[{index}] states `kind` outside the conformance pass; kind "
                            f"says which question a conformance judge answered and nothing else")

    for field, name, want in (("coverage", "coverage", "the criteria it paired with tests"),
                              ("run", "failures", "the captured run it read"),
                              ("failures_counted", "failures",
                               "how many failures the run reported"),
                              ("standard", "standard",
                               "the standard it read and the rules that were in scope")):
        # `run` is the one field a pass that did not run may hold: a run that passed is
        # recorded as evidence and read by no pass, and `run_problems` holds the outcome to
        # the entry — a run that did not pass is a failures pass that ran.
        if field in front and name not in ran and field != "run":
            problems.append(f"`{field}` is present and the {name} pass did not run; "
                            f"a pass that did not run holds {want} over nothing")
        if field not in front and name in ran:
            problems.append(f"the {name} pass ran and `{field}` is absent; a pass that ran "
                            f"records {want}")

    # One direction only. `unpaired` present while the pass did not run is a claim about a reading
    # nobody made; `unpaired` absent while the pass ran is every review written under an earlier
    # version of this contract, which `unread_unpaired()` says as a receipt rather than refusing the root that
    # holds it.
    if "unpaired" in front and "coverage" not in ran:
        problems.append("`unpaired` is present and the coverage pass did not run; a pass that did "
                        "not run read no test for what no criterion derives")

    if "coverage" in ran and not listed(front, "tasks"):
        problems.append("the coverage pass ran and this review names no task; the criteria it "
                        "pairs tests with are the tasks', and without them it would be pairing "
                        "tests with criteria nobody wrote")

    counted = front.get("failures_counted")
    if isinstance(counted, int) and not isinstance(counted, bool):
        recorded = sum(1 for f in listed(front, "findings")
                       if isinstance(f, dict) and f.get("pass") == "failures")
        if counted != recorded:
            problems.append(f"failures_counted is {counted} and the failures pass recorded "
                            f"{recorded} finding(s); the two disagreeing is how a failure goes "
                            f"unexamined while the record still looks complete — read the run "
                            f"again and find out which is wrong, never lower the count or drop "
                            f"a finding to make the two agree")
    return problems


def standard_contract() -> Draft202012Validator:
    """The validator for a project's own standard. The registry is the project's artifact, so this
    framework holds it to a contract and authors none of its content."""
    if not STANDARD_CONTRACT.is_file():
        raise FileNotFoundError(
            f"{STANDARD_CONTRACT} is missing; a standard cannot be validated without it")
    return Draft202012Validator(json.loads(STANDARD_CONTRACT.read_text(encoding="utf-8")))


def load_standard(path: Path, validator) -> tuple[dict | None, list[str]]:
    """One standard, read and held to its contract. Returns nothing usable while it has problems:
    a review is never checked against a registry that does not hold together.

    Memoised on the resolved path for the length of one invocation: N records pinning one registry
    were N file reads and N full schema validations of the same bytes, and a file cannot change
    under a run that already refuses to write over a tree it did not read."""
    key = str(path.resolve()) if path.exists() else str(path)
    hit = _STANDARDS.get(key)
    if hit is not None:
        return hit
    found = _read_standard(path, validator)
    _STANDARDS[key] = found
    return found


_STANDARDS: dict[str, tuple[dict | None, list[str]]] = {}


def _read_standard(path: Path, validator) -> tuple[dict | None, list[str]]:
    """`load_standard` without the memo — the read itself."""
    if not path.is_file():
        return None, [f"{path} does not exist"]
    try:
        data = spec.load_yaml(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as broken:
        return None, [f"{path} cannot be read: {broken}"]
    if not isinstance(data, dict):
        return None, [f"{path} is a {type(data).__name__}, not a mapping"]

    problems = []
    for error in sorted(validator.iter_errors(data), key=str):
        where = ".".join(str(part) for part in error.absolute_path) or "the standard"
        problems.append(f"{where}: {error.message}")
    ids = [r["id"] for r in listed(data, "rules")
           if isinstance(r, dict) and isinstance(r.get("id"), str)]
    for value in sorted({i for i in ids if ids.count(i) > 1}):
        problems.append(f"declares `{value}` {ids.count(value)} times; two rules under one id "
                        f"cannot be told apart by the finding that cites it")
    for rule in listed(data, "rules"):
        if isinstance(rule, dict) and rule.get("decided_by") == "reading" and "tool" in rule:
            problems.append(f"{rule.get('id')} is decided by reading and names the tool "
                            f"`{rule['tool']}`; a rule is one or the other, and a rule a tool "
                            f"decides is not a review's to read")
    for field in ("presupposes", "dependencies"):
        for index, entry in enumerate(listed(data, field)):
            if not isinstance(entry, dict):
                continue
            for cited in listed(entry, "rules"):
                if isinstance(cited, str) and cited not in ids:
                    problems.append(f"{field}[{index}] names {cited}, which this registry does "
                                    f"not declare; naming a rule is how an entry says what it "
                                    f"costs, and one citing nothing that resolves is a cost "
                                    f"nobody can weigh")
    problems += command_problems(data) + package_problems(data)
    return (None if problems else data), problems


def seen_at_outside(seen_at: str) -> bool:
    """Whether a `seen_at` names a path outside the project's own tree: absolute, or climbing out
    of it with `..`. Read as the path it is, on either separator, because the registry is written
    on one machine and read on another. Decidable with no tree, so it is the one half of the
    report a registry gets without `--against`."""
    spelled = seen_at.strip()
    return (spelled.startswith(("/", "\\")) or bool(re.match(r"^[A-Za-z]:", spelled))
            or ".." in re.split(r"[\\/]", spelled))


SEEN_AT_NAMED = 8


def file_held(tree: Path, relative: str) -> bool:
    """Whether the tree holds a file at a path. A name the filesystem refuses outright — a
    `seen_at` written as prose runs past its limit — is a name no file answers to."""
    try:
        return (tree / relative).is_file()
    except OSError:
        return False


def seen_at_named(data: dict) -> list[tuple[str, str]]:
    return [(rule["id"], rule["seen_at"]) for rule in listed(data, "rules")
            if isinstance(rule, dict) and isinstance(rule.get("id"), str)
            and isinstance(rule.get("seen_at"), str)]


def seen_at_outside_report(data: dict) -> str | None:
    """«A check of the registry reports how many of its `seen_at` paths are absolute or climb out
    of the tree with `..`, and refuses nothing» (SPEC-007 R9). One line, silent where none is."""
    named = seen_at_named(data)
    outside = [rule_id for rule_id, at in named if seen_at_outside(at)]
    if not outside:
        return None
    shown = ", ".join(outside[:SEEN_AT_NAMED])
    more = f", and {len(outside) - SEEN_AT_NAMED} more" if len(outside) > SEEN_AT_NAMED else ""
    return (f"  {len(outside)} of {len(named)} seen_at path(s) are absolute or climb out of the "
            f"tree: {shown}{more}")


def seen_at_report(data: dict, tree: Path) -> str | None:
    """«A check of the registry against a tree reports how many of the paths it names the tree
    holds no file at, and refuses nothing, because a standard is written before the code its rules
    will govern» (SPEC-007 R9). A path outside the tree is counted by the line above and not here,
    so one rule is never counted twice. One line, silent where every path stands."""
    named = seen_at_named(data)
    gone = [rule_id for rule_id, at in named
            if not seen_at_outside(at) and not file_held(tree, at.strip())]
    if not gone:
        return None
    shown = ", ".join(gone[:SEEN_AT_NAMED])
    more = f", and {len(gone) - SEEN_AT_NAMED} more" if len(gone) > SEEN_AT_NAMED else ""
    return (f"  {len(gone)} of {len(named)} seen_at path(s) name nothing {tree} holds: "
            f"{shown}{more}")


def command_problems(data: dict) -> list[str]:
    """One registry's commands, against itself and against the rules that expect them. The join is
    the step name: a rule says a tool decides it, a command says how that tool is run, and
    `bin/run.py` records the outcome under the same name. A registry that declares no command at
    all is held to none of this — it behaves the way every registry did before the field, with
    nothing running on its own and a review saying which rules went unanswered."""
    problems: list[str] = []
    entries = [c for c in listed(data, "commands") if isinstance(c, dict)]
    if not entries:
        return problems

    names = [c["step"] for c in entries if isinstance(c.get("step"), str)]
    for value in sorted({n for n in names if names.count(n) > 1}):
        problems.append(f"declares the step `{value}` {names.count(value)} times; a run records "
                        f"one outcome per step, and two commands under one name cannot both be it")

    for role in ("prepare", "install", "suite"):
        carrying = [c["step"] for c in entries if c.get("role") == role
                    and isinstance(c.get("step"), str)]
        if len(carrying) > 1:
            problems.append(f"{', '.join(sorted(carrying))} all carry the role `{role}`; a "
                            f"delivery runs one of them at a named moment, and which one is not "
                            f"something a caller may pick")

    declared = set(names)
    fixing = {c["step"] for c in entries if c.get("role") == "fix" and isinstance(c.get("step"), str)}
    for rule in listed(data, "rules"):
        if not isinstance(rule, dict) or not isinstance(rule.get("tool"), str):
            continue
        if rule["tool"] not in declared:
            problems.append(f"{rule.get('id')} says the step `{rule['tool']}` decides it, and this "
                            f"registry declares no such command; a rule declared mechanical with "
                            f"nothing named to decide it is a rule nobody applies, which is worse "
                            f"than one nobody wrote")
        elif rule["tool"] in fixing:
            problems.append(f"{rule.get('id')} says the step `{rule['tool']}` decides it, and that "
                            f"step's role is `fix`: «it decides no rule» (SPEC-007 R5) — a step "
                            f"that rewrites the tree exits 0 over whatever it rewrote, so name the "
                            f"check that holds the form instead")

    return problems


def package_problems(data: dict) -> list[str]:
    """One registry's authorized packages, against themselves. Checked whether or not the registry
    declares a command, because the list is an allowlist first and an install second: a name
    written twice is a record that resolves against one of two entries with no way to say which."""
    packages = [d["package"] for d in listed(data, "dependencies")
                if isinstance(d, dict) and isinstance(d.get("package"), str)]
    return [f"authorizes `{value}` {packages.count(value)} times; a record naming it resolves "
            f"against one entry, and two cannot both be the reason it was admitted"
            for value in sorted({p for p in packages if packages.count(p) > 1})]


def pin_of(path: Path) -> str:
    """The pin of a file's bytes, computable by hand as `sha256sum <path>`."""
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def in_scope(rule: dict, paths: list[str]) -> bool:
    return any(project.reaches(scope, path)
               for scope in listed(rule, "applies_to") for path in paths)


def standard_of(nid: str | None, front: dict, target: Path,
                validator) -> tuple[dict | None, str | None, list[str]]:
    """The standard a record read, from the project's own path in the target source root. The pin
    is a citation of what was read when the record was written — not a standing guarantee this
    resolves: «A pin is a citation of what the record read, and it is never compared with the
    registry as it stands to refuse the record» (SPEC-007 R3), like a task's `implements`, so a
    project free to evolve its own registry cannot retroactively invalidate every record written
    against an earlier version of it. The one thing comparing the pin to the file as it stands
    decides is which steps the record owes a run of — `registry_moved`, read by
    `owed_run_problems`. A citation that no longer resolves is reported on its own terms — the
    registry moved on, in a way this script does not diagnose further."""
    declared = front.get("standard")
    if not isinstance(declared, dict) or not isinstance(declared.get("at"), str):
        return None, None, []  # the schema already reported the shape

    at = declared["at"]
    if Path(at).is_absolute():
        # The schema anchors this path inside the target (`^[^/]`); joining an absolute one wins
        # the join outright, so a record that already failed its contract would send this script
        # reading a file anywhere on the machine.
        return None, at, [f"{f'{nid}: ' if nid else ''}{at} is absolute; a standard is read "
                          f"from inside {target}"]
    path = target / at
    lead = f"{nid}: " if nid else ""
    if not path.is_file():
        # The commonest wrong spelling is the right path under the wrong anchor: a record that
        # wrote the path from the repository root while the rule reads it from the target source
        # root. A bare "does not exist" sends each occurrence into its own fix-and-rerun
        # cycle — so the refusal hands the corrected spelling,
        # found by walking the target's ancestors, and ends the class in one cycle.
        for ancestor in target.resolve().parents:
            candidate = ancestor / at
            if candidate.is_file():
                corrected = Path(os.path.relpath(candidate, target.resolve())).as_posix()
                return None, at, [
                    f"{lead}{at}: does not resolve inside {target}; a record spells the "
                    f"standard's path relative to the target source root, never to the "
                    f"repository around it. The file stands at {candidate} — from the target "
                    f"that is spelled `{corrected}`"]
    data, found = load_standard(path, validator)
    return data, at, [f"{lead}{at}: {p}" for p in found]


def registry_moved(front: dict, target: Path) -> bool:
    """Whether the registry a record pins has changed since the record was written: the pin the
    record carries is not the pin of the file as it stands. A record that pins nothing, or a
    file that is not there, has not moved — the shape checks and `standard_of` report those."""
    declared = front.get("standard")
    if not isinstance(declared, dict) or not isinstance(declared.get("at"), str) \
            or not isinstance(declared.get("pin"), str) or Path(declared["at"]).is_absolute():
        return False
    path = target / declared["at"]
    return path.is_file() and pin_of(path) != declared["pin"]


def target_roots(target: Path) -> tuple[dict[str, Path], str | None]:
    """Every target source root the project declares, by key, read from `siegard.json` beside
    the trace — the same file `trace.py` reads `edits_freely` and `targets` from, for the same
    reason: which roots a project has is the consumer's declaration, not an invocation's. A record
    names its root by key, and this is the one place a key resolves."""
    home = project.toplevel_of(target)
    declared_at = home / "siegard.json"
    if not declared_at.is_file():
        return {}, (f"no project file at {declared_at}; every record names its target by the key "
                    f"`targets` declares there, and nothing else resolves one")
    try:
        declared = json.loads(declared_at.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as broken:
        return {}, f"{declared_at} cannot be read: {broken}"
    targets = declared.get("targets") if isinstance(declared, dict) else None
    if not isinstance(targets, dict) or not targets:
        return {}, f"{declared_at} declares no targets, so no record's target resolves"
    return {key: home / path for key, path in targets.items() if isinstance(path, str)}, None


def anchor_of(nid: str, front: dict, roots: dict[str, Path]) -> tuple[Path | None, list[str]]:
    """The target source root this record's paths are anchored at, by the key it names."""
    key = front.get("target")
    if not isinstance(key, str):
        return None, []  # the schema already reported the shape
    if key not in roots:
        return None, [f"{nid}: names target {key}, which siegard.json's `targets` does not "
                      f"declare (declared: {', '.join(sorted(roots)) or 'none'})"]
    return roots[key], []


def rules_of(data: dict) -> dict[str, dict]:
    return {r["id"]: r for r in listed(data, "rules")
            if isinstance(r, dict) and isinstance(r.get("id"), str)}


def read_run(record: Path, where: str) -> tuple[dict | None, str | None]:
    """One captured run.json, read and shaped, or the problem that says why it could not be.
    Exactly one of the two is set — three callers open this file for three different questions,
    and a guard added to one of them was never reaching the other two."""
    try:
        captured = json.loads(record.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as broken:
        return None, f"{where}/run.json cannot be read: {broken}"
    if not isinstance(captured, dict):
        return None, f"{where}/run.json is not a mapping"
    return captured, None


def record_run_problems(nid: str, front: dict, root: Path) -> list[str]:
    """One record that wrote something, against the run it points at. A record and its run are one
    act: the run is what the delivery saw before it wrote, so a record over a run that did not pass
    claims what the run denied. It is the exact mirror of `run_problems`, which refuses a review's
    run that passed — there, a green run is a diagnosis nobody should have asked for; here, a red
    one is a delivery that should not exist. The failure is not erased by either: the run that
    failed keeps its directory, and `bin/run.py` refuses to let any later run take its name."""
    where = front.get("run")
    if not isinstance(where, str):
        return []
    if Path(where).is_absolute():
        # The schema pins this to `run/<slug>`; an absolute value wins the join and would send
        # the read outside the delivery root the invocation named.
        return [f"{nid}: run names {where}, which is absolute; a run sits under {root}"]
    record = root / where / "run.json"
    if not record.is_file():
        return [f"{nid}: run names {where}, which holds no run.json; the runner writes one for "
                f"every run, so a directory without it is not a run this framework captured"]
    captured, unreadable = read_run(record, where)
    if captured is None:
        return [f"{nid}: {unreadable}"]
    if captured.get("outcome") != "passed":
        failed = captured.get("failed_step")
        return [f"{nid}: {where} ended `{captured.get('outcome')}` at the step `{failed}`, and "
                f"this record was written anyway; what a record says was delivered is what the "
                f"run it points at showed, and this one showed the opposite — fix what failed and "
                f"run again under a name of its own, or leave the record unwritten"]
    return []


def record_standard_problems(nid: str, front: dict, root: Path, target: Path, validator,
                             tfront: dict) -> list[str]:
    """Every rule a record that wrote something says it departed from — an implementation or a
    proof alike — resolved against the standard it names, plus every package it says it installed
    and whether the run its kind owes was captured at all. Unlike a review's citation a departure
    may name a rule a tool decides: a record obeys the whole standard, and departing from a rule
    the compiler owns is a real departure that the run will show. The validator holds the citation
    and says nothing about whether departing was right, which is a reader's to judge."""
    data, at, problems = standard_of(nid, front, target, validator)
    if data is None:
        return problems
    rules = rules_of(data)
    problems += installed_problems(nid, front, data, at)
    problems += owed_run_problems(nid, front, data, at, root, tfront, target)

    for index, entry in enumerate(listed(front, "divergences")):
        if not isinstance(entry, dict) or not isinstance(entry.get("cites"), str):
            continue  # reported by the shape checks, or a departure from something else
        cited, where = entry["cites"], entry.get("file")
        rule = rules.get(cited)
        if rule is None:
            problems.append(f"{nid}: divergences[{index}] cites {cited}, which {at} does not "
                            f"declare")
        elif isinstance(where, str) and not in_scope(rule, [where]):
            problems.append(f"{nid}: divergences[{index}] cites {cited} against {where}, which "
                            f"that rule's scope does not reach")
    return problems


def installed_problems(nid: str, front: dict, data: dict, at: str) -> list[str]:
    """Every package a record says it installed, against the list its standard authorizes. The
    list is where a person's approval of a package lives — the only place it survives the session it
    was given in — so a delivery that could install past it would make the approval decorative.
    The check is over names and never over a manifest: reading one would be reading a stack this
    framework ships no knowledge of."""
    authorized = {d["package"] for d in listed(data, "dependencies")
                  if isinstance(d, dict) and isinstance(d.get("package"), str)}
    return [f"{nid}: installed names {package}, which {at} does not authorize; a package this "
            f"registry has not admitted is one nobody approved, and the approval that admits it is "
            f"the registry gaining an entry — not an answer given while it was being installed"
            for package in listed(front, "installed")
            if isinstance(package, str) and package not in authorized]


def steps_that_passed(root: Path, where: str) -> dict[str, dict] | None:
    """The steps one captured run recorded as passed, by name, each with what the runner wrote of
    it — the command it ran above all — or `None` where the run cannot be read at all. The `None`
    matters: `record_run_problems` already refuses a record whose run holds no run.json or will
    not parse, and a second refusal here would name one missing file twice."""
    captured, _ = read_run(root / where / "run.json", where)
    return None if captured is None else passed_steps_of(captured)


def passed_steps_of(captured: dict) -> dict[str, dict]:
    return {step["name"]: step for step in listed(captured, "steps")
            if isinstance(step, dict) and isinstance(step.get("name"), str)
            and step.get("outcome") == "passed"}


def normalised(command: str) -> str:
    """One command line as `bin/run.py` records it: split by the shell's own rules and joined
    back, so a quoting difference between the registry's spelling and the runner's is not a
    different command. A line the shell cannot split is compared as written."""
    try:
        return shlex.join(shlex.split(command))
    except ValueError:
        return command


def within_project(target: Path) -> Path | None:
    """The target source root's path inside its project — relative to the git toplevel — or
    `None` where the target is the toplevel itself, which has no path within it to hold a
    working directory to."""
    home = project.toplevel_of(target)
    try:
        relative = target.resolve().relative_to(home.resolve())
    except ValueError:
        return None
    return None if relative == Path(".") else relative


def ran_in_target(cwd: str, target: Path) -> bool:
    """Whether a run's working directory is the target source root: the root itself, or the same
    path within the project under another checkout of it — a git worktree carries the whole tree
    at another toplevel, and a run captured there ran in the target as much as one captured
    here. A target that is its project's whole tree is held to itself alone, because no path
    within the project remains to compare, and a run anywhere would match it."""
    where = Path(cwd).resolve()
    if where == target.resolve():
        return True
    inside = within_project(target)
    if inside is None:
        return False
    parts = inside.parts
    return len(where.parts) > len(parts) and where.parts[-len(parts):] == parts


def held_run_problems(nid: str, where: str, owed: list[dict], at: str, root: Path,
                      target: Path, moved: bool = False) -> list[str]:
    """One captured run against the registry's steps it owes: each step that passed did so under
    the command the registry declares for that name, and the whole run was in the target source
    root. Whether every owed step passed is the coverage check's, stated once there. A step the
    caller added beyond the registry is not held: the registry says what must run, not what may.

    The name is the join and never the whole of it. A run recording `lint` as passed says a step
    called `lint` exited 0; what the rule `lint` decides needs is the registry's `lint` to have
    exited 0, and the only thing that ties the two is the command string the runner wrote beside
    the outcome. A run from another directory is the same gap one level up: the registry's
    commands are stated against the target source root, and a step run from anywhere else
    reports on a tree nobody delivered into.

    A registry that `moved` since the record was written holds no command of it: «A record owes a
    run of the steps the registry it pins declared, and nothing of a registry that moved since»
    (SPEC-007 R3). The file as it stands is not the version the run was composed from, and no
    other version is on disk to hold it to. The directory is held regardless — it is the
    target's, and no registry moves it."""
    captured, _ = read_run(root / where / "run.json", where)
    if captured is None:
        return []  # record_run_problems and run_problems name the run that cannot be read
    passed = passed_steps_of(captured)
    found: list[str] = []
    for command in [] if moved else owed:
        name, declared = command.get("step"), command.get("command")
        step = passed.get(name)
        if step is None or not isinstance(declared, str):
            continue  # a step that did not pass is the coverage refusal's, stated once
        ran = step.get("command")
        if isinstance(ran, str) and normalised(ran) != normalised(declared):
            found.append(f"{nid}: run {where} step {name} ran `{ran}` where the registry "
                         f"declares `{declared}`; a step is held to the command {at} declares "
                         f"under its name, because the name alone is what a rule's `tool` "
                         f"resolves to and a different command under it decided nothing that "
                         f"rule states")
    cwd = captured.get("cwd")
    if isinstance(cwd, str) and not ran_in_target(cwd, target):
        found.append(f"{nid}: run {where} ran in {cwd}, not the target {target}; the registry's "
                     f"commands are stated against the target source root, and a run from "
                     f"anywhere else reports on a tree this record did not deliver into")
    return found


def run_holding_problems(nodes: dict[str, dict], plan_nodes: dict[str, dict], root: Path,
                         roots: dict[str, Path], validator) -> list[str]:
    """Every record's run against the registry's commands and the target, through
    `held_run_problems`: a paired record over the steps its kind owes, a review over every step
    the registry declares but `prepare`. Held here, beside the coverage check rather than inside
    it, because the module docstring receipts this finding over a closed plan and refuses it
    over a live one, and the one place that knows which is `cross_problems`."""
    problems: list[str] = []
    for nid in sorted(nodes):
        node, front = nodes[nid], nodes[nid]["front"]
        where = front.get("run")
        if not isinstance(where, str) or Path(where).is_absolute():
            continue
        anchor, _ = anchor_of(nid, front, roots)
        if anchor is None:
            continue
        data, at, _ = standard_of(nid, front, anchor, validator)
        if data is None:
            continue
        task = task_of(nid)
        if node["kind"] == "review":
            owed = phase_steps([c for c in listed(data, "commands") if isinstance(c, dict)],
                               "suite")
        elif task in plan_nodes and plan_nodes[task]["kind"] == "task":
            owed = owed_steps(front, data, plan_nodes[task]["front"])
        else:
            continue
        if owed and (root / where / "run.json").is_file():
            problems += held_run_problems(nid, where, owed, at, root, anchor,
                                          registry_moved(front, anchor))
    return problems


def substrate_only(front: dict, tfront: dict, data: dict) -> bool:
    """Whether this record delivered the substrate and nothing any rule can reach.

    Two conditions, and neither alone is enough. The task declares `produces` — the same field,
    read the same way, that exempts it from the substrate check at the plan gate and at the situate
    step: the task building the artifacts every rule needs is the one task their absence cannot
    stop, and with no exemption nothing could ever build them. And nothing this record wrote sits in
    the scope of any rule the registry declares, which is what makes the other steps vacuous rather
    than merely inconvenient — a step decides a rule over a file, and there is no such file yet.

    The second condition is what keeps the first from being a licence. A task may declare `produces`
    and also write source, and source is not exempt from the steps that decide the rules reaching
    it. For a genuine substrate the condition holds by construction: `presupposes` exists for the
    artifacts no rule can ask for, a scope names a directory and an ending, and a path at the root
    of the tree has no separator to match one. So this refuses nothing anybody meant to write."""
    if not listed(tfront, "produces"):
        return False
    written, _ = wrote(front)
    return not any(in_scope(rule, sorted(written))
                   for rule in listed(data, "rules") if isinstance(rule, dict))


def phase_steps(commands: list[dict], phase: str) -> list[dict]:
    """The commands one phase of a delivery runs, in the order it runs them: the install first,
    because nothing reads a package before the install made it real, and the suite last and only
    in the suite phase, because it is held back until the tests exist. `setup` is the install
    alone — the whole of what runs before an implementer is spawned, and the whole of what a task
    `substrate_only` holds ever runs. One selection with two readers, on purpose: `check_standard`
    prints each phase composed for `bin/run.py`, and `owed_run_problems` holds the captured run
    to the same list — what a caller was handed to run and what the validator says was owed
    cannot drift apart while both are this function. `prepare` carries neither reader: it runs
    once per worktree, not once per task, so no phase here selects it and no delivery is held to
    having run it.

    A `fix` step runs right after the install, before every check, in the build and the suite —
    «a delivery runs every such step after the install and before every check, in its build and
    its suite alike, and owes it as it owes a check; it runs neither at setup nor in a review's or
    a reconciliation's run» (SPEC-007 R5). `review` is the suite without it: a review reads the
    tree a delivery left and writes nothing into it."""
    install = [c for c in commands if c.get("role") == "install"]
    fix = [c for c in commands if c.get("role") == "fix"]
    middle = [c for c in commands if c.get("role") not in ("prepare", "install", "fix", "suite")]
    suite = [c for c in commands if c.get("role") == "suite"]
    if phase == "setup":
        return install
    if phase == "build":
        return install + fix + middle
    if phase == "review":
        return install + middle + suite
    return install + fix + middle + suite


def owed_steps(front: dict, data: dict, tfront: dict) -> list[dict]:
    """The registry's steps one record owes a run of. What each kind owes differs because of when
    it is written — an implementation is written before any test exists, so it owes the checks
    that do not need one; a proof is written after, so it owes them all. One exemption, and it is
    `substrate_only`'s. It is an implementation's alone: a proof exists because tests exist, and
    a suite held back is the one thing a proof is for."""
    commands = [c for c in listed(data, "commands") if isinstance(c, dict)]
    kind = "proof" if "tests" in front else "implementation"
    owed = phase_steps(commands, "suite" if kind == "proof" else "build")
    if kind == "implementation" and substrate_only(front, tfront, data):
        owed = phase_steps(commands, "setup")
    return owed


def owed_run_problems(nid: str, front: dict, data: dict, at: str, root: Path,
                      tfront: dict, target: Path) -> list[str]:
    """Whether a record captured the run its kind owes, and whether that run covered it — every
    owed step passed. A registry declaring how the project is installed and checked is a registry
    whose delivery could be run, and a delivery that could be run and was not is the state this
    whole arrangement exists to end: source handed over having never been executed, with every
    rule a tool decides unanswered by anything.

    Presence is not the whole question: a record pointing at a run of one step out of four is the
    same source nobody executed, declared executed. Nor is the step's name: a run whose `lint`
    passed under a command that is not the registry's `lint` decided nothing that rule states,
    and a run from another directory decided it over another tree. `held_run_problems` holds
    those two, for a delivery's run and a review's alike.

    One record owes nothing here: one whose registry moved since it was written. The pin is a
    citation of what the record read, and the steps that version declared are the steps the
    record was held to; the file as it stands may declare more, and «a step declared after a
    record was written is owed by the records written after it» (SPEC-007 R3). Holding the
    earlier records to it would refuse every record of a project the moment it declares how it
    is checked — the one declaration this arrangement exists to invite — and the project's only
    way past the refusal would be to withdraw the declaration. `standards_held` names the
    records that pin an earlier version, so the exemption is read and never silent."""
    owed = owed_steps(front, data, tfront)
    if not owed or registry_moved(front, target):
        return []

    named = ", ".join(str(c.get("step")) for c in owed)
    where = front.get("run")
    if not isinstance(where, str):
        return [f"{nid}: {at} declares the step(s) {named} and this record captured no run; a "
                f"delivery whose project could be installed and checked and was not is source "
                f"nobody executed, which is exactly what a record pointing at a green run says "
                f"did not happen"]

    passed = steps_that_passed(root, where)
    if passed is None:
        return []  # record_run_problems names the run that cannot be read
    missing = [str(c.get("step")) for c in owed if c.get("step") not in passed]
    if not missing:
        return []

    covered = f"passed only {', '.join(sorted(passed))}" if passed else "passed no step of it"
    said = (f"{nid}: {at} declares the step(s) {named} and {where} {covered}; nothing decided the "
            f"rules {', '.join(missing)} own. A delivery that ran a fraction of the checks its own "
            f"registry declares is the same source nobody executed — run them and point at that "
            f"run")
    if listed(tfront, "produces"):
        said += (f". This task declares `produces` and would owe the install alone, but it wrote a "
                 f"file a rule of {at} reaches: what builds the substrate is exempt, and the "
                 f"source written beside it is not")
    return [said]


RECONCILE_DIR = "siegard-reconcile"
TRACE_FILE = "siegard-trace.json"


def review_reconciliation_problems(nid: str, front: dict, target: Path) -> list[str]:
    """The join between a review and the reconciliation record its conformance pass folded.

    Over a traced target the conformance pass judges every node the trace binds to the reviewed
    files — the delivery's own and every other node's claim on the same file — and binds what
    cleared, so the delivery's bind is not the last word on a file other nodes still answer for.
    The record that justifies that bind lives under `siegard-reconcile/` at the target's git
    toplevel, and this field is how a review names it. The join is held only where the record
    claims the field: a review naming a record over a pass that did not run cites a judgment nobody
    made, a record that is not there justifies nothing, and the record's own file set must be the
    review's — a reconciliation over fewer files than the review read is a pass that skipped part
    of the change, and over more is a scope nobody stated. A review that names none is not
    refused: every review written under an earlier version of this contract names none, and a
    field that became required refuses a consumer's whole delivery root the day the framework
    updates. What such a
    review did — judge the plan's nodes alone and leave every other binding of its files as it
    stood — `unreconciled_reviews()` says as a receipt."""
    named = front.get("reconciliation")
    if named is None:
        return []
    ran = "conformance" in ran_passes(front, pass_names())
    if not ran:
        return [f"{nid}: `reconciliation` is present and the conformance pass did not run; the "
                f"record it names is that pass's own fold, and a pass that did not run folded "
                f"nothing"]
    if not isinstance(named, str):
        return []  # the schema already reported the shape
    home = project.toplevel_of(target)
    record = home / named
    if not record.is_file():
        return [f"{nid}: `reconciliation` names {named}, and {record} does not exist; the path "
                f"is spelled from the target's git toplevel, where {RECONCILE_DIR}/ sits"]
    front_of = spec.parse_node(record)[0]
    if not isinstance(front_of, dict):
        return [f"{nid}: `reconciliation` names {named}, which carries no frontmatter this can "
                f"read"]
    recorded = sorted({e["path"] for e in listed(front_of, "files")
                       if isinstance(e, dict) and isinstance(e.get("path"), str)})
    reviewed = sorted(p for p in listed(front, "reviewed") if isinstance(p, str))
    if recorded != reviewed:
        missing = sorted(set(reviewed) - set(recorded))
        stray = sorted(set(recorded) - set(reviewed))
        parts = []
        if missing:
            parts.append(f"{named} accounts for none of {', '.join(missing)}")
        if stray:
            parts.append(f"{named} accounts for {', '.join(stray)}, which `reviewed` does not "
                         f"list")
        return [f"{nid}: {'; '.join(parts)}; the conformance pass is staged over the review's "
                f"own file set, whole, and a record over a different set judged a different "
                f"change"]
    return []



def unread_unpaired(nodes: dict[str, dict]) -> list[str]:
    """The receipt for a review whose coverage pass ran and that records no `unpaired` list. A
    statement, never a refusal, on the same terms as `unreconciled_reviews()`: every review written
    under an earlier version of this contract records none, and a field that became required would refuse a
    consumer's whole delivery root the day the framework updates. What such a review did not do is
    read its test set in the other direction — «a test with no obligation is a proof of something
    nobody stated» (SPEC-004 R15) — so a test of that kind may stand in its set unnamed, and the
    next review over those files is where the reading is made."""
    names = pass_names()
    unread = sorted(nid for nid, node in nodes.items()
                    if node["kind"] == "review"
                    and "coverage" in ran_passes(node["front"], names)
                    and "unpaired" not in node["front"])
    return [f"{nid}: the coverage pass ran and the review records no `unpaired` list; it paired "
            f"criteria with tests and never read the set for tests no criterion derives, so one "
            f"proving a fact nobody stated may stand there unnamed"
            for nid in unread]


def unreconciled_reviews(nodes: dict[str, dict], target: Path) -> list[str]:
    """The receipt for a review whose conformance pass ran over a traced target and folded no
    record. A statement, never a refusal, on the same terms as the standards line: nothing here is
    wrong by the contract the record was written under — but each such review read the plan's
    nodes alone, and every other node bound to the files it reviewed still asserts the digest that
    was there before the delivery, which `trace.py --check` reports as `code` drift and only a
    `/reconcile` over those files now closes."""
    home = project.toplevel_of(target)
    if not (home / TRACE_FILE).is_file():
        return []
    names = pass_names()
    unfolded = sorted(nid for nid, node in nodes.items()
                      if node["kind"] == "review"
                      and "conformance" in ran_passes(node["front"], names)
                      and "reconciliation" not in node["front"])
    return [f"{nid}: the conformance pass ran over a traced target and names no reconciliation "
            f"record; it judged the plan's nodes alone, and every other binding of the files it "
            f"reviewed stands as it stood before the delivery — `trace.py --check` reports those "
            f"as `code` drift, and a /reconcile over those files is what closes them"
            for nid in unfolded]


def review_standard_problems(nid: str, front: dict, target: Path, validator) -> list[str]:
    """Every citation a review makes, resolved against the standard it names. A review may only cite
    a rule the standard leaves to a reading — judging one a tool decides exactly would re-decide it
    in a model at worse recall, and would make the tool's own findings look like opinions. Which
    rules were in scope is not read from the record: it is a function of this reference and
    `reviewed`, and both sit in this root. The run the registry's commands make the review owe is
    `review_run_problems`'."""
    data, at, problems = standard_of(nid, front, target, validator)
    if data is None:
        return problems
    rules = rules_of(data)

    for index, finding in enumerate(listed(front, "findings")):
        if not isinstance(finding, dict) or finding.get("pass") != "standard":
            continue
        cited, where = finding.get("cites"), finding.get("file")
        if not isinstance(cited, str):
            continue  # the schema already reported it
        rule = rules.get(cited)
        if rule is None:
            problems.append(f"{nid}: findings[{index}] cites {cited}, which {at} does not declare")
        elif rule.get("decided_by") != "reading":
            problems.append(f"{nid}: findings[{index}] cites {cited}, which {at} says a tool "
                            f"decides; a rule a linter or a compiler decides exactly runs as a "
                            f"step of the project's own suite, and what it finds arrives through "
                            f"the failures pass instead")
        elif isinstance(where, str) and not in_scope(rule, [where]):
            problems.append(f"{nid}: findings[{index}] cites {cited} against {where}, which that "
                            f"rule's scope does not reach")
    return problems


def review_run_problems(nid: str, front: dict, target: Path, validator, root: Path) -> list[str]:
    """The run a registry's commands make a review owe. A registry declaring commands is a registry
    whose review runs them over the whole change — the one run that exercises the union of every
    task under review, which no delivery's own run did — so a review naming no run over such a
    registry is a review that read the change and never built it. The run it names is held to
    every step the registry declares other than `prepare` and a `fix`, which a review never runs:
    a green run that skipped one proved nothing about the rules that step decides. A red run is
    held to what it ran, because the step it failed at is where the run stopped, and the failures
    pass is what reads it. The commands
    and the directory are `run_holding_problems`', for a review's run as for a delivery's. A
    registry that moved since the review was written owes it nothing, as `owed_run_problems`
    states for a delivery's record."""
    data, at, _ = standard_of(nid, front, target, validator)
    if data is None:
        return []  # review_standard_problems reports the registry that does not resolve
    owed = phase_steps([c for c in listed(data, "commands") if isinstance(c, dict)], "review")
    if not owed or registry_moved(front, target):
        return []
    named = ", ".join(str(c.get("step")) for c in owed)
    where = front.get("run")
    if not isinstance(where, str):
        return [f"{nid}: {at} declares the step(s) {named} and this review captured no run; the "
                f"review is the one run over the whole change, and a change reviewed without "
                f"being built is source nobody executed together — run them under this "
                f"review's name and point at that run"]
    if Path(where).is_absolute() or not (root / where / "run.json").is_file():
        return []  # run_problems names the run that is not there
    captured, _ = read_run(root / where / "run.json", where)
    if captured is None or captured.get("outcome") != "passed":
        return []
    passed = passed_steps_of(captured)
    missing = [str(c.get("step")) for c in owed if c.get("step") not in passed]
    if not missing:
        return []
    return [f"{nid}: {at} declares the step(s) {named} and {where} passed having run only "
            f"{', '.join(sorted(passed)) or 'none of them'}; nothing decided the rules "
            f"{', '.join(missing)} own, and a green run over a fraction of the registry is not "
            f"the change passing"]


def wrote(front: dict) -> tuple[set[str], str]:
    """Every path one record says it wrote, and the field that said so. An implementation writes
    `files`; a proof writes `tests`, and `files` for what it changed that holds no test. One
    expression serves either, so a departure is checked against the same rule whichever wrote it."""
    files = {f["path"] for f in listed(front, "files")
             if isinstance(f, dict) and isinstance(f.get("path"), str)}
    tests = {t["file"] for t in listed(front, "tests")
             if isinstance(t, dict) and isinstance(t.get("file"), str)}
    return (files | tests), ("files" if "files" in front else "tests")


def divergence_problems(front: dict) -> list[str]:
    """One record's disclosed departures, against itself. A departure names exactly one thing it
    departed from, and where a standard's rule is what it names, it says which file — so the
    citation can be checked against the scope the rule declares and a reader can open the place.
    Whether the departure was justified is nobody's here to decide."""
    problems: list[str] = []
    written, field = wrote(front)
    for index, entry in enumerate(listed(front, "divergences")):
        if not isinstance(entry, dict):
            continue  # the schema already reported the shape
        names_from, cites, where = "from" in entry, "cites" in entry, entry.get("file")
        if names_from and cites:
            problems.append(f"divergences[{index}] names both `from` and `cites`; one departure "
                            f"departs from one thing, and a rule of the standard is cited rather "
                            f"than described")
        elif not names_from and not cites:
            problems.append(f"divergences[{index}] names neither `from` nor `cites`; a departure "
                            f"from nothing stated is a departure nobody can pair with anything")
        if cites and not isinstance(where, str):
            problems.append(f"divergences[{index}] cites {entry['cites']} and names no `file`; a "
                            f"citation is checked against the scope its rule declares, and "
                            f"without a path there is nothing to check it against")
        if isinstance(where, str) and not cites:
            problems.append(f"divergences[{index}] names the file {where} and cites no rule; "
                            f"`file` locates a citation, and a departure described in prose is "
                            f"located in that prose")
        if isinstance(where, str) and where not in written:
            problems.append(f"divergences[{index}] names {where}, which `{field}` does not list; a "
                            f"departure sits in a file this record says it wrote")
        if cites and "standard" not in front:
            problems.append(f"divergences[{index}] cites {entry['cites']} and this record names no "
                            f"standard; a citation resolves against the standard the record names, "
                            f"and without one it names nothing")
    return problems


def node_problems(front, kind: str, validator, names: list[str]) -> list[str]:
    """Everything wrong with one delivery node on its own: the schema, applied as written, plus
    the contradictions a single file can hold."""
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

    for field, quoted in (("criteria", "criterion"), ("coverage", "criterion"),
                          ("nodes", "node")):
        seen = texts(listed(front, field), quoted)
        for value in sorted({v for v in seen if seen.count(v) > 1}):
            problems.append(f"{field} answers for `{value}` {seen.count(value)} times; "
                            f"a record answers each of them once")

    if kind == "review":
        problems.extend(review_problems(front, names))
    if kind in PAIRED:
        problems.extend(divergence_problems(front))
        if "installed" in front and "standard" not in front:
            problems.append("`installed` names packages and this record names no standard; what "
                            "authorizes a package is a registry's own list, and without one the "
                            "names resolve against nothing")
    return problems


def body_problems(body: str) -> list[str]:
    headings = spec.headings_of(body)
    if headings != HEADINGS:
        return [f"body headings are {headings if headings else 'absent'}; "
                f"every delivery node carries exactly {HEADINGS}"]
    return []


def notes_of(body: str) -> str:
    """The text under `## Notes`, the section a record explains itself in."""
    _, found, notes = body.partition(HEADINGS[-1])
    return notes if found else ""


def suite_rank(name: str) -> int:
    """The attempt a suite run's name carries: `<epic>-<slug>-suite` is the first, `-N` the Nth."""
    tail = name.rsplit("-suite", 1)[1]
    return int(tail[1:]) if tail else 1


def red_suite_runs(nid: str, root: Path, cited: str | None = None) -> list[str]:
    """Every run under the delivery root captured under this proof's suite name — `<epic>-<slug>-
    suite`, and the `-N` names a retry takes — whose outcome is not `passed`, as the runner named
    them. Read from the directory and never from a record, because the runs that failed are
    exactly the ones no record points at. Where the record cites one of those suite runs, only the
    attempts numbered before it are its to name: a red attempt numbered after it belongs to a
    later invocation, and the record that invocation writes names it."""
    _, epic, slug = nid.split("/")
    suite = re.compile(rf"^{re.escape(epic)}-{re.escape(slug)}-suite(-[0-9]+)?$")
    red: list[str] = []
    runs = root / RUN_DIR
    if not runs.is_dir():
        return red
    for directory in sorted(runs.iterdir()):
        if not suite.fullmatch(directory.name) or not (directory / "run.json").is_file():
            continue
        captured, _ = read_run(directory / "run.json", f"{RUN_DIR}/{directory.name}")
        if captured is not None and captured.get("outcome") != "passed":
            red.append(directory.name)
    cited_name = Path(cited).name if isinstance(cited, str) else None
    if cited_name is not None and suite.fullmatch(cited_name):
        red = [name for name in red if suite_rank(name) < suite_rank(cited_name)]
    return red


def red_run_problems(nid: str, body: str, root: Path, cited: str | None = None) -> list[str]:
    """A proof's `## Notes` against the red suite runs beside it. A suite that failed before it
    passed keeps every attempt's directory, and the proof names each red one with the cause its
    diagnosis returned — the diagnosis otherwise lives only in the conversation that made it,
    and a reader meeting three run directories beside one proof is owed the sentence that says
    why. Held as a substring of the section, so the run is named by its directory or by its
    `run/` path alike."""
    notes = notes_of(body)
    unnamed = [name for name in red_suite_runs(nid, root, cited) if name not in notes]
    if not unnamed:
        return []
    return [f"## Notes names none of {', '.join(f'{RUN_DIR}/{n}' for n in unnamed)}, which "
            f"ran this task's suite and did not pass; a proof names each red attempt with the "
            f"cause its diagnosis returned, one sentence per run, because the cause otherwise "
            f"lives in no file"]


def references(nid: str, front: dict, kind: str) -> list[tuple[str, str, str]]:
    """Every reference this node declares: (target, edge kind, locator). `implements` and
    `reviews` point at tasks of the plan, `proves` at the implementation this proof sits beside,
    and `encodes` at the specification nodes the source now holds a fact of. Read defensively, because
    this also runs over nodes the schema has already reported."""
    refs: list[tuple[str, str, str]] = []
    if kind == "implementation":
        refs.append((task_of(nid), "implements", "the path"))
        for index, entry in enumerate(listed(front, "nodes")):
            if isinstance(entry, dict) and isinstance(entry.get("node"), str) \
                    and entry.get("encoded_at"):
                refs.append((entry["node"], "encodes", f"nodes[{index}]"))
    if kind == "proof":
        refs.append((f"implementation/{nid.split('/', 1)[1]}", "proves", "the path"))
    if kind == "review":
        for index, target in enumerate(listed(front, "tasks")):
            if isinstance(target, str):
                refs.append((target, "reviews", f"tasks[{index}]"))
    return refs


def settled_tasks(nodes: dict[str, dict], plan_nodes: dict[str, dict], roots: dict[str, Path],
                  validator) -> set[str]:
    """Every task a dependent may build on: delivered, and either proven or delivered as the
    substrate alone. A dependency is what has to stand first, and an implementation record
    without its proof is source nobody executed under a record saying it stands — a dependent
    written over it builds on a claim. The substrate is the one exemption, and it is
    `substrate_only`'s: what builds the artifacts every rule needs wrote nothing a test can
    reach, and holding it to a proof would hold it to a suite the registry held back."""
    proven = {task_of(nid) for nid, node in nodes.items() if node["kind"] == "proof"}
    settled: set[str] = set()
    for nid in sorted(nodes):
        node = nodes[nid]
        if node["kind"] != "implementation":
            continue
        task = task_of(nid)
        if task in proven:
            settled.add(task)
            continue
        planned = plan_nodes.get(task)
        if planned is None or planned["kind"] != "task":
            continue
        anchor, _ = anchor_of(nid, node["front"], roots)
        data = None
        if anchor is not None:
            data, _, _ = standard_of(nid, node["front"], anchor, validator)
        if substrate_only(node["front"], planned["front"], data or {}):
            settled.add(task)
    return settled


def unproven_dependency_problems(nid: str, tfront: dict, delivered: set[str],
                                 settled: set[str]) -> list[str]:
    """Every dependency this record's task builds on that is delivered and not settled — an
    implementation record with no proof beside it, over a task that did not deliver the
    substrate alone. Beside `implementation_problems` rather than in it because the module
    docstring receipts this over a closed plan and refuses it over a live one."""
    return [f"{nid}: the task declares it builds on {target}, which is implemented and no proof "
            f"record holds up; a dependency is delivered and proven before anything builds on "
            f"it, because an implementation without its proof is source nobody executed under a "
            f"record saying it stands — write the proof, or, where the task delivered the "
            f"substrate alone, nothing any rule reaches"
            for target in listed(tfront, "depends_on")
            if isinstance(target, str) and target in delivered and target not in settled]


def criteria_problems(tfront: dict, front: dict) -> list[str]:
    """Each criterion the task states answered by the record, and none the task does not state —
    read by `implementation_problems` over a record on disk and by the writer before it writes."""
    problems: list[str] = []
    stated = [c for c in listed(tfront, "criteria") if isinstance(c, str)]
    answered = texts(listed(front, "criteria"), "criterion")
    for criterion in stated:
        if criterion not in answered:
            problems.append(f"the task states the criterion `{criterion}`, and this record "
                            f"answers for no such criterion; a record answering only some of "
                            f"them cannot be read as complete")
    for criterion in answered:
        if criterion not in stated:
            problems.append(f"criteria answers for `{criterion}`, which the task does not state; "
                            f"the criterion is quoted as the task states it, or it is a "
                            f"criterion nobody wrote")
    return problems


def implementation_problems(nid: str, front: dict, task: dict, work: Path,
                            delivered: set[str], anchor: Path | None) -> list[str]:
    """One implementation against the task it answers: the task is not blocked, the criteria and
    the specification references are each answered in full, what the task produces was written
    and stands in the target, the dependencies it declares are delivered first, and the pin
    matches the plan as it stands. That a dependency is also proven is
    `unproven_dependency_problems`'."""
    problems: list[str] = []
    tfront = task["front"]
    tid = task_of(nid)

    for ref in task.get("moved") or []:
        problems.append(f"{nid}: answers {tid}, which implements {ref}, whose text moved since "
                        f"the plan was derived; a record over it answers the node as the binder "
                        f"never read it. Re-run /plan-work over this slug — the binder reads the "
                        f"node as it stands and the derivation refreshes the anchor — and hold "
                        f"the record to the task as it then stands")

    blocking = plan.blocking_notes_of(task.get("notes") or "")
    if blocking:
        problems.append(f"{nid}: answers {tid}, whose ## Notes carries `{blocking[0]}`; a "
                        f"record over a task the plan holds blocked encodes a contradiction "
                        f"the specification has not settled, as though the business had "
                        f"decided it, and only a person settles it. Two doors, and the record "
                        f"waits behind either: `/plan-work`, re-cutting the scope so it no "
                        f"longer asserts what the note names, or `/analyse`, amending the "
                        f"specification with the statement the note quotes. After either the "
                        f"task re-runs the implement-against step and the note is gone; the "
                        f"record is written then, against the task as it then stands")

    problems += [f"{nid}: {found}" for found in criteria_problems(tfront, front)]

    written, _ = wrote(front)
    for path in listed(tfront, "produces"):
        if not isinstance(path, str):
            continue
        if path not in written:
            problems.append(f"{nid}: the task says it produces {path}, and `files` does not list "
                            f"it; what a task produces is what its own standard presupposes — the "
                            f"artifact no rule can ask for and every rule needs — so a record "
                            f"claiming the task and not the artifact leaves the next delivery "
                            f"stopped on an absence this one was cut to end")
        elif anchor is not None and not Path(path).is_absolute() \
                and not (anchor / path).exists():
            problems.append(f"{nid}: the task says it produces {path}, `files` lists it, and "
                            f"{anchor} does not hold it; the claim that ends the substrate stop "
                            f"is held to the tree and not to the record alone, because every "
                            f"later delivery refuses on this artifact's absence and a record "
                            f"saying it stands is what would hide that it does not")

    # A record alone carries `stands` where its delivery found a task the plan said nothing about
    # already standing; what the plan does say, the record repeats exactly.
    said_stands = {p for p in listed(tfront, "stands") if isinstance(p, str)}
    record_stands = {p for p in listed(front, "stands") if isinstance(p, str)}
    if said_stands and said_stands != record_stands:
        problems.append(f"{nid}: the task says its implementation stands at "
                        f"{', '.join(sorted(said_stands))} and this record says "
                        f"{', '.join(sorted(record_stands)) or 'nothing'}; a record answering a "
                        f"task whose implementation already stands writes no source and names "
                        f"exactly where it stands, and one that disagrees with its task is either "
                        f"source written under a proof task or a proof task delivered as source")
    elif anchor is not None:
        for path in sorted(record_stands):
            if not Path(path).is_absolute() and not (anchor / path).is_file():
                problems.append(f"{nid}: says the implementation stands at {path}, and "
                                f"{anchor} does not hold it; the proof this record pairs with "
                                f"is read against that file to certify the node, and a file "
                                f"that is not there certifies nothing")

    implements = sorted(plan.implements_of(tfront))
    accounted = texts(listed(front, "nodes"), "node")
    for node_ref in implements:
        if node_ref not in accounted:
            problems.append(f"{nid}: the task implements {node_ref}, and this record does not "
                            f"say how the source answers to it; a node the task implements "
                            f"passed over in silence is the specification going unanswered in "
                            f"code — answer it in `nodes`, or update the task's `implements` "
                            f"through /plan-work if it does not govern this work")
    for node_ref in accounted:
        if node_ref not in implements:
            problems.append(f"{nid}: nodes answers for {node_ref}, which the task does not "
                            f"implement; a record reaches exactly what the task implements, and "
                            f"more is work the plan does not declare")

    for index, target in enumerate(listed(tfront, "depends_on")):
        if isinstance(target, str) and target not in delivered:
            problems.append(f"{nid}: the task declares it builds on {target}, which no "
                            f"implementation record answers; the dependency is what has to be "
                            f"delivered first, and the records are how that is known")

    declared, actual = front.get("task"), task_pin(work, task_of(nid))
    if isinstance(declared, str) and actual is not None and declared != actual:
        problems.append(f"{nid}: task pin {declared} is not {task_of(nid)} as it stands ({actual}); "
                        f"the record answers a task that has since changed. Three ways out, and "
                        f"which one is right turns on what this record describes, not on the pin: "
                        f"deliver it again against the task as it now stands; restate the pin "
                        f"deliberately, where the change left what this record says untouched; or, "
                        f"where the source it describes no longer exists, delete the record, "
                        f"because a record of a delivery nothing holds has no subject, the way a "
                        f"review of a task nothing delivered has none. Only the source settles the "
                        f"third, and no root named here holds it. It is never the way past a pin "
                        f"that merely moved: a record deleted to clear a refusal is a test "
                        f"weakened to clear a suite, performed one root over")
    return problems


def review_plan_problems(nid: str, front: dict, plan_nodes: dict[str, dict],
                         delivered: set[str], names: list[str], root: Path) -> list[str]:
    """One review against the plan and the delivery: the tasks it names are delivered tasks, and
    the run it read exists."""
    problems: list[str] = []
    tasks = [t for t in listed(front, "tasks") if isinstance(t, str)]

    for index, target in enumerate(tasks):
        if target not in plan_nodes or plan_nodes[target]["kind"] != "task":
            problems.append(f"{nid}: tasks[{index}] names {target}, which the plan does not "
                            f"hold as a task")
        elif target not in delivered:
            problems.append(f"{nid}: tasks[{index}] names {target}, which no implementation "
                            f"record answers; a review of a task nothing delivered has no "
                            f"subject")

    problems.extend(run_problems(nid, front, root, names))
    return problems


def review_coverage_problems(nid: str, front: dict, plan_nodes: dict[str, dict],
                             names: list[str]) -> list[str]:
    """The review being written against the criteria its tasks state: the coverage pass answers
    for every one of them and for nothing else. Held only where `--review` names the review —
    «The review being written is held to its tasks as they stand, and refused where it falls
    short» (SPEC-004 R22) — because a review written before a criterion was reworded answered the
    words it was handed, and `--outstanding` names the task it no longer answers."""
    problems: list[str] = []
    tasks = [t for t in listed(front, "tasks") if isinstance(t, str)]
    if "coverage" in ran_passes(front, names) and tasks:
        stated = [c for target in tasks if target in plan_nodes
                  for c in listed(plan_nodes[target]["front"], "criteria")
                  if isinstance(c, str)]
        audited = texts(listed(front, "coverage"), "criterion")
        for criterion in stated:
            if criterion not in audited:
                problems.append(f"{nid}: the review names a task stating the criterion "
                                f"`{criterion}`, and coverage answers for no such criterion; "
                                f"an omitted criterion reads as one that passed")
        for criterion in audited:
            if criterion not in stated:
                problems.append(f"{nid}: coverage answers for `{criterion}`, which no task "
                                f"this review names states; the criterion is quoted as the "
                                f"task states it")
    return problems


def run_problems(nid: str, front: dict, root: Path, names: list[str]) -> list[str]:
    """One review against the run it read. The record says whether the failures pass ran and, if
    it did, how many failures it counted; this opens the run and holds both to it. A run that
    passed is recorded and read by no pass — the entry says the run passed, which is what was
    missing — and a run that did not pass is a failures pass that ran. Without that, every fact
    a review states about a run is the reviewer's own, and a review claiming the failures pass
    ran and found nothing over a run that failed passes every other check — which is exactly the
    failure the count was written to expose."""
    problems: list[str] = []
    where = front.get("run")
    if not isinstance(where, str):
        return problems
    read = "failures" in ran_passes(front, names)
    directory = root / where
    if not directory.is_dir():
        return [f"{nid}: run names {where}, which the delivery root does not hold; "
                f"the captured run is the evidence a diagnosis was read from"]

    record = directory / "run.json"
    if not record.is_file():
        return [f"{nid}: {where} holds no run.json; the runner writes one for every run, so a "
                f"directory without it is not a run this framework captured"]
    captured, unreadable = read_run(record, where)
    if captured is None:
        return [f"{nid}: {unreadable}"]

    outcome = captured.get("outcome")
    if outcome == "passed" and read:
        problems.append(f"{nid}: {where} passed, and the failures pass reads a run to say why it "
                        f"failed; a run holding no failure is a pass that should not have been "
                        f"asked for, and the entry says so instead")
    if outcome != "passed" and not read:
        problems.append(f"{nid}: {where} ended `{outcome}` and the failures pass did not run; a "
                        f"run that did not pass reported something, and a review recording the "
                        f"run without reading it leaves the failure unexamined under a record "
                        f"that looks complete")
    counted = front.get("failures_counted")
    if outcome != "passed" and counted == 0:
        problems.append(f"{nid}: {where} ended `{outcome}` and this review counted no failures; a "
                        f"run that did not pass reported something, and a count of none over it "
                        f"is how a failure goes unexamined while the record still looks complete")
    return problems


def demonstrates_problems(nid: str, front: dict, task: dict) -> list[str]:
    """Every node a proof's tests offer themselves as the proof of that its own task does not
    implement.

    A proof answers one task, and what that task took on is `implements`. A test claiming a node
    outside it claims ground the plan never gave the task — and the claim is not idle: a review
    certifies these, and a certification the auditor clears makes the trace decide that node by
    running this test from then on. The specification is not consulted here: a task's `implements`
    is already held to the specification by `bin/plan.py`, and a second opinion about that would
    be a second home for it."""
    implements = {n for n in listed(task, "implements") if isinstance(n, str)}
    problems = []
    for entry in listed(front, "tests"):
        if not isinstance(entry, dict) or not isinstance(entry.get("demonstrates"), str):
            continue
        node = entry["demonstrates"]
        if node not in implements:
            problems.append(
                f"{nid}: a test demonstrates {node}, which this task does not implement"
                + (f"; it implements {', '.join(sorted(implements))}" if implements
                   else " — the task implements none")
                + ". A proof answers its own task, and a review would certify this claim into a "
                  "binding the trace decides by running that test")
    return problems


def cross_problems(nodes: dict[str, dict], plan_nodes: dict[str, dict], work: Path,
                   names: list[str], root: Path, target: Path,
                   standard: Draft202012Validator | None = None, closed: bool = False,
                   receipts: list[str] | None = None,
                   reviewing: set[str] | None = None) -> list[str]:
    """The rules that need to see more than one node at once — or the plan, or the project's own
    standard, read fresh from the target source root. Over a closed plan the findings the module
    docstring receipts land in `receipts` instead of being returned, worded as what they are.
    `reviewing` holds the review ids `--review` named: only those are held to their tasks' file
    sets and criteria as they stand."""
    reviewing = reviewing or set()
    problems: list[str] = []
    delivered = {task_of(nid) for nid, node in nodes.items()
                 if node["kind"] == "implementation"}
    roots, unresolvable = target_roots(target)
    if unresolvable:
        problems.append(unresolvable)
    validator = standard or standard_contract()
    settled = settled_tasks(nodes, plan_nodes, roots, validator)
    held: list[str] = run_holding_problems(nodes, plan_nodes, root, roots, validator)

    for nid in sorted(nodes):
        node, front = nodes[nid], nodes[nid]["front"]
        anchor, unresolved = anchor_of(nid, front, roots)
        problems.extend(unresolved)
        task = task_of(nid)
        if task is not None:
            if task not in plan_nodes or plan_nodes[task]["kind"] != "task":
                problems.append(f"{nid}: answers {task}, which the plan does not hold as a "
                                f"task; the path is the identity and this one names nothing")
                continue
            if anchor is not None:
                problems.extend(record_standard_problems(
                    nid, front, root, anchor, standard or standard_contract(),
                    plan_nodes[task]["front"]))
            elif isinstance(front.get("standard"), dict):
                problems.append(f"{nid}: names a standard, but its own target does not resolve; "
                                f"the citation, the installed packages and the run it owes are "
                                f"unchecked until `target` does")
            problems.extend(record_run_problems(nid, front, root))
            if node["kind"] == "implementation":
                problems.extend(implementation_problems(nid, front, plan_nodes[task], work,
                                                        delivered, anchor))
                held.extend(unproven_dependency_problems(nid, plan_nodes[task]["front"],
                                                         delivered, settled))
            else:
                problems.extend(demonstrates_problems(nid, front, plan_nodes[task]["front"]))
                if anchor is not None:
                    held.extend(absent_test_problems(nid, front, anchor))
                pair = f"implementation/{nid.split('/', 1)[1]}"
                if pair not in nodes:
                    problems.append(f"{nid}: proves a task with no implementation record at "
                                    f"{pair}; what a proof holds up has to exist first")
                else:
                    declared = front.get("implementation")
                    actual = pin_of(root / f"{pair}.md")
                    if isinstance(declared, str) and declared != actual:
                        problems.append(
                            f"{nid}: the implementation pin is not {pair} as it stands ({actual}); "
                            f"the record these tests were written against has been rewritten and "
                            f"the proof has not — write the proof again, or restate the pin "
                            f"deliberately")
        if node["kind"] == "review":
            problems.extend(review_plan_problems(nid, front, plan_nodes, delivered,
                                                 names, root))
            if anchor is not None:
                problems.extend(review_standard_problems(nid, front, anchor, validator))
                held.extend(review_run_problems(nid, front, anchor, validator, root))
            elif isinstance(front.get("standard"), dict):
                problems.append(f"{nid}: names a standard, but its own target does not resolve; "
                                f"its citations and the run it owes are unchecked until "
                                f"`target` does")
            problems.extend(review_reconciliation_problems(nid, front, target))
            if nid in reviewing:
                problems.extend(review_coverage_problems(nid, front, plan_nodes, names))
                held.extend(review_set_problems(nid, front, nodes, anchor))
    return problems + receipted(held, closed, receipts)


def absent_test_problems(nid: str, front: dict, anchor: Path) -> list[str]:
    """A proof's tests against the tree — «A proof's `tests` name files its target source root
    holds while its plan is live» (SPEC-004 R17). One line per proof, every absent path in it: a
    test directory moved by hand leaves hundreds, and a line per path buries the proofs they
    belong to."""
    absent = sorted({entry["file"] for entry in front.get("tests") or []
                     if isinstance(entry, dict) and isinstance(entry.get("file"), str)
                     and not Path(entry["file"]).is_absolute()
                     and not (anchor / entry["file"]).is_file()})
    if not absent:
        return []
    return [f"{nid}: names {len(absent)} test file(s) {anchor} does not hold — "
            f"{', '.join(absent)}; a proof answers the tests as they ran, and a test that moved or "
            f"went is proved again: the proof is written anew with --write-proof --replace"]


def receipted(found: list[str], closed: bool, receipts: list[str] | None) -> list[str]:
    """The findings the module docstring receipts over a closed plan: returned as refusals over a
    live one, and over a closed one appended to `receipts` — worded as a receipt — and withheld
    from the refusals. The caller that prints receipts hands the list; one that only asks whether
    the delivery holds together hands none, and the receipts are dropped rather than refused."""
    if not closed:
        return found
    if receipts is not None:
        receipts.extend(f"{line} — a receipt, never a refusal: the plan is closed, nothing "
                        f"delivers into it again, and the record stands as written"
                        for line in found)
    return []


def review_set_problems(nid: str, front: dict, nodes: dict[str, dict],
                        anchor: Path | None = None) -> list[str]:
    """The review being written, its file set against the records of the tasks it answers: every
    path an implementation or a proof of those tasks says it wrote, and the review's target source
    root holds, is in `reviewed`. The set is
    the caller's to state and never the review's to discover, and this is what holds the
    statement to the records: a review over fewer files than the tasks wrote is a review that
    skipped part of the change, and every pass it ran was clean over a set nobody delivered.
    Held only where `--review` names the review: a record rewritten after a review was written
    names files that review was never handed, and the task is owed the next review, which
    `--outstanding` names, rather than the earlier one a refusal."""
    reviewed = {p for p in listed(front, "reviewed") if isinstance(p, str)}
    problems: list[str] = []
    for task in listed(front, "tasks"):
        if not isinstance(task, str) or not task.startswith("task/"):
            continue
        for record, missing, field in review_set_shortfalls(task, reviewed, nodes, anchor):
            if field == "stands":
                problems.append(f"{nid}: `reviewed` does not list {', '.join(missing)}, where "
                                f"{record} says the implementation stands; the proof of a task "
                                f"whose implementation already stood is certified against that "
                                f"file, and a review that did not read it certified nothing")
            else:
                problems.append(f"{nid}: `reviewed` does not list {', '.join(missing)}, which "
                                f"{record} says it wrote in `{field}`; a review answers for a "
                                f"task over every file its records wrote, and one over fewer "
                                f"was clean over a change nobody delivered")
    return problems


def review_set_shortfalls(task: str, reviewed: set[str], nodes: dict[str, dict],
                          anchor: Path | None = None) -> list[tuple[str, list[str], str]]:
    """Each record of `task` naming a path `reviewed` lacks: the record, the paths, and the field
    that names them — `stands` for an implementation that already stood. Under a resolved
    `anchor`, a path the root no longer holds or that lies outside it is no shortfall: «A path
    the records name that the target source root no longer holds — a file the delivery deleted —
    or that lies outside that root has no bytes a review reads» (SPEC-004 R22)."""
    found: list[tuple[str, list[str], str]] = []
    for kind in PAIRED:
        record = f"{kind}/{task[len('task/'):]}"
        if record not in nodes:
            continue
        written, field = wrote(nodes[record]["front"])
        missing = readable(sorted(written - reviewed), anchor)
        if missing:
            found.append((record, missing, field))
        standing = {p for p in listed(nodes[record]["front"], "stands") if isinstance(p, str)}
        unread = readable(sorted(standing - reviewed), anchor)
        if unread:
            found.append((record, unread, "stands"))
    return found


def readable(paths: list[str], anchor: Path | None) -> list[str]:
    """The paths a review can read under `anchor`: a file the root holds. Without a resolved
    root every path is kept, so an unresolved target never narrows what a review owes."""
    if anchor is None:
        return paths
    root = anchor.resolve()
    kept = []
    for path in paths:
        where = (anchor / path).resolve()
        if where.is_relative_to(root) and where.is_file():
            kept.append(path)
    return kept


def reviews_owed(nodes: dict[str, dict], plan_nodes: dict[str, dict],
                 names: list[str], roots: dict[str, Path] | None = None) -> dict[str, list[str]]:
    """Every task some review names and none answers as it stands, with what each review naming
    it falls short of — «a task some review names and none answers as it stands is owed a review,
    and a review written before the task or its records changed is never refused for it»
    (SPEC-004 R22). A review answers a task as it stands where it lists every file the task's
    records name that its target source root holds and, where its coverage pass ran, answers
    every criterion the task states."""
    roots = roots or {}
    shortfalls: dict[str, list[str]] = {}
    answered: set[str] = set()
    for rid in sorted(n for n, node in nodes.items() if node["kind"] == "review"):
        front = nodes[rid]["front"]
        anchor = roots.get(front["target"]) if isinstance(front.get("target"), str) else None
        reviewed = {p for p in listed(front, "reviewed") if isinstance(p, str)}
        audited = texts(listed(front, "coverage"), "criterion") \
            if "coverage" in ran_passes(front, names) else None
        for task in listed(front, "tasks"):
            if not isinstance(task, str) or task not in plan_nodes \
                    or plan_nodes[task]["kind"] != "task":
                continue
            said = [f"{rid} does not list {', '.join(missing)}, which {record} names"
                    for record, missing, _ in review_set_shortfalls(task, reviewed, nodes,
                                                                     anchor)]
            if audited is not None:
                said += [f"{rid} answers no criterion `{criterion}`"
                         for criterion in listed(plan_nodes[task]["front"], "criteria")
                         if isinstance(criterion, str) and criterion not in audited]
            if said:
                shortfalls.setdefault(task, []).extend(said)
            else:
                answered.add(task)
    return {task: said for task, said in shortfalls.items() if task not in answered}


def collect(root: Path, validator, names: list[str], closed: bool = False,
            receipts: list[str] | None = None) -> tuple[dict[str, dict], list[str]]:
    """Every node in the delivery, and everything wrong with the files as files. A proof's `##
    Notes` is held to the red suite attempts beside it here, where the body is read; over a
    closed plan that finding is a receipt, on the terms `cross_problems` states."""
    nodes: dict[str, dict] = {}
    problems: list[str] = []
    unnamed: list[str] = []
    for path in sorted(root.rglob("*.md")):
        relative = path.relative_to(root)
        if relative.parts[0] == RUN_DIR:
            continue  # what a run printed: material, never a node
        if relative.as_posix() == ORCHESTRATION_FILE:
            continue  # the orchestration log: it says what a run did, and is never a node
        nid = id_of(relative)
        if nid is None:
            problems.append(f"{relative.as_posix()}: not implementation/<epic>/<slug>.md, "
                            f"proof/<epic>/<slug>.md or review/<slug>.md; the path is the "
                            f"identity and this one computes to none. Material a judgment was "
                            f"read from belongs under run/, and an orchestration log is "
                            f"{ORCHESTRATION_FILE} at the delivery root; neither is validated "
                            f"as a node")
            continue
        front, body, unreadable = spec.parse_node(path)
        if front is None:
            problems.append(f"{nid}: {unreadable}")
            continue
        kind = relative.parts[0]
        problems += [f"{nid}: {p}"
                     for p in node_problems(front, kind, validator, names)]
        problems += [f"{nid}: {p}" for p in body_problems(body)]
        if kind == "proof":
            cited = front.get("run") if isinstance(front, dict) else None
            unnamed += [f"{nid}: {p}" for p in red_run_problems(nid, body, root, cited)]
        if isinstance(front, dict):
            nodes[nid] = {"front": front, "kind": kind}
    return nodes, problems + receipted(unnamed, closed, receipts)


def load_plan(work: Path, specification: Path | None) -> tuple[dict[str, dict], list[str]]:
    """The plan, read through plan.py's own pipeline, with each live task's moved nodes under
    `moved` — read from plan.json's anchors through `plan.anchors`, so a stale or unanchored index
    is a problem here as it is under `plan.py --check`. A closed plan is read the way plan.py reads
    it: without opening today's specification, and without its index."""
    validator = plan.contract()
    if (work / plan.CLOSURE_FILE).is_file():
        spec_nodes = None
    else:
        spec_nodes, spec_problems = plan.load_base(specification)
        if spec_problems:
            return {}, spec_problems
    nodes, problems = plan.collect(work, validator)
    problems += plan.cross_problems(nodes, spec_nodes)
    if problems or spec_nodes is None:
        return nodes, sorted(set(problems))
    held, stale = plan.anchors(work, nodes, spec_nodes)
    if stale:
        return nodes, stale
    for task, refs in plan.moved(held, spec_nodes).items():
        if task in nodes:
            nodes[task]["moved"] = refs
    return nodes, []


def task_pin(work: Path, tid: str) -> str | None:
    """The pin of one task as it stands: the SHA-256 of its file's text, so
    `sha256sum <work-root>/<tid>.md` computes the same value by hand. None where the file is gone,
    which the plan checks report before this is consulted.

    It pins the task rather than the plan's derived index deliberately. The index carries the
    plan's shape and not each task's criteria, so pinning it would leave the one thing a record
    answers for uncovered while making every record in the root stale whenever any unrelated task
    is added — and no entry point owns re-pinning records it was forbidden to read."""
    path = work / f"{tid}.md"
    return pin_of(path) if path.is_file() else None


def derive(nodes: dict[str, dict], names: list[str]) -> dict:
    """The delivery graph a sound delivery derives to. Sorted throughout, so identical input is
    byte-identical output."""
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
        task = task_of(nid)
        if task is not None:
            entry["task"] = task
        if node["kind"] == "implementation":
            unmet = sorted(e["criterion"] for e in listed(front, "criteria")
                           if isinstance(e, dict) and e.get("met") is False
                           and isinstance(e.get("criterion"), str))
            if unmet:
                entry["unmet"] = unmet
        if node["kind"] == "review":
            ran = sorted(ran_passes(front, names), key=names.index)
            if ran:
                entry["ran"] = ran
            unproven = sorted(e["criterion"] for e in listed(front, "coverage")
                              if isinstance(e, dict) and e.get("state") != "covered"
                              and isinstance(e.get("criterion"), str))
            if unproven:
                entry["unproven"] = unproven
            findings = len(listed(front, "findings"))
            if findings:
                entry["findings"] = findings
        out_nodes.append(entry)
        for target, edge_kind, at in references(nid, front, node["kind"]):
            out_edges.append({"from": nid, "to": target, "kind": edge_kind, "at": at})
    out_edges.sort(key=lambda e: (e["from"], e["kind"], e["at"], e["to"]))
    return {"contract_version": "siegard-delivery/2", "nodes": out_nodes, "edges": out_edges}


def check_single(root: Path, named: str, validator, names: list[str]) -> int:
    path = Path(named)
    if not path.is_absolute():
        path = (root / named) if (root / named).is_file() else Path.cwd() / named
    try:
        relative = path.resolve().relative_to(root.resolve())
    except ValueError:
        print(f"cannot run: {named} is not under {root}", file=sys.stderr)
        return CANNOT_RUN
    if relative.parts[0] == RUN_DIR:
        print(f"{relative.as_posix()}: sits under {RUN_DIR}/, which holds what the commands "
              f"printed and is never validated as a node")
        return 0
    if relative.as_posix() == ORCHESTRATION_FILE:
        print(f"{relative.as_posix()}: the orchestration log — what a run did, and never a node")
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
    problems = node_problems(front, relative.parts[0], validator, names)
    problems += body_problems(body)
    for problem in problems:
        print(f"{nid}: {problem}")
    if problems:
        return 1
    print(f"{nid}: sound on its own. Cross-node checks and plan checks did not run; "
          f"they run on the whole delivery.")
    return 0


STAMPED = {"implementation": ("target", "task", "standard", "run"),
           "proof": ("target", "implementation", "standard", "run")}
WRITE_MODES = {"--write-implementation": "implementation", "--write-proof": "proof"}
HTML_ENTITY = re.compile(r"&(?:gt|lt|amp|quot|#\d+);")
WRITE_VALUED = ("--target", "--task-file", "--run", "--standard", "--standard-file", "--from",
                "--from-text")
WRITE_REPEATED = ("--note", "--what")
KEYED_LINE = re.compile(r"^(?P<lead>[ ]*(?:- )?)(?P<key>[a-z_]+):(?: (?P<value>.*?))?[ \t]*$")
BLOCK_INDICATOR = re.compile(r"^[>|][+-]?[1-9]?[+-]?$")


def text_keys(kind: str) -> frozenset[str]:
    """The keys the record's contract types as a string wherever they appear in `kind`'s branch,
    and as nothing else. A key typed a string in one place and a list or a mapping in another is
    left out: its line alone does not say which it is."""
    schema = json.loads(DELIVERY_CONTRACT.read_text(encoding="utf-8"))
    types: dict[str, set[str]] = {}

    def walk(node: object) -> None:
        if isinstance(node, dict):
            for key, field in (node.get("properties") or {}).items():
                if isinstance(field, dict):
                    shape = field.get("type")
                    types.setdefault(key, set()).add(shape if isinstance(shape, str) else "other")
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(contract_branch(schema, kind))
    return frozenset(key for key, shapes in types.items() if shapes == {"string"})


def stands_alone(value: str) -> bool:
    """Whether a plain value parses on its own line as a mapping's value."""
    try:
        spec.load_yaml(f"k: {value}")
    except yaml.YAMLError:
        return False
    return True


def quoted_text_values(text: str, keys: frozenset[str]) -> tuple[str, list[int]]:
    """The return with every value that broke it quoted whole, and the lines quoted. «Where it
    does not parse, each line whose key the record's contract types as a string, and whose
    single-line value does not stand alone as a string, has that value quoted whole, and the
    return is read again; the writer names each line it quoted and repairs nothing else.»
    (SPEC-004 R27) A value already quoted, a block scalar's opening and the lines inside a block
    scalar are text the producer delimited, and are left as written."""
    lines = text.split("\n")
    quoted: list[int] = []
    inside: int | None = None
    for number, line in enumerate(lines, start=1):
        indent = len(line) - len(line.lstrip(" "))
        if inside is not None:
            if not line.strip() or indent > inside:
                continue
            inside = None
        keyed = KEYED_LINE.match(line)
        if keyed is None:
            continue
        value = keyed.group("value") or ""
        if BLOCK_INDICATOR.match(value.strip()):
            inside = len(keyed.group("lead"))
            continue
        if keyed.group("key") not in keys or not value or stands_alone(value):
            continue
        lines[number - 1] = (f"{keyed.group('lead')}{keyed.group('key')}: "
                             f"{json.dumps(value, ensure_ascii=False)}")
        quoted.append(number)
    return "\n".join(lines), quoted


def read_quoted(text: str, kind: str) -> tuple[object | None, list[int]]:
    """The return read again with its text values quoted, or `None` where nothing was quoted or
    it still does not parse. The second reading refuses a key given twice: a return that parses
    only once quoted, and then holds one key twice, carries two answers, and a reading that kept
    the last would choose between them."""
    import trace
    repaired, quoted = quoted_text_values(text, text_keys(kind))
    if not quoted:
        return None, []
    try:
        return trace.load_return(repaired), quoted
    except yaml.YAMLError:
        return None, quoted


def return_text(transcript: str | None, text_file: str | None) -> tuple[str | None, str | None]:
    """The producer's return, as bytes nobody reshaped: the final reply of its transcript, read
    through the same reader every saved return goes through, or a file holding the same text.
    Exactly one of the text and the problem is set."""
    if text_file is not None:
        path = Path(text_file)
        if not path.is_file():
            return None, f"{path} is not a file"
        try:
            return path.read_text(encoding="utf-8"), None
        except (OSError, UnicodeDecodeError) as broken:
            return None, f"{path} cannot be read: {broken}"
    import trace
    text, problem = trace.final_reply_of(Path(transcript))
    if problem is not None and not looks_like_a_transcript(Path(transcript)):
        problem += "; a file holding the return's own text is read with --from-text, not --from"
    return text, problem


def looks_like_a_transcript(path: Path) -> bool:
    """Whether the file's first line is a JSON object, as every line of a transcript is."""
    try:
        with path.open(encoding="utf-8") as handle:
            first = next((line for line in handle if line.strip()), "")
        return isinstance(json.loads(first), dict)
    except (OSError, UnicodeDecodeError, ValueError):
        return False


def record_body(what: list[str], notes: list[str]) -> str:
    """The body every delivery node carries: the two headings, one sentence per line, and the
    literal `None.` where a section has nothing to say."""
    return (f"{HEADINGS[0]}\n" + "\n".join(what or ["None."]) + "\n\n"
            + f"{HEADINGS[1]}\n" + "\n".join(notes or ["None."]) + "\n")


def parse_write_args(args: list[str]) -> tuple[dict | None, str | None]:
    """The writer's invocation, or the problem that says why it is not one."""
    opts: dict = {"note": [], "what": [], "replace": False, "positional": []}
    rest = list(args)
    while rest:
        flag = rest.pop(0)
        if flag == "--replace":
            opts["replace"] = True
        elif flag in WRITE_VALUED or flag in WRITE_REPEATED:
            if not rest:
                return None, f"{flag} takes a value"
            value = rest.pop(0)
            key = flag[2:].replace("-", "_")
            if flag in WRITE_REPEATED:
                if not value.strip():
                    return None, f"{flag} carries an empty line; a section holds sentences"
                opts[key].append(value.strip())
            elif key in opts:
                return None, f"{flag} is given twice"
            else:
                opts[key] = value
        elif flag.startswith("--"):
            return None, f"{flag} is not an option of the writer"
        else:
            opts["positional"].append(flag)
    if len(opts["positional"]) != 2:
        return None, "expected <delivery-root> task/<epic>/<slug>"
    if "target" not in opts:
        return None, "--target names the key siegard.json declares the target under, and is required"
    if ("from" in opts) == ("from_text" in opts):
        return None, "exactly one of --from <transcript> and --from-text <file> names the return"
    if ("standard" in opts) != ("standard_file" in opts):
        return None, ("--standard names the registry's path relative to the target source root "
                      "and --standard-file the file it is pinned from; both or neither")
    return opts, None


def stands_binding_problems(nid: str, front: dict, task_file: Path, root: Path) -> list[str]:
    """Whether an implementation that stands still stands, read from the trace at the moment its
    record is written — «a node the task implements bound to no `stands` file, a `stands` file
    bound to no node the task implements, a file changed since the binding was written, or a node
    whose text moved since the file was read against it makes the implementation not stand»
    (SPEC-004 R26).

    Coverage is read over the files together: «the files hold the implementation together, and
    no file need hold all of it» (SPEC-004 R26). Drift is read over the bindings the trace holds
    between those nodes and files; a pair the trace never bound has no drift to read.

    Only the nodes the task implements are read. Another node's binding out of date on the same
    file says nothing about this task's: «A binding of a node the task does not implement to one
    of those files is never that refusal: the review that follows reads each `stands` file against
    every node the trace binds to it.» (SPEC-004 R26) Drift itself is `trace.py`'s to compute, and
    is computed there, so the two never answer the question differently.

    Held at write time and never by `--check`: a record that stood when it was written stays sound
    when a later change moves its file, as every other record here does."""
    return stands_reading(nid, front, task_file, root)[0]


def stands_offers(unbound: list[str], implements: list[str], bound: dict[str, set[str]],
                  findings: list[tuple[str, str, str | None, str]], refusals: list[str],
                  offset: PurePosixPath) -> tuple[dict[str, list[str]], dict[str, list[str]],
                                                  list[str]]:
    """What the trace already holds for each node a `stands` list leaves unbound, so that the
    refusal answers it from the trace — «A node the task implements that the trace binds to a file
    whose binding is current is answered without a door: the refusal names that file, and the
    implementation stands where `stands` names it. A node bound only to files that moved has the
    ordinary reconciliation over those files as its door, and an adoption is the door only for a
    node the trace binds to no file.» (SPEC-004 R20)

    Three answers: the files bound to the node that are current, and bound to no other node the
    task implements out of date on them, which the implementer names; the files bound to it that
    all moved, which `/reconcile` reads; and the nodes bound to no file, which are the adoption's
    candidates. A specification that cannot be read says nothing of any binding, so every
    unbound node is then an adoption's candidate, as it was before."""
    stale_nodes = {node for cls, node, where, _ in findings if where is None and cls != "proof"}
    stale_pairs = {(node, where) for cls, node, where, _ in findings
                   if where is not None and cls != "proof"}
    held: dict[str, list[str]] = {}
    moved_only: dict[str, list[str]] = {}
    nowhere: list[str] = []
    for node in unbound:
        files = sorted(bound.get(node, set())) if not refusals else []
        spelled = []
        for path in files:
            try:
                spelled.append((path, PurePosixPath(path).relative_to(offset).as_posix()))
            except ValueError:
                continue
        if not spelled:
            nowhere.append(node)
            continue
        current = [name for path, name in spelled
                   if node not in stale_nodes
                   and not any((other, path) in stale_pairs for other in implements)]
        if current:
            held[node] = current
        else:
            moved_only[node] = [name for _, name in spelled]
    return held, moved_only, nowhere


def unheld_by_adoption(home: Path, offset: PurePosixPath, stands: list[str]) -> dict[str, str]:
    """The nodes an adoption already committed over every one of the `stands` files left held by
    none of its files, each with the record that says so — «A node the adoption leaves bound to
    none of the files is a stop, and the person's: the implementer and the reconciliation's judges
    read the same files two ways.» (SPEC-004 R20) A reconciliation that cannot be read says
    nothing."""
    found: dict[str, str] = {}
    wanted = {(offset / p).as_posix() for p in stands}
    directory = home / RECONCILE_DIR
    for record in sorted(directory.glob("*.md")) if directory.is_dir() else []:
        try:
            front = spec.parse_node(record)[0]
        except (OSError, ValueError, UnicodeDecodeError):
            continue
        if not isinstance(front, dict) or front.get("adopted") is not True:
            continue
        covered = {(offset / f["path"]).as_posix() for f in front.get("files") or []
                   if isinstance(f, dict) and isinstance(f.get("path"), str)}
        if not wanted <= covered:
            continue
        for entry in front.get("unheld") or []:
            if isinstance(entry, dict) and isinstance(entry.get("node"), str):
                found[entry["node"]] = f"{RECONCILE_DIR}/{record.name}"
    return found


def stands_reading(nid: str, front: dict, task_file: Path,
                   root: Path) -> tuple[list[str], str | None]:
    """`stands_binding_problems`' problems, and the one door that answers them where one does —
    «the record writer refuses the record and names the reconciliation that would write them — an
    adoption over those files whose candidates are the task's nodes bound to none of them, or an
    ordinary one where every node is bound and a binding moved» (SPEC-004 R20).

    The door is a line of its own, `door: /reconcile …`, so the delivery hands it as printed and
    never composes the file set or the candidates. A refusal naming only a file bound to no node
    the task implements has no door: the file is no `stands` file, and the return that named it
    answers again without it. A task that implements no node reads nothing here: «A task that
    implements no node is held to no binding: its record carries `stands` over the files that hold
    the fact and no `nodes`, and the writer reads no trace for it» (SPEC-004 R20)."""
    stands = [p for p in listed(front, "stands") if isinstance(p, str)]
    if not stands:
        return [], None
    roots, trouble = target_roots(root)
    if trouble is not None:
        return [trouble], None
    target, problems = anchor_of(nid, front, roots)
    if target is None:
        return [said.removeprefix(f"{nid}: ") for said in problems], None
    task_front = spec.parse_node(task_file)[0]
    implements = [n for n in listed(task_front if isinstance(task_front, dict) else {},
                                    "implements") if isinstance(n, str)]
    if not implements:
        return [f"{path} is no file {target} holds; a `stands` file of a task that implements no "
                f"node is held to the tree alone, and a file that is not there certifies nothing"
                for path in stands if not Path(path).is_absolute() and not (target / path).is_file()], None
    import trace
    home = project.toplevel_of(target)
    offset = PurePosixPath(trace.offset_of(target, home))
    anchored = {(offset / p).as_posix(): p for p in stands}
    declared = trace.load(target)
    bound: dict[str, set[str]] = {}
    for entry in (declared or {}).get("bindings") or []:
        bound.setdefault(entry.get("node"), set()).update(
            held["path"] for held in entry.get("files") or []
            if isinstance(held, dict) and isinstance(held.get("path"), str))
    named = ", ".join(anchored.values())
    unbound = [node for node in implements if not bound.get(node, set()) & anchored.keys()]
    findings, refusals = trace.drift_of(declared, home) if declared is not None else ([], [])
    held, moved_only, nowhere = stands_offers(unbound, implements, bound, findings, refusals,
                                              offset)
    already = unheld_by_adoption(home, offset, stands)
    nowhere = [node for node in nowhere if node not in already]
    found = []
    for node in unbound:
        if node in already:
            found.append(f"the trace binds {node} to no file `stands` names ({named}); the "
                         f"adoption {already[node]} over those files read it and no file holds "
                         f"it, so it is not an adoption's candidate again: the implementer and "
                         f"the judges read the same files two ways, and which reading stands is "
                         f"the person's")
        elif node in held:
            found.append(f"the trace binds {node} to no file `stands` names ({named}); it binds "
                         f"{node} to {', '.join(held[node])}, each current: name at least one of "
                         f"them in `stands`, and the implementation stands at it")
        elif node in moved_only:
            found.append(f"the trace binds {node} to no file `stands` names ({named}); it binds "
                         f"{node} only to {', '.join(moved_only[node])}, each out of date, and "
                         f"/reconcile over them reads them again before one is named in `stands`")
        else:
            found.append(f"the trace binds {node} to no file `stands` names ({named}); the "
                         f"implementation stands only where the trace binds each node the task "
                         f"implements to some `stands` file, and an adoption over those files "
                         f"naming it as a candidate is what writes that binding")
    found += [f"the trace binds {spelled} to no node the task implements; a `stands` file is one "
              f"the trace binds to some node the task implements, so name only those"
              for path, spelled in anchored.items()
              if not any(path in bound.get(node, set()) for node in implements)]
    if nowhere:
        candidates = nowhere + [node for node in unbound if node in held and node not in already]
        return found, (f"door: /reconcile, an adoption — files: {' '.join(stands)} — "
                       f"candidates: {' '.join(candidates)}")
    if moved_only and not held:
        files = list(dict.fromkeys(f for fs in moved_only.values() for f in fs))
        return found, f"door: /reconcile — files: {' '.join(files)}"
    if unbound:
        return found, None
    if declared is None or found:
        return found, None
    if refusals:
        return [f"whether the implementation stands cannot be read: {said}"
                for said in refusals], None
    moved: list[str] = []
    for cls, node, where, why in findings:
        if node not in implements or cls == trace.PROOF:
            continue
        if where is not None and where not in anchored:
            continue
        on = f" on {anchored[where]}" if where is not None else ""
        found.append(f"{cls} drift on {node}{on} — {why}; the implementation does not "
                     f"stand until /reconcile over "
                     f"{', '.join(sorted(anchored.values())) if where is None else anchored[where]} "
                     f"reads it again")
        moved += sorted(anchored.values()) if where is None else [anchored[where]]
    if not moved:
        return found, None
    return found, f"door: /reconcile — files: {' '.join(dict.fromkeys(moved))}"


HELD_IN_TESTS_EFFECT = ("holds the fact the task implements; already in the tree, and unchanged "
                        "by this delivery")


def held_in_declared_tests(front: dict, task_file: Path, root: Path) -> list[str]:
    """The nodes a `stands` return leaves to no adoption, with `front` rewritten as a delivery's
    record over them — «A node the task implements that the trace binds to no file, where a
    `stands` file is a declared test, has no adoption to bind it, since a declared test is never
    adopted as source: the record writer writes the record as a delivery's, the `stands` files
    under `files` and each node's `encoded_at` naming them, and the review that follows judges
    each pair the delivery's bind stamps.» (SPEC-004 R20)

    Every other `stands` return is left as it came, and `stands_reading()` holds it to the trace:
    one with no declared test among its files, one whose every node some file already holds, and
    one of a task that implements no node, which reads no trace at all. Where a reading fails —
    no target, no project file — nothing is rewritten, and the ordinary reading reports it."""
    stands = [p for p in listed(front, "stands") if isinstance(p, str)]
    if not stands:
        return []
    roots, trouble = target_roots(root)
    if trouble is not None:
        return []
    target, _ = anchor_of("", front, roots)
    if target is None:
        return []
    task_front = spec.parse_node(task_file)[0]
    implements = [n for n in listed(task_front if isinstance(task_front, dict) else {},
                                    "implements") if isinstance(n, str)]
    if not implements:
        return []
    import trace
    home = project.toplevel_of(target)
    scopes = trace.test_scopes_of(home, trace.offset_of(target, home))
    if not any(trace.declared_test(scopes, p) for p in stands):
        return []
    held: set[str] = set()
    for entry in (trace.load(target) or {}).get("bindings") or []:
        if any(isinstance(f, dict) and isinstance(f.get("path"), str)
               for f in entry.get("files") or []):
            held.add(entry.get("node"))
    nowhere = [node for node in implements if node not in held]
    if not nowhere:
        return []
    front.pop("stands")
    front["files"] = [{"path": p, "effect": HELD_IN_TESTS_EFFECT} for p in stands]
    for entry in front.get("nodes") or []:
        if isinstance(entry, dict):
            entry["encoded_at"] = list(stands)
    return nowhere


RETURNS_DIR = ("siegard", "returns")


def implementer_return(args: list[str]) -> int:
    """`--implementer-return`: the implementer's final reply, read from its transcript by the
    reader every record writer uses, written byte for byte to a file outside the tree. Where a
    build red only a test answers, the proof runs before the record exists, and the test-author
    reads the return in the record's place; a transcript holds every turn the implementer took,
    and the record is written from its last one alone. The file lives under the git common
    directory so it is never a pending change of the tree a delivery commits from."""
    rest = list(args)
    transcript = None
    if "--from" in rest:
        at = rest.index("--from")
        if at + 1 >= len(rest):
            print("cannot run: --from takes the implementer's transcript", file=sys.stderr)
            return CANNOT_RUN
        transcript = rest[at + 1]
        del rest[at:at + 2]
    if transcript is None or len(rest) != 2 or any(a.startswith("--") for a in rest):
        print("cannot run: expected --implementer-return <delivery-root> task/<epic>/<slug> "
              "--from <transcript>", file=sys.stderr)
        return CANNOT_RUN
    root, tid = Path(rest[0]), rest[1]
    if not root.is_dir():
        print(f"cannot run: delivery root {root} is not a directory", file=sys.stderr)
        return CANNOT_RUN
    parts = tid.split("/")
    if len(parts) != 3 or parts[0] != "task" or not all(parts[1:]):
        print(f"cannot run: {tid} is not task/<epic>/<slug>", file=sys.stderr)
        return CANNOT_RUN
    text, problem = return_text(transcript, None)
    if problem is not None:
        print(f"cannot run: {problem}", file=sys.stderr)
        return CANNOT_RUN
    try:
        done = subprocess.run(["git", "-C", str(root), "rev-parse", "--path-format=absolute",
                               "--git-common-dir"], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as broken:
        print(f"cannot run: git cannot be asked where {root} keeps its repository: {broken}",
              file=sys.stderr)
        return CANNOT_RUN
    if done.returncode != 0 or not done.stdout.strip():
        print(f"cannot run: {root} is not inside a git repository; the reply is written under "
              f"its git common directory, outside the tree", file=sys.stderr)
        return CANNOT_RUN
    path = Path(done.stdout.strip()).joinpath(*RETURNS_DIR, root.resolve().name, parts[1],
                                              f"{parts[2]}.md")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    print(f"wrote {path} — {len(text.encode('utf-8'))} byte(s) of the implementer's final reply, "
          f"verbatim; hand this path as the implementation record's place")
    return 0


def write_record(kind: str, args: list[str]) -> int:
    """`--write-implementation` and `--write-proof`: one record, from the producer's return and
    what the invocation knows, validated before a byte is written. The return is parsed with the
    loader every node's frontmatter is read with, so what this writes is what the validator will
    read back."""
    opts, trouble = parse_write_args(args)
    if trouble is not None:
        print(f"cannot run: {trouble}", file=sys.stderr)
        return CANNOT_RUN
    root = Path(opts["positional"][0])
    if not root.is_dir():
        print(f"cannot run: delivery root {root} is not a directory", file=sys.stderr)
        return CANNOT_RUN
    tid = opts["positional"][1]
    parts = tid.split("/")
    nid = id_of(Path(kind, *parts[1:]).with_suffix(".md")) \
        if len(parts) == 3 and parts[0] == "task" else None
    if nid is None:
        print(f"cannot run: {tid} is not task/<epic>/<slug>; the record's path is the task's, "
              f"and this names which", file=sys.stderr)
        return CANNOT_RUN
    _, epic, slug = parts
    if kind == "implementation":
        if "task_file" not in opts:
            print("cannot run: --task-file names the task's own file, which the record pins, "
                  "and is required", file=sys.stderr)
            return CANNOT_RUN
        pinned_from = Path(opts["task_file"])
        if not pinned_from.is_file():
            print(f"cannot run: task file {pinned_from} does not exist", file=sys.stderr)
            return CANNOT_RUN
    else:
        if "task_file" in opts:
            print("cannot run: a proof pins the implementation record beside it, never the task; "
                  "drop --task-file", file=sys.stderr)
            return CANNOT_RUN
        pinned_from = root / "implementation" / epic / f"{slug}.md"
        if not pinned_from.is_file():
            print(f"cannot run: {pinned_from} does not exist; a proof pins the implementation "
                  f"record beside it, which is written first", file=sys.stderr)
            return CANNOT_RUN
    standard_file = None
    if "standard" in opts:
        standard_file = Path(opts["standard_file"])
        if not standard_file.is_file():
            print(f"cannot run: standard file {standard_file} does not exist", file=sys.stderr)
            return CANNOT_RUN
    path = root / kind / epic / f"{slug}.md"
    replaced = path.is_file()
    if replaced and not opts["replace"]:
        print(f"cannot run: {path} exists; a record is rewritten whole, never amended, and "
              f"--replace is what says this invocation rewrites it", file=sys.stderr)
        return CANNOT_RUN
    try:
        validator = contract()
        names = pass_names()
    except (FileNotFoundError, json.JSONDecodeError, KeyError) as broken:
        print(f"cannot run: {broken}", file=sys.stderr)
        return CANNOT_RUN

    text, problem = return_text(opts.get("from"), opts.get("from_text"))
    if problem is not None:
        print(f"cannot run: {problem}", file=sys.stderr)
        return CANNOT_RUN
    if text.lstrip().startswith("```"):
        print(f"{nid}: the return opens with a code fence; a return is one YAML mapping and "
              f"nothing else, and a fence is not stripped to find one — the subagent answers "
              f"again")
        return 1
    rendered = sorted(set(HTML_ENTITY.findall(text)))
    if rendered:
        print(f"{nid}: the return carries {', '.join(rendered)}, the escaping a notification "
              f"applies when it renders a reply; it was read from the text that relays the "
              f"subagent, not from the subagent's transcript. Name the transcript with "
              f"--from, never a copy of the notification")
        return 1
    try:
        returned = spec.load_yaml(text)
    except yaml.YAMLError as broken:
        returned, quoted = read_quoted(text, kind)
        if returned is None:
            print(f"{nid}: the return does not parse: {broken}. The subagent answers again; a "
                  f"return is never repaired by hand, because the record is a function of it")
            return 1
        print(f"{nid}: the return did not parse as written; the value on line(s) "
              f"{', '.join(map(str, quoted))} held `: ` under a key the contract types as text, "
              f"and was read quoted whole")
    if not isinstance(returned, dict):
        print(f"{nid}: the return is a {type(returned).__name__}, not a mapping")
        return 1
    kept = {"files"} if kind == "implementation" and "stands" in returned else set()
    emptied = sorted(key for key, value in returned.items() if value == [] and key not in kept)
    for key in emptied:
        # A list with nothing in it states nothing, and the contract asks for an absent field
        # rather than an empty one; refusing it would send a subagent back over no content.
        # An implementation that stands is the exception: its contract requires `files`, empty.
        del returned[key]
    stamped = [key for key in STAMPED[kind] if key in returned]
    if stamped:
        for key in stamped:
            print(f"{nid}: the return carries `{key}`, which the caller stamps; the producer "
                  f"answers for what it decided and the invocation for what it knows, and a value "
                  f"with two authors is held to neither")
        return 1

    front: dict = {"target": opts["target"],
                   "task" if kind == "implementation" else "implementation": pin_of(pinned_from)}
    if standard_file is not None:
        front["standard"] = {"at": opts["standard"], "pin": pin_of(standard_file)}
    if "run" in opts:
        front["run"] = opts["run"]
    front.update(returned)
    summary = returned.get("summary")
    what = opts["what"] or ([summary.strip()] if isinstance(summary, str) and summary.strip()
                            else [])
    body = record_body(what, opts["note"])

    problems = node_problems(front, kind, validator, names)
    problems += body_problems(body)
    problems += record_run_problems(nid, front, root)
    if kind == "implementation":
        tfront, _, _ = spec.parse_node(pinned_from)
        if isinstance(tfront, dict):
            problems += criteria_problems(tfront, front)
    door = None
    if kind == "implementation" and not problems:
        answered = held_in_declared_tests(front, pinned_from, root)
        if answered:
            print(f"{nid}: a `stands` file is a declared test and the trace binds "
                  f"{', '.join(answered)} to no file, so no adoption can bind it; the record is "
                  f"written as a delivery's, the files under `files` and each node's `encoded_at` "
                  f"naming them, for the bind to stamp and the review to judge")
            problems += node_problems(front, kind, validator, names)
    if kind == "proof":
        problems += red_run_problems(nid, body, root, front.get("run"))
    elif not problems:
        standing, door = stands_reading(nid, front, pinned_from, root)
        problems += standing
    if problems:
        for found in problems:
            print(f"{nid}: {found}")
        print(f"\n{len(problems)} problem(s); {path} was not written")
        if door is not None:
            print(door)
        return 1

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("---\n" + yaml.safe_dump(front, sort_keys=False, allow_unicode=True)
                    + "---\n" + body, encoding="utf-8")
    pin = pin_of(path)
    print(f"{'replaced' if replaced else 'wrote'} {path}")
    print(f"  pin {pin}")
    for key in emptied:
        print(f"  `{key}: []` read as absent: an empty list states nothing")
    proof = root / "proof" / epic / f"{slug}.md"
    if kind == "implementation" and proof.is_file():
        pfront, _, _ = spec.parse_node(proof)
        pinned = pfront.get("implementation") if isinstance(pfront, dict) else None
        if pinned != pin:
            print(f"  proof/{epic}/{slug} pins {pinned}, which this record no longer is; the "
                  f"proof is rewritten whole with --write-proof --replace, under the same --note "
                  f"lines, so that it pins the record as it now stands")
    return 0


def check_contract() -> Draft202012Validator:
    """The validator for a source check record. Held here rather than in a script of its own for
    the reason the reconciliation record is held in trace.py: a record has its validation where the
    thing it is about lives, and what this one is about is a standard, whose every other check is
    already here."""
    contract = PLUGIN_ROOT / "schemas" / "check.json"
    if not contract.is_file():
        raise FileNotFoundError(f"{contract} is missing; nothing can be validated without it")
    return Draft202012Validator(json.loads(contract.read_text(encoding="utf-8")))


def check_record(named: str, target_root: str) -> int:
    """Validate one source check record: its own contract, then every citation against the registry
    it pins, read fresh from the project's own path.

    The citation checks are the same three a review's are held to, and being the same is the point
    rather than a saving. A rule cited here and a rule cited in a review are answerable to one
    registry, and a reading that could cite a rule a tool decides — or hang one on a file that
    rule's scope does not reach — would produce findings a reader cannot tell from a review's while
    being held to less than a review's are."""
    try:
        validator = check_contract()
        standard_validator = standard_contract()
    except (FileNotFoundError, json.JSONDecodeError) as broken:
        print(f"cannot run: {broken}", file=sys.stderr)
        return CANNOT_RUN

    path, target = Path(named), Path(target_root)
    if not path.is_file():
        print(f"cannot run: {path} does not exist", file=sys.stderr)
        return CANNOT_RUN
    if not target.is_dir():
        print(f"cannot run: {target} is not a directory", file=sys.stderr)
        return CANNOT_RUN
    if path.parent.name != "siegard-check":
        print(f"cannot run: {path} does not sit under siegard-check/; a record of source held to "
              f"a standard lives beside the trace, and one filed anywhere else is a reading the "
              f"next reader has no way to find", file=sys.stderr)
        return CANNOT_RUN

    front, body, unreadable = spec.parse_node(path)
    if front is None:
        print(f"{path.name}: {unreadable}")
        return 1

    problems = [f"{'.'.join(str(p) for p in e.absolute_path) or 'top level'}: {e.message}"
                for e in sorted(validator.iter_errors(front), key=str)]
    problems += body_problems(body)
    if not problems:
        problems += check_citation_problems(front, target, standard_validator)

    for problem in problems:
        print(f"{path.name}: {problem}")
    if problems:
        print(f"\n{len(problems)} problem(s).")
        return 1

    findings = listed(front, "findings")
    reviewed = listed(front, "reviewed")
    print(f"check record sound: {path.name} holds {len(findings)} finding(s) over "
          f"{len(reviewed)} file(s) of target {front.get('target')}")
    print("  the rules a tool decides were not read here and are not answered by this record; "
          "they are the project's own suite's, over its whole tree")
    return 0


def tally(values: list[str]) -> str:
    """`a 3, b 1` — counts by value, most first, ties by name; `none` where the list is empty."""
    counts: dict[str, int] = {}
    for value in values:
        counts[value] = counts.get(value, 0) + 1
    ordered = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return ", ".join(f"{value} {count}" for value, count in ordered) or "none"


def print_findings(named: str) -> int:
    """One review's findings as counts, read from the record alone. Every group here is a field
    the record already carries — the pass, a conformance finding's `kind`, a standard finding's
    `cites`, a failure's `cause`, the file — so the counts are a reading of the record and never
    a reading of the evidence. A conformance finding with no `kind` is counted apart, as the
    record's gap, never guessed into a group."""
    path = Path(named)
    if not path.is_file():
        print(f"cannot run: {path} does not exist", file=sys.stderr)
        return CANNOT_RUN
    front, _, unreadable = spec.parse_node(path)
    if front is None:
        print(f"cannot run: {path.name}: {unreadable}", file=sys.stderr)
        return CANNOT_RUN
    if "reviewed" not in front:
        print(f"cannot run: {path.name} carries no `reviewed`; --findings reads a review record",
              file=sys.stderr)
        return CANNOT_RUN
    findings = [f for f in listed(front, "findings") if isinstance(f, dict)]
    by_pass = {name: [f for f in findings if f.get("pass") == name]
               for name in ("conformance", "standard", "failures", "coverage")}
    print(f"{path.name}: {len(findings)} finding(s) over {len(listed(front, 'reviewed'))} "
          f"reviewed file(s)")
    print(f"  by pass: {tally([str(f.get('pass')) for f in findings])}")
    conformance = by_pass["conformance"]
    unkinded = sum(1 for f in conformance if "kind" not in f)
    print(f"  conformance by kind: "
          f"{tally([str(f['kind']) for f in conformance if 'kind' in f])}"
          + (f"; {unkinded} carrying no `kind`" if unkinded else ""))
    print(f"  standard by rule cited: "
          f"{tally([str(f.get('cites')) for f in by_pass['standard']])}")
    print(f"  failures by cause: {tally([str(f.get('cause')) for f in by_pass['failures']])}")
    print(f"  by file: {tally([str(f.get('file', '(no file)')) for f in findings])}")
    print("  a count says how many findings share a field, never which route any takes or "
          "whether it takes one")
    for line in contested_report(path, [t for t in listed(front, "tasks") if isinstance(t, str)]):
        print(line)
    return 0


def recurring(delivery_root: str, target: str, standard: str) -> int:
    """The rules of a target's standard its past reviews cite, most cited first — «A delivery's
    producers read first the rules of their target's standard that the target's past reviews
    cite» (SPEC-007 R6). Every review record of every initiative beside the delivery root whose
    `target` is the one named is read; a rule counts once per review whose standard findings
    cite it. A rule the standard no longer holds is not printed, and nothing is printed where no
    review cites a rule it holds: the count orders what a producer reads first and decides
    nothing else."""
    root = Path(delivery_root)
    if not root.is_dir():
        print(f"cannot run: {root} is not a directory", file=sys.stderr)
        return CANNOT_RUN
    data, problems = load_standard(Path(standard), standard_contract())
    if data is None or problems:
        print(f"cannot run: {standard} does not hold together: "
              + "; ".join(problems or ["unreadable"]), file=sys.stderr)
        return CANNOT_RUN
    statements = {r["id"]: r.get("statement", "") for r in listed(data, "rules")
                  if isinstance(r, dict) and "id" in r}
    reviews = 0
    cited: dict[str, int] = {}
    for path in sorted(root.resolve().parent.glob("*/review/*.md")):
        front, _, _ = spec.parse_node(path)
        if not isinstance(front, dict) or "reviewed" not in front or front.get("target") != target:
            continue
        reviews += 1
        for rule in {f.get("cites") for f in listed(front, "findings")
                     if isinstance(f, dict) and f.get("pass") == "standard"}:
            if rule in statements:
                cited[rule] = cited.get(rule, 0) + 1
    for rule, count in sorted(cited.items(), key=lambda item: (-item[1], item[0])):
        print(f"{rule} — cited in {count} of {reviews} reviews of target {target} — "
              f"{' '.join(statements[rule].split())}")
    return 0


def quoted_lines(evidence: str) -> list[str]:
    """The lines a finding's evidence quotes from its file: the longest line of each excerpt the
    evidence separates with `[...]`, spacing collapsed, and only one long enough to name a
    place — a short line such as a closing brace is held by too many places to say anything."""
    found = []
    for excerpt in str(evidence).split("[...]"):
        lines = [" ".join(line.split()) for line in excerpt.splitlines()]
        longest = max(lines, key=len, default="")
        if len(longest) >= 15:
            found.append(longest)
    return found


def standing(delivery_root: str, target: str, source_root: str, rules: list[str],
             files: list[str]) -> int:
    """The standard findings of a target's past reviews whose quoted source still stands —
    «The standard findings of a target's past reviews whose quoted source still stands are a
    report, never a verdict» (SPEC-007 R7). A finding is held to the lines its evidence quotes:
    the review's commit must have held them, or the finding is not decidable from them; the
    file holding them still is what stands. Two reviews recording one finding over the same
    lines are one."""
    root, source = Path(delivery_root), Path(source_root)
    if not root.is_dir() or not source.is_dir():
        print(f"cannot run: {root if not root.is_dir() else source} is not a directory",
              file=sys.stderr)
        return CANNOT_RUN
    top = subprocess.run(["git", "-C", str(source), "rev-parse", "--show-toplevel"],
                         capture_output=True, text=True).stdout.strip()
    counts = {"stand": 0, "changed": 0, "gone": 0, "undecidable": 0}
    seen: set[tuple] = set()
    held: dict[str, list[tuple[str, str, str, str]]] = {}
    reviews = 0
    for path in sorted(root.resolve().parent.glob("*/review/*.md")):
        front, _, _ = spec.parse_node(path)
        if not isinstance(front, dict) or "reviewed" not in front or front.get("target") != target:
            continue
        reviews += 1
        commit = subprocess.run(["git", "-C", str(path.parent), "log", "-1", "--format=%H",
                                 "--diff-filter=A", "--", path.name],
                                capture_output=True, text=True).stdout.strip()
        for finding in listed(front, "findings"):
            if not isinstance(finding, dict) or finding.get("pass") != "standard" \
                    or not finding.get("file"):
                continue
            name, rule = str(finding["file"]), str(finding.get("cites"))
            if (rules and rule not in rules) or (files and name not in files):
                continue
            lines = quoted_lines(finding.get("evidence", ""))
            key = (name, rule, tuple(lines))
            if key in seen:
                continue
            seen.add(key)
            file = source / name
            if commit and top:
                spelled = os.path.relpath(file.resolve(), top)
                then = subprocess.run(["git", "-C", top, "show", f"{commit}:{spelled}"],
                                      capture_output=True, text=True).stdout
                lines = [line for line in lines if line in " ".join(then.split())]
            if not lines:
                counts["undecidable"] += 1
            elif not file.is_file():
                counts["gone"] += 1
            elif all(line in " ".join(file.read_text(encoding="utf-8", errors="replace").split())
                     for line in lines):
                counts["stand"] += 1
                held.setdefault(name, []).append(
                    (rule, path.stem, lines[0], " ".join(str(finding.get("correction", "")).split())))
            else:
                counts["changed"] += 1
    print(f"standing: {counts['stand']} finding(s) of target {target} stand in {len(held)} "
          f"file(s); {counts['changed']} changed since, {counts['gone']} in files since removed, "
          f"{counts['undecidable']} not decidable from their evidence — over {reviews} review(s)")
    for name, entries in sorted(held.items(), key=lambda item: (-len(item[1]), item[0])):
        cited = ", ".join(sorted({rule for rule, _, _, _ in entries}))
        print(f"- {name} — {cited} ({len(entries)} finding(s))")
        for rule, review, line, correction in entries:
            print(f"    {rule} ({review}): {line[:120]}"
                  + (f" → {correction[:160]}" if correction else ""))
    return 0


def contested_report(review: Path, tasks: list[str]) -> list[str]:
    """Every disagreement the proof of a reviewed task recorded under `contested`, whole and by
    task, as the person's to settle. «A review's report relays, whole and by task, every
    disagreement the proof of a task it reviews recorded under `contested`, as the person's to
    settle; the review neither settles nor ranks it.» (SPEC-004 R29) The script transcribes them
    so that whether one reaches the person never rests on a reader choosing to quote it. A task
    with no proof — one delivered as the substrate alone owes none — has nothing to relay; a proof
    that does not parse is named as not read."""
    root = review.parent.parent
    lines: list[str] = []
    for task in tasks:
        proof = root / "proof" / f"{task.removeprefix('task/')}.md"
        if not proof.is_file():
            continue
        front, _, _ = spec.parse_node(proof)
        if front is None:
            lines.append(f"  {task}: {proof.relative_to(root).as_posix()} does not parse; its "
                         f"disagreements, if any, were not read")
            continue
        for entry in listed(front, "contested"):
            if isinstance(entry, dict):
                lines.append(f"  {task}:\n    what: {entry.get('what')}\n    why: {entry.get('why')}")
    if not lines:
        return []
    count = sum(1 for line in lines if "\n    what: " in line)
    return [f"\n{count} disagreement(s) the proofs recorded under `contested`, each the person's "
            f"to settle — the review neither settles nor ranks them:", *lines]


def check_citation_problems(front: dict, target: Path, validator) -> list[str]:
    """Every citation a check record makes, resolved against the standard it pins — declared, left
    to a reading, and in scope for the file. Held to the file set too: a finding outside it is a
    finding over something nobody said was under check."""
    # No node prefix: a check record is one file, and the reader already knows which.
    data, at, problems = standard_of(None, front, target, validator)
    if data is None:
        return problems
    rules = rules_of(data)
    reviewed = [p for p in listed(front, "reviewed") if isinstance(p, str)]

    # `unread` is the half of the file set this check did not read. Both statements its own
    # description makes are held here: an unread path is a path the set names, and a finding
    # cannot come out of a file nobody opened.
    unread = [p for p in listed(front, "unread") if isinstance(p, str)]
    for index, where in enumerate(unread):
        if where not in reviewed:
            problems.append(f"unread[{index}] names {where}, which `reviewed` does not list; "
                            f"unread names the files of the set that could not be read")

    for index, finding in enumerate(listed(front, "findings")):
        if not isinstance(finding, dict):
            continue
        cited, where = finding.get("cites"), finding.get("file")
        if isinstance(where, str) and where not in reviewed:
            problems.append(f"findings[{index}] is in {where}, which `reviewed` does not list; a "
                            f"finding outside the file set is a finding over something nobody "
                            f"said was under check")
        elif isinstance(where, str) and where in unread:
            problems.append(f"findings[{index}] is in {where}, which `unread` says this check "
                            f"could not read; a finding out of a file nobody opened states more "
                            f"than the reading has")
        if not isinstance(cited, str):
            continue
        rule = rules.get(cited)
        if rule is None:
            problems.append(f"findings[{index}] cites {cited}, which {at} does not declare")
        elif rule.get("decided_by") != "reading":
            problems.append(f"findings[{index}] cites {cited}, which {at} says a tool decides; a "
                            f"rule a linter or a compiler decides exactly is answered by the "
                            f"project's own suite, and re-deciding it in a model has strictly "
                            f"worse recall at more cost")
        elif isinstance(where, str) and not in_scope(rule, [where]):
            problems.append(f"findings[{index}] cites {cited} against {where}, which that rule's "
                            f"scope does not reach")
    return problems


def declared_standards(target: Path) -> dict[str, str | None]:
    """The registry the project file declares for each target, by key, spelled from that target's
    source root — the way a record spells the path it pins — or `None` where the project declares
    it follows none. A target the file declares nothing for is absent. Read from `siegard.json`
    as `target_roots` reads it, and as JSON only: whether the registry holds together is
    `--standard`'s question."""
    roots, _ = target_roots(target)
    home = project.toplevel_of(target)
    try:
        declared = json.loads((home / "siegard.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    if not roots or not isinstance(declared, dict) or "standard" not in declared:
        return {}
    named = declared["standard"]
    if not isinstance(named, dict):
        named = {key: named for key in roots}
    return {key: None if named[key] is None else Path(os.path.relpath(home / named[key], root)).as_posix()
            for key, root in roots.items()
            if key in named and (named[key] is None or isinstance(named[key], str))}


def standards_held(nodes: dict[str, dict], target: Path) -> list[str]:
    """The standards this root's records were written against, how many pin each, and where a
    record pins none or another than its target declares. It is here because the one thing that
    silences the whole standard half of this framework is nobody naming a registry, and that is
    invisible from inside an invocation: a delivery written against no rules and one written
    against rules nobody handed over produce the same clean output. The root is what remembers.
    A path earlier records name, beside an invocation naming none, is the regression this line
    exists to make visible, and so is a record that pins none where the project declares one — a
    statement and never a refusal, because an invocation may name another registry on purpose and
    a record written before a declaration changed is not wrong for having been written. The far
    end is named: the first three records, so a reader can open them. A record pinning the
    declared registry at an earlier version is named too: the run it owes is the one that
    version declared, which `owed_run_problems` does not hold it past, and a reader who finds no
    refusal over a record that captured no run finds here why."""
    roots, _ = target_roots(target)
    pinned: dict[tuple[str, str], int] = {}
    for node in nodes.values():
        declared = node["front"].get("standard")
        if isinstance(declared, dict) and isinstance(declared.get("at"), str):
            key = (str(node["front"].get("target")), declared["at"])
            pinned[key] = pinned.get(key, 0) + 1
    lines = [f"{at} (target {key}): pinned by {count} record(s); an invocation naming no "
             f"standard now writes source these rules will still be read against"
             for (key, at), count in sorted(pinned.items())]

    def said(ids: list[str]) -> str:
        return ", ".join(ids[:3]) + (f" and {len(ids) - 3} more" if len(ids) > 3 else "")

    for key, declared_at in sorted(declared_standards(target).items()):
        if declared_at is None:
            continue
        none: list[str] = []
        other: dict[str, list[str]] = {}
        earlier: list[str] = []
        for nid, node in sorted(nodes.items()):
            front = node["front"]
            if node["kind"] not in ("implementation", "proof", "review") \
                    or str(front.get("target")) != key:
                continue
            held = front.get("standard")
            at = held.get("at") if isinstance(held, dict) else None
            if not isinstance(at, str):
                none.append(nid)
            elif at != declared_at:
                other.setdefault(at, []).append(nid)
            elif key in roots and registry_moved(front, roots[key]):
                earlier.append(nid)
        if earlier:
            lines.append(f"target {key}: {len(earlier)} record(s) pin an earlier version of "
                         f"{declared_at} ({said(earlier)}); each owes the run that version "
                         f"declared, and a step declared since is owed by the records written "
                         f"since")
        if none:
            lines.append(f"target {key}: {len(none)} record(s) pin no standard while siegard.json "
                         f"declares {declared_at} ({said(none)}); what they hold was not written "
                         f"or read against its rules")
        for at, ids in sorted(other.items()):
            lines.append(f"target {key}: {len(ids)} record(s) pin {at}, not the {declared_at} "
                         f"siegard.json declares ({said(ids)})")
    return lines


def substrate_absences(plan_nodes: dict[str, dict], delivered: set[str],
                       target: Path) -> dict[str, tuple[list[str], list[str]]]:
    """Every outstanding task that builds the substrate, with what it declared and what of it the
    tree does not hold yet.

    It is here because this barrier is real and invisible. The task that produces what every rule
    needs takes no dependency edge and never will: an edge from every other task to it would be a
    fact somebody had to keep true by hand, so the plan states the artifacts instead and each
    delivery refuses on their absence. The consequence is that `waits on` alone is silent about
    the one task whose absence stops all the others, and a
    caller reading only it picks a task that will stop before it writes.

    Existence is the whole of the question, exactly as it is for what a registry presupposes:
    whether a manifest declares the right script is decided by running it, and a framework that
    read one would be reading a stack it ships no knowledge of."""
    absences: dict[str, tuple[list[str], list[str]]] = {}
    for tid in sorted(plan_nodes):
        node = plan_nodes[tid]
        if node["kind"] != "task" or tid in delivered:
            continue
        produces = [p for p in listed(node["front"], "produces") if isinstance(p, str)]
        absent = [p for p in produces if not (target / p).exists()]
        if absent:
            absences[tid] = (produces, absent)
    return absences


def scope_of(plan_nodes: dict[str, dict], named: list[str]) -> tuple[list[str], list[str],
                                                                     list[str]]:
    """The tasks a restricted scope carries: those it names, and every task of the same plan
    they depend on, transitively. An epic names the tasks filed under it. The dependencies are
    returned apart because a goal that names an epic and delivers a task outside it says so, and
    an id the plan does not hold is a refusal, never an empty scope: a scope that reaches nothing
    reports every task of it delivered."""
    tasks = {tid for tid, node in plan_nodes.items() if node["kind"] == "task"}
    problems: list[str] = []
    chosen: set[str] = set()
    for ref in named:
        if ref.startswith("epic/"):
            under = {tid for tid in tasks if tid.split("/")[1] == ref[len("epic/"):]}
            if ref not in plan_nodes and not under:
                problems.append(f"{ref} is no epic of this plan")
            chosen |= under
        elif ref in tasks:
            chosen.add(ref)
        else:
            problems.append(f"{ref} is no task of this plan; a scope names epic/<name> or "
                            f"task/<epic>/<name>")
    carried = set(chosen)
    pending = sorted(chosen)
    while pending:
        tid = pending.pop()
        for dep in listed(plan_nodes[tid]["front"], "depends_on"):
            if isinstance(dep, str) and dep in tasks and dep not in carried:
                carried.add(dep)
                pending.append(dep)
    return sorted(chosen), sorted(carried - chosen), problems


REPIN_MARK = "the record answers a task that has since changed"


def repinned_tasks(nodes: dict[str, dict], work: Path) -> set[str]:
    """Tasks whose implementation record pins the task file as it no longer stands — a task
    re-planned since it was delivered, by a re-bind or a reworded criterion. In the outstanding
    report these are owed a delivery again, never a refusal of the whole report: the re-plan that
    moved the pin is a step the route itself takes, and the answer to it is the next delivery."""
    moved = set()
    for nid, node in nodes.items():
        if node["kind"] != "implementation":
            continue
        declared, actual = node["front"].get("task"), task_pin(work, task_of(nid))
        if isinstance(declared, str) and actual is not None and declared != actual:
            moved.add(task_of(nid))
    return moved


def outstanding_report(nodes: dict[str, dict], plan_nodes: dict[str, dict],
                       target: Path, scope: list[str] | None = None,
                       repinned: set[str] | None = None) -> str:
    """What the plan still holds and the delivery does not — derived from the records every
    time, which is why no field records it.

    It answers one question, and it answers it in the four terms a delivery actually stops on. A
    task waits on the dependencies it declares: a fact of the plan, read here rather than tracked.
    It waits on the substrate, where a task of this plan produces what the tree does not hold. And
    it waits on a person, where its `## Notes` still carries a standing `BLOCKING, from the
    specification —` entry. And it waits on a re-bind, where a node it implements no longer
    computes to the anchor plan.json holds for it. The first was the only one this report named,
    and the others were left to whoever read the files — which is how a caller chose a task that
    stopped two commands later, and how the deliverable set the handoff describes in words stayed
    something nobody computed. Beside those it quotes the underdetermined entries, which stop nothing: they are
    what a task's tests must exclude, `/implement-task` hands them to the test-author quoted
    whole, and a set a script read is a set no eye had to collect.

    None of the four is a refusal here. This writes nothing and exits 0 over every state it can
    describe; the refusals are the records' — a record written over a blocked task, over a
    dependency nothing proves, or over a node that moved, is refused where the record is
    validated — and the skill about to write one is where the entry is quoted and both doors
    handed over ready to open. A
    dependency is waited on until it is settled: delivered and proven, or delivered as the
    substrate alone. That one is named apart and counted delivered — «A task delivered as the
    substrate alone — it declares `produces`, and nothing it wrote is a file a rule of its standard
    reaches — owes no proof» (SPEC-004 R23) — so the line a goal reads stands over it."""
    repinned = repinned or set()
    delivered = {task_of(nid) for nid, node in nodes.items()
                 if node["kind"] == "implementation"} - repinned
    proven = {task_of(nid) for nid, node in nodes.items() if node["kind"] == "proof"} - repinned
    roots, _ = target_roots(target)
    settled = settled_tasks(nodes, plan_nodes, roots, standard_contract()) - repinned
    tasks = [tid for tid in sorted(plan_nodes) if plan_nodes[tid]["kind"] == "task"]
    absences = substrate_absences(plan_nodes, delivered, target)

    # The substrate alone is the one unproven task counted delivered; every other is named.
    alone = settled - proven
    lines: list[str] = []
    substrate: list[str] = []
    ready: list[str] = []
    heading: list[str] = []
    if scope is not None:
        chosen, carried, _ = scope_of(plan_nodes, scope)
        tasks = [tid for tid in tasks if tid in chosen or tid in carried]
        absences = {tid: found for tid, found in absences.items() if tid in tasks}
        heading.append(f"scope: {', '.join(scope)} — {len(chosen)} task(s)"
                       + (f", and {len(carried)} it depends on: {', '.join(carried)}"
                          if carried else ""))
    for tid in tasks:
        front = plan_nodes[tid]["front"]
        if tid in delivered:
            if tid in alone:
                substrate.append(f"{tid}: implemented as the substrate alone, which owes no proof")
            elif tid not in proven:
                lines.append(f"{tid}: implemented, and no proof record holds it up"
                             + ("" if tid in settled else
                                "; nothing that builds on it is deliverable until one does"))
            continue
        waits = [t for t in listed(front, "depends_on")
                 if isinstance(t, str) and t not in settled]
        notes = plan_nodes[tid].get("notes") or ""
        blocking = plan.blocking_notes_of(notes)
        # Underdetermined entries bar nothing — they travel with the task to whoever writes the
        # tests — and they are quoted here so that set reaches /implement-task from a reading
        # rather than assembled by eye out of the task file.
        underdetermined = plan.underdetermined_notes_of(notes)
        rebind = plan_nodes[tid].get("moved") or []
        said = ["its record answers the task before it changed: deliver it again against the "
                "task as it stands" if tid in repinned else "no record"]
        if waits:
            said.append(f"waits on {', '.join(sorted(waits))}")
        for ref in rebind:
            said.append(f"waits on a re-bind: {ref} moved since the plan was derived "
                        f"(/plan-work over this slug)")
        if tid in absences:
            said.append("produces the substrate every other delivery waits on")
        if blocking:
            said.append(f"{len(blocking)} standing BLOCKING note(s), which only a person settles")
        if underdetermined:
            said.append(f"{len(underdetermined)} UNDERDETERMINED note(s) the proof must exclude")
        lines.append(f"{tid}: {'; '.join(said)}")
        if tid in absences:
            produces, absent = absences[tid]
            lines += [f"  {path}: {'ABSENT' if path in absent else 'stands'}"
                      for path in produces]
        lines += [f"  {entry}" for entry in blocking + underdetermined]
        if not waits and not blocking and not rebind:
            ready.append(tid)

    if any(tid not in delivered for tid in tasks):
        if absences:
            ready = [tid for tid in ready if tid in absences]
        lines.append(deliverable_line(ready, bool(absences)))
    if not lines:
        lines = ["every task has a record, and every record its proof" if scope is None else
                 "every task in the scope has a record, and every record its proof"]
    lines += substrate
    # A task owed a delivery again is owed its review after that delivery, so only a task whose
    # records stand is named here; the line bars nothing, and the done line above ignores it.
    owed = reviews_owed(nodes, plan_nodes, pass_names(), target_roots(target)[0])
    lines += [f"{tid}: owed a review — no review answers it as it stands: {'; '.join(said)}"
              for tid, said in sorted(owed.items()) if tid in tasks and tid in delivered]
    named = {t for node in nodes.values() if node["kind"] == "review"
             for t in listed(node["front"], "tasks") if isinstance(t, str)}
    lines += [f"{tid}: never reviewed — no review names it"
              for tid in sorted(tasks) if tid in delivered and tid not in named]
    return "\n".join(heading + lines + standards_held(nodes, target))


def deliverable_line(ready: list[str], barred: bool) -> str:
    """The set a caller may deliver now, stated once from the same pass that printed the reasons —
    so it can disagree with none of them. It is not a schedule and it is not an order: the plan
    refuses to hold either, and any of these may be taken next."""
    if not ready:
        return ("deliverable now: none — every task without a record waits on something named "
                "above")
    named = ", ".join(ready)
    if barred:
        return (f"deliverable now: {named} — the task(s) building what the tree does not hold. "
                f"Every other delivery stops before it writes while an artifact above is ABSENT, "
                f"so this is the whole of the set until one of these holds a record")
    parallel = ("" if len(ready) < 2 else
                " Any of them may also be delivered concurrently, one git worktree each — the"
                " preconditions and the two conflicts to expect are in this script's own"
                " docstring, and nothing here orchestrates it. Each worktree runs the ordinary"
                " /implement-task; delegating a whole delivery to one general-purpose agent is"
                " not that route — an agent cannot spawn the two producers, so the"
                " implementation and its proof land in one context, which is the pair this"
                " discipline exists to keep apart.")
    return (f"deliverable now: {named} — no record, nothing they wait on, no standing BLOCKING "
            f"note. Which one is the caller's to choose; nothing here orders them.{parallel}")


def substrate_report(data: dict, tree: Path) -> tuple[list[str], int]:
    """Which artifacts this registry presupposes the tree holds, and which it does not. Existence
    is the whole of the question: whether a manifest declares the right script is decided by
    running it, and a framework that read one would be reading a stack it ships no knowledge of.
    The absent ones carry the rules they take with them, because a refusal saying an artifact is
    missing tells nobody what it costs, and one naming eleven rules that cannot be applied tells
    them exactly."""
    lines, absent = [], 0
    for entry in listed(data, "presupposes"):
        if not isinstance(entry, dict) or not isinstance(entry.get("path"), str):
            continue  # the contract already reported the shape
        where = entry["path"]
        rules = ", ".join(r for r in listed(entry, "rules") if isinstance(r, str))
        if (tree / where).exists():
            lines.append(f"  {where}: stands, and {rules} can be applied")
            continue
        absent += 1
        lines.append(f"  {where}: ABSENT — {entry.get('provides', '')}".rstrip())
        lines.append(f"      unanswerable while it is: {rules}")
    return lines, absent


def decides_report(data: dict, specification: Path) -> tuple[list[str], list[str]]:
    """Which Architecture Constraints this registry's steps decide, resolved against the
    specification, and which constraints the specification holds that no step decides. Existence is
    the whole of what is decided here, exactly as it is for what a registry presupposes: the nodes
    are read through spec.py's own collection and nothing more is asked of them, so a specification
    still being authored answers the same as a sound one. A `decides` naming a node the
    specification does not hold is a problem — a step holding the tree to a constraint nobody wrote
    decides nothing anybody can weigh. A constraint no step decides is a line and never a problem:
    it is held by reading alone, and naming which ones is what this report exists for."""
    nodes, _ = spec.collect(specification, spec.contracts())
    constraints = {identity for identity, node in nodes.items() if node["cls"] == "constraint"}
    decided: set[str] = set()
    lines: list[str] = []
    problems: list[str] = []
    for command in listed(data, "commands"):
        if not isinstance(command, dict) or not isinstance(command.get("step"), str):
            continue
        named = [c for c in listed(command, "decides") if isinstance(c, str)]
        if not named:
            continue
        lines.append(f"    {command['step']} decides {', '.join(named)}")
        for identity in named:
            if identity in constraints:
                decided.add(identity)
            else:
                problems.append(f"the step `{command['step']}` decides {identity}, which "
                                f"{specification} does not hold; a step holding the tree to a "
                                f"constraint nobody wrote decides nothing anybody can weigh")
    undecided = sorted(constraints - decided)
    if undecided:
        lines.append(f"    no step decides {', '.join(undecided)}: held by reading alone")
    elif constraints:
        lines.append("    every constraint the specification holds is decided by a step")
    else:
        lines.append(f"    {specification} holds no constraint")
    return lines, problems


def worktreeinclude_paths(data: dict, target_root: Path) -> list[str]:
    """Every `presupposes[].path` this registry declares, joined onto the target source root and
    printed as a `.worktreeinclude` line — the paths a fresh worktree needs carried in because git
    never carries a gitignored file across one. A path git already tracks is harmless to list
    twice; deciding which of these git ignores would read a stack this framework ships no
    knowledge of, so nothing here tries."""
    paths = []
    for entry in listed(data, "presupposes"):
        if isinstance(entry, dict) and isinstance(entry.get("path"), str):
            paths.append((target_root / entry["path"]).as_posix())
    return paths


def write_worktreeinclude(paths: list[str], dest: Path) -> list[str]:
    """`paths` merged into `dest`, one per line, in the order first seen — an existing line a
    consumer wrote by hand for something this registry does not declare is left standing, since
    this never repairs a file it does not own outright. Returns the lines actually added."""
    existing = dest.read_text(encoding="utf-8").splitlines() if dest.is_file() else []
    seen = set(existing)
    added = [p for p in paths if p not in seen]
    if added:
        with dest.open("a", encoding="utf-8") as handle:
            for path in added:
                handle.write(path + "\n")
    return added


def run_worktreeinclude(named: str, target: str, write: bool) -> int:
    """`--worktreeinclude`'s own body: load the registry, resolve `presupposes` onto the target
    source root, and either print the lines or merge them into `.worktreeinclude` in the current
    directory — the file the harness reads at the repository root, which this never assumes it
    is standing in."""
    try:
        validator = standard_contract()
    except (FileNotFoundError, json.JSONDecodeError) as broken:
        print(f"cannot run: {broken}", file=sys.stderr)
        return CANNOT_RUN
    path = Path(named)
    data, problems = load_standard(path, validator)
    for problem in problems:
        print(f"{path.name}: {problem}")
    if data is None:
        print(f"\n{len(problems)} problem(s). Nothing is printed or written from a registry that "
              f"does not hold together.")
        return 1
    target_root = Path(target)
    if not target_root.is_dir():
        print(f"cannot run: target source root {target_root} is not a directory", file=sys.stderr)
        return CANNOT_RUN
    paths = worktreeinclude_paths(data, target_root)
    if not paths:
        print("it presupposes nothing, so there is nothing a worktree needs carried in")
        return 0
    if not write:
        print("\n".join(paths))
        return 0
    dest = Path(".worktreeinclude")
    added = write_worktreeinclude(paths, dest)
    if added:
        print(f"{dest}: added {len(added)} line(s):")
        print("\n".join(f"  {p}" for p in added))
    else:
        print(f"{dest}: already carries every path this registry presupposes")
    return 0


FRAMEWORK_FILES = ("siegard.json", "siegard-trace.json", "siegard-reconcile", "siegard-check",
                   ".worktreeinclude")
FRAMEWORK_ROOTS = ("specification_root", "work_root", "delivery_root", "telemetry_root")


def framework_paths(home: Path) -> list[Path]:
    """Every path at the project's toplevel that the framework writes rather than a delivery:
    the roots `siegard.json` declares, and the files beside it the scripts own. A delivery into a
    target that is the whole tree writes its records under one of these, and none of them is the
    change a review reads source for."""
    found = [home / name for name in FRAMEWORK_FILES]
    try:
        declared = json.loads((home / "siegard.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return found
    if isinstance(declared, dict):
        found += [home / declared[key] for key in FRAMEWORK_ROOTS
                  if isinstance(declared.get(key), str) and declared[key].strip()]
    return found


def record_paths(front: dict | None) -> set[str]:
    """The paths an implementation record says its task wrote or stands at: `files` and
    `stands`, each relative to the record's target source root."""
    if not isinstance(front, dict):
        return set()
    written = {entry["path"] for entry in front.get("files") or []
               if isinstance(entry, dict) and isinstance(entry.get("path"), str)}
    return written | {path for path in front.get("stands") or [] if isinstance(path, str)}


def names_test(entry: object, file: str, name: str | None) -> bool:
    """Whether one proof `tests` entry is the test named: the same file, and — where a name is
    given — the same name, or a runner's full name ending in it after a `>` or `›` separator, the
    way a runner prints a test nested under its suites."""
    if not isinstance(entry, dict) or entry.get("file") != file:
        return False
    if name is None:
        return True
    recorded = entry.get("name")
    if not isinstance(recorded, str):
        return False
    return name == recorded or any(name.endswith(f"{mark} {recorded}") for mark in (">", "›"))


def test_exit(owners: list[tuple[str, bool, list[str] | None]]) -> str:
    """The exit a red the diagnosis reads as `test` takes, from each owning task's plan state
    and the files it shares with this task — «Where every plan whose proof names the test is
    closed, this delivery adopts the test whatever the files share» (SPEC-004 R25). Otherwise a
    live owner sharing no file is the one a proof-only re-delivery answers, and any one of them
    decides it; where every live owner shares a file, the test is this delivery's to rewrite.
    Before this task's record exists — a build red — what a live owner shares is unread
    (`None`), and the exit says what decides it."""
    if all(closed for _, closed, _ in owners):
        return "adopt"
    unread = [owner for owner, closed, shared in owners if not closed and shared is None]
    if unread:
        return ("rewrite where the implementer's return names a file the record of "
                + ", ".join(unread) + " names, else re-deliver " + ", ".join(unread))
    blocking = [owner for owner, closed, shared in owners if not closed and not shared]
    if blocking:
        return "re-deliver " + ", ".join(blocking)
    return "rewrite"


def test_owner(delivery: str, task: str, tests: list[str]) -> int:
    """`--test-owner`'s own body: which exit a suite red on a test this delivery's test-author
    did not write takes, read from the records and the plans' closure, never from a session's
    reading of them. Each owning proof is one that names the test in its `tests` under the same
    target; its plan is closed where `closure.md` sits at its work root; the files shared are the
    paths both implementation records name. A query: it prints the answer and exits 0, and
    refuses only what it cannot read."""
    root = Path(delivery)
    if not root.is_dir():
        print(f"cannot run: delivery root {root} is not a directory", file=sys.stderr)
        return CANNOT_RUN
    home = project.toplevel_of(root.resolve())
    try:
        declared = json.loads((home / "siegard.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as broken:
        print(f"cannot run: the project file at {home / 'siegard.json'} cannot be read: {broken}",
              file=sys.stderr)
        return CANNOT_RUN
    delivery_root = declared.get("delivery_root") if isinstance(declared, dict) else None
    work_root = declared.get("work_root") if isinstance(declared, dict) else None
    if not isinstance(delivery_root, str) or not isinstance(work_root, str):
        print(f"cannot run: {home / 'siegard.json'} declares no delivery_root or no work_root",
              file=sys.stderr)
        return CANNOT_RUN
    task_path = task[len("task/"):] if task.startswith("task/") else task
    record = root / "implementation" / f"{task_path}.md"
    mine: set[str] | None = None
    target = None
    if record.is_file():
        own, _, unreadable = spec.parse_node(record)
        if not isinstance(own, dict) or unreadable:
            print(f"cannot run: the implementation record at {record} cannot be read: "
                  f"{unreadable}", file=sys.stderr)
            return CANNOT_RUN
        target, mine = own.get("target"), record_paths(own)
    slug = root.resolve().name
    deliveries = (home / delivery_root).resolve()
    proofs = []
    for path in sorted(deliveries.glob("*/proof/**/*.md")):
        relative = path.relative_to(deliveries)
        owner_slug, owner_task = relative.parts[0], "/".join(relative.parts[2:])[:-len(".md")]
        if (owner_slug, owner_task) == (slug, task_path):
            continue
        front, _, unreadable = spec.parse_node(path)
        if isinstance(front, dict) and not unreadable \
                and (target is None or front.get("target") == target):
            proofs.append((owner_slug, owner_task, front))
    for named in tests:
        file, _, name = named.partition("::")
        owners = []
        print(f"{named}:")
        for owner_slug, owner_task, front in proofs:
            if not any(names_test(entry, file, name or None) for entry in front.get("tests") or []):
                continue
            closed = (home / work_root / owner_slug / plan.CLOSURE_FILE).is_file()
            theirs = deliveries / owner_slug / "implementation" / f"{owner_task}.md"
            held = record_paths(spec.parse_node(theirs)[0]) if theirs.is_file() else set()
            shared = None if mine is None else sorted(mine & held)
            owner = f"{owner_slug}/{owner_task}"
            owners.append((owner, closed, shared))
            if shared is None and closed:
                said = "no record of this task yet, and a closed plan is adopted whatever is shared"
            elif shared is None:
                said = ("no record of this task yet; the owner's names "
                        + (", ".join(sorted(held)) or "no file"))
            else:
                said = f"shares {', '.join(shared)}" if shared else "shares no file"
            print(f"  {owner} — plan {'closed' if closed else 'live'}, {said}")
        if not owners:
            print("  no other task's proof names it, so no plan holds it")
        print(f"  exit, for a red the diagnosis reads as `test`: {test_exit(owners)}")
    return 0


RED_GUARD = "red-guard.json"


def red_guard(verb: str, target: str) -> int:
    """`--red-guard`'s own body: «The implementer changes no file the project declares as its tests
    but those the test-author already wrote, and a declared test changed since the implementer was
    spawned is put back and ends the invocation» (SPEC-004 R32). `hold` runs before the
    implementer is spawned and records every path pending under the target — the test-author's
    files — with its bytes, at the repository's git directory, never in the tree a record names;
    `check` runs after it returns and names each path the target declares as a test whose state
    differs from the hold; `restore` writes each such path back to the state the hold recorded,
    or to `HEAD`'s where the hold found it unchanged. Which paths are tests is `project.py`'s
    match over the target's declared scopes, the same one `--declared-tests` answers."""
    import base64
    import trace

    base = Path(target).resolve()
    if not base.is_dir():
        print(f"cannot run: target source root {base} is not a directory", file=sys.stderr)
        return CANNOT_RUN
    home = project.toplevel_of(base)
    roots, trouble = target_roots(base)
    if trouble is not None:
        print(f"cannot run: {trouble}", file=sys.stderr)
        return CANNOT_RUN
    keys = [key for key, root in roots.items() if root.resolve() == base]
    if not keys:
        print(f"cannot run: {base} is no target siegard.json declares", file=sys.stderr)
        return CANNOT_RUN
    declared = json.loads((home / "siegard.json").read_text(encoding="utf-8"))
    scopes = [s for s in (declared.get("tests") or {}).get(keys[0]) or [] if isinstance(s, dict)]
    probe = subprocess.run(["git", "-C", str(home), "rev-parse", "--absolute-git-dir"],
                           capture_output=True, text=True)
    if probe.returncode != 0:
        print(f"cannot run: git holds no repository at {home}", file=sys.stderr)
        return CANNOT_RUN
    held_at = Path(probe.stdout.strip()) / "siegard" / RED_GUARD

    def pending() -> dict[str, str | None]:
        changed, failed = trace.changed_paths(home, None)
        if failed is not None:
            raise RuntimeError(failed)
        found: dict[str, str | None] = {}
        for spelled in changed:
            where = (home / spelled).resolve()
            if where == base or base not in where.parents:
                continue
            found[where.relative_to(base).as_posix()] = (
                hashlib.sha256(where.read_bytes()).hexdigest() if where.is_file() else None)
        return found

    try:
        now = pending()
    except RuntimeError as failed:
        print(f"cannot run: {failed}", file=sys.stderr)
        return CANNOT_RUN
    if verb == "hold":
        record = {"target": str(base), "paths": {
            path: (base64.b64encode((base / path).read_bytes()).decode("ascii")
                   if digest is not None else None) for path, digest in now.items()},
            "digests": now}
        held_at.parent.mkdir(parents=True, exist_ok=True)
        held_at.write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
        print(f"held: {len(now)} path(s) pending under {base}, at {held_at}")
        return 0
    if not held_at.is_file():
        print(f"cannot run: no hold at {held_at}; `--red-guard hold` runs before the implementer "
              f"is spawned", file=sys.stderr)
        return CANNOT_RUN
    record = json.loads(held_at.read_text(encoding="utf-8"))
    if record.get("target") != str(base):
        print(f"cannot run: the hold at {held_at} is over {record.get('target')}, not {base}",
              file=sys.stderr)
        return CANNOT_RUN
    before: dict[str, str | None] = record.get("digests") or {}
    moved = sorted(path for path in set(now) | set(before)
                   if now.get(path, "head") != before.get(path, "head")
                   and any(project.reaches(scope, path) for scope in scopes))
    if verb == "check":
        if not moved:
            print(f"accepts: no path {keys[0]} declares as a test changed since the hold")
            return 0
        for path in moved:
            print(f"changed test: {path}")
        print(f"refuses: {len(moved)} path(s) {keys[0]} declares as tests changed since the hold; "
              f"`deliver.py --red-guard restore {base}` puts them back")
        return 1
    for path in moved:
        where = base / path
        if path in before:
            content = record["paths"].get(path)
            if content is None:
                where.unlink(missing_ok=True)
            else:
                where.parent.mkdir(parents=True, exist_ok=True)
                where.write_bytes(base64.b64decode(content))
        else:
            relative = where.relative_to(home).as_posix()
            shown = subprocess.run(["git", "-C", str(home), "show", f"HEAD:{relative}"],
                                   capture_output=True)
            if shown.returncode == 0:
                where.parent.mkdir(parents=True, exist_ok=True)
                where.write_bytes(shown.stdout)
            else:
                where.unlink(missing_ok=True)
        print(f"restored: {path}")
    print(f"{len(moved)} path(s) put back as the hold found them")
    return 0


def unrecorded(target: str, named: list[str]) -> int:
    """`--unrecorded`'s own body: every path the working tree changed under the target source
    root — against `HEAD`, staged, unstaged and untracked together — that none of the named
    records names, «Every path a delivery created, modified or deleted under its target source
    root is named by one of the delivery's records» (SPEC-004 R16).

    The tree is the witness, and it is a sound one only because the delivering invocation starts
    from a tree its own pathspec holds clean: what git shows changed under the target is what
    this delivery did. A record names a path under its own target's root, the same anchor every
    other check resolves it at, so a record over another target names nothing here.

    The other direction is held on a re-delivery alone. An implementation record that replaces
    one `HEAD` holds may name a file the tree did not change only where the record it replaces
    named it — «A re-delivery names a file the tree did not change only where the record it
    replaces named it» (SPEC-004 R21): those are the files the task already wrote, and any other
    unchanged file is source the task never wrote, which a record names under `stands` and never
    under `files`. A first delivery is not held to it here: its `files` may name a declared test it
    did not change, where no adoption could bind the node that file holds —
    `held_in_declared_tests()`."""
    import trace

    target_root = Path(target)
    if not target_root.is_dir():
        print(f"cannot run: target source root {target_root} is not a directory", file=sys.stderr)
        return CANNOT_RUN
    if not named:
        print("cannot run: expected --unrecorded <target-source-root> <record> ...; the records "
              "are what the tree is held to, and none was named", file=sys.stderr)
        return CANNOT_RUN
    roots, trouble = target_roots(target_root)
    if trouble is not None:
        print(f"cannot run: {trouble}", file=sys.stderr)
        return CANNOT_RUN
    recorded: set[Path] = set()
    carried: list[tuple[Path, Path, list[str]]] = []
    for each in named:
        path = Path(each)
        if not path.is_file():
            print(f"cannot run: record {path} does not exist", file=sys.stderr)
            return CANNOT_RUN
        front, _, unreadable = spec.parse_node(path)
        if front is None:
            print(f"cannot run: {path}: {unreadable}", file=sys.stderr)
            return CANNOT_RUN
        anchor = roots.get(front.get("target")) if isinstance(front.get("target"), str) else None
        if anchor is None:
            print(f"cannot run: {path} names target {front.get('target')!r}, which siegard.json's "
                  f"`targets` does not declare", file=sys.stderr)
            return CANNOT_RUN
        written, _ = wrote(front)
        recorded |= {(anchor / p).resolve() for p in written}
        if path.resolve().parent.parent.name == "implementation":
            carried.append((path, anchor, sorted(written)))
    home = project.toplevel_of(target_root)
    changed, failed = trace.changed_paths(home, None)
    if failed is not None:
        print(f"cannot run: {failed}", file=sys.stderr)
        return CANNOT_RUN
    base = target_root.resolve()
    owned = [p.resolve() for p in framework_paths(home)]
    missing: list[str] = []
    for spelled in changed:
        where = (home / spelled).resolve()
        if where != base and base not in where.parents:
            continue
        if any(where == o or o in where.parents for o in owned):
            continue
        if where not in recorded:
            missing.append(where.relative_to(base).as_posix())
    touched = {(home / spelled).resolve() for spelled in changed}
    uncarried: list[str] = []
    for path, anchor, written in carried:
        earlier = replaced_files(path)
        if earlier is None:
            continue
        uncarried += [f"{path}: names {p}, which the tree did not change and the record it "
                      f"replaces did not name"
                      for p in written
                      if (anchor / p).resolve() not in touched and p not in earlier]
    if missing:
        for path in missing:
            print(f"unrecorded: {path}")
        print(f"\n{len(missing)} path(s) this tree changed under {target_root} that no named "
              f"record names. A source path goes in the implementation's `files`; a test file in "
              f"the proof's `tests`, or its `files` where the path holds no test `tests` names — "
              f"each with what the producer that changed it says it now does.")
        return 1
    if uncarried:
        for line in uncarried:
            print(f"uncarried: {line}")
        print(f"\n{len(uncarried)} unchanged path(s) a re-delivery names that the record it "
              f"replaces did not. A re-delivery carries in `files` only the files its task "
              f"already wrote; where it writes no source, the files that hold the fact go under "
              f"`stands` instead — «A re-delivery that writes no source and finds the fact held "
              f"in a file the earlier record does not name is R20's: its record replaces the "
              f"earlier one carrying `stands`.» (SPEC-004 R21)")
        return 1
    print(f"every path this tree changed under {target_root} is named by the "
          f"{len(named)} record(s) given")
    return 0


def replaced_files(record: Path) -> set[str] | None:
    """The paths the implementation record at `HEAD` names, where the record at this path
    replaces one: None on a first delivery, where `HEAD` holds no record here, and wherever git
    cannot answer — the check this feeds is a re-delivery's, and an unknown predecessor names
    none."""
    home = project.toplevel_of(record.parent)
    spelled =record.resolve().relative_to(home.resolve()).as_posix()
    try:
        shown = subprocess.run(["git", "-C", str(home), "show", f"HEAD:{spelled}"],
                               capture_output=True, text=True)
    except OSError:
        return None
    if shown.returncode != 0:
        return None
    match = spec.FENCE.match(shown.stdout)
    try:
        front = spec.load_yaml("\n" + match.group(1)) if match else None
    except yaml.YAMLError:
        return None
    if not isinstance(front, dict):
        return None
    return wrote(front)[0]


def rules_before_tests(data: dict, tree: Path) -> str | None:
    """The rules a step other than the suite decides whose scope meets the tests the target's
    project declares, as one line — or None where the project declares none or no rule meets them.
    Such a step runs at the build too, before the task's tests exist, so each of these rules must
    hold over a tree holding none of them. Whether one instead requires a test to exist is a
    reading — the scope of a rule about a test's name and of one about a test's existence are the
    same parts — so this names them and refuses nothing: the registry's author is the reader."""
    import trace
    home = project.toplevel_of(tree)
    scopes = trace.test_scopes_of(home, trace.offset_of(tree, home))
    if not scopes:
        return None
    suite = {c.get("step") for c in listed(data, "commands")
             if isinstance(c, dict) and c.get("role") == "suite"}
    named = sorted(str(r.get("id")) for r in listed(data, "rules")
                   if isinstance(r, dict) and r.get("decided_by") == "tool"
                   and r.get("tool") not in suite
                   and any(project.scopes_meet(scope, test)
                           for scope in listed(r, "applies_to") for test in scopes))
    if not named:
        return None
    return (f"  {len(named)} rule(s) a step other than the suite decides reach the tests this "
            f"target declares, and run at the build, before a task's tests exist: "
            f"{', '.join(named)}. Each holds over a tree that holds none of them — «a rule that "
            f"requires a test file to exist names the `suite` step» (SPEC-007 R4)")


def check_standard(named: str, against: str | None = None,
                   specification: str | None = None) -> int:
    """Validate one project standard on its own, so a consumer can hold a registry to its contract
    before any review reads it. Every root this framework validates has a validator; a standard is
    not a root, and this is the closest thing it gets. With a tree named, it also answers whether
    that tree holds what the registry presupposes — the one question about a standard that cannot
    be answered from the registry alone, and the one whose wrong answer is discovered a file at a
    time in a review instead of once, before the first of them. With a specification root named,
    it also resolves every constraint a step `decides` — the one question about a `decides` that
    cannot be answered from the registry alone — and names the constraints no step decides."""
    try:
        validator = standard_contract()
    except (FileNotFoundError, json.JSONDecodeError) as broken:
        print(f"cannot run: {broken}", file=sys.stderr)
        return CANNOT_RUN
    path = Path(named)
    data, problems = load_standard(path, validator)
    for problem in problems:
        print(f"{path.name}: {problem}")
    if data is None:
        print(f"\n{len(problems)} problem(s). A review is never checked against a standard that "
              f"does not hold together.")
        return 1
    rules = [r for r in listed(data, "rules") if isinstance(r, dict)]
    reading = sum(1 for r in rules if r.get("decided_by") == "reading")
    tools = [r["tool"] for r in rules if isinstance(r.get("tool"), str)]
    load = sorted({step: tools.count(step) for step in tools}.items())
    print(f"standard checked: {path} declares {len(rules)} rule(s) — {reading} decided by "
          f"reading, {len(rules) - reading} by a tool")
    print(f"  pin {pin_of(path)}")
    print(f"  the rules a tool decides run as step(s) "
          + (", ".join(f"{step} ({count} rule(s))" for step, count in load) or "named nothing")
          + f"; a review reads only the {reading} decided by reading")
    if load:
        # The counts are printed rather than the names because the number is what makes an author
        # look. A step exits 0 when it decided every rule resting on it and when it decided none —
        # a linter with no rule loaded for the files it read exits 0 over every one of them — and
        # nothing here can tell those apart without reading a stack it ships no knowledge of. What
        # it can do is show the weight, at the one moment somebody is in a position to check it.
        print("  what a step exits 0 over is the command exiting 0. Whether it is configured to "
              "decide the rule(s) resting on it is this registry's to know: nothing here reads a "
              "stack, and a step deciding nothing passes exactly like one deciding all of them")

    commands = [c for c in listed(data, "commands") if isinstance(c, dict)]
    if commands:
        roles = {c.get("role"): c.get("step") for c in commands if c.get("role")}
        # The timeout is printed beside each command because it is the one fact a caller composing
        # a run still had to open the registry for: the steps, the roles and the dependencies were
        # all here, and one missing number sent every invocation back to the whole file.
        print(f"  it declares {len(commands)} command(s): "
              + ", ".join(f"{c.get('step')} = {c.get('command')} "
                          f"({c.get('timeout_seconds')}s)" for c in commands))
        fixing = [str(c.get("step")) for c in commands if c.get("role") == "fix"]
        print(f"    prepares a fresh worktree with {roles.get('prepare') or 'nothing'}, "
              f"installs with {roles.get('install') or 'nothing'}, "
              f"fixes with {', '.join(fixing) or 'nothing'}, "
              f"proves with {roles.get('suite') or 'nothing'}, "
              f"and the rest run as checks on both sides of the tests")
        # Each phase composed and ready, because the prose rule ("everything except the suite,
        # install first") was interpreted at every delivery — and one omitted install cost a
        # full build to learn what this line says for free. What is printed is what
        # `owed_run_problems` holds the captured run to: the same function selects both.
        print("  each delivery phase, composed for bin/run.py — the delivery root, "
              "--run <slug> and --cwd stay the caller's, and the captured run is held to "
              "exactly these steps:")
        for phase in ("setup", "build", "suite", "review"):
            steps = phase_steps(commands, phase)
            if not steps:
                print(f"    {phase}: nothing runs — no step carries the role this phase needs")
                continue
            largest = max(c.get("timeout_seconds") for c in steps
                          if isinstance(c.get("timeout_seconds"), int))
            args = " ".join("--step " + shlex.quote(f"{c.get('step')}={c.get('command')}")
                            for c in steps)
            print(f"    {phase}: --timeout-seconds {largest} {args}")
        print("    a task declaring `produces` whose written files no rule reaches runs the setup "
              "line where build is named and nothing at the suite — the substrate exemption, "
              "stated once here; one that wrote a file a rule reaches runs every line")
    else:
        print("  it declares no command: nothing runs on its own, and a review says which rules "
              "went unanswered")

    referenced = sum(len(listed(c, "decides")) for c in commands)
    unresolved: list[str] = []
    if specification is not None:
        root = Path(specification)
        if not root.is_dir():
            print(f"cannot run: {root} is not a directory", file=sys.stderr)
            return CANNOT_RUN
        lines, unresolved = decides_report(data, root)
        print(f"  against the specification at {root}:")
        print("\n".join(lines))
        for problem in unresolved:
            print(f"  {problem}")
        if unresolved:
            print(f"  {len(unresolved)} `decides` reference(s) do not resolve; a registry is never "
                  f"held against a constraint the specification does not hold")
    elif referenced:
        print(f"  {referenced} constraint reference(s) in `decides`, unresolved here; "
              f"--specification <root> resolves them and names the constraints no step decides")

    packages = [d for d in listed(data, "dependencies") if isinstance(d, dict)]
    print(f"  it authorizes {len(packages)} direct dependency(ies)"
          + (": " + ", ".join(str(d.get("package")) for d in packages) if packages else
             "; a package a delivery needs and this list omits is a stop that names it")
          + ". What they pull in transitively is nobody's approval and the lockfile's record")

    outside = seen_at_outside_report(data)
    if outside:
        print(outside)

    presupposed = listed(data, "presupposes")
    if against is None:
        print(f"  it presupposes {len(presupposed)} artifact(s)"
              + ("; --against <target-source-root> says whether they stand" if presupposed else
                 ": every rule is a condition over a file, and none needs one to exist first"))
        return 1 if unresolved else 0

    tree = Path(against)
    if not tree.is_dir():
        print(f"cannot run: {tree} is not a directory", file=sys.stderr)
        return CANNOT_RUN
    before_tests = rules_before_tests(data, tree)
    if before_tests:
        print(before_tests)
    unseen = seen_at_report(data, tree)
    if unseen:
        print(unseen)
    if not presupposed:
        print(f"  it presupposes nothing, so {tree} holds everything it needs to")
        return 1 if unresolved else 0
    lines, absent = substrate_report(data, tree)
    print(f"  against {tree}:")
    print("\n".join(lines))
    if absent:
        gone = ", ".join(e["path"] for e in presupposed
                         if isinstance(e, dict) and isinstance(e.get("path"), str)
                         and not (tree / e["path"]).exists())
        print(f"\n{absent} presupposed artifact(s) absent. Source written now answers to a "
              f"registry that cannot be applied to it: the rules above go unanswered, and the "
              f"absence is found once per file in a review instead of once here. The artifact is "
              f"built by a task that declares it in `produces`, planned through /plan-work — "
              f"ready below, but for the two roots only the caller knows:")
        print(f"\n  /plan-work\n"
              f"\n  Scope: the registry at {path} presupposes {gone}, absent from {tree}."
              f"\n  One cut: the task that produces {'them' if absent > 1 else 'it'}, declared in "
              f"`produces`, covering the rules named above."
              f"\n  Work root: <the plan this initiative runs under>"
              f"\n  Specification root: <the specification that plan implements against>"
              f"\n  Target source root: {tree}"
              f"\n  Project standard: {path}")
    return 1 if absent or unresolved else 0


def print_reading_rules(named: str, for_paths: list[str]) -> int:
    """The rules a reading judgment needs, and only those: every rule this registry marks
    `decided_by: reading`, narrowed to the ones `--for`'s paths reach where any were named. A
    rule a tool decides is not the reading pass's to see — `standard-conformance-reviewer.md`
    already says so, after the whole registry handed it that rule anyway — and a rule scoped away
    from every file this reading touches is the same absence for a different reason. This is the
    filter `in_scope` already computes for `cross_problems`, run here before a judgment starts
    instead of after one names a finding the registry never meant for it."""
    try:
        validator = standard_contract()
    except (FileNotFoundError, json.JSONDecodeError) as broken:
        print(f"cannot run: {broken}", file=sys.stderr)
        return CANNOT_RUN
    path = Path(named)
    data, problems = load_standard(path, validator)
    for problem in problems:
        print(f"{path.name}: {problem}")
    if data is None:
        print(f"\n{len(problems)} problem(s). A review is never checked against a standard that "
              f"does not hold together.")
        return 1
    rules = [r for r in listed(data, "rules") if isinstance(r, dict)]
    reading = [r for r in rules if r.get("decided_by") == "reading"]
    if for_paths:
        reading = [r for r in reading if in_scope(r, for_paths)]
    print(json.dumps(reading, indent=2, ensure_ascii=False))
    return 0


def write_tests_view(named: str, target: Path) -> int:
    """`--tests`: the registry as the delivery's test-author reads it — every rule with a scope
    that meets a test scope the target declares, and every presupposed artifact such a rule rests
    on or such a scope reaches — written outside the tree, its path printed for the hand-off.
    «The delivery's test-author is handed the rules of its target's standard whose scope meets a
    test scope the target declares, never the whole registry» (SPEC-007 R8): it writes nothing
    but tests, and a rule no test scope meets reaches no file it writes. A target declaring no
    tests leaves nothing to narrow by, and the registry's own path is printed instead."""
    try:
        validator = standard_contract()
    except (FileNotFoundError, json.JSONDecodeError) as broken:
        print(f"cannot run: {broken}", file=sys.stderr)
        return CANNOT_RUN
    path = Path(named)
    data, problems = load_standard(path, validator)
    for problem in problems:
        print(f"{path.name}: {problem}")
    if data is None:
        print(f"\n{len(problems)} problem(s). A test-author is never handed a standard that "
              f"does not hold together.")
        return 1
    roots, trouble = target_roots(target)
    if trouble is not None:
        print(f"cannot run: {trouble}", file=sys.stderr)
        return CANNOT_RUN
    key = next((k for k, root in roots.items() if root.resolve() == target.resolve()), None)
    if key is None:
        print(f"cannot run: {target} is no target siegard.json declares "
              f"(declared: {', '.join(sorted(roots)) or 'none'})", file=sys.stderr)
        return CANNOT_RUN
    home = project.toplevel_of(target)
    declared = json.loads((home / "siegard.json").read_text(encoding="utf-8"))
    scopes = [s for s in ((declared.get("tests") or {}).get(key) or []) if isinstance(s, dict)]
    rules = [r for r in listed(data, "rules") if isinstance(r, dict)]
    if not scopes:
        print(f"tests {key}: declared none, so nothing narrows the registry; hand it whole: "
              f"{path.resolve()}")
        return 0
    kept = [r for r in rules
            if any(project.scopes_meet(s, t) for s in listed(r, "applies_to") for t in scopes)]
    ids = {r.get("id") for r in kept}
    presupposed = [a for a in listed(data, "presupposes") if isinstance(a, dict)
                   and (ids & set(listed(a, "rules"))
                        or (isinstance(a.get("path"), str)
                            and any(project.reaches(t, a["path"]) for t in scopes)))]
    view = {"standard": str(path.resolve()), "pin": pin_of(path), "target": key,
            "tests": scopes, "rules": kept, "presupposes": presupposed}
    try:
        done = subprocess.run(["git", "-C", str(target), "rev-parse", "--path-format=absolute",
                               "--git-common-dir"], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as broken:
        print(f"cannot run: git cannot be asked where {target} keeps its repository: {broken}",
              file=sys.stderr)
        return CANNOT_RUN
    if done.returncode != 0 or not done.stdout.strip():
        print(f"cannot run: {target} is not inside a git repository; the view is written under "
              f"its git common directory, outside the tree", file=sys.stderr)
        return CANNOT_RUN
    out = Path(done.stdout.strip()).joinpath(*STANDARD_VIEW_DIR, f"{key}.tests.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(view, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {out} — {len(kept)} of {len(rules)} rule(s) and {len(presupposed)} of "
          f"{len(listed(data, 'presupposes'))} presupposed artifact(s) of {path.name}, those "
          f"meeting the tests {key} declares; hand this path as the standard")
    return 0


STANDARD_VIEW_DIR = ("siegard", "standard")


def print_reach(named: str, for_paths: list[str]) -> int:
    """What the registry reaches over a file set, said apart from what it says about it. A rule
    reaches a path when one of its scopes does; a path no rule reaches is a path the review read
    against nothing, and a clean review over it is clean over an empty set. Nothing here is a
    finding or a threshold — the count and the paths are the report, and whether a path is
    meant to be outside every rule is the registry's owner's to say."""
    try:
        validator = standard_contract()
    except (FileNotFoundError, json.JSONDecodeError) as broken:
        print(f"cannot run: {broken}", file=sys.stderr)
        return CANNOT_RUN
    path = Path(named)
    data, problems = load_standard(path, validator)
    for problem in problems:
        print(f"{path.name}: {problem}")
    if data is None:
        print(f"\n{len(problems)} problem(s). A review is never checked against a standard that "
              f"does not hold together.")
        return 1
    rules = [r for r in listed(data, "rules") if isinstance(r, dict)]
    unreached: list[str] = []
    for each in for_paths:
        by = {kind: [str(r.get("id")) for r in rules
                     if r.get("decided_by") == kind and in_scope(r, [each])]
              for kind in ("reading", "tool")}
        print(f"{each}: reading {', '.join(by['reading']) or 'none'}; "
              f"tool {', '.join(by['tool']) or 'none'}")
        if not by["reading"] and not by["tool"]:
            unreached.append(each)
    print(f"reached by no rule: {len(unreached)} of {len(for_paths)}")
    for each in unreached:
        print(f"  {each}")
    return 0


NEXT_REPLY = "1"
WIP = re.compile(r"^\S+ ([a-z-]+) (\S+): wip (task/\S+|\S+)")
DELIVERED = re.compile(r"^\S+ implement-task (\S+): deliver (\S+)")


def door_of(name: str, project: Path, args: dict, invocation: str, what: str) -> dict:
    """One door a `--next` record hands: its entry, its invocation ready to paste, and the answer
    `door.py --check` gives over the inputs the invocation names, as the tree stands."""
    import door
    given = {"target": None, "slug": None, "task": [], "name": None, "scope": [], "file": [],
             "standard": None, "wip": False, **args}
    answer = door.check(name, project, given)
    check = {"answer": "refuses" if answer.refused else "accepts",
             "refused": [fact for fact, _ in answer.refused]}
    return {"reply_word": NEXT_REPLY, "entry": f"/{name}", "what_it_does": what,
            "invocation": invocation, "check": check}


def decision_record(slug: str, door: dict, mode: str, subject: str | None = None) -> dict:
    return {"kind": "decision", "slug": slug, "mode": mode,
            "state_from": {"script": "deliver.py --next", "slug": slug},
            "decisions": [{"ask": door["what_it_does"], "recommended": door, "others": [],
                           "invocation": door["invocation"],
                           **({"subject": subject} if subject else {})}]}


def step_record(slug: str, command: str, why: str) -> dict:
    return {"kind": "step", "slug": slug, "mode": "step",
            "state_from": {"script": "deliver.py --next", "slug": slug},
            "step": {"command": command, "why": why}}


def log_lines(path: Path) -> list[str]:
    return [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()] \
        if path.is_file() else []


def added_since(fields: dict, path: Path, since: str | None) -> list[str]:
    """The lines the log holds on disk that it did not hold at `since`."""
    import goal
    now = log_lines(path)
    if since is None:
        return now
    before = subprocess.run(["git", "-C", str(fields["home"]), "show",
                             f"{since}:{goal.relative(fields, path)}"],
                            capture_output=True, text=True).stdout.splitlines()
    earlier = [line.strip() for line in before if line.strip()]
    added = []
    for line in now:
        if line.strip() in earlier:
            earlier.remove(line.strip())
        else:
            added.append(line)
    return added


def log_command(project: Path, slug: str, line: str, home: Path, path: Path, target: str) -> str:
    """The command that writes one log line and commits the log alone, as the steps between route
    skills commit: under `siegard <slug>: <step>`, one commit per step. It names the target, so a
    project of several runs it at its first try."""
    at = shlex.quote(str(path))
    return (f"python3 -B {shlex.quote(str(BIN / 'deliver.py'))} --log {shlex.quote(str(project))} "
            f"--slug {shlex.quote(slug)} --target {shlex.quote(target)} "
            f"--line {shlex.quote(line)} && git -C "
            f"{shlex.quote(str(home))} add -- {at} && git -C {shlex.quote(str(home))} commit -q -m "
            f"{shlex.quote(f'siegard {slug}: log')} -- {at}")


ALTERNATION = re.compile(r"\b(either|or|ou|alternatively|otherwise|ou então)\b", re.I)
SPEC_SIDE = re.compile(r"\b(bind|rebind|specification|specified|spec|node|nodes|constraint|"
                       r"analyse|especifica\w*|vincul\w*|nó)\b", re.I)
CORRECTIVE_LABEL = re.compile(r"^decided: /plan-work (\S+) \(corrective\) — ")


def correctable(finding: dict) -> str | None:
    """Why a `contradicts` finding is the person's and no grant's, or None where one corrective
    increment answers it: a finding whose `correction` offers two ways, or one that changes the
    specification or a binding, leaves the choice of route to the person, the route a finding
    deserves being one of the three choices the framework never makes for them. This is a
    conservative reading of the finding's own words, never a judgment of whether the correction is
    right."""
    if finding.get("pass") != "conformance" or finding.get("kind") != "contradicts":
        return "not a conformance finding of kind contradicts"
    if not isinstance(finding.get("file"), str) or not finding["file"].strip():
        return "names no file"
    correction = str(finding.get("correction") or "")
    if not correction.strip():
        return "carries no correction"
    if ALTERNATION.search(correction):
        return "its correction offers more than one way"
    if SPEC_SIDE.search(correction):
        return "its correction changes the specification or a binding"
    return None


def first_review_record(fields: dict, delivery: Path, window: str) -> Path | None:
    """The first review record committed in the window: the run's own review, whose findings a
    findings policy answers; what a later review finds, the corrective increment's own among them,
    is reported and never corrected again."""
    import goal
    added = goal.git(fields["home"], "log", "--reverse", "--diff-filter=A", "--format=",
                     "--name-only", f"{window}..HEAD", "--", goal.relative(fields, delivery / "review"))
    for name in added.splitlines():
        path = fields["home"] / name
        if name.endswith(".md") and path.is_file():
            return path
    return None


def corrective_candidates(fields: dict, slug: str, window: str, log: Path) -> tuple[list[dict], list[str]]:
    """The findings of the run's first review a findings policy answers, not yet answered, and the
    reasons the others are left to the person: [(finding, record path)], [reason lines]. A finding
    is answered where the log holds a `decided: /plan-work <file> (corrective)` line."""
    import goal
    delivery = fields["delivery_root"] / slug
    record = first_review_record(fields, delivery, window)
    if record is None:
        return [], []
    answered = {m.group(1) for m in (CORRECTIVE_LABEL.match(goal.log_line(line))
                                     for line in log_lines(log)) if m}
    mine, left = [], []
    seen = set()
    for finding in goal.front_of(record).get("findings") or []:
        if not isinstance(finding, dict) or finding.get("pass") != "conformance" \
                or finding.get("kind") != "contradicts":
            continue
        why = correctable(finding)
        file = str(finding.get("file") or "")
        if why:
            left.append(f"{file or 'a finding'}: {why}")
        elif file not in answered and file not in seen:
            seen.add(file)
            mine.append({**finding, "_record": goal.relative(fields, record)})
    return mine, left


def next_record(project: Path, slug: str, target: str | None = None, ask: str | None = None,
                since: str | None = None, untouched: list[str] | None = None,
                correct: str | None = None) -> dict:
    """The one step an initiative takes next, from disk and git alone: «`bin/deliver.py --next
    <project-root> --slug <slug>` answers, from disk and git alone, the one step an initiative
    takes next, as a record `bin/grant.py --decide` reads» (SPEC-011 R17). It writes nothing."""
    import goal
    import handoff
    fields = goal.resolve(project, target)
    target = fields["target"]
    delivery, work, source, specification = goal.roots(fields, slug)
    log = delivery / "orchestration.md"
    home = fields["home"]
    added = added_since(fields, log, since)
    held_lines = log_lines(log)
    closing = goal.STOP_LINE.match(goal.log_line(held_lines[-1])) if held_lines else None
    unanswered = bool(closing and closing.group(1) in goal.STOP_CLASSES
                      and not stop_answered(fields, slug, log))
    if since is not None and not unanswered and \
            not any(goal.RUN_LINE.match(goal.log_line(line)) for line in added):
        opened = f"run: {ask or 'over the initiative the grant reaches'}"
        return step_record(slug, log_command(project, slug, opened, home, log, target),
                           "a run opens its log with a `run:` line, committed alone")
    lines = log_lines(log)
    last = goal.log_line(lines[-1]) if lines else ""
    stopped = goal.STOP_LINE.match(last)
    window = goal.window_since(fields, slug, since) if since else None
    if stopped and stopped.group(1) in goal.STOP_CLASSES and not stop_answered(fields, slug, log):
        if window is not None:
            found, _ = goal.checks(fields, slug, window, [], list(untouched or []))
            if not found["measure"][0]:
                return measure_step(project, fields, slug, window)
        return {"kind": "stop", "slug": slug, "mode": "stop", "stop": last,
                "state_from": {"script": "deliver.py --next", "slug": slug}}
    if not (work / "plan.json").is_file():
        if not ask:
            return {"kind": "stop", "slug": slug, "mode": "stop",
                    "stop": f"stop: unclassified — {slug} holds no plan, and no recorded ask names "
                            f"its scope: the scope is the person's own words, recorded whole with "
                            f"`ask.py --record` before `/plan-work` plans over them",
                    "state_from": {"script": "deliver.py --next", "slug": slug}}
        door = door_of("plan-work", project, {"target": target, "slug": slug},
                       f"/siegard:plan-work {project} target {target} slug {slug} — {ask}",
                       "plan the initiative from the recorded ask")
        return decision_record(slug, door, "deliver")
    closed = (work / "closure.md").is_file()
    import tempfile
    with tempfile.TemporaryDirectory() as empty:
        read = delivery if delivery.is_dir() else Path(empty)
        code, out = script_out("--outstanding", str(read), str(work), str(source),
                               *([] if closed else [str(specification)]))
    if code != 0 and "Re-run /plan-work over this slug" in out:
        door = door_of("plan-work", project, {"target": target, "slug": slug},
                       f"/siegard:plan-work {project} target {target} slug {slug} — re-bind the "
                       f"tasks whose nodes moved", "re-bind the tasks whose nodes moved since "
                       f"the plan was derived")
        return decision_record(slug, door, "rebind")
    if code != 0:
        return {"kind": "stop", "slug": slug, "mode": "stop",
                "stop": f"stop: specification — deliver.py --outstanding refused: "
                        f"{out.splitlines()[0] if out else 'no output'}",
                "state_from": {"script": "deliver.py --next", "slug": slug}}
    ready_line = next((line for line in out.splitlines() if line.startswith("deliverable now: ")), None)
    ready = sorted(re.findall(r"task/[\w./-]+", ready_line.split(" — ")[0])) if ready_line else []
    if any("waits on a re-bind" in line for line in out.splitlines()) and not ready:
        door = door_of("plan-work", project, {"target": target, "slug": slug},
                       f"/siegard:plan-work {project} target {target} slug {slug} — re-bind the "
                       f"tasks waiting on a moved node", "re-bind the tasks whose nodes moved")
        return decision_record(slug, door, "deliver")
    if ready:
        stopped = [(candidate, wip_after(fields, slug, candidate, delivery, window))
                   for candidate in ready]
        free = [candidate for candidate, wip in stopped if not wip]
        if not free:
            task, stopped_task = stopped[0]
            return {"kind": "stop", "slug": slug, "mode": "stop",
                    "stop": f"stop: unclassified — the delivery of {task} stopped and committed its "
                            f"work in progress ({stopped_task}); the next delivery is the person's",
                    "state_from": {"script": "deliver.py --next", "slug": slug}}
        task = free[0]
        door = door_of("implement-task", project, {"target": target, "slug": slug, "task": [task]},
                       f"/siegard:implement-task {task} — project {project}, target {target}, "
                       f"slug {slug}", f"deliver {task}, the first deliverable task in id order")
        return decision_record(slug, door, "deliver")
    if ready_line is not None:
        return {"kind": "stop", "slug": slug, "mode": "stop",
                "stop": "stop: blocking — every task without a record waits on something "
                        "deliver.py --outstanding names",
                "state_from": {"script": "deliver.py --next", "slug": slug}}
    window = window or goal.git(home, "rev-list", "--max-parents=0", "HEAD").splitlines()[0]
    found, _ = goal.checks(fields, slug, window, [], list(untouched or []))
    if not found["review"][0]:
        named = re.findall(r"task/[\w./-]+", found["review"][1])
        name = review_name(fields, delivery, slug)
        files = sorted(handoff.initiative_files(project, slug, target, named))
        invocation = " ".join([f"/siegard:review-change {project} --target {target} --slug {slug} "
                               f"--name {name}", *[f"--task {t}" for t in named],
                               *[f"--file {f}" for f in files]])
        door = door_of("review-change", project, {"target": target, "slug": slug, "task": named,
                                                  "name": name, "file": files},
                       invocation, f"review the tasks delivered in this run, as {name}")
        return decision_record(slug, door, "deliver")
    if not found["prove"][0]:
        owed = re.findall(r"of (task/[\w./-]+)", found["prove"][1])
        if owed:
            task = owed[0]
            door = door_of("implement-task", project, {"target": target, "slug": slug,
                                                       "task": [task]},
                           f"/siegard:implement-task proof-only {task} — project {project}, "
                           f"target {target}, slug {slug}",
                           f"re-deliver the proof of {task}, which the review left testable")
            return decision_record(slug, door, "proof-only")
    left: list[str] = []
    if correct == "contradicts" and found["prove"][0]:
        mine, left = corrective_candidates(fields, slug, window, log)
        if mine:
            finding = mine[0]
            reconciled = handoff_reconciliation(fields, finding["_record"])
            where = str(finding.get("where") or "").strip()
            invocation = (f"/siegard:plan-work {project} target {target} slug {slug} — corrective "
                          f"increment over {finding['file']} ({where}); intake: the review record "
                          f"{finding['_record']}"
                          + (f" and its reconciliation record {reconciled}" if reconciled else ""))
            door = door_of("plan-work", project, {"target": target, "slug": slug}, invocation,
                           f"correct {finding['file']}, which the run's review found contradicting "
                           f"the specification — one corrective increment, once")
            return decision_record(slug, door, "corrective", finding["file"])
    stale = handoff.scope_end_check(project, slug, target)
    if stale["answer"] == "accepts":
        files = list(stale.get("files") or [])
        door = {"reply_word": NEXT_REPLY, "entry": "/reconcile",
                "what_it_does": "reconcile the initiative's own stale files at the scope's end",
                "invocation": " ".join([f"/siegard:reconcile {project} --target {target}",
                                        *[f"--file {f}" for f in files]]),
                "check": stale}
        return decision_record(slug, door, "deliver") | {"scope_end": True}
    if not found["measure"][0]:
        return measure_step(project, fields, slug, window)
    closing = handoff.closing_check(project, slug)
    if closing is not None and closing.get("answer") == "accepts":
        door = {"reply_word": NEXT_REPLY, "entry": "/plan-work",
                "what_it_does": "close the initiative, its scope delivered, proven and reviewed",
                "invocation": f"/siegard:plan-work {project} target {target} slug {slug} — "
                              f"closing", "check": closing}
        return decision_record(slug, door, "deliver") | {"scope_end": True}
    return {"kind": "end", "slug": slug, "mode": "end",
            "stop": f"{slug}: nothing is left to take — delivered, reviewed and measured"
                    + (f"; findings left for the person: {'; '.join(left)}" if left else ""),
            "state_from": {"script": "deliver.py --next", "slug": slug}}


def stop_answered(fields: dict, slug: str, log: Path) -> bool:
    """Whether the stop line the log ends on was answered: a commit after the one that wrote it
    names a route skill and the slug and touches the initiative's roots beyond its log — the
    person took the stop's door. «A run that resumes an initiative whose log closes on a stop line
    appends its lines after it and never removes it» (SPEC-008 R4); until such a commit lands, the
    stop stands, a grant armed after it notwithstanding."""
    import goal
    at = goal.relative(fields, log)
    code, wrote = goal.command(["git", "-C", str(fields["home"]), "log", "-1", "--format=%H",
                                "--", at])
    if code != 0 or not wrote.strip():
        return False
    delivery, work, source, specification = goal.roots(fields, slug)
    skills = {p.name for p in goal.SKILLS.iterdir() if p.is_dir()}
    code, out = goal.command(["git", "-C", str(fields["home"]), "log", "--format=%s",
                              f"{wrote.strip()}..HEAD", "--",
                              *[goal.relative(fields, p) for p in (work, source, specification)],
                              f":(exclude){at}"])
    for subject in out.splitlines() if code == 0 else []:
        named = re.match(rf"^([a-z-]+) {re.escape(slug)}(?=[:\s]|$)", subject)
        if named and named.group(1) in skills:
            return True
    return False


def handoff_reconciliation(fields: dict, review: str) -> str | None:
    """The reconciliation record a review record names, as a path from the project root, or None."""
    import goal
    named = goal.front_of(fields["home"] / review).get("reconciliation")
    return named if isinstance(named, str) and (fields["home"] / named).is_file() else None


def script_out(*args: str) -> tuple[int, str]:
    done = subprocess.run([sys.executable, "-B", str(BIN / "deliver.py"), *args],
                          capture_output=True, text=True)
    return done.returncode, (done.stdout + done.stderr).rstrip("\n")


def measure_step(project: Path, fields: dict, slug: str, window: str | None) -> dict:
    """The measure, as a command: telemetry over the run's window, then the telemetry root
    committed alone under `siegard <slug>: measure`."""
    import goal
    home = fields["home"]
    stamp = goal.git(home, "show", "-s", "--format=%cI", window) if window else None
    telemetry = shlex.quote(str(fields["telemetry_root"]))
    command = (f"python3 -B {shlex.quote(str(BIN / 'telemetry.py'))} --since "
               f"{shlex.quote(stamp or 'last')} {shlex.quote(str(project))} && git -C "
               f"{shlex.quote(str(home))} add -- {telemetry} && git -C {shlex.quote(str(home))} "
               f"commit -q -m {shlex.quote(f'siegard {slug}: measure')} -- {telemetry}")
    return step_record(slug, command, "a run ends on its measure, committed alone")


def review_name(fields: dict, delivery: Path, slug: str) -> str:
    """The name a review takes: «the slug where `review/<slug>.md` and `run/<slug>` under the
    delivery root and `siegard-reconcile/<slug>.md` and `siegard-reconcile/<slug>.returns/` at the
    target's toplevel are all free, else `<slug>-<N>` for the least `N` from 2 that frees all
    four» (SPEC-011 R17)."""
    top = Path(subprocess.run(["git", "-C", str(fields["targets"][fields["target"]]), "rev-parse",
                               "--show-toplevel"], capture_output=True, text=True).stdout.strip()
               or fields["home"])
    def free(name: str) -> bool:
        return not any(path.exists() for path in (
            delivery / "review" / f"{name}.md", delivery / "run" / name,
            top / "siegard-reconcile" / f"{name}.md", top / "siegard-reconcile" / f"{name}.returns"))
    if free(slug):
        return slug
    number = 2
    while not free(f"{slug}-{number}"):
        number += 1
    return f"{slug}-{number}"


def wip_after(fields: dict, slug: str, task: str, delivery: Path, window: str | None) -> str | None:
    """The `<skill> <slug>: wip <task>` commit that is that task's stop: «`--next` answers its
    stop line, never the delivery again» (SPEC-011 R17). It is read over the whole history, not the
    run's window, because a run that opens after the stop does not lift it: the newest commit that
    names the task decides, a `wip` one stops it and a delivery after it does not."""
    import goal
    leaf = task.removeprefix("task/").rsplit("/", 1)[-1]
    log = goal.git(fields["home"], "log", "--format=%h %s", f"--grep=: wip |: deliver ",
                   "--extended-regexp")
    for line in log.splitlines():
        found = WIP.match(line)
        if found and found.group(2) == slug and \
                found.group(3).removeprefix("task/").rsplit("/", 1)[-1] == leaf:
            return line.split()[0]
        delivered = DELIVERED.match(line)
        if delivered and delivered.group(1) == slug and delivered.group(2).rsplit("/", 1)[-1] == leaf:
            return None
    return None


MET_LINE = re.compile(r"^met: (\S+) — (.+)$")


def write_log_line(project: Path, slug: str | None, line: str,
                   target: str | None = None) -> tuple[int, str]:
    """Append one line to the initiative's log: «and refuses a line whose form the commit check
    would refuse, and a `stop:` line whose class is not one of the classes SPEC-008 R21 holds»
    (SPEC-011 R19). Without a slug it appends a `met:` line to the delivery root's own log:
    «`bin/deliver.py --log <project-root> --line "met: <token> — <fact>"`, which writes to the
    delivery root's own `orchestration.md` and takes no `--slug`» (SPEC-011 R18)."""
    import goal
    text = " ".join(line.split())
    read = goal.log_line(text)
    if (slug is None) != bool(MET_LINE.match(read)):
        return 1, ("refused: a `met: <token> — <fact>` line goes to the project's own log and takes "
                   "no --slug; every other line goes to an initiative's log and takes one")
    if read.startswith(goal.DOOR_VERBS) and not goal.DOOR_LINE.match(read):
        return 1, (f"refused: {text} opens like a door line and is not one — "
                   f"`<verb>: <door> — <criterion> — <fact>`, the criterion one of "
                   f"{', '.join(goal.CRITERIA)}")
    if read.startswith("stop:"):
        stopped = goal.STOP_LINE.match(read)
        if not stopped or stopped.group(1) not in goal.STOP_CLASSES:
            return 1, (f"refused: {text} is no stop line of a class the stop list holds — "
                       f"`stop: <class> — <fact>`, the class one of {', '.join(goal.STOP_CLASSES)}")
    try:
        fields = goal.resolve(project, target)
    except goal.Refused as refusal:
        return 2, f"cannot run: {refusal}"
    path = fields["delivery_root"] / (slug or "") / "orchestration.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as held:
        held.write(f"- {text}\n")
    return 0, f"wrote: {path}"


def initiative_of(path: Path, target: str | None) -> tuple[Path, str]:
    """The project root and the slug a delivery root names: the nearest directory above holding
    the project file, and the delivery root's own name, where its parent is the root the project
    file declares for deliveries. Every other mode of this script takes a delivery root, so a
    delivery root is also what `--next` reads its initiative from."""
    import goal
    import project
    home = next((d for d in (path, *path.parents) if (d / project.PROJECT_FILE).is_file()), None)
    if home is None:
        raise goal.Refused(f"--next takes <project-root> and --slug <slug>; {path} lies under no "
                           f"{project.PROJECT_FILE}")
    fields = goal.resolve(home, target)
    if path.parent != Path(fields["delivery_root"]).resolve():
        raise goal.Refused(f"--next takes <project-root> and --slug <slug>, or a delivery root "
                           f"under {goal.relative(fields, fields['delivery_root'])}; {path} is "
                           f"neither")
    return home, path.name


def next_main(args: list[str]) -> int:
    """`--next <project-root> --slug <slug> [--target <key>] [--ask <file>] [--since <commit>]`,
    or `--next <delivery-root>` with the same options less `--slug`."""
    import goal
    def value(flag: str) -> str | None:
        if flag not in args:
            return None
        at = args.index(flag)
        if at + 1 >= len(args):
            raise goal.Refused(f"{flag} takes a value")
        found = args[at + 1]
        del args[at:at + 2]
        return found
    try:
        slug, target, ask, since = value("--slug"), value("--target"), value("--ask"), value("--since")
        if len(args) != 1:
            raise goal.Refused("--next takes <project-root> and --slug <slug>, or the "
                               "initiative's delivery root alone")
        project_root = Path(args[0]).resolve()
        if not slug:
            project_root, slug = initiative_of(project_root, target)
        record = next_record(project_root, slug, target, ask, since)
    except goal.Refused as refusal:
        print(f"cannot run: {refusal}", file=sys.stderr)
        return CANNOT_RUN
    print(json.dumps(record, indent=2, ensure_ascii=False))
    return 0


def log_main(args: list[str]) -> int:
    """`--log <project-root> --slug <slug> --line <text> [--target <key>]`."""
    def value(flag: str) -> str | None:
        if flag not in args:
            return None
        at = args.index(flag)
        found = args[at + 1] if at + 1 < len(args) else None
        del args[at:at + 2]
        return found
    slug, line, target = value("--slug"), value("--line"), value("--target")
    if len(args) != 1 or not line:
        print("cannot run: --log takes <project-root>, --slug <slug> and --line <text>, the "
              "slug left out for a `met:` line; a stop "
              f"line's class is one of {', '.join(__import__('goal').STOP_CLASSES)}", file=sys.stderr)
        return CANNOT_RUN
    code, out = write_log_line(Path(args[0]).resolve(), slug, line, target)
    print(out, file=sys.stderr if code else sys.stdout)
    return code



def main() -> int:
    args = sys.argv[1:]
    if "--help" in args:
        # The docstring is this script's one home of what it does and how it is called,
        # so `--help` prints that rather than a second copy of it that could drift.
        print(__doc__.strip())
        return 0
    if "--implementer-return" in args:
        return implementer_return([a for a in args if a != "--implementer-return"])
    if "--next" in args:
        return next_main([a for a in args if a != "--next"])
    if "--log" in args:
        return log_main([a for a in args if a != "--log"])
    for mode, kind in WRITE_MODES.items():
        if mode in args:
            # The writer's options are its own, and parsed as one invocation: a flag another
            # mode shares — `--standard` — means something else here.
            if sum(args.count(m) for m in WRITE_MODES) > 1:
                print("cannot run: --write-implementation and --write-proof each write one "
                      "record, and stand alone", file=sys.stderr)
                return CANNOT_RUN
            return write_record(kind, [a for a in args if a != mode])
    verify = "--check" in args
    args = [a for a in args if a != "--check"]
    report = "--outstanding" in args
    args = [a for a in args if a != "--outstanding"]
    scope: list[str] | None = None
    while "--scope" in args:
        at = args.index("--scope")
        if at + 1 >= len(args) or args[at + 1].startswith("--"):
            print("cannot run: --scope takes an epic/<name> or a task/<epic>/<name>",
                  file=sys.stderr)
            return CANNOT_RUN
        scope = (scope or []) + [args[at + 1]]
        del args[at:at + 2]
    if scope is not None and not report:
        print("cannot run: --scope restricts the outstanding report, and only --outstanding "
              "prints one", file=sys.stderr)
        return CANNOT_RUN
    single = None
    if "--node" in args:
        at = args.index("--node")
        if at + 1 >= len(args):
            print("cannot run: --node takes a file", file=sys.stderr)
            return CANNOT_RUN
        single = args[at + 1]
        del args[at:at + 2]
    against = None
    if "--against" in args:
        at = args.index("--against")
        if at + 1 >= len(args):
            print("cannot run: --against takes a directory", file=sys.stderr)
            return CANNOT_RUN
        against = args[at + 1]
        del args[at:at + 2]
    specification = None
    if "--specification" in args:
        at = args.index("--specification")
        if at + 1 >= len(args):
            print("cannot run: --specification takes a directory", file=sys.stderr)
            return CANNOT_RUN
        specification = args[at + 1]
        del args[at:at + 2]
    if "--check-record" in args:
        at = args.index("--check-record")
        if at + 1 >= len(args):
            print("cannot run: --check-record takes a file", file=sys.stderr)
            return CANNOT_RUN
        named = args[at + 1]
        del args[at:at + 2]
        if verify or report or single is not None or against is not None \
                or specification is not None or len(args) != 1:
            print("cannot run: expected --check-record <record> <target-source-root>",
                  file=sys.stderr)
            return CANNOT_RUN
        return check_record(named, args[0])
    if "--findings" in args:
        at = args.index("--findings")
        if at + 1 >= len(args):
            print("cannot run: --findings takes a review record", file=sys.stderr)
            return CANNOT_RUN
        named = args[at + 1]
        del args[at:at + 2]
        if verify or report or single is not None or against is not None \
                or specification is not None or args:
            print("cannot run: --findings stands alone, with the review record",
                  file=sys.stderr)
            return CANNOT_RUN
        return print_findings(named)
    if "--standing" in args:
        at = args.index("--standing")
        rest = args[at + 1:]
        del args[at:]
        narrowed: dict[str, list[str]] = {"--rule": [], "--file": []}
        positional = []
        while rest:
            word = rest.pop(0)
            if word in narrowed and rest and not rest[0].startswith("--"):
                narrowed[word].append(rest.pop(0))
            elif word.startswith("--"):
                positional = []
                break
            else:
                positional.append(word)
        if verify or report or single is not None or against is not None \
                or specification is not None or args or len(positional) != 3:
            print("cannot run: expected --standing <delivery-root> <target> <target-source-root> "
                  "[--rule <id>]... [--file <path>]...", file=sys.stderr)
            return CANNOT_RUN
        return standing(*positional, narrowed["--rule"], narrowed["--file"])
    if "--recurring" in args:
        at = args.index("--recurring")
        rest = args[at + 1:]
        del args[at:]
        if verify or report or single is not None or against is not None \
                or specification is not None or args or len(rest) != 3 \
                or any(a.startswith("--") for a in rest):
            print("cannot run: expected --recurring <delivery-root> <target> <standard>",
                  file=sys.stderr)
            return CANNOT_RUN
        return recurring(*rest)
    if "--red-guard" in args:
        at = args.index("--red-guard")
        rest = args[at + 1:]
        del args[at:]
        if verify or report or single is not None or against is not None \
                or specification is not None or args or len(rest) != 2 \
                or rest[0] not in ("hold", "check", "restore"):
            print("cannot run: expected --red-guard hold|check|restore <target-source-root>",
                  file=sys.stderr)
            return CANNOT_RUN
        return red_guard(rest[0], rest[1])
    if "--unrecorded" in args:
        at = args.index("--unrecorded")
        rest = args[at + 1:]
        del args[at:]
        if verify or report or single is not None or against is not None \
                or specification is not None or args or not rest \
                or any(a.startswith("--") for a in rest):
            print("cannot run: expected --unrecorded <target-source-root> <record> ...",
                  file=sys.stderr)
            return CANNOT_RUN
        return unrecorded(rest[0], rest[1:])
    if "--test-owner" in args:
        at = args.index("--test-owner")
        rest = args[at + 1:]
        del args[at:]
        if verify or report or single is not None or against is not None \
                or specification is not None or args or len(rest) < 3 \
                or any(a.startswith("--") for a in rest):
            print("cannot run: expected --test-owner <delivery-root> <task> <test> [<test> ...]",
                  file=sys.stderr)
            return CANNOT_RUN
        return test_owner(rest[0], rest[1], rest[2:])
    if "--contract" in args:
        at = args.index("--contract")
        branch = args[at + 1] if at + 1 < len(args) and not args[at + 1].startswith("--") \
            else None
        del args[at:at + 1 + (1 if branch is not None else 0)]
        if verify or report or single is not None or against is not None \
                or specification is not None or args:
            print("cannot run: --contract stands alone, with a branch name at most",
                  file=sys.stderr)
            return CANNOT_RUN
        return print_contract_index() if branch is None else print_contract_branch(None, branch)
    if "--worktreeinclude" in args:
        at = args.index("--worktreeinclude")
        if at + 1 >= len(args):
            print("cannot run: --worktreeinclude takes a file", file=sys.stderr)
            return CANNOT_RUN
        named = args[at + 1]
        del args[at:at + 2]
        write = "--write" in args
        args = [a for a in args if a != "--write"]
        if verify or report or single is not None or against is not None \
                or specification is not None or len(args) != 1:
            print("cannot run: expected --worktreeinclude <file> <target-source-root> [--write]",
                  file=sys.stderr)
            return CANNOT_RUN
        return run_worktreeinclude(named, args[0], write)
    if "--standard" in args:
        at = args.index("--standard")
        if at + 1 >= len(args):
            print("cannot run: --standard takes a file", file=sys.stderr)
            return CANNOT_RUN
        named = args[at + 1]
        del args[at:at + 2]
        reading = "--reading" in args
        args = [a for a in args if a != "--reading"]
        reach = "--reach" in args
        args = [a for a in args if a != "--reach"]
        tests_of = None
        if "--tests" in args:
            at = args.index("--tests")
            if at + 1 >= len(args) or args[at + 1].startswith("--"):
                print("cannot run: --tests takes the target source root the test-author writes "
                      "in", file=sys.stderr)
                return CANNOT_RUN
            tests_of = Path(args[at + 1])
            del args[at:at + 2]
            if reading or reach or "--for" in args or verify or report or single is not None \
                    or against is not None or specification is not None or args:
                print("cannot run: --tests stands with --standard and nothing else",
                      file=sys.stderr)
                return CANNOT_RUN
            return write_tests_view(named, tests_of)
        for_paths: list[str] = []
        while "--for" in args:
            at = args.index("--for")
            if at + 1 >= len(args):
                print("cannot run: --for takes a file", file=sys.stderr)
                return CANNOT_RUN
            for_paths.append(args[at + 1])
            del args[at:at + 2]
        if for_paths and not (reading or reach):
            print("cannot run: --for narrows --reading and names what --reach reports on; it has "
                  "no effect without one of them", file=sys.stderr)
            return CANNOT_RUN
        if reach:
            if reading or not for_paths or verify or report or single is not None \
                    or against is not None or specification is not None or args:
                print("cannot run: --reach stands with --standard and at least one --for, and "
                      "nothing else", file=sys.stderr)
                return CANNOT_RUN
            return print_reach(named, for_paths)
        if reading:
            if verify or report or single is not None or against is not None \
                    or specification is not None or args:
                print("cannot run: --reading stands with --standard and --for at most",
                      file=sys.stderr)
                return CANNOT_RUN
            return print_reading_rules(named, for_paths)
        if verify or report or single is not None or args:
            print("cannot run: --standard stands alone, with --against and --specification at "
                  "most", file=sys.stderr)
            return CANNOT_RUN
        return check_standard(named, against, specification)
    if against is not None:
        print("cannot run: --against says which tree a standard is held against, and only "
              "--standard holds one", file=sys.stderr)
        return CANNOT_RUN
    if specification is not None:
        print("cannot run: --specification says which specification a standard's `decides` "
              "resolve against, and only --standard holds one", file=sys.stderr)
        return CANNOT_RUN
    if report and (verify or single is not None):
        print("cannot run: --outstanding stands alone", file=sys.stderr)
        return CANNOT_RUN
    reviewing: set[str] = set()
    while "--review" in args:
        at = args.index("--review")
        if at + 1 >= len(args) or args[at + 1].startswith("--"):
            print("cannot run: --review takes the name of the review being written",
                  file=sys.stderr)
            return CANNOT_RUN
        reviewing.add(f"review/{args[at + 1]}")
        del args[at:at + 2]
    if reviewing and (report or single is not None):
        print("cannot run: --review holds the review being written to its tasks as they stand, "
              "over the whole delivery; the outstanding report names what every review leaves "
              "owed, and --node opens one file", file=sys.stderr)
        return CANNOT_RUN

    if single is not None:
        if verify or len(args) != 1 or any(a.startswith("--") for a in args):
            print("cannot run: expected --node <file> <delivery-root>; one file is validated "
                  "against its contract and the delivery root it sits under, and nothing else "
                  "is opened", file=sys.stderr)
            return CANNOT_RUN
        root = Path(args[0])
        if not root.is_dir():
            print(f"cannot run: delivery root {root} is not a directory", file=sys.stderr)
            return CANNOT_RUN
        try:
            validator = contract()
            names = pass_names()
        except (FileNotFoundError, json.JSONDecodeError, KeyError) as broken:
            print(f"cannot run: {broken}", file=sys.stderr)
            return CANNOT_RUN
        return check_single(root, single, validator, names)
    if len(args) not in (3, 4) or any(a.startswith("--") for a in args):
        print("cannot run: expected [--check [--review <name>] | --outstanding] "
              "<delivery-root> <work-root> <target-source-root> [<specification-root>], "
              "or --standard <file>, or --contract <branch>, on its own", file=sys.stderr)
        return CANNOT_RUN

    root = Path(args[0])
    # An initiative planned and never delivered has no delivery root yet; what is outstanding
    # there is every task of the plan, so the report reads the absent root as an empty one.
    if not root.is_dir() and not (report and not root.exists() and root.parent.is_dir()):
        print(f"cannot run: delivery root {root} is not a directory", file=sys.stderr)
        return CANNOT_RUN
    work = Path(args[1])
    if not work.is_dir():
        print(f"cannot run: work root {work} is not a directory", file=sys.stderr)
        return CANNOT_RUN

    try:
        validator = contract()
        names = pass_names()
        standard = standard_contract()
    except (FileNotFoundError, json.JSONDecodeError, KeyError) as broken:
        print(f"cannot run: {broken}", file=sys.stderr)
        return CANNOT_RUN

    target = Path(args[2])
    if not target.is_dir():
        print(f"cannot run: target source root {target} is not a directory", file=sys.stderr)
        return CANNOT_RUN
    closed = (work / plan.CLOSURE_FILE).is_file()
    specification = Path(args[3]) if len(args) == 4 else None
    if not closed:
        if specification is None:
            print("cannot run: a live plan validates against its specification, and this "
                  "validates against the plan; name the specification root", file=sys.stderr)
            return CANNOT_RUN
        if not specification.is_dir():
            print(f"cannot run: specification root {specification} is not a directory",
                  file=sys.stderr)
            return CANNOT_RUN

    plan_nodes, plan_problems = load_plan(work, specification)
    if plan_problems:
        for problem in plan_problems:
            print(problem, file=sys.stderr)
        print(f"cannot run: the plan at {work} does not hold together "
              f"({len(plan_problems)} problem(s) above); fix it with plan.py before "
              f"delivering against it", file=sys.stderr)
        return CANNOT_RUN
    receipts: list[str] = []
    nodes, problems = collect(root, validator, names, closed, receipts)
    absent = sorted(rid for rid in reviewing if rid not in nodes)
    if absent:
        print(f"cannot run: --review names {', '.join(absent)}, which {root} does not hold; it "
              f"names the review being written, after its record is", file=sys.stderr)
        return CANNOT_RUN
    problems += cross_problems(nodes, plan_nodes, work, names, root, target, standard, closed,
                               receipts, reviewing)
    repinned: set[str] = set()
    if report:
        # A record over a task re-planned since — its pin, its notes, the nodes it implements
        # all moved with the plan — is owed a new delivery, and every refusal it draws says
        # that one thing. The report lists the task to deliver again, and refuses only what
        # the re-plan does not explain.
        repinned = repinned_tasks(nodes, work)
        stale = tuple(f"{kind}/{tid[len('task/'):]}:" for tid in repinned
                      for kind in ("implementation", "proof"))
        problems = [p for p in problems if REPIN_MARK not in p and not p.startswith(stale)]
    if problems:
        for problem in sorted(set(problems)):
            print(problem)
        refused = "the outstanding report" if report else DELIVERY_FILE
        print(f"\n{len(set(problems))} problem(s) over {len(nodes)} node(s). "
              f"{refused} is not derived over a delivery that does not hold together.")
        return 1

    if report:
        if scope is not None:
            refused = scope_of(plan_nodes, scope)[2]
            if refused:
                for problem in refused:
                    print(f"cannot run: {problem}", file=sys.stderr)
                return CANNOT_RUN
        print(outstanding_report(nodes, plan_nodes, target, scope, repinned))
        return 0

    delivery = derive(nodes, names)
    graph_contract = json.loads(DELIVERY_GRAPH_CONTRACT.read_text(encoding="utf-8"))
    broken = sorted(Draft202012Validator(graph_contract).iter_errors(delivery), key=str)
    if broken:  # a derivation this script produced and cannot ship is a defect in this script
        print(f"cannot run: the derived delivery does not satisfy "
              f"{DELIVERY_GRAPH_CONTRACT.name}: {broken[0].message}", file=sys.stderr)
        return CANNOT_RUN
    text = json.dumps(delivery, indent=2, ensure_ascii=False) + "\n"
    index_path = root / DELIVERY_FILE

    if verify:
        if not index_path.is_file():
            print(f"STALE: {index_path} does not exist; the delivery has never been derived")
            return 1
        if index_path.read_text(encoding="utf-8") != text:
            print(f"STALE: {index_path} is not what the nodes derive to. Run without --check to "
                  f"rewrite it; do not edit it, because every fact in it lives in a node file")
            return 1
        print(f"delivery checked: {index_path} matches {len(delivery['nodes'])} node(s)")
        for line in unread_unpaired(nodes):
            print(line)
        for line in unreconciled_reviews(nodes, target):
            print(f"  {line}")
        for line in receipts:
            print(f"  {line}")
        return 0

    index_path.write_text(text, encoding="utf-8")
    by_kind = [f"{count} {kind}" for kind in KINDS
               if (count := sum(1 for n in nodes.values() if n["kind"] == kind))]
    tasks = sum(1 for n in plan_nodes.values() if n["kind"] == "task")
    done = len({task_of(nid) for nid, node in nodes.items()
                if node["kind"] == "implementation"})
    unmet = sum(len(n.get("unmet", [])) for n in delivery["nodes"])
    unproven = sum(len(n.get("unproven", [])) for n in delivery["nodes"])
    findings = sum(n.get("findings", 0) for n in delivery["nodes"])
    print(f"derived {index_path}: {len(delivery['nodes'])} node(s), "
          f"{len(delivery['edges'])} edge(s), contract {delivery['contract_version']}")
    for line in unread_unpaired(nodes):
        print(line)
    for line in unreconciled_reviews(nodes, target):
        print(f"  {line}")
    for line in receipts:
        print(f"  {line}")
    print(f"  {', '.join(by_kind) or 'no nodes'}; {done} of {tasks} task(s) hold a record; "
          f"{unmet} criterion(s) recorded unmet; {unproven} recorded unproven; "
          f"{findings} finding(s)"
          + ("; the plan is closed" if closed else ""))
    return 0


if __name__ == "__main__":
    # A reader that stops early — `| head` — ends this quietly, as it ends any command-line
    # tool, never as a traceback and a failing exit over output that was sound.
    import signal
    if hasattr(signal, "SIGPIPE"):
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    raise SystemExit(main())
