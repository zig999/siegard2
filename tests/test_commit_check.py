"""The commit hook holds every door line a commit adds to an orchestration log to its form.

«A `git commit` a session runs in a project that declares `siegard.json` is refused by the
plugin's `PreToolUse` hook where a line it adds to an orchestration log opens with `decided:` or
`recommended:` and is not of the form R5 and R7 state with a criterion R2 names, or opens with
`decided:` over a judged criterion while no grant armed through the framework names that log's
initiative or names none.» (SPEC-006 R12) These tests are Validation item 8 of SPEC-006, over fixture
repositories: what refuses, what goes ahead, what is never read, and that the hook never fails a
session.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
HOOK = REPO / "src/claude/hooks/commit_check.py"
SLUG = "run-one"
LOG = f"deliveries/{SLUG}/orchestration.md"
DECLARED = {"specification_root": "specification", "targets": {"app": "target"},
            "work_root": "plans", "delivery_root": "deliveries", "telemetry_root": "telemetry",
            "standard": None}
MALFORMED = "- decided: skip the task for now (delegated decision 1 of 5) — cost"
JUDGED = "- decided: /plan-work over run-one — costs less — twenty re-deliveries"
DERIVED = "- decided: /plan-work over run-one — already done — the task holds a record"
RECOMMENDED = "- recommended: /review-change over run-one — keeps the route — every task delivered"


def git(home: Path, *args: str) -> str:
    done = subprocess.run(["git", "-C", str(home), "-c", "user.name=t", "-c", "user.email=t@t",
                           *args], capture_output=True, text=True, check=True)
    return done.stdout


@pytest.fixture
def home(tmp_path: Path) -> Path:
    home = tmp_path / "consumer"
    (home / "deliveries" / SLUG).mkdir(parents=True)
    for root in ("target", "specification", "plans"):
        (home / root).mkdir()
    git(home.parent, "init", "-q", str(home))
    (home / "siegard.json").write_text(json.dumps(DECLARED), encoding="utf-8")
    (home / LOG).write_text("- plan: /plan-work over run-one — commit abc1234\n", encoding="utf-8")
    git(home, "add", "-A")
    git(home, "commit", "-q", "-m", "init")
    return home


def append(home: Path, line: str, log: str = LOG) -> None:
    path = home / log
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as out:
        out.write(line + "\n")


def grant_record(slug: str | None, **changed) -> dict:
    """A record of the contract `grant.py` reads, every field the schema requires present."""
    record = {"contract": "grant-armed/2", "project_root": ".", "slug": slug, "target": "app",
              "doors": ["analyse", "plan-work", "implement-task", "review-change", "reconcile"],
              "budget": 3, "commits": False, "close": False, "correct": None, "criterion": None,
              "words": {"path": "telemetry/asks/grant.md", "sha256": "0123456789abcdef"},
              "version": "6.0.0", "since": "0000000", "armed_at": "2026-11-28T00:00:00Z",
              "mark": "fedcba9876543210", "untouched": [], "session_id": "s-one", "blocks": 0,
              "last_answer": None, "paused": None, "person_turn": False,
              "reach": {"ask": None, "initiative": None}}
    record.update(changed)
    return record


def grant(home: Path, slug: str | None, **changed) -> None:
    (home / ".git" / "siegard").mkdir(exist_ok=True)
    (home / ".git" / "siegard" / "grant.json").write_text(
        json.dumps(grant_record(slug, **changed)), encoding="utf-8")


def test_the_fixture_grant_is_a_record_the_schema_admits():
    from jsonschema import Draft202012Validator
    schema = json.loads((REPO / "src/claude/schemas/grant.json").read_text(encoding="utf-8"))
    errors = list(Draft202012Validator(schema).iter_errors(grant_record(SLUG)))
    assert not errors, [error.message for error in errors]


def hook(home: Path, command: str, **changed) -> subprocess.CompletedProcess:
    event = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": str(home),
             "tool_input": {"command": command}, **changed}
    return subprocess.run([sys.executable, "-B", str(HOOK)], input=json.dumps(event),
                          capture_output=True, text=True)


def refused(done: subprocess.CompletedProcess) -> str:
    assert done.returncode == 0, done.stderr
    out = json.loads(done.stdout)["hookSpecificOutput"]
    assert out["hookEventName"] == "PreToolUse" and out["permissionDecision"] == "deny"
    return out["permissionDecisionReason"]


def allowed(done: subprocess.CompletedProcess) -> None:
    assert done.returncode == 0 and done.stdout == "" and done.stderr == "", done


def test_the_hook_is_declared_for_bash_and_is_executable():
    declared = json.loads((HOOK.parent / "hooks.json").read_text(encoding="utf-8"))["hooks"]
    shell = [group for group in declared["PreToolUse"] if group["matcher"] == "Bash"]
    assert len(shell) == 1, "one Bash group runs every hook that reads a command"
    assert shell[0]["hooks"][0] == {
        "type": "command", "command": 'python3 "${CLAUDE_PLUGIN_ROOT}/hooks/commit_check.py"'}
    assert os.access(HOOK, os.X_OK)


@pytest.mark.parametrize("command", [f"git add {LOG} && git commit -m x",
                                     f"git commit -m x -- deliveries/{SLUG}",
                                     "git commit -am 'siegard run-one: x'",
                                     "git add -A && git commit -m x",
                                     f"cd sub && git -C .. commit -m x -- {LOG}"])
def test_a_line_out_of_form_is_refused_with_the_line_named(home, command):
    (home / "sub").mkdir()
    append(home, MALFORMED)
    reason = refused(hook(home, command))
    assert "decided: skip the task for now (delegated decision 1 of 5) — cost" in reason
    assert "costs less" in reason and str(home / LOG) in reason


def test_a_line_already_staged_is_read_without_a_path_named(home):
    append(home, MALFORMED)
    git(home, "add", LOG)
    assert "delegated decision" in refused(hook(home, "git commit -m 'siegard run-one: x'"))


def test_a_recommendation_out_of_form_is_refused(home):
    append(home, "- recommended: rerun the suite — infrastructure failing twice — two timeouts")
    assert "recommended: rerun the suite" in refused(hook(home, "git commit -am x"))


def test_a_judged_door_with_no_grant_armed_is_refused(home):
    append(home, JUDGED)
    reason = refused(hook(home, "git commit -am x"))
    assert "a judged door, and no grant is armed" in reason
    assert "/siegard-grant" in reason


@pytest.mark.parametrize("record", [{"contract": "grant-armed/1", "slug": SLUG, "routes": True},
                                    {"slug": SLUG}])
def test_a_judged_door_under_a_record_of_another_contract_is_refused(home, record):
    """«A record of another contract than `grant-armed/2` is no grant» (SPEC-011 R2)."""
    (home / ".git" / "siegard").mkdir(exist_ok=True)
    (home / ".git" / "siegard" / "grant.json").write_text(json.dumps(record), encoding="utf-8")
    append(home, JUDGED)
    assert "a judged door, and no grant is armed" in refused(hook(home, "git commit -am x"))


def test_a_judged_door_under_a_grant_armed_for_its_initiative_goes_ahead(home):
    """«a line over a rung of the ladder is taken where a grant names the log's initiative or
    names none» (SPEC-011 R6)"""
    grant(home, SLUG)
    append(home, JUDGED)
    allowed(hook(home, "git commit -am x"))


def test_a_judged_door_under_a_grant_armed_for_another_initiative_is_refused(home):
    grant(home, "another-run")
    append(home, JUDGED)
    assert "the armed grant names another-run, not run-one" in refused(
        hook(home, "git commit -am x"))


@pytest.mark.parametrize("line", [DERIVED, RECOMMENDED, "- deliver task/a: implemented and proved",
                                  "- Slug derived from the ask: run-one; target decided: app",
                                  "`decided: /implement-task over a — precondition unmet — gone`"])
def test_a_derived_door_or_a_line_that_is_no_door_line_goes_ahead(home, line):
    append(home, line)
    allowed(hook(home, "git commit -am x"))


def test_a_line_already_at_head_is_never_read(home):
    append(home, MALFORMED)
    git(home, "add", "-A")
    git(home, "commit", "-q", "-m", "history")
    append(home, DERIVED)
    allowed(hook(home, "git commit -am x"))


def test_a_log_head_does_not_hold_is_read_whole(home):
    append(home, MALFORMED, log="deliveries/new-run/orchestration.md")
    assert "delegated decision" in refused(hook(home, "git add deliveries && git commit -m x"))


def test_an_adoption_log_is_read(home):
    append(home, MALFORMED, log="siegard-survey/adopted/orchestration.md")
    assert "siegard-survey" in refused(hook(home, "git add siegard-survey && git commit -m x"))


@pytest.mark.parametrize("command", ["git commit -m x -- siegard.json",
                                     "git add siegard.json && git commit -m x"])
def test_a_log_the_commit_does_not_reach_is_never_read(home, command):
    append(home, MALFORMED)
    allowed(hook(home, command))


@pytest.mark.parametrize("command", ["git log --grep commit", "git status", "ls deliveries",
                                     "git diff HEAD -- deliveries"])
def test_a_command_that_is_no_commit_is_allowed(home, command):
    append(home, MALFORMED)
    git(home, "add", LOG)
    allowed(hook(home, command))


def test_a_tool_other_than_bash_is_allowed(home):
    append(home, MALFORMED)
    allowed(hook(home, "git commit -am x", tool_name="Write"))


def test_a_project_without_siegard_json_is_allowed(home):
    (home / "siegard.json").unlink()
    git(home, "commit", "-qam", "drop")
    append(home, MALFORMED)
    allowed(hook(home, "git commit -am x"))


@pytest.mark.parametrize("stdin", ["", "not json", "[1, 2]",
                                   json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Bash"}),
                                   json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Bash",
                                               "cwd": "/gone/away",
                                               "tool_input": {"command": "git commit -am x"}}),
                                   json.dumps({"hook_event_name": "Stop", "tool_name": "Bash",
                                               "tool_input": {"command": "git commit -am x"}})])
def test_an_event_record_that_does_not_parse_is_allowed_in_silence(home, stdin):
    append(home, MALFORMED)
    done = subprocess.run([sys.executable, "-B", str(HOOK)], input=stdin, cwd=home,
                          capture_output=True, text=True)
    allowed(done)


def test_a_project_file_that_does_not_resolve_is_allowed(home):
    (home / "siegard.json").write_text("{not json", encoding="utf-8")
    append(home, MALFORMED)
    allowed(hook(home, "git commit -am x"))


def test_a_judged_door_under_a_grant_that_names_no_initiative_goes_ahead(home):
    """«names the log's initiative, or names none» (SPEC-011 R6)"""
    grant(home, None)
    append(home, JUDGED)
    allowed(hook(home, "git commit -am x"))


STOP = ("stop: outside-task — the red lies in a file no record of the task names; "
        "the door is /plan-work")
RUN = f"deliveries/{SLUG}/run/first-suite-2"
MEASURE = "telemetry/20261116T141613Z.json"


def write(home: Path, path: str, text: str = "x\n") -> None:
    target = home / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def test_a_commit_recording_a_stop_with_a_run_directory_is_refused(home):
    write(home, f"{RUN}/run.json", "{}")
    append(home, STOP)
    reason = refused(hook(home, f"git add -- {RUN} {LOG} && git commit -q -m x -- {RUN} {LOG}"))
    assert "closes the log on a stop" in reason and "first-suite-2" in reason


def test_a_commit_recording_a_stop_with_the_log_alone_goes_ahead(home):
    append(home, STOP)
    allowed(hook(home, f"git add -- {LOG} && git commit -q -m x -- {LOG}"))


def test_a_commit_recording_a_stop_with_the_log_and_the_measure_goes_ahead(home):
    write(home, MEASURE)
    append(home, STOP)
    allowed(hook(home, f"git add -- {LOG} {MEASURE} && git commit -q -m x -- {LOG} {MEASURE}"))


def test_a_commit_after_a_stop_adding_no_stop_line_goes_ahead(home):
    append(home, STOP)
    git(home, "add", LOG)
    git(home, "commit", "-q", "-m", "stop")
    write(home, f"deliveries/{SLUG}/implementation/a/b.md")
    append(home, "- step: /implement-task a/b committed")
    allowed(hook(home, f"git add -A && git commit -q -m x"))


def test_a_commit_of_all_that_is_tracked_recording_a_stop_with_a_tracked_file_is_refused(home):
    write(home, "target/a.ts")
    git(home, "add", "-A"); git(home, "commit", "-q", "-m", "a")
    write(home, "target/a.ts", "changed\n")
    append(home, STOP)
    assert "closes the log on a stop" in refused(hook(home, "git commit -am x"))


def test_a_line_naming_no_stop_class_is_not_a_stop(home):
    write(home, f"{RUN}/run.json", "{}")
    append(home, "stop: no-such-class — whatever")
    allowed(hook(home, f"git add -- {RUN} {LOG} && git commit -q -m x -- {RUN} {LOG}"))


def test_a_staged_file_the_commit_pathspec_leaves_out_is_not_carried(home):
    write(home, "target/other.ts")
    git(home, "add", "target/other.ts")
    append(home, STOP)
    allowed(hook(home, f"git commit -q -m x -- {LOG}"))


def test_a_stop_commit_in_a_project_without_siegard_json_is_never_read(home):
    (home / "siegard.json").unlink()
    write(home, f"{RUN}/run.json", "{}")
    append(home, STOP)
    allowed(hook(home, f"git add -A && git commit -q -m x"))


def test_a_stop_commit_over_an_unreadable_log_goes_ahead(home):
    append(home, STOP)
    (home / LOG).write_bytes(b"\xff\xfe\x00 stop: outside-task")
    write(home, f"{RUN}/run.json", "{}")
    allowed(hook(home, f"git add -A && git commit -q -m x"))


def test_a_commit_recording_a_stop_with_a_run_that_passed_goes_ahead(home):
    write(home, f"{RUN}/run.json", json.dumps({"outcome": "passed"}))
    write(home, f"{RUN}/run.log", "ok")
    append(home, STOP)
    allowed(hook(home, f"git add -- {RUN} {LOG} && git commit -q -m x -- {RUN} {LOG}"))


def test_a_commit_recording_a_stop_with_a_run_that_did_not_pass_is_refused(home):
    write(home, f"{RUN}/run.json", json.dumps({"outcome": "failed"}))
    append(home, STOP)
    reason = refused(hook(home, f"git add -- {RUN} {LOG} && git commit -q -m x -- {RUN} {LOG}"))
    assert "closes the log on a stop" in reason


def test_a_commit_recording_a_stop_with_a_passed_run_and_a_delivery_file_is_refused(home):
    write(home, f"{RUN}/run.json", json.dumps({"outcome": "passed"}))
    write(home, f"deliveries/{SLUG}/implementation/a/b.md")
    append(home, STOP)
    B = f"deliveries/{SLUG}/implementation/a/b.md"
    reason = refused(hook(home, f"git add -- {RUN} {B} {LOG} && git commit -q -m x -- {RUN} {B} {LOG}"))
    assert "b.md" in reason


# ------------------------------------------------------------ the root log's routes (SPEC-011 R14)

ROOT_LOG = "deliveries/orchestration.md"
JUDGED_ROUTE = "- decided: /plan-work — keeps the route — the request plans a capability"


def test_a_judged_route_in_the_root_log_with_no_grant_is_refused(home):
    append(home, JUDGED_ROUTE, ROOT_LOG)
    assert "no grant is armed" in refused(hook(home, f"git add {ROOT_LOG} && git commit -m x"))


def test_a_judged_door_in_the_root_log_under_a_grant_with_no_doors_is_refused(home):
    """A judged line in the delivery root's own log is the project's budget's: a grant holding no
    doors takes none, so its commit check refuses the line."""
    grant(home, None, doors=[], commits=True)
    append(home, JUDGED_ROUTE, ROOT_LOG)
    reason = refused(hook(home, f"git add {ROOT_LOG} && git commit -m x"))
    assert "a judged door in the delivery root's own log" in reason
    assert "holds no doors" in reason


def test_a_judged_door_in_the_root_log_under_a_grant_whose_doors_route_nothing_goes_ahead(home):
    """«A stop that names no initiative the grant covers draws on the project's budget» (SPEC-011
    R5): a `/reconcile` chosen there is written in the root log whatever the doors are."""
    grant(home, None, doors=["implement-task", "review-change", "reconcile"])
    append(home, JUDGED_ROUTE, ROOT_LOG)
    allowed(hook(home, f"git add {ROOT_LOG} && git commit -m x"))


@pytest.mark.parametrize("doors", [["analyse"], ["plan-work"], ["analyse", "plan-work"]])
def test_a_judged_route_in_the_root_log_under_a_grant_holding_a_route_door_goes_ahead(home, doors):
    """«one that holds either answers as R4 does over those two doors alone» (SPEC-011 R14)."""
    grant(home, None, doors=doors)
    append(home, JUDGED_ROUTE, ROOT_LOG)
    allowed(hook(home, f"git add {ROOT_LOG} && git commit -m x"))


def test_a_judged_door_in_an_initiative_log_needs_no_route_door(home):
    """An initiative's own log is read by R6 alone: the initiative, not the route doors."""
    grant(home, SLUG, doors=["implement-task", "review-change"])
    append(home, JUDGED)
    allowed(hook(home, f"git add {LOG} && git commit -m x"))
