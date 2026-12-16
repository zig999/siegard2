"""The plugin's hooks are what place the session rules.

`hooks/rules.md` reaches a context only through `hooks/hooks.json`: a `SessionStart` reaches the
session and never the agents it spawns, a `SubagentStart` reaches that agent alone, and both run
`hooks/rules.py` over the one file. A hook declared for one event and not the other is rules half
the contexts never hold; a script that fails is every session of every project stopped at start.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
SRC = REPO / "src/claude"
HOOKS = SRC / "hooks"
RULES = HOOKS / "rules.md"
SCRIPT = HOOKS / "rules.py"
EVENTS = ("SessionStart", "SubagentStart")


def declared() -> dict:
    return json.loads((HOOKS / "hooks.json").read_text(encoding="utf-8"))["hooks"]


def commands(event: str) -> list[str]:
    return [h["command"] for group in declared()[event] for h in group["hooks"]]


def run(stdin: str, cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT)], input=stdin, cwd=cwd,
                          capture_output=True, text=True)


def git_init(where: Path) -> None:
    subprocess.run(["git", "init", "-q", str(where)], check=True, capture_output=True)


@pytest.fixture
def siegard_project(tmp_path: Path) -> Path:
    """A repository that declares the framework: `siegard.json` at its git toplevel."""
    project = tmp_path / "consumer"
    project.mkdir()
    git_init(project)
    (project / "siegard.json").write_text('{"specification_root": "specs"}\n', encoding="utf-8")
    return project


@pytest.fixture
def foreign_project(tmp_path: Path) -> Path:
    """A repository that never adopted the framework: no `siegard.json` anywhere in it."""
    project = tmp_path / "foreign"
    (project / "src").mkdir(parents=True)
    git_init(project)
    return project


def record(event: str, cwd: Path) -> str:
    return json.dumps({"hook_event_name": event, "session_id": "x", "cwd": str(cwd)})


def test_both_starts_are_declared_and_neither_is_narrowed():
    hooks = declared()
    assert sorted(hooks) == sorted((*EVENTS, "Stop", "PreToolUse", "PostToolUse",
                                    "UserPromptSubmit")), \
        f"hooks.json declares {sorted(hooks)}; the rules must reach the session and every agent, " \
        f"a grant's continuation answers on Stop, a command or a write is read before it runs, " \
        f"a grant's answer is read after the call that prints or carries it, and a question of " \
        f"what comes next is met where it is asked"
    for event in hooks:
        for group in hooks[event]:
            if event == "PreToolUse":
                assert group.get("matcher") in ("Bash", "Write|Edit|MultiEdit"), \
                    f"PreToolUse matches {group.get('matcher')!r}; a command is read on Bash and " \
                    f"a hand write on the tools that write a file, and nothing else"
            elif event == "PostToolUse":
                assert group.get("matcher") == "Bash|Skill|Agent|Task", \
                    f"PostToolUse matches {group.get('matcher')!r}; a grant's answer is printed " \
                    f"by a command and carried out by a skill or an agent, and nothing else"
            else:
                assert "matcher" not in group, \
                    f"{event} carries a matcher; the rules hold for every {event}, not a subset"


def test_both_starts_run_the_one_script_over_the_one_file():
    """One script places the rules, and it is the same one at both starts. A start may declare a
    second hook beside it — the drift receipt does — but never a second placer of the rules, and
    never a rules command that differs between the two events."""
    for event in EVENTS:
        placing = [c for c in commands(event) if "hooks/rules.py" in c]
        assert len(placing) == 1, f"{event} runs {len(placing)} commands over the rules; one places them"
        command = placing[0]
        assert "${CLAUDE_PLUGIN_ROOT}/hooks/rules.py" in command, \
            f"{event} runs {command!r}; the plugin root is the only path a hook may rely on"
        resolved = Path(command.split('"')[1].replace("${CLAUDE_PLUGIN_ROOT}", str(SRC)))
        assert resolved == SCRIPT and resolved.is_file()
    assert [c for c in commands(EVENTS[0]) if "rules.py" in c] == \
           [c for c in commands(EVENTS[1]) if "rules.py" in c]
    assert os.access(SCRIPT, os.X_OK), f"{SCRIPT} is not executable"


def test_every_declared_hook_runs_a_script_the_plugin_ships():
    """A hook naming a path the distribution does not hold is every session printing an error at
    its start, and the harness reporting it is the only thing that would say so."""
    for event in declared():
        for command in commands(event):
            assert "${CLAUDE_PLUGIN_ROOT}/hooks/" in command, command
            resolved = Path(command.split('"')[1].replace("${CLAUDE_PLUGIN_ROOT}", str(SRC)))
            assert resolved.is_file(), f"{event} runs {resolved}, which the plugin does not hold"


def placed(done: subprocess.CompletedProcess, event: str) -> bool:
    assert done.returncode == 0, done.stderr
    if not done.stdout:
        return False
    out = json.loads(done.stdout)["hookSpecificOutput"]
    assert out["hookEventName"] == event
    assert out["additionalContext"] == RULES.read_text(encoding="utf-8")
    return True


@pytest.mark.parametrize("event", EVENTS)
def test_the_script_places_the_rules_verbatim_for_the_event_it_was_run_for(event, siegard_project):
    assert placed(run(record(event, siegard_project)), event)


def test_an_unreadable_or_foreign_event_record_still_places_the_rules(siegard_project):
    """A record that names no working directory is read as the process's own, which is where the
    harness runs the hook."""
    for stdin in ("", "not json", json.dumps({"hook_event_name": "PreToolUse"})):
        assert placed(run(stdin, cwd=siegard_project), EVENTS[0]), stdin


@pytest.mark.parametrize("event", EVENTS)
def test_a_project_that_declares_no_siegard_json_receives_nothing(event, foreign_project):
    """The rules are this framework's, and a repository that never adopted it holds none of what
    they govern — a plugin enabled for every project would otherwise hand them to all of them."""
    assert not placed(run(record(event, foreign_project / "src")), event)
    assert not placed(run(json.dumps({"hook_event_name": event}), cwd=foreign_project), event)


@pytest.mark.parametrize("event", EVENTS)
def test_a_context_started_below_the_toplevel_still_receives_the_rules(event, siegard_project):
    below = siegard_project / "backend" / "src"
    below.mkdir(parents=True)
    assert placed(run(record(event, below)), event)


def test_a_directory_git_does_not_hold_is_read_as_its_own_toplevel(tmp_path):
    bare = tmp_path / "loose"
    bare.mkdir()
    assert not placed(run(record(EVENTS[0], bare)), EVENTS[0])
    (bare / "siegard.json").write_text("{}\n", encoding="utf-8")
    assert placed(run(record(EVENTS[0], bare)), EVENTS[0])


def test_a_project_that_cannot_be_resolved_still_receives_the_rules(tmp_path):
    """Withholding the rules from a Siegard project loses every rule silently; placing them where
    they were not needed costs context. Where the question cannot be answered, the second wins."""
    assert placed(run(record(EVENTS[1], tmp_path / "gone")), EVENTS[1])


def test_the_toplevel_reader_is_importable_with_the_standard_library_alone():
    """The hook imports `toplevel_of` at every start; an import that needed jsonschema would turn
    every session on a machine without it into one that starts on a hook error."""
    probe = (f"import sys; sys.modules['jsonschema'] = None; sys.path.insert(0, {str(SRC / 'bin')!r}); "
             f"from project import PROJECT_FILE, toplevel_of; print(PROJECT_FILE)")
    done = subprocess.run([sys.executable, "-B", "-c", probe], capture_output=True, text=True)
    assert done.returncode == 0 and done.stdout.strip() == "siegard.json", done.stderr


def test_a_git_that_does_not_answer_is_not_read_as_no_project(tmp_path):
    """Not answering is not the same answer as not holding the directory: the caller that named a
    timeout is told, and decides."""
    fake = tmp_path / "bin"
    fake.mkdir()
    (fake / "git").write_text("#!/bin/sh\nsleep 5\n", encoding="utf-8")
    (fake / "git").chmod(0o755)
    probe = (f"import os, subprocess, sys; os.environ['PATH'] = {str(fake)!r} + os.pathsep + os.environ['PATH']; "
             f"sys.path.insert(0, {str(SRC / 'bin')!r}); from pathlib import Path; from project import toplevel_of\n"
             f"try:\n    toplevel_of(Path({str(tmp_path)!r}), timeout=0.5)\nexcept subprocess.TimeoutExpired:\n    print('timed out')")
    done = subprocess.run([sys.executable, "-B", "-c", probe], capture_output=True, text=True)
    assert done.stdout.strip() == "timed out", done.stderr


def test_the_script_never_fails_a_session_over_a_missing_file(tmp_path):
    """A hook that exits non-zero starts the session on a hook error the session itself never
    reads; a missing rules file is the distribution's
    defect, reported by the distribution suite, never by stopping every consumer."""
    copy = tmp_path / "rules.py"
    copy.write_bytes(SCRIPT.read_bytes())
    done = subprocess.run([sys.executable, str(copy)], input="{}", capture_output=True, text=True)
    assert done.returncode == 0 and done.stdout == ""


# ------------------------------------------------- the drift a session starts on top of

DRIFT = HOOKS / "drift.py"
FIXTURE = REPO / "tests" / "fixtures" / "spec-model"
NODE = "domain/troubleshooting/case"
FILE = "src/orders/place.ts"
TRACE = SRC / "bin" / "trace.py"


def drift_run(cwd: Path | None, event: str = "SessionStart") -> subprocess.CompletedProcess:
    record = {"hook_event_name": event}
    if cwd is not None:
        record["cwd"] = str(cwd)
    return subprocess.run([sys.executable, "-B", str(DRIFT)], input=json.dumps(record),
                          capture_output=True, text=True)


@pytest.fixture
def traced(tmp_path: Path) -> Path:
    """A consumer repository whose project file declares a target, with one node bound to one
    file — the state every receipt below is computed over."""
    import shutil
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True, capture_output=True)
    shutil.copytree(FIXTURE, tmp_path / "specs")
    shutil.rmtree(tmp_path / "specs" / "projections", ignore_errors=True)
    (tmp_path / "backend/src/orders").mkdir(parents=True)
    (tmp_path / "backend" / FILE).write_text("export function place() {}\n", encoding="utf-8")
    (tmp_path / "siegard.json").write_text(json.dumps({
        "specification_root": "specs", "targets": {"backend": "backend"},
        "work_root": "work", "delivery_root": "delivery"}) + "\n", encoding="utf-8")
    subprocess.run([sys.executable, "-B", str(TRACE), "--bind", str(tmp_path / "backend"),
                    str(tmp_path / "specs"), NODE, FILE], check=True, capture_output=True)
    return tmp_path


def context_of(done: subprocess.CompletedProcess) -> str:
    return json.loads(done.stdout)["hookSpecificOutput"]["additionalContext"]


def test_the_session_start_declares_both_the_rules_and_the_drift():
    """Detection was mechanical before this and had no trigger: it ran when a person invoked a
    skill, so a tree accumulated drift between the moments somebody thought to look."""
    assert len(commands("SessionStart")) == 2, commands("SessionStart")
    assert any("hooks/drift.py" in c for c in commands("SessionStart"))
    assert not any("drift.py" in c for c in commands("SubagentStart")), \
        "a subagent inherits a context whose opening already carries this; paying per spawn " \
        "buys nothing the session does not hold"
    assert os.access(DRIFT, os.X_OK), f"{DRIFT} is not executable"


def test_a_tree_carrying_drift_says_so_at_the_start_of_the_session(traced):
    path = traced / "backend" / FILE
    path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    done = drift_run(traced)
    assert done.returncode == 0, done.stderr
    said = context_of(done)
    assert "1 drift finding(s)" in said and "1 code" in said, said
    assert "/reconcile" in said, "a count whose door is unnamed is a count nobody can act on"


def test_the_receipt_is_a_tally_and_never_a_listing(traced):
    """What a reader acts on is the count per class and the door it opens. A hook that pasted
    the findings would spend a session's opening context on a report nobody asked for."""
    path = traced / "backend" / FILE
    path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    said = context_of(drift_run(traced))
    assert FILE not in said, said
    assert len(said.splitlines()) < 12, said


def test_a_clean_tree_says_nothing_at_all(traced):
    done = drift_run(traced)
    assert done.returncode == 0 and done.stdout == "", done.stdout


def test_a_project_the_framework_does_not_hold_says_nothing(tmp_path):
    done = drift_run(tmp_path)
    assert done.returncode == 0 and done.stdout == ""


def test_a_node_owed_a_test_is_counted_at_the_start_of_the_session(traced):
    """A refused certification that named the assertion closing it is owed that test, and no
    drift report shows it: the count here is `--owed`'s own, placed where the session starts."""
    import yaml
    record = {"contract_version": "siegard-reconcile/5", "title": "An audit",
              "summary": "The claims were re-read; the source did not change.",
              "target": "backend",
              "files": [{"path": FILE, "change": "unchanged; re-read"}],
              "nodes": [{"node": NODE, "conforms": True, "decided_by": "reading",
                         "how": "`export function place() {}` is where the case is placed",
                         "encoded_at": [FILE], "remainder": "testable",
                         "remainder_why": "one input, an order with no lines, against one "
                                          "refusal"}]}
    (traced / "siegard-reconcile").mkdir()
    (traced / "siegard-reconcile" / "audit.md").write_text(
        f"---\n{yaml.safe_dump(record, sort_keys=False)}---\n\n## Notes\nNone.\n",
        encoding="utf-8")
    done = drift_run(traced)
    assert done.returncode == 0, done.stderr
    said = context_of(done)
    assert "1 node(s) a finite test would decide are still decided by a reading or a step" in said
    assert "hands the proof increment that writes those tests" in said


def test_the_drift_hook_never_fails_a_session(traced):
    """A hook that exits non-zero starts every session of every project holding the plugin on a
    hook error. An unreadable trace is the drift report's to refuse properly, where somebody
    asked it."""
    (traced / "siegard-trace.json").write_text("{ not json", encoding="utf-8")
    for stdin in ("", "not json", json.dumps({"hook_event_name": "SessionStart",
                                              "cwd": str(traced)})):
        done = subprocess.run([sys.executable, "-B", str(DRIFT)], input=stdin,
                              capture_output=True, text=True)
        assert done.returncode == 0, done.stderr
        assert done.stdout == "", done.stdout


def drift_without(cwd: Path, *modules: str) -> subprocess.CompletedProcess:
    """The hook run by a `python3` that cannot import the named modules, the way a machine
    without the validators runs it."""
    blocked = "".join(f"sys.modules[{name!r}] = None; " for name in modules)
    probe = (f"import runpy, sys; {blocked}sys.argv = [{str(DRIFT)!r}]; "
             f"runpy.run_path({str(DRIFT)!r}, run_name='__main__')")
    record = json.dumps({"hook_event_name": "SessionStart", "cwd": str(cwd)})
    return subprocess.run([sys.executable, "-B", "-c", probe], input=record,
                          capture_output=True, text=True)


@pytest.mark.parametrize("modules, named", [
    (("yaml", "jsonschema"), "PyYAML and jsonschema"),
    (("yaml",), "PyYAML"),
    (("jsonschema",), "jsonschema"),
])
def test_a_declared_project_on_a_machine_without_the_validators_is_told_the_count_was_not_taken(
        traced, modules, named):
    """A session starting with no count reads as one starting with no drift. Where the count
    could not be taken, the person and the session are both told why, in one line, and the
    session still starts."""
    done = drift_without(traced, *modules)
    assert done.returncode == 0, done.stderr
    assert done.stderr == "", done.stderr
    said = json.loads(done.stdout)
    line = said["hookSpecificOutput"]["additionalContext"]
    assert said["systemMessage"] == line
    assert "\n" not in line
    assert "did not count the drift" in line and f"need {named}," in line, line
    assert f"pip install {named.lower().replace(' and ', ' ')})" in line, line


def test_an_undeclared_project_on_a_machine_without_the_validators_hears_nothing(tmp_path):
    """The plugin's scripts are no undeclared project's to run, so their absence is not that
    project's news."""
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True, capture_output=True)
    done = drift_without(tmp_path, "yaml", "jsonschema")
    assert done.returncode == 0, done.stderr
    assert done.stdout == "" and done.stderr == "", done.stdout + done.stderr


def test_a_subagent_start_record_is_not_answered(traced):
    path = traced / "backend" / FILE
    path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    done = drift_run(traced, event="SubagentStart")
    assert done.returncode == 0 and done.stdout == ""


def test_the_receipt_names_the_route_for_a_node_that_moved(traced):
    """`moved` has one route, said once: `/reconcile` over the bound files, or the delivery of
    a task implementing the node. A count whose door is unnamed is a count nobody can act on."""
    node = traced / "specs" / f"{NODE}.md"
    node.write_text(node.read_text(encoding="utf-8") + "\nA line the bind never read.\n",
                    encoding="utf-8")
    said = context_of(drift_run(traced))
    assert "1 moved" in said, said
    assert "1 `moved` finding(s) over 1 binding(s)" in said, \
        "a finding is a pair for `moved`; the receipt counts the bindings it sits on by name"
    assert "binding(s) carry `moved` drift" not in said, said
    assert "`/reconcile` over the bound files" in said and "delivery" in said, said


# ------------------------------------------------------------- the stop hook (SPEC-011 R16)

STOP = HOOKS / "stop.py"


def stop_run(stdin: str, cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-B", str(STOP)], input=stdin, cwd=cwd,
                          capture_output=True, text=True)


def test_the_stop_runs_the_one_stop_hook_alone_and_unnarrowed():
    """`Stop` takes no matcher, and a grant's continuation is answered at every stop of its bound
    session; the rules and the drift are the starts' to place, never a stop's. The obligations and
    the handoff check run inside this one hook, never beside it: two hooks on one stop run in
    parallel, and one could read the grant in the instant the other ends it."""
    assert commands("Stop") == ['python3 "${CLAUDE_PLUGIN_ROOT}/hooks/stop.py"']
    assert all("matcher" not in group for group in declared()["Stop"])
    assert os.access(STOP, os.X_OK), f"{STOP} is not executable"
    assert not (HOOKS / "goal_stop.py").exists(), "the goal's stop hook is no hook the plugin ships"


def test_the_stop_hook_is_silent_in_a_project_without_siegard_json(foreign_project):
    done = stop_run(json.dumps({"hook_event_name": "Stop", "cwd": str(foreign_project),
                                "session_id": "x", "stop_hook_active": False}))
    assert done.returncode == 0 and done.stdout == "" and done.stderr == ""


def test_the_stop_hook_is_silent_where_no_grant_is_armed_and_nothing_is_handed(siegard_project):
    done = stop_run(json.dumps({"hook_event_name": "Stop", "cwd": str(siegard_project)}))
    assert done.returncode == 0 and done.stdout == "" and done.stderr == ""


@pytest.mark.parametrize("stdin", ["", "not json", "[1, 2]", "{\"cwd\": 3}",
                                   json.dumps({"hook_event_name": "Stop", "cwd": "/gone/away"}),
                                   json.dumps({"hook_event_name": "SessionStart"})])
def test_a_malformed_stop_event_exits_zero_and_prints_nothing(stdin, siegard_project):
    done = stop_run(stdin, cwd=siegard_project)
    assert done.returncode == 0 and done.stdout == "" and done.stderr == "", done


# ------------------------------------ the stop continuation does not answer (SPEC-008 R15)

HANDOFF_FIXTURES = REPO / "tests/fixtures/handoff"
VIOLATING = (HANDOFF_FIXTURES / "pt-long-jargon-late-decision.md").read_text(encoding="utf-8")
CLEAN = (HANDOFF_FIXTURES / "en-clean-decision.md").read_text(encoding="utf-8")


def siegard_dir(project: Path) -> Path:
    common = subprocess.run(["git", "-C", str(project), "rev-parse", "--path-format=absolute",
                             "--git-common-dir"], check=True, capture_output=True,
                            text=True).stdout.strip()
    return Path(common) / "siegard"


def checks(project: Path) -> list[dict]:
    log = siegard_dir(project) / "handoff-checks.jsonl"
    if not log.is_file():
        return []
    return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]


def stopped(project: Path, message: str, session: str = "s1", mode: str | None = None,
            **more) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if k != "SIEGARD_HANDOFF_STOP"}
    if mode is not None:
        env["SIEGARD_HANDOFF_STOP"] = mode
    event = {"hook_event_name": "Stop", "cwd": str(project), "session_id": session,
             "stop_hook_active": False, "last_assistant_message": message, **more}
    return subprocess.run([sys.executable, "-B", str(STOP)], input=json.dumps(event),
                          capture_output=True, text=True, env=env)


AFTER_TOOL = HOOKS / "after_tool.py"


def routed(project: Path, skill: str = "siegard:plan-work", session: str = "s1") -> None:
    """The `PostToolUse` call the harness makes after a `Skill` invocation."""
    event = {"hook_event_name": "PostToolUse", "session_id": session, "cwd": str(project),
             "tool_name": "Skill", "tool_input": {"skill": skill}, "tool_response": {}}
    done = subprocess.run([sys.executable, "-B", str(AFTER_TOOL)], input=json.dumps(event),
                          capture_output=True, text=True)
    assert done.returncode == 0 and done.stdout == "" and done.stderr == "", done


def kept_a_render(project: Path) -> None:
    """A record `bin/handoff.py --render` keeps beside the report it names."""
    kept = siegard_dir(project) / "handoff"
    kept.mkdir(parents=True, exist_ok=True)
    (kept / "20991231T000000Z-plan-work.json").write_text("{}\n", encoding="utf-8")


def test_a_violating_handoff_is_recorded_and_the_stop_allowed_by_default(siegard_project):
    done = stopped(siegard_project, VIOLATING)
    assert done.returncode == 0 and done.stdout == "" and done.stderr == "", done
    [entry] = checks(siegard_project)
    assert entry["session_id"] == "s1" and entry["mode"] == "measure"
    assert entry["characters"] == len(VIOLATING) and entry["hands_decision"] is True
    assert entry["kinds"] == ["decision", "length", "opening"]
    assert len(entry["violations"]) == 3 and entry["blocked"] is False
    assert entry["released"] is False
    assert "Recomendo" not in json.dumps(entry), "the message's words never leave it"


def test_every_value_but_enforce_reads_as_measure(siegard_project):
    for mode in ("", "MEASURE", "block", "on"):
        assert stopped(siegard_project, VIOLATING, mode=mode).stdout == ""
    assert [e["mode"] for e in checks(siegard_project)] == ["measure"] * 4


def test_a_message_that_hands_no_decision_is_not_recorded(siegard_project):
    done = stopped(siegard_project, "Done. The three files are written and the suite is green.")
    assert done.returncode == 0 and done.stdout == ""
    assert checks(siegard_project) == []


def test_a_clean_handoff_is_recorded_with_no_violation(siegard_project):
    assert stopped(siegard_project, CLEAN, mode="enforce").stdout == ""
    [entry] = checks(siegard_project)
    assert entry["violations"] == [] and entry["kinds"] == [] and entry["blocked"] is False


def test_enforce_blocks_a_route_left_unrendered_once_and_releases_the_next_stop(siegard_project):
    """«under `enforce` a stop whose turn ran such a skill and printed no render is blocked once»
    (SPEC-008 R15)."""
    routed(siegard_project)
    routed(siegard_project, session="s2")
    first = stopped(siegard_project, VIOLATING, mode="enforce")
    assert first.returncode == 0, first.stderr
    said = json.loads(first.stdout)
    assert said["decision"] == "block"
    assert "bin/handoff.py --render" in said["reason"] and "Recommend the door" in said["reason"]
    other = stopped(siegard_project, VIOLATING, session="s2", mode="enforce")
    assert json.loads(other.stdout)["decision"] == "block", "the release is the session's own"
    second = stopped(siegard_project, VIOLATING, mode="enforce")
    assert second.returncode == 0 and second.stdout == "", second.stdout
    entries = checks(siegard_project)
    assert [(e["session_id"], e["route"], e["rendered"], e["blocked"], e["released"])
            for e in entries] == [("s1", True, False, True, False), ("s2", True, False, True, False),
                                  ("s1", True, False, False, True)]
    assert entries[2]["violations"], "the released stop is still measured"
    assert stopped(siegard_project, VIOLATING, mode="enforce").stdout == "", \
        "the allowed stop cleared the turn; a stop with no route since is not blocked"
    routed(siegard_project)
    assert json.loads(stopped(siegard_project, VIOLATING, mode="enforce").stdout)[
        "decision"] == "block", "a route invoked again is read afresh"


def test_the_violations_of_a_message_s_form_are_recorded_and_never_block(siegard_project):
    """«The violations of a message's form are recorded and never block.» (SPEC-008 R15)"""
    done = stopped(siegard_project, VIOLATING, mode="enforce")
    assert done.returncode == 0 and done.stdout == "", done.stdout
    [entry] = checks(siegard_project)
    assert entry["kinds"] == ["decision", "length", "opening"]
    assert (entry["route"], entry["rendered"], entry["blocked"]) == (False, False, False)


def test_a_route_turn_that_kept_a_render_is_allowed_under_enforce(siegard_project):
    routed(siegard_project)
    kept_a_render(siegard_project)
    done = stopped(siegard_project, VIOLATING, mode="enforce")
    assert done.returncode == 0 and done.stdout == "", done.stdout
    [entry] = checks(siegard_project)
    assert (entry["route"], entry["rendered"], entry["blocked"]) == (True, True, False)


def test_a_render_kept_before_the_route_was_invoked_is_not_its_render(siegard_project):
    kept_a_render(siegard_project)
    old = siegard_dir(siegard_project) / "handoff" / "20991231T000000Z-plan-work.json"
    os.utime(old, (1, 1))
    routed(siegard_project)
    said = json.loads(stopped(siegard_project, CLEAN, mode="enforce").stdout)
    assert said["decision"] == "block"
    assert checks(siegard_project)[0]["rendered"] is False


def test_a_route_turn_is_recorded_whatever_its_message_holds(siegard_project):
    routed(siegard_project, skill="/implement-task")
    assert stopped(siegard_project, "Done. The suite is green.").stdout == ""
    [entry] = checks(siegard_project)
    assert (entry["hands_decision"], entry["route"], entry["mode"]) == (False, True, "measure")


def test_a_skill_whose_run_ends_on_no_render_makes_no_route(siegard_project):
    routed(siegard_project, skill="siegard:siegard-progress")
    assert stopped(siegard_project, "Done. The suite is green.", mode="enforce").stdout == ""
    assert checks(siegard_project) == []


def test_an_allowed_stop_clears_the_turn_and_a_blocked_one_keeps_it(siegard_project):
    record = siegard_dir(siegard_project) / "turn" / "s1.json"
    routed(siegard_project)
    assert record.is_file()
    assert "block" in stopped(siegard_project, CLEAN, mode="enforce").stdout
    assert record.is_file(), "a blocked stop keeps the turn"
    assert stopped(siegard_project, CLEAN, mode="enforce").stdout == ""
    assert not record.exists(), "an allowed stop clears it"


def test_the_skills_read_as_a_route_are_those_whose_run_ends_on_a_render():
    sys.path.insert(0, str(HOOKS))
    import turn
    skills = REPO / "src/claude/skills"
    rendering = sorted(d.name for d in skills.iterdir() if d.is_dir() and any(
        "--render" in f.read_text(encoding="utf-8") for f in d.rglob("*.md")))
    assert sorted(turn.RENDERING) == rendering


def test_a_release_is_recorded_even_where_the_next_message_hands_no_decision(siegard_project):
    routed(siegard_project)
    stopped(siegard_project, VIOLATING, mode="enforce")
    assert stopped(siegard_project, "Rewritten in the report.", mode="enforce").stdout == ""
    last = checks(siegard_project)[-1]
    assert last["released"] is True and last["hands_decision"] is False
    assert last["violations"] == []


def test_a_stop_awaiting_background_work_is_not_read(siegard_project):
    done = stopped(siegard_project, VIOLATING, mode="enforce", background_tasks=[{"id": "b1"}])
    assert done.returncode == 0 and done.stdout == ""
    assert checks(siegard_project) == []


SESSION_FIELDS = ("session_id", "blocks", "last_answer", "paused", "person_turn", "reach")


def grant_record(project: Path, **changed) -> dict:
    """A record of the contract `grant.py` reads, every field the schema requires present."""
    record = {"contract": "grant-armed/3", "project_root": str(project), "slug": "orders",
              "target": "app", "doors": ["implement-task", "review-change"], "budget": 0,
              "commits": False, "close": False, "correct": None, "criterion": None,
              "words": {"path": "telemetry/asks/grant.md", "sha256": "0123456789abcdef"},
              "version": "6.0.0", "since": "0000000", "armed_at": "2026-11-01T10:00:00Z",
              "mark": "fedcba9876543210", "untouched": []}
    record.update(changed)
    return record


def armed(project: Path, session_id: str | None = None, **changed) -> Path:
    """A grant armed over `project`; where `session_id` is named, that session's state beside it,
    the turn continuation's unless `changed` names a session field."""
    held = siegard_dir(project)
    held.mkdir(parents=True, exist_ok=True)
    state = {k: changed.pop(k) for k in SESSION_FIELDS if k in changed}
    record = grant_record(project, **changed)
    path = held / "grant.json"
    path.write_text(json.dumps(record), encoding="utf-8")
    if session_id is not None:
        reach = state.pop("reach", None) or {}
        state = {"session_id": session_id, "mark": record["mark"], "person_turn": False,
                 "blocks": 0, "last_answer": None, "paused": None,
                 "reach": {"ask": reach.get("ask"), "initiative": reach.get("initiative"),
                           "at": None}, **state}
        (held / "grant-session").mkdir(exist_ok=True)
        (held / "grant-session" / f"{session_id}.json").write_text(json.dumps(state),
                                                                  encoding="utf-8")
    return path


def owed(project: Path, session: str = "s1") -> None:
    """A turn holding one obligation a grant's answer left, as `after_tool.py` records it."""
    sys.path.insert(0, str(HOOKS))
    import turn
    turn.write(siegard_dir(project), {
        "session_id": session, "route_at": None, "blocked": [],
        "obligations": [{"decision": 1, "kind": "take", "entry": "implement-task",
                         "line": "1. take: /implement-task", "decided": None}]})


def declare_whole(project: Path) -> None:
    """A project file `project.py` resolves, every root a grant's continuation reads present."""
    (project / "siegard.json").write_text(json.dumps({
        "specification_root": "specs", "targets": {"app": "app"}, "work_root": "work",
        "delivery_root": "delivery", "telemetry_root": "telemetry", "standard": None}),
        encoding="utf-8")
    for root in ("specs", "app", "work/orders", "delivery", "telemetry"):
        (project / root).mkdir(parents=True, exist_ok=True)


def test_the_fixture_grant_is_a_record_the_schema_admits(tmp_path):
    from jsonschema import Draft202012Validator
    schema = json.loads((SRC / "schemas/grant.json").read_text(encoding="utf-8"))
    errors = list(Draft202012Validator(schema).iter_errors(grant_record(tmp_path)))
    assert not errors, [error.message for error in errors]


def test_a_goal_record_left_from_before_is_not_read_at_a_stop(siegard_project):
    """No goal answers a stop: a `goal.json` left in place is not read, and the stop is held to
    the handoff check as any other."""
    held = siegard_dir(siegard_project)
    held.mkdir(parents=True)
    (held / "goal.json").write_text(json.dumps({"contract": "goal-armed/1", "slug": "orders",
                                                "session_id": "s1"}), encoding="utf-8")
    routed(siegard_project)
    done = stopped(siegard_project, VIOLATING, mode="enforce")
    assert done.returncode == 0
    assert json.loads(done.stdout)["decision"] == "block", done.stdout
    assert len(checks(siegard_project)) == 1


def test_a_stop_continuation_cannot_answer_is_held_to_the_handoff_check(siegard_project):
    """Under a grant, a stop continuation answers as nothing — a project `project.py` does not
    resolve to every root — is read by the handoff check as without a grant (SPEC-008 R15), in
    whichever session it is, and the grant stays armed."""
    path = armed(siegard_project, session_id="elsewhere")
    routed(siegard_project)
    done = stopped(siegard_project, VIOLATING, mode="enforce")
    assert done.returncode == 0
    said = json.loads(done.stdout)
    assert said["decision"] == "block" and "bin/handoff.py --render" in said["reason"], said
    assert len(checks(siegard_project)) == 1
    assert path.is_file(), "the grant stays armed"


def test_an_obligation_left_uncarried_never_blocks_a_stop(siegard_project):
    """«Continuation (R16) answers the stop of every session, and this requirement records only:
    an obligation left uncarried is answered again by continuation (R10), and no stop is blocked
    for it apart.» (SPEC-011 R12)"""
    armed(siegard_project, session_id="elsewhere")
    owed(siegard_project)
    done = stopped(siegard_project, "Done.")
    assert done.returncode == 0, done.stderr
    assert "was not carried out" not in done.stdout


def test_continuation_answers_the_stop_before_the_handoff_check(siegard_project):
    """Under a grant the stop is continuation's, before the handoff check reads it: its own answer
    is the block, whatever the message hands."""
    declare_whole(siegard_project)
    armed(siegard_project, session_id="s1")
    routed(siegard_project)
    owed(siegard_project)
    done = stopped(siegard_project, VIOLATING, mode="enforce")
    assert done.returncode == 0, done.stderr
    said = json.loads(done.stdout)
    assert said["decision"] == "block", said
    assert said["reason"].startswith("The grant's continuation answers this stop") \
        and "--render" not in said["reason"]
    assert checks(siegard_project) == [], "a stop continuation blocked is not the handoff check's"


def test_a_continuation_that_cannot_answer_allows_the_stop(siegard_project):
    """Every failure allows the stop: a grant over a project `project.py` does not resolve
    to every root is answered as nothing, and the handoff check reads the stop as without one."""
    armed(siegard_project, session_id="s1")
    owed(siegard_project)
    done = stopped(siegard_project, VIOLATING, mode="enforce")
    assert done.returncode == 0 and done.stdout == "" and done.stderr == "", done


def test_a_project_without_siegard_json_is_not_read(foreign_project):
    done = stopped(foreign_project, VIOLATING, mode="enforce")
    assert done.returncode == 0 and done.stdout == ""
    assert checks(foreign_project) == []


def test_a_log_that_cannot_be_written_allows_the_stop_silently(siegard_project):
    held = siegard_dir(siegard_project)
    held.mkdir(parents=True)
    (held / "handoff-checks.jsonl").mkdir()
    done = stopped(siegard_project, VIOLATING, mode="enforce")
    assert done.returncode == 0 and done.stdout == "" and done.stderr == "", done


@pytest.mark.parametrize("message", [None, 7, ""])
def test_a_stop_without_a_message_is_not_read(siegard_project, message):
    event = {"hook_event_name": "Stop", "cwd": str(siegard_project), "session_id": "s1"}
    if message is not None:
        event["last_assistant_message"] = message
    done = stop_run(json.dumps(event))
    assert done.returncode == 0 and done.stdout == ""
    assert checks(siegard_project) == []


# ------------------------------ the records a start ends and the binding it names (SPEC-011 R3, R16)

def started(project: Path, session: str | None = "here") -> subprocess.CompletedProcess:
    event = {"hook_event_name": "SessionStart", "cwd": str(project)}
    if session is not None:
        event["session_id"] = session
    return subprocess.run([sys.executable, "-B", str(DRIFT)], input=json.dumps(event),
                          capture_output=True, text=True)


def ended_log(project: Path, name: str) -> list[dict]:
    log = siegard_dir(project) / name
    if not log.is_file():
        return []
    return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]


def test_a_goal_armed_through_the_framework_is_ended_as_major_at_the_start(siegard_project):
    """«At a session's start the plugin ends a record of another contract — a `grant-armed/1`
    grant as `contract`, a goal armed through the framework as `major` — in its ended log, and
    says so in one line naming `/siegard-grant`» (SPEC-011 R3)."""
    held = siegard_dir(siegard_project)
    held.mkdir(parents=True)
    (held / "goal.json").write_text(json.dumps({"contract": "goal-armed/1", "slug": "orders"}),
                                    encoding="utf-8")
    done = started(siegard_project)
    assert done.returncode == 0, done.stderr
    said = json.loads(done.stdout)
    line = said["systemMessage"]
    assert "\n" not in line
    assert line.startswith("Siegard ended the goal armed over orders")
    assert "`/siegard-grant` arms a grant again" in line
    assert line in said["hookSpecificOutput"]["additionalContext"]
    assert not (held / "goal.json").exists()
    [entry] = ended_log(siegard_project, "goals-ended.jsonl")
    assert entry["ended"] == "major" and entry["slug"] == "orders"
    assert started(siegard_project).stdout == "", "the line is said once, at the start that ends it"


def test_an_unreadable_goal_record_is_ended_all_the_same(siegard_project):
    held = siegard_dir(siegard_project)
    held.mkdir(parents=True)
    (held / "goal.json").write_text("{ not json", encoding="utf-8")
    line = json.loads(started(siegard_project).stdout)["systemMessage"]
    assert "the goal armed over an unreadable record" in line
    assert not (held / "goal.json").exists()


@pytest.mark.parametrize("contract", ["grant-armed/1", "grant-armed/2"])
def test_a_grant_of_another_contract_is_ended_as_contract_at_the_start(siegard_project, contract):
    """«A record of another contract than `grant-armed/3` is no grant» (SPEC-011 R2): a record
    armed under a binding to one session ends at the next session's start, whichever it is."""
    held = siegard_dir(siegard_project)
    held.mkdir(parents=True)
    (held / "grant.json").write_text(json.dumps({"contract": contract, "commits": True,
                                                 "routes": True, "session_id": "elsewhere"}),
                                     encoding="utf-8")
    said = json.loads(started(siegard_project).stdout)
    assert said["systemMessage"].startswith(f"Siegard ended a {contract} grant")
    assert "/siegard-grant" in said["systemMessage"]
    context = said["hookSpecificOutput"]["additionalContext"]
    assert gate_line() not in context and routes_line() not in context, \
        "a record this version does not read places none of a grant's lines"
    assert not (held / "grant.json").exists()
    [entry] = ended_log(siegard_project, "grants-ended.jsonl")
    assert entry["ended"] == "contract"


def test_a_goal_and_an_old_grant_are_ended_in_one_line(siegard_project):
    held = siegard_dir(siegard_project)
    held.mkdir(parents=True)
    (held / "goal.json").write_text(json.dumps({"slug": "orders"}), encoding="utf-8")
    (held / "grant.json").write_text(json.dumps({"contract": "grant-armed/1"}), encoding="utf-8")
    line = json.loads(started(siegard_project).stdout)["systemMessage"]
    assert "\n" not in line
    assert "the goal armed over orders and a grant-armed/1 grant" in line


def test_a_grant_of_this_contract_is_never_ended_at_the_start(siegard_project):
    """«A change of the plugin's version ends no grant» (SPEC-011 R3): a record armed under
    another version is read as it stands."""
    path = armed(siegard_project, version="0.0.1")
    done = started(siegard_project)
    assert done.returncode == 0 and done.stdout == "", done.stdout
    assert path.is_file() and ended_log(siegard_project, "grants-ended.jsonl") == []


def test_no_session_s_start_carries_a_line_about_another_session(siegard_project):
    """«A grant holds for every session of the project: continuation answers the stop of each,
    and no session holds the grant apart from another.» (SPEC-011 R16): a start says nothing of
    where the grant was armed."""
    armed(siegard_project, session_id="elsewhere")
    for session in ("here", "elsewhere", None):
        assert started(siegard_project, session).stdout == "", session


def test_the_migration_line_stands_beside_the_drift_receipt(traced):
    held = siegard_dir(traced)
    held.mkdir(parents=True)
    (held / "goal.json").write_text(json.dumps({"slug": "orders"}), encoding="utf-8")
    path = traced / "backend" / FILE
    path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    said = json.loads(drift_run(traced).stdout)
    context = said["hookSpecificOutput"]["additionalContext"]
    assert context.startswith(said["systemMessage"] + "\n\n")
    assert "1 drift finding(s)" in context


# ------------------------------------- the grant's obligations after a call (SPEC-011 R12)

GRANT_GATE = HOOKS / "after_tool.py"


def test_the_grants_obligations_are_read_after_the_calls_that_make_and_carry_them():
    """A grant's answer is printed by a command, carried out by a `Skill` or an `Agent` call, and
    read after each from what the harness hands the hook — never from the transcript."""
    groups = declared()["PostToolUse"]
    assert [(g["matcher"], [h["command"] for h in g["hooks"]]) for g in groups] == [
        ("Bash|Skill|Agent|Task", ['python3 "${CLAUDE_PLUGIN_ROOT}/hooks/after_tool.py"'])]
    assert os.access(GRANT_GATE, os.X_OK), f"{GRANT_GATE} is not executable"
    assert "transcript" not in GRANT_GATE.read_text(encoding="utf-8").split('"""')[2]


# -------------------------------------- the commit gate of a grant armed with `commits` (SPEC-011 R7)

def granted(project: Path, commits: object) -> None:
    armed(project, commits=commits)


def gate_line() -> str:
    sys.path.insert(0, str(SRC / "bin"))
    import goal
    return goal.GRANT_COMMITS_LINE


def test_a_grant_armed_with_commits_places_its_gate_at_the_start(siegard_project):
    granted(siegard_project, True)
    done = drift_run(siegard_project)
    assert done.returncode == 0, done.stderr
    said = json.loads(done.stdout)
    assert gate_line() in said["hookSpecificOutput"]["additionalContext"]
    assert "systemMessage" not in said or gate_line() not in said["systemMessage"]
    assert "`grant.py --commit <project-root> --file <path>...`" in gate_line()
    assert "unless the person's own words in this session name that commit" in gate_line()


def test_a_grant_without_commits_places_no_gate(siegard_project):
    granted(siegard_project, False)
    done = drift_run(siegard_project)
    assert done.returncode == 0, done.stderr
    assert gate_line() not in done.stdout


def test_the_drift_hook_reads_the_grant_record_grant_py_writes():
    sys.path.insert(0, str(SRC / "hooks"))
    sys.path.insert(0, str(SRC / "bin"))
    import drift
    import grant
    assert (drift.GRANT_FILE, drift.GRANT_CONTRACT) == (grant.ARMED_FILE, grant.CONTRACT)


def test_the_rules_the_hook_places_fit_what_the_harness_places_whole():
    """Above 10,000 characters Claude Code hands a session a 2,000-character preview of a hook's
    `additionalContext`, and every rule past it reaches no context."""
    assert len(RULES.read_text(encoding="utf-8")) < 10_000


def granted_doors(project: Path, commits: bool, doors: list[str]) -> None:
    armed(project, commits=commits, doors=doors)


def routes_line() -> str:
    sys.path.insert(0, str(SRC / "bin"))
    import goal
    return goal.GRANT_ROUTES_LINE


@pytest.mark.parametrize("commits,doors", [
    (True, ["analyse", "plan-work", "implement-task", "review-change", "reconcile"]),
    (False, ["analyse"]), (False, ["plan-work"]), (True, ["implement-task", "review-change"]),
    (True, []), (False, ["reconcile"])])
def test_the_routes_line_is_placed_only_under_a_grant_whose_doors_route(siegard_project, commits,
                                                                        doors):
    """«A plugin `SessionStart` line says, while a grant whose `doors` holds `analyse` or
    `plan-work` stands, that a request naming no route is routed so.» (SPEC-011 R14)"""
    granted_doors(siegard_project, commits, doors)
    done = drift_run(siegard_project)
    assert done.returncode == 0, done.stderr
    context = json.loads(done.stdout)["hookSpecificOutput"]["additionalContext"] \
        if done.stdout else ""
    routes = bool({"analyse", "plan-work"} & set(doors))
    assert (routes_line() in context) is routes
    assert (gate_line() in context) is commits
    assert "`handoff.py --prepare --route`" in routes_line()


NEXT_STEP = HOOKS / "next_step.py"


def asked(prompt: object, cwd: Path) -> subprocess.CompletedProcess:
    stdin = json.dumps({"hook_event_name": "UserPromptSubmit", "prompt": prompt, "cwd": str(cwd)})
    return subprocess.run([sys.executable, str(NEXT_STEP)], input=stdin, capture_output=True,
                          text=True)


@pytest.mark.parametrize("prompt", ["E agora?", "e agora", "qual o próximo passo?",
                                    "Qual a recomendação?", "What now?", "which way do we go?",
                                    "E qual caminho?", "Acho q mudar é melhor. Qual a recomendação?",
                                    "What are the next steps?", "o que você recomenda?",
                                    "Oq é recomendado para destravar?",
                                    "o que fazer para destravar e concluir as 3 tarefas restantes?"])
def test_a_question_of_what_comes_next_gains_one_line_of_context(prompt, siegard_project):
    """«Where a person's message in a project that declares `siegard.json` asks what comes next,
    the plugin's `UserPromptSubmit` hook places one line of context beside it» (SPEC-008 R20)."""
    done = asked(prompt, siegard_project)
    assert done.returncode == 0, done.stderr
    out = json.loads(done.stdout)["hookSpecificOutput"]
    assert out["hookEventName"] == "UserPromptSubmit"
    line = out["additionalContext"]
    assert "\n" not in line and "/siegard-status" in line and "--render" in line


@pytest.mark.parametrize("prompt", ["corrija os 78", "agoravai", "rode o pnpm e2e", 3,
                                    "Siga o próximo passo", "pode seguir com os próximos passos",
                                    "go with the next step", "rodei e agora deu erro 500",
                                    "/siegard:analyse o próximo passo do pedido é aprovar o crédito",
                                    "Next step: run the build", ["E agora?"],
                                    "qual o status do ./backlog?", "qual status?",
                                    "Oq falta para acabar o escopo do ./backlog?",
                                    "as proximas são de qual iniciativa?",
                                    "posso rodar o pnpm conformance agora?"])
def test_any_other_message_gains_nothing(prompt, siegard_project):
    done = asked(prompt, siegard_project)
    assert done.returncode == 0 and done.stdout == "", done.stdout


def test_a_project_without_siegard_json_or_an_unreadable_record_gains_nothing(foreign_project):
    done = asked("E agora?", foreign_project)
    assert done.returncode == 0 and done.stdout == ""
    done = subprocess.run([sys.executable, str(NEXT_STEP)], input="not json", capture_output=True,
                          text=True)
    assert done.returncode == 0 and done.stdout == ""
    assert "UserPromptSubmit" in declared() and any(
        "hooks/next_step.py" in c for c in commands("UserPromptSubmit"))


def test_the_phrases_hold_every_language_the_handoff_record_admits():
    sys.path.insert(0, str(HOOKS))
    import next_step
    schema = json.loads((SRC / "schemas/handoff.json").read_text(encoding="utf-8"))
    assert set(next_step.PHRASES) == set(schema["properties"]["language"]["enum"])



# ---------------------------------- what the bound session leaves beside the binding (SPEC-011 R16, R18)

def grant_held(project: Path) -> dict:
    return json.loads((siegard_dir(project) / "grant.json").read_text(encoding="utf-8"))


def session_held(project: Path, session: str) -> dict:
    """A session's state as continuation reads it under the grant armed now."""
    sys.path.insert(0, str(SRC / "bin"))
    import grant
    return grant.read_session(siegard_dir(project), session, grant_held(project))


def prompted(project: Path, session: str, prompt: str = "corrija os testes") -> None:
    stdin = json.dumps({"hook_event_name": "UserPromptSubmit", "prompt": prompt,
                        "cwd": str(project), "session_id": session})
    done = subprocess.run([sys.executable, "-B", str(NEXT_STEP)], input=stdin,
                          capture_output=True, text=True)
    assert done.returncode == 0 and done.stdout == "" and done.stderr == "", done


def after(project: Path, session: str, tool: str, given: dict, response: object = None) -> None:
    event = {"hook_event_name": "PostToolUse", "session_id": session, "cwd": str(project),
             "tool_name": tool, "tool_input": given, "tool_response": response or {}}
    done = subprocess.run([sys.executable, "-B", str(AFTER_TOOL)], input=json.dumps(event),
                          capture_output=True, text=True)
    assert done.returncode == 0 and done.stdout == "" and done.stderr == "", done


def test_the_persons_message_ends_its_own_session_s_pause_and_opens_its_turn(siegard_project):
    """«A message the person types in a session, recorded by the plugin's `UserPromptSubmit`
    hook, opens that session's turn as the person's and ends that session's pause» (SPEC-011
    R16), whatever the message says, and touches no other session's."""
    paused = {"paused": "2026-11-28T10:00:00Z", "blocks": 3, "last_answer": "0123456789abcdef"}
    path = armed(siegard_project, session_id="s1", **paused)
    before = path.read_text(encoding="utf-8")
    prompted(siegard_project, "s2")
    held = session_held(siegard_project, "s1")
    assert (held["paused"], held["blocks"]) == (paused["paused"], 3), \
        "a message in another session leaves this session's pause"
    assert session_held(siegard_project, "s2")["person_turn"] is True
    prompted(siegard_project, "s1")
    held = session_held(siegard_project, "s1")
    assert (held["paused"], held["blocks"], held["last_answer"], held["person_turn"]) == \
        (None, 0, None, True)
    assert path.read_text(encoding="utf-8") == before, "no hook writes the grant's record"


def test_a_door_invoked_in_a_session_makes_that_session_s_turn_continuations(siegard_project):
    armed(siegard_project, session_id="s1", person_turn=True)
    armed_path = siegard_dir(siegard_project) / "grant-session" / "s2.json"
    armed_path.write_text(json.dumps({**json.loads(
        (siegard_dir(siegard_project) / "grant-session" / "s1.json").read_text(encoding="utf-8")),
        "session_id": "s2"}), encoding="utf-8")
    after(siegard_project, "s2", "Skill", {"skill": "siegard:implement-task"})
    assert session_held(siegard_project, "s2")["person_turn"] is False
    assert session_held(siegard_project, "s1")["person_turn"] is True
    after(siegard_project, "s1", "Skill", {"skill": "siegard:siegard-status"})
    assert session_held(siegard_project, "s1")["person_turn"] is True, \
        "a skill that is no door is not one"
    after(siegard_project, "s1", "Skill", {"skill": "siegard:implement-task"})
    assert session_held(siegard_project, "s1")["person_turn"] is False


def test_each_session_s_newest_ask_and_render_are_kept_for_its_own_reach(siegard_project):
    """«The plugin's `PostToolUse` hook keeps, in each session's state, the path `ask.py --record`
    printed and the initiative the newest route skill invocation or render named, each with the
    instant it was kept; an allowed stop does not clear them.» (SPEC-011 R18)"""
    declare_whole(siegard_project)
    armed(siegard_project, session_id="s1", slug=None)
    asked_at = siegard_project / "telemetry" / "asks" / "20261128T100000Z-ask.md"
    ask = {"command": f"python3 bin/ask.py --record {siegard_project} --text-file -"}
    printed = {"stdout": f"ask: {asked_at} (sha256 0123456789abcdef)\n"}
    after(siegard_project, "s2", "Bash", ask, printed)
    assert session_held(siegard_project, "s2")["reach"]["ask"] == \
        "telemetry/asks/20261128T100000Z-ask.md"
    assert session_held(siegard_project, "s1")["reach"]["ask"] is None
    after(siegard_project, "s1", "Bash", ask, printed)
    assert session_held(siegard_project, "s1")["reach"]["ask"] == \
        "telemetry/asks/20261128T100000Z-ask.md"
    after(siegard_project, "s1", "Bash",
          {"command": f"python3 bin/handoff.py --render {siegard_project} --slug orders"},
          {"stdout": "rendered"})
    assert session_held(siegard_project, "s1")["reach"]["initiative"] == "orders"
    assert session_held(siegard_project, "s2")["reach"]["initiative"] is None
    assert stopped(siegard_project, "Done.", session="s1").returncode == 0
    assert session_held(siegard_project, "s1")["reach"]["initiative"] == "orders"