"""`deliver.py --next` answers the one step an initiative takes next, and `deliver.py --log` writes
the orchestration log's lines (SPEC-011 R17, R19).

Each test builds the consumer repository `tests/test_goal.py` builds — the fixture specification,
plan and delivery under the roots a `siegard.json` declares, committed as a grant's run commits
them — and asks `--next` over it, by its function and as a consumer runs it. Every answer is read
with the tree held: «It writes nothing.» (SPEC-011 R17)
"""
from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from conftest import derive_plan
from test_goal import (REVIEW, SLUG, TASK, commit, deliver, git, log, measure, project,  # noqa: F401
                       review)

REPO = Path(__file__).resolve().parent.parent
BIN = REPO / "src/claude/bin"
sys.path.insert(0, str(BIN))

import deliver as deliver_script  # noqa: E402
import goal  # noqa: E402


def tree(home: Path) -> str:
    return git(home, "status", "--porcelain", "--untracked-files=all", "--ignored")


def nxt(project: dict, since: str | None = None, slug: str = SLUG, ask: str | None = None) -> dict:
    """`next_record` over the project, the tree and HEAD held across the call."""
    home = project["home"]
    before, head = tree(home), git(home, "rev-parse", "HEAD")
    record = deliver_script.next_record(home, slug, None, ask, since)
    assert tree(home) == before, "--next wrote to the tree"
    assert git(home, "rev-parse", "HEAD") == head, "--next committed"
    return record


def entry(record: dict) -> str:
    assert record["kind"] == "decision", json.dumps(record)
    return record["decisions"][0]["recommended"]["entry"]


def invocation(record: dict) -> str:
    return record["decisions"][0]["invocation"]


def cli(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-B", str(BIN / "deliver.py"), *args],
                          capture_output=True, text=True)


def one_task(project: dict) -> None:
    """The plan cut to its one task, before the grant armed, so a delivered record-order leaves
    nothing deliverable."""
    home = project["home"]
    work = home / "plans" / SLUG
    (work / "task" / "checkout" / "bill-order.md").unlink()
    epic = work / "epic" / "checkout.md"
    _, front, body = epic.read_text(encoding="utf-8").split("---\n", 2)
    data = yaml.safe_load(front)
    data["covers"] = ["domain/sales/order"]
    epic.write_text("---\n" + yaml.safe_dump(data, sort_keys=False) + "---\n" + body,
                    encoding="utf-8")
    derive_plan(work, home / "specification")
    project["since"] = commit(home, "the plan cut to one task, before the grant armed")


def run_line(project: dict) -> str:
    log(project, "- run: over the initiative the grant reaches")
    return commit(project["home"], f"siegard {SLUG}: log", "deliveries")


def remainder(project: dict, name: str = "first") -> None:
    home = project["home"]
    (home / "siegard-reconcile").mkdir(exist_ok=True)
    front = {"nodes": [{"node": "domain/sales/order", "remainder": "testable",
                        "remainder_why": "no test reads the order number back",
                        "read_at": {"proof": [{"file": "tests/place.spec.ts"}]}}]}
    (home / "siegard-reconcile" / f"{name}.md").write_text(
        "---\n" + yaml.safe_dump(front, sort_keys=False) + "---\n", encoding="utf-8")


# ------------------------------------------------------------------------------ the doors (R17)


def test_an_initiative_with_no_plan_takes_plan_work(project):
    record = nxt(project, slug="fresh", ask="Orders are billed once.")
    assert entry(record) == "/plan-work"
    assert record["mode"] == "deliver" and record["slug"] == "fresh"
    assert "slug fresh" in invocation(record)
    assert record["state_from"] == {"script": "deliver.py --next", "slug": "fresh"}


def delivery_root(project: dict) -> None:
    """The initiative's delivery root opened by its first log line, as a run's `run:` line opens
    it, with no record in it yet."""
    log(project, "- run: over the initiative the grant reaches")
    commit(project["home"], f"siegard {SLUG}: log", "deliveries")


def test_a_deliverable_task_takes_implement_task_over_it(project):
    delivery_root(project)
    record = nxt(project)
    assert entry(record) == "/implement-task"
    assert record["mode"] == "deliver"
    assert invocation(record).startswith(f"/siegard:implement-task {TASK} ")


def test_a_fresh_initiative_with_no_delivery_root_yet_takes_its_first_task(project):
    """«a deliverable task's delivery» (SPEC-011 R17): an initiative planned and not yet
    delivered holds no delivery root, and its first task is deliverable all the same."""
    assert not (project["home"] / "deliveries" / SLUG).exists()
    record = nxt(project)
    assert entry(record) == "/implement-task"
    assert invocation(record).startswith(f"/siegard:implement-task {TASK} ")


def test_next_reads_its_initiative_from_a_delivery_root_as_every_other_mode_does(project):
    """Every other mode of deliver.py takes a delivery root, so `--next <delivery-root>` answers
    as `--next <project-root> --slug <slug>` does; a path under no delivery root is refused, and
    the refusal names both forms."""
    home = project["home"]
    by_slug = cli("--next", str(home), "--slug", SLUG)
    assert by_slug.returncode == 0, by_slug.stderr
    by_root = cli("--next", str(home / "deliveries" / SLUG))
    assert by_root.returncode == 0, by_root.stderr
    assert json.loads(by_root.stdout) == json.loads(by_slug.stdout)
    elsewhere = cli("--next", str(home / "work" / SLUG))
    assert elsewhere.returncode == 2
    assert "--slug <slug>, or a delivery root under" in elsewhere.stderr
    bare = cli("--next")
    assert bare.returncode == 2 and "or the initiative's delivery root alone" in bare.stderr


def test_of_several_deliverable_tasks_the_first_in_id_order_is_taken(project):
    """«a deliverable task's delivery — the first in the plan's id order where several are
    deliverable» (SPEC-011 R17): bill-order, freed of its dependency, sorts before record-order."""
    home = project["home"]
    task = home / "plans" / SLUG / "task" / "checkout" / "bill-order.md"
    _, front, body = task.read_text(encoding="utf-8").split("---\n", 2)
    data = yaml.safe_load(front)
    data.pop("depends_on")
    task.write_text("---\n" + yaml.safe_dump(data, sort_keys=False) + "---\n" + body,
                    encoding="utf-8")
    derive_plan(home / "plans" / SLUG, home / "specification")
    project["since"] = commit(home, "two independent tasks, before the grant armed")
    delivery_root(project)
    record = nxt(project)
    assert invocation(record).startswith("/siegard:implement-task task/checkout/bill-order ")


BILL = "task/checkout/bill-order"


def two_independent_tasks(project: dict) -> None:
    home = project["home"]
    task = home / "plans" / SLUG / "task" / "checkout" / "bill-order.md"
    _, front, body = task.read_text(encoding="utf-8").split("---\n", 2)
    data = yaml.safe_load(front)
    data.pop("depends_on")
    task.write_text("---\n" + yaml.safe_dump(data, sort_keys=False) + "---\n" + body,
                    encoding="utf-8")
    derive_plan(home / "plans" / SLUG, home / "specification")
    project["since"] = commit(home, "two independent tasks, before the grant armed")
    delivery_root(project)


def stopped_at(project: dict, task: str, name: str) -> str:
    home = project["home"]
    (home / "target" / "src").mkdir(exist_ok=True)
    (home / "target" / "src" / name).write_text("export {}\n", encoding="utf-8")
    return commit(home, f"implement-task {SLUG}: wip {task}", f"target/src/{name}")


def test_a_task_stopped_by_wip_is_passed_over_for_the_next_deliverable_task(project):
    """«the first in the plan's id order where several are deliverable and none is stopped by a
    `wip` commit» (SPEC-011 R17): bill-order sorts first and holds a `wip` stop, so the delivery
    that `--next` answers is record-order's, never the stop of a task another is free of."""
    two_independent_tasks(project)
    stopped_at(project, BILL, "half.ts")
    record = nxt(project, since=project["since"])
    assert invocation(record).startswith(f"/siegard:implement-task {TASK} ")


def test_every_deliverable_task_stopped_by_wip_answers_the_first_one_s_stop(project):
    """«`--next` answers its stop line, never the delivery again, once every deliverable task is
    stopped so» (SPEC-011 R17): with both tasks stopped, the answer is the stop of the first."""
    two_independent_tasks(project)
    first = stopped_at(project, BILL, "half.ts")
    stopped_at(project, TASK, "other.ts")
    record = nxt(project, since=project["since"])
    assert record["kind"] == "stop", record
    assert BILL in record["stop"] and first[:7] in record["stop"]


def test_every_task_delivered_and_unreviewed_takes_review_change_under_the_slug(project):
    one_task(project)
    deliver(project)
    record = nxt(project)
    assert entry(record) == "/review-change"
    assert f"--name {SLUG} " in invocation(record)
    assert f"--task {TASK}" in invocation(record)


@pytest.mark.parametrize("taken", [
    "deliveries/s/review/s.md",
    "deliveries/s/run/s",
    "siegard-reconcile/s.md",
    "siegard-reconcile/s.returns",
])
def test_a_review_name_one_of_the_four_paths_holds_takes_the_next_number(project, taken):
    """«The review is named the slug where `review/<slug>.md` and `run/<slug>` under the delivery
    root and `siegard-reconcile/<slug>.md` and `siegard-reconcile/<slug>.returns/` at the target's
    toplevel are all free, else `<slug>-<N>` for the least `N` from 2 that frees all four»
    (SPEC-011 R17)."""
    one_task(project)
    home = project["home"]
    path = home / taken
    path.parent.mkdir(parents=True, exist_ok=True)
    if taken.endswith(".md") and taken.startswith("deliveries/"):
        path.write_text("---\n" + yaml.safe_dump(REVIEW, sort_keys=False)
                        + "---\n## What it is\nAn earlier review.\n\n## Notes\nNone.\n", encoding="utf-8")
    elif taken.endswith(".md"):
        path.write_text("held\n", encoding="utf-8")
    else:
        path.mkdir()
        (path / "held").write_text("held\n", encoding="utf-8")
    commit(home, f"siegard {SLUG}: hold {taken}", taken)
    deliver(project)
    record = nxt(project)
    assert entry(record) == "/review-change"
    assert f"--name {SLUG}-2 " in invocation(record)


def test_the_least_number_that_frees_all_four_is_taken(project):
    one_task(project)
    deliver(project)
    home = project["home"]
    (home / "siegard-reconcile").mkdir()
    (home / "siegard-reconcile" / f"{SLUG}.md").write_text("held\n", encoding="utf-8")
    (home / "deliveries" / SLUG / "run" / f"{SLUG}-2").mkdir(parents=True)
    (home / "deliveries" / SLUG / "run" / f"{SLUG}-2" / "held").write_text("held\n")
    commit(home, f"siegard {SLUG}: hold the names")
    assert f"--name {SLUG}-3 " in invocation(nxt(project))


def test_a_reviews_testable_remainder_is_owed_one_proof_only_re_delivery(project):
    """«the proof-only re-delivery a review's testable remainder owes once» (SPEC-011 R17)."""
    one_task(project)
    deliver(project)
    remainder(project)
    review(project)
    commit(project["home"], f"review-change {SLUG}: reconciliation", "siegard-reconcile")
    record = nxt(project)
    assert entry(record) == "/implement-task"
    assert record["mode"] == "proof-only"
    assert invocation(record).startswith(f"/siegard:implement-task proof-only {TASK} ")
    proof = project["home"] / "deliveries" / SLUG / "proof" / "checkout" / "record-order.md"
    proof.write_text(proof.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    commit(project["home"], f"siegard {SLUG}: prove {TASK}", "deliveries")
    again = nxt(project)
    assert again["mode"] == "deliver", again
    assert entry(again) == "/review-change", "the re-delivered proof is reviewed, never proven again"


def test_a_scope_delivered_and_reviewed_and_unmeasured_takes_the_measure_as_a_command(project):
    """«A step that is no entry point — the `run:` and `stop:` lines, the pathspec commit
    `siegard <slug>: <step>`, the probe and the measure — is printed as its command ready to
    run» (SPEC-011 R17)."""
    one_task(project)
    deliver(project)
    review(project)
    record = nxt(project)
    assert record["kind"] == "step" and record["mode"] == "step", record
    command = record["step"]["command"]
    assert "telemetry.py" in command
    assert f"commit -q -m {shlex.quote(f'siegard {SLUG}: measure')}" in command


def test_a_scope_delivered_reviewed_and_measured_takes_no_delivery_again(project):
    one_task(project)
    deliver(project)
    review(project)
    measure(project)
    record = nxt(project)
    assert record["kind"] == "end", record
    assert record["stop"] == f"{SLUG}: nothing is left to take — delivered, reviewed and measured"


# --------------------------------------------------------------------- the run's own steps (R17)


def test_a_run_with_no_run_line_since_the_arming_is_handed_the_command_that_writes_it(project):
    since = project["since"]
    record = nxt(project, since=since, ask="telemetry/ask-1.md")
    assert record["kind"] == "step", record
    command = record["step"]["command"]
    assert "deliver.py" in command and " --log " in command
    assert shlex.quote("run: telemetry/ask-1.md") in command
    assert f"commit -q -m {shlex.quote(f'siegard {SLUG}: log')}" in command
    done = subprocess.run(command, shell=True, capture_output=True, text=True,
                          env={**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
                               "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"})
    assert done.returncode == 0, done.stdout + done.stderr
    home = project["home"]
    assert git(home, "log", "-1", "--format=%s") == f"siegard {SLUG}: log"
    assert (home / "deliveries" / SLUG / "orchestration.md").read_text(encoding="utf-8") \
        == "- run: telemetry/ask-1.md\n"
    assert tree(home) == ""
    after = nxt(project, since=since)
    assert entry(after) == "/implement-task"


def test_a_log_ending_on_a_classed_stop_line_answers_the_stop(project):
    log(project, "- stop: gave-up — the build stayed red after three attempts")
    commit(project["home"], f"siegard {SLUG}: log", "deliveries")
    record = nxt(project)
    assert record["kind"] == "stop" and record["mode"] == "stop"
    assert record["stop"] == "stop: gave-up — the build stayed red after three attempts"


def test_a_stop_line_in_a_run_not_yet_measured_is_handed_the_measure_first(project):
    run_line(project)
    log(project, "- stop: gave-up — the build stayed red after three attempts")
    commit(project["home"], f"siegard {SLUG}: log", "deliveries")
    record = nxt(project, since=project["since"])
    assert record["kind"] == "step" and f"siegard {SLUG}: measure" in record["step"]["command"]
    measure(project)
    record = nxt(project, since=project["since"])
    assert record["kind"] == "stop"
    assert record["stop"].startswith("stop: gave-up — ")


def test_a_stop_line_of_no_class_of_the_list_is_no_stop(project):
    log(project, "- stop: tired — nothing left to say")
    commit(project["home"], f"siegard {SLUG}: log", "deliveries")
    assert entry(nxt(project)) == "/implement-task"


def test_a_wip_commit_is_the_tasks_stop_and_never_its_delivery_again(project):
    """«A `<skill> <slug>: wip <task>` commit after a task's last records is that task's stop:
    `--next` answers its stop line, never the delivery again» (SPEC-011 R17)."""
    home = project["home"]
    run_line(project)
    (home / "target" / "src").mkdir(exist_ok=True)
    (home / "target" / "src" / "half.ts").write_text("export {}\n", encoding="utf-8")
    wip = commit(home, f"implement-task {SLUG}: wip {TASK}", "target/src/half.ts")
    record = nxt(project, since=project["since"])
    assert record["kind"] == "stop", record
    assert record["stop"].startswith("stop: ")
    stopped = goal.STOP_LINE.match(record["stop"])
    assert stopped and stopped.group(1) in goal.STOP_CLASSES
    assert TASK in record["stop"] and wip[:7] in record["stop"]


def test_a_wip_commit_before_the_run_opened_is_still_the_tasks_stop(project):
    """«A `<skill> <slug>: wip <task>` commit after a task's last records is that task's stop:
    `--next` answers its stop line, never the delivery again» (SPEC-011 R17): a run that opens
    after the stop does not lift it."""
    home = project["home"]
    (home / "target" / "src").mkdir(exist_ok=True)
    (home / "target" / "src" / "half.ts").write_text("export {}\n", encoding="utf-8")
    commit(home, f"implement-task {SLUG}: wip {TASK}", "target/src/half.ts")
    (home / "target" / "src" / "other.ts").write_text("export {}\n", encoding="utf-8")
    later = commit(home, "a commit the next run opens after", "target/src/other.ts")
    run_line(project)
    record = nxt(project, since=later)
    assert record["kind"] == "stop", record
    assert TASK in record["stop"]


def test_a_delivery_after_a_wip_commit_lifts_the_stop(project):
    home = project["home"]
    (home / "target" / "src").mkdir(exist_ok=True)
    (home / "target" / "src" / "half.ts").write_text("export {}\n", encoding="utf-8")
    commit(home, f"implement-task {SLUG}: wip {TASK}", "target/src/half.ts")
    leaf = TASK.rsplit("/", 1)[-1]
    (home / "target" / "src" / "half.ts").write_text("export const done = 1\n", encoding="utf-8")
    commit(home, f"implement-task {SLUG}: deliver {leaf}", "target/src/half.ts")
    run_line(project)
    assert entry(nxt(project, since=project["since"])) == "/implement-task"


def test_a_wip_commit_of_another_slug_is_not_this_tasks_stop(project):
    home = project["home"]
    run_line(project)
    (home / "target" / "half.ts").write_text("export {}\n", encoding="utf-8")
    commit(home, f"implement-task {SLUG}-other: wip {TASK}", "target/half.ts")
    assert entry(nxt(project, since=project["since"])) == "/implement-task"


def test_the_command_prints_the_record_as_json_and_writes_nothing(project):
    home = project["home"]
    delivery_root(project)
    before = tree(home)
    done = cli("--next", str(home), "--slug", SLUG)
    assert done.returncode == 0, done.stderr
    record = json.loads(done.stdout)
    assert entry(record) == "/implement-task"
    assert tree(home) == before
    refused = cli("--next", str(home))
    assert refused.returncode == 2 and "--slug" in refused.stderr


# ------------------------------------------------------------------------------- the log (R19)


def logged(project: dict) -> str:
    path = project["home"] / "deliveries" / SLUG / "orchestration.md"
    return path.read_text(encoding="utf-8") if path.is_file() else ""


@pytest.mark.parametrize("line", [
    "run: over the initiative the grant reaches",
    "/implement-task over task/checkout/record-order: delivered.",
    "decided: /plan-work — precondition unmet — the plan holds no task",
    "recommended: /review-change — keeps the route — the scope is delivered",
    "stop: outside-task — the build is red over a tree the delivery left unchanged",
])
def test_the_log_appends_one_line_opened_by_a_dash(project, line):
    code, out = deliver_script.write_log_line(project["home"], SLUG, line)
    assert code == 0, out
    assert logged(project) == f"- {line}\n"
    done = cli("--log", str(project["home"]), "--slug", SLUG, "--line", line)
    assert done.returncode == 0, done.stderr
    assert logged(project) == f"- {line}\n- {line}\n"


@pytest.mark.parametrize("line", [
    "decided: /plan-work — because I said so — the plan holds no task",
    "decided: /plan-work",
    "recommended: /review-change — the scope is delivered",
])
def test_a_door_line_the_commit_check_would_refuse_is_refused(project, line):
    """«refuses a line whose form the commit check would refuse» (SPEC-011 R19)."""
    assert not goal.DOOR_LINE.match(line)
    done = cli("--log", str(project["home"]), "--slug", SLUG, "--line", line)
    assert done.returncode == 1, done.stdout + done.stderr
    assert done.stderr.startswith("refused: ")
    assert all(criterion in done.stderr for criterion in goal.CRITERIA)
    assert logged(project) == ""


@pytest.mark.parametrize("line", [
    "stop: tired — nothing left to say",
    "stop: gave-up",
    "stop: no-fact — the material states nothing",
])
def test_a_stop_line_of_no_class_of_the_list_is_refused_naming_every_class(project, line):
    """«and a `stop:` line whose class is not one of the classes SPEC-008 R21 holds; its help and
    its refusal print those classes» (SPEC-011 R19)."""
    done = cli("--log", str(project["home"]), "--slug", SLUG, "--line", line)
    assert done.returncode == 1, done.stdout + done.stderr
    assert ", ".join(goal.STOP_CLASSES) in done.stderr
    assert logged(project) == ""


@pytest.mark.parametrize("cls", goal.STOP_CLASSES)
def test_every_class_of_the_list_is_written(project, cls):
    code, out = deliver_script.write_log_line(project["home"], SLUG, f"stop: {cls} — a fact")
    assert code == 0, out
    assert logged(project) == f"- stop: {cls} — a fact\n"


def test_a_met_line_goes_to_the_projects_own_log_and_takes_no_slug(project):
    """«`bin/deliver.py --log <project-root> --line "met: <token> — <fact>"`, which writes to the
    delivery root's own `orchestration.md` and takes no `--slug`» (SPEC-011 R18)."""
    line = "met: ask-20261202T135935Z — the backlog is delivered"
    done = cli("--log", str(project["home"]), "--line", line)
    assert done.returncode == 0, done.stderr
    own = project["home"] / "deliveries" / "orchestration.md"
    assert own.read_text(encoding="utf-8") == f"- {line}\n"
    assert logged(project) == ""


@pytest.mark.parametrize("args", [
    ["--slug", SLUG, "--line", "met: ask-1 — delivered"],
    ["--line", "stop: gave-up — a fact"],
    ["--line", "run: deliver the plan"],
    ["--line", "met: ask-1"],
])
def test_a_met_line_takes_no_slug_and_nothing_else_goes_without_one(project, args):
    done = cli("--log", str(project["home"]), *args)
    assert done.returncode == 1, done.stdout + done.stderr
    assert done.stderr.startswith("refused: ")
    assert logged(project) == ""
    assert not (project["home"] / "deliveries" / "orchestration.md").exists()


def test_the_usage_error_and_the_help_name_the_classes(project):
    usage = cli("--log", str(project["home"]), "--slug", SLUG)
    assert usage.returncode == 2
    assert ", ".join(goal.STOP_CLASSES) in usage.stderr
    help_text = cli("--help").stdout
    section = " ".join(help_text.split("deliver.py --log", 1)[1].split("deliver.py --node", 1)[0]
                       .split())
    assert "whose class is none of " + ", ".join(goal.STOP_CLASSES) in section


def test_an_outstanding_report_refused_for_a_moved_node_is_a_re_bind_door(project, monkeypatch):
    """«a task waiting on a re-bind by planning over its slug» (SPEC-008 R8): `--outstanding`
    refusing a record over a node that moved names `/plan-work` over the slug, which `--next`
    hands as its door rather than a stop."""
    real = deliver_script.script_out

    def refused(*args):
        if args and args[0] == "--outstanding":
            return 1, ("refused: … whose text moved since the plan was derived; a record over it "
                       "answers the node as the binder never read it. Re-run /plan-work over this "
                       "slug — the binder reads the node as it stands")
        return real(*args)
    monkeypatch.setattr(deliver_script, "script_out", refused)
    record = nxt(project)
    assert record["kind"] == "decision" and record["mode"] == "rebind"
    assert entry(record) == "/plan-work"


def test_a_stop_line_stands_until_a_route_skill_commits_after_it(project):
    """«A run that resumes an initiative whose log closes on a stop line appends its lines after
    it» (SPEC-008 R4): a grant armed after the stop does not open a run past it; a route skill's
    commit over the initiative after the stop answers it."""
    log(project, "- stop: outside-task — a red no change to the task's own files answers")
    commit(project["home"], f"siegard {SLUG}: log", "deliveries")
    since = git(project["home"], "rev-parse", "HEAD").strip()
    record = nxt(project, since=since)
    assert not record.get("decisions"), record
    assert record["kind"] == "stop" or "measure" in record["step"]["command"], record
    assert "run:" not in str(record.get("step")), "no run opens past an unanswered stop"


# ------------------------------------------------------- R20: the findings policy


def reviewed_with(project: dict, findings: list[dict]) -> None:
    """The run delivered and reviewed, the review's record carrying the findings given; measured
    after, as a run ends."""
    import test_goal
    one_task(project)
    log(project, "- run: over the initiative the grant reaches")
    commit(project["home"], f"siegard {SLUG}: log", "deliveries")
    deliver(project)
    test_goal.review(project)
    path = project["home"] / "deliveries" / SLUG / "review" / "first.md"
    record = path.read_text(encoding="utf-8")
    head, body = record.split("---\n", 2)[1:3]
    held = yaml.safe_load(head)
    held["findings"] = findings
    path.write_text("---\n" + yaml.safe_dump(held, sort_keys=False) + "---\n" + body, encoding="utf-8")
    commit(project["home"], f"review-change {SLUG}: first", "deliveries")


ONE_WAY = {"pass": "conformance", "file": "src/orders/place.ts", "where": "line 12", "kind": "contradicts",
           "evidence": "x", "cost": "y",
           "correction": "Take the status values from the one declaration in place.ts."}


def nxt_correct(project: dict) -> dict:
    home = project["home"]
    return deliver_script.next_record(home, SLUG, None, None, project["since"], [], "contradicts")


def test_a_finding_with_one_code_only_way_is_the_corrective_plan_work_door(project):
    """«answered by one corrective increment over the file it names» (SPEC-011 R20): the door is
    `/plan-work` in mode `corrective`, its subject the file, its intake the record by path."""
    reviewed_with(project, [ONE_WAY])
    record = nxt_correct(project)
    assert record["kind"] == "decision" and record["mode"] == "corrective", record
    assert entry(record) == "/plan-work"
    assert record["decisions"][0]["subject"] == "src/orders/place.ts"
    assert "deliveries/s/review/first.md" in invocation(record) or "review/first.md" in invocation(record)


def test_without_a_findings_policy_no_corrective_door_is_handed(project):
    reviewed_with(project, [ONE_WAY])
    record = deliver_script.next_record(project["home"], SLUG, None, None, project["since"], [], None)
    assert record.get("mode") != "corrective"


@pytest.mark.parametrize("correction,why", [
    ("Either bind the node to this file, or take the values from the one declaration.",
     "more than one way"),
    ("Take the values from the declaration, or keep both lists.", "more than one way"),
    ("Bind domain/orders/status to this file so the list is a declaration the bind claims.",
     "specification or a binding"),
    ("Change the specification node so it holds the second list.", "specification or a binding"),
    ("", "no correction")])
def test_a_finding_offering_two_ways_or_touching_the_specification_is_the_persons(project, correction, why):
    """The route a finding deserves is one of the choices SPEC-006 R3 reserves: such a finding is
    never handed as a door, and the closing stop lists it with its reason."""
    reviewed_with(project, [{**ONE_WAY, "correction": correction}])
    record = nxt_correct(project)
    assert record.get("mode") != "corrective", record
    mine, left = deliver_script.corrective_candidates(
        goal.resolve(project["home"], None), SLUG, project["since"],
        project["home"] / "deliveries" / SLUG / "orchestration.md")
    assert mine == [] and any(why.split()[0] in line or why in line for line in left), left


def test_an_answered_finding_is_not_answered_twice(project):
    """A `decided: /plan-work <file> (corrective)` line answers the finding that names the file."""
    reviewed_with(project, [ONE_WAY])
    log(project, f"- decided: /plan-work src/orders/place.ts (corrective) — precondition unmet — "
                 f"the handoff hands no other door and its own check accepted")
    commit(project["home"], f"siegard {SLUG}: log", "deliveries")
    assert nxt_correct(project).get("mode") != "corrective"


def test_one_door_per_file_and_a_later_reviews_findings_are_never_answered(project):
    """Two findings on one file are one door; a review committed after the first is reported."""
    import test_goal
    reviewed_with(project, [ONE_WAY, {**ONE_WAY, "where": "line 40"}])
    fields = goal.resolve(project["home"], None)
    mine, _ = deliver_script.corrective_candidates(
        fields, SLUG, project["since"], project["home"] / "deliveries" / SLUG / "orchestration.md")
    assert [m["file"] for m in mine] == ["src/orders/place.ts"]
    later = project["home"] / "deliveries" / SLUG / "review" / "second.md"
    first = (project["home"] / "deliveries" / SLUG / "review" / "first.md").read_text(encoding="utf-8")
    later.write_text(first.replace("src/orders/place.ts\n  where", "src/orders/other.ts\n  where"),
                     encoding="utf-8")
    commit(project["home"], f"review-change {SLUG}: second", "deliveries")
    mine, _ = deliver_script.corrective_candidates(
        fields, SLUG, project["since"], project["home"] / "deliveries" / SLUG / "orchestration.md")
    assert [m["file"] for m in mine] == ["src/orders/place.ts"], "the second review is only reported"


def test_the_closing_stop_lists_the_findings_left_to_the_person(project):
    reviewed_with(project, [{**ONE_WAY, "correction": "Either bind it or rewrite it."}])
    measure(project)
    record = nxt_correct(project)
    if record["kind"] == "end":
        assert "findings left for the person" in record["stop"] and "src/orders/place.ts" in record["stop"]


def test_an_initiative_with_no_plan_and_no_recorded_ask_is_a_stop_that_names_the_missing_ask(project):
    """«A request whose recorded ask names a live initiative, or opens one under R14, is begun by
    `--next`» (SPEC-011 R17): with no ask recorded, the scope is the person's own words and
    nothing here composes it, so the answer is a stop that says what is missing."""
    shutil.rmtree(project["home"] / "plans" / SLUG)
    record = deliver_script.next_record(project["home"], SLUG, None, None, None, [], None)
    assert record["kind"] == "stop" and "no recorded ask names its scope" in record["stop"]
    assert "ask.py --record" in record["stop"]


def test_an_initiative_with_no_plan_and_a_recorded_ask_is_the_plan_work_door(project):
    shutil.rmtree(project["home"] / "plans" / SLUG)
    record = deliver_script.next_record(project["home"], SLUG, None, "siegard/telemetry/ask-x.md",
                                        None, [], None)
    assert record["kind"] == "decision" and entry(record) == "/plan-work"
    assert "siegard/telemetry/ask-x.md" in invocation(record)
