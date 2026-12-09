"""The grant is the person's words decided in advance, and a script answers what they let a stop do
(SPEC-011).

Each test builds a consumer repository under git, arms a grant the way `/siegard-grant` does, and
asks `grant.py` as a session would. One test per bound the requirements name, so a gate that
stopped being held leaves its test red rather than every test green.

The session a command runs in is the harness's `CLAUDE_CODE_SESSION_ID`; every test runs under
`BOUND`, so the grant it arms is bound to the session that asks it, unless the test names another.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pytest
import yaml

import goal
import grant as grant_script
from conftest import derive_plan

REPO = Path(__file__).resolve().parent.parent
BIN = REPO / "src/claude/bin"
SLUG = "s"
TASK = "task/checkout/record-order"
VERSION = json.loads((REPO / "src/claude/.claude-plugin/plugin.json").read_text())["version"]
WORDS = "autorizo as portas do plano e os commits da rota; feche a iniciativa quando tudo estiver entregue."
BOUND = "bound-session"
SESSION = grant_script.SESSION_VARIABLE
FIVE = ["analyse", "plan-work", "implement-task", "review-change", "reconcile"]


@pytest.fixture(autouse=True)
def bound_session(monkeypatch):
    """Every command a test runs is run by the bound session, as the harness names it."""
    monkeypatch.setenv(SESSION, BOUND)
    monkeypatch.delenv(grant_script.GATE_VARIABLE, raising=False)


# ----------------------------------------------------------------- the consumer repository


def git(home: Path, *args: str) -> str:
    done = subprocess.run(["git", "-C", str(home), "-c", "user.name=t", "-c", "user.email=t@t",
                           *args], capture_output=True, text=True, check=True)
    return done.stdout.strip()


def commit(home: Path, message: str, *paths: str) -> str:
    git(home, "add", "--", *(paths or ["."]))
    git(home, "commit", "-q", "-m", message)
    return git(home, "rev-parse", "HEAD")


def derive_delivery(home: Path) -> None:
    done = subprocess.run([sys.executable, "-B", str(BIN / "deliver.py"),
                           str(home / "deliveries" / SLUG), str(home / "plans" / SLUG),
                           str(home / "target"), str(home / "specification")],
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stdout + done.stderr


REVIEW = {
    "target": "app",
    "title": "Checkout, first review",
    "summary": "What the passes found.",
    "reviewed": ["src/orders/place.ts", "tests/place.spec.ts"],
    "tasks": [TASK],
    "passes": [
        {"pass": "coverage"},
        {"pass": "conformance"},
        {"pass": "standard", "missing": "this project has authored no standard"},
        {"pass": "failures", "missing": "no run was captured"},
    ],
    "coverage": [{"criterion": "Submitting a valid order returns its order_number.",
                  "state": "covered",
                  "tests": [{"file": "tests/place.spec.ts",
                             "name": "returns the order_number for a valid submission"}]}],
    "unpaired": [],
}


@pytest.fixture
def project(tmp_path, root, work, delivery, target, sound_delivery):
    """The fixture roots under one git repository, with the plan committed before the grant was
    armed and the delivery held back, so each test commits it as the run would."""
    home = tmp_path
    (home / "plans").mkdir()
    shutil.move(str(work), str(home / "plans" / SLUG))
    held = home.parent / f"{home.name}-held-delivery"
    shutil.move(str(delivery), str(held))
    (target / "siegard.json").unlink()
    (home / "siegard.json").write_text(json.dumps({
        "specification_root": "specification", "targets": {"app": "target"},
        "work_root": "plans", "delivery_root": "deliveries", "telemetry_root": "telemetry",
    }), encoding="utf-8")
    derive_plan(home / "plans" / SLUG, root)
    git(home, "init", "-q")
    since = commit(home, "the project before the grant")
    return {"home": home, "since": since, "held": held}


def deliver(project: dict) -> None:
    home = project["home"]
    (home / "deliveries").mkdir(exist_ok=True)
    shutil.move(str(project["held"]), str(home / "deliveries" / SLUG))
    derive_delivery(home)
    commit(home, f"siegard {SLUG}: deliver record-order", "deliveries")


def review(project: dict) -> None:
    home = project["home"]
    path = home / "deliveries" / SLUG / "review" / "first.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("---\n" + yaml.safe_dump(REVIEW, sort_keys=False)
                    + "---\n## What it is\nProse for a reader.\n\n## Notes\nNone.\n",
                    encoding="utf-8")
    derive_delivery(home)
    commit(home, f"siegard {SLUG}: review", "deliveries")


def measure(project: dict) -> None:
    home = project["home"]
    (home / "telemetry").mkdir(exist_ok=True)
    (home / "telemetry" / "report.json").write_text("{}\n", encoding="utf-8")
    commit(home, f"siegard {SLUG}: measure", "telemetry",
           *(["deliveries"] if (home / "deliveries").is_dir() else []))


def grant(*args: str, stdin: str | None = None,
          session: str | None = BOUND) -> subprocess.CompletedProcess:
    env = {key: value for key, value in os.environ.items() if key != SESSION}
    if session is not None:
        env[SESSION] = session
    root = Path(args[1]) if len(args) > 1 and Path(args[1]).is_dir() else None
    return subprocess.run([sys.executable, "-B", str(BIN / "grant.py"), *args],
                          input=stdin, capture_output=True, text=True, env=env, cwd=root)


def next_free_second(home: Path) -> None:
    """An ask is recorded once per second and never overwritten, so a test arming twice waits
    out a second whose ask is already recorded rather than meet that refusal."""
    sys.path.insert(0, str(BIN))
    import ask
    try:
        root = ask.telemetry_root(home)
    except Exception:
        return
    while (root / f"ask-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}.md").exists():
        time.sleep(0.05)


def end_the_arming_turn(home: Path) -> None:
    """The turn that armed the grant gone — a door's entry point was invoked after it — so a
    stop or a render is answered as the grant answers it (SPEC-011 R16)."""
    path = home / ".git" / "siegard" / "grant.json"
    if path.is_file():
        held = json.loads(path.read_text(encoding="utf-8"))
        held["person_turn"] = False
        path.write_text(json.dumps(held), encoding="utf-8")


def arm(project: dict, *flags: str, words: str = WORDS, slug: str | None = SLUG,
        session: str | None = BOUND, person_turn: bool = False):
    named = ["--slug", slug] if slug else []
    next_free_second(project["home"])
    done = grant("--arm", str(project["home"]), *named, *flags, "--words-file", "-", stdin=words,
                 session=session)
    if done.returncode == 0 and not person_turn:
        end_the_arming_turn(project["home"])
    return done


def armed(project: dict) -> Path:
    return project["home"] / ".git" / "siegard" / "grant.json"


def record_of(project: dict) -> dict:
    return json.loads(armed(project).read_text(encoding="utf-8"))


def handoff(*decisions: dict) -> dict:
    return {"contract_version": "handoff/1", "kind": "decision", "decisions": list(decisions),
            "report": "/tmp/report.md"}


def door(word: str, entry: str, answer: str, refused: list[str] | None = None) -> dict:
    check = {"answer": answer}
    if refused:
        check["refused"] = refused
    return {"reply_word": word, "what_it_does": f"runs {entry}", "entry": entry, "check": check}


def decide(project: dict, record: dict, tmp_path: Path,
           slug: str | None = None, session: str | None = BOUND) -> subprocess.CompletedProcess:
    path = tmp_path / "record.json"
    path.write_text(json.dumps(record), encoding="utf-8")
    named = ["--slug", slug] if slug else []
    return grant("--decide", str(project["home"]), "--record", str(path), *named,
                 session=session)


def with_recommended(entry: str, answer: str, *others: dict) -> dict:
    recommended = {"door": f"runs {entry}", "why": "w", "reverses_if": "r", "reply_word": "a",
                   "entry": entry, "check": {"answer": answer}}
    return {"ask": "what next?", "recommended": recommended, "others": list(others),
            "if_none": "nothing runs"}


# ------------------------------------------------------------------------- arming (R1, R2)


def test_arming_records_the_words_verbatim_under_their_digest(project):
    result = arm(project, "--doors", "plan-work,implement-task", "--budget", "2", "--commits",
                 person_turn=True)
    assert result.returncode == 0, result.stdout + result.stderr
    held = record_of(project)
    assert held["contract"] == "grant-armed/2" and held["slug"] == SLUG
    assert held["doors"] == ["plan-work", "implement-task"] and held["budget"] == 2
    assert held["commits"] is True and held["close"] is False
    assert held["correct"] is None and held["criterion"] is None
    assert held["version"] == VERSION and held["since"] == project["since"]
    words = project["home"] / held["words"]["path"]
    assert words.read_text(encoding="utf-8") == WORDS
    assert held["words"]["sha256"] == hashlib.sha256(WORDS.encode()).hexdigest()[:16]
    assert held["session_id"] == BOUND and held["blocks"] == 0 and held["paused"] is None
    assert held["last_answer"] is None and held["person_turn"] is True
    assert held["reach"] == {"ask": None, "initiative": None}
    assert f"bound session: {BOUND}" in result.stdout.splitlines()


def ended_grants(project: dict) -> list[dict]:
    log = armed(project).parent / "grants-ended.jsonl"
    if not log.is_file():
        return []
    return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]


def test_arming_over_a_grant_armed_under_another_version_replaces_a_grant_that_stands(project):
    """«A change of the plugin's version ends no grant» (SPEC-011 R3): a grant armed under
    another version still stands, so arming over it replaces it."""
    assert arm(project, "--commits").returncode == 0
    old = record_of(project)
    armed(project).write_text(json.dumps({**old, "version": "0.0.1"}), encoding="utf-8")
    again = arm(project, "--doors", "plan-work")
    assert again.returncode == 0, again.stdout + again.stderr
    assert f"ended: the grant armed at {old['armed_at']} is replaced by this arming" in again.stdout
    assert record_of(project)["doors"] == ["plan-work"]
    [gone] = ended_grants(project)
    assert gone["ended"] == "replaced" and gone["version"] == "0.0.1"


def test_arming_over_a_grant_that_stands_replaces_it_and_says_what_it_held(project):
    """«An arming over a grant that still stands ends it in that log as `replaced`, says what it
    held» (SPEC-011 R3): no `--clear` first, the old grant kept in the ended log, the new one its own."""
    assert arm(project, "--commits", "--budget", "3").returncode == 0
    old = record_of(project)
    again = arm(project, "--doors", "plan-work", slug=None)
    assert again.returncode == 0, again.stdout + again.stderr
    assert f"ended: the grant armed at {old['armed_at']} is replaced by this arming — it covered " \
           f"{SLUG}" in again.stdout
    assert f"mark (grant sha256 {old['mark']})" in again.stdout and "budget 3, commits yes" in again.stdout
    new = record_of(project)
    assert new["doors"] == ["plan-work"] and new["slug"] is None and new["commits"] is False
    assert new["mark"] != old["mark"] and new["budget"] == 0
    [gone] = ended_grants(project)
    assert gone["ended"] == "replaced" and gone["reason"] == "replaced by a new arming"
    assert gone["mark"] == old["mark"] and gone["commits"] is True


def test_the_replacing_grant_budget_counts_only_its_own_mark(project):
    assert arm(project, "--budget", "1").returncode == 0
    first = record_of(project)["mark"]
    assert arm(project, "--budget", "2").returncode == 0
    held = record_of(project)
    assert held["mark"] != first and held["budget"] == 2


def test_a_refused_arming_leaves_a_standing_grant_in_place(project):
    assert arm(project, "--commits").returncode == 0
    old = record_of(project)
    refused = arm(project, "--doors", "close-plan")
    assert refused.returncode == 1 and "close-plan is outside" in refused.stdout
    nothing = arm(project, "--doors", "none")
    assert nothing.returncode == 1 and "no clause is named" in nothing.stdout
    assert record_of(project) == old and ended_grants(project) == []


def close_committed(project: dict) -> None:
    (project["home"] / "plans" / SLUG / "closure.md").write_text("closed\n", encoding="utf-8")
    commit(project["home"], "the closure", f"plans/{SLUG}/closure.md")


def test_arming_over_a_grant_whose_initiative_closed_ends_it_and_arms(project):
    assert arm(project, "--commits").returncode == 0
    close_committed(project)
    next_free_second(project["home"])
    words_only = grant("--arm", str(project["home"]), "--commits", "--words-file", "-",
                       stdin=WORDS)
    assert words_only.returncode == 0, words_only.stdout + words_only.stderr
    assert "holds a closure.md" in words_only.stdout
    assert [g["ended"] for g in ended_grants(project)] == ["ended"]


def test_a_refused_arming_leaves_a_grant_of_another_version_in_place(project):
    """Nothing is written on a refusal: the old record is moved only where the new one is armed."""
    assert arm(project, "--commits").returncode == 0
    old = {**record_of(project), "version": "0.0.1"}
    armed(project).write_text(json.dumps(old), encoding="utf-8")
    refused = arm(project, "--doors", "close-plan")
    assert refused.returncode == 1 and "close-plan is outside" in refused.stdout
    assert record_of(project) == old and ended_grants(project) == []


@pytest.mark.parametrize("flags,expected", [
    (("--doors", "close-plan"), "close-plan is outside `doors`"),
    (("--doors", "plan-work,reconcile,commit"), "commit is outside `doors`"),
    (("--doors", "none"), "no clause is named"),
    (("--doors", "none", "--budget", "2", "--commits"), "a budget of judged doors needs `doors`"),
])
def test_arming_refuses_what_the_requirements_leave_out(project, flags, expected):
    result = arm(project, *flags)
    assert result.returncode == 1, result.stdout
    assert expected in result.stdout
    assert not armed(project).exists()


def test_arming_over_an_initiative_that_is_not_live_is_refused(project):
    result = arm(project, "--commits", slug="nowhere")
    assert result.returncode == 1 and "names no live initiative" in result.stdout
    closed = project["home"] / "plans" / SLUG / "closure.md"
    closed.write_text("closed\n", encoding="utf-8")
    result = arm(project, "--commits")
    assert result.returncode == 1 and f"{SLUG} is closed" in result.stdout


@pytest.mark.parametrize("flags", [("--close",), ("--commits",), ("--doors", "plan-work")])
def test_an_invocation_recorded_empty_is_refused_whatever_flags_reach_the_script(project, flags):
    result = arm(project, *flags, words="   \n")
    assert result.returncode == 1 and "the invocation names nothing" in result.stdout
    assert not armed(project).exists()


# --------------------------------------- the invocation as the words, and the mark (R1, R10)

INVOCATION = "--budget 5 --commits --close\n"


def ask_files(project: dict) -> list[Path]:
    return sorted((project["home"] / "telemetry").glob("ask-*.md"))


def test_an_invocation_of_flags_alone_arms_and_is_recorded_as_typed(project):
    """«A grant is armed only by the person's own invocation of `/siegard-grant`, a skill closed
    to the model, whose arguments are the person's words.» (SPEC-011 R1)"""
    result = arm(project, "--budget", "5", "--commits", "--close", words=INVOCATION)
    assert result.returncode == 0, result.stdout + result.stderr
    held = record_of(project)
    assert (project["home"] / held["words"]["path"]).read_text(encoding="utf-8") == INVOCATION
    assert held["words"]["sha256"] == hashlib.sha256(INVOCATION.encode()).hexdigest()[:16]
    assert held["budget"] == 5 and held["commits"] is True and held["close"] is True


def test_an_invocation_that_names_nothing_arms_nothing_and_records_nothing(project):
    before = ask_files(project)
    result = arm(project, words="")
    assert result.returncode == 1
    assert "the invocation names nothing" in result.stdout
    assert "at least one of --doors, --budget, --commits or --close" in result.stdout
    assert not armed(project).exists() and ask_files(project) == before


def test_the_mark_is_the_words_digest_taken_with_the_instant_armed(project):
    assert arm(project, "--commits", words=INVOCATION).returncode == 0
    held = record_of(project)
    expected = hashlib.sha256(f"{held['words']['sha256']} {held['armed_at']}".encode()).hexdigest()
    assert held["mark"] == expected[:16] and held["mark"] != held["words"]["sha256"]
    printed = arm(project, "--commits", words=INVOCATION)
    assert printed.returncode == 0 and "replaced by this arming" in printed.stdout


def test_two_grants_armed_with_the_same_invocation_never_share_a_mark(project):
    first = arm(project, "--commits", words=INVOCATION)
    assert first.returncode == 0 and f"mark: (grant sha256 {record_of(project)['mark']})" in first.stdout
    one = record_of(project)
    assert "disarmed" in grant("--disarm", str(project["home"])).stdout
    import time
    time.sleep(1.1)
    assert arm(project, "--commits", words=INVOCATION).returncode == 0
    two = record_of(project)
    assert one["words"]["sha256"] == two["words"]["sha256"]
    assert one["mark"] != two["mark"]


def test_the_budget_counts_only_the_lines_its_own_mark_ends(project, tmp_path):
    """A judged line an earlier grant of the same invocation took, ending with that grant's mark
    or with the words' digest alone, is no line this grant took."""
    assert arm(project, "--doors", "plan-work", "--budget", "1", words=INVOCATION).returncode == 0
    held = record_of(project)
    log = project["home"] / "deliveries" / SLUG / "orchestration.md"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(f"decided: /plan-work — keeps the route — the prescribed step (grant sha256 "
                   f"{held['words']['sha256']})\n", encoding="utf-8")
    commit(project["home"], f"siegard {SLUG}: log", "deliveries")
    decision = with_recommended("/plan-work", "accepts", door("b", "/reconcile", "accepts"))
    assert "budget left 1" in decide(project, handoff(decision), tmp_path).stdout
    log.write_text(log.read_text(encoding="utf-8") + f"decided: /plan-work — keeps the route — "
                   f"the prescribed step (grant sha256 {held['mark']})\n", encoding="utf-8")
    commit(project["home"], f"siegard {SLUG}: log", "deliveries")
    assert f"budget of judged doors for {SLUG} is spent" in decide(
        project, handoff(decision), tmp_path).stdout


def test_a_grant_recorded_before_the_mark_is_told_apart_by_its_words(project, tmp_path):
    assert arm(project, "--doors", "plan-work", "--budget", "1").returncode == 0
    held = record_of(project)
    held.pop("mark")
    armed(project).write_text(json.dumps(held), encoding="utf-8")
    decision = with_recommended("/plan-work", "accepts", door("b", "/reconcile", "accepts"))
    out = decide(project, handoff(decision), tmp_path).stdout
    assert f"(grant sha256 {held['words']['sha256']})" in out


def test_the_skill_records_the_invocation_as_typed_and_reads_on_no_argument():
    text = " ".join((REPO / "src/claude/skills/siegard-grant/SKILL.md").read_text("utf-8").split())
    assert "**The words the script records are the invocation's arguments as typed**" in text
    assert "never rebuilt from the flags the table read" in text
    assert "| **No argument** | the invocation holds nothing at all |" in text
    assert "bin/grant.py --read <project-root>` over the root `--here` resolves" in text
    assert "Never run `--arm` for it" in text
    assert "- Arm anything over an invocation with no argument." in text
    assert "<the person's words>" not in text


# ------------------------------------------------------------------------ what ends it (R3)


def test_a_plugin_version_change_ends_no_grant(project):
    """«A change of the plugin's version ends no grant: a grant holds under every version that
    reads its record, and its words, budget and mark carry over.» (SPEC-011 R3)"""
    assert arm(project, "--commits").returncode == 0
    held = record_of(project)
    held["version"] = "0.0.1"
    armed(project).write_text(json.dumps(held), encoding="utf-8")
    result = grant("--commit", str(project["home"]), "--file", "telemetry/x.json")
    assert "the grant ended" not in result.stdout, result.stdout
    assert record_of(project) == held
    assert not (armed(project).parent / "grants-ended.jsonl").exists()


def test_a_closure_ends_the_grant(project, tmp_path):
    assert arm(project, "--doors", "plan-work").returncode == 0
    close_committed(project)
    result = decide(project, handoff(with_recommended("/plan-work", "accepts")), tmp_path)
    assert result.returncode == 1 and "holds a closure.md" in result.stdout
    assert not armed(project).exists()


def test_disarming_ends_the_grant_and_reading_says_so(project):
    assert arm(project, "--commits").returncode == 0
    assert "disarmed" in grant("--disarm", str(project["home"])).stdout
    assert not armed(project).exists()
    assert "no grant is armed" in grant("--read", str(project["home"])).stdout


# ----------------------------------- correct, criterion, the bound session, untouched (R2, R16)

CRITERION = "choose the option most aligned with the TM Forum documentation"


def test_a_criterion_is_recorded_verbatim_under_its_digest_beside_the_words(project):
    """«A grant may carry a `criterion`, one sentence of the person's own, holding no line break,
    recorded verbatim under its digest» (SPEC-011 R2)."""
    before = ask_files(project)
    result = arm(project, "--doors", "plan-work", "--criterion", CRITERION)
    assert result.returncode == 0, result.stdout + result.stderr
    kept = record_of(project)["criterion"]
    text = (project["home"] / kept["path"]).read_text(encoding="utf-8")
    assert text == CRITERION + "\n"
    assert kept["sha256"] == hashlib.sha256(text.encode()).hexdigest()[:16]
    assert len(ask_files(project)) == len(before) + 1, "the words alone are a recorded ask"
    assert Path(kept["path"]).name.startswith("criterion-")
    assert f"criterion: {kept['path']} (sha256 {kept['sha256']})" in result.stdout.splitlines()


@pytest.mark.parametrize("flags,expected", [
    (("--doors", "none", "--criterion", CRITERION), "a criterion alone is no clause"),
    (("--doors", "plan-work", "--criterion", "one sentence\nand another"),
     "the criterion is one sentence of the person's own, on one line"),
    (("--doors", "plan-work", "--criterion", "   "),
     "the criterion is one sentence of the person's own, on one line"),
    (("--correct", "contradicts", "--doors", "plan-work,implement-task"),
     "`correct` needs plan-work, implement-task, review-change in `doors`"),
    (("--correct", "missing"), "--correct names missing; no route corrects it"),
])
def test_arming_refuses_a_criterion_alone_or_broken_and_correct_without_its_doors(
        project, flags, expected):
    result = arm(project, *flags)
    assert result.returncode == 1, result.stdout + result.stderr
    assert expected in result.stdout
    assert not armed(project).exists()


def test_correct_contradicts_is_recorded_beside_the_doors_it_needs(project):
    """«`correct`, a findings policy naming the one kind a route corrects, `contradicts`, which
    needs `plan-work`, `implement-task` and `review-change` in `doors`» (SPEC-011 R2)."""
    result = arm(project, "--correct", "contradicts")
    assert result.returncode == 0, result.stdout + result.stderr
    assert record_of(project)["correct"] == "contradicts"
    assert "correct: contradicts" in result.stdout.splitlines()
    narrowed = arm(project, "--correct", "contradicts", "--doors",
                   "plan-work,implement-task,review-change")
    assert narrowed.returncode == 0, narrowed.stdout


def test_the_grant_binds_to_the_session_the_environment_names_and_a_later_arming_moves_it(project):
    """«`grant.py --arm` records the session id the harness sets in the command's environment,
    `CLAUDE_CODE_SESSION_ID`, and arming again in another session moves the binding, its
    ended-log line naming the session it left.» (SPEC-011 R16)"""
    assert arm(project, "--commits", session="first").returncode == 0
    assert record_of(project)["session_id"] == "first"
    assert arm(project, "--commits", session="second").returncode == 0
    assert record_of(project)["session_id"] == "second"
    [gone] = ended_grants(project)
    assert gone["session_id"] == "first" and "the binding moves from session first" in gone["reason"]


def test_read_prints_the_binding_first_so_a_cut_of_its_head_still_shows_it(project):
    """«`grant.py --read` prints as its first line the session the grant is bound to and the
    session it runs in, and says whether the two are one, so that a reader of its first lines knows
    where the binding stands» (SPEC-011 R16)"""
    assert arm(project, "--commits", session="first").returncode == 0
    here = grant("--read", str(project["home"]), session="first").stdout.splitlines()
    assert here[0] == "bound session: first; this session: first; the binding is here"
    away = grant("--read", str(project["home"]), session="second").stdout.splitlines()
    assert away[0] == "bound session: first; this session: second; the binding is elsewhere"
    none = grant("--read", str(project["home"]), session=None).stdout.splitlines()
    assert none[0] == ("bound session: first; this session: none named by the harness; "
                       "the binding is elsewhere")


def test_a_grant_armed_where_the_harness_names_no_session_is_bound_to_none(project):
    result = arm(project, "--commits", session=None)
    assert result.returncode == 0, result.stdout + result.stderr
    assert record_of(project)["session_id"] is None
    assert "bound session: none named by the harness" in result.stdout.splitlines()


def test_the_paths_pending_at_arming_are_recorded_outside_the_telemetry_root(project):
    (project["home"] / "notes.txt").write_text("the person's\n", encoding="utf-8")
    assert arm(project, "--commits").returncode == 0
    held = record_of(project)
    assert held["untouched"] == ["notes.txt"]
    assert not any(path.startswith("telemetry/") for path in held["untouched"])


def v1_grant(project: dict) -> dict:
    record = {"contract": "grant-armed/1", "project_root": str(project["home"]), "slug": SLUG,
              "target": "app", "doors": ["plan-work"], "budget": 0, "commits": True,
              "close": False, "words": {"path": "telemetry/ask.md", "sha256": "0" * 16},
              "version": "5.162.0", "since": project["since"], "armed_at": "2026-11-27T00:00:00Z",
              "mark": "1" * 16, "untouched": [], "routes": False}
    armed(project).parent.mkdir(parents=True, exist_ok=True)
    armed(project).write_text(json.dumps(record), encoding="utf-8")
    return record


def test_a_grant_armed_1_record_is_no_grant_to_any_reader(project, tmp_path):
    """«A record of another contract than `grant-armed/2` is no grant.» (SPEC-011 R2)"""
    v1_grant(project)
    assert "no grant is armed" in grant("--read", str(project["home"])).stdout
    decided = decide(project, handoff(with_recommended("/plan-work", "accepts")), tmp_path)
    assert decided.returncode == 2 and "no grant is armed" in decided.stderr
    gate = commit_check(project, "telemetry/x.json")
    assert gate.returncode == 2 and "no grant is armed" in gate.stderr
    assert grant_script.live_grant(gate_dir(project)) is None
    assert grant_script.read_grant(armed(project)) is None
    assert armed(project).exists()


def test_arming_over_a_grant_armed_1_record_ends_it_as_contract(project):
    old = v1_grant(project)
    result = arm(project, "--commits")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "ended: a grant-armed/1 record, which this version does not read, as `contract`" \
        in result.stdout
    assert record_of(project)["contract"] == "grant-armed/2"
    [gone] = ended_grants(project)
    assert gone["ended"] == "contract" and gone["mark"] == old["mark"]


def test_a_turn_the_person_s_message_opened_takes_no_door_at_a_render(project, tmp_path):
    """«where the turn was opened by the person's own message and no door's entry point was
    invoked in it, allowed and not counted» (SPEC-011 R16): a question answered by a report hands
    its recommendation to the person, and `--decide` takes nothing over it."""
    assert arm(project, "--doors", "plan-work,reconcile", "--budget", "2",
               person_turn=True).returncode == 0
    record = handoff(with_recommended("/plan-work", "accepts"),
                     with_recommended("/plan-work", "accepts", door("b", "/reconcile", "accepts")))
    out = decide(project, record, tmp_path).stdout
    for number in (1, 2):
        assert f"decision {number}: stop: the turn the person's message opened invoked no door" in out
    assert "take:" not in out and "judge:" not in out
    assert grant_script.obligations_from(out) == []
    end_the_arming_turn(project["home"])
    again = decide(project, record, tmp_path).stdout
    assert "take:" in again


def test_decide_outside_the_bound_session_stops_every_decision(project, tmp_path):
    """«Where the grant is bound to another session, `--decide` answers every decision `stop: the
    grant is bound to another session`, and no obligation is recorded.» (SPEC-011 R9)"""
    assert arm(project, "--doors", "plan-work,reconcile", "--budget", "2").returncode == 0
    record = handoff(with_recommended("/plan-work", "accepts"),
                     with_recommended("/plan-work", "accepts", door("b", "/reconcile", "accepts")))
    out = decide(project, record, tmp_path, session="another").stdout
    assert "decision 1: stop: the grant is bound to another session" in out
    assert "decision 2: stop: the grant is bound to another session" in out
    assert "take:" not in out and "judge:" not in out
    assert grant_script.obligations_from(out) == []
    assert "decision 1: take:" in decide(project, record, tmp_path).stdout


def test_decide_prints_a_step_record_as_its_command(project, tmp_path):
    """«A step that is no entry point ... is printed as its command ready to run» (SPEC-011 R17),
    and `--decide` hands it as `step: <command>`, drawing on no budget."""
    assert arm(project, "--doors", "none", "--commits").returncode == 0
    record = {"kind": "step", "slug": SLUG, "mode": "step",
              "state_from": {"script": "deliver.py --next", "slug": SLUG},
              "step": {"command": "git -C /p commit -q -m 'siegard s: log' -- x",
                       "why": "a run opens its log"}}
    lines = decide(project, record, tmp_path).stdout.splitlines()
    assert "step: git -C /p commit -q -m 'siegard s: log' -- x" in lines
    assert "  why: a run opens its log" in lines
    assert grant_script.answer_kind(lines) == "step"


def test_the_judge_carries_the_criterion_verbatim_and_no_other_clause(project, tmp_path):
    """«`judge` is answered by the door decider, reading the grant's `criterion` and no other
    clause of it» (SPEC-011 R5)."""
    assert arm(project, "--doors", "plan-work,reconcile", "--budget", "2", "--commits", "--close",
               "--criterion", CRITERION).returncode == 0
    decision = with_recommended("/plan-work", "accepts", door("b", "/reconcile", "accepts"))
    lines = decide(project, handoff(decision), tmp_path).stdout.splitlines()
    at = next(i for i, line in enumerate(lines) if line.startswith("decision 1: judge:"))
    after = [line for line in lines[at + 1:] if line.startswith("  ")]
    assert after[-1] == f"  criterion: {CRITERION}"
    assert all(line.startswith(("  door ", "  criterion: ")) for line in after), after
    joined = "\n".join(lines)
    assert WORDS not in joined and "commits" not in joined.split("carry:")[0]


def test_a_judge_with_no_criterion_prints_no_criterion_line(project, tmp_path):
    assert arm(project, "--doors", "plan-work,reconcile", "--budget", "2").returncode == 0
    decision = with_recommended("/plan-work", "accepts", door("b", "/reconcile", "accepts"))
    assert "criterion:" not in decide(project, handoff(decision), tmp_path).stdout


def test_a_judged_line_written_and_not_committed_spends_the_budget(project, tmp_path):
    """«the judged `decided:` lines carrying its mark that the stopped initiative's log holds on
    disk beyond what it held when the grant armed» (SPEC-011 R5): a line not yet committed counts."""
    assert arm(project, "--doors", "plan-work,reconcile", "--budget", "1").returncode == 0
    log = project["home"] / "deliveries" / SLUG / "orchestration.md"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(f"decided: /plan-work — keeps the route — the prescribed step (grant sha256 "
                   f"{record_of(project)['mark']})\n", encoding="utf-8")
    decision = with_recommended("/plan-work", "accepts", door("b", "/reconcile", "accepts"))
    assert f"budget of judged doors for {SLUG} is spent" in decide(
        project, handoff(decision), tmp_path).stdout


# ------------------------------------------------------------------- decisions (R4, R5)


def test_a_decision_the_person_reserved_is_a_stop(project, tmp_path):
    assert arm(project, "--doors", "plan-work", "--budget", "3").returncode == 0
    reserved = {"ask": "who is right?", "settles": "what a node says", "others": [
        door("a", "/plan-work", "accepts"), door("b", "/reconcile", "accepts")],
        "if_none": "stays"}
    out = decide(project, handoff(reserved), tmp_path).stdout
    assert "decision 1: stop: the choice is the person's" in out


def test_the_one_door_left_after_a_refusal_is_taken_as_precondition_unmet(project, tmp_path):
    assert arm(project, "--doors", "implement-task,review-change").returncode == 0
    decision = with_recommended("/review-change", "accepts",
                                door("b", "/implement-task", "refuses",
                                     ["refused: the task waits on a dependency"]))
    out = decide(project, handoff(decision), tmp_path).stdout
    digest = record_of(project)["mark"]
    lines = out.splitlines()
    assert "decision 1: take: a /review-change" in lines
    assert ("  decided: /review-change — precondition unmet — the other door was refused by its "
            f"own check: refused: the task waits on a dependency (grant sha256 {digest})") in lines


@pytest.mark.parametrize("entry,answer,why", [
    ("/analyse", "accepts", "not in the grant's doors"),
    ("/review-change", "not checked", "was not checked by `door.py --check`"),
])
def test_the_one_door_left_is_not_taken_outside_the_list_or_unchecked(project, tmp_path, entry,
                                                                      answer, why):
    assert arm(project, "--doors", "review-change").returncode == 0
    decision = with_recommended(entry, answer, door("b", "/plan-work", "refuses"))
    out = decide(project, handoff(decision), tmp_path).stdout
    assert "stop:" in out and why in out and "take:" not in out


def test_the_only_door_a_handoff_hands_is_taken_without_the_decider_and_spends_no_budget(
        project, tmp_path):
    assert arm(project, "--doors", "plan-work", "--budget", "1").returncode == 0
    out = decide(project, handoff(with_recommended("/plan-work", "accepts")), tmp_path).stdout
    digest = record_of(project)["mark"]
    lines = out.splitlines()
    assert "decision 1: take: a /plan-work" in lines
    assert ("  decided: /plan-work — precondition unmet — the handoff hands no other door and its "
            f"own check accepted (grant sha256 {digest})") in lines
    assert "judge:" not in out and "budget left" not in out
    assert goal.DOOR_LINE.match(lines[lines.index("decision 1: take: a /plan-work") + 1].strip())
    assert not goal.TAKEN_JUDGED.match(lines[lines.index("decision 1: take: a /plan-work") + 1])


@pytest.mark.parametrize("entry,answer,why", [
    ("/analyse", "accepts", "not in the grant's doors"),
    ("/plan-work", "not checked", "was not checked by `door.py --check`"),
    ("/plan-work", "refuses", "every door the handoff hands is excluded"),
])
def test_the_only_door_a_handoff_hands_is_not_taken_outside_the_list_or_unchecked(
        project, tmp_path, entry, answer, why):
    assert arm(project, "--doors", "plan-work").returncode == 0
    out = decide(project, handoff(with_recommended(entry, answer)), tmp_path).stdout
    assert "stop:" in out and why in out and "take:" not in out and "judge:" not in out


def test_the_only_door_with_no_entry_point_is_a_stop(project, tmp_path):
    assert arm(project, "--doors", "plan-work").returncode == 0
    decision = with_recommended("/plan-work", "accepts")
    del decision["recommended"]["entry"]
    out = decide(project, handoff(decision), tmp_path).stdout
    assert "stop:" in out and "with no entry point" in out and "take:" not in out


def test_every_door_excluded_is_a_stop(project, tmp_path):
    assert arm(project, "--doors", "plan-work").returncode == 0
    decision = with_recommended("/plan-work", "refuses", door("b", "/reconcile", "refuses"))
    out = decide(project, handoff(decision), tmp_path).stdout
    assert "stop: every door the handoff hands is excluded" in out


def test_an_accepted_recommended_door_beside_an_open_one_is_judged_within_the_budget(project,
                                                                                    tmp_path):
    assert arm(project, "--doors", "plan-work", "--budget", "2").returncode == 0
    decision = with_recommended("/plan-work", "accepts", door("b", "/reconcile", "accepts"))
    out = decide(project, handoff(decision), tmp_path).stdout
    assert "decision 1: judge: spawn the door decider over these doors, budget left 2" in out
    assert "door a: /plan-work" in out and "door b: /reconcile" in out
    assert "report: /tmp/report.md" in out


def test_a_certification_refused_again_is_judged_by_the_grant(project, tmp_path):
    """The one judged choice a goal answered whose retry a door reaches — a proof-only re-delivery
    after a certification refused again — is the grant's to judge: the recommended
    `/implement-task` the review's report hands, accepted by its check, beside ending the run."""
    assert arm(project, "--doors", "implement-task", "--budget", "1").returncode == 0
    end_the_run = {"reply_word": "b", "what_it_does": "ends the run on this stop", "check": {}}
    decision = with_recommended("/implement-task", "accepts", end_the_run)
    out = decide(project, handoff(decision), tmp_path).stdout
    assert "decision 1: judge: spawn the door decider over these doors, budget left 1" in out
    assert "door a: /implement-task" in out and "door b: no entry point" in out


def test_a_judged_choice_met_with_the_budget_spent_is_a_stop(project, tmp_path):
    assert arm(project, "--doors", "plan-work", "--budget", "1").returncode == 0
    log = project["home"] / "deliveries" / SLUG / "orchestration.md"
    log.parent.mkdir(parents=True, exist_ok=True)
    digest = record_of(project)["mark"]
    log.write_text(f"decided: /plan-work — keeps the route — the step the framework prescribes "
                   f"(grant sha256 {digest})\n", encoding="utf-8")
    commit(project["home"], f"siegard {SLUG}: log", "deliveries")
    decision = with_recommended("/plan-work", "accepts", door("b", "/reconcile", "accepts"))
    out = decide(project, handoff(decision), tmp_path).stdout
    assert f"stop: the grant's budget of judged doors for {SLUG} is spent" in out


def test_a_recommended_door_outside_the_list_is_a_stop(project, tmp_path):
    assert arm(project, "--doors", "plan-work", "--budget", "1").returncode == 0
    decision = with_recommended("/review-change", "accepts", door("b", "/plan-work", "accepts"))
    out = decide(project, handoff(decision), tmp_path).stdout
    assert "stop: no recommended door is in the grant's doors" in out


# ------------------------------------------------------------------- commit gate (R7, R8)


def commit_check(project: dict, *files: str) -> subprocess.CompletedProcess:
    args: list[str] = []
    for name in files:
        args += ["--file", name]
    return grant("--commit", str(project["home"]), *args)


def test_a_commit_of_paths_the_route_writes_is_accepted(project):
    deliver(project)
    assert arm(project, "--commits").returncode == 0
    result = commit_check(project, f"deliveries/{SLUG}/implementation/checkout/record-order.md",
                          "target/src/orders/place.ts", "telemetry/report.json")
    assert result.stdout.splitlines()[0] == "accepts", result.stdout
    assert result.returncode == 0
    assert "checked: 3 path(s)" in result.stdout


@pytest.mark.parametrize("name,why", [
    ("siegard.json", "the project file or a standard it declares"),
    ("CLAUDE.md", "CLAUDE.md, which only the person changes"),
    ("telemetry/.env", "names a file that holds credentials"),
    ("telemetry/id_rsa", "names a file that holds credentials"),
    ("../outside.txt", "is outside the project"),
    (f"plans/{SLUG}/closure.md", "closes the initiative, and the grant holds no `close` clause"),
])
def test_a_commit_naming_a_bound_path_is_refused(project, name, why):
    deliver(project)
    assert arm(project, "--commits").returncode == 0
    result = commit_check(project, name)
    assert result.stdout.splitlines()[0] == "refuses", result.stdout
    assert why in result.stdout and result.returncode == 1


def test_a_commit_that_modifies_a_specification_file_head_holds_is_accepted(project):
    deliver(project)
    assert arm(project, "--commits").returncode == 0
    held = next(path for path in (project["home"] / "specification").rglob("*.md")
                if not path.name.endswith(".log.md"))
    result = commit_check(project, held.relative_to(project["home"]).as_posix())
    assert result.stdout.splitlines()[0] == "accepts", result.stdout
    assert result.returncode == 0


def test_a_commit_of_a_path_no_record_names_is_accepted_under_commits(project):
    deliver(project)
    assert arm(project, "--commits").returncode == 0
    for name in ("target/src/other.ts", "specification/a-new-node.md", "backend/.env.example",
                 "tests/new-proof.test.ts"):
        result = commit_check(project, name)
        assert result.stdout.splitlines()[0] == "accepts", (name, result.stdout)


def test_an_env_example_is_accepted_and_an_env_file_is_not(project):
    deliver(project)
    assert arm(project, "--commits").returncode == 0
    for name in ("backend/.env.example", ".env.sample", "app/.env.production.template"):
        assert commit_check(project, name).stdout.splitlines()[0] == "accepts", name
    for name in ("backend/.env", ".env.local", "secrets/.env.example", "app/.env.example.bak"):
        assert commit_check(project, name).stdout.splitlines()[0] == "refuses", name


def test_a_scanner_s_own_configuration_is_no_file_that_holds_credentials(project):
    """«an `.env` example, sample or template file holds none» (SPEC-011 R7) reads the same way for
    the three files a secret scanner reads its rules from, by exact name; the folder part is still
    held to the credential names, and a lookalike name is refused."""
    deliver(project)
    assert arm(project, "--commits").returncode == 0
    for name in ("backend/.secretlintignore", "backend/.secretlintrc.json", ".gitleaksignore"):
        assert commit_check(project, name).stdout.splitlines()[0] == "accepts", name
    for name in ("secrets/.secretlintignore", "backend/.secretlintrc.js", "backend/secretlint.log",
                 "backend/.secretlintignore.bak"):
        assert commit_check(project, name).stdout.splitlines()[0] == "refuses", name


def scanner_run(project: dict, name: str, command: str, outcome: str = "passed",
                step_outcome: str = "passed") -> str:
    run = project["home"] / "deliveries" / SLUG / "run" / name
    run.mkdir(parents=True)
    (run / "secrets.log").write_text("no findings\n", encoding="utf-8")
    (run / "run.json").write_text(json.dumps({
        "outcome": outcome, "failed_step": None,
        "steps": [{"name": "secrets", "command": command, "outcome": step_outcome,
                   "exit_code": 0, "output": "secrets.log"}]}), encoding="utf-8")
    return f"deliveries/{SLUG}/run/{name}/secrets.log"


def test_the_capture_of_a_passed_scanner_step_is_no_file_that_holds_credentials(project):
    """The step's own capture is accepted where its run passed, its step passed and its executable
    is `secretlint` or `gitleaks` with no `--exit-code`; any other command, a failed run or a
    step that could pass over a finding is refused by name."""
    deliver(project)
    assert arm(project, "--commits").returncode == 0
    ok = scanner_run(project, "t-1", "secretlint --maskSecrets .")
    assert commit_check(project, ok).stdout.splitlines()[0] == "accepts", commit_check(project, ok).stdout
    assert commit_check(project, scanner_run(project, "t-2", "gitleaks detect")).stdout \
        .splitlines()[0] == "accepts"
    for index, (command, outcome) in enumerate([
            ("cat .env", "passed"), ("gitleaks detect --exit-code 0", "passed"),
            ("secretlint .", "failed")]):
        path = scanner_run(project, f"r-{index}", command, step_outcome=outcome,
                           outcome="passed" if outcome == "passed" else "failed")
        assert commit_check(project, path).stdout.splitlines()[0] == "refuses", command


def test_a_grant_without_a_slug_accepts_the_same_paths(project):
    deliver(project)
    assert arm(project, "--commits", slug=None).returncode == 0
    held = next(path for path in (project["home"] / "specification").rglob("*.md")
                if not path.name.endswith(".log.md"))
    result = commit_check(project, held.relative_to(project["home"]).as_posix(),
                          "target/src/other.ts")
    assert result.stdout.splitlines()[0] == "accepts", result.stdout


def test_a_commit_without_the_commits_clause_or_a_path_is_refused(project):
    deliver(project)
    assert arm(project, "--doors", "plan-work").returncode == 0
    result = commit_check(project, "target/src/orders/place.ts")
    assert result.stdout.splitlines()[0] == "refuses"
    assert "the grant holds no `commits` clause" in result.stdout
    mixed = commit_check(project, f"deliveries/{SLUG}/orchestration.md", "target/src/orders/place.ts")
    assert mixed.stdout.splitlines()[0] == "refuses", mixed.stdout
    assert arm(project, "--commits").returncode == 0
    assert "no path is named" in commit_check(project).stdout


def passed_run(project: dict, name: str, outcome: str = "passed") -> str:
    run = project["home"] / "deliveries" / SLUG / "run" / name
    run.mkdir(parents=True)
    (run / "run.json").write_text(json.dumps({"outcome": outcome, "failed_step": None}),
                                  encoding="utf-8")
    return f"deliveries/{SLUG}/run/{name}/run.json"


def test_the_steps_between_route_skills_commit_under_a_grant_of_doors_without_commits(project):
    """«Under any grant whose `doors` is not empty, it accepts a commit whose paths are only the
    initiative's `orchestration.md`, the telemetry root and captured runs of the initiative that
    ended `passed`.» (SPEC-011 R7)"""
    deliver(project)
    assert arm(project, "--doors", "implement-task").returncode == 0
    ran = passed_run(project, "t-1")
    result = commit_check(project, f"deliveries/{SLUG}/orchestration.md", "telemetry/report.json",
                          ran)
    assert result.stdout.splitlines()[0] == "accepts", result.stdout
    assert "the steps between route skills, under its doors" in result.stdout
    red = passed_run(project, "t-2", "failed")
    assert commit_check(project, red).stdout.splitlines()[0] == "refuses"
    assert arm(project, "--doors", "none", "--close").returncode == 0
    none = commit_check(project, f"deliveries/{SLUG}/orchestration.md")
    assert none.stdout.splitlines()[0] == "refuses", none.stdout


def test_a_commit_naming_a_declared_standard_is_refused(project):
    """«a path of `siegard.json`, a declared standard» (SPEC-011 R7) is refused under `commits`."""
    home = project["home"]
    (home / "standards").mkdir()
    (home / "standards" / "house.yaml").write_text("rules: []\n", encoding="utf-8")
    declared = json.loads((home / "siegard.json").read_text(encoding="utf-8"))
    (home / "siegard.json").write_text(json.dumps({**declared, "standard": "standards/house.yaml"}),
                                       encoding="utf-8")
    commit(home, "declare a standard")
    assert arm(project, "--commits").returncode == 0
    result = commit_check(project, "standards/house.yaml")
    assert result.stdout.splitlines()[0] == "refuses", result.stdout
    assert "the project file or a standard it declares" in result.stdout


# ---------------------------------------------------------------------- close gate (R7)


def test_closing_needs_the_close_clause(project):
    assert arm(project, "--commits").returncode == 0
    out = grant("--close", str(project["home"]))
    assert out.stdout.splitlines()[0] == "refuses" and "holds no `close` clause" in out.stdout


def test_closing_is_refused_while_the_initiative_is_not_delivered_and_reviewed(project):
    assert arm(project, "--close").returncode == 0
    out = grant("--close", str(project["home"]))
    assert out.returncode == 1 and out.stdout.splitlines()[0] == "refuses"
    assert "refused: records" in out.stdout


def one_task_plan(project: dict) -> None:
    home = project["home"]
    work = home / "plans" / SLUG
    (work / "task/checkout/bill-order.md").unlink()
    epic = work / "epic/checkout.md"
    _, front, body = epic.read_text(encoding="utf-8").split("---\n", 2)
    data = yaml.safe_load(front)
    data["covers"] = ["domain/sales/order"]
    epic.write_text("---\n" + yaml.safe_dump(data, sort_keys=False) + "---\n" + body,
                    encoding="utf-8")
    derive_plan(work, home / "specification")
    project["since"] = commit(home, "the plan, one task")


def test_closing_is_refused_naming_the_task_still_undelivered(project):
    assert arm(project, "--close").returncode == 0
    deliver(project)
    review(project)
    measure(project)
    out = grant("--close", str(project["home"]))
    assert out.stdout.splitlines()[0] == "refuses", out.stdout
    assert "checkout/bill-order" in out.stdout


def test_closing_is_accepted_where_everything_is_delivered_proven_and_reviewed(project):
    one_task_plan(project)
    assert arm(project, "--close").returncode == 0
    deliver(project)
    review(project)
    measure(project)
    out = grant("--close", str(project["home"]))
    assert out.stdout.splitlines()[0] == "accepts", out.stdout
    assert out.returncode == 0
    for name in ("records", "review", "criteria", "delivery", "plan", "specification"):
        assert f"checked: {name}" in out.stdout


@pytest.mark.parametrize("slug", [SLUG, None])
def test_the_closings_own_commit_is_accepted_and_the_closure_lands_with_it(project, slug):
    """R3: an initiative holds its closure once HEAD holds it, so the closing's commit, asked of
    the gate after the marker is written, is still a commit of a covered initiative's paths."""
    one_task_plan(project)
    assert arm(project, "--commits", "--close", slug=slug).returncode == 0
    deliver(project)
    review(project)
    measure(project)
    close = grant("--close", str(project["home"]), "--slug", SLUG)
    assert close.stdout.splitlines()[0] == "accepts", close.stdout
    work = project["home"] / "plans" / SLUG
    (work / "closure.md").write_text("closed\n", encoding="utf-8")
    (work / "intake").mkdir(exist_ok=True)
    (work / "intake" / "close-ask.md").write_text(WORDS + "\n", encoding="utf-8")
    paths = [f"plans/{SLUG}/closure.md", f"plans/{SLUG}/intake/close-ask.md",
             f"plans/{SLUG}/plan.json"]
    result = commit_check(project, *paths)
    assert result.stdout.splitlines()[0] == "accepts", result.stdout
    assert armed(project).exists()
    commit(project["home"], "the closing", *paths[:2])
    after = commit_check(project, f"plans/{SLUG}/closure.md")
    assert after.stdout.splitlines()[0] == ("accepts" if slug is None else "refuses"), after.stdout
    assert armed(project).exists() is (slug is None)


# ------------------------------------------------------------- adversarial paths (R7, R8)


@pytest.mark.parametrize("name", ["telemetry/../siegard.json", "./CLAUDE.md",
                                  f"deliveries/{SLUG}/../../siegard.json",
                                  "specification/../CLAUDE.md"])
def test_a_path_spelled_around_a_bound_is_refused_by_what_it_resolves_to(project, name):
    deliver(project)
    assert arm(project, "--commits").returncode == 0
    result = commit_check(project, name)
    assert result.stdout.splitlines()[0] == "refuses", result.stdout


def test_one_refused_path_among_owned_ones_refuses_the_whole_commit(project):
    deliver(project)
    assert arm(project, "--commits").returncode == 0
    out = commit_check(project, "telemetry/report.json", "siegard.json")
    assert out.stdout.splitlines()[0] == "refuses" and "refused: siegard.json" in out.stdout
    assert "refused: telemetry/report.json" not in out.stdout


def test_one_file_flag_takes_every_path_that_follows_it(project):
    """`--file a b c` checks the same paths `--file a --file b --file c` checks."""
    deliver(project)
    assert arm(project, "--commits").returncode == 0
    paths = [f"deliveries/{SLUG}/implementation/checkout/record-order.md",
             "target/src/orders/place.ts", "telemetry/report.json"]
    run = grant("--commit", str(project["home"]), "--file", *paths)
    assert run.stdout == commit_check(project, *paths).stdout
    assert run.returncode == 0 and "checked: 3 path(s)" in run.stdout, run.stdout
    out = grant("--commit", str(project["home"]), "--file", "telemetry/report.json", "siegard.json")
    assert out.stdout.splitlines()[0] == "refuses" and "refused: siegard.json" in out.stdout


# ------------------------------------------------------------ the skill and the rule (R1)


def test_the_skill_is_closed_to_the_model_and_arms_only_through_the_script():
    """«A grant is armed only by the person's own invocation of `/siegard-grant`, a skill closed
    to the model, whose arguments are the person's words.» (SPEC-011 R1)"""
    import yaml
    text = (REPO / "src/claude/skills/siegard-grant/SKILL.md").read_text(encoding="utf-8")
    front = yaml.safe_load(text.split("---\n", 2)[1])
    assert front["disable-model-invocation"] is True
    assert "grant.py --arm" in text and "--words-file -" in text
    assert "Arm a grant but under an invocation of this skill" in " ".join(text.split())


def test_the_grant_reaches_the_session_where_it_acts_and_the_rules_keep_arming_the_person_s():
    """SPEC-011 validation 5: arming stays the person's in the session rules; the answer's
    `carry:` line and the commit gate reach the session where it acts — the answer it carries
    out, the arming, every start while the grant holds `commits`."""
    rules = " ".join((REPO / "src/claude/hooks/rules.md").read_text(encoding="utf-8").split())
    assert "Never run `grant.py --arm` or `--disarm` outside `/siegard-grant`" in rules
    assert "`grant.py --commit <project-root> --file <path>...`" in goal.GRANT_COMMITS_LINE
    assert ("a first line `refuses` stops it unless the person's own words in this session name "
            "that commit") in goal.GRANT_COMMITS_LINE
    for line in ("a take is taken, its door invoked", "the `decided` line under it written",
                 "a judge goes to `siegard:door-decider`", "a stop is handed to the person",
                 "a note is carried as it says", "the handoff rendered again"):
        assert line in grant_script.CARRY
    assert not any(kind in grant_script.CARRY for kind in ("take:", "judge:", "stop:", "note:"))
    others = [path for path in (REPO / "src/claude/skills").rglob("*.md")
              if path.parent.name != "siegard-grant" and "grant.py --arm" in path.read_text(
                  encoding="utf-8")]
    assert others == []


def test_a_record_handoff_prepare_wrote_is_read_by_decide_without_a_crash(project, tmp_path):
    deliver(project)
    assert arm(project, "--doors", "plan-work,implement-task,review-change,reconcile",
               "--budget", "2").returncode == 0
    prepared = subprocess.run(
        [sys.executable, "-B", str(BIN / "handoff.py"), "--prepare", "--skill", "implement-task",
         "--project", str(project["home"]), "--slug", SLUG, "--target", "app", "--language", "en"],
        capture_output=True, text=True)
    assert prepared.returncode == 0, prepared.stdout + prepared.stderr
    record = json.loads(prepared.stdout)
    out = decide(project, record, tmp_path)
    assert out.returncode == 0, out.stdout + out.stderr
    assert out.stdout.splitlines()[0].startswith("grant: ")
    assert "decision 1:" in out.stdout


# ------------------------------------------------- the project, until cleared (R1, R2, R3, R7)


def test_a_grant_without_a_slug_covers_every_live_initiative(project):
    result = arm(project, "--commits", slug=None)
    assert result.returncode == 0, result.stdout + result.stderr
    assert record_of(project)["slug"] is None


def test_a_grant_that_names_no_door_holds_all_five_and_none_holds_none(project):
    """«`doors`, a list from `analyse`, `plan-work`, `implement-task`, `review-change` and
    `reconcile`, which is all five where the person names none» (SPEC-011 R2)"""
    assert arm(project, "--commits", slug=None).returncode == 0
    assert record_of(project)["doors"] == FIVE
    assert record_of(project)["budget"] == 0
    grant("--disarm", str(project["home"]))
    assert arm(project, "--commits", "--doors", "none", slug=None).returncode == 0
    assert record_of(project)["doors"] == []


def test_analyse_is_a_door_by_default_and_not_where_the_doors_are_narrowed(project, tmp_path):
    decision = with_recommended("/analyse", "accepts", door("b", "/plan-work", "refuses"))
    assert arm(project, "--budget", "1", slug=None).returncode == 0
    taken = decide(project, handoff(decision), tmp_path).stdout
    assert "decision 1: take: a /analyse" in taken
    assert "  decided: /analyse — precondition unmet" in taken
    grant("--disarm", str(project["home"]))
    assert arm(project, "--doors", "plan-work,implement-task", slug=None).returncode == 0
    assert "is not in the grant's doors" in decide(project, handoff(decision), tmp_path).stdout


def test_arming_prints_what_it_recorded_for_the_report_to_quote(project):
    out = arm(project, "--budget", "2", "--commits").stdout.splitlines()
    assert out[0].startswith("armed: ") and out[1].startswith("words: ")
    assert f"covers: {SLUG}" in out
    assert "doors: analyse, plan-work, implement-task, review-change, reconcile" in out
    assert "budget of judged doors for each initiative: 2" in out
    assert "commits: yes" in out and "close: no" in out
    assert any(line.startswith("plugin: ") for line in out)


def test_a_target_taken_where_the_project_declares_several_is_said(project):
    declared = json.loads((project["home"] / "siegard.json").read_text(encoding="utf-8"))
    declared["targets"] = {"app": "target", "other": "target"}
    (project["home"] / "siegard.json").write_text(json.dumps(declared), encoding="utf-8")
    commit(project["home"], "a second target")
    out = arm(project, "--commits").stdout.splitlines()
    assert out[0] == ("target: app — decided: the first of app, other; a record's own target is "
                      "read where it names one")
    assert out[-1] == goal.GRANT_COMMITS_LINE


def test_clearing_where_no_grant_is_armed_says_so_and_refuses_nothing(project):
    out = grant("--disarm", str(project["home"]))
    assert out.returncode == 0 and out.stdout.strip() == "no grant is armed in this project"


def test_disarming_a_project_grant_returns_the_project_to_no_grant(project, tmp_path):
    assert arm(project, "--doors", "plan-work", slug=None).returncode == 0
    assert "disarmed: every live initiative" in grant("--disarm", str(project["home"])).stdout
    assert not armed(project).exists()
    out = decide(project, handoff(with_recommended("/plan-work", "accepts")), tmp_path)
    assert out.returncode == 2 and "no grant is armed" in out.stderr


def test_a_closure_ends_a_grant_that_names_the_initiative_and_not_one_that_names_none(project):
    assert arm(project, "--commits", slug=None).returncode == 0
    (project["home"] / "plans" / SLUG / "closure.md").write_text("closed\n", encoding="utf-8")
    assert grant("--read", str(project["home"])).stdout.splitlines()[1] == "{"
    assert armed(project).exists()


def test_a_project_grant_commits_the_paths_of_any_live_initiative(project):
    deliver(project)
    assert arm(project, "--commits", slug=None).returncode == 0
    result = commit_check(project, f"deliveries/{SLUG}/implementation/checkout/record-order.md",
                          "target/src/orders/place.ts")
    assert result.stdout.splitlines()[0] == "accepts", result.stdout
    assert "every live initiative" in result.stdout
    refused = commit_check(project, "siegard.json")
    assert refused.stdout.splitlines()[0] == "refuses"


def test_a_project_grant_closes_only_the_initiative_it_is_asked_about(project):
    one_task_plan(project)
    assert arm(project, "--close", slug=None).returncode == 0
    deliver(project)
    review(project)
    measure(project)
    bare = grant("--close", str(project["home"]))
    assert bare.stdout.splitlines()[0] == "refuses" and "takes --slug" in bare.stdout
    other = grant("--close", str(project["home"]), "--slug", "elsewhere")
    assert "no live initiative the grant covers" in other.stdout
    done = grant("--close", str(project["home"]), "--slug", SLUG)
    assert done.stdout.splitlines()[0] == "accepts", done.stdout


def test_the_budget_of_a_project_grant_counts_each_initiative_apart(project, tmp_path):
    """«The budget left is the grant's budget less the judged `decided:` lines the stopped
    initiative's log gained since the grant armed, each covered initiative counted apart»
    (SPEC-011 R5): a door taken in one initiative leaves another's budget whole, and a stop no
    `--slug` names draws on the project's budget, the one routes draw on (SPEC-011 R5)."""
    other = "other-run"
    shutil.copytree(project["home"] / "plans" / SLUG, project["home"] / "plans" / other)
    commit(project["home"], "a second live initiative", "plans")
    assert arm(project, "--doors", "plan-work", "--budget", "1", slug=None).returncode == 0
    log = project["home"] / "deliveries" / SLUG / "orchestration.md"
    log.parent.mkdir(parents=True, exist_ok=True)
    digest = record_of(project)["mark"]
    log.write_text(f"decided: /plan-work — keeps the route — the prescribed step (grant sha256 "
                   f"{digest})\n", encoding="utf-8")
    commit(project["home"], f"siegard {SLUG}: log", "deliveries")
    decision = handoff(with_recommended("/plan-work", "accepts", door("b", "/reconcile", "accepts")))
    assert f"budget of judged doors for {SLUG} is spent" in decide(
        project, decision, tmp_path, SLUG).stdout
    assert "budget left 1" in decide(project, decision, tmp_path, other).stdout
    unnamed = decide(project, decision, tmp_path).stdout
    assert "decision 1: judge:" in unnamed and "budget left 1" in unnamed, unnamed
    assert "write the line in the delivery root's own `orchestration.md`" in unnamed
    stray = decide(project, decision, tmp_path, "no-such-initiative").stdout
    assert "decision 1: judge:" in stray and "budget left 1" in stray, \
        "an initiative holding no plan and no closure is the project's stop, not a covered one"

def test_the_skill_states_the_defaults_the_script_applies_and_clears_through_the_script():
    text = " ".join((REPO / "src/claude/skills/siegard-grant/SKILL.md").read_text(
        encoding="utf-8").split())
    assert ("| **Doors** | `--doors`, a comma list from `analyse`, `plan-work`, `implement-task`, "
            "`review-change`, `reconcile`; or `none` | all five |") in text
    assert "zero: a choice between open doors stops until the person writes one" in text
    assert "Run `python3 -B ${CLAUDE_PLUGIN_ROOT}/bin/grant.py --disarm <project-root>`" in text
    assert "With no grant armed it says so, and that is the report" in text
    assert "the grant covers every live initiative of the project" in text
    assert "**An invocation with no argument arms nothing.**" in text
    assert "A sentence is optional; the flags alone are a grant." in text
    assert "pick another where `WORDS` is one of their lines" in text
    assert "the script takes the first key `siegard.json` declares and says so" in text


# --------------------------------------------------- where a run meets it (R9, R10)


def test_a_judged_line_without_the_grants_mark_does_not_spend_its_budget(project, tmp_path):
    assert arm(project, "--doors", "plan-work", "--budget", "1").returncode == 0
    log = project["home"] / "deliveries" / SLUG / "orchestration.md"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text("decided: /plan-work — keeps the route — a goal's door, no grant's\n",
                   encoding="utf-8")
    commit(project["home"], f"siegard {SLUG}: log", "deliveries")
    decision = with_recommended("/plan-work", "accepts", door("b", "/reconcile", "accepts"))
    assert "budget left 1" in decide(project, handoff(decision), tmp_path).stdout


def test_a_judge_answer_names_the_suffix_its_decided_line_ends_with(project, tmp_path):
    assert arm(project, "--doors", "plan-work", "--budget", "1").returncode == 0
    digest = record_of(project)["mark"]
    decision = with_recommended("/plan-work", "accepts", door("b", "/reconcile", "accepts"))
    out = decide(project, handoff(decision), tmp_path).stdout
    assert f"end the deciding fact of the `decided:` line with `(grant sha256 {digest})`" in out


def kept(project: dict, skill: str, stamp: str, record: dict, age: int = 0) -> Path:
    base = project["home"] / ".git" / "siegard" / "handoff"
    base.mkdir(parents=True, exist_ok=True)
    path = base / f"{stamp}-{skill}.json"
    path.write_text(json.dumps(record), encoding="utf-8")
    if age:
        import os
        moved = path.stat().st_mtime - age
        os.utime(path, (moved, moved))
    return path


def test_latest_answers_over_the_newest_record_kept_for_the_skill_after_the_commit(project):
    assert arm(project, "--doors", "plan-work,reconcile", "--budget", "1").returncode == 0
    marker = commit(project["home"], "the log before the invocation")
    reserved = {"ask": "who is right?", "settles": "what a node says", "others": [
        door("a", "/plan-work", "accepts")], "if_none": "stays"}
    kept(project, "implement-task", "20261113T100000Z", handoff(reserved))
    kept(project, "implement-task", "20261113T110000Z",
         handoff(with_recommended("/reconcile", "accepts", door("b", "/plan-work", "refuses"))))
    kept(project, "review-change", "20261113T120000Z", handoff(reserved))
    out = grant("--decide", str(project["home"]), "--latest", "implement-task", "--after",
                marker).stdout
    assert "decision 1: take: a /reconcile" in out
    other = grant("--decide", str(project["home"]), "--latest", "review-change", "--after",
                  marker).stdout
    assert "stop: the choice is the person's" in other


def test_a_record_an_earlier_stop_left_is_never_answered_over(project):
    """«so that a run never answers over the report of an earlier stop» (SPEC-011 R9)"""
    assert arm(project, "--doors", "plan-work,reconcile", "--budget", "1").returncode == 0
    kept(project, "implement-task", "20261113T090000Z",
         handoff(with_recommended("/reconcile", "accepts", door("b", "/plan-work", "refuses"))),
         age=3600)
    import time
    time.sleep(1.1)
    marker = commit(project["home"], "the log before the invocation")
    out = grant("--decide", str(project["home"]), "--latest", "implement-task", "--after", marker)
    assert out.returncode == 2 and "was kept under" in out.stderr and "after" in out.stderr


def test_latest_needs_a_skill_a_commit_and_a_commit_that_exists(project):
    assert arm(project, "--doors", "plan-work").returncode == 0
    bare = grant("--decide", str(project["home"]), "--latest", "implement-task")
    assert bare.returncode == 2 and "with --after <commit>" in bare.stderr
    both = grant("--decide", str(project["home"]), "--latest", "x", "--after", "y", "--record", "z")
    assert both.returncode == 2 and "--record <file>, or --latest" in both.stderr
    nowhere = grant("--decide", str(project["home"]), "--latest", "implement-task", "--after",
                    "0000000")
    assert nowhere.returncode == 2 and "--after names no commit" in nowhere.stderr


def test_a_stop_a_grant_cannot_answer_stays_the_stop_it_was_under_a_goal_too(project, tmp_path):
    """«a `stop` leaves the stop as it was» (SPEC-011 R10): a decision the person reserved, a door
    outside the list and an unchecked door are each `stop`, so a run reading them ends as before."""
    assert arm(project, "--doors", "plan-work").returncode == 0
    reserved = {"ask": "who is right?", "settles": "what a node says",
                "others": [door("a", "/plan-work", "accepts")], "if_none": "stays"}
    outside = with_recommended("/review-change", "accepts", door("b", "/plan-work", "refuses"))
    unchecked = with_recommended("/plan-work", "not checked", door("b", "/reconcile", "refuses"))
    out = decide(project, handoff(reserved, outside, unchecked), tmp_path).stdout
    assert out.count("stop:") == 3 and "take:" not in out and "judge:" not in out


# ------------------------------------------------- the answer at the render of a stop (R9)

HANDOFF = BIN / "handoff.py"


def stop_record(project: dict, *, entry: bool = True, slug: str | None = SLUG) -> dict:
    """A plan-work stop as a session fills `--prepare`'s skeleton: `/implement-task` recommended
    and the other door `--prepare` printed beside it."""
    args = ["--prepare", "--skill", "plan-work", "--project", str(project["home"])]
    prepared = subprocess.run([sys.executable, "-B", str(HANDOFF), *args, *(["--slug", slug] if slug else [])],
                              capture_output=True, text=True, check=True)
    data = json.loads(prepared.stdout)
    one = data["decisions"][0]
    one.update(ask="Deliver the first task?", if_none="The plan waits.", relation="one-of",
               recommended={"reply_word": "a", "door": "Deliver it", "why": "The check accepts",
                            "reverses_if": "the task changes", **({"entry": "/implement-task"} if entry else {})},
               others=[{"reply_word": "b", "what_it_does": "Replan first", "entry": "/plan-work",
                        "check": {"answer": "accepts"}}])
    Path(data["report"]).write_text("full\n", encoding="utf-8")
    return data


def declare_no_standard(project: dict) -> None:
    """`standard: {app: null}`, as a project with no registry declares it, so that the doors'
    own checks have every input they take."""
    path = project["home"] / "siegard.json"
    declared = json.loads(path.read_text(encoding="utf-8"))
    path.write_text(json.dumps({**declared, "standard": {"app": None}}), encoding="utf-8")
    commit(project["home"], "declare that the project holds no standard")


def render_stop(project: dict, data: dict) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-B", str(HANDOFF), "--render", "-"],
                          input=json.dumps(data), capture_output=True, text=True,
                          cwd=project["home"])


def test_rendering_a_stop_under_a_grant_prints_what_the_grant_answers_on_standard_error(project):
    """«`--render` asks the grant over the doors of the decision it rendered and prints its answer
    on standard error» (SPEC-011 R9): the recommended door is accepted beside an open door, so the
    answer is `judge` with the budget left, and the message on standard output is the handoff."""
    declare_no_standard(project)
    assert arm(project, "--doors", "plan-work,implement-task", "--budget", "2").returncode == 0
    done = render_stop(project, stop_record(project))
    assert done.returncode == 0, done.stdout + done.stderr
    assert "decision 1: judge: spawn the door decider" in done.stderr
    assert "budget left 2" in done.stderr
    assert "door a: /implement-task" in done.stderr and "grant" not in done.stdout


def test_rendering_a_stop_with_no_grant_armed_prints_nothing_on_standard_error(project):
    declare_no_standard(project)
    done = render_stop(project, stop_record(project))
    assert done.returncode == 0, done.stdout + done.stderr
    assert done.stderr == ""


def test_a_recommended_door_with_no_entry_nor_invocation_is_refused_under_a_grant(project):
    """«Where a grant covering the record's initiative stands, `--render` refuses a recommended door
    that carries no `entry` in a decision that carries no `invocation`» (SPEC-006 R9)."""
    declare_no_standard(project)
    assert arm(project, "--doors", "plan-work,implement-task", "--budget", "2").returncode == 0
    done = render_stop(project, stop_record(project, entry=False))
    assert done.returncode == 1, done.stdout + done.stderr
    assert "carries no `entry`" in done.stdout and "the skill the door invokes" in done.stdout
    assert "`invocation`" in done.stdout and "the grant holds /plan-work, /implement-task" in done.stdout


def test_a_step_that_is_no_door_carries_its_command_and_the_grant_stops_on_it(project):
    declare_no_standard(project)
    assert arm(project, "--doors", "plan-work,implement-task", "--budget", "2").returncode == 0
    data = stop_record(project, entry=False)
    data["decisions"][0]["invocation"] = "python3 bin/trace.py --release app src/gone.ts"
    data["decisions"][0]["others"].append({"reply_word": "c", "what_it_does": "Deliver, kept as printed",
                                           "entry": "/implement-task", "check": {"answer": "accepts"}})
    done = render_stop(project, data)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "decision 1: stop: no recommended door is in the grant's doors" in done.stderr
    assert "note: decision 1: the recommended door carries no entry" not in done.stderr


def test_prose_in_the_invocation_does_not_exempt_a_recommendation_with_no_entry(project):
    declare_no_standard(project)
    assert arm(project, "--doors", "plan-work,implement-task", "--budget", "2").returncode == 0
    data = stop_record(project, entry=False)
    data["decisions"][0]["invocation"] = "Entrega de novo a tarefa"
    done = render_stop(project, data)
    assert done.returncode == 1 and "never prose" in done.stdout, done.stdout


def test_a_grant_that_ended_at_the_render_adds_no_note(project):
    declare_no_standard(project)
    assert arm(project, "--doors", "plan-work,implement-task", "--budget", "2").returncode == 0
    close_committed(project)
    done = render_stop(project, stop_record(project, entry=False))
    assert "stop: the grant ended" in done.stderr and "note:" not in done.stderr


def test_rendering_a_stop_under_a_grant_of_another_version_is_answered_by_it(project):
    """The first stop after an update is answered by the grant armed before it."""
    declare_no_standard(project)
    assert arm(project, "--doors", "plan-work,implement-task", "--budget", "2").returncode == 0
    held = record_of(project)
    armed(project).write_text(json.dumps({**held, "version": "0.0.1"}), encoding="utf-8")
    done = render_stop(project, stop_record(project))
    assert done.returncode == 0, done.stdout + done.stderr
    assert "the grant ended" not in done.stderr and f"(sha256 {held['mark']})" in done.stderr
    assert armed(project).exists() and ended_grants(project) == []


def test_a_check_over_an_inferred_initiative_is_told_to_the_door_decider(project):
    declare_no_standard(project)
    assert arm(project, "--doors", "plan-work,implement-task", "--budget", "2",
               slug=None).returncode == 0
    data = stop_record(project, slug=None)
    data["decisions"][0]["recommended"].update(entry="/plan-work")
    data["decisions"][0]["others"][0].update(entry="/implement-task")
    done = render_stop(project, data)
    assert done.returncode == 0, done.stdout + done.stderr
    assert f"(its check ran over {SLUG}, which the record did not name)" in done.stderr


# ------------------------------------------------- obligations at the stop (R12, R13)

HOOKS = REPO / "src/claude/hooks"
TAKE_RECORD = {"ask": "what next?", "recommended": {"door": "runs /plan-work", "why": "w",
               "reverses_if": "r", "reply_word": "plan", "entry": "/plan-work",
               "check": {"answer": "accepts"}}, "others": [], "if_none": "nothing runs"}


def answer_printed(project: dict, decision: dict, tmp_path: Path) -> str:
    done = decide(project, handoff(decision), tmp_path)
    assert done.returncode == 0, done.stdout + done.stderr
    return done.stdout


def gate_dir(project: dict) -> Path:
    return project["home"] / ".git" / "siegard"


def post_tool(project: dict, tool: str, given: dict, output: str = "",
              session: str = "s1") -> subprocess.CompletedProcess:
    event = {"hook_event_name": "PostToolUse", "session_id": session,
             "cwd": str(project["home"]), "tool_name": tool, "tool_input": given,
             "tool_response": {"stdout": "", "stderr": output}}
    return subprocess.run([sys.executable, "-B", str(HOOKS / "after_tool.py")],
                          input=json.dumps(event), capture_output=True, text=True)


def rendered(project: dict, output: str, session: str = "s1") -> None:
    done = post_tool(project, "Bash", {"command": "python3 -B /p/bin/handoff.py --render r.json"},
                     output, session)
    assert done.returncode == 0 and done.stdout == "", done


def stop_hook(project: dict, message: str = "Done.", session: str = "s1",
              env: dict | None = None) -> subprocess.CompletedProcess:
    event = {"hook_event_name": "Stop", "session_id": session, "cwd": str(project["home"]),
             "stop_hook_active": False, "last_assistant_message": message}
    return subprocess.run([sys.executable, "-B", str(HOOKS / "stop.py")],
                          input=json.dumps(event), capture_output=True, text=True,
                          env={**os.environ, **(env or {})})


def gate_events(project: dict) -> list[str]:
    path = gate_dir(project) / "grant-checks.jsonl"
    return [json.loads(line)["event"] for line in path.read_text(encoding="utf-8").splitlines()] \
        if path.is_file() else []


def test_a_renders_output_binds_one_obligation_per_take_and_judge_with_the_grants_mark(
        project, tmp_path):
    import grant as granting
    assert arm(project, "--doors", "plan-work,reconcile", "--budget", "2").returncode == 0
    digest = record_of(project)["mark"]
    took = granting.obligations_from(answer_printed(project, TAKE_RECORD, tmp_path))
    assert [(o["kind"], o["entry"], o["mark"]) for o in took] == [("take", "plan-work", digest)]
    assert took[0]["decided"].startswith("decided: /plan-work — precondition unmet")
    judged = granting.obligations_from(answer_printed(
        project, with_recommended("/plan-work", "accepts", door("b", "/reconcile", "accepts")),
        tmp_path))
    assert judged[0]["kind"] == "judge" and judged[0]["mark"] == digest
    assert [d["entry"] for d in judged[0]["doors"]] == ["/plan-work", "/reconcile"]
    stopped = answer_printed(project, with_recommended("/analyse", "accepts"), tmp_path)
    assert "stop:" in stopped and granting.obligations_from(stopped) == []


def test_a_take_left_uncarried_blocks_the_stop_once_and_the_next_stop_is_released(
        project, tmp_path):
    assert arm(project, "--doors", "plan-work").returncode == 0
    rendered(project, answer_printed(project, TAKE_RECORD, tmp_path))
    first = stop_hook(project, "O plano está pronto. Quer que eu siga?")
    held = json.loads(first.stdout)
    assert held["decision"] == "block"
    assert "decision 1: take: plan /plan-work" in held["reason"]
    assert "/siegard:plan-work" in held["reason"]
    second = stop_hook(project, "O plano está pronto. Quer que eu siga?")
    assert second.returncode == 0 and "block" not in second.stdout
    assert gate_events(project) == ["recorded", "blocked", "released"]


def test_the_doors_skill_carries_a_take_out_and_another_skill_does_not(project, tmp_path):
    assert arm(project, "--doors", "plan-work").returncode == 0
    rendered(project, answer_printed(project, TAKE_RECORD, tmp_path))
    post_tool(project, "Skill", {"skill": "siegard:review-change"})
    assert "block" in stop_hook(project).stdout
    rendered(project, answer_printed(project, TAKE_RECORD, tmp_path))
    post_tool(project, "Skill", {"skill": "siegard:plan-work", "args": "x"})
    done = stop_hook(project)
    assert done.returncode == 0 and "block" not in done.stdout
    assert "fulfilled" in gate_events(project)


def test_the_door_decider_carries_a_judge_out_and_another_agent_does_not(project, tmp_path):
    assert arm(project, "--doors", "plan-work,reconcile", "--budget", "2").returncode == 0
    judged = answer_printed(project, with_recommended(
        "/plan-work", "accepts", door("b", "/reconcile", "accepts")), tmp_path)
    rendered(project, judged)
    post_tool(project, "Agent", {"subagent_type": "siegard:task-implementer", "prompt": "p"})
    held = json.loads(stop_hook(project).stdout)
    assert held["decision"] == "block" and "siegard:door-decider" in held["reason"]
    assert f"(grant sha256 {record_of(project)['mark']})" in held["reason"]
    rendered(project, judged)
    post_tool(project, "Agent", {"subagent_type": "siegard:door-decider", "prompt": "p"})
    assert "block" not in stop_hook(project).stdout


def test_measure_logs_the_stop_and_never_blocks(project, tmp_path):
    assert arm(project, "--doors", "plan-work").returncode == 0
    rendered(project, answer_printed(project, TAKE_RECORD, tmp_path))
    done = stop_hook(project, env={"SIEGARD_GRANT_STOP": "measure"})
    assert done.returncode == 0 and "block" not in done.stdout
    assert gate_events(project) == ["recorded", "measured"]


DECISION_NAMING_A_DOOR = (
    "The plan is ready and its one task waits.\n\n"
    "- **Recommended** `deliver`: /implement-task over the late fee. It is the only task. "
    "It would change if you want the plan changed first.\n\nReply with the word.")


def test_an_unrendered_decision_naming_a_door_leaves_no_line_of_the_grants(project):
    """«a stop that hands a decision with no render printed since the session's last stop is read
    by the handoff check, from the session's turn record (SPEC-008 R15), and the grant logs no
    line of its own for it.» (SPEC-011 R13)"""
    assert arm(project, "--doors", "implement-task").returncode == 0
    done = stop_hook(project, DECISION_NAMING_A_DOOR)
    assert done.returncode == 0 and "block" not in done.stdout
    assert gate_events(project) == []


def test_every_line_of_the_grant_carries_the_mode_it_was_answered_under(project, tmp_path):
    """«Each recording, carrying out, block and release is one line of `grant-checks.jsonl`
    beside the grant, carrying the `mode` it was answered under.» (SPEC-011 R12)"""
    assert arm(project, "--doors", "plan-work").returncode == 0
    rendered(project, answer_printed(project, TAKE_RECORD, tmp_path))
    assert "block" in stop_hook(project).stdout
    assert "block" not in stop_hook(project).stdout
    rendered(project, answer_printed(project, TAKE_RECORD, tmp_path))
    stop_hook(project, env={"SIEGARD_GRANT_STOP": "measure"})
    path = gate_dir(project) / "grant-checks.jsonl"
    lines = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]
    assert [(x["event"], x["mode"]) for x in lines] == [
        ("recorded", "enforce"), ("blocked", "enforce"), ("released", "enforce"),
        ("recorded", "enforce"), ("measured", "measure")]


def test_a_stop_after_a_render_or_naming_no_door_is_not_blocked(project, tmp_path):
    assert arm(project, "--doors", "plan-work").returncode == 0
    stopped = answer_printed(project, with_recommended("/analyse", "accepts"), tmp_path)
    rendered(project, stopped)
    assert "block" not in stop_hook(project, DECISION_NAMING_A_DOOR).stdout
    assert "block" not in stop_hook(project, "The tests pass. Shall I push the branch?").stdout
    assert gate_events(project) == []


def test_no_grant_leaves_the_stop_alone_and_a_grant_of_another_version_holds_it(project,
                                                                                tmp_path):
    rendered(project, "grant: x (sha256 0123456789abcdef)\ndecision 1: take: plan /plan-work\n")
    assert "block" not in stop_hook(project, DECISION_NAMING_A_DOOR).stdout
    assert arm(project, "--doors", "plan-work").returncode == 0
    printed = answer_printed(project, TAKE_RECORD, tmp_path)
    held = record_of(project)
    held["version"] = "0.0.1"
    armed(project).write_text(json.dumps(held), encoding="utf-8")
    rendered(project, printed)
    assert "block" in stop_hook(project, DECISION_NAMING_A_DOOR).stdout
    assert gate_events(project) == ["recorded", "blocked"]


def test_another_sessions_obligation_is_not_this_sessions(project, tmp_path):
    assert arm(project, "--doors", "plan-work").returncode == 0
    rendered(project, answer_printed(project, TAKE_RECORD, tmp_path), session="other")
    assert "block" not in stop_hook(project, session="s1").stdout
    assert "block" in stop_hook(project, session="other").stdout


def test_a_stop_awaiting_background_work_is_not_read(project, tmp_path):
    assert arm(project, "--doors", "plan-work").returncode == 0
    rendered(project, answer_printed(project, TAKE_RECORD, tmp_path))
    event = {"hook_event_name": "Stop", "session_id": "s1", "cwd": str(project["home"]),
             "last_assistant_message": "waiting", "background_tasks": [{"id": "b"}]}
    done = subprocess.run([sys.executable, "-B", str(HOOKS / "stop.py")],
                          input=json.dumps(event), capture_output=True, text=True)
    assert "block" not in done.stdout
    assert "block" in stop_hook(project).stdout


@pytest.mark.parametrize("stdin", ["", "not json", "[1]", json.dumps({"tool_name": "Bash"}),
                                   json.dumps({"hook_event_name": "PostToolUse",
                                               "tool_name": "Bash", "session_id": "s",
                                               "cwd": "/gone", "tool_input": {
                                                   "command": "handoff.py --render x"}})])
def test_the_post_tool_hook_never_fails_and_prints_nothing(stdin):
    done = subprocess.run([sys.executable, "-B", str(HOOKS / "after_tool.py")], input=stdin,
                          capture_output=True, text=True)
    assert done.returncode == 0 and done.stdout == "" and done.stderr == ""


# --------------------------------------------------------------------------- routes (R14)


def routing(*decisions: dict) -> dict:
    return {**handoff(*decisions), "report": "/tmp/20261125T000000Z-route.md"}


def route_door(word: str, entry: str, answer: str = "accepts") -> dict:
    return door(word, entry, answer)


def judged_route_line(mark: str) -> str:
    return f"- decided: /plan-work — keeps the route — the request plans a capability (grant sha256 {mark})\n"


def test_routes_is_no_clause_and_arming_with_it_is_refused(project):
    """«R15 — Removed in 6.0.0: a request's route is a grant's wherever its `doors` holds
    `analyse` or `plan-work` (R14), and no clause of its own arms it.» (SPEC-011)"""
    out = arm(project, "--routes", "--budget", "2", slug=None)
    assert out.returncode == 2, out.stdout + out.stderr
    assert "--routes is no clause from 6.0.0" in out.stderr
    assert not armed(project).exists()


def test_a_grant_whose_doors_hold_a_route_door_prints_the_routes_line(project):
    out = arm(project, "--doors", "plan-work", slug=None)
    assert out.returncode == 0 and goal.GRANT_ROUTES_LINE in out.stdout.splitlines()
    assert "routes" not in record_of(project)
    narrowed = arm(project, "--doors", "implement-task,review-change", slug=None)
    assert narrowed.returncode == 0 and goal.GRANT_ROUTES_LINE not in narrowed.stdout


@pytest.mark.parametrize("doors", ["implement-task,review-change", "none"])
def test_a_routing_record_under_a_grant_whose_doors_hold_no_route_door_is_the_persons(
        project, tmp_path, doors):
    """«a grant whose `doors` holds neither `analyse` nor `plan-work` answers every decision
    `stop: the grant routes no request`» (SPEC-011 R14)."""
    flags = ("--doors", doors) + (("--commits",) if doors == "none" else ("--budget", "5"))
    assert arm(project, *flags, slug=None).returncode == 0
    record = routing({"ask": "which route?", "others": [route_door("a", "/analyse")],
                      "if_none": "nothing runs"})
    out = decide(project, record, tmp_path).stdout
    assert "decision 1: stop: the grant routes no request" in out
    assert "take:" not in out and "judge:" not in out


def test_the_one_route_left_is_taken_by_a_grant_holding_a_route_door(project, tmp_path):
    assert arm(project, slug=None).returncode == 0
    record = routing({"ask": "which route?", "if_none": "nothing runs", "relation": "one-of",
                      "others": [route_door("a", "/analyse", "refuses"),
                                 route_door("p", "/plan-work")]})
    out = decide(project, record, tmp_path).stdout
    assert "decision 1: take: p /plan-work" in out
    assert "decided: /plan-work — precondition unmet" in out


def test_a_grant_holding_plan_work_alone_routes_over_it_alone(project, tmp_path):
    assert arm(project, "--doors", "plan-work", slug=None).returncode == 0
    record = routing({"ask": "which route?", "if_none": "nothing runs", "relation": "one-of",
                      "others": [route_door("p", "/plan-work")]})
    assert "decision 1: take: p /plan-work" in decide(project, record, tmp_path).stdout
    analyse = routing({"ask": "which route?", "if_none": "nothing runs", "relation": "one-of",
                       "others": [route_door("a", "/analyse")]})
    out = decide(project, analyse, tmp_path).stdout
    assert "decision 1: stop:" in out and "not in the grant's doors" in out


def test_a_route_door_not_checked_is_never_taken_as_the_one_left(project, tmp_path):
    """A `/plan-work` door left unchecked for want of a target (SPEC-006 R9) is no exclusion: the
    route left is not derived, and the recommended one accepted goes to the decider."""
    assert arm(project, "--budget", "1", slug=None).returncode == 0
    record = routing(with_recommended("/analyse", "accepts",
                                      route_door("p", "/plan-work", "not checked")))
    out = decide(project, record, tmp_path).stdout
    assert "decision 1: judge:" in out and "take:" not in out
    record = routing(with_recommended("/plan-work", "not checked", route_door("a", "/analyse")))
    assert "decision 1: stop: the recommended door was not accepted" in \
        decide(project, record, tmp_path).stdout


def test_the_carry_line_names_the_recorded_request_as_a_route_s_material():
    """«The material `/analyse` reads under a taken route is the recorded request, never the
    session's paraphrase of it» (SPEC-011 R14), said where the route is taken."""
    assert ("the route invoked over the record's slug with the recorded request's file as its "
            "material, never a paraphrase") in grant_script.CARRY


def test_a_judged_route_draws_on_the_routing_budget_and_stops_once_it_is_spent(project, tmp_path):
    """«The routing budget is the grant's budget less the judged `decided:` lines carrying its
    mark that the delivery root's own `orchestration.md` holds on disk beyond what it held when the
    grant armed» (SPEC-011 R14): a line written and not committed is counted."""
    assert arm(project, "--budget", "1", slug=None).returncode == 0
    record = routing(with_recommended("/analyse", "accepts", route_door("p", "/plan-work")))
    out = decide(project, record, tmp_path).stdout
    assert "decision 1: judge:" in out and "budget left 1" in out
    log = project["home"] / "deliveries" / "orchestration.md"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(judged_route_line(record_of(project)["mark"]), encoding="utf-8")
    spent = decide(project, record, tmp_path).stdout
    assert "decision 1: stop: the grant's budget of judged routes and project stops is spent" in spent


def test_a_line_of_another_grant_draws_nothing_on_the_routing_budget(project, tmp_path):
    assert arm(project, "--budget", "1", slug=None).returncode == 0
    log = project["home"] / "deliveries" / "orchestration.md"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(judged_route_line("0123456789abcdef"), encoding="utf-8")
    record = routing(with_recommended("/analyse", "accepts", route_door("p", "/plan-work")))
    assert "budget left 1" in decide(project, record, tmp_path).stdout


@pytest.mark.parametrize("entry", ["/adopt-scope", "/review-change", "/implement-task"])
def test_a_recommended_route_outside_analyse_and_plan_work_stays_the_persons(project, tmp_path,
                                                                            entry):
    """«a recommended route outside them being `stop`» (SPEC-011 R14)."""
    assert arm(project, "--budget", "3", slug=None).returncode == 0
    record = routing(with_recommended(entry, "accepts", route_door("a", "/analyse")))
    out = decide(project, record, tmp_path).stdout
    assert "decision 1: stop: the recommended route" in out and "is the person's" in out
    assert "take:" not in out and "judge:" not in out


def test_a_settled_routing_choice_stays_the_persons(project, tmp_path):
    assert arm(project, "--budget", "3", slug=None).returncode == 0
    record = routing({"ask": "which route?", "settles": "whether it is a fact or a label",
                      "settles_by": "two-readings", "if_none": "nothing runs",
                      "others": [route_door("a", "/analyse"), route_door("p", "/plan-work")]})
    assert "decision 1: stop: the choice is the person's" in decide(project, record, tmp_path).stdout


def test_a_stop_record_is_never_read_as_a_routing_record(project, tmp_path):
    """A grant holding route doors answers a stop's record by R4 over every door."""
    assert arm(project, "--budget", "1", slug=None).returncode == 0
    record = handoff(with_recommended("/review-change", "accepts", door("i", "/implement-task",
                                                                        "accepts")))
    out = decide(project, record, tmp_path, slug=SLUG).stdout
    assert "decision 1: judge:" in out and "budget left 1" in out, out
    assert "stop: the recommended route" not in out


def test_the_commit_gate_admits_the_routing_log_under_commits(project):
    """R7 refuses no routing log of its own: under `commits` the delivery root's own
    `orchestration.md` is a path like any other the gate does not keep."""
    assert arm(project, "--commits", "--doors", "implement-task", slug=None).returncode == 0
    admitted = commit_check(project, "deliveries/orchestration.md")
    assert admitted.stdout.splitlines()[0] == "accepts", admitted.stdout


def second_initiative(project: dict) -> str:
    other = "other-run"
    shutil.copytree(project["home"] / "plans" / SLUG, project["home"] / "plans" / other)
    commit(project["home"], "a second live initiative", "plans")
    return other


def test_a_stop_over_an_initiative_the_grant_does_not_name_is_a_stop(project, tmp_path):
    """«A decision over an initiative the grant does not cover is `stop`» (SPEC-011 R4): a grant
    naming one initiative neither takes nor judges a door of another."""
    other = second_initiative(project)
    assert arm(project, "--doors", "plan-work,reconcile", "--budget", "2").returncode == 0
    only = handoff(with_recommended("/plan-work", "accepts"))
    judged = handoff(with_recommended("/plan-work", "accepts", door("b", "/reconcile", "accepts")))
    for record in (only, judged):
        out = decide(project, record, tmp_path, other).stdout
        assert "decision 1: stop:" in out and f"covers {SLUG}, not {other}" in out, out
        assert "take:" not in out and "judge:" not in out, out


def test_the_initiative_the_grant_names_is_still_answered(project, tmp_path):
    second_initiative(project)
    assert arm(project, "--doors", "plan-work,reconcile", "--budget", "2").returncode == 0
    out = decide(project, handoff(with_recommended("/plan-work", "accepts")), tmp_path, SLUG).stdout
    assert "decision 1: take: a /plan-work" in out, out


def test_a_project_grant_answers_a_stop_over_any_live_initiative(project, tmp_path):
    other = second_initiative(project)
    assert arm(project, "--doors", "plan-work", slug=None).returncode == 0
    out = decide(project, handoff(with_recommended("/plan-work", "accepts")), tmp_path, other).stdout
    assert "decision 1: take: a /plan-work" in out, out


def progress_record(project: dict, decision: dict, slug: str) -> dict:
    return dict(handoff(decision), state_from={"script": "progress.py",
                                               "project": str(project["home"]), "slug": slug})


def test_a_record_over_the_initiative_the_grant_names_is_answered_with_two_live(project, tmp_path):
    """«The record's initiative is the one its `state_from` names, else the one live initiative»
    (SPEC-006 R11), so a stop whose record names the covered initiative is answered though two
    are live."""
    second_initiative(project)
    assert arm(project, "--doors", "plan-work").returncode == 0
    out = decide(project, progress_record(project, with_recommended("/plan-work", "accepts"), SLUG),
                 tmp_path).stdout
    assert "decision 1: take: a /plan-work" in out, out


def test_a_record_naming_no_initiative_is_a_stop_under_a_grant_naming_one(project, tmp_path):
    second_initiative(project)
    assert arm(project, "--doors", "plan-work").returncode == 0
    out = decide(project, handoff(with_recommended("/plan-work", "accepts")), tmp_path).stdout
    assert f"decision 1: stop: the grant covers {SLUG}, not an initiative the record does not name" \
        in out, out


def test_a_door_invoked_over_another_initiative_is_a_stop(project, tmp_path):
    other = second_initiative(project)
    assert arm(project, "--doors", "plan-work,implement-task", "--budget", "2").returncode == 0
    invoked = dict(with_recommended("/plan-work", "accepts"),
                   invocation=f"/plan-work /x --target app --slug {other}")
    inferred = with_recommended("/plan-work", "accepts", door("b", "/implement-task", "accepts"))
    inferred["others"][0]["check"]["inferred_slug"] = other
    for decision in (invoked, inferred):
        out = decide(project, handoff(decision), tmp_path, SLUG).stdout
        assert f"decision 1: stop: the grant covers {SLUG}, not {other}" in out, out


def test_a_record_over_another_initiative_is_a_stop_whatever_slug_the_caller_names(project, tmp_path):
    other = second_initiative(project)
    assert arm(project, "--doors", "plan-work").returncode == 0
    record = dict(handoff(with_recommended("/plan-work", "accepts")),
                  state_from={"script": "progress.py", "project": str(project["home"]), "slug": other})
    out = decide(project, record, tmp_path, SLUG).stdout
    assert f"decision 1: stop: the grant covers {SLUG}, not {other}" in out, out


def test_a_reconcile_door_s_own_slug_is_no_initiative(project, tmp_path):
    second_initiative(project)
    assert arm(project, "--doors", "reconcile").returncode == 0
    decision = dict(with_recommended("/reconcile", "accepts"),
                    invocation=f"/reconcile /x --target app --slug {SLUG}-t-stands")
    decision["recommended"]["check"]["inferred_slug"] = f"{SLUG}-t-stands"
    out = decide(project, handoff(decision), tmp_path, SLUG).stdout
    assert "decision 1: take: a /reconcile" in out, out


def test_a_project_grant_judges_a_stop_within_its_record_s_initiative_budget(project, tmp_path):
    """The record's initiative (SPEC-006 R11) names the budget a project grant's judged door draws
    on where no `--slug` does."""
    second_initiative(project)
    assert arm(project, "--doors", "plan-work,reconcile", "--budget", "1", slug=None).returncode == 0
    decision = with_recommended("/plan-work", "accepts", door("b", "/reconcile", "accepts"))
    out = decide(project, progress_record(project, decision, SLUG), tmp_path).stdout
    assert "decision 1: judge: spawn the door decider over these doors, budget left 1" in out, out


def test_a_grant_is_not_armed_from_a_session_working_in_another_project(project, tmp_path):
    """«`grant.py --arm` refuses where the session's own project is another than the root named»
    (SPEC-011 R1): the harness names a session, and its directory is another repository."""
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    git(elsewhere, "init", "-q")
    env = {key: value for key, value in os.environ.items() if key != SESSION}
    env[SESSION] = BOUND
    done = subprocess.run([sys.executable, "-B", str(BIN / "grant.py"), "--arm",
                           str(project["home"]), "--doors", "plan-work", "--words-file", "-"],
                          input=WORDS, capture_output=True, text=True, env=env, cwd=elsewhere)
    assert done.returncode == 1, done.stdout + done.stderr
    assert "this arming is working in" in done.stdout and "arm" in done.stdout
    assert not armed(project).exists()


def test_a_grant_is_armed_from_a_subdirectory_of_its_own_project(project):
    sub = project["home"] / "target"
    sub.mkdir(exist_ok=True)
    env = {key: value for key, value in os.environ.items() if key != SESSION}
    env[SESSION] = BOUND
    next_free_second(project["home"])
    done = subprocess.run([sys.executable, "-B", str(BIN / "grant.py"), "--arm",
                           str(project["home"]), "--doors", "plan-work", "--words-file", "-"],
                          input=WORDS, capture_output=True, text=True, env=env, cwd=sub)
    assert done.returncode == 0, done.stdout + done.stderr


def test_a_session_naming_no_session_to_the_script_is_never_refused_for_its_directory(project, tmp_path):
    """Where the harness names no session, there is none to bind to a wrong project."""
    env = {key: value for key, value in os.environ.items() if key != SESSION}
    done = subprocess.run([sys.executable, "-B", str(BIN / "grant.py"), "--arm",
                           str(project["home"]), "--doors", "plan-work", "--words-file", "-"],
                          input=WORDS, capture_output=True, text=True, env=env, cwd=tmp_path)
    assert done.returncode == 0, done.stdout + done.stderr


def test_re_arming_in_the_same_session_keeps_the_reach(project):
    """A new arming by the session the grant is bound to keeps what the session reached — the ask
    it recorded and the initiative a route named — so replacing a grant never forgets the work."""
    assert arm(project, "--doors", "plan-work", slug=None).returncode == 0
    held = record_of(project)
    held["reach"] = {"ask": "siegard/telemetry/ask-x.md", "initiative": "some-run"}
    armed(project).write_text(json.dumps(held), encoding="utf-8")
    assert arm(project, "--doors", "plan-work", "--budget", "2", slug=None).returncode == 0
    assert record_of(project)["reach"] == held["reach"]


def test_re_arming_from_another_session_forgets_the_reach(project):
    assert arm(project, "--doors", "plan-work", slug=None).returncode == 0
    held = record_of(project)
    held["reach"] = {"ask": "siegard/telemetry/ask-x.md", "initiative": "some-run"}
    armed(project).write_text(json.dumps(held), encoding="utf-8")
    assert arm(project, "--doors", "plan-work", slug=None, session="another-session").returncode == 0
    assert record_of(project)["reach"] == {"ask": None, "initiative": None}


def test_a_judged_door_at_a_stop_naming_no_initiative_draws_on_the_project_budget(project, tmp_path):
    """«A stop that names no initiative the grant covers draws on the project's budget, the one
    routes draw on» (SPEC-011 R5): the line is written in the delivery root's own log, and a line
    there spends it."""
    shutil.copytree(project["home"] / "plans" / SLUG, project["home"] / "plans" / "other-run")
    commit(project["home"], "a second live initiative", "plans")
    assert arm(project, "--doors", "plan-work,reconcile", "--budget", "1", slug=None).returncode == 0
    decision = handoff(with_recommended("/reconcile", "accepts", door("b", "/plan-work", "accepts")))
    out = decide(project, decision, tmp_path).stdout
    assert "decision 1: judge:" in out and "budget left 1" in out
    assert "the delivery root's own `orchestration.md`" in out
    root_log = project["home"] / "deliveries" / "orchestration.md"
    root_log.parent.mkdir(parents=True, exist_ok=True)
    root_log.write_text(judged_route_line(record_of(project)["mark"]), encoding="utf-8")
    assert "project stops is spent" in decide(project, decision, tmp_path).stdout


def test_a_judged_door_over_an_initiative_with_no_plan_yet_is_the_project_s_too(project, tmp_path):
    assert arm(project, "--doors", "plan-work,reconcile", "--budget", "1", slug=None).returncode == 0
    decision = handoff(with_recommended("/reconcile", "accepts", door("b", "/plan-work", "accepts")))
    out = decide(project, decision, tmp_path, "analysed-but-unplanned").stdout
    assert "decision 1: judge:" in out and "budget left 1" in out
