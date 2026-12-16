"""Continuation: the plugin's `Stop` hook answers every session's stops from the grant
(SPEC-011 R16, validation 11).

Each test builds the consumer repository `test_grant.py` builds, arms a grant there under a session
the environment names, and drives `hooks/stop.py` as the harness does — a `Stop` event on standard
input — or calls `grant.continuation` and `grant.note_prompt` as the hooks call them. What a stop
was answered with is read from the hook's output and from `grant-checks.jsonl`, one line per answer.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

import goal
import grant as grant_script
from test_grant import (BOUND, SESSION, SLUG, arm as armed_by_the_person, armed, bound_session, commit,  # noqa: F401
                        declare_no_standard, deliver, gate_dir, measure, one_task_plan, project,
                        record_of, review)


def arm(project: dict, *flags: str, person_turn: bool = False, **more):
    """The grant armed as `test_grant.arm` arms it, and the turn that armed it gone: a door's entry
    point was invoked after it, which is what leaves the stop to continuation (SPEC-011 R16).
    `person_turn=True` keeps the arming turn, the person's own message."""
    return armed_by_the_person(project, *flags, person_turn=person_turn, **more)


REPO = Path(__file__).resolve().parent.parent
HOOKS = REPO / "src/claude/hooks"
TASK = "task/checkout/record-order"


def stop(project: dict, session: str = BOUND, env: dict | None = None,
         **more) -> subprocess.CompletedProcess:
    event = {"hook_event_name": "Stop", "session_id": session, "cwd": str(project["home"]),
             "stop_hook_active": False, "last_assistant_message": "Done.", **more}
    environment = {**os.environ, SESSION: session, **(env or {})}
    return subprocess.run([sys.executable, "-B", str(HOOKS / "stop.py")],
                          input=json.dumps(event), capture_output=True, text=True,
                          env=environment)


def answer(done: subprocess.CompletedProcess) -> dict:
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout) if done.stdout.strip() else {}


def blocked(done: subprocess.CompletedProcess) -> bool:
    return answer(done).get("decision") == "block"


def checks(project: dict) -> list[dict]:
    path = gate_dir(project) / grant_script.CHECKS_FILE
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] \
        if path.is_file() else []


def session_start(project: dict, session: str) -> dict:
    event = {"hook_event_name": "SessionStart", "session_id": session, "cwd": str(project["home"])}
    done = subprocess.run([sys.executable, "-B", str(HOOKS / "drift.py")],
                          input=json.dumps(event), capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout) if done.stdout.strip() else {}


def state_of(project: dict, session: str = BOUND) -> dict:
    """A session's state as continuation reads it, under the grant armed now."""
    return grant_script.read_session(gate_dir(project), session,
                                     grant_script.live_grant(gate_dir(project)))


def set_reach(project: dict, session: str = BOUND, **reach: str) -> None:
    """A session's reach, emptied, then holding what `reach` names, kept now."""
    state = state_of(project, session)
    state["reach"] = {"ask": None, "initiative": None, "at": None}
    if reach:
        grant_script.keep_reach(state, **reach)
    grant_script.write_session(gate_dir(project), state)


def reach_now(project: dict, session: str = BOUND) -> dict:
    return grant_script.session_reach(gate_dir(project), state_of(project, session))


def log_line(project: dict, line: str, committed: bool = True) -> None:
    path = project["home"] / "deliveries" / SLUG / "orchestration.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(line + "\n")
    if committed:
        commit(project["home"], f"siegard {SLUG}: log", str(path.relative_to(project["home"])))


def run_opened(project: dict) -> None:
    log_line(project, "run: deliver the plan")


def ready(project: dict, *flags: str) -> None:
    """A project whose doors' checks hold every input, a grant armed by the session BOUND names, and its
    run's log opened, so the next step is the first task's delivery."""
    declare_no_standard(project)
    assert arm(project, *flags).returncode == 0
    run_opened(project)


# ------------------------------------------------------------------ the binding (R16)


def test_arming_opens_a_turn_of_the_person_s_and_its_stop_is_allowed(project):
    """«where the turn was opened by the person's own message and no door's entry point was
    invoked in it, allowed and not counted» (SPEC-011 R16): the invocation that arms the grant is
    that message, so the stop that ends its turn starts nothing."""
    assert arm(project, "--doors", "plan-work,implement-task", person_turn=True).returncode == 0
    assert "session_id" not in record_of(project)
    assert state_of(project)["person_turn"] is True
    assert answer(stop(project)) == {}
    [line] = checks(project)
    assert line["event"] == "allowed" and "invoked no door" in line["reason"]


def test_the_step_after_the_arming_turn_opens_the_run_as_a_command(project):
    """«A step that is no entry point … is printed as its command ready to run; continuation
    hands it as its block reason verbatim» (SPEC-011 R17): once a door's entry point was invoked
    in the turn, the stop is the continuation's."""
    assert arm(project, "--doors", "plan-work,implement-task").returncode == 0
    held = answer(stop(project))
    assert held["decision"] == "block"
    assert "the run's next step, which is no door" in held["reason"]
    assert "deliver.py" in held["reason"] and "--log" in held["reason"] and "run: " in held["reason"]
    assert f"siegard {SLUG}: log" in held["reason"]
    [line] = checks(project)
    assert line["event"] == "step" and line["session_id"] == BOUND and line["mode"] == "enforce"


def test_a_step_command_names_the_target_where_the_project_declares_two(project):
    """«`bin/deliver.py --log <project-root> --slug <slug> --line <text>` … [--target <key>]»
    (SPEC-011 R19): the command a step hands runs at its first try in a project of two targets."""
    manifest = project["home"] / "siegard.json"
    declared = json.loads(manifest.read_text(encoding="utf-8"))
    (project["home"] / "second").mkdir()
    declared["targets"]["second"] = "second"
    manifest.write_text(json.dumps(declared), encoding="utf-8")
    commit(project["home"], "a second target")
    assert arm(project, "--doors", "plan-work,implement-task", "--target", "app").returncode == 0
    reason = answer(stop(project))["reason"]
    command = reason.split("step: ", 1)[1].split("\n", 1)[0].split("   why:")[0].strip()
    assert "--target app" in command
    done = subprocess.run(["bash", "-c", command], capture_output=True, text=True, cwd=project["home"])
    assert done.returncode == 0, done.stdout + done.stderr



def test_a_stop_of_a_session_other_than_the_arming_one_is_answered_by_continuation(project):
    """«A grant holds for every session of the project: continuation answers the stop of each,
    and no session holds the grant apart from another.» (SPEC-011 R16)"""
    ready(project, "--doors", "plan-work,implement-task")
    done = answer(stop(project, "another"))
    assert done.get("decision") == "block" and "/implement-task" in done["reason"]
    [line] = checks(project)
    assert line["event"] == "continued" and line["session_id"] == "another"
    assert "another session" not in json.dumps(session_start(project, "another"))


# ------------------------------------------------------------------- a door (R10, R16)


def test_a_take_blocks_with_the_door_and_the_decided_line_written_first(project):
    """«A `take` or a `judge` is a door the session takes and goes on with, its `decided:` line
    written by the session before the door is invoked» (SPEC-011 R10)."""
    ready(project, "--doors", "plan-work,implement-task")
    held = answer(stop(project))
    assert held["decision"] == "block", held
    reason = held["reason"]
    assert "Write the `decided:` line it prints in the initiative's orchestration log with " \
           "`deliver.py --log`" in reason
    assert reason.index("`decided:` line") < reason.index("invoke the door through the Skill tool")
    assert "Never carry a door's steps by hand" in reason
    assert f"/siegard:implement-task {TASK}" in reason
    assert "decision 1: take: " in reason and reason.rstrip().endswith(")")
    assert f"decided: /implement-task {TASK} — precondition unmet" in reason
    assert f"(grant sha256 {record_of(project)['mark']})" in reason
    assert f"`--target {record_of(project)['target']}`" in reason
    [line] = checks(project)
    assert line["event"] == "continued" and line["door"] == "/implement-task"
    assert line["record_mode"] == "deliver" and line["initiative"] == SLUG


def test_measure_logs_a_continued_door_and_never_blocks(project):
    ready(project, "--doors", "plan-work,implement-task")
    done = stop(project, env={grant_script.GATE_VARIABLE: "measure"})
    assert not blocked(done)
    [line] = checks(project)
    assert line["event"] == "continued" and line["mode"] == "measure"


# --------------------------------------------------------------- allowed stops (R16)


def test_a_door_the_grant_does_not_hold_allows_the_stop(project):
    ready(project, "--doors", "plan-work")
    held = answer(stop(project))
    assert held.get("decision") != "block"
    assert "not in the grant's doors" in held["systemMessage"]
    [line] = checks(project)
    assert line["event"] == "allowed" and "not in the grant's doors" in line["reason"]


def test_a_log_ending_on_a_classed_stop_line_allows_the_stop(project):
    """«where the initiative's log ends on a stop line R4 of SPEC-008 classes» (SPEC-011 R16)."""
    ready(project, "--doors", "plan-work,implement-task")
    log_line(project, "stop: blocking — the task waits on a decision only the person makes")
    measure(project)
    held = answer(stop(project))
    assert held.get("decision") != "block"
    assert "stop: blocking — the task waits" in held["systemMessage"]
    [line] = checks(project)
    assert line["event"] == "allowed" and line["record_mode"] == "stop"
    assert line["class"] == "stop-line" and line["stop_class"] == "blocking"


def test_nothing_left_to_take_allows_the_stop(project):
    """«A stop is allowed where `--next` answers the scope's end with nothing left to take»
    (SPEC-011 R16)."""
    one_task_plan(project)
    declare_no_standard(project)
    assert arm(project, "--doors", "plan-work,implement-task,review-change").returncode == 0
    deliver(project)
    review(project)
    run_opened(project)
    measure(project)
    held = answer(stop(project))
    assert held.get("decision") != "block", held
    assert f"{SLUG}: nothing is left to take" in held["systemMessage"]
    [line] = checks(project)
    assert line["event"] == "allowed" and line["record_mode"] == "end"
    assert line["class"] == "end" and "stop_class" not in line


def test_a_judged_door_met_with_its_budget_spent_allows_the_stop(project):
    """«where ... a judged door meets its budget spent» (SPEC-011 R16), read from the newest render
    the session kept since its last stop (R10), which hands two open doors to a grant of budget 0."""
    ready(project, "--doors", "plan-work,implement-task,reconcile")
    import time
    sys.path.insert(0, str(HOOKS))
    import turn
    turn.after_skill(gate_dir(project), BOUND, {"skill": "siegard:implement-task"},
                     now=time.time() - 5)
    kept = gate_dir(project) / "handoff" / "20991231T000000Z-implement-task.json"
    kept.parent.mkdir(parents=True, exist_ok=True)
    record = {"contract_version": "handoff/1", "kind": "decision",
              "state_from": {"script": "progress.py", "slug": SLUG},
              "report": str(project["home"] / "r.md"),
              "decisions": [{"ask": "next?", "if_none": "nothing runs",
                             "recommended": {"reply_word": "a", "door": "plan", "why": "w",
                                             "reverses_if": "r", "entry": "/plan-work",
                                             "check": {"answer": "accepts"}},
                             "others": [{"reply_word": "b", "what_it_does": "reconcile",
                                         "entry": "/reconcile", "check": {"answer": "accepts"}}]}]}
    kept.write_text(json.dumps(record), encoding="utf-8")
    held = answer(stop(project))
    assert held.get("decision") != "block", held
    assert "budget" in held.get("systemMessage", "") and "spent" in held.get("systemMessage", "")


def carried_out(project: dict, door: str = "implement-task") -> None:
    """The line `grant.after_tool` writes when a `take:` the grant printed has its door's entry
    point invoked."""
    grant_script.gate_log(gate_dir(project), BOUND, "fulfilled", "enforce",
                          lines=[f"decision 1: take: /{door}"])


def decided_line(project: dict) -> None:
    mark = record_of(project)["mark"]
    log_line(project, f"decided: /implement-task {TASK} — precondition unmet — the handoff hands no other "
                      f"door and its own check accepted (grant sha256 {mark})")


def test_the_same_door_over_the_same_task_in_the_same_mode_is_taken_once_in_a_run(project):
    """«where ... the same door over the same task in the same mode was taken in the run and carried
    out» the stop is allowed (SPEC-011 R16, R20): the take's door was invoked, so the run holds it."""
    ready(project, "--doors", "plan-work,implement-task")
    decided_line(project)
    carried_out(project)
    held = answer(stop(project))
    assert held.get("decision") != "block", held
    assert checks(project)[-1]["event"] == "allowed"


def outside_task_stop(project: dict) -> None:
    """A delivery that stopped: its work in progress committed, then the `outside-task` stop line."""
    (project["home"] / "wip.txt").write_text("partial\n", encoding="utf-8")
    commit(project["home"], f"implement-task {SLUG}: wip {TASK}", "wip.txt")
    log_line(project, "stop: outside-task — the build is red over a tree the delivery left unchanged")


def plan_work_record(project: dict) -> dict:
    door = {"reply_word": "1", "entry": "/plan-work", "what_it_does": "correct the red outside the task",
            "invocation": f"/siegard:plan-work {project['home']} slug {SLUG} — the red run, by path",
            "check": {"answer": "accepts"}}
    return {"kind": "decision", "slug": SLUG, "mode": "deliver",
            "decisions": [{"ask": "go on", "recommended": door, "others": []}]}


def test_the_corrective_door_an_outside_task_stop_hands_is_keyed_on_the_stopped_task(project):
    """«A door's once-ness is held per door, task and mode» (SPEC-011 R20): the `/plan-work` that
    answers an `outside-task` stop is `/plan-work <the stopped task> (outside-task)`, read from the
    work-in-progress commit on disk, so the run's first `/plan-work` is never the same door."""
    ready(project, "--doors", "plan-work,implement-task")
    outside_task_stop(project)
    lines, _ = grant_script.decide(project["home"], plan_work_record(project), SLUG, BOUND)
    decided = next(line.strip() for line in lines if line.strip().startswith("decided: "))
    assert decided.startswith(f"decided: /plan-work {TASK} (outside-task) — "), decided
    fields = goal.resolve(project["home"], None)
    assert grant_script.outside_task_subject(fields, SLUG) == TASK


def test_a_plan_work_door_over_a_log_that_ends_on_no_outside_task_stop_keeps_its_own_label(project):
    ready(project, "--doors", "plan-work,implement-task")
    (project["home"] / "wip.txt").write_text("partial\n", encoding="utf-8")
    commit(project["home"], f"implement-task {SLUG}: wip {TASK}", "wip.txt")
    log_line(project, "stop: blocking — every task without a record waits on something")
    lines, _ = grant_script.decide(project["home"], plan_work_record(project), SLUG, BOUND)
    decided = next(line.strip() for line in lines if line.strip().startswith("decided: "))
    assert decided.startswith("decided: /plan-work — "), decided


def test_a_take_whose_door_was_never_invoked_is_answered_again_and_not_allowed(project):
    """«a derived take counts as taken once its door's entry point was invoked in the run» (SPEC-011
    R10): a `decided:` line with no invocation after it is a take left uncarried, and the stop it
    leaves is answered with that take, never allowed as already taken."""
    ready(project, "--doors", "plan-work,implement-task")
    decided_line(project)
    held = answer(stop(project))
    assert held.get("decision") == "block", held
    assert "/implement-task" in held["reason"]
    assert checks(project)[-1]["event"] == "continued"


def test_an_invocation_carries_out_one_line_and_a_second_line_of_the_door_is_left_uncarried(project):
    """The first lines of a door, in order, are as many as its entry point was invoked: a second
    `decided:` line over the door, written after one invocation, is a take left uncarried."""
    ready(project, "--doors", "plan-work,implement-task")
    mark = record_of(project)["mark"]
    log_line(project, f"decided: /implement-task task/checkout/other — precondition unmet — the handoff "
                      f"hands no other door and its own check accepted (grant sha256 {mark})")
    carried_out(project)
    decided_line(project)
    held = answer(stop(project))
    assert held.get("decision") == "block", held


def test_a_judged_line_counts_as_written_whatever_the_invocations(project):
    """A judged take is followed by the decider's spawn, never by a line of `grant-checks.jsonl`
    naming the door: the line counts as written, as the budget counts it."""
    ready(project, "--doors", "plan-work,implement-task")
    mark = record_of(project)["mark"]
    log_line(project, f"decided: /implement-task {TASK} — keeps the route — the one door the ask names "
                      f"(grant sha256 {mark})")
    held = answer(stop(project))
    assert held.get("decision") != "block", held
    assert checks(project)[-1]["event"] == "allowed"


def test_a_door_taken_in_an_earlier_run_is_taken_again_in_a_later_one(project):
    """«The same door over the same task in the same mode is taken once in a run» (SPEC-011 R10):
    the run opens at its newest `run:` line, so a later run takes the door again."""
    ready(project, "--doors", "plan-work,implement-task")
    decided_line(project)
    carried_out(project)
    assert answer(stop(project)).get("decision") != "block"
    log_line(project, "run: deliver again, after the cause was fixed")
    held = answer(stop(project))
    assert held.get("decision") == "block", held
    assert f"/implement-task" in held["reason"]


# ---------------------------------------------------------- the person's turn (R16)


def test_the_turn_the_person_s_message_opened_is_allowed_and_not_counted(project):
    """«where the turn was opened by the person's own message and no door's entry point was invoked
    in it, allowed and not counted» (SPEC-011 R16)."""
    ready(project, "--doors", "plan-work,implement-task")
    assert blocked(stop(project))
    counted = state_of(project)
    grant_script.note_prompt(gate_dir(project), BOUND)
    assert state_of(project)["person_turn"] is True
    done = answer(stop(project))
    assert done.get("decision") != "block"
    held = state_of(project)
    assert held["person_turn"] is False and held["blocks"] == 0
    assert checks(project)[-1]["event"] == "allowed"
    assert "person's message" in checks(project)[-1]["reason"]
    assert counted["blocks"] == 1
    assert blocked(stop(project))


def test_a_door_invoked_in_the_person_s_turn_makes_it_one_continuation_answers(project):
    ready(project, "--doors", "plan-work,implement-task")
    grant_script.note_prompt(gate_dir(project), BOUND)
    grant_script.note_tool(gate_dir(project), BOUND, "Skill",
                           {"skill": "siegard:implement-task", "args": TASK}, "")
    assert state_of(project)["person_turn"] is False
    assert blocked(stop(project))


def test_the_user_prompt_hook_records_the_person_s_message_in_the_session_s_state(project):
    ready(project, "--doors", "plan-work,implement-task")
    event = {"hook_event_name": "UserPromptSubmit", "session_id": BOUND,
             "cwd": str(project["home"]), "prompt": "go on"}
    done = subprocess.run([sys.executable, "-B", str(HOOKS / "next_step.py")],
                          input=json.dumps(event), capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    assert state_of(project)["person_turn"] is True


def test_the_person_s_message_opens_a_turn_in_its_own_session_only(project):
    """«A message the person types in a session, recorded by the plugin's `UserPromptSubmit`
    hook, opens that session's turn as the person's and ends that session's pause» (SPEC-011
    R16): another session's turn stays continuation's."""
    ready(project, "--doors", "plan-work,implement-task")
    event = {"hook_event_name": "UserPromptSubmit", "session_id": "another",
             "cwd": str(project["home"]), "prompt": "go on"}
    done = subprocess.run([sys.executable, "-B", str(HOOKS / "next_step.py")],
                          input=json.dumps(event), capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    assert state_of(project, "another")["person_turn"] is True
    assert state_of(project)["person_turn"] is False
    assert "session_id" not in record_of(project)
    assert blocked(stop(project))
    assert [line["event"] for line in checks(project)] == ["continued"]


def test_a_notice_in_another_session_opens_no_turn_there(project):
    """«a background task's notice is no message of the person's» (SPEC-011 R16)."""
    ready(project, "--doors", "plan-work,implement-task")
    event = {"hook_event_name": "UserPromptSubmit", "session_id": "another",
             "cwd": str(project["home"]),
             "prompt": "<task-notification>\n<task-id>x</task-id>\n</task-notification>"}
    subprocess.run([sys.executable, "-B", str(HOOKS / "next_step.py")],
                   input=json.dumps(event), capture_output=True, text=True)
    assert state_of(project, "another")["person_turn"] is False
    assert checks(project) == []


# ------------------------------------------------------------------- the pause (R16)


def test_the_fourth_identical_answer_pauses_and_the_person_s_message_ends_the_pause(project):
    """«where the same answer comes a fourth time running with nothing a check could see changed,
    which pauses continuation until the instant of the person's next message» (SPEC-011 R16)."""
    ready(project, "--doors", "plan-work,implement-task")
    for count in (1, 2, 3):
        assert blocked(stop(project)), count
        assert state_of(project)["blocks"] == count
    fourth = answer(stop(project))
    assert fourth.get("decision") != "block"
    assert "continuation paused" in fourth["systemMessage"]
    assert state_of(project)["paused"] is not None
    assert [line["event"] for line in checks(project)] == ["continued"] * 3 + ["paused"]
    assert answer(stop(project)).get("decision") != "block"
    grant_script.note_prompt(gate_dir(project), BOUND)
    held = state_of(project)
    assert held["paused"] is None and held["blocks"] == 0 and held["last_answer"] is None
    assert answer(stop(project)).get("decision") != "block"
    assert blocked(stop(project))


# --------------------------------------------------- background work, failures (R16)


def test_a_stop_with_background_work_in_flight_is_allowed_and_not_counted(project):
    ready(project, "--doors", "plan-work,implement-task")
    before = record_of(project)
    done = stop(project, background_tasks=[{"id": "b1"}])
    assert answer(done) == {}
    assert record_of(project) == before
    [line] = checks(project)
    assert line["event"] == "allowed" and line["reason"] == "background work in flight"
    assert line["background"] == 1 and line["session_id"] == BOUND
    assert line["class"] == "in-flight"
    assert blocked(stop(project))


def test_background_work_in_any_session_leaves_its_line(project):
    """«A stop while the session holds background work in flight is allowed and not counted, one
    line of `grant-checks.jsonl` carrying the number of tasks in flight» (SPEC-011 R16), in
    whichever session it is."""
    ready(project, "--doors", "plan-work,implement-task")
    assert answer(stop(project, session="another-session", background_tasks=[{"id": "b1"}])) == {}
    [line] = checks(project)
    assert line["session_id"] == "another-session" and line["class"] == "in-flight"
    assert line["background"] == 1


def test_a_failure_of_the_hook_allows_the_stop(project):
    """«a failure of the hook allows the stop» (SPEC-011 R16): a grant whose project no longer
    resolves."""
    ready(project, "--doors", "plan-work,implement-task")
    held = record_of(project)
    armed(project).write_text(json.dumps({**held, "project_root": "/nowhere/at/all"}),
                              encoding="utf-8")
    assert not blocked(stop(project))
    [line] = checks(project)
    assert line["event"] == "allowed" and line["reason"].startswith("cannot answer")


def test_an_unreadable_grant_record_allows_the_stop_silently(project):
    ready(project, "--doors", "plan-work,implement-task")
    armed(project).write_text("{not json", encoding="utf-8")
    assert not blocked(stop(project))


@pytest.mark.parametrize("stdin", ["", "not json", "[1]", json.dumps({"hook_event_name": "Stop"})])
def test_a_malformed_stop_event_allows_the_stop(project, stdin):
    assert arm(project, "--doors", "plan-work").returncode == 0
    done = subprocess.run([sys.executable, "-B", str(HOOKS / "stop.py")], input=stdin,
                          capture_output=True, text=True, cwd=project["home"])
    assert done.returncode == 0 and "block" not in done.stdout


# --------------------------------------------------------------- the log (R16)


def test_each_answer_is_one_line_of_grant_checks_with_session_digest_door_and_mode(project):
    """«Each answer — a door continued, a step handed, a stop allowed with its reason, a pause — is
    one line of `grant-checks.jsonl` with the session, the record's digest, the door, the task and
    the mode.» (SPEC-011 R16)"""
    assert arm(project, "--doors", "plan-work,implement-task").returncode == 0
    declare_no_standard(project)
    stop(project)
    run_opened(project)
    stop(project)
    grant_script.note_prompt(gate_dir(project), BOUND)
    stop(project)
    lines = checks(project)
    assert [line["event"] for line in lines] == ["step", "continued", "allowed"]
    assert all(line["session_id"] == BOUND and line["mode"] == "enforce" for line in lines)
    assert lines[1]["door"] == "/implement-task" and lines[1]["digest"]
    assert lines[1].get("task") == TASK, lines[1]


# -------------------------------------------- records of another contract at the start (R3)


def test_a_grant_armed_1_and_a_goal_are_ended_at_the_session_start_in_one_line(project):
    """«At a session's start the plugin ends a record of another contract — a `grant-armed/1` grant
    as `contract`, a goal armed through the framework as `major` — in its ended log, and says so in
    one line naming `/siegard-grant`» (SPEC-011 R3)."""
    siegard = gate_dir(project)
    siegard.mkdir(parents=True, exist_ok=True)
    (siegard / "grant.json").write_text(json.dumps({"contract": "grant-armed/1", "slug": SLUG,
                                                    "mark": "1" * 16}), encoding="utf-8")
    (siegard / "goal.json").write_text(json.dumps({"contract": goal.ARMED_CONTRACT, "slug": SLUG}),
                                       encoding="utf-8")
    started = session_start(project, BOUND)
    said = started["systemMessage"]
    assert "/siegard-grant" in said and "grant-armed/1" in said and SLUG in said
    assert [line for line in said.splitlines() if "/siegard-grant" in line and "goal" in line]
    assert not (siegard / "grant.json").exists() and not (siegard / "goal.json").exists()
    grants = [json.loads(x) for x in (siegard / "grants-ended.jsonl").read_text().splitlines()]
    goals = [json.loads(x) for x in (siegard / "goals-ended.jsonl").read_text().splitlines()]
    assert [g["ended"] for g in grants] == ["contract"] and [g["ended"] for g in goals] == ["major"]
    assert "Siegard ended" not in json.dumps(session_start(project, BOUND))


def test_a_stop_the_harness_marks_as_already_continued_is_still_answered(project):
    """The harness marks every stop after a hook's first block `stop_hook_active`, a tool call in
    between notwithstanding (read on 2026-11-28 in two `claude -p` runs); continuation never reads
    it as the end of the chain — what bounds the chain is R16's pause."""
    ready(project, "--doors", "plan-work,implement-task")
    assert blocked(stop(project, stop_hook_active=True))


def test_a_route_skill_invocation_naming_a_slug_is_the_reach(project):
    """«else over the initiative the session's newest route skill invocation or kept render
    named» (SPEC-011 R18): a `/plan-work … slug <slug>` the session invoked is kept in
    its state."""
    ready(project, "--doors", "plan-work,implement-task")
    grant_script.note_tool(gate_dir(project), BOUND, "Skill",
                           {"skill": "siegard:plan-work", "args": f". target backend slug {SLUG} — x"},
                           "")
    assert state_of(project)["reach"]["initiative"] == SLUG


def test_the_one_live_initiative_is_the_reach_of_a_grant_naming_none(project):
    """«else over the one live initiative where the project holds exactly one» (SPEC-011 R18)."""
    ready(project, "--doors", "plan-work,implement-task")
    assert reach_now(project)["ask"] is None and reach_now(project)["initiative"] is None
    assert blocked(stop(project))


def test_a_render_of_an_earlier_turn_is_never_read_again(project):
    """«it reads the newest render the session kept since its last stop» (SPEC-011 R10): with no
    rendering skill invoked in this turn, a render kept earlier is not this stop's, and the next
    step is read instead."""
    ready(project, "--doors", "plan-work,implement-task")
    kept = gate_dir(project) / "handoff" / "20991231T000000Z-review-change.json"
    kept.parent.mkdir(parents=True, exist_ok=True)
    kept.write_text(json.dumps({"kind": "report", "state_from": {"slug": SLUG}}), encoding="utf-8")
    assert blocked(stop(project))


def test_a_reconcile_slug_is_never_the_reach(project):
    """A `/reconcile` invocation's slug names a reconciliation, never an initiative."""
    ready(project, "--doors", "plan-work,implement-task")
    grant_script.note_tool(gate_dir(project), BOUND, "Skill",
                           {"skill": "siegard:reconcile", "args": ". --slug reconcile-1 --file a"},
                           "")
    assert state_of(project)["reach"]["initiative"] is None


def test_a_slug_a_sentence_ends_on_is_named_without_the_period(project):
    """«over the initiative the session's newest route skill invocation or kept render
    named» (SPEC-011 R18): a slug is `[a-z0-9]` words joined by hyphens, so the period, comma or
    parenthesis that ends the sentence naming it is no part of it, and a token that is no slug
    names none."""
    ready(project, "--doors", "plan-work,implement-task")
    for command, slug in (("handoff.py --render --slug some-slug. --target backend", "some-slug"),
                          ("handoff.py --render --slug some-slug, --target backend", "some-slug"),
                          ("handoff.py --render --slug some_slug --target backend", None),
                          ("handoff.py --render --slug some.slug --target backend", None)):
        set_reach(project)
        grant_script.note_tool(gate_dir(project), BOUND, "Bash", {"command": command}, "")
        assert state_of(project)["reach"]["initiative"] == slug, command
    grant_script.note_tool(gate_dir(project), BOUND, "Skill",
                           {"skill": "siegard:plan-work", "args": "go over slug other-slug."}, "")
    assert state_of(project)["reach"]["initiative"] == "other-slug"


def test_a_reach_stored_with_a_period_is_read_without_it(project):
    """A reach recorded with the period a sentence ended on is the initiative it names, and an
    initiative the project does not hold yet stays reachable where no `closure.md` closes it
    (SPEC-011 R18)."""
    declare_no_standard(project)
    assert arm(project, "--doors", "plan-work,implement-task", slug=None).returncode == 0
    set_reach(project, initiative="analysed-but-unplanned.")
    fields = goal.resolve(project["home"], None)
    assert grant_script.reach_of(fields, record_of(project), reach_now(project)) == "analysed-but-unplanned"


def test_a_background_task_s_notice_opens_no_turn_of_the_person_s(project):
    """A notice the harness writes in the person's role is no message of the person's: it neither
    ends a pause nor opens a turn continuation leaves alone (SPEC-011 R16)."""
    ready(project, "--doors", "plan-work,implement-task")
    notice = ("<task-notification><task-id>x</task-id><status>completed</status>"
              "<summary>Background command done</summary></task-notification>")
    event = {"hook_event_name": "UserPromptSubmit", "session_id": BOUND,
             "cwd": str(project["home"]), "prompt": notice}
    subprocess.run([sys.executable, "-B", str(HOOKS / "next_step.py")], input=json.dumps(event),
                   capture_output=True, text=True)
    assert state_of(project)["person_turn"] is False
    event["prompt"] = "pode seguir"
    subprocess.run([sys.executable, "-B", str(HOOKS / "next_step.py")], input=json.dumps(event),
                   capture_output=True, text=True)
    assert state_of(project)["person_turn"] is True


def test_an_initiative_a_route_named_before_it_holds_a_plan_is_still_the_reach(project):
    """«else over the initiative the session's newest route skill invocation or kept render
    named» (SPEC-011 R18): an `/analyse` over a new slug names an initiative whose plan is next, so
    it is reached while no `closure.md` closes it."""
    declare_no_standard(project)
    assert arm(project, "--doors", "plan-work,implement-task", slug=None).returncode == 0
    set_reach(project, initiative="analysed-but-unplanned")
    fields = goal.resolve(project["home"], None)
    assert grant_script.reach_of(fields, record_of(project), reach_now(project)) == "analysed-but-unplanned"


def test_a_closed_initiative_a_route_named_is_never_the_reach(project):
    declare_no_standard(project)
    assert arm(project, "--doors", "plan-work,implement-task", slug=None).returncode == 0
    work = project["home"] / "plans" / "finished-run"
    work.mkdir(parents=True)
    (work / "closure.md").write_text("closed\n", encoding="utf-8")
    set_reach(project, initiative="finished-run")
    fields = goal.resolve(project["home"], None)
    assert grant_script.reach_of(fields, record_of(project), reach_now(project)) != "finished-run"


# ------------------------------------------------------------------ the project's continuation (R18)


def closed_project(project: dict, *flags: str) -> None:
    """A grant naming no initiative over a project whose one initiative holds its `closure.md`,
    committed: no live initiative remains."""
    declare_no_standard(project)
    assert arm(project, "--doors", "analyse,plan-work", *flags, slug=None).returncode == 0
    closure = project["home"] / "plans" / SLUG / "closure.md"
    closure.write_text("closed\n", encoding="utf-8")
    commit(project["home"], f"plan-work {SLUG}: close", str(closure.relative_to(project["home"])))


def project_log(project: dict, line: str) -> None:
    path = project["home"] / "deliveries" / "orchestration.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(f"- {line}\n")


def test_a_project_with_no_live_initiative_blocks_the_stop_and_names_the_command(project):
    """«the stop is not allowed for want of one: the continuation blocks it, its reason naming the
    recorded ask and the command that records the words met» (SPEC-011 R18)."""
    closed_project(project)
    done = answer(stop(project))
    assert done.get("decision") == "block"
    mark = record_of(project)["mark"]
    reason = done["reason"]
    assert "holds no live initiative" in reason and f"met: {mark} — " in reason
    assert "deliver.py" in reason and "--log" in reason and "--slug" not in reason
    [line] = checks(project)
    assert line["event"] == "continued" and line["token"] == mark


def test_the_token_is_the_newest_recorded_ask_without_its_extension(project):
    """«The `<token>` is the file name of the newest recorded ask without its extension»
    (SPEC-011 R18)."""
    closed_project(project)
    set_reach(project, ask="siegard/telemetry/ask-20261202T135935Z.md")
    reason = answer(stop(project))["reason"]
    assert "met: ask-20261202T135935Z — " in reason
    assert "siegard/telemetry/ask-20261202T135935Z.md" in reason


def test_a_met_line_naming_the_token_allows_the_stop_and_another_token_allows_nothing(project):
    """«A stop is allowed where that log holds, on disk, a `met:` line naming the token, and a
    `met:` line naming another token allows nothing» (SPEC-011 R18)."""
    closed_project(project)
    token = record_of(project)["mark"]
    project_log(project, "met: ask-19700101T000000Z — an earlier ask, delivered")
    assert blocked(stop(project))
    project_log(project, f"met: {token} — the words asked for the plan; it is delivered")
    assert answer(stop(project)).get("decision") != "block"
    assert checks(project)[-1]["reason"] == "the recorded words are met"


def test_the_same_project_block_a_fourth_time_pauses_continuation(project):
    """«the same answer a fourth time running with nothing a check could see changed pauses
    continuation until the person's next message» (SPEC-011 R18)."""
    closed_project(project)
    outcomes = [blocked(stop(project)) for _ in range(goal.PAUSE_AFTER + 1)]
    assert outcomes == [True] * goal.PAUSE_AFTER + [False]
    assert checks(project)[-1]["event"] == "paused"


def test_of_several_live_initiatives_the_first_in_slug_order_is_the_reach(project):
    """«where the project holds several and none of these names one, the first in slug order»
    (SPEC-011 R18)."""
    declare_no_standard(project)
    assert arm(project, "--doors", "plan-work,implement-task", slug=None).returncode == 0
    other = project["home"] / "plans" / "aaa-second"
    other.mkdir(parents=True)
    (other / "plan.json").write_text("{}", encoding="utf-8")
    fields = goal.resolve(project["home"], None)
    assert grant_script.reach_of(fields, record_of(project), reach_now(project)) == "aaa-second"


def test_an_unrendered_decision_under_a_grant_is_answered_by_continuation(project):
    """«A stop that hands a decision with no render printed since the session's last stop is
    answered by continuation (R10) where the project holds an armed grant» (SPEC-011 R13): the
    door is continuation's, and the handoff check logs nothing of it."""
    ready(project, "--doors", "plan-work,implement-task")
    handed = ("The plan is ready and its one task waits.\n\n"
              "- **Recommended** `deliver`: /implement-task over the late fee. It is the only "
              "task. It would change if you want the plan changed first.\n\nReply with the word.")
    done = answer(stop(project, last_assistant_message=handed,
                       env={"SIEGARD_HANDOFF_STOP": "enforce"}))
    assert done.get("decision") == "block"
    assert done["reason"].startswith("The grant's continuation answers this stop")
    assert not (gate_dir(project) / "handoff-checks.jsonl").exists()
