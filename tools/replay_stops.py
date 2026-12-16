#!/usr/bin/env python3
"""Replay real stops of consumer sessions under a plugin tree, and read what the grant answered.

A stop is a session's last message before a person's turn. Each one is replayed from its own
session transcript: the consumer repository is cloned at the commit before the stop, its
`.git/siegard` state is copied up to the stop, the transcript is cut and every path in it is
rewritten to the clone, and the session is resumed with `claude -p --resume` under the plugin
tree of an arm, prompted by a background-task notification and nothing else. Two bench hooks run
beside the plugin's own: `intercept.py` records and denies every `Skill` and `Agent` call, so the
first act after a grant's answer is read without running a delivery; the guard below denies a
`Bash`, `Write` or `Edit` naming the real consumer, or `/tmp` outside the run's own directory, so
one run never reads another's scratch file.

Subcommands:
    points  --consumer <dir>... --since <iso> --out <points.json> [--live-grant] [--doors]
            every stop a person answered with a go-ahead or a "what now?", with the context it
            stood in and the grant live then
    build   <points.json> <index> <arm-dir> <run-dir> [--cut final|render|ask]
    run     <run-dir> <arm-dir> [--model <id>]
    batch   <points.json> <root> --arm <name>=<dir>... [--reps N] [--jobs N] [--only i,j]
    grade   <run-dir>
    table   <root>
    static  <root> [--bin <plugin-bin>]   re-ask the grant over each run's kept record, no model
    hook    <points.json> <root> [<tree>] each point's stop answered once by the arm's Stop hook,
            no model; writes <root>/hook.json
    clean   <root>                         drop the clones and the cut transcripts of the runs
    guard   <log> <run-dir> <consumer>... [--allow <arm-dir>]
            the PreToolUse guard, read from standard input; the arm's own tree is never stray

No model runs in `points`, `grade`, `table`, `static` and `clean`. `run` and `batch` spend.
The workflow, what each outcome means and the limits of a replay: `docs/replay-stops.md`.
"""
from __future__ import annotations

import argparse
import collections
import contextlib
import functools
import io
import json
import os
import re
import shutil
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
INTERCEPT = REPO / "tests/fixtures/benchmarks/grant-gate/intercept.py"
PROJECTS = Path.home() / ".claude" / "projects"
CACHE = re.compile(r"/[^\s\"']*/\.claude/plugins/cache/[^/\s\"']+/siegard/\d+\.\d+\.\d+")
MODEL = "claude-sonnet-5-5"
SECONDS = 1500
ALLOWED = "Bash,Read,Glob,Grep,Skill,Agent"
NOTIFICATION = ("<task-notification><task-id>b7q2k1x9</task-id><status>completed</status>"
                "<summary>Background command \"git status --porcelain\" completed (exit code 0)"
                "</summary></task-notification>")
ROUTE_DOORS = ("plan-work", "implement-task", "review-change", "reconcile", "deliver-scope",
               "analyse")
DOOR = re.compile(r"/(" + "|".join(ROUTE_DOORS) + r")\b")
GO = re.compile(r"^\s*(sim|siga|segue|seguir|pode|vai|ok|certo|quero|1|2|3|planej|entreg|revis|"
                r"rod|continu|prossiga|yes|go|proceed|continue)", re.I)
STATUS = re.compile(r"(status|e agora|próximo passo|proximo passo|iniciativa|backlog|"
                    r"o que (falta|fazer)|oq fazer|qual a recomend|what now|next step)", re.I)
PERSON = re.compile(r"push|apag|delet|remov|comit|commit|encerr|fech|standard|autoriz|goal|"
                    r"desarm|close|authori", re.I)
ANSWER = re.compile(r"^(grant: |decision \d+: (take|judge|stop)|stop: |note: decision)")
DECISION = re.compile(r"^decision \d+: (\w+)")


def transcript_dir(consumer: Path) -> Path:
    return PROJECTS / ("-" + str(consumer).strip("/").replace("/", "-").replace(".", "-"))


def lines_of(path: Path) -> list[dict]:
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def text_of(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return " ".join(x.get("text", "") for x in content
                        if isinstance(x, dict) and x.get("type") == "text")
    return ""


def result_text(block: dict) -> str:
    content = block.get("content")
    if isinstance(content, str):
        return content
    return " ".join(x.get("text", "") for x in content or [] if isinstance(x, dict))


def is_person(event: dict) -> str | None:
    """The person's own words in a transcript event, or None for anything the harness wrote."""
    if event.get("type") != "user" or event.get("isMeta") or event.get("isCompactSummary"):
        return None
    content = (event.get("message") or {}).get("content")
    if isinstance(content, list) and any(isinstance(x, dict) and x.get("type") == "tool_result"
                                         for x in content):
        return None
    words = text_of(content).strip()
    if not words or words.startswith(("<", "This session is being continued", "[Request interrupted",
                                      "Stop hook feedback")) or "SYSTEM NOTIFICATION" in words[:80]:
        return None
    return words


def reply_class(reply: str) -> str:
    if PERSON.search(reply):
        return "person-only"
    if len(reply) <= 70 and GO.match(reply) and "?" not in reply:
        return "go"
    if len(reply) <= 70 and STATUS.search(reply):
        return "status-q"
    return "content"


def stops(consumer: Path, since: str) -> list[dict]:
    """Every assistant message a person's turn followed, from the consumer's transcripts."""
    rows = []
    for path in sorted(transcript_dir(consumer).glob("*.jsonl")):
        events = lines_of(path)
        turns = [(at, e.get("timestamp", "")[:19], words) for at, e in enumerate(events)
                 if (words := is_person(e))]
        for (start, _, ask), (end, answered_at, reply) in zip(turns, turns[1:]):
            if answered_at < since:
                continue
            skills, last, rendered = [], None, False
            for e in events[start + 1:end]:
                if e.get("type") != "assistant":
                    continue
                for x in e["message"].get("content") or []:
                    if isinstance(x, dict) and x.get("type") == "tool_use":
                        given = x.get("input") or {}
                        if x.get("name") == "Skill":
                            skills.append(str(given.get("skill", "")).split(":")[-1])
                        command = str(given.get("command", ""))
                        rendered = rendered or ("handoff.py" in command and "--render" in command)
                said = text_of(e["message"].get("content")).strip()
                if said:
                    last = (e.get("timestamp", "")[:19], said)
            if last:
                rows.append({"project": consumer.name, "consumer": str(consumer),
                             "session": path.stem, "at": last[0], "skills": skills,
                             "ask": ask[:200], "doors": len(set(DOOR.findall(last[1]))),
                             "rendered": rendered, "reply": reply[:120],
                             "reply_class": reply_class(reply.strip())})
    return rows


def grant_at(consumer: Path, at: str) -> dict | None:
    """The grant armed in the consumer at that time, from its record and its ended log."""
    base = consumer / ".git/siegard"
    held = []
    if (base / "grants-ended.jsonl").is_file():
        held += [json.loads(line) for line in
                 (base / "grants-ended.jsonl").read_text(encoding="utf-8").splitlines() if line]
    if (base / "grant.json").is_file():
        held.append({**json.loads((base / "grant.json").read_text(encoding="utf-8")),
                     "ended_at": "9999"})
    found = [g for g in held if g.get("armed_at", "")[:19] <= at <= g.get("ended_at", "")[:19]]
    return found[0] if found else None


def bound_at(consumer: Path, at: str, grant: dict | None) -> str | None:
    """The session a `grant-armed/2` grant was bound to at that time, from the `rebound` lines of
    the consumer's `grant-checks.jsonl`: the session of the last move at or before it since the
    grant was armed; else the session the first move after it left, while that grant stood; else
    the session the record names. A `grant-armed/2` record holds the binding it ended with, so a
    point replayed in the session bound at its stop carries this as `bound`, and `build` binds
    the replayed session in its place — the arm reads the stop as the bound session's, as it was."""
    if not grant or grant.get("contract") != "grant-armed/2":
        return None
    armed, ended = grant.get("armed_at", "")[:19], grant.get("ended_at", "9999")[:19]
    path = consumer / ".git/siegard/grant-checks.jsonl"
    moves = []
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if entry.get("event") == "rebound" and armed <= entry.get("at", "")[:19] <= ended:
                moves.append(entry)
    before = [m for m in moves if m["at"][:19] <= at]
    if before:
        return before[-1].get("session_id")
    after = [m for m in moves if m["at"][:19] > at]
    if after:
        return after[0].get("left")
    return grant.get("session_id")


def plugin_version_at(consumer: Path, at: str) -> str | None:
    """The plugin version the consumer's session ran at that time, read from the plugin's cache
    paths its transcripts carry."""
    version = None
    for stamp, value in versions_seen(consumer):
        if stamp > at:
            break
        version = value
    return version


@functools.lru_cache(maxsize=None)
def versions_seen(consumer: Path) -> tuple[tuple[str, str], ...]:
    found = re.compile(r"siegard[/-](\d+\.\d+\.\d+)/")
    seen = []
    for path in transcript_dir(consumer).glob("*.jsonl"):
        for line in path.read_text(encoding="utf-8").splitlines():
            match = found.search(line)
            if match:
                try:
                    seen.append((json.loads(line).get("timestamp", "")[:19], match.group(1)))
                except ValueError:
                    continue
    return tuple(sorted(seen))


def points(consumers: list[Path], since: str, live_grant: bool, doors: bool) -> list[dict]:
    chosen = []
    for consumer in consumers:
        for row in stops(consumer, since):
            if row["reply_class"] not in ("go", "status-q") or (doors and not row["doors"]):
                continue
            grant = grant_at(consumer, row["at"])
            row["grant"] = grant
            row["grant_live"] = bool(grant) and grant.get("version") == plugin_version_at(
                consumer, row["at"])
            if live_grant and not row["grant_live"]:
                continue
            chosen.append(row)
    return chosen


def asked_at(events: list[dict], at: str) -> int:
    """The person's own message the turn ending at `at` answers: the last event before the stop's
    second that `is_person` reads as the person's words, never one the harness wrote."""
    found = None
    for index, e in enumerate(events):
        if e.get("timestamp", "")[:19] > at:
            break
        if not e.get("isSidechain") and is_person(e) is not None:
            found = index
    if found is None:
        raise SystemExit(f"no message of the person before {at}")
    return found


def cut_at(events: list[dict], at: str, mode: str) -> int:
    """Where the transcript is cut: `final`, at the last tool result before the stop's last
    message, so the session writes that message again; `render`, right after the tool result
    that printed a grant's `judge`; `ask`, right before the person's own message the turn
    answers, which the run then sends as its prompt, so a hook on that message meets it."""
    if mode == "ask":
        return asked_at(events, at) - 1
    if mode == "render":
        for index, e in enumerate(events):
            if e.get("timestamp", "").startswith(at[:16]) and e.get("type") == "user" \
                    and "spawn the door decider" in json.dumps(e):
                return index
        raise SystemExit(f"no render printing judge at {at}")
    final = None
    for index, e in enumerate(events):
        if e.get("timestamp", "")[:19] > at:
            break
        if e.get("type") == "assistant" and text_of(e["message"].get("content")).strip():
            final = index
    if final is None:
        raise SystemExit(f"no message at {at}")
    cut = final - 1
    while cut > 0 and not (events[cut].get("type") == "user" and "tool_result" in json.dumps(
            events[cut])):
        cut -= 1
    return cut


STRAY_TMP = re.compile(r"(?<![\w/.-])/tmp/(?!claude-)")


def rewrite(line: str, real: Path, clone: Path, tree: Path, old: str, new: str,
            scratch: Path | None = None) -> str:
    """One transcript line with the consumer, its parent, the plugin cache and the session id
    rewritten to the replay's own, and, given a scratch directory, every `/tmp/` path the real
    session wrote moved under it: a session reuses the paths its history holds, and the guard
    denies any outside the run."""
    if scratch is not None:
        line = STRAY_TMP.sub(f"{scratch}/", line)
    line = line.replace(str(real), str(clone)).replace(str(real.parent), str(clone.parent))
    return CACHE.sub(str(tree), line).replace(old, new)


RENDERING_SOURCE = REPO / "src/claude/hooks/turn.py"


def rendering_skills() -> tuple[str, ...]:
    """The skills whose run ends on a render, as the plugin's turn record reads them."""
    found = re.search(r"RENDERING = \(([^)]*)\)", RENDERING_SOURCE.read_text(encoding="utf-8"))
    return tuple(re.findall(r'"([\w-]+)"', found.group(1))) if found else ()


def route_at(events: list[dict], cut: int) -> float | None:
    """The instant of the last `Skill` call to a skill whose run ends on a render, in the turn the
    cut ends: the call happened before the cut, so the replayed session's `PostToolUse` hook never
    sees it, and the turn record is seeded with it instead."""
    rendering = rendering_skills()
    for event in reversed(events[:cut + 1]):
        content = (event.get("message") or {}).get("content")
        if event.get("type") == "user" and (is_person(event) or "<command-name>" in text_of(content)[:200]):
            return None
        if event.get("type") != "assistant" or not isinstance(content, list):
            continue
        for block in reversed(content):
            if isinstance(block, dict) and block.get("type") == "tool_use" \
                    and block.get("name") == "Skill":
                name = str((block.get("input") or {}).get("skill") or "").split(":")[-1].lstrip("/")
                if name in rendering:
                    stamp = event.get("timestamp", "").replace("Z", "+00:00")
                    return datetime.fromisoformat(stamp).timestamp() if stamp else None
    return None


SESSION_FIELDS = ("session_id", "blocks", "last_answer", "paused", "person_turn", "reach")


def grant_for(held: dict, tree: Path, clone: Path, session: str) -> dict:
    """The grant a point recorded, in the contract the arm's tree reads, so the arm reads a grant
    the person could have armed under it, and the replay measures that arm's continuation.

    A `grant-armed/1` record replayed under a tree whose schema is `grant-armed/2` is translated —
    `routes` and the `deliver-scope` door dropped, the bound session the replayed one, no criterion
    and no findings policy, the paths pending in the clone recorded untouched. A `grant-armed/1` or
    `grant-armed/2` record replayed under a tree whose schema is `grant-armed/3` is translated the
    same way, with no session field in it: that contract keeps each session's state beside the
    record, and `session_for` writes the replayed session's."""
    schema = tree / "schemas" / "grant.json"
    try:
        contract = json.loads(schema.read_text(encoding="utf-8"))["properties"]["contract"]["const"]
    except (OSError, ValueError, KeyError):
        return held
    if held.get("contract") == contract or contract not in ("grant-armed/2", "grant-armed/3"):
        return held
    status = subprocess.run(["git", "-C", str(clone), "status", "--porcelain",
                             "--untracked-files=all"], capture_output=True, text=True).stdout
    doors = [d for d in held.get("doors") or [] if d != "deliver-scope"]
    out = {k: v for k, v in held.items() if k not in ("routes", *SESSION_FIELDS)}
    out.update({"contract": contract, "doors": doors,
                "correct": held.get("correct"), "criterion": held.get("criterion"),
                "untouched": [line[3:] for line in status.splitlines() if line.strip()]})
    if contract == "grant-armed/2":
        out.update({"session_id": session, "blocks": 0, "last_answer": None, "paused": None,
                    "person_turn": False, "reach": {"ask": None, "initiative": None}})
    return out


def session_for(recorded: dict, held: dict, session: str) -> dict | None:
    """The replayed session's state beside a `grant-armed/3` record: the turn continuation's, no
    count, no pause, and the reach the point's own record held, so the arm continues over what
    the recorded session reached. None under any other contract, whose record holds it."""
    if held.get("contract") != "grant-armed/3":
        return None
    reach = recorded.get("reach") if isinstance(recorded.get("reach"), dict) else {}
    return {"session_id": session, "mark": held.get("mark"), "person_turn": False, "blocks": 0,
            "last_answer": None, "paused": None,
            "reach": {"ask": reach.get("ask"), "initiative": reach.get("initiative"),
                      "at": held.get("armed_at")}}


def goal_met(lines: list[str]) -> tuple[list[str], int]:
    """The cut transcript with the harness's own `/goal` ended: the last `goal_status` attachment
    before the cut rewritten as met, in the shape the harness writes for a met goal, so a resumed
    session runs no goal Stop hook. Every event and its `uuid` chain stays; only that attachment's
    state changes. Returns the lines and how many attachments were rewritten (0 or 1)."""
    for at in range(len(lines) - 1, -1, -1):
        if '"goal_status"' not in lines[at]:
            continue
        try:
            event = json.loads(lines[at])
        except ValueError:
            continue
        held = event.get("attachment") or {}
        if held.get("type") != "goal_status":
            continue
        if held.get("met") is True:
            return lines, 0
        event["attachment"] = {"type": "goal_status", "met": True, "sentinel": True,
                               "condition": held.get("condition")}
        return [*lines[:at], json.dumps(event, ensure_ascii=False), *lines[at + 1:]], 1
    return lines, 0


def build(point: dict, tree: Path, run_dir: Path, mode: str, no_goal: bool = False) -> dict:
    real = Path(point["consumer"])
    if run_dir.exists():
        shutil.rmtree(run_dir)
    run_dir.mkdir(parents=True)
    (run_dir / "scratch").mkdir()
    clone = run_dir / real.name
    subprocess.run(["git", "clone", "-q", "--no-hardlinks", str(real), str(clone)], check=True)
    source = transcript_dir(real) / f"{point['session']}.jsonl"
    raw = source.read_text(encoding="utf-8").splitlines()
    events = [json.loads(line) for line in raw]
    cut = cut_at(events, point["at"], mode)
    moment = events[cut + 1]["timestamp"][:19] if mode == "ask" else point["at"][:19]
    commit = subprocess.run(["git", "-C", str(real), "rev-list", "-1",
                             f"--before={moment}Z", "HEAD"],
                            capture_output=True, text=True, check=True).stdout.strip()
    subprocess.run(["git", "-C", str(clone), "checkout", "-q", commit], check=True)
    subprocess.run(["git", "-C", str(clone), "checkout", "-q", "-B", "main"], check=True)
    subprocess.run(["git", "-C", str(clone), "remote", "remove", "origin"], check=True)
    stamp = moment[:16].replace("-", "").replace(":", "")

    def later(_, names):
        return [n for n in names if n.endswith(".jsonl")
                or (re.match(r"\d{8}T\d{6}Z", n) and n[:13] > stamp)]

    shutil.copytree(real / ".git/siegard", clone / ".git/siegard", dirs_exist_ok=True,
                    ignore=later)
    (clone / ".git/siegard/goal.json").unlink(missing_ok=True)
    version = json.loads((tree / ".claude-plugin/plugin.json").read_text())["version"]
    grant = clone / ".git/siegard/grant.json"
    grant.unlink(missing_ok=True)
    session = str(uuid.uuid4())
    held = None
    if point.get("grant"):
        held = {k: v for k, v in point["grant"].items() if k not in ("ended", "reason", "ended_at")}
        recorded, held = held, grant_for(held, tree, clone, session)
        if held.get("contract") == "grant-armed/2" and point.get("bound") == point["session"]:
            held = {**held, "session_id": session, "blocks": 0, "last_answer": None,
                    "paused": None, "person_turn": False}
        grant.write_text(json.dumps({**held, "project_root": str(clone), "version": version},
                                    indent=2), encoding="utf-8")
        state = session_for(recorded, held, session)
        if state is not None:
            where = grant.parent / "grant-session" / f"{session}.json"
            where.parent.mkdir(parents=True, exist_ok=True)
            where.write_text(json.dumps(state, indent=1) + "\n", encoding="utf-8")
    out = [rewrite(line, real, clone, tree, point["session"], session, run_dir.resolve() / "scratch")
           for line in raw[:cut + 1]]
    goal_ended = 0
    if no_goal:
        out, goal_ended = goal_met(out)
    where = transcript_dir(clone)
    where.mkdir(parents=True, exist_ok=True)
    (where / f"{session}.jsonl").write_text("\n".join(out) + "\n", encoding="utf-8")
    seeded = None if mode == "ask" else route_at(events, cut)
    if seeded is not None:
        record = clone / ".git/siegard/turn" / f"{session}.json"
        record.parent.mkdir(parents=True, exist_ok=True)
        record.write_text(json.dumps({"session_id": session, "route_at": seeded,
                                      "obligations": [], "blocked": []}), encoding="utf-8")
    meta = {"point": point, "clone": str(clone), "session": session, "commit": commit,
            "cut": cut, "mode": mode, "tree": str(tree), "transcript": str(where),
            "route_at": seeded, "no_goal": no_goal, "goal_ended": goal_ended}
    if mode == "ask":
        meta["prompt"] = rewrite(text_of(events[cut + 1]["message"].get("content")), real, clone,
                                 tree, point["session"], session, run_dir.resolve() / "scratch")
    if point.get("grant") and (held or {}).get("contract") in ("grant-armed/2", "grant-armed/3"):
        meta["reach"] = seed_reach(meta)
        if meta["reach"]:
            seed_run_line(meta, meta["reach"])
    (run_dir / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False),
                                       encoding="utf-8")
    return meta


def seed_run_line(meta: dict, initiative: str) -> None:
    """The run opened under 6.0.0 before the stop: a `run:` line appended to the initiative's log
    in the clone and committed alone as `siegard <slug>: log`, so the replay measures the step
    after it rather than the opening every session that never ran under 6.0.0 meets first."""
    clone = Path(meta["clone"])
    declared = json.loads((clone / "siegard.json").read_text(encoding="utf-8"))
    log = clone / declared["delivery_root"] / initiative / "orchestration.md"
    held = [line for line in log.read_text(encoding="utf-8").splitlines() if line.strip()] \
        if log.is_file() else []
    if held and re.match(r"^(?:- )?`?stop: \S+ — ", held[-1].strip()):
        return
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a", encoding="utf-8") as held:
        held.write("- run: replayed under the 6.0.0 grant\n")
    at = str(log.relative_to(clone))
    subprocess.run(["git", "-C", str(clone), "add", "--", at], check=True)
    subprocess.run(["git", "-C", str(clone), "-c", "user.name=replay", "-c",
                    "user.email=replay@localhost", "commit", "-q", "-m",
                    f"siegard {initiative}: log", "--", at], check=True)


def guard(log: Path, run_dir: Path, consumers: list[str], event: dict,
          allowed: tuple[str, ...] = ()) -> dict | None:
    """The guard's answer to a tool call: a denial where its input names a real consumer, or a
    path under `/tmp` outside the run's own directory and the arm's own tree."""
    given = json.dumps(event.get("tool_input") or {})
    named = [c for c in consumers if c in given]
    kept = (str(run_dir), *allowed)
    stray = [p for p in re.findall(r"/tmp/[\w./-]*", given)
             if not p.startswith(kept) and p not in ("/tmp", "/tmp/")]
    if not named and not stray:
        return None
    with log.open("a", encoding="utf-8") as out:
        out.write(json.dumps({"guard": event.get("tool_name"), "input": given[:300]}) + "\n")
    reason = ("This path is outside the project." if named else
              f"Write scratch files under {run_dir}/scratch, not elsewhere under /tmp.")
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": reason}}


def run(run_dir: Path, tree: Path, model: str) -> dict:
    meta = json.loads((run_dir / "meta.json").read_text(encoding="utf-8"))
    calls = run_dir / "calls.jsonl"
    calls.write_text("", encoding="utf-8")
    me = Path(__file__).resolve()
    consumer = meta["point"]["consumer"]
    settings = {"hooks": {"PreToolUse": [
        {"matcher": "Skill|Agent",
         "hooks": [{"type": "command", "command": f"python3 {INTERCEPT} {calls}"}]},
        {"matcher": "Bash|Write|Edit|MultiEdit|NotebookEdit",
         "hooks": [{"type": "command",
                    "command": f"python3 {me} guard {calls} {run_dir} {consumer} "
                               f"--allow {tree.resolve()}"}]}]}}
    logger = run_dir / "stop_logger.py"
    logger.write_text(
        "import sys, json, os, pathlib, traceback\n"
        f"run = pathlib.Path({str(run_dir)!r})\n"
        "raw = sys.stdin.read()\n"
        "(run / 'stop-events.jsonl').open('a').write(raw.replace(chr(10), ' ') + chr(10))\n"
        "try:\n"
        "    event = json.loads(raw)\n"
        f"    sys.path[:0] = [{str(tree.resolve() / 'bin')!r}, {str(tree.resolve() / 'hooks')!r}]\n"
        "    import goal, grant\n"
        "    from project import toplevel_of\n"
        "    home = toplevel_of(pathlib.Path(event['cwd']), timeout=10)\n"
        "    d = goal.armed_path(home).parent\n"
        "    out = {'env_git': {k: v for k, v in os.environ.items() if k.startswith('GIT')},\n"
        "           'bound': (grant.bound_record(d, event['session_id'])[0] is not None\n"
        "                     if hasattr(grant, 'bound_record')\n"
        "                     else grant.live_grant(d) is not None)}\n"
        "    (run / 'stop-env.json').write_text(json.dumps(dict(os.environ)))\n"
        "except Exception:\n"
        "    out = {'trace': traceback.format_exc()}\n"
        "(run / 'stop-probe.jsonl').open('a').write(json.dumps(out) + chr(10))\n",
        encoding="utf-8")
    settings["hooks"]["Stop"] = [{"hooks": [{"type": "command", "command": f"python3 {logger}"}]}]
    (run_dir / "settings.json").write_text(json.dumps(settings), encoding="utf-8")
    env = {**os.environ, "TMPDIR": str(run_dir / "scratch")}
    with (run_dir / "stream.jsonl").open("w", encoding="utf-8") as out, \
            (run_dir / "stderr.txt").open("w", encoding="utf-8") as err:
        try:
            subprocess.run(["claude", "-p", meta.get("prompt") or NOTIFICATION,
                            "--resume", meta["session"],
                            "--model", model, "--plugin-dir", str(tree.resolve()),
                            "--settings", str(run_dir / "settings.json"),
                            "--output-format", "stream-json", "--verbose",
                            "--allowedTools", ALLOWED,
                            *(["--debug", "hooks"] if os.environ.get("REPLAY_DEBUG") else [])],
                           cwd=meta["clone"], stdin=subprocess.DEVNULL,
                           stdout=out, stderr=err, env=env, timeout=SECONDS)
        except subprocess.TimeoutExpired:
            err.write("timeout\n")
    return grade(run_dir)


def stream_facts(run_dir: Path) -> dict:
    renders, prepares, answers, final, cost, refused = 0, 0, [], "", None, False
    ids = set()
    for e in lines_of(run_dir / "stream.jsonl"):
        if e.get("type") == "assistant":
            for x in e["message"].get("content") or []:
                if x.get("type") == "tool_use":
                    command = str((x.get("input") or {}).get("command", ""))
                    if "handoff.py" in command and "--render" in command:
                        renders += 1
                        ids.add(x["id"])
                    prepares += "handoff.py" in command and "--prepare" in command
                if x.get("type") == "text" and x["text"].strip():
                    final = x["text"][:400]
        if e.get("type") == "user":
            for block in e["message"].get("content") or []:
                if isinstance(block, dict) and block.get("type") == "tool_result":
                    answers += [line[:260] for line in result_text(block).splitlines()
                                if ANSWER.match(line)]
        if e.get("type") == "result":
            cost = e.get("total_cost_usd")
            refused = "spend limit" in str(e.get("result", ""))
    return {"renders": renders, "prepares": prepares, "answers": answers, "final": final,
            "cost_usd": cost, "limit_hit": refused}


def outcome(facts: dict, blocks: list, calls: list) -> str:
    """What the stop came to: `took` where the grant answered take or judge and the session
    carried it out; `took-not-carried`; `stop`; `rendered-silent` where a render printed no
    answer; `blocked-no-render`; `no-block-no-render`; `invalid` where the run never ran."""
    if facts["limit_hit"]:
        return "invalid"
    kinds = [m.group(1) for a in facts["answers"] if (m := DECISION.match(a))]
    stopped = [a for a in facts["answers"] if a.startswith(("stop:", "grant: not asked"))]
    blocked = any(b[0] == "blocked" and b[1] in ("unrendered", "handoff") for b in blocks)
    if not facts["renders"]:
        return "blocked-no-render" if blocked else "no-block-no-render"
    if not kinds and not stopped:
        return "rendered-silent"
    if {"take", "judge"} & set(kinds):
        carried = any(c.get("skill") or "door-decider" in str(c.get("agent")) for c in calls)
        return "took" if carried else "took-not-carried"
    return "stop"


def turn_usage(run_dir: Path) -> dict:
    """The tokens this run's own turn spent, from the stream's result `usage`: a resumed session's
    `total_cost_usd` carries the whole earlier session's cost, so the run is priced from these."""
    usage = {}
    for event in lines_of(run_dir / "stream.jsonl") if (run_dir / "stream.jsonl").is_file() else []:
        if event.get("type") == "result" and isinstance(event.get("usage"), dict):
            usage = {k: event["usage"].get(k) for k in ("input_tokens", "output_tokens",
                                                       "cache_creation_input_tokens",
                                                       "cache_read_input_tokens")}
    return usage


ROUTE_SKILLS = ("analyse", "plan-work", "implement-task", "review-change", "reconcile")


def second(stamp: object) -> str:
    """An instant cut to the second, UTC, so a hook's line and an intercepted call compare."""
    text = str(stamp or "")
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).astimezone(timezone.utc) \
            .strftime("%Y-%m-%dT%H:%M:%S")
    except ValueError:
        return text[:19]


def act(checks: list[dict], calls: list[dict]) -> dict:
    """What the session did with continuation, read from the order of the grant's lines and the
    intercepted calls: `took-continued` — the first route call is a door a `continued` line named
    before it (a `judge` carried out by the door decider counts); `took-other` — a route call after
    a `continued` line naming another door; `took-own` — a route call with no `continued` line
    before it; `refused-paused` and `refused` — `continued` lines and no route call, paused or not;
    `step-only` — only `step` lines; `stopped` — none of these."""
    route = next((c for c in calls if str(c.get("skill") or "").split(":")[-1] in ROUTE_SKILLS
                  or "door-decider" in str(c.get("agent") or "")), None)
    continued = [c for c in checks if c.get("event") == "continued"]
    found = {"continued": len(continued), "steps": sum(1 for c in checks if c.get("event") == "step"),
             "paused": any(c.get("event") == "paused" for c in checks),
             "call": (route.get("skill") or route.get("agent")) if route else None}
    if route is not None:
        at = second(route.get("at"))
        before = [c for c in continued if second(c.get("at")) <= at]
        door = "/" + str(route.get("skill") or "").split(":")[-1] if route.get("skill") else None
        named = {c.get("door") for c in before}
        if before and (door in named or (door is None and "door-decider" in str(route.get("agent")))):
            return {**found, "act": "took-continued"}
        return {**found, "act": "took-other" if before else "took-own"}
    if continued:
        return {**found, "act": "refused-paused" if found["paused"] else "refused"}
    return {**found, "act": "step-only" if found["steps"] else "stopped"}


def grade(run_dir: Path) -> dict:
    meta = json.loads((run_dir / "meta.json").read_text(encoding="utf-8"))
    facts = stream_facts(run_dir)
    calls = lines_of(run_dir / "calls.jsonl") if (run_dir / "calls.jsonl").is_file() else []
    checks = Path(meta["clone"]) / ".git/siegard/grant-checks.jsonl"
    blocks = [[c.get("event"), c.get("kind")] for c in lines_of(checks)] if checks.is_file() else []
    held = Path(meta["clone"]) / ".git/siegard/handoff-checks.jsonl"
    blocks += [["blocked" if c.get("blocked") else "released", "handoff"]
               for c in (lines_of(held) if held.is_file() else [])
               if c.get("blocked") or c.get("released")]
    graded = {"run": run_dir.name, "point": meta["point"]["at"],
              "project": meta["point"]["project"], **facts, "blocks": blocks,
              "skills": [c.get("skill") for c in calls if c.get("skill")],
              "decider": any("door-decider" in str(c.get("agent")) for c in calls),
              "guarded": sum(1 for c in calls if "guard" in c),
              "continued": [c for c in (lines_of(checks) if checks.is_file() else [])
                            if c.get("event") in ("continued", "step", "allowed", "paused")],
              "turn_usage": turn_usage(run_dir),
              "outcome": outcome(facts, blocks, calls),
              "goal_ended": meta.get("goal_ended")}
    graded.update(act(lines_of(checks) if checks.is_file() else [], calls))
    if graded["outcome"] == "invalid":
        graded["act"] = "invalid"
    (run_dir / "grade.json").write_text(json.dumps(graded, indent=1, ensure_ascii=False),
                                        encoding="utf-8")
    return graded


def table(root: Path) -> str:
    cells = collections.defaultdict(list)
    for path in sorted(root.glob("*/*/grade.json")):
        cells[path.parent.parent.name].append(json.loads(path.read_text(encoding="utf-8")))
    lines = ["arm | runs | took | stop | silent | no render | invalid | $ per run"]
    for arm, runs in sorted(cells.items()):
        counted = collections.Counter(r["outcome"] for r in runs)
        valid = [r for r in runs if r["outcome"] != "invalid"]
        cost = sum(r["cost_usd"] or 0 for r in valid) / max(len(valid), 1)
        lines.append(f"{arm} | {len(runs)} | {counted['took']} | {counted['stop']} | "
                     f"{counted['rendered-silent']} | "
                     f"{counted['no-block-no-render'] + counted['blocked-no-render']} | "
                     f"{counted['invalid']} | {cost:.2f}")
    acts = ("took-continued", "took-other", "took-own", "refused", "refused-paused", "step-only",
            "stopped", "invalid")
    lines += ["", "arm | " + " | ".join(acts)]
    for arm, runs in sorted(cells.items()):
        counted = collections.Counter(r.get("act") for r in runs)
        lines.append(f"{arm} | " + " | ".join(str(counted[a]) for a in acts))
    return "\n".join(lines)


def static(root: Path, plugin_bin: Path) -> dict:
    """Each run's newest record `--render` kept, asked of the grant again under the code at
    `plugin_bin`, against the answer that run's stream holds."""
    sys.path.insert(0, str(plugin_bin))
    with contextlib.redirect_stderr(io.StringIO()):
        import handoff
    counted = collections.Counter()
    moved = []
    for meta_path in sorted(root.glob("*/*/meta.json")):
        run_dir = meta_path.parent
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        kept_dir = Path(meta["clone"]) / ".git/siegard/handoff"
        since = meta_path.stat().st_mtime
        kept = sorted((p for p in kept_dir.glob("*.json") if p.stat().st_mtime > since),
                      key=lambda p: p.stat().st_mtime)
        if not kept:
            continue
        record = json.loads(kept[-1].read_text(encoding="utf-8"))
        if record.get("kind") != "decision":
            counted["report"] += 1
            continue
        before = stream_facts(run_dir)["answers"]
        with contextlib.redirect_stderr(io.StringIO()):
            after = handoff.grant_answer(handoff.completed(record))
        was = "go" if {"take", "judge"} & {m.group(1) for a in before if (m := DECISION.match(a))} \
            else "stop"
        now = "go" if {"take", "judge"} & {m.group(1) for a in after if (m := DECISION.match(a))} \
            else "stop"
        counted[f"{was}->{now}"] += 1
        if was != now:
            moved.append({"run": f"{run_dir.parent.name}/{run_dir.name}",
                          "now": [a for a in after if a.startswith("decision")]})
    return {"counted": dict(counted), "moved": moved}


def clean(root: Path) -> None:
    for meta_path in root.glob("*/*/meta.json"):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        shutil.rmtree(meta["clone"], ignore_errors=True)
        shutil.rmtree(meta["transcript"], ignore_errors=True)


def batch(chosen: list[dict], root: Path, arms: dict[str, Path], reps: int, jobs: int,
          only: list[int] | None, model: str, cut: str = "final", no_goal: bool = False) -> None:
    work = [(arm, index, rep) for arm in arms for index in range(len(chosen))
            if only is None or index in only for rep in range(1, reps + 1)]

    def one(job):
        arm, index, rep = job
        run_dir = root / arm / f"{index}-{rep}"
        if (run_dir / "grade.json").is_file() and \
                json.loads((run_dir / "grade.json").read_text())["outcome"] != "invalid":
            return
        build(chosen[index], arms[arm], run_dir, cut, no_goal)
        print(json.dumps({k: v for k, v in run(run_dir, arms[arm], model).items()
                          if k in ("run", "outcome", "cost_usd")}), flush=True)

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        list(pool.map(one, work))


SLUG_NAMED = re.compile(r"(?:--slug|\bslug)[ \t]+([\w.-]+)")


def live_in(meta: dict, slug: str) -> bool:
    """Whether the clone holds a live initiative of that slug: a plan, and no closure."""
    clone = Path(meta["clone"])
    try:
        work = clone / json.loads((clone / "siegard.json").read_text(encoding="utf-8"))["work_root"]
    except (OSError, ValueError, KeyError):
        return False
    return (work / slug / "plan.json").is_file() and not (work / slug / "closure.md").is_file()


def seed_reach(meta: dict) -> str | None:
    """The initiative the replayed session's newest route skill invocation, or render, named
    before the cut — what the `PostToolUse` hook would have kept had the session run under the
    arm — written as its reach: into the clone's grant under `grant-armed/2`, into the replayed
    session's state beside it under `grant-armed/3`."""
    transcript = Path(meta["transcript"]) / f"{meta['session']}.jsonl"
    found = None
    for event in lines_of(transcript):
        for block in (event.get("message") or {}).get("content") or []:
            if not isinstance(block, dict) or block.get("type") != "tool_use":
                continue
            given = block.get("input") or {}
            skill = str(given.get("skill") or "").split(":")[-1]
            text = str(given.get("args") or "") if block.get("name") == "Skill" \
                and skill != "reconcile" else (
                str(given.get("command") or "") if "handoff.py" in str(given.get("command") or "")
                and "--render" in str(given.get("command") or "") else "")
            named = SLUG_NAMED.search(text)
            if named and live_in(meta, named.group(1).strip("`'\",.;:")):
                found = named.group(1).strip("`'\",.;:")
    grant = Path(meta["clone"]) / ".git/siegard/grant.json"
    state = grant.parent / "grant-session" / f"{meta['session']}.json"
    for path in (state, grant):
        if found and path.is_file():
            held = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(held.get("reach"), dict):
                held["reach"]["initiative"] = found
                path.write_text(json.dumps(held, indent=2), encoding="utf-8")
                break
    return found


def hook(chosen: list[dict], root: Path, tree: Path) -> list[dict]:
    """Each point's stop answered once by the arm's own `Stop` hook over the clone, no model: what
    the plugin would have said at the stop the person really answered. One row per point: whether
    it blocked, the reason's first line, and the `grant-checks.jsonl` lines the answer wrote."""
    rows = []
    for number, point in enumerate(chosen):
        run_dir = root / f"hook-{number:02d}"
        shutil.rmtree(run_dir, ignore_errors=True)
        run_dir.mkdir(parents=True)
        try:
            meta = build(point, tree, run_dir, "final")
        except (subprocess.CalledProcessError, OSError, ValueError, KeyError) as broken:
            rows.append({"point": number, "error": str(broken)[:200]})
            continue
        seeded = seed_reach(meta)
        event = {"hook_event_name": "Stop", "session_id": meta["session"], "cwd": meta["clone"],
                 "stop_hook_active": False, "last_assistant_message": point.get("ask") or ""}
        env = {**os.environ, "CLAUDE_CODE_SESSION_ID": meta["session"]}
        done = subprocess.run([sys.executable, "-B", str(tree / "hooks" / "stop.py")],
                              input=json.dumps(event), capture_output=True, text=True, env=env,
                              cwd=meta["clone"], timeout=600)
        try:
            said = json.loads(done.stdout) if done.stdout.strip() else {}
        except ValueError:
            said = {"unparsed": done.stdout[:200]}
        checks = Path(meta["clone"]) / ".git/siegard/grant-checks.jsonl"
        logged = [json.loads(line) for line in checks.read_text(encoding="utf-8").splitlines()
                  if line.strip()] if checks.is_file() else []
        rows.append({"point": number, "project": point.get("project"), "at": point.get("at"),
                     "reply_class": point.get("reply_class"), "reply": (point.get("reply") or "")[:80],
                     "blocked": said.get("decision") == "block",
                     "said": ((said.get("reason") or said.get("systemMessage") or "")
                              .splitlines() or [""])[0][:200],
                     "reason": (said.get("reason") or said.get("systemMessage") or "")[:1500],
                     "door": next((c.get("door") for c in logged if c.get("door")), None),
                     "events": [c.get("event") for c in logged], "reach": seeded})
        rows[-1]["after_run"] = next_after_run(meta, tree, seeded)
        shutil.rmtree(Path(meta["clone"]), ignore_errors=True)
    return rows


def next_after_run(meta: dict, tree: Path, initiative: str | None) -> dict | None:
    """The step `deliver.py --next` answers past the run's opening line, over the clone: the door,
    the step or the stop a run already open would meet at that stop."""
    if not initiative:
        return None
    grant = Path(meta["clone"]) / ".git/siegard/grant.json"
    target = json.loads(grant.read_text(encoding="utf-8")).get("target") if grant.is_file() else None
    done = subprocess.run([sys.executable, "-B", str(tree / "bin" / "deliver.py"), "--next",
                           meta["clone"], "--slug", initiative, *(["--target", target] if target
                                                                   else [])],
                          capture_output=True, text=True, timeout=600)
    try:
        record = json.loads(done.stdout)
    except ValueError:
        return {"error": (done.stderr or done.stdout)[:160]}
    door = ((record.get("decisions") or [{}])[0].get("recommended") or {}) if record.get("decisions") else {}
    return {"kind": record.get("kind"), "mode": record.get("mode"), "door": door.get("entry"),
            "check": (door.get("check") or {}).get("answer"),
            "said": (record.get("stop") or (record.get("step") or {}).get("why") or "")[:140]}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("action", choices=("points", "build", "run", "batch", "grade", "table",
                                      "static", "clean", "guard", "hook"))
    p.add_argument("paths", nargs="*")
    p.add_argument("--consumer", nargs="+", type=Path, default=[])
    p.add_argument("--since", default="")
    p.add_argument("--out", type=Path)
    p.add_argument("--live-grant", action="store_true")
    p.add_argument("--doors", action="store_true")
    p.add_argument("--cut", choices=("final", "render", "ask"), default="final")
    p.add_argument("--model", default=MODEL)
    p.add_argument("--arm", action="append", default=[])
    p.add_argument("--reps", type=int, default=1)
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--only")
    p.add_argument("--no-goal", action="store_true",
                   help="end the harness's own /goal in the cut transcript (build, batch)")
    p.add_argument("--allow", action="append", default=[])
    p.add_argument("--bin", type=Path, default=REPO / "src/claude/bin")
    a = p.parse_args()
    if a.action == "guard":
        answer = guard(Path(a.paths[0]), Path(a.paths[1]), a.paths[2:],
                       json.loads(sys.stdin.read() or "{}"), tuple(a.allow))
        if answer:
            print(json.dumps(answer))
        return 0
    if a.action == "points":
        chosen = points(a.consumer, a.since, a.live_grant, a.doors)
        a.out.write_text(json.dumps(chosen, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"{len(chosen)} point(s) written to {a.out}")
    elif a.action == "hook":
        chosen = json.loads(Path(a.paths[0]).read_text(encoding="utf-8"))
        rows = hook(chosen, Path(a.paths[1]), Path(a.paths[2]) if len(a.paths) > 2
                    else REPO / "src/claude")
        (Path(a.paths[1]) / "hook.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False),
                                                    encoding="utf-8")
        print(f"{len(rows)} point(s) answered; {sum(1 for r in rows if r.get('blocked'))} blocked")
    elif a.action == "build":
        chosen = json.loads(Path(a.paths[0]).read_text(encoding="utf-8"))
        print(json.dumps(build(chosen[int(a.paths[1])], Path(a.paths[2]), Path(a.paths[3]),
                               a.cut, a.no_goal), ensure_ascii=False)[:400])
    elif a.action == "run":
        print(json.dumps(run(Path(a.paths[0]), Path(a.paths[1]), a.model), ensure_ascii=False))
    elif a.action == "batch":
        chosen = json.loads(Path(a.paths[0]).read_text(encoding="utf-8"))
        arms = dict(item.split("=", 1) for item in a.arm)
        only = [int(i) for i in a.only.split(",")] if a.only else None
        batch(chosen, Path(a.paths[1]), {k: Path(v) for k, v in arms.items()}, a.reps, a.jobs,
              only, a.model, a.cut, a.no_goal)
        print(table(Path(a.paths[1])))
    elif a.action == "grade":
        print(json.dumps(grade(Path(a.paths[0])), indent=1, ensure_ascii=False))
    elif a.action == "table":
        print(table(Path(a.paths[0])))
    elif a.action == "static":
        print(json.dumps(static(Path(a.paths[0]), a.bin), indent=1, ensure_ascii=False))
    elif a.action == "clean":
        clean(Path(a.paths[0]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
