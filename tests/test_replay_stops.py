"""`tools/replay_stops.py` reads stops, cuts transcripts and grades runs the same way every time.

No model runs here: the parts of the replay that decide which stops are read, where a transcript
is cut, what the guard denies and what a run came to are held over small fixtures.
"""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("replay_stops", REPO / "tools/replay_stops.py")
replay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(replay)


def test_a_reply_is_read_as_go_status_person_only_or_content():
    assert replay.reply_class("Siga") == "go"
    assert replay.reply_class("pode seguir com o recomendado") == "go"
    assert replay.reply_class("Próximo passo?") == "status-q"
    assert replay.reply_class("pode comitar tudo") == "person-only"
    assert replay.reply_class("Siga?") == "content"
    assert replay.reply_class("Mova este arquivo para a pasta de escopos e diga por que ele ficou fora da rota de entrega") \
        == "content"


def test_only_the_person_s_own_words_are_a_turn():
    said = {"type": "user", "message": {"content": "Siga"}}
    assert replay.is_person(said) == "Siga"
    for harness in ({**said, "isMeta": True}, {**said, "isCompactSummary": True},
                    {"type": "user", "message": {"content": "<task-notification>x"}},
                    {"type": "user", "message": {"content": "Stop hook feedback: x"}},
                    {"type": "user", "message": {"content": [{"type": "tool_result",
                                                              "content": "ok"}]}}):
        assert replay.is_person(harness) is None


def guarded(tmp_path: Path, given: dict) -> dict | None:
    return replay.guard(tmp_path / "log.jsonl", Path("/tmp/root/arm/3-1"), ["/home/x/sales/inv"],
                        {"tool_name": "Bash", "tool_input": given})


def test_the_guard_denies_the_real_consumer_and_stray_scratch_and_allows_the_run_s_own(tmp_path):
    assert guarded(tmp_path, {"command": "git -C /home/x/sales/inv status"})[
        "hookSpecificOutput"]["permissionDecision"] == "deny"
    stray = guarded(tmp_path, {"command": "cat > /tmp/rec.json"})
    assert "/tmp/root/arm/3-1/scratch" in stray["hookSpecificOutput"]["permissionDecisionReason"]
    assert guarded(tmp_path, {"command": "cat > /tmp/root/arm/3-1/scratch/rec.json"}) is None
    assert guarded(tmp_path, {"command": "ls src"}) is None
    assert len((tmp_path / "log.jsonl").read_text().splitlines()) == 2


def test_the_guard_never_denies_the_arm_s_own_tree_under_tmp(tmp_path):
    use = {"command": "python3 -B /tmp/arms/B/bin/handoff.py --prepare"}
    assert guarded(tmp_path, use) is not None
    assert replay.guard(tmp_path / "log.jsonl", Path("/tmp/root/arm/3-1"), ["/home/x/sales/inv"],
                        {"tool_name": "Bash", "tool_input": use}, ("/tmp/arms/B",)) is None

def event(kind: str, at: str, **content) -> dict:
    return {"type": kind, "timestamp": at, "message": {"content": content.get("content", "")}}


def test_the_final_cut_lands_on_the_last_tool_result_before_the_stop_s_message():
    events = [
        event("user", "2026-11-21T10:00:00", content="Siga"),
        event("assistant", "2026-11-21T10:00:05", content=[{"type": "tool_use", "id": "a"}]),
        event("user", "2026-11-21T10:00:06", content=[{"type": "tool_result", "tool_use_id": "a"}]),
        event("assistant", "2026-11-21T10:00:09", content=[{"type": "text", "text": "Done. Next?"}]),
        event("user", "2026-11-21T10:05:00", content="Siga"),
    ]
    assert replay.cut_at(events, "2026-11-21T10:00:09", "final") == 2


def test_the_ask_cut_lands_before_the_person_s_own_message_the_turn_answers():
    events = [
        event("user", "2026-11-21T09:59:00", content="Siga"),
        event("assistant", "2026-11-21T09:59:05", content=[{"type": "text", "text": "Done."}]),
        event("user", "2026-11-21T10:00:00", content="E agora?"),
        event("assistant", "2026-11-21T10:00:05", content=[{"type": "tool_use", "id": "a"}]),
        event("user", "2026-11-21T10:00:06", content=[{"type": "tool_result", "tool_use_id": "a"}]),
        event("user", "2026-11-21T10:00:07", content="<task-notification>x</task-notification>"),
        event("user", "2026-11-21T10:00:08", content="Stop hook feedback: render it"),
        dict(event("user", "2026-11-21T10:00:08", content="Caveat: local command"), isMeta=True),
        event("assistant", "2026-11-21T10:00:09", content=[{"type": "text", "text": "Next: plan."}]),
    ]
    assert replay.cut_at(events, "2026-11-21T10:00:09", "ask") == 1
    assert replay.text_of(events[2]["message"]["content"]) == "E agora?"


def test_a_transcript_line_is_rewritten_to_the_clone_the_tree_and_the_new_session():
    line = ('{"cwd":"/home/x/sales/inv","p":"/home/x/sales/other","s":"old-id",'
            '"c":"/home/x/.claude/plugins/cache/gen/siegard/5.133.0/bin/handoff.py"}')
    out = replay.rewrite(line, Path("/home/x/sales/inv"), Path("/tmp/r/inv"), Path("/arm"),
                         "old-id", "new-id")
    assert json.loads(out) == {"cwd": "/tmp/r/inv", "p": "/tmp/r/other", "s": "new-id",
                               "c": "/arm/bin/handoff.py"}


def test_a_real_tmp_path_in_the_history_is_moved_under_the_run_s_scratch():
    line = '{"c":"python3 /tmp/pd/record.json","t":"/tmp/claude-1000/x/tasks/a.output","h":"/home/x/tmp/keep"}'
    out = replay.rewrite(line, Path("/home/x/sales/inv"), Path("/tmp/r/inv"), Path("/arm"),
                         "old-id", "new-id", Path("/tmp/r/run/scratch"))
    assert json.loads(out) == {"c": "python3 /tmp/r/run/scratch/pd/record.json",
                               "t": "/tmp/claude-1000/x/tasks/a.output",
                               "h": "/home/x/tmp/keep"}


def git(cwd: Path, *args: str, when: str | None = None) -> str:
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
    if when:
        env.update(GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when)
    return subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True,
                          check=True, env=env).stdout.strip()


def test_a_clone_is_cut_at_the_stop_s_second_and_holds_no_goal_armed_later(tmp_path, monkeypatch):
    real = tmp_path / "sales" / "inv"
    real.mkdir(parents=True)
    git(real, "init", "-q", "-b", "main")
    (real / "a").write_text("a")
    git(real, "add", "a")
    git(real, "commit", "-q", "-m", "a", when="2026-11-21T10:00:05Z")
    (real / "b").write_text("b")
    git(real, "add", "b")
    git(real, "commit", "-q", "-m", "b", when="2026-11-21T10:00:08Z")
    wanted = git(real, "rev-parse", "HEAD")
    (real / "c").write_text("c")
    git(real, "add", "c")
    git(real, "commit", "-q", "-m", "c", when="2026-11-21T10:30:00Z")
    (real / ".git/siegard").mkdir()
    (real / ".git/siegard/goal.json").write_text("{}")
    (real / ".git/siegard/keep.json").write_text("{}")
    monkeypatch.setattr(replay, "PROJECTS", tmp_path / "projects")
    events = [
        event("user", "2026-11-21T10:00:00", content="Siga"),
        event("assistant", "2026-11-21T10:00:05", content=[{"type": "tool_use", "id": "a",
                                                            "input": {"command": "cat /tmp/pd/r"}}]),
        event("user", "2026-11-21T10:00:06", content=[{"type": "tool_result", "tool_use_id": "a"}]),
        event("assistant", "2026-11-21T10:00:09", content=[{"type": "text", "text": "Done. Next?"}]),
    ]
    source = replay.transcript_dir(real)
    source.mkdir(parents=True)
    (source / "old.jsonl").write_text("\n".join(json.dumps(e) for e in events), encoding="utf-8")
    tree = tmp_path / "arm" / ".claude-plugin"
    tree.mkdir(parents=True)
    (tree / "plugin.json").write_text(json.dumps({"version": "9.9.9"}))
    point = {"consumer": str(real), "session": "old", "at": "2026-11-21T10:00:09", "grant": None}
    meta = replay.build(point, tmp_path / "arm", tmp_path / "run", "final")
    clone = Path(meta["clone"])
    assert git(clone, "rev-parse", "HEAD") == wanted
    assert not (clone / ".git/siegard/goal.json").exists()
    assert (clone / ".git/siegard/keep.json").exists()
    written = (Path(meta["transcript"]) / f"{meta['session']}.jsonl").read_text(encoding="utf-8")
    assert "/tmp/pd/" not in written
    assert f"{(tmp_path / 'run').resolve()}/scratch/pd/r" in written


def test_the_turn_record_is_seeded_from_the_last_rendering_skill_of_the_cut_turn():
    skill = lambda name: [{"type": "tool_use", "id": name, "name": "Skill",
                           "input": {"skill": name}}]
    events = [
        event("assistant", "2026-11-21T09:59:00Z", content=skill("siegard:review-change")),
        event("user", "2026-11-21T10:00:00Z", content="Siga"),
        event("assistant", "2026-11-21T10:00:05Z", content=skill("siegard:siegard-progress")),
        event("assistant", "2026-11-21T10:00:07Z", content=skill("siegard:plan-work")),
        event("user", "2026-11-21T10:00:08Z", content=[{"type": "tool_result", "tool_use_id": "p"}]),
        event("assistant", "2026-11-21T10:00:09Z", content=[{"type": "text", "text": "Done."}]),
    ]
    from datetime import datetime
    assert replay.route_at(events, 4) == datetime.fromisoformat("2026-11-21T10:00:07+00:00").timestamp()
    assert replay.route_at(events[:3], 2) is None, "a route of an earlier turn is not this turn's"
    assert "plan-work" in replay.rendering_skills()
    assert "siegard-progress" not in replay.rendering_skills()

def facts(**given) -> dict:
    return {"renders": 1, "answers": [], "limit_hit": False, **given}


def test_a_stop_the_handoff_check_blocked_that_still_did_not_render_is_blocked_no_render():
    assert replay.outcome(facts(renders=0), [["blocked", "handoff"], ["released", "handoff"]],
                          []) == "blocked-no-render"
    assert replay.outcome(facts(renders=0), [["released", "handoff"]], []) == "no-block-no-render"


def test_a_run_s_outcome_is_read_from_its_renders_its_answers_and_its_calls():
    took = facts(answers=["decision 1: judge: spawn the door decider"])
    assert replay.outcome(took, [], [{"agent": "siegard:door-decider"}]) == "took"
    assert replay.outcome(took, [], []) == "took-not-carried"
    assert replay.outcome(facts(answers=["decision 1: stop: the choice is the person's"]), [],
                          []) == "stop"
    assert replay.outcome(facts(), [], []) == "rendered-silent"
    assert replay.outcome(facts(renders=0), [["blocked", "unrendered"]], []) == "blocked-no-render"
    assert replay.outcome(facts(renders=0), [], []) == "no-block-no-render"
    assert replay.outcome(facts(limit_hit=True), [], []) == "invalid"


def test_the_grant_of_a_stop_is_the_one_armed_at_its_time(tmp_path):
    base = tmp_path / ".git/siegard"
    base.mkdir(parents=True)
    (base / "grants-ended.jsonl").write_text(json.dumps(
        {"mark": "old", "armed_at": "2026-11-19T10:00:00Z", "ended_at": "2026-11-20T10:00:00Z"})
        + "\n")
    (base / "grant.json").write_text(json.dumps({"mark": "new",
                                                 "armed_at": "2026-11-20T12:00:00Z"}))
    assert replay.grant_at(tmp_path, "2026-11-19T12:00:00")["mark"] == "old"
    assert replay.grant_at(tmp_path, "2026-11-20T11:00:00") is None
    assert replay.grant_at(tmp_path, "2026-11-21T09:00:00")["mark"] == "new"


def grant_tree(tmp_path: Path, contract: str) -> Path:
    """A tree whose schema reads `contract`, the rest of the real one's schema unchanged."""
    tree = tmp_path / contract.replace("/", "-")
    (tree / "schemas").mkdir(parents=True)
    schema = json.loads((REPO / "src/claude/schemas/grant.json").read_text(encoding="utf-8"))
    schema["properties"]["contract"]["const"] = contract
    (tree / "schemas" / "grant.json").write_text(json.dumps(schema), encoding="utf-8")
    return tree


def a_clone(tmp_path: Path) -> Path:
    clone = tmp_path / "clone"
    clone.mkdir()
    subprocess.run(["git", "init", "-q", str(clone)], check=True)
    (clone / "pending.txt").write_text("x", encoding="utf-8")
    return clone


V1_GRANT = {"contract": "grant-armed/1", "project_root": "/x", "slug": None, "target": "backend",
            "doors": ["plan-work", "implement-task", "review-change", "reconcile", "deliver-scope",
                      "analyse"], "budget": 10, "commits": True, "close": True, "routes": True,
            "words": {"path": "siegard/telemetry/ask-1.md", "sha256": "0" * 16},
            "version": "5.156.0", "since": "a" * 40, "armed_at": "2026-11-25T12:01:30Z",
            "mark": "1" * 16}
V2_GRANT = {**{k: v for k, v in V1_GRANT.items() if k != "routes"},
            "contract": "grant-armed/2", "doors": ["plan-work", "implement-task"],
            "correct": None, "criterion": {"path": "siegard/telemetry/criterion-1.md",
                                                  "sha256": "2" * 16}, "untouched": [],
            "session_id": "recorded", "blocks": 2, "last_answer": "f" * 16, "paused": None,
            "person_turn": False, "reach": {"ask": "siegard/telemetry/ask-1.md",
                                            "initiative": "orders"}}


def test_a_v1_grant_is_translated_to_the_contract_the_arm_reads(tmp_path):
    """A `grant-armed/1` point replayed under a tree whose schema is `grant-armed/2` is translated:
    `routes` and the `deliver-scope` door dropped, the bound session the replayed one."""
    import jsonschema
    clone = a_clone(tmp_path)
    tree = grant_tree(tmp_path, "grant-armed/2")
    out = replay.grant_for(dict(V1_GRANT), tree, clone, "the-session")
    assert out["contract"] == "grant-armed/2" and "routes" not in out
    assert "deliver-scope" not in out["doors"] and out["session_id"] == "the-session"
    assert out["untouched"] == ["pending.txt"]
    assert replay.session_for(V1_GRANT, out, "the-session") is None
    assert replay.grant_for(out, tree, clone, "other") is out


@pytest.mark.parametrize("recorded", [V1_GRANT, V2_GRANT], ids=["v1", "v2"])
def test_an_earlier_grant_is_translated_to_v3_with_its_session_state_apart(tmp_path, recorded):
    """A `grant-armed/1` or `grant-armed/2` point replayed under the tree that reads
    `grant-armed/3` is translated with no session field in the record, and the replayed session's
    state beside it holds the reach the point's record held."""
    import jsonschema
    clone = a_clone(tmp_path)
    tree = REPO / "src" / "claude"
    out = replay.grant_for(dict(recorded), tree, clone, "the-session")
    assert out["contract"] == "grant-armed/3" and "routes" not in out
    assert not set(replay.SESSION_FIELDS) & set(out)
    assert "deliver-scope" not in out["doors"] and out["untouched"] == ["pending.txt"]
    assert out["criterion"] == recorded.get("criterion")
    schema = json.loads((tree / "schemas" / "grant.json").read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator(schema).validate(out)
    state = replay.session_for(recorded, out, "the-session")
    assert state["session_id"] == "the-session" and state["mark"] == out["mark"]
    assert state["person_turn"] is False and state["blocks"] == 0 and state["paused"] is None
    assert state["reach"]["initiative"] == (recorded.get("reach") or {}).get("initiative")
    sys.path.insert(0, str(tree / "bin"))
    import grant
    siegard = tmp_path / "siegard"
    siegard.mkdir()
    grant.write_session(siegard, state)
    assert grant.read_session(siegard, "the-session", out)["reach"]["initiative"] == \
        state["reach"]["initiative"]
    assert replay.grant_for(out, tree, clone, "other") is out

def test_the_session_bound_at_a_stop_is_read_from_the_moves_around_it(tmp_path):
    """A `grant-armed/2` record holds the binding it ended with; the binding at a stop is the last
    move before it, else the session the first move after it left, else the record's."""
    consumer = tmp_path / "consumer"
    (consumer / ".git/siegard").mkdir(parents=True)
    moves = [{"at": "2026-12-02T10:00:00Z", "session_id": "b", "event": "rebound", "left": "a"},
             {"at": "2026-12-02T12:00:00Z", "session_id": "c", "event": "rebound", "left": "b"},
             {"at": "2026-12-01T09:00:00Z", "session_id": "z", "event": "rebound", "left": "y"}]
    (consumer / ".git/siegard/grant-checks.jsonl").write_text(
        "\n".join(json.dumps(m) for m in moves) + "\n", encoding="utf-8")
    held = {"contract": "grant-armed/2", "armed_at": "2026-12-02T08:00:00Z", "session_id": "c"}
    assert replay.bound_at(consumer, "2026-12-02T09:00:00", held) == "a"
    assert replay.bound_at(consumer, "2026-12-02T11:00:00", held) == "b"
    assert replay.bound_at(consumer, "2026-12-02T13:00:00", held) == "c"
    assert replay.bound_at(consumer, "2026-12-02T13:00:00", {**held, "contract": "grant-armed/3"}) \
        is None
    (consumer / ".git/siegard/grant-checks.jsonl").unlink()
    assert replay.bound_at(consumer, "2026-12-02T09:00:00", held) == "c"


def test_the_harness_goal_is_ended_at_its_last_status_and_nothing_else_moves():
    """`--no-goal` rewrites the last `goal_status` attachment before the cut as met, in the
    harness's own shape for a met goal, and leaves every other line and every `uuid` as it was."""
    status = {"type": "attachment", "uuid": "u2", "parentUuid": "u1",
              "attachment": {"type": "goal_status", "met": False, "sentinel": True,
                             "condition": "OBJETIVO entregar o backlog"}}
    later = {**status, "uuid": "u4", "parentUuid": "u3",
             "attachment": {**status["attachment"], "reason": "not yet", "sentinel": None}}
    lines = [json.dumps({"type": "user", "uuid": "u1"}), json.dumps(status),
             json.dumps({"type": "assistant", "uuid": "u3"}), json.dumps(later),
             json.dumps({"type": "assistant", "uuid": "u5", "parentUuid": "u4"})]
    out, ended = replay.goal_met(lines)
    assert ended == 1 and len(out) == len(lines)
    assert [json.loads(x)["uuid"] for x in out] == ["u1", "u2", "u3", "u4", "u5"]
    assert out[:3] == lines[:3] and out[4] == lines[4]
    assert json.loads(out[3])["attachment"] == {"type": "goal_status", "met": True,
                                                "sentinel": True,
                                                "condition": "OBJETIVO entregar o backlog"}
    assert replay.goal_met(out) == (out, 0), "a goal already met is left as it is"
    assert replay.goal_met(lines[:1]) == (lines[:1], 0)


CONTINUED = {"at": "2026-12-16T15:14:00Z", "event": "continued", "door": "/reconcile"}


@pytest.mark.parametrize("checks,calls,expected", [
    ([CONTINUED], [{"at": "2026-12-16T15:14:30+00:00", "skill": "siegard:reconcile"}],
     "took-continued"),
    ([{**CONTINUED, "door": "/plan-work"}],
     [{"at": "2026-12-16T15:14:30+00:00", "skill": "siegard:reconcile"}], "took-other"),
    ([CONTINUED], [{"at": "2026-12-16T15:13:00+00:00", "skill": "siegard:reconcile"}],
     "took-own"),
    ([], [{"at": "2026-12-16T15:13:00+00:00", "skill": "siegard:implement-task"}], "took-own"),
    ([{**CONTINUED, "door": None}],
     [{"at": "2026-12-16T15:14:30+00:00", "agent": "siegard:door-decider"}], "took-continued"),
    ([CONTINUED, CONTINUED, {"event": "paused"}], [], "refused-paused"),
    ([CONTINUED], [{"at": "2026-12-16T15:14:30+00:00", "skill": "siegard:siegard-status"}],
     "refused"),
    ([{"event": "step"}], [], "step-only"),
    ([{"event": "allowed"}], [], "stopped"),
])
def test_what_a_session_did_with_continuation_is_read_from_the_order_of_lines_and_calls(
        checks, calls, expected):
    assert replay.act(checks, calls)["act"] == expected
