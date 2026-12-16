"""One grant, several sessions: «A grant holds for every session of the project: continuation
answers the stop of each, and no session holds the grant apart from another.» (SPEC-011 R16)

Each test arms one grant over the consumer repository `test_grant.py` builds and drives two or three
sessions against it — `hooks/stop.py`, `hooks/next_step.py` and `hooks/after_tool.py` as the harness
runs them, or `grant.continuation`, `grant.note_prompt`, `grant.note_tool` and `grant.after_tool` as
those hooks call them. What each session was answered with is read from the hook's output and from
`grant-checks.jsonl`; what each session holds, from its own state beside the grant.
"""
from __future__ import annotations

import json
import random
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone

import pytest

import grant as grant_script
from test_continuation import (BOUND, HOOKS, TASK, answer, blocked, checks, closed_project,  # noqa: F401
                               log_line, project, ready, set_reach, state_of, stop, bound_session)
from test_grant import gate_dir

OTHER = "other-session"
THIRD = "third-session"
IMPLEMENT = {"skill": "siegard:implement-task", "args": f". target app {TASK}"}


def prompted(project: dict, session: str, prompt: str = "go on") -> None:
    event = {"hook_event_name": "UserPromptSubmit", "session_id": session,
             "cwd": str(project["home"]), "prompt": prompt}
    done = subprocess.run([sys.executable, "-B", str(HOOKS / "next_step.py")],
                          input=json.dumps(event), capture_output=True, text=True)
    assert done.returncode == 0, done.stderr


def invoked(project: dict, session: str, given: dict = IMPLEMENT) -> None:
    """The `PostToolUse` call the harness makes after a session's `Skill` invocation."""
    event = {"hook_event_name": "PostToolUse", "session_id": session, "cwd": str(project["home"]),
             "tool_name": "Skill", "tool_input": given, "tool_response": {}}
    done = subprocess.run([sys.executable, "-B", str(HOOKS / "after_tool.py")],
                          input=json.dumps(event), capture_output=True, text=True)
    assert done.returncode == 0 and done.stdout == "", done


def the_record(project: dict) -> bytes:
    return (gate_dir(project) / "grant.json").read_bytes()


def last_check(project: dict, session: str) -> dict:
    return [line for line in checks(project) if line["session_id"] == session][-1]


# ------------------------------------------------------------------ every session is answered


def test_a_stop_of_any_session_is_answered_by_continuation(project):
    """Each session's first stop is continuation's, the session that armed the grant or not."""
    ready(project, "--doors", "plan-work,implement-task")
    for session in (THIRD, OTHER):
        set_reach(project, session)
    assert blocked(stop(project, OTHER))
    line = last_check(project, OTHER)
    assert line["event"] == "continued" and line["door"] == "/implement-task"
    assert line["task"] == TASK


def test_a_pause_in_one_session_leaves_the_other_continuing(project):
    """A pause is «that session's continuation» paused (SPEC-011 R16): the fourth identical answer
    in one session pauses it alone, and the next session's stop is still continuation's."""
    ready(project, "--doors", "plan-work,implement-task")
    for count in (1, 2, 3):
        assert blocked(stop(project)), count
    assert "continuation paused" in answer(stop(project))["systemMessage"]
    assert state_of(project)["paused"] is not None
    assert state_of(project, OTHER)["paused"] is None
    assert blocked(stop(project, OTHER)), "a pause in another session is not this session's"
    assert answer(stop(project)).get("decision") != "block", "the paused session stays paused"


def test_one_session_s_answers_never_reset_another_s_count(project):
    """The answer count is the session's own: another session's stop, answered or not, leaves it
    where it stood."""
    ready(project, "--doors", "plan-work,implement-task")
    assert blocked(stop(project)) and blocked(stop(project))
    assert state_of(project)["blocks"] == 2
    stop(project, OTHER)
    assert state_of(project)["blocks"] == 2
    assert blocked(stop(project))
    assert state_of(project)["blocks"] == 3


def test_a_pause_survives_an_allowed_stop_and_a_notice(project):
    """The turn record is cleared at every allowed stop; a pause, kept in the session's own state,
    is not, and «a background task's notice is no message of the person's» (SPEC-011 R16) — the
    person's own message alone ends it."""
    ready(project, "--doors", "plan-work,implement-task")
    for _ in range(4):
        stop(project)
    paused = state_of(project)["paused"]
    assert paused is not None
    assert answer(stop(project)).get("decision") != "block"
    prompted(project, BOUND, "<task-notification>\n<task-id>x</task-id>\n</task-notification>")
    assert state_of(project)["paused"] == paused
    assert answer(stop(project)).get("decision") != "block"
    prompted(project, BOUND)
    assert state_of(project)["paused"] is None


def test_a_notice_after_the_person_s_turn_is_continued_in_any_session(project):
    """A turn the person's message opened is allowed once, and the stop after a notice that opens
    no turn is continuation's again, in a session other than the one that armed."""
    ready(project, "--doors", "plan-work,implement-task")
    prompted(project, OTHER)
    assert answer(stop(project, OTHER)).get("decision") != "block"
    assert last_check(project, OTHER)["class"] == "person-turn"
    prompted(project, OTHER, "<task-notification>\n<task-id>y</task-id>\n</task-notification>")
    assert blocked(stop(project, OTHER))


# ------------------------------------------------------------------------------ reach per session


def test_each_session_continues_over_its_own_newest_ask(project):
    """«the ask the session's reach holds» (SPEC-011 R18) names the token each session's stop
    is blocked on, never another session's."""
    closed_project(project)
    set_reach(project, BOUND, ask="siegard/telemetry/ask-20261202T100000Z.md")
    set_reach(project, OTHER, ask="siegard/telemetry/ask-20261202T110000Z.md")
    mine = answer(stop(project))["reason"]
    theirs = answer(stop(project, OTHER))["reason"]
    assert "met: ask-20261202T100000Z — " in mine and "ask-20261202T110000Z" not in mine
    assert "met: ask-20261202T110000Z — " in theirs and "ask-20261202T100000Z" not in theirs


def test_a_session_with_no_reach_continues_over_the_newest_recorded(project):
    """«where the session recorded neither, the reach of the session whose reach was recorded
    last, read as the session's own» (SPEC-011 R18): a session opened after `/clear` goes on where
    the newest stood."""
    closed_project(project)
    set_reach(project, BOUND, ask="siegard/telemetry/ask-20261202T100000Z.md")
    set_reach(project, OTHER, ask="siegard/telemetry/ask-20261202T110000Z.md")
    fresh = answer(stop(project, THIRD))["reason"]
    assert "met: ask-20261202T110000Z — " in fresh
    assert not grant_script.session_path(gate_dir(project), THIRD).is_file() or \
        state_of(project, THIRD)["reach"]["ask"] is None, "the fallback is read, never copied"


# ---------------------------------------------------------------------------------- the claim


def test_a_door_another_session_was_answered_is_not_taken_before_it_is_invoked(project):
    """«A door continuation answered to another session's stop is that session's claim [...]: a
    stop whose answer would take the door is allowed, class `claimed-elsewhere`» (SPEC-011 R10)."""
    ready(project, "--doors", "plan-work,implement-task")
    assert blocked(stop(project))
    done = answer(stop(project, OTHER))
    assert done.get("decision") != "block"
    assert f"claimed by session {BOUND}" in done["systemMessage"]
    line = last_check(project, OTHER)
    assert line["event"] == "allowed" and line["class"] == "claimed-elsewhere"
    assert line["door"] == "/implement-task" and line["task"] == TASK
    assert state_of(project, OTHER)["blocks"] == 0


@pytest.mark.parametrize("ending", ["invocation", "allowed-stop", "new-run"])
def test_a_claim_ends_at_the_claiming_session_s_invocation_or_answer(project, ending):
    """«The claim ends at that session's invocation of the door, at its next answer or allowed
    stop, and at the initiative's next `run:` line» (SPEC-011 R10)."""
    ready(project, "--doors", "plan-work,implement-task")
    assert blocked(stop(project))
    assert answer(stop(project, OTHER)).get("decision") != "block"
    if ending == "invocation":
        invoked(project, BOUND)
        assert last_check(project, BOUND)["event"] == "fulfilled"
    elif ending == "allowed-stop":
        prompted(project, BOUND)
        assert answer(stop(project)).get("decision") != "block"
    else:
        floor = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        while datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") == floor:
            time.sleep(0.05)
        log_line(project, "run: deliver the plan again")
    assert blocked(stop(project, OTHER))
    assert last_check(project, OTHER)["event"] == "continued"


def test_work_in_flight_in_the_claiming_session_keeps_its_claim(project):
    """«no later line of that session but an `in-flight` one» (SPEC-011 R10): a stop the claiming
    session makes while its work runs in the background leaves the claim standing."""
    ready(project, "--doors", "plan-work,implement-task")
    assert blocked(stop(project))
    assert answer(stop(project, background_tasks=[{"id": "b"}])) == {}
    assert last_check(project, BOUND)["class"] == "in-flight"
    assert answer(stop(project, OTHER)).get("decision") != "block"
    assert last_check(project, OTHER)["class"] == "claimed-elsewhere"


# ------------------------------------------------------------------------- the record is armed


def test_the_grant_record_is_byte_identical_after_any_sequence_of_hooks(project):
    """«No hook writes the grant's record» (SPEC-011 R16): prompts, tool calls and stops of three
    sessions leave its bytes as the arming wrote them."""
    ready(project, "--doors", "plan-work,implement-task")
    before = the_record(project)
    for session in (BOUND, OTHER, THIRD):
        prompted(project, session)
        stop(project, session)
        invoked(project, session)
        stop(project, session, background_tasks=[{"id": "b"}])
        stop(project, session)
    assert the_record(project) == before


def test_concurrent_hooks_lose_no_update(project):
    """Three sessions' hooks running at once each leave their own session's state as their own
    events made it, and the record untouched: a session's state is written by that session alone,
    whole."""
    ready(project, "--doors", "plan-work,implement-task")
    before = the_record(project)
    sessions = [f"parallel-{n}" for n in range(3)]
    failures: list[BaseException] = []

    def drive(session: str) -> None:
        try:
            for _ in range(3):
                prompted(project, session)
                invoked(project, session, {"skill": "siegard:plan-work",
                                           "args": f". target app slug {session}-run"})
        except BaseException as failed:  # noqa: BLE001 — reported in the main thread
            failures.append(failed)

    threads = [threading.Thread(target=drive, args=(s,)) for s in sessions]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert failures == []
    for session in sessions:
        raw = json.loads(grant_script.session_path(gate_dir(project), session)
                         .read_text(encoding="utf-8"))
        assert raw["session_id"] == session
        assert raw["person_turn"] is False
        assert raw["reach"]["initiative"] == f"{session}-run"
    assert list((gate_dir(project) / grant_script.SESSION_DIR).glob("*.tmp")) == []
    assert the_record(project) == before


# ------------------------------------------------------------------------------- interleavings


def claims_kept(lines: list[dict]) -> list[str]:
    """Each `continued` line given while another session held the same door over the same task:
    the claim's invariant broken, one entry per breach."""
    last: dict[str, dict] = {}
    broken = []
    for line in lines:
        session = line.get("session_id")
        if line.get("event") == "continued":
            key = (line.get("initiative"), line.get("door"), line.get("task"))
            for other, held in last.items():
                if other != session and held.get("event") == "continued" and \
                        (held.get("initiative"), held.get("door"), held.get("task")) == key:
                    broken.append(f"{session} continued {key} while {other} held it")
        if line.get("event") == "allowed" and line.get("class") == "in-flight":
            continue
        last[session] = line
    return broken


def snapshot(project: dict) -> dict[str, bytes]:
    where = gate_dir(project) / grant_script.SESSION_DIR
    return {path.stem: path.read_bytes() for path in where.glob("*.json")} if where.is_dir() \
        else {}


@pytest.mark.parametrize("seed", [7, 19, 41])
def test_interleaved_sessions_keep_the_invariants(project, seed):
    """Seeded interleavings of prompts, notices, door invocations and stops over three sessions:
    after each event, only the acting session's state changed, the record's bytes did not, and no
    session was continued over a door another session held."""
    ready(project, "--doors", "plan-work,implement-task")
    siegard = gate_dir(project)
    record = the_record(project)
    sessions = [BOUND, OTHER, THIRD]
    chance = random.Random(seed)
    for step in range(18):
        session = chance.choice(sessions)
        event = chance.choice(["prompt", "notice", "invoke", "stop", "stop", "stop"])
        before = snapshot(project)
        if event == "prompt":
            grant_script.note_prompt(siegard, session)
        elif event == "invoke":
            grant_script.note_tool(siegard, session, "Skill", IMPLEMENT, "")
            grant_script.after_tool(siegard, session, "Skill", IMPLEMENT, "")
        elif event == "stop":
            grant_script.continuation(siegard, session, {})
        after = snapshot(project)
        changed = {name for name in set(before) | set(after) if before.get(name) != after.get(name)}
        assert changed <= {session}, (seed, step, event, session, changed)
        assert the_record(project) == record, (seed, step, event)
    assert claims_kept(checks(project)) == [], seed
