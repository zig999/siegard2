#!/usr/bin/env python3
"""Answers a session's stop, in a Siegard project: the grant's continuation first, then the
grant's obligations outside the bound session, then the handoff check.

The harness runs this on `Stop`, as `hooks/hooks.json` declares.

- **Continuation.** Where the project holds a grant and the stop is the bound session's, the stop
  is answered by `bin/grant.py`'s `continuation`: «Only the bound session's stops are answered by
  continuation; a stop of another session is answered as without a grant» (SPEC-011 R16). It
  blocks with the door or the command the next step is — the next step `bin/deliver.py --next`
  answers, decided by the grant — or allows the stop where nothing is left to take, the stop is
  classed, the grant does not hold the door, the turn was opened by the person's message and
  invoked no door, or the same answer came a fourth time running, which pauses continuation. Where
  the project holds no live initiative it blocks until a `met:` line records the words met.
- **Obligations.** Outside the bound session, a stop that left a grant's answer uncarried is
  blocked once, the next stop allowed whatever it holds.
- **The handoff check.** A stop continuation does not answer with a door is held to what
  `bin/handoff.py --check` decides: «Where continuation (SPEC-011 R16) does not answer the stop in
  a project that declares `siegard.json`, the plugin's `Stop` hook reads the event's
  `last_assistant_message` and the session's turn record» (SPEC-008 R15).

A stop while the session still has background work in flight is left alone, uncounted: the
session is waiting to be woken. In the bound session it leaves one line of `grant-checks.jsonl`,
an `allowed` carrying the number of tasks in flight. It never fails a session and never traps one: every path out exits
0, silent in a project that declares no `siegard.json`, and every failure allows the stop.
"""
from __future__ import annotations

import contextlib
import io
import json
import os
import sys
from pathlib import Path

HOOKS = Path(__file__).resolve().parent
EVENT = "Stop"
GIT_TIMEOUT_SECONDS = 10


def settled(session: str, siegard_dir: Path) -> None:
    """An allowed stop clears the session's turn record: «an allowed stop clears the record.»
    (SPEC-008 R15)"""
    try:
        sys.path.insert(0, str(HOOKS))
        import turn
        turn.clear(siegard_dir, session)
    except (Exception, SystemExit):
        return


def main() -> int:
    try:
        record = json.loads(sys.stdin.read() or "{}")
    except (ValueError, OSError):
        record = {}
    if not isinstance(record, dict) or record.get("hook_event_name") not in (EVENT, None):
        return 0
    where = record.get("cwd")
    session = record.get("session_id")
    waiting = record.get("background_tasks")
    try:
        start = Path(where) if isinstance(where, str) and where else Path.cwd()
        if not start.is_dir():
            return 0
        sys.path.insert(0, str(HOOKS.parent / "bin"))
        sys.path.insert(0, str(HOOKS))
        from project import PROJECT_FILE, toplevel_of
        home = toplevel_of(start, timeout=GIT_TIMEOUT_SECONDS)
        if not (home / PROJECT_FILE).is_file():
            return 0
        with contextlib.redirect_stderr(io.StringIO()):
            import goal
            import grant
        siegard_dir = goal.armed_path(home).parent
    except (Exception, SystemExit):
        return 0
    if not isinstance(session, str) or not session:
        return 0
    if isinstance(waiting, list) and waiting:
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                if grant.bound_record(siegard_dir, session)[0] is not None:
                    grant.gate_log(siegard_dir, session, "allowed", grant.gate_mode(os.environ),
                                   reason="background work in flight", background=len(waiting),
                                   **{"class": "in-flight"})
        except (Exception, SystemExit):
            pass
        return 0
    reply: dict = {}
    bound = False
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            bound = grant.bound_record(siegard_dir, session)[0] is not None
            answer = grant.continuation(siegard_dir, session, os.environ) if bound else None
        if answer and answer.get("decision") == "block":
            print(json.dumps(answer))
            return 0
        if answer:
            reply.update(answer)
        if not bound and grant.live_grant(siegard_dir) is not None:
            held = grant.stop_answer(siegard_dir, session, os.environ)
            if held is not None:
                print(json.dumps({**reply, **held}))
                return 0
    except (Exception, SystemExit):
        pass
    try:
        import handoff_stop
        checked = handoff_stop.answer(record, siegard_dir)
    except (Exception, SystemExit):
        checked = None
    if checked is not None:
        reply.update(checked)
    else:
        settled(session, siegard_dir)
    if reply:
        print(json.dumps(reply))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except BaseException:
        raise SystemExit(0)
