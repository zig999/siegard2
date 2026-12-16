#!/usr/bin/env python3
"""Record the person's grant, and answer what it lets a session do without asking.

A grant is the person's own words, decided in advance, for the stops the framework would hand
back: «A grant is armed only by the person's own invocation of `/siegard-grant`, a skill closed to
the model, whose arguments are the person's words.» (SPEC-011 R1) With a grant armed it is the one
authority every session of the project goes on under — a door, a route, a commit, the closing of
an initiative and whether a session's stop continues — each held to a gate this script decides from
disk and git alone. Without one, every next step is the person's.

**`--arm` records the words, then the grant.** The words are the person's invocation of
`/siegard-grant` as typed — its flags, and any sentence after them — and are copied whole, by
`ask.py --record`, to a file under the telemetry root and named by their digest; an invocation
that names nothing is refused and arms nothing. A `--criterion` is written whole beside them,
one sentence on one line, under its digest, and the deciders read it as data: «a criterion alone is no clause»
(SPEC-011 R2). The grant is told apart by its mark, the words' digest taken with the instant it
was armed, so two grants armed with the same invocation never share one. It records the paths
pending at arming, which the completion state leaves to the person. The record sits inside the
repository's git directory, never in the tree, and a project holds one armed grant; a record of an
earlier contract is ended as `contract` and read as none. «A grant holds for every session of the
project: continuation answers the stop of each, and no session holds the grant apart from
another.» (SPEC-011 R16) The record is written at arming and by nothing after: what continuation
tracks for a session — its turn, its answer count, its pause, its reach — is that session's state,
one file per session under `grant-session/`, which only that session's hooks and commands write.

**`--decide` answers a stop's record, one line per decision.** `stop: <why>`, `take: <door> —
precondition unmet — <fact>`, `judge:` followed by the doors, the budget left and the criterion
line, which the door decider reads, or `step: <command>` for a step `deliver.py --next` printed
that is no door. «A decision that carries `settles` is `stop`: the choice is the person's.»
(SPEC-011 R4) «`--decide` answers in every session of the project alike, reading the state of the
session whose id the command's environment carries» (SPEC-011 R9).

**`--commit` and `--close` are the gates.** «A first line `accepts` is the authorization of that
commit; a first line `refuses` stops it unless the person's own words in the session name it.»
(SPEC-011 R7) The first line of each answer is `accepts` or `refuses`, a `refused:` line follows
for every refusal and a `checked:` line for every check that passed.

**Continuation answers every session's stops.** The plugin's `Stop` hook calls `continuation`,
which reads the next step `deliver.py --next` answers over the initiative a session's reach
names and blocks the stop with the door or the command, or allows it where nothing is left to take,
the stop is classed, the grant does not hold the door, another session holds the door's claim, or
the answer repeats with nothing a check could see changed — the fourth time running in that
session, which pauses that session's continuation until the person's next message in it.

Declared dependencies: PyYAML and jsonschema (through goal.py and spec.py, its siblings, which this
script imports; it runs ask.py and project.py as commands).

Usage:  grant.py --arm <project-root> [--slug <slug>] [--target <key>] [--doors <skill>[,<skill>...]|none] [--budget <n>] [--commits] [--close] [--correct contradicts] [--criterion <sentence>] --words-file <file|->
                                    record the person's words and arm the grant for the project, or
                                    for one initiative where --slug names it; --words-file is the
                                    invocation the person typed, copied verbatim; --doors names the
                                    entry points the grant takes, all five where it is absent, and
                                    `none` where the grant is for commits or a closing alone;
                                    --correct names the findings a run corrects; --criterion is the
                                    person's rule for breaking a tie, one sentence
        grant.py --disarm <project-root>
                                    end the armed grant, which is what /siegard-grant --clear runs
        grant.py --read <project-root>
                                    print this session and its state, then the armed grant, or
                                    say none is armed
        grant.py --decide <project-root> (--record <file> | --latest <skill> --after <commit>) --slug <slug>
                                    answer each decision of a handoff record; --latest reads the
                                    newest record `handoff.py --render` kept for that skill after
                                    that commit, and refuses where none was; --slug names the
                                    stopped initiative, whose budget a judged choice draws on,
                                    where the grant names none
        grant.py --commit <project-root> --file <path> [<path>...]
                                    answer whether the grant lets a session commit these paths,
                                    spelled from the project root
        grant.py --close <project-root> [--slug <slug>]
                                    answer whether the grant lets a session close one initiative;
                                    --slug names it where the grant names none
        grant.py --help             print this text and stop
Exit:   0 answered, armed, disarmed or read
        1 refused: an arming the checks refuse, with every reason, or a gate that answers `refuses`
        2 cannot run
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

BIN = Path(__file__).resolve().parent
sys.path.insert(0, str(BIN))
sys.path.insert(0, str(BIN.parent / "hooks"))

from jsonschema import Draft202012Validator  # noqa: E402

import goal  # noqa: E402
import turn  # noqa: E402

CANNOT_RUN = 2
REFUSED = 1
ALLOWED = ("analyse", "plan-work", "implement-task", "review-change", "reconcile")
CONTRACT = "grant-armed/3"
CORRECTABLE = ("contradicts",)
CORRECTIVE_DOORS = ("plan-work", "implement-task", "review-change")
SESSION_VARIABLE = "CLAUDE_CODE_SESSION_ID"
ARMED_FILE = "grant.json"
ENDED_FILE = "grants-ended.jsonl"
SESSION_DIR = "grant-session"
ASK_LINE = re.compile(r"^ask: (\S+) \(sha256 ([0-9a-f]{16})\)")
CREDENTIALS = re.compile(r"(^\.env|\.(pem|key|p12|pfx|jks)$|^id_(rsa|dsa|ecdsa|ed25519)|"
                         r"credential|secret|(^|/)\.ssh/|(^|/)\.aws/)", re.I)
SCANNER_CONFIG = (".secretlintignore", ".secretlintrc.json", ".gitleaksignore")
SCANNERS = ("secretlint", "gitleaks")
EXAMPLE_ENV = re.compile(r"^\.env(\.[\w-]+)*\.(example|sample|template)$", re.I)
CLOSED_AFTER = ("records", "review", "criteria", "delivery", "plan", "specification")
ROUTE_DOORS = ("analyse", "plan-work")


def grant_path(home: Path) -> Path:
    return goal.armed_path(home).with_name(ARMED_FILE)


def read_grant(path: Path) -> dict | None:
    record = goal.read_armed(path)
    return record if record is not None and record.get("contract") == CONTRACT else None


def end_grant(path: Path, record: dict, ended: str, reason: str,
              keep_sessions: bool = False) -> None:
    """The record appended, ended, to the log beside it, and removed. «An ended grant takes every
    session's state with it; an arming that replaces a grant keeps them.» (SPEC-011 R3) An arming
    passes `keep_sessions`, so each session's reach outlasts it."""
    done = {**record, "ended": ended, "reason": reason,
            "ended_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    with (path.parent / ENDED_FILE).open("a", encoding="utf-8") as log:
        log.write(json.dumps(done) + "\n")
    path.unlink(missing_ok=True)
    if not keep_sessions:
        shutil.rmtree(path.parent / SESSION_DIR, ignore_errors=True)


def mark_of(held: dict) -> str:
    """The digest a grant is told apart by: its words' digest taken with the instant it was
    armed, so two grants armed with the same invocation never share one. «A `decided:` line a
    grant took ends `(grant sha256 <digest>)`, and the grant's budget counts it.» (SPEC-011 R10)
    A record from before the mark existed is told apart by its words."""
    return held.get("mark") or held["words"]["sha256"]


def fields_of(project_root: Path, target: str | None) -> tuple[dict, str | None]:
    """The project's roots, and a line saying which target was taken where the person named none
    and the project declares several: the target only names where a record's own target is
    missing, and a grant takes nothing from it that a record does not carry."""
    said = None
    if target is None:
        code, out = goal.script("project.py", str(project_root))
        keys = sorted(re.findall(r"^target (\S+):", out, re.M)) if code == 0 else []
        if len(keys) > 1:
            said = (f"target: {keys[0]} — decided: the first of {', '.join(keys)}; a record's own "
                    f"target is read where it names one")
        target = keys[0] if keys else None
    return goal.resolve(project_root, target), said


def live_initiative(fields: dict, slug: str) -> list[str]:
    work = fields["work_root"] / slug
    found = []
    if not (work / "plan.json").is_file():
        found.append(f"{slug} names no live initiative: {work / 'plan.json'} does not exist")
    if (work / "closure.md").is_file():
        found.append(f"{slug} is closed: {work / 'closure.md'} exists")
    return found


def closed(fields: dict, slug: str) -> bool:
    """Whether an initiative's closure has landed: «An initiative holds its `closure.md` once
    `HEAD` holds it» (SPEC-011 R3). A closure written and not yet committed is the commit the
    closing still owes, and the gate that answers it reads the initiative as covered until then."""
    marker = goal.relative(fields, fields["work_root"] / slug / "closure.md")
    return goal.command(["git", "-C", str(fields["home"]), "cat-file", "-e",
                         f"HEAD:{marker}"])[0] == 0


def covered(fields: dict, held: dict) -> list[str]:
    """The initiatives a grant covers: the one it names, or every live one of the project."""
    if held.get("slug"):
        return [held["slug"]]
    base = fields["work_root"]
    return sorted(path.parent.name for path in base.glob("*/plan.json")
                  if not closed(fields, path.parent.name)) if base.is_dir() else []


def record_words(project_root: Path, text: str) -> tuple[Path, str]:
    done = subprocess.run([sys.executable, "-B", str(BIN / "ask.py"), "--record",
                           str(project_root), "--text-file", "-"],
                          input=text, capture_output=True, text=True)
    found = ASK_LINE.match(done.stdout) if done.returncode == 0 else None
    if found is None:
        raise goal.Refused(f"ask.py --record did not record the words: "
                           f"{(done.stdout + done.stderr).strip()}")
    return Path(found.group(1)), found.group(2)


def session_now() -> str | None:
    """The session a command runs in, as the harness names it in the command's environment, or
    None where it names none."""
    return (os.environ.get(SESSION_VARIABLE) or "").strip() or None


def instant() -> str:
    """Now, to the microsecond, in a form whose order is its string order."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def session_path(siegard_dir: Path, session: str) -> Path:
    return siegard_dir / SESSION_DIR / f"{re.sub(r'[^A-Za-z0-9_-]', '_', session)}.json"


def reach_read(raw: object) -> dict:
    reach = raw if isinstance(raw, dict) else {}
    return {key: reach.get(key) if isinstance(reach.get(key), str) and reach.get(key) else None
            for key in ("ask", "initiative", "at")}


def read_session(siegard_dir: Path, session: str, held: dict | None) -> dict:
    """A session's state, «read with every field empty where it is missing or unreadable»
    (SPEC-011 R16). The turn, the answer count and the pause count only under the grant they were
    recorded under, its mark kept beside them; the reach counts under any: «arming again keeps
    every session's reach» (SPEC-011 R16)."""
    try:
        raw = json.loads(session_path(siegard_dir, session).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raw = None
    if not isinstance(raw, dict):
        raw = {}
    mark = mark_of(held) if held else None
    state = {"session_id": session, "mark": mark, "person_turn": False, "blocks": 0,
             "last_answer": None, "paused": None, "reach": reach_read(raw.get("reach"))}
    if mark is not None and raw.get("mark") == mark:
        blocks = raw.get("blocks")
        state.update({"person_turn": raw.get("person_turn") is True,
                      "blocks": blocks if isinstance(blocks, int) and blocks >= 0 else 0,
                      "last_answer": raw.get("last_answer") if isinstance(raw.get("last_answer"), str) else None,
                      "paused": raw.get("paused") if isinstance(raw.get("paused"), str) else None})
    return state


def write_session(siegard_dir: Path, state: dict) -> None:
    """A session's state, written by that session's hooks and commands alone, whole, through a
    file of the writing process's own, so two writers never share a half-written one."""
    path = session_path(siegard_dir, state["session_id"])
    path.parent.mkdir(parents=True, exist_ok=True)
    held = path.with_name(f"{path.stem}.{os.getpid()}.tmp")
    held.write_text(json.dumps(state, indent=1) + "\n", encoding="utf-8")
    held.replace(path)


def keep_reach(state: dict, **named: str) -> None:
    """A session's reach, gaining what it named and the instant it was kept."""
    state["reach"] = {**state["reach"], **named, "at": instant()}


def newest_reach(siegard_dir: Path) -> dict:
    """The reach kept last by any session of the project, empty where none was kept."""
    found: tuple[str, dict] | None = None
    for path in sorted((siegard_dir / SESSION_DIR).glob("*.json")):
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        reach = reach_read(raw.get("reach") if isinstance(raw, dict) else None)
        if (reach["ask"] or reach["initiative"]) and reach["at"] \
                and (found is None or reach["at"] > found[0]):
            found = (reach["at"], reach)
    return found[1] if found else reach_read(None)


def session_reach(siegard_dir: Path, state: dict) -> dict:
    """The reach a session continues over: its own, or, «where the session recorded neither, the
    reach of the session whose reach was recorded last, read as the session's own»
    (SPEC-011 R18)."""
    own = state["reach"]
    return own if own["ask"] or own["initiative"] else newest_reach(siegard_dir)


def session_line(siegard_dir: Path, session: str | None, held: dict, fields: dict) -> str:
    """The first line of `--read`: «`grant.py --read` prints as its first line the session it runs
    in and that session's state — whose turn it is, its pause, its reach — so that a reader of its
    first lines knows where that session stands» (SPEC-011 R16)."""
    if not session:
        return "this session: none named by the harness; every session of the project holds the grant"
    state = read_session(siegard_dir, session, held)
    reach = reach_of(fields, held, session_reach(siegard_dir, state))
    return (f"this session: {session}; turn: {'the person' if state['person_turn'] else 'continuation'}; "
            f"paused: {state['paused'] or 'no'}; reach: {reach or 'none'}")


def elsewhere(home: Path) -> list[str]:
    """The refusal where the arming runs in another project than the one named: an arming from
    elsewhere arms a project that session never touches — «in another project than the root it
    names» (SPEC-011 R1). Where the harness names no session, or the directory is no repository,
    nothing is refused."""
    if not session_now():
        return []
    here = goal.command(["git", "-C", str(Path.cwd()), "rev-parse", "--show-toplevel"])
    if here[0] != 0 or not here[1].strip():
        return []
    mine = Path(here[1].strip()).resolve()
    if mine == home.resolve():
        return []
    return [f"this arming is working in {mine}, and the root named is {home}: a grant is armed "
            f"from a session working in the project it names — open one there, or name this "
            f"session's own project"]


def pending_at_arming(fields: dict) -> list[str]:
    """The paths `git status` lists pending as the grant arms, outside the telemetry root, which
    the measure commits whole: the completion state leaves them to the person."""
    status = goal.git(fields["home"], "status", "--porcelain", "--untracked-files=all")
    telemetry = goal.relative(fields, fields["telemetry_root"]).rstrip("/") + "/"
    return [line[3:] for line in status.splitlines()
            if line.strip() and not line[3:].startswith(telemetry)]


def ended_contract(path: Path) -> str | None:
    """The contract of a record at the grant's place that this version does not read, or None
    where there is none or it is this version's."""
    record = goal.read_armed(path) if path.exists() else None
    if record is None or record.get("contract") == CONTRACT:
        return None
    return str(record.get("contract") or "an unreadable record")


def end_other_contract(path: Path) -> str | None:
    """Ends a record of another contract at the grant's place, in the ended log, as `contract`:
    «A record of another contract than `grant-armed/3` is no grant» (SPEC-011 R2)."""
    other = ended_contract(path)
    if other is None:
        return None
    end_grant(path, goal.read_armed(path) or {}, "contract",
              f"a {other} record, which this version does not read; /siegard-grant arms again")
    return other


def record_criterion(fields: dict, criterion: str) -> dict:
    """The criterion, written whole to `criterion-<stamp>.md` under the telemetry root and named by
    its digest: «one sentence of the person's own, holding no line break, recorded verbatim under
    its digest» (SPEC-011 R2)."""
    text = criterion.strip() + "\n"
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    root = fields["telemetry_root"]
    root.mkdir(parents=True, exist_ok=True)
    path = root / f"criterion-{stamp}.md"
    number = 2
    while path.exists():
        path = root / f"criterion-{stamp}-{number}.md"
        number += 1
    path.write_text(text, encoding="utf-8")
    return {"path": goal.relative(fields, path),
            "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]}


def replaced_line(held: dict) -> str:
    """What the arming over a standing grant ended, so that a narrower or wider grant never
    replaces another unread: «An arming over a grant that still stands ends it in that log as
    `replaced`, says what it held» (SPEC-011 R3)"""
    held_doors = ", ".join(held.get("doors") or []) or "none"
    return (f"the grant armed at {held.get('armed_at', 'unknown')} is replaced by this arming — it "
            f"covered {held.get('slug') or 'every live initiative of the project'}, doors "
            f"{held_doors}, budget {held.get('budget', 0)}, commits "
            f"{'yes' if held.get('commits') else 'no'}, close {'yes' if held.get('close') else 'no'}, "
            f"correct {held.get('correct') or 'none'}, "
            f"criterion {'yes' if held.get('criterion') else 'no'}, "
            f"mark (grant sha256 {mark_of(held) if held else 'unknown'})")


def arm(project_root: Path, slug: str | None, target: str | None, doors: list[str] | None,
        budget: int, commits: bool, close: bool, words: str,
        correct: str | None = None, criterion: str | None = None,
        session: str | None = None) -> tuple[list[str], dict | None]:
    doors = list(ALLOWED) if doors is None else doors
    refused = []
    unknown = [door for door in doors if door not in ALLOWED]
    if unknown:
        refused.append(f"{', '.join(unknown)} is outside `doors`, which names only "
                       f"{', '.join(ALLOWED)}")
    if not doors and not commits and not close:
        refused.append("no clause is named: `doors` is none, and neither `commits` nor `close` "
                       "is named; a criterion alone is no clause")
    if budget and not doors:
        refused.append("a budget of judged doors needs `doors`")
    if correct is not None and correct not in CORRECTABLE:
        refused.append(f"--correct names {correct}; no route corrects it — only "
                       f"{', '.join(CORRECTABLE)}, which the corrective increment answers")
    if correct is not None and not all(door in doors for door in CORRECTIVE_DOORS):
        refused.append(f"`correct` needs {', '.join(CORRECTIVE_DOORS)} in `doors`, the entry "
                       f"points a corrective increment runs through")
    if criterion is not None and (not criterion.strip() or "\n" in criterion.strip()):
        refused.append("the criterion is one sentence of the person's own, on one line")
    if not words.strip():
        refused.append("the invocation names nothing: a grant is armed by the person's own "
                       "arguments — at least one of --doors, --budget, --commits or --close — "
                       "recorded as typed, and an invocation with none arms nothing")
    fields, said = fields_of(project_root, target)
    refused += live_initiative(fields, slug) if slug else []
    refused += elsewhere(fields["home"])
    path = grant_path(fields["home"])
    if refused:
        return refused, None
    other = end_other_contract(path)
    held = read_grant(path) if path.exists() else None
    over = no_longer_stands(fields, held) if held is not None else None
    if other is not None:
        said = "\n".join(line for line in (said, f"ended: a {other} record, which this version "
                                           f"does not read, as `contract`") if line)
    if path.exists():
        held = held or {}
        gone = (f"the grant armed at {held.get('armed_at', 'unknown')} — {over}" if over is not None
                else replaced_line(held))
        said = "\n".join(line for line in (said, f"ended: {gone}") if line)
    words_path, digest = record_words(project_root, words)
    kept = None
    if criterion is not None:
        kept = record_criterion(fields, criterion)
    armed_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    record = {"contract": CONTRACT, "project_root": str(project_root), "slug": slug,
              "target": fields["target"], "doors": doors, "budget": budget, "commits": commits,
              "close": close, "correct": correct, "criterion": kept,
              "words": {"path": goal.relative(fields, words_path), "sha256": digest},
              "version": goal.plugin_version(),
              "since": goal.git(fields["home"], "rev-parse", "HEAD"),
              "armed_at": armed_at,
              "mark": hashlib.sha256(f"{digest} {armed_at}".encode("utf-8")).hexdigest()[:16],
              "untouched": pending_at_arming(fields)}
    held_contract = json.loads((BIN.parent / "schemas" / "grant.json").read_text(encoding="utf-8"))
    broken = sorted(error.message for error in Draft202012Validator(held_contract).iter_errors(record))
    if broken:
        return [f"the record does not satisfy schemas/grant.json: {reason}" for reason in broken], None
    if path.exists():
        end_grant(path, held, "ended" if over is not None else "replaced",
                  over if over is not None else "replaced by a new arming", keep_sessions=True)
    goal.write_armed(path, record)
    arming = session or session_now()
    if arming:
        # «the invocation that arms the grant being that message in the session that armed it»
        state = read_session(path.parent, arming, record)
        state.update({"person_turn": True, "blocks": 0, "last_answer": None, "paused": None})
        write_session(path.parent, state)
    routes = any(door in doors for door in ROUTE_DOORS)
    summary = [f"armed: {path}", f"words: {record['words']['path']} (sha256 {digest})",
               f"mark: (grant sha256 {record['mark']}) — the words with the instant armed",
               f"covers: {slug or 'every live initiative of the project'}",
               f"doors: {', '.join(doors) or 'none'}", f"budget of judged doors for each initiative: {budget}",
               f"commits: {'yes' if commits else 'no'}", f"close: {'yes' if close else 'no'}",
               f"correct: {correct or 'none — every finding is reported, none corrected'}",
               f"criterion: {kept['path'] + ' (sha256 ' + kept['sha256'] + ')' if kept else 'none'}",
               "sessions: every session of the project",
               f"plugin: {record['version']}"] + ([goal.GRANT_ROUTES_LINE] if routes else []) \
        + ([goal.GRANT_COMMITS_LINE] if commits else [])
    return ([said] if said else []) + summary, record


def standing(project_root: Path) -> tuple[dict, dict, Path, str | None]:
    """The armed grant and its project, with the reason it no longer stands where one applies."""
    home = Path(goal.command(["git", "-C", str(project_root), "rev-parse", "--show-toplevel"])[1])
    path = grant_path(home)
    held = read_grant(path) if path.exists() else None
    if held is None:
        raise goal.Refused("no grant is armed in this project")
    fields = goal.resolve(project_root, held["target"])
    return held, fields, path, no_longer_stands(fields, held)


def no_longer_stands(fields: dict, held: dict) -> str | None:
    """Why an armed grant has ended though its record is still in place, or None where it
    stands: «A grant ends when the person clears it and, where it names an initiative, when that
    initiative holds a `closure.md`. A change of the plugin's version ends no grant»
    (SPEC-011 R3)."""
    if held.get("slug") and closed(fields, held["slug"]):
        return f"{held['slug']} holds a closure.md"
    return None


def budget_left(fields: dict, held: dict, slug: str | None) -> int:
    """The judged doors the grant may still take over one initiative: its budget less the lines
    carrying its mark that the initiative's own log gained since it armed. A stop that names no
    initiative the grant covers has no budget to draw on."""
    if slug is None or slug not in covered(fields, held):
        return 0
    path = fields["delivery_root"] / slug / "orchestration.md"
    taken = goal.judged_taken(fields, held["since"], path, mark_of(held)) if path.is_file() else 0
    return max(0, held["budget"] - taken)


def project_stop(fields: dict, held: dict, slug: str | None) -> bool:
    """Whether a judged door's stop is the project's and no initiative's: it names none, or the
    initiative it names holds no plan yet and no closure, so no initiative's budget is one it can
    draw on: «A stop that names no initiative, or an initiative that holds no plan nor closure yet, is the
    project's» (SPEC-011 R5)."""
    if slug is None:
        return True
    work = fields["work_root"] / slug
    return not (work / "plan.json").is_file() and not (work / "closure.md").is_file()


def routing_log(fields: dict) -> Path:
    return fields["delivery_root"] / "orchestration.md"


def routing_budget_left(fields: dict, held: dict) -> int:
    """The judged routes the grant may still take: its budget less the judged `decided:` lines
    carrying its mark that the delivery root's own log holds beyond what it held when the grant
    armed, read on disk, so a line written and not yet committed is counted too: «The routing
    budget is the grant's budget less the judged `decided:` lines carrying its mark that the
    delivery root's own `orchestration.md` holds on disk beyond what it held when the grant armed»
    (SPEC-011 R14)."""
    path = routing_log(fields)
    if not path.is_file():
        return held["budget"]
    at = goal.relative(fields, path)
    before = subprocess.run(["git", "-C", str(fields["home"]), "show", f"{held['since']}:{at}"],
                            capture_output=True, text=True).stdout
    earlier = [line.strip() for line in before.splitlines()]
    taken = 0
    for line in (line.strip() for line in path.read_text(encoding="utf-8").splitlines()):
        found = goal.log_line(line)
        if line in earlier:
            earlier.remove(line)
        elif goal.TAKEN_JUDGED.match(found) and f"{goal.GRANT_MARK}{mark_of(held)})" in found:
            taken += 1
    return max(0, held["budget"] - taken)


def is_routing(record: dict) -> bool:
    """Whether a handoff record is a routing record `handoff.py --prepare --route` wrote, as the
    script that writes it tells one apart."""
    import handoff
    return handoff.is_routing(record)


def skill_of(door: dict) -> str | None:
    entry = door.get("entry")
    return entry.lstrip("/") if isinstance(entry, str) else None


def door_label(skill: str | None, door: dict, decision: dict, mode: str | None) -> str:
    """What a `decided:` line names a door by: its entry point, the task its invocation names, and
    its mode where it is not an ordinary delivery — «A door's once-ness is held per door, task and
    mode» (SPEC-011 R20)."""
    import handoff
    invocation = str(door.get("invocation") or decision.get("invocation") or "")
    task = decision.get("subject") or next(iter(handoff.INVOCATION_TASK.findall(invocation)), None)
    label = f"/{skill}" + (f" {str(task).removesuffix('.md')}" if task else "")
    return label + (f" ({mode})" if mode and mode not in ("deliver", "step", "stop", "end") else "")


def decide_one(number: int, decision: dict, held: dict, fields: dict,
               slug: str | None = None, routing: bool = False,
               mode: str | None = None) -> list[str]:
    head = f"decision {number}:"
    if routing and not any(door in held["doors"] for door in ROUTE_DOORS):
        return [f"{head} stop: the grant routes no request: its doors hold neither /analyse nor "
                f"/plan-work, so the route is the person's to name or to accept"]
    if decision.get("settles"):
        return [f"{head} stop: the choice is the person's, and the record says what would settle "
                f"it"]
    offered = ([decision["recommended"]] if decision.get("recommended") else []) \
        + list(decision.get("others") or [])
    if routing:
        chosen = decision.get("recommended")
        if chosen and skill_of(chosen) not in ROUTE_DOORS:
            return [f"{head} stop: the recommended route, "
                    f"{skill_of(chosen) or 'with no entry point'}, is the person's: a grant's "
                    f"route takes only {' or '.join('/' + door for door in ROUTE_DOORS)}"]
        offered = [door for door in offered if skill_of(door) in ROUTE_DOORS]
    excluded = [door for door in offered if (door.get("check") or {}).get("answer") == "refuses"]
    remaining = [door for door in offered if door not in excluded]
    if not remaining:
        return [f"{head} stop: every door the handoff hands is excluded"]
    if len(remaining) == 1:
        door = remaining[0]
        skill = skill_of(door)
        answer = (door.get("check") or {}).get("answer")
        if skill not in held["doors"]:
            return [f"{head} stop: the one door left, {skill or 'with no entry point'}, is not in "
                    f"the grant's doors"]
        if answer != "accepts":
            return [f"{head} stop: the one door left was not checked by `door.py --check`"]
        label = door_label(skill, door, decision, mode)
        if not excluded:
            return [f"{head} take: {door['reply_word']} /{skill}",
                    f"  decided: {label} — precondition unmet — the handoff hands no other door "
                    f"and its own check accepted (grant sha256 {mark_of(held)})"]
        facts = "; ".join(f"{item}" for item in
                          (fact for gone in excluded for fact in
                           (gone.get("check") or {}).get("refused", [])))[:300]
        return [f"{head} take: {door['reply_word']} /{skill}",
                f"  decided: {label} — precondition unmet — the other door was refused by its "
                f"own check: {facts or 'every other door is excluded'} "
                f"(grant sha256 {mark_of(held)})"]
    recommended = decision.get("recommended")
    if recommended is None or skill_of(recommended) not in held["doors"]:
        return [f"{head} stop: no recommended door is in the grant's doors"]
    if (recommended.get("check") or {}).get("answer") != "accepts":
        return [f"{head} stop: the recommended door was not accepted by `door.py --check`"]
    project_level = not routing and project_stop(fields, held, slug)
    if not routing and not project_level and (slug is None or slug not in covered(fields, held)):
        return [f"{head} stop: {slug} is no initiative the grant covers — no budget is drawn on, "
                f"none is spent"]
    left = routing_budget_left(fields, held) if routing or project_level \
        else budget_left(fields, held, slug)
    if left <= 0:
        return [f"{head} stop: the grant's budget of judged "
                + ("routes and project stops is spent" if routing or project_level else
                   f"doors for {slug} is spent")]
    lines = [f"{head} judge: spawn the door decider over these doors, budget left {left}; end the "
             f"deciding fact of the `decided:` line with `(grant sha256 {mark_of(held)})`"
             + ("; write the line in the delivery root's own `orchestration.md`, the project's log"
                if project_level else "")]
    for door in remaining:
        entry = door.get("entry") or "no entry point"
        what = door.get("what_it_does") or door.get("door") or ""
        inferred = (door.get("check") or {}).get("inferred_slug")
        lines.append(f"  door {door['reply_word']}: {entry} — {what}"
                     + (f" (its check ran over {inferred}, which the record did not name)"
                        if inferred else ""))
    said = criterion_text(fields, held)
    if said:
        lines.append(f"  criterion: {said}")
    return lines


def criterion_text(fields: dict, held: dict) -> str | None:
    """The grant's criterion, read from the file it was recorded to, or None: «`judge` is answered
    by the door decider, reading the grant's `criterion` and no other clause of it» (SPEC-011 R5)."""
    kept = held.get("criterion")
    if not isinstance(kept, dict) or not kept.get("path"):
        return None
    try:
        text = (fields["home"] / kept["path"]).read_text(encoding="utf-8")
    except OSError:
        return None
    if hashlib.sha256(text.encode("utf-8")).hexdigest()[:16] != kept.get("sha256"):
        return None
    return " ".join(text.split())


CARRY = ("carry: each decision line below is carried out by its kind — a take is taken, its door "
         "invoked and the `decided` line under it written in the run's orchestration log, or for a "
         "route in the delivery root's own orchestration.md, the route invoked over the record's "
         "slug with the recorded request's file as its material, never a paraphrase; a judge "
         "goes to `siegard:door-decider` over the doors it prints and the criterion line, and "
         "nothing else; a step is run as its command line says; a stop is handed to the person; "
         "a note is carried as it says, and the handoff rendered again")


def new_initiative(fields: dict, decision: dict) -> str | None:
    """The initiative with no plan a decision's `/plan-work` invocation names, or None: «A grant
    never takes `/plan-work` over an initiative that holds no plan outside a routing record»
    (SPEC-011 R4)."""
    import handoff
    invocation = str(decision.get("invocation") or "")
    opening = handoff.INVOCATION_ENTRY.match(invocation)
    if not opening or opening.group(1) != "plan-work":
        return None
    for named in handoff.INVOCATION_SLUG.findall(invocation):
        slug = named.strip("`'\".,;:)(")
        if not slug or slug.startswith("<"):
            continue
        if not (fields["work_root"] / slug / "plan.json").is_file():
            return slug
    return None


def reconcile_taken(fields: dict, held: dict, slug: str | None) -> bool:
    """Whether the initiative's log, as committed since the grant armed, holds the scope's end
    `/reconcile` this grant took: «A scope's end whose `/reconcile` this grant already took in the
    initiative is answered `stop`» (SPEC-011 R4), so the report's render never takes it again; a
    `/reconcile` taken mid-run is not that one."""
    if not slug:
        return False
    path = fields["delivery_root"] / slug / "orchestration.md"
    if not path.is_file():
        return False
    at = goal.relative(fields, path)
    now = subprocess.run(["git", "-C", str(fields["home"]), "show", f"HEAD:{at}"],
                         capture_output=True, text=True).stdout
    before = subprocess.run(["git", "-C", str(fields["home"]), "show", f"{held['since']}:{at}"],
                            capture_output=True, text=True).stdout
    earlier = [line.strip() for line in before.splitlines()]
    for line in (line.strip() for line in now.splitlines()):
        if line in earlier:
            earlier.remove(line)
        elif goal.log_line(line).startswith("decided: /reconcile") and "at the scope's end" in line \
                and f"{goal.GRANT_MARK}{mark_of(held)})" in line:
            return True
    return False


def uncovered(held: dict, named: list[str | None], decision: dict) -> str | None:
    """The initiative outside a grant naming one that a decision is over, or None where the grant
    covers it: «A decision over an initiative the grant does not cover is `stop`» (SPEC-011 R4) —
    the caller's `--slug`, the record's initiative, the `--slug` of the decision's invocation, or
    the initiative a door's check ran over, any one outside; a record naming none is outside too.
    A `/reconcile` door's slug names a reconciliation, never an initiative, and is not read."""
    import handoff
    if not held.get("slug"):
        return None
    named = [name for name in named if name]
    if not named:
        return "an initiative the record does not name"
    invocation = str(decision.get("invocation") or "")
    if not invocation.lstrip().startswith(("/reconcile", "/siegard:reconcile")):
        named += handoff.INVOCATION_SLUG.findall(invocation)
    for door in ([decision.get("recommended")] if decision.get("recommended") else []) \
            + list(decision.get("others") or []):
        inferred = (door.get("check") or {}).get("inferred_slug") if isinstance(door, dict) else None
        if isinstance(inferred, str) and skill_of(door) != "reconcile":
            named.append(inferred)
    return next((name for name in named if name != held["slug"]), None)


def decide(project_root: Path, record: dict, slug: str | None = None,
           session: str | None = None) -> tuple[list[str], int]:
    held, fields, path, ended = standing(project_root)
    if ended:
        end_grant(path, held, "ended", ended)
        return [f"stop: the grant ended — {ended}"], REFUSED
    decisions = record.get("decisions") or []
    lines = [f"grant: {held.get('slug') or 'every live initiative'} (sha256 {mark_of(held)})",
             CARRY]
    session = session or session_now()
    person_turn = bool(session) and read_session(path.parent, session, held)["person_turn"]
    if person_turn and decisions:
        lines += [f"decision {number}: stop: the turn the person's message opened invoked no door"
                  for number in range(1, len(decisions) + 1)]
        return lines, 0
    step = record.get("step")
    if isinstance(step, dict) and step.get("command"):
        lines.append(f"step: {step['command']}")
        if step.get("why"):
            lines.append(f"  why: {step['why']}")
        return lines, 0
    if record.get("kind") in ("stop", "end") and not decisions:
        lines.append(f"stop: {record.get('stop') or 'nothing is left to take'}")
        return lines, 0
    routing = is_routing(record)
    import handoff
    initiative = None if routing else handoff.record_initiative(project_root,
                                                                record.get("state_from"))
    scope_end = handoff.is_scope_end(record)
    for number, decision in enumerate(decisions, 1):
        outside = None if routing else uncovered(held, [slug, initiative], decision)
        if outside is not None:
            lines.append(f"decision {number}: stop: the grant covers {held['slug']}, not "
                         f"{outside}")
            continue
        opened = new_initiative(fields, decision)
        if opened is not None and not routing:
            lines.append(f"decision {number}: stop: /plan-work over {opened}, an initiative with no "
                         f"plan, opens a route, which the person names or a grant whose doors "
                         f"hold /analyse or /plan-work answers through a routing record")
            continue
        if scope_end and any(skill_of(door) == "reconcile" for door in
                             ([decision.get("recommended")] if decision.get("recommended") else [])
                             + list(decision.get("others") or []) if isinstance(door, dict)) \
                and reconcile_taken(fields, held, held.get("slug") or slug or initiative):
            lines.append(f"decision {number}: stop: /reconcile was already taken at this "
                         f"initiative's scope's end under this grant")
            continue
        if scope_end and any(skill_of(door) == "plan-work" for door in
                             ([decision.get("recommended")] if decision.get("recommended") else [])
                             + list(decision.get("others") or []) if isinstance(door, dict)) \
                and not close_readiness(project_root, held.get("slug") or slug or initiative)[1]:
            lines.append(f"decision {number}: stop: the closing is not one this grant's close gate "
                         f"accepts as the tree stands")
            continue
        mode = record.get("mode")
        subject = None if routing or not any(
            skill_of(door) == "plan-work" for door in
            ([decision.get("recommended")] if decision.get("recommended") else [])
            + list(decision.get("others") or []) if isinstance(door, dict)) \
            else outside_task_subject(fields, held.get("slug") or slug or initiative)
        if subject:
            decision, mode = {**decision, "subject": subject}, "outside-task"
        answered = decide_one(number, decision, held, fields, None if routing else
                              held.get("slug") or slug or initiative, routing, mode)
        if scope_end:
            answered = [line.replace(" — precondition unmet — ", " — precondition unmet — at the "
                                     "scope's end, ", 1)
                        if line.strip().startswith(("decided: /reconcile", "decided: /plan-work"))
                        else line for line in answered]
        lines += answered
    if record.get("report"):
        lines.append(f"report: {record['report']}")
    return lines, 0


def commit_gate(project_root: Path, files: list[str]) -> tuple[list[str], bool]:
    held, fields, path, ended = standing(project_root)
    if ended:
        end_grant(path, held, "ended", ended)
        return [f"refused: the grant ended — {ended}"], False
    found: list[str] = []
    if not held["commits"] and not (held.get("doors") and files
                                    and all(orchestration_path(fields, raw) for raw in files)):
        found.append("refused: the grant holds no `commits` clause, and the paths are not only "
                     "an initiative's orchestration.md, the telemetry root and captured runs that "
                     "ended `passed`")
    if not files:
        found.append("refused: no path is named; a commit is held to the paths it names")
    home = fields["home"].resolve()
    standards = {goal.relative(fields, item) for item in fields["standards"]}
    for raw in files:
        spelled = (home / raw).resolve()
        if not spelled.is_relative_to(home):
            found.append(f"refused: {raw} is outside the project")
            continue
        name = spelled.relative_to(home).as_posix()
        base = spelled.name
        if name == "siegard.json" or name in standards:
            found.append(f"refused: {name} is the person's own file: the project file or a "
                         f"standard it declares")
        elif base == "CLAUDE.md":
            found.append(f"refused: {name} is CLAUDE.md, which only the person changes")
        elif (CREDENTIALS.search(name[:-len(base)])
              if EXAMPLE_ENV.match(base) or base in SCANNER_CONFIG or scanner_capture(fields, spelled)
              else CREDENTIALS.search(base) or CREDENTIALS.search(name)):
            found.append(f"refused: {name} names a file that holds credentials")
        elif base == "closure.md" and not held["close"]:
            found.append(f"refused: {name} closes the initiative, and the grant holds no `close` "
                         f"clause")
    if not found:
        found = [f"checked: the grant authorizes this commit for "
                 f"{held.get('slug') or 'every live initiative'}"
                 + ("" if held["commits"] else " — the steps between route skills, under its doors"),
                 f"checked: {len(files)} path(s), none outside the project, a standard, "
                 f"CLAUDE.md, a credential or a closure without `close`"]
    return found, not any(line.startswith("refused:") for line in found)


def scanner_capture(fields: dict, spelled: Path) -> bool:
    """Whether a path is the captured output of a step of a run that ended `passed` and whose
    command is a secret scanner's — `secretlint` or `gitleaks` as the executable, no `--exit-code`
    argument that would let it pass over a finding: «An `.env` example, sample or template file
    holds none» (SPEC-011 R7) reads the same way — a file the scanner wrote about credentials holds
    none. The folder part of the path is still held to the credential names."""
    import deliver
    import door
    delivery = fields["delivery_root"].resolve()
    if not spelled.is_relative_to(delivery):
        return False
    parts = spelled.relative_to(delivery).parts
    if len(parts) != 4 or parts[1] != door.RUN_DIR:
        return False
    captured, _ = deliver.read_run(delivery / parts[0] / door.RUN_DIR / parts[2] / "run.json",
                                   f"{door.RUN_DIR}/{parts[2]}")
    if captured is None or captured.get("outcome") != "passed":
        return False
    for step in captured.get("steps") or []:
        try:
            argv = shlex.split(str(step.get("command") or ""))
        except ValueError:
            continue
        if step.get("output") == parts[3] and step.get("outcome") == "passed" and argv \
                and Path(argv[0]).name in SCANNERS \
                and not any(arg.startswith("--exit-code") for arg in argv[1:]):
            return True
    return False


def orchestration_path(fields: dict, raw: str) -> bool:
    """Whether a path is one the steps between route skills commit: an initiative's
    `orchestration.md`, a path under the telemetry root, or a captured run of an initiative that
    ended `passed`."""
    import door
    home = fields["home"].resolve()
    spelled = (home / raw).resolve()
    delivery = fields["delivery_root"].resolve()
    telemetry = fields["telemetry_root"].resolve()
    if spelled.is_relative_to(telemetry):
        return True
    if not spelled.is_relative_to(delivery):
        return False
    parts = spelled.relative_to(delivery).parts
    if len(parts) == 2 and parts[1] == "orchestration.md":
        return True
    if parts == ("orchestration.md",):
        return True
    return len(parts) >= 3 and parts[1] == door.RUN_DIR and door.passed_run(spelled, delivery / parts[0])


def close_readiness(project_root: Path, slug: str | None) -> tuple[list[str], bool, str | None]:
    """`close_gate`'s answer read and never acted on — no grant is ended here: the lines, whether
    the closing is accepted, and, where it is refused for the grant's scope rather than the
    initiative's state, why: «A scope's end checks the closing as `bin/grant.py --close` answers it,
    read-only» (SPEC-011 R10)."""
    held, fields, path, ended = standing(project_root)
    slug = slug or held.get("slug")
    if slug is not None and (fields["work_root"] / slug / "closure.md").is_file():
        return [f"refused: {slug} holds a closure.md"], False, None
    if ended:
        return [f"refused: the grant ended — {ended}"], False, f"the grant ended — {ended}"
    if not held["close"]:
        return ["refused: the grant holds no `close` clause"], False, "the grant holds no `close` clause"
    if slug is None:
        return ["refused: the grant names no initiative, so --close takes --slug <slug>"], False, \
            "no initiative named"
    if slug not in covered(fields, held):
        return [f"refused: {slug} is no live initiative the grant covers"], False, \
            f"{slug} is no live initiative the grant covers"
    try:
        found, _ = goal.checks(fields, slug, goal.window_since(fields, slug, held["since"]), [],
                               list(held.get("untouched") or []))
    except goal.Refused as refusal:
        return [f"refused: the initiative's state could not be read: {refusal}"], False, None
    lines = []
    for name in CLOSED_AFTER:
        ok, out = found.get(name, (False, "no answer"))
        if ok:
            lines.append(f"checked: {name} — {out.splitlines()[0] if out else 'passes'}")
        else:
            lines.append(f"refused: {name}")
            lines += [f"  {line}" for line in out.splitlines()]
    return lines, not any(line.startswith("refused:") for line in lines), None


def close_gate(project_root: Path, slug: str | None) -> tuple[list[str], bool]:
    held, fields, path, ended = standing(project_root)
    if ended:
        end_grant(path, held, "ended", ended)
        return [f"refused: the grant ended — {ended}"], False
    lines, ok, _ = close_readiness(project_root, slug)
    return lines, ok

def newest_record(project_root: Path, skill: str, after: str) -> str:
    """The newest record `handoff.py --render` kept for a skill's report, in the git directory,
    written after the commit named: a run asks over the report of the step it just invoked, never
    over one an earlier stop left."""
    home = Path(goal.command(["git", "-C", str(project_root), "rev-parse", "--show-toplevel"])[1])
    code, out = goal.command(["git", "-C", str(home), "show", "-s", "--format=%ct", after])
    if code != 0 or not out.strip().isdigit():
        raise goal.Refused(f"--after names no commit: {out.strip()}")
    base = goal.armed_path(home).parent / "handoff"
    found = sorted(path for path in base.glob(f"*-{skill}.json")
                   if path.stat().st_mtime > int(out.strip())) if base.is_dir() else []
    if not found:
        raise goal.Refused(f"no record of a {skill} report was kept under {base} after {after}")
    return str(found[-1])


CHECKS_FILE = "grant-checks.jsonl"
GATE_VARIABLE = "SIEGARD_GRANT_STOP"
GATE_MEASURE, GATE_ENFORCE = "measure", "enforce"
GRANT_HEAD = re.compile(r"^grant: .*\(sha256 ([0-9a-f]{16})\)\s*$")
ANSWER = re.compile(r"^decision (\d+): (take|judge): (.+)$")
JUDGED_DOOR = re.compile(r"^door (\S+): (\S+)")
DECIDED = re.compile(r"^decided: .+$")


def obligations_from(text: str) -> list[dict]:
    """What a grant's answer binds a session to, read from the lines `handoff.py --render` or
    `grant.py --decide` printed: one obligation per `take:` or `judge:` decision, each with the
    grant's mark. A `stop:` or `note:` line binds nothing."""
    lines = [line.strip() for line in text.splitlines()]
    mark, found = None, []
    for at, line in enumerate(lines):
        head = GRANT_HEAD.match(line)
        if head:
            mark = head.group(1)
            continue
        answer = ANSWER.match(line)
        if not answer:
            continue
        number, kind, rest = int(answer.group(1)), answer.group(2), answer.group(3)
        if kind == "take":
            entry = rest.split()[-1].lstrip("/")
            decided = next((x for x in lines[at + 1:at + 2] if DECIDED.match(x)), None)
            found.append({"decision": number, "kind": "take", "entry": entry, "line": line,
                          "decided": decided})
        else:
            doors = []
            for following in lines[at + 1:]:
                door = JUDGED_DOOR.match(following)
                if not door:
                    break
                doors.append({"reply_word": door.group(1), "entry": door.group(2)})
            found.append({"decision": number, "kind": "judge", "doors": doors, "line": line})
    for obligation in found:
        obligation["mark"] = mark
    return found


def live_grant(siegard_dir: Path) -> dict | None:
    """The grant armed beside the goal record, under whatever version it was armed: «A change of
    the plugin's version ends no grant» (SPEC-011 R3). None where none is armed. Nothing is
    written: ending a grant is `--decide`'s, at the render."""
    path = siegard_dir / ARMED_FILE
    return read_grant(path) if path.is_file() else None


def gate_mode(environment: dict) -> str:
    """The mode a grant's stop is answered under: `measure` where `SIEGARD_GRANT_STOP` says so,
    `enforce` for every other value and for none."""
    return GATE_MEASURE if (environment.get(GATE_VARIABLE) or "").strip().lower() == GATE_MEASURE \
        else GATE_ENFORCE


def gate_log(siegard_dir: Path, session: str, event: str, mode: str, **more) -> None:
    """One line of `grant-checks.jsonl`: «Each recording and carrying out is one line of
    `grant-checks.jsonl` beside the grant, carrying the `mode` it was answered under.»
    (SPEC-011 R12) Continuation's answers are lines of the same log."""
    entry = {"at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
             "session_id": session, "event": event, "mode": mode, **more}
    with (siegard_dir / CHECKS_FILE).open("a", encoding="utf-8") as log:
        log.write(json.dumps(entry) + "\n")


def answered_by(command: str) -> bool:
    """Whether a shell command is one that prints a grant's answer."""
    return ("handoff.py" in command and "--render" in command) or \
        ("grant.py" in command and "--decide" in command)


def after_tool(siegard_dir: Path, session: str, tool: str, given: dict, output: str,
               mode: str = GATE_ENFORCE) -> None:
    """What one tool call does to the session's obligations under a live grant: a command that
    printed a grant's answer replaces them with what it printed; a `Skill` invocation of a door a
    `take:` named, or an `Agent` spawn of the door decider over a `judge:`, carries that
    obligation out. The obligations live in the session's turn record."""
    state = turn.read(siegard_dir, session)
    if tool == "Bash" and answered_by(str(given.get("command") or "")):
        state["obligations"], state["blocked"] = obligations_from(output), []
        turn.write(siegard_dir, state)
        if state["obligations"]:
            gate_log(siegard_dir, session, "recorded", mode,
                     lines=[o["line"] for o in state["obligations"]])
        return
    if tool == "Skill":
        name = turn.skill_of(given)
        done = [o for o in state["obligations"] if o["kind"] == "take" and o["entry"] == name]
    elif tool in ("Agent", "Task"):
        named = str(given.get("subagent_type") or "")
        done = [o for o in state["obligations"] if o["kind"] == "judge"
                and named.split(":")[-1] == "door-decider"]
    else:
        return
    if done:
        state["obligations"] = [o for o in state["obligations"] if o not in done]
        turn.write(siegard_dir, state)
        gate_log(siegard_dir, session, "fulfilled", mode, lines=[o["line"] for o in done])


def obligation_reason(obligation: dict) -> str:
    if obligation["kind"] == "take":
        return (f"`{obligation['line']}` — invoke `/siegard:{obligation['entry']}` as the "
                f"handoff's line ready to paste names it, and write the line the render printed "
                f"under it, `{obligation.get('decided') or 'decided: …'}`, in the run's "
                f"orchestration log.")
    doors = ", ".join(f"{d['reply_word']} ({d['entry']})" for d in obligation["doors"]) \
        or "the doors it printed"
    return (f"`{obligation['line']}` — spawn `siegard:door-decider` over {doors}, handing it the "
            f"doors, the record's report and the grant's criterion line, and nothing else; take the door it "
            f"returns, its `decided:` line ending `(grant sha256 {obligation.get('mark')})`; a "
            f"`reserved` or `none` return is the stop it was.")


TOKEN = re.compile(r"[\w./-]+")
ASKED = re.compile(r"ask\.py\b.*--record")
SLUG_TOKEN = r"[a-z0-9]+(?:-[a-z0-9]+)*(?![\w-]|\.\w)"
RENDERED_SLUG = re.compile(rf"--slug[ \t]+({SLUG_TOKEN})")
SKILL_SLUG = re.compile(rf"(?:--slug|\bslug)[ \t]+({SLUG_TOKEN})")
SLUG_HEAD = re.compile(SLUG_TOKEN)


def reach_of(fields: dict, held: dict, reach: dict) -> str | None:
    """The initiative a grant naming none continues over, read from the reach a session continues
    over (`session_reach`): the one whose slug, or an `epic/` or `task/` reach of it, appears as a
    whole token in the reach's ask; else the one its route skill invocation or render named; else
    the one live initiative where the project holds exactly one, and «where the project holds
    several and none of these names one, the first in slug order» (SPEC-011 R18); None where the
    project holds none."""
    if held.get("slug"):
        return held["slug"]
    live = covered(fields, held)
    asked = reach.get("ask")
    if asked:
        try:
            text = (fields["home"] / asked).read_text(encoding="utf-8")
        except OSError:
            text = ""
        tokens = set(TOKEN.findall(text))
        matched = []
        for slug in live:
            plan_text = ""
            plan_file = fields["work_root"] / slug / "plan.json"
            if plan_file.is_file():
                plan_text = plan_file.read_text(encoding="utf-8")
            reached = [t for t in tokens if t.startswith(("epic/", "task/")) and f'"{t}"' in plan_text]
            if slug in tokens or reached:
                matched.append(slug)
        if matched:
            return matched[0]
    rendered = SLUG_HEAD.match(reach.get("initiative") or "")
    rendered = rendered.group(0) if rendered else None
    if rendered in live or (rendered and not (fields["work_root"] / rendered / "closure.md").is_file()):
        return rendered
    return live[0] if live else None


def note_prompt(siegard_dir: Path, session: str) -> None:
    """The person's message in a session: «A message the person types in a session, recorded by
    the plugin's `UserPromptSubmit` hook, opens that session's turn as the person's and ends that
    session's pause» (SPEC-011 R16). No other session's state is read or written."""
    held = live_grant(siegard_dir)
    if held is None or not session:
        return
    state = read_session(siegard_dir, session, held)
    state.update({"paused": None, "blocks": 0, "last_answer": None, "person_turn": True})
    write_session(siegard_dir, state)


def note_tool(siegard_dir: Path, session: str, tool: str, given: dict, output: str) -> None:
    """What a tool call of a session leaves in that session's state: the newest ask that session
    recorded and the initiative of the newest route skill invocation or render, which R18 reads,
    each with the instant it was kept; and a door's entry point invoked, which makes the turn one
    continuation answers."""
    held = live_grant(siegard_dir)
    if held is None or not session:
        return
    state = read_session(siegard_dir, session, held)
    changed = False
    if tool == "Bash":
        command = str(given.get("command") or "")
        if ASKED.search(command):
            found = next((ASK_LINE.match(line) for line in output.splitlines()
                          if ASK_LINE.match(line)), None)
            if found:
                try:
                    fields = goal.resolve(Path(held["project_root"]), held["target"])
                    keep_reach(state, ask=goal.relative(fields, Path(found.group(1))))
                    changed = True
                except goal.Refused:
                    pass
        if "handoff.py" in command and "--render" in command:
            named = RENDERED_SLUG.search(command)
            if named:
                keep_reach(state, initiative=named.group(1))
                changed = True
    elif tool == "Skill" and turn.skill_of(given) in ALLOWED:
        named = SKILL_SLUG.search(str(given.get("args") or "")) \
            if turn.skill_of(given) != "reconcile" else None
        if named:
            keep_reach(state, initiative=named.group(1))
            changed = True
        if state["person_turn"]:
            state["person_turn"] = False
            changed = True
    if changed:
        write_session(siegard_dir, state)


ANSWER_KIND = re.compile(r"^(?:decision \d+: )?(take|judge|stop|step):")


def answer_kind(lines: list[str]) -> str:
    """The first answer `decide` printed: `take`, `judge`, `step` or `stop`."""
    for line in lines:
        found = ANSWER_KIND.match(line)
        if found:
            return found.group(1)
    return "stop"


def kept_render(siegard_dir: Path, since: float | None) -> dict | None:
    """The newest record `handoff.py --render` kept in this turn — written after the turn's last
    rendering skill was invoked — or None: «it reads the newest render the session kept since its
    last stop, or else runs `bin/deliver.py --next`» (SPEC-011 R10)."""
    if since is None:
        return None
    kept = siegard_dir / "handoff"
    try:
        found = sorted((p for p in kept.glob("*.json") if p.stat().st_mtime >= since),
                       key=lambda p: p.stat().st_mtime)
        return json.loads(found[-1].read_text(encoding="utf-8")) if found else None
    except (OSError, ValueError):
        return None


def checks_since(siegard_dir: Path, since_commit: str, home: Path) -> list[dict]:
    """The lines of `grant-checks.jsonl` at or after the instant of the commit that opens a run's
    window, in the order they were written. A line that cannot be read is left out."""
    path = siegard_dir / CHECKS_FILE
    if not path.is_file():
        return []
    opened = subprocess.run(["git", "-C", str(home), "show", "-s", "--format=%cI", since_commit],
                            capture_output=True, text=True).stdout.strip()
    try:
        floor = datetime.fromisoformat(opened).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        floor = ""
    found = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        try:
            entry = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if isinstance(entry, dict) and str(entry.get("at") or "") >= floor:
            found.append(entry)
    return found


def carried_out_entries(siegard_dir: Path, since_commit: str, home: Path) -> dict[str, int]:
    """How many times each door's entry point was invoked since the run's window opened: the
    `fulfilled` lines of `grant-checks.jsonl` at or after the instant of the commit that opens it,
    each naming the door its `take:` line ends on. A line that cannot be read counts for nothing."""
    found: dict[str, int] = {}
    for entry in checks_since(siegard_dir, since_commit, home):
        if entry.get("event") != "fulfilled":
            continue
        for line in entry.get("lines") or []:
            answer = ANSWER.match(str(line).strip())
            if answer and answer.group(2) == "take":
                door = answer.group(3).split()[-1].lstrip("/")
                found[door] = found.get(door, 0) + 1
    return found


def outside_task_subject(fields: dict, slug: str | None) -> str | None:
    """The task an unanswered `outside-task` stop left, read from disk: «a door's once-ness is held
    per door, task and mode» (SPEC-011 R20). The initiative's newest line that is no door line is
    an `outside-task` stop no route skill's commit answered, and the task is the one the newest
    `wip` commit over the slug names; None where either is missing, so the label stays the
    door's own."""
    if not slug:
        return None
    import deliver
    log = fields["delivery_root"] / slug / "orchestration.md"
    lines = [goal.log_line(line) for line in deliver.log_lines(log)]
    lines = [line for line in lines if not line.startswith(goal.DOOR_VERBS)]
    stopped = goal.STOP_LINE.match(lines[-1]) if lines else None
    if not stopped or stopped.group(1) != "outside-task" or deliver.stop_answered(fields, slug, log):
        return None
    for entry in goal.git(fields["home"], "log", "--format=%h %s", "--grep=: wip ").splitlines():
        found = deliver.WIP.match(entry)
        if found and found.group(2) == slug and found.group(3).startswith("task/"):
            return found.group(3)
    return None


def taken_in_run(fields: dict, held: dict, initiative: str, label: str,
                 siegard_dir: Path | None = None) -> bool:
    """Whether the run's log already holds a `decided:` line this grant took over the same door,
    task and mode: «The same door over the same task in the same mode is taken once in a run»
    (SPEC-011 R10). The run opens at its newest `run:` line, not at the grant's arming, so a
    door taken in an earlier run is taken again in a later one. A derived take counts once its
    door's entry point was invoked in the run: the first lines of a door, in order, are as many
    as its entry point was invoked, and a line beyond them is a take left uncarried, which the
    stop it leaves answers again. A judged line counts as written: the door it names is taken
    after the decider's spawn, which no line of `grant-checks.jsonl` follows."""
    import deliver
    log = fields["delivery_root"] / initiative / "orchestration.md"
    mark = f"{goal.GRANT_MARK}{mark_of(held)})"
    opened = goal.window_since(fields, initiative, held["since"])
    carried = carried_out_entries(siegard_dir, opened, fields["home"]) if siegard_dir else None
    seen: dict[str, int] = {}
    for line in deliver.added_since(fields, log, opened):
        read = goal.log_line(line)
        if not (read.startswith("decided: ") and mark in read):
            continue
        door = read[len("decided: "):].split(" — ", 1)[0]
        match = goal.DOOR_LINE.match(read)
        derived = match is not None and match.group("criterion") in goal.DERIVED
        entry = door.split()[0].lstrip("/") if door.split() else ""
        if derived and carried is not None:
            seen[entry] = seen.get(entry, 0) + 1
            if seen[entry] > carried.get(entry, 0):
                continue
        if door == label:
            return True
    return False


MET_LINE = re.compile(r"^(?:- )?met: (\S+) — (.+)$")


def met_token(held: dict, reach: dict) -> str:
    """What a `met:` line names: «The `<token>` is the file name of the newest recorded ask without
    its extension — the ask the session's reach holds — or the grant's mark where none was
    recorded» (SPEC-011 R18)."""
    asked = reach.get("ask")
    return Path(asked).stem if asked else mark_of(held)


def words_met(fields: dict, held: dict, reach: dict) -> bool:
    """Whether the delivery root's own log holds, on disk, a `met:` line naming the token: «A stop
    is allowed where that log holds, on disk, a `met:` line naming the token, and a `met:` line
    naming another token allows nothing» (SPEC-011 R18)."""
    path = routing_log(fields)
    if not path.is_file():
        return False
    token = met_token(held, reach)
    for line in path.read_text(encoding="utf-8").splitlines():
        found = MET_LINE.match(line.strip())
        if found and found.group(1) == token:
            return True
    return False


def repeated(siegard_dir: Path, session: str, state: dict, digest: str, mode: str,
             **facts) -> dict | None:
    """A session's answer count over one more answer: a pause, said to the person, where the
    same answer comes «a fourth time running in that session with nothing a check could see
    changed, which pauses that session's continuation until the person's next message in it»
    (SPEC-011 R16); else None, the count kept in the session's state."""
    blocks = state["blocks"]
    if digest == state["last_answer"] and blocks >= goal.PAUSE_AFTER:
        state["paused"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        write_session(siegard_dir, state)
        gate_log(siegard_dir, session, "paused", mode, digest=digest, **facts)
        return {"systemMessage": f"Siegard: continuation paused in this session — the same answer "
                                 f"came {blocks + 1} times running with nothing a check could see "
                                 f"changed; your next message here ends the pause."}
    state.update({"blocks": blocks + 1 if digest == state["last_answer"] else 1,
                  "last_answer": digest})
    write_session(siegard_dir, state)
    return None


def project_continuation(siegard_dir: Path, session: str, held: dict, state: dict, reach: dict,
                         fields: dict, mode: str) -> dict | None:
    """The answer to a stop of a grant naming no initiative over a project holding no live one:
    «the stop is not allowed for want of one: the continuation blocks it, its reason naming the
    recorded ask and the command that records the words met» (SPEC-011 R18). Allowed once the
    words are met; paused as any answer is when the same one comes a fourth time running."""
    token = met_token(held, reach)
    if words_met(fields, held, reach):
        state.update({"blocks": 0, "last_answer": None})
        write_session(siegard_dir, state)
        gate_log(siegard_dir, session, "allowed", mode, reason="the recorded words are met",
                 token=token, **{"class": "words-met"})
        return {"systemMessage": f"Siegard: the project holds no live initiative and the "
                                 f"recorded words are met ({token})."}
    asked = reach.get("ask")
    record = shlex.quote(f"met: {token} — <what the words asked and where it stands>")
    root = shlex.quote(str(held["project_root"]))
    reason = ("The grant continues over the project, which holds no live initiative. "
              + (f"Read the person's recorded words, `{asked}`, " if asked else
                 "Read the person's recorded words with `bin/ask.py --read`, ")
              + "and, if they still ask for work, open the route they need under the grant's doors "
                f"({', '.join(held.get('doors') or []) or 'none'}), routed by "
                "`bin/handoff.py --prepare --route` over the recorded ask, and go on. If those "
                "words are met, record it, then stop: "
                f"`python3 -B {shlex.quote(str(BIN / 'deliver.py'))} --log {root} --line {record}`. "
                "Open no initiative the recorded words do not reach.")
    digest = hashlib.sha256(json.dumps(["project", token]).encode("utf-8")).hexdigest()[:16]
    paused = repeated(siegard_dir, session, state, digest, mode, token=token)
    if paused is not None:
        return paused
    gate_log(siegard_dir, session, "continued", mode, digest=digest, token=token, project=True)
    if mode == GATE_MEASURE:
        return None
    return {"decision": "block", "reason": reason}


STOP_CLASS_KEY = "class"


def claimed_elsewhere(siegard_dir: Path, session: str, fields: dict, held: dict,
                      initiative: str, door: str | None, task: str | None) -> str | None:
    """Which session holds a door's claim, or None: «A door continuation answered to another
    session's stop is that session's claim while `grant-checks.jsonl` holds, after the `continued`
    line naming the same initiative, door and task, no later line of that session but an
    `in-flight` one» (SPEC-011 R10). The run's window bounds the lines read, so a new `run:` line
    ends every claim."""
    if not door:
        return None
    opened = goal.window_since(fields, initiative, held["since"])
    holding: dict[str, bool] = {}
    for entry in checks_since(siegard_dir, opened, fields["home"]):
        other = entry.get("session_id")
        if not isinstance(other, str) or not other or other == session:
            continue
        if entry.get("event") == "allowed" and entry.get(STOP_CLASS_KEY) == "in-flight":
            continue
        holding[other] = (entry.get("event") == "continued"
                          and entry.get("initiative") == initiative
                          and entry.get("door") == door and entry.get("task") == task)
    return next((other for other, holds in holding.items() if holds), None)


def stop_class_of(record: dict, taken_twice: bool, claimed: bool = False) -> dict:
    """What an allowed stop is classed as, decided by the code that stops and never read from a
    model's text: «Each `allowed` line carries a `class`» (SPEC-011 R12). `taken-in-run` where the
    door was taken twice; `claimed-elsewhere` where another session holds the door's claim; `end`
    where `--next` answers that nothing is left; `stop-line` where the record is the initiative's
    stop line, carrying `stop_class`, the class it opens with, «Each stop line carries one class, and each class names one stop» (SPEC-008 R21);
    `decision-stop` for every other stop a decision answers."""
    if taken_twice:
        return {STOP_CLASS_KEY: "taken-in-run"}
    if claimed:
        return {STOP_CLASS_KEY: "claimed-elsewhere"}
    if record.get("kind") == "end":
        return {STOP_CLASS_KEY: "end"}
    found = goal.STOP_LINE.match(goal.log_line(str(record.get("stop") or "")))
    if found and found.group(1) in goal.STOP_CLASSES:
        return {STOP_CLASS_KEY: "stop-line", "stop_class": found.group(1)}
    return {STOP_CLASS_KEY: "decision-stop"}


def continuation(siegard_dir: Path, session: str, environment: dict) -> dict | None:
    """What a session's stop is answered with: a block naming the door or the command the next
    step is, or None — the stop allowed — where nothing is left to take, the stop is classed, the
    grant does not hold the door, the door was taken over the same task in the same mode in the
    run, another session holds the door's claim, or the same answer comes a fourth time running in
    that session with nothing a check could see changed, which pauses its continuation;
    where the project holds no live initiative, the stop is blocked until the recorded words are
    met. «A grant holds for every session of the project: continuation answers the stop of each,
    and no session holds the grant apart from another.» (SPEC-011 R16) An allowed stop that says
    something to the person returns `{"systemMessage": ...}`."""
    held = live_grant(siegard_dir)
    if held is None or not session:
        return None
    mode = gate_mode(environment)
    state = read_session(siegard_dir, session, held)
    if state["paused"]:
        return None
    if state["person_turn"]:
        state["person_turn"] = False
        write_session(siegard_dir, state)
        gate_log(siegard_dir, session, "allowed", mode,
                 reason="the turn the person's message opened invoked no door",
                 **{"class": "person-turn"})
        return None
    initiative = None
    try:
        project_root = Path(held["project_root"])
        fields = goal.resolve(project_root, held["target"])
        reach = session_reach(siegard_dir, state)
        initiative = reach_of(fields, held, reach)
        if initiative is None:
            return project_continuation(siegard_dir, session, held, state, reach, fields, mode)
        turned = turn.read(siegard_dir, session)
        import deliver
        record = kept_render(siegard_dir, turned.get("route_at"))
        if record is None or not record.get("decisions"):
            record = deliver.next_record(project_root, initiative, held["target"], reach.get("ask"),
                                         held["since"], list(held.get("untouched") or []),
                                         held.get("correct"))
        lines, _ = decide(project_root, record, initiative, session)
        kind = answer_kind(lines)
    except (goal.Refused, OSError, KeyError, ValueError) as broken:
        gate_log(siegard_dir, session, "allowed", mode, initiative=initiative,
                 reason=f"cannot answer: {broken}", **{"class": "cannot-answer"})
        return None
    decision = (record.get("decisions") or [{}])[0] if record.get("decisions") else {}
    door = decision.get("recommended") or {}
    invocation = decision.get("invocation") or door.get("invocation")
    decided = next((line.strip() for line in lines if line.strip().startswith("decided: ")), "")
    label = decided[len("decided: "):].split(" — ", 1)[0] if decided else door.get("entry")
    import handoff
    task = decision.get("subject") or next(iter(handoff.INVOCATION_TASK.findall(str(invocation or ""))), None)
    record_digest = hashlib.sha256(json.dumps(record, sort_keys=True, default=str)
                                   .encode("utf-8")).hexdigest()[:16]
    facts = {"initiative": initiative, "door": door.get("entry"), "task": task,
             "record_mode": record.get("mode"), "record": record_digest}
    taken_twice, holder = False, None
    if kind == "take" and decided and taken_in_run(fields, held, initiative, label, siegard_dir):
        kind, taken_twice = "stop", True
        lines = [f"stop: {label} was already taken over this task in this mode in the run"]
    if kind in ("take", "judge"):
        holder = claimed_elsewhere(siegard_dir, session, fields, held, initiative,
                                   door.get("entry"), task)
        if holder is not None:
            kind = "stop"
            lines = [f"stop: {label or door.get('entry')} is claimed by session {holder}, which "
                     f"was answered with it and has not invoked it"]
    if kind == "stop":
        said = next((line.split("stop: ", 1)[1] for line in lines if "stop: " in line),
                    "nothing is left to take")
        gate_log(siegard_dir, session, "allowed", mode, reason=said,
                 **stop_class_of(record, taken_twice, holder is not None), **facts)
        state.update({"blocks": 0, "last_answer": None})
        write_session(siegard_dir, state)
        return {"systemMessage": f"Siegard: {initiative} — {said}"}
    if kind in ("take", "judge"):
        turned["obligations"], turned["blocked"] = obligations_from("\n".join(lines)), []
        turn.write(siegard_dir, turned)
    if kind == "step":
        reason = ("The grant's continuation answers this stop with the run's next step, which is "
                  "no door. Run it as written, then go on:\n" + "\n".join(lines[2:]))
    else:
        entry = str(door.get("entry") or "").lstrip("/")
        reason = ("The grant's continuation answers this stop with the run's next door. Write the "
                  "`decided:` line it prints in the initiative's orchestration log with "
                  f"`deliver.py --log` with `--target {held.get('target')}`, commit the log alone under "
                  "`siegard <slug>: log`, then "
                  + ("spawn `siegard:door-decider` as the judge line says" if kind == "judge" else
                     f"invoke the door through the Skill tool — skill `siegard:{entry}`, its "
                     f"arguments those of: {invocation or door.get('entry')}")
                  + ". Never carry a door's steps by hand: a door the Skill tool does not run is "
                    "a stop to report, not work to do.\n" + "\n".join(lines[2:]))
    digest = hashlib.sha256(json.dumps([kind, label, task, record.get("mode"),
                                        (record.get("step") or {}).get("command")])
                            .encode("utf-8")).hexdigest()[:16]
    paused = repeated(siegard_dir, session, state, digest, mode, **facts)
    if paused is not None:
        return paused
    gate_log(siegard_dir, session, "continued" if kind != "step" else "step", mode,
             digest=digest, **facts)
    if mode == GATE_MEASURE:
        return None
    return {"decision": "block", "reason": reason}


def take(args: list[str], flag: str) -> str | None:
    if flag not in args:
        return None
    at = args.index(flag)
    if at + 1 >= len(args) or args[at + 1].startswith("--"):
        raise goal.Refused(f"{flag} takes a value")
    value = args[at + 1]
    del args[at:at + 2]
    return value


def words_from(source: str) -> str:
    if source == "-":
        return sys.stdin.read()
    return Path(source).read_text(encoding="utf-8")


def main(argv: list[str]) -> int:
    args = list(argv)
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    flag = args.pop(0)
    try:
        if flag == "--arm":
            if not args:
                raise goal.Refused("--arm takes the project root first")
            project_root = Path(args.pop(0)).resolve()
            slug = take(args, "--slug")
            target = take(args, "--target")
            doors_text = take(args, "--doors")
            budget_text = take(args, "--budget")
            source = take(args, "--words-file")
            correct = take(args, "--correct")
            criterion = take(args, "--criterion")
            commits, close = "--commits" in args, "--close" in args
            if "--routes" in args:
                raise goal.Refused("--routes is no clause from 6.0.0: a grant whose doors hold "
                                   "analyse or plan-work routes a request that names none")
            for word in ("--commits", "--close"):
                if word in args:
                    args.remove(word)
            if args or source is None:
                raise goal.Refused("--arm takes <project-root> --words-file <file|-> and the "
                                   "clauses, and --slug <slug> to name one initiative; nothing else")
            doors = None if doors_text is None else (
                [] if doors_text == "none" else [door for door in doors_text.split(",") if door])
            if budget_text is not None and not budget_text.isdigit():
                raise goal.Refused("--budget is a whole number")
            lines, record = arm(project_root, slug, target, doors, int(budget_text or 0),
                                commits, close, words_from(source), correct, criterion)
            print("\n".join(lines))
            return 0 if record else REFUSED
        if flag in ("--disarm", "--read", "--close", "--decide", "--commit"):
            if not args:
                raise goal.Refused(f"{flag} takes the project root first")
            project_root = Path(args.pop(0)).resolve()
            if flag == "--disarm":
                try:
                    held, _, path, _ = standing(project_root)
                except goal.Refused:
                    print("no grant is armed in this project")
                    return 0
                end_grant(path, held, "disarmed", "the person disarmed it")
                print(f"disarmed: {held.get('slug') or 'every live initiative'}, armed at {held['armed_at']}")
                return 0
            if flag == "--read":
                try:
                    held, fields, path, ended = standing(project_root)
                except goal.Refused:
                    print("no grant is armed in this project")
                    return 0
                print(session_line(path.parent, session_now(), held, fields))
                print(json.dumps(held, indent=2))
                if ended:
                    print(f"ended: {ended}")
                return 0
            if flag == "--close":
                slug = take(args, "--slug")
                if args:
                    raise goal.Refused("--close takes <project-root> and --slug <slug>")
                lines, ok = close_gate(project_root, slug)
                print("accepts" if ok else "refuses")
                print("\n".join(lines))
                return 0 if ok else REFUSED
            if flag == "--commit":
                # `--file a b` is `--file a --file b`: a path never begins with `--`.
                files = []
                while "--file" in args:
                    at = args.index("--file")
                    end = at + 1
                    while end < len(args) and not args[end].startswith("--"):
                        end += 1
                    if end == at + 1:
                        raise goal.Refused("--file takes a value")
                    files += args[at + 1:end]
                    del args[at:end]
                if args:
                    raise goal.Refused("--commit takes <project-root> and --file <path> "
                                       "[<path>...], or --file repeated per path")
                lines, ok = commit_gate(project_root, files)
                print("accepts" if ok else "refuses")
                print("\n".join(lines))
                return 0 if ok else REFUSED
            source = take(args, "--record")
            latest = take(args, "--latest")
            after = take(args, "--after")
            slug = take(args, "--slug")
            if (source is None) == (latest is None) or args or (latest is None) != (after is None):
                raise goal.Refused("--decide takes <project-root> and --record <file>, or "
                                   "--latest <skill> with --after <commit>, and --slug <slug>")
            if latest is not None:
                source = newest_record(project_root, latest, after)
            try:
                record = json.loads(Path(source).read_text(encoding="utf-8"))
            except (OSError, ValueError) as broken:
                raise goal.Refused(f"{source} is no handoff record: {broken}")
            lines, code = decide(project_root, record, slug)
            print("\n".join(lines))
            return code
    except goal.Refused as refusal:
        print(f"cannot run: {refusal}", file=sys.stderr)
        return CANNOT_RUN
    print(f"cannot run: {flag} is no flag of this script; --help prints them", file=sys.stderr)
    return CANNOT_RUN


if __name__ == "__main__":
    # A reader that stops early — `| head` — ends this quietly, as it ends any command-line
    # tool, never as a traceback and a failing exit over output that was sound.
    import signal
    if hasattr(signal, "SIGPIPE"):
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    raise SystemExit(main(sys.argv[1:]))
