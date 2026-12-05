#!/usr/bin/env python3
"""Answer an initiative's completion state, from disk and git alone, and hold the orchestration
log's line forms.

This is a library and one command. The grant's continuation and its closing read the completion
state, and `deliver.py --next` reads the log's last line through the forms
defined here; the commit check, `door.py`, `handoff.py`, `grant.py` and telemetry read the same
forms. «An initiative's completion state is a script's answer, read from disk and git alone: its
first line is `state A`, `state B` or `not yet`, and every check it ran follows with its output
verbatim.» (SPEC-008 R1)

- `state A` — every task of the scope is delivered, proven — or delivered as the substrate alone,
  which owes no proof — and reviewed, and the run is measured and committed: the records
  (`deliver.py --outstanding`, restricted to the scope where one is named), no implementation
  record of the scope recording a criterion unmet that R12 does not answer, a review record naming
  each task whose records changed in the window and committed after them, a proof-only
  re-delivery answering each certification the first such review refused with a testable
  remainder over a task of the scope, `deliver.py --check`, `plan.py --check`, `spec.py`, a commit
  under the telemetry root after the last record and review, a tree holding only the paths the
  grant recorded pending at arming, every commit in the window naming a skill, or `siegard`, and
  the slug, and none of them on a remote.
- `state B` — the initiative's orchestration log, changed in the window, ends with a stop line of
  a class the stop list holds, and the measure, commit and remote conditions hold; or a commit in
  the window touched `siegard.json` or a standard it declares, which only the person authors; or
  a commit in the window names no skill, nor `siegard`, and the slug: «A commit in the window that
  names no skill, nor `siegard`, and the slug, and is no reconciliation R2 admits, is state B on
  its own» (SPEC-008 R11); or the scope holds everything state A asks but criteria recorded unmet.
- `not yet` — neither; the checks that failed say what is left.

The window is the commits since the later of the grant's arming and the initiative's `run:` line,
read over the initiative's roots: a grant spans initiatives and days, and another initiative's
commits are not this one's.

Every root comes from `project.py`, run as a command, so `siegard.json` keeps its one reader. Every
check runs the framework's own command and quotes what it printed; nothing is re-derived here.

Declared dependencies: PyYAML, jsonschema (this script also imports deliver.py, plan.py and
spec.py, its siblings, and runs them and project.py as commands).

Usage:  goal.py --state <project-root> --slug <slug> --since <commit> [--target <key>] [--scope <id>]... [--untouched <path>]...
                                    answer state A, state B or not yet, then every check
        goal.py --help              print this text and stop
        A scope id is epic/<name> or task/<epic>/<name> of the slug's live plan; with no --scope,
        the scope is the whole plan. --target may be left out where siegard.json declares one
        target. --untouched names a path `git status --porcelain` may list without the state
        failing it.
Exit:   0 state A or state B
        1 not yet
        2 cannot run
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
import subprocess
import sys
from pathlib import Path

BIN = Path(__file__).resolve().parent
sys.path.insert(0, str(BIN))

CANNOT_RUN = 2
PLUGIN_MANIFEST = BIN.parent / ".claude-plugin" / "plugin.json"
SKILLS = BIN.parent / "skills"
STOP_CLASSES = ("blocking", "silence", "rebind", "producers", "gave-up", "infrastructure",
                "project-file", "pending-change", "specification", "contradiction",
                "stands", "analyse", "outside-task", "already-met", "unclassified")
RECONCILED = ("siegard-trace.json", "siegard-reconcile/")
CORRECTABLE = ("contradicts",)
STOP_LINE = re.compile(r"^(?:- )?stop: (\S+) — (.+)$")
DERIVED = ("precondition unmet", "rule violated", "already done", "reading paid twice")
JUDGED = ("keeps the route", "serves the stated goal", "can be undone", "costs less")
CRITERIA = DERIVED + JUDGED
DOOR_LINE = re.compile(r"^(?P<verb>recommended|decided): (?P<door>.+?) — (?P<criterion>"
                       + "|".join(CRITERIA) + r") — (?P<fact>.+)$")
DOOR_VERBS = ("recommended:", "decided:")
TAKEN_JUDGED = re.compile(r"^(?:- )?`?decided: .+? — (?:" + "|".join(JUDGED) + r") — ")
ARMED_DIR = "siegard"
ARMED_FILE = "goal.json"
ENDED_FILE = "goals-ended.jsonl"
ARMED_CONTRACT = "goal-armed/1"
PAUSE_AFTER = 3
ORCHESTRATION = "siegard"
RUN_LINE = re.compile(r"^(?:- )?run: (.+)$")
RECORDS_DONE = ("every task has a record, and every record its proof",
                "every task in the scope has a record, and every record its proof")


class Refused(Exception):
    pass


def command(args: list[str], cwd: Path | None = None) -> tuple[int, str]:
    done = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
    return done.returncode, (done.stdout + done.stderr).rstrip("\n")


def script(name: str, *args: str) -> tuple[int, str]:
    return command([sys.executable, "-B", str(BIN / name), *args])


def git(root: Path, *args: str) -> str:
    code, out = command(["git", "-C", str(root), *args])
    if code != 0:
        raise Refused(f"git {' '.join(args)}: {out}")
    return out


def plugin_version() -> str:
    return json.loads(PLUGIN_MANIFEST.read_text(encoding="utf-8"))["version"]


def resolve(project_root: Path, target: str | None) -> dict:
    """The roots `project.py` prints, read from its own lines: `<field>: <path>` and
    `target <key>: <path>`."""
    code, out = script("project.py", str(project_root))
    if code != 0 or out.startswith("no project file"):
        raise Refused(f"project.py {project_root} did not resolve the project:\n{out}")
    fields: dict = {"targets": {}, "standards": []}
    for line in out.splitlines():
        found = re.match(r"^standard(?: \S+)?: (.+)$", line)
        if found and found.group(1) != "declared none":
            fields["standards"].append(Path(found.group(1)))
            continue
        found = re.match(r"^target (\S+): (.+)$", line)
        if found:
            fields["targets"][found.group(1)] = Path(found.group(2))
            continue
        found = re.match(r"^(specification_root|work_root|delivery_root|telemetry_root): (.+)$",
                         line)
        if found:
            fields[found.group(1)] = Path(found.group(2))
    missing = [name for name in ("specification_root", "work_root", "delivery_root",
                                 "telemetry_root") if name not in fields]
    if missing or not fields["targets"]:
        raise Refused(f"siegard.json declares no {', '.join(missing or ['targets'])}; "
                      f"/siegard-config declares it")
    if target is None:
        if len(fields["targets"]) != 1:
            raise Refused(f"siegard.json declares {len(fields['targets'])} targets; name one "
                          f"with --target ({', '.join(sorted(fields['targets']))})")
        target = next(iter(fields["targets"]))
    if target not in fields["targets"]:
        raise Refused(f"siegard.json declares no target {target}")
    fields["target"] = target
    code, top = command(["git", "-C", str(project_root), "rev-parse", "--show-toplevel"])
    if code != 0:
        raise Refused(f"{project_root} is not under git: {top}")
    fields["home"] = Path(top)
    return fields


def roots(fields: dict, slug: str) -> tuple[Path, Path, Path, Path]:
    return (fields["delivery_root"] / slug, fields["work_root"] / slug,
            fields["targets"][fields["target"]], fields["specification_root"])


def relative(fields: dict, path: Path) -> str:
    try:
        return path.resolve().relative_to(fields["home"].resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def scope_tasks(work: Path, specification: Path, scope: list[str]) -> tuple[list[str], list[str]]:
    """The tasks a run carries: the scope's and what it depends on, or the whole plan."""
    import deliver
    closed = (work / "closure.md").is_file()
    nodes, problems = deliver.load_plan(work, None if closed else specification)
    if problems:
        raise Refused("the plan does not hold together:\n" + "\n".join(problems))
    if not scope:
        return sorted(tid for tid, node in nodes.items() if node["kind"] == "task"), []
    chosen, carried, refused = deliver.scope_of(nodes, scope)
    if refused:
        raise Refused("\n".join(refused))
    return chosen + carried, carried


def last_commit(fields: dict, since: str, *paths: Path) -> str | None:
    out = git(fields["home"], "log", "-1", "--format=%H", f"{since}..HEAD", "--",
              *[relative(fields, p) for p in paths])
    return out or None


def after(fields: dict, later: str, earlier: str) -> bool:
    code, _ = command(["git", "-C", str(fields["home"]), "merge-base", "--is-ancestor", earlier,
                       later])
    return code == 0


def reconciliation_only(fields: dict, commit: str, line: str) -> bool:
    """A `/reconcile` commit names its own record's slug, never the initiative's, and touches the
    trace and that record alone — the route a delivery's drift is answered by."""
    named = re.match(r"^\S+ reconcile ([^\s:]+)(?=[:\s]|$)", line)
    if not named:
        return False
    record = RECONCILED[1] + named.group(1)
    paths = git(fields["home"], "show", "--name-only", "--format=", commit).splitlines()
    return bool(paths) and all(p in (RECONCILED[0], f"{record}.md")
                               or p.startswith(f"{record}.returns/") for p in paths)


def proof_answer(fields: dict, slug: str, since: str, delivery: Path,
                 tasks: list[str]) -> tuple[bool, str]:
    """Whether the run closed what its review left testable: «each certification the first review
    committed in the window refused with a testable remainder, over the proof of a task of
    the scope, is answered by a proof-only re-delivery of one such task committed after that
    review» (SPEC-008 R2). A certification names, under `read_at`, the proof files it read; the
    tasks it owes are those whose proof records name them, and one re-delivery among them closes
    it. The review is the first whose reconciliation record, beside the trace under the review's
    name, holds such a certification; a later review's remainder is relayed, as the step runs
    once. A `siegard <slug>: prove <task>` commit names its task by its id, or by its bare name
    where one task of the scope alone carries it."""
    proving: dict[str, str] = {}
    for tid in tasks:
        record = delivery / "proof" / f"{tid[len('task/'):]}.md"
        if record.is_file():
            for entry in front_of(record).get("tests") or []:
                if isinstance(entry, dict) and isinstance(entry.get("file"), str):
                    proving.setdefault(entry["file"], tid)
    added = git(fields["home"], "log", "--reverse", "--diff-filter=A", "--format=%H",
                "--name-only", f"{since}..HEAD", "--", relative(fields, delivery / "review"))
    stamp, owed, review = None, {}, None
    for line in added.splitlines():
        if re.fullmatch(r"[0-9a-f]{40}", line):
            stamp = line
            continue
        record = fields["home"] / "siegard-reconcile" / Path(line).name
        if not line.endswith(".md") or not record.is_file():
            continue
        for e in front_of(record).get("nodes") or []:
            if not isinstance(e, dict) or e.get("remainder") != "testable":
                continue
            read = [proof.get("file") for proof in (e.get("read_at") or {}).get("proof") or []
                    if isinstance(proof, dict)]
            held = sorted({proving[name] for name in read if name in proving})
            if held:
                owed[str(e.get("node"))] = held
        if owed:
            review = line
            break
    if not owed:
        return True, ("no review committed in the window left a testable remainder over "
                      "the proof of a task of the scope")
    proved = git(fields["home"], "log", "--format=%H %s", f"{stamp}..HEAD")
    by_name: dict[str, list[str]] = {}
    for tid in tasks:
        by_name.setdefault(tid.rsplit("/", 1)[-1], []).append(tid)
    done: set[str] = set()
    for line in proved.splitlines():
        m = re.match(rf"^\S+ {ORCHESTRATION} {re.escape(slug)}: prove (?:task/)?(\S+)$", line)
        if not m:
            continue
        named = m.group(1)
        if f"task/{named}" in tasks:
            done.add(f"task/{named}")
        elif "/" not in named and len(by_name.get(named, [])) == 1:
            done.add(by_name[named][0])
    open_ = [node for node, held in owed.items() if not done & set(held)]
    lines = [f"{review} left {len(owed)} certification(s) with a testable remainder over the "
             f"proof of a task of the scope"]
    for node, held in owed.items():
        answer = sorted(done & set(held))
        lines.append(f"  {node}: " + (f"answered by the proof-only re-delivery of {answer[0]}"
                                      if answer else
                                      "no proof-only re-delivery committed after it, of "
                                      + " or ".join(held)))
    return not open_, "\n".join(lines)


def front_of(record: Path) -> dict:
    import spec
    match = spec.FENCE.match(record.read_text(encoding="utf-8"))
    if not match:
        return {}
    front = spec.load_yaml(match.group(1))
    return front if isinstance(front, dict) else {}


def entries(front: dict, field: str) -> list[dict]:
    import spec
    return [e for e in spec.listed(front, field)
            if isinstance(e, dict) and isinstance(e.get("criterion"), str)]


def review_tasks(record: Path) -> list[str]:
    import spec
    return [t for t in spec.listed(front_of(record), "tasks") if isinstance(t, str)]


def answering_tests(fields: dict, since: str, delivery: Path, tid: str, criterion: str,
                    named: dict[Path, list[str]]) -> list[str]:
    """The tests, in files the task's own proof names, that a review committed in the window, naming the task, gives the criterion `covered` by: «A criterion recorded `met: false` is
    answered, and no longer one recorded unmet, where a review committed in the window names
    the criterion's task and gives the criterion `covered` by a test in a file the task's own proof
    record names» (SPEC-008 R12). A review and a proof quote one test by different names where it
    is parametrized, so the file is what they share."""
    record = delivery / "proof" / f"{tid[len('task/'):]}.md"
    if not record.is_file():
        return []
    proof = front_of(record)
    held = {t.get("file") for t in (proof.get("tests") or []) if isinstance(t, dict)}
    found: list[str] = []
    for path in sorted(named):
        if tid not in named[path] or last_commit(fields, since, path) is None:
            continue
        for entry in entries(front_of(path), "coverage"):
            if entry.get("criterion") != criterion or entry.get("state") != "covered":
                continue
            for test in entry.get("tests") or []:
                if isinstance(test, dict) and test.get("file") in held:
                    label = f"{test['file']}::{test.get('name')}"
                    if label not in found:
                        found.append(label)
    return found


def criteria_answer(fields: dict, since: str, delivery: Path, tasks: list[str],
                    named: dict[Path, list[str]]) -> tuple[bool, str]:
    """The criteria the scope's implementation records say are unmet and no review answers by a
    test of the task's own proof, which fail the check, those it names as answered, and the
    criteria the window's reviews of the scope left other than covered, which it names and never
    fails on."""
    unmet, answered = [], []
    for tid in tasks:
        record = delivery / "implementation" / f"{tid[len('task/'):]}.md"
        if record.is_file():
            for e in entries(front_of(record), "criteria"):
                if e.get("met") is not False:
                    continue
                by = answering_tests(fields, since, delivery, tid, e["criterion"], named)
                if by:
                    answered += [f"  {tid}: {e['criterion']}", *[f"    answered by {b}" for b in by]]
                else:
                    unmet.append(f"  {tid}: {e['criterion']}")
    lines = ([f"{len(unmet)} criterion(s) recorded unmet:", *unmet] if unmet else
             ["no implementation record of the scope records a criterion unmet"])
    if answered:
        lines += [f"{len([a for a in answered if not a.startswith('    ')])} criterion(s) recorded "
                  f"unmet and answered by a test file of the task's own proof that a review "
                  f"gives covered:", *answered]
    scope = set(tasks)
    for path in sorted(named):
        if not scope & set(named[path]) or last_commit(fields, since, path) is None:
            continue
        left = [f"  {e.get('state')}: {e['criterion']}" for e in entries(front_of(path), "coverage")
                if e.get("state") != "covered"]
        if left:
            lines += [f"{relative(fields, path)} left {len(left)} criterion(s) other than "
                      f"covered:", *left]
    return not unmet, "\n".join(lines)


def log_line(raw: str) -> str:
    """An orchestration log's line as its form is read: past an opening `- ` and backticks."""
    line = raw.strip()
    if line.startswith("- "):
        line = line[2:].strip()
    return line.strip("`").strip()


GRANT_MARK = "(grant sha256 "


def judged_taken(fields: dict, since: str, log_file: Path, grant: str) -> int:
    """The judged doors a grant took in one log since it armed: `decided:` lines whose criterion is
    a rung of the ladder, in the log as it stands on disk and not in it at `since`, that end with
    the grant's own mark, so a line written and not yet committed is counted too: «The budget left
    is the grant's budget less the judged `decided:` lines carrying its mark that the stopped
    initiative's log holds on disk beyond what it held when the grant armed» (SPEC-011 R5)."""
    at = relative(fields, log_file)
    now = log_file.read_text(encoding="utf-8") if log_file.is_file() else ""
    before = subprocess.run(["git", "-C", str(fields["home"]), "show", f"{since}:{at}"],
                            capture_output=True, text=True).stdout
    earlier = [line.strip() for line in before.splitlines()]
    taken = 0
    for line in (line.strip() for line in now.splitlines()):
        if line in earlier:
            earlier.remove(line)
        elif TAKEN_JUDGED.match(line) and f"{GRANT_MARK}{grant})" in line:
            taken += 1
    return taken


def window_since(fields: dict, slug: str, since: str) -> str:
    """Where an initiative's window opens: the later of the grant's arming and the commit that
    added the initiative's newest `run:` line, read over the initiative's roots."""
    log_file = fields["delivery_root"] / slug / "orchestration.md"
    if not log_file.is_file():
        return since
    at = relative(fields, log_file)
    code, out = command(["git", "-C", str(fields["home"]), "log", "--format=%H", "-G", "^(- )?run: ",
                         f"{since}..HEAD", "--", at])
    newest = out.splitlines()[0] if code == 0 and out.strip() else None
    return newest or since


def checks(fields: dict, slug: str, since: str, scope: list[str],
           untouched: list[str]) -> tuple[dict[str, tuple[bool, str]], str | None]:
    delivery, work, target, specification = roots(fields, slug)
    closed = (work / "closure.md").is_file()
    found: dict[str, tuple[bool, str]] = {}

    scoped = [arg for ref in scope for arg in ("--scope", ref)]
    code, out = script("deliver.py", "--outstanding", str(delivery), str(work), str(target),
                       *([] if closed else [str(specification)]), *scoped)
    found["records"] = (code == 0 and any(line in RECORDS_DONE for line in out.splitlines()), out)

    try:
        tasks, _ = scope_tasks(work, specification, scope)
        reviews = sorted((delivery / "review").glob("*.md"))
        named = {path: review_tasks(path) for path in reviews}
        unreviewed = []
        for tid in tasks:
            name = tid[len("task/"):]
            touched = last_commit(fields, since, delivery / "implementation" / f"{name}.md",
                                  delivery / "proof" / f"{name}.md")
            if touched is None:
                continue
            covering = [path for path, held in named.items() if tid in held
                        and (stamp := last_commit(fields, since, path)) is not None
                        and after(fields, stamp, touched)]
            if not covering:
                unreviewed.append(tid)
        found["review"] = (not unreviewed,
                           "every task whose records changed in the window is named by a "
                           "review committed after them" if not unreviewed else
                           "no review committed after the records names: " + ", ".join(unreviewed))
        found["criteria"] = criteria_answer(fields, since, delivery, tasks, named)
        found["prove"] = proof_answer(fields, slug, since, delivery, tasks)
    except Refused as refusal:
        found["review"] = (False, str(refusal))
        found["criteria"] = (False, str(refusal))
        found["prove"] = (False, str(refusal))

    code, out = script("deliver.py", "--check", str(delivery), str(work), str(target),
                       *([] if closed else [str(specification)]))
    found["delivery"] = (code == 0, out)
    code, out = script("plan.py", "--check", str(work), *([] if closed else [str(specification)]))
    found["plan"] = (code == 0, out)
    code, out = script("spec.py", str(specification))
    found["specification"] = (code == 0 and "specification sound" in out, out)

    measured = last_commit(fields, since, fields["telemetry_root"])
    delivered = last_commit(fields, since, delivery / "implementation", delivery / "proof",
                            delivery / "review")
    found["measure"] = (measured is not None and (delivered is None
                                                  or after(fields, measured, delivered)),
                        f"last commit under the telemetry root: {measured or 'none'}; last "
                        f"commit of a record or a review: {delivered or 'none'}")

    status = git(fields["home"], "status", "--porcelain", "--untracked-files=all")
    pending = [line[3:] for line in status.splitlines() if line.strip()]
    stray = [path for path in pending if path not in untouched]
    found["tree"] = (not stray, status or "clean")

    own = [relative(fields, path) for path in (delivery, work, target, specification)]
    log = git(fields["home"], "log", "--format=%H %s", f"{since}..HEAD", "--", *own)
    skills = {p.name for p in SKILLS.iterdir() if p.is_dir()} | {ORCHESTRATION}
    foreign = [line for line in log.splitlines()
               if not ((m := re.match(rf"^\S+ ([a-z-]+) {re.escape(slug)}(?=[:\s]|$)", line))
                       and m.group(1) in skills)
               and not reconciliation_only(fields, line.split()[0], line)]
    found["commits"] = (not foreign, "naming no skill, nor `siegard`, and the slug:\n" + "\n".join(foreign)
                        if foreign else log or "no commit in the window")

    authored = [fields["home"] / "siegard.json", *fields["standards"]]
    touched = git(fields["home"], "log", "--format=%h %s", f"{since}..HEAD", "--",
                  *[relative(fields, path) for path in authored])
    found["authored"] = (not touched, touched or "no commit in the window touches "
                         "siegard.json or a standard it declares")

    shipped = [line.split()[0] for line in log.splitlines()
               if git(fields["home"], "branch", "-r", "--contains", line.split()[0])]
    found["remote"] = (not shipped, "on a remote: " + ", ".join(shipped) if shipped
                       else "no commit in the window is on a remote")

    log_file = delivery / "orchestration.md"

    stop = None
    if log_file.is_file() and last_commit(fields, since, log_file):
        committed = git(fields["home"], "show", f"HEAD:{relative(fields, log_file)}")
        lines = [line for line in committed.splitlines() if line.strip()]
        matched = STOP_LINE.match(lines[-1]) if lines else None
        if matched and matched.group(1) in STOP_CLASSES:
            stop = lines[-1]
    return found, stop


def state(fields: dict, slug: str, since: str, scope: list[str],
          untouched: list[str]) -> tuple[str, list[str]]:
    found, stop = checks(fields, slug, since, scope, untouched)
    common = ("measure", "commits", "remote")
    if not found["authored"][0]:
        first = ("state B — a commit in the window touched siegard.json or a standard, "
                 "which only the person authors")
    elif not found["commits"][0]:
        first = ("state B — a commit in the window names no skill, nor `siegard`, and the slug, which "
                 "the route never rewrites")
    elif all(ok for ok, _ in found.values()):
        first = f"state A — {slug}: the scope is delivered, proven, reviewed and measured"
    elif stop and all(found[name][0] for name in common):
        first = f"state B — {stop.removeprefix('- ')}" + (
            "" if found["tree"][0] else "; the uncommitted files below are left for the person")
    elif all(ok for name, (ok, _) in found.items() if name != "criteria"):
        first = (f"state B — {slug}: the scope is delivered, reviewed and measured, and its "
                 f"records name criteria unmet")
    else:
        failed = [name for name, (ok, _) in found.items() if not ok]
        first = f"not yet — failing: {', '.join(failed)}" + (
            f"; the log ends with a stop line, and {', '.join(n for n in common if not found[n][0])} "
            f"must hold before it is state B" if stop else "")
    body = []
    for name, (ok, out) in found.items():
        body.append(f"check {name}: {'pass' if ok else 'FAIL'}")
        body += [f"  {line}" for line in out.splitlines()]
    return first, body


GRANT_COMMITS_LINE = ("Siegard: the grant armed in this project holds `commits`: run `grant.py --commit "
                      "<project-root> --file <path>...` before a commit; a first line `accepts` "
                      "authorizes it, and a first line `refuses` stops it unless the person's own "
                      "words in this session name that commit.")


GRANT_ROUTES_LINE = ("Siegard: the grant armed in this project holds `analyse` or `plan-work` among "
                     "its doors: a request that names no route is routed by `handoff.py --prepare "
                     "--route` and rendered, and the grant's answer is carried as its `carry:` line "
                     "says.")


def armed_path(home: Path) -> Path:
    """Where a goal armed before 6.0.0 was recorded, beside which a grant is recorded: inside the
    repository's git directory, shared by
    every worktree of it and never in the tree — the tree is what the state reads, and the
    measure commits the telemetry root whole."""
    common = Path(git(home, "rev-parse", "--git-common-dir"))
    return (common if common.is_absolute() else home / common) / ARMED_DIR / ARMED_FILE


def read_armed(path: Path) -> dict | None:
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return record if isinstance(record, dict) else None


def write_armed(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    held = path.with_suffix(".tmp")
    held.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    held.replace(path)


def end_armed(path: Path, record: dict, ended: str, reason: str) -> None:
    """The armed record leaves its place and is appended, ended, to the log beside it."""
    done = {**record, "ended": ended, "reason": reason,
            "ended_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    with (path.parent / ENDED_FILE).open("a", encoding="utf-8") as log:
        log.write(json.dumps(done) + "\n")
    path.unlink(missing_ok=True)


def take(args: list[str], flag: str, many: bool = False):
    values = []
    while flag in args:
        at = args.index(flag)
        if at + 1 >= len(args) or args[at + 1].startswith("--"):
            raise Refused(f"{flag} takes a value")
        values.append(args[at + 1])
        del args[at:at + 2]
        if not many:
            if flag in args:
                raise Refused(f"{flag} is named twice")
            break
    return values if many else (values[0] if values else None)


def main() -> int:
    args = sys.argv[1:]
    if "--help" in args or "-h" in args:
        print(__doc__.strip())
        return 0
    if "--state" not in args:
        print("cannot run: expected --state", file=sys.stderr)
        return CANNOT_RUN
    args.remove("--state")
    try:
        slug = take(args, "--slug")
        target = take(args, "--target")
        scope = take(args, "--scope", many=True)
        since = take(args, "--since")
        untouched = take(args, "--untouched", many=True)
    except Refused as refusal:
        print(f"cannot run: {refusal}", file=sys.stderr)
        return CANNOT_RUN
    if len(args) != 1 or args[0].startswith("--") or not slug or not since:
        print("cannot run: expected <project-root>, --slug <slug> and --since <commit>",
              file=sys.stderr)
        return CANNOT_RUN
    project_root = Path(args[0]).resolve()
    if not project_root.is_dir():
        print(f"cannot run: {project_root} is not a directory", file=sys.stderr)
        return CANNOT_RUN
    try:
        fields = resolve(project_root, target)
        first, body = state(fields, slug, window_since(fields, slug, since), scope, untouched)
    except Refused as refusal:
        print(f"cannot run: {refusal}", file=sys.stderr)
        return CANNOT_RUN
    print("\n".join([first, *body]))
    return 1 if first.startswith("not yet") else 0


if __name__ == "__main__":
    # A reader that stops early — `| head` — ends this quietly, as it ends any command-line
    # tool, never as a traceback and a failing exit over output that was sound.
    import signal
    if hasattr(signal, "SIGPIPE"):
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    sys.exit(main())
