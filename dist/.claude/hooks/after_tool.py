#!/usr/bin/env python3
"""Records what a tool call did to the session's turn, in a Siegard project.

The harness runs this on `PostToolUse` over `Bash`, `Skill` and `Agent`, as `hooks/hooks.json`
declares, and the one `Stop` hook reads what it wrote. Two things are recorded, each in the
session's turn record under the repository's git directory (`hooks/turn.py`):

- a `Skill` invocation of a skill whose run ends on `bin/handoff.py --render` marks the turn a
  route, at that instant: «The turn record is what the plugin's `PostToolUse` hook wrote since the
  session's last allowed stop, from the calls the harness hands it and never from the transcript»
  (SPEC-008 R15). It is recorded in every project that declares `siegard.json`, grant or none.
- where the project holds a grant armed by `bin/grant.py --arm`, under any version of the plugin,
  `bin/grant.py`'s `after_tool` reads the call: a command that printed a grant's answer —
  `bin/handoff.py --render` or `bin/grant.py --decide` — records each `take:` and `judge:` as an
  obligation of the session; a `Skill` invocation of the door a `take:` named, or an `Agent` spawn
  of `siegard:door-decider` over a `judge:`, carries it out, one `fulfilled` line of
  `grant-checks.jsonl` that the door guard and the claim read. «Continuation (R16) answers the stop
  of every session, and this requirement records only» (SPEC-011 R12).
- where a grant is armed, `bin/grant.py`'s `note_tool` keeps in this session's state what a grant
  naming no initiative reaches through: «The plugin's `PostToolUse` hook keeps, in each session's
  state, the path `ask.py --record` printed and the initiative the newest route skill invocation or
  render named, each with the instant it was kept; an allowed stop does not clear them.»
  (SPEC-011 R18)

It reads only what the harness hands a hook — the call's input and its response — and never the
session's transcript. It never fails a session and prints nothing: every path out exits 0, and
every failure leaves the record as it was.
"""
from __future__ import annotations

import contextlib
import io
import json
import os
import sys
from pathlib import Path

HOOKS = Path(__file__).resolve().parent
EVENT = "PostToolUse"
TOOLS = ("Bash", "Skill", "Agent", "Task")
GIT_TIMEOUT_SECONDS = 10


def output_of(response) -> str:
    """The text a call answered with: a command's standard output and error, whatever shape the
    harness hands them in."""
    if isinstance(response, dict):
        parts = [response.get(key) for key in ("stdout", "stderr", "output", "content")]
        text = "\n".join(p for p in parts if isinstance(p, str))
        return text or json.dumps(response)
    if isinstance(response, list):
        return "\n".join(item.get("text", "") if isinstance(item, dict) else str(item)
                         for item in response)
    return response if isinstance(response, str) else ""


def main() -> int:
    try:
        record = json.loads(sys.stdin.read() or "{}")
    except (ValueError, OSError):
        return 0
    if not isinstance(record, dict) or record.get("hook_event_name") not in (EVENT, None):
        return 0
    tool, session = record.get("tool_name"), record.get("session_id")
    if tool not in TOOLS or not isinstance(session, str) or not session:
        return 0
    given = record.get("tool_input")
    if not isinstance(given, dict):
        return 0
    if tool == "Bash" and not any(name in str(given.get("command"))
                                  for name in ("grant.py", "handoff.py", "ask.py")):
        return 0
    try:
        where = record.get("cwd")
        start = Path(where) if isinstance(where, str) and where else Path.cwd()
        sys.path.insert(0, str(HOOKS.parent / "bin"))
        sys.path.insert(0, str(HOOKS))
        from project import PROJECT_FILE, toplevel_of
        home = toplevel_of(start, timeout=GIT_TIMEOUT_SECONDS)
        if not (home / PROJECT_FILE).is_file():
            return 0
        with contextlib.redirect_stderr(io.StringIO()):
            import goal
            import grant
            import turn
        siegard_dir = goal.armed_path(home).parent
        if tool == "Skill":
            turn.after_skill(siegard_dir, session, given)
        if grant.live_grant(siegard_dir) is None:
            return 0
        output = output_of(record.get("tool_response"))
        grant.note_tool(siegard_dir, session, tool, given, output)
        if tool == "Bash" and "ask.py" in str(given.get("command")) \
                and "grant.py" not in str(given.get("command")) \
                and "handoff.py" not in str(given.get("command")):
            return 0
        grant.after_tool(siegard_dir, session, tool, given, output, grant.gate_mode(os.environ))
    except (Exception, SystemExit):
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
