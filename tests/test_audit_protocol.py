"""`tools/audit_protocol.py` makes an audit of a specification repeatable: the same root gives the
same sample, and an interval over the defects found is computed one way.

The maintainer's own tool, never shipped: an audit read by several readers had one pattern score 2,
1 and 3 across three projects, and what this fixes is the part no reader's judgment should vary —
which nodes are read, and how far a count over them reaches. What a node is judged as stays the
reader's. Nothing here refuses a specification.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tools"))
import audit_protocol  # noqa: E402

PROTOCOL = REPO / "tools" / "audit_protocol.py"
FIXTURE = REPO / "tests" / "fixtures" / "spec-model"


def ids(count: int) -> list[str]:
    return [f"rules/area/rule-{n:03d}" for n in range(count)]


def test_a_class_no_larger_than_the_sample_is_read_whole():
    chosen, k = audit_protocol.sample(ids(14), 20)
    assert chosen == sorted(ids(14)) and k == 1


def test_a_larger_class_is_sampled_at_every_kth_from_the_first_in_byte_order():
    pool = ids(82)
    chosen, k = audit_protocol.sample(list(reversed(pool)), 20)
    assert k == 82 // 20 == 4
    assert len(chosen) == 20 and chosen[0] == pool[0]
    assert chosen == pool[::4][:20], "the order the caller listed them in never decides the sample"


def test_the_same_pool_gives_the_same_sample_every_time():
    assert audit_protocol.sample(ids(351), 20) == audit_protocol.sample(list(reversed(ids(351))), 20)


def test_byte_order_puts_an_uppercase_name_before_a_lowercase_one():
    chosen, _ = audit_protocol.sample(["b/x", "B/x", "a/x"], 20)
    assert chosen == ["B/x", "a/x", "b/x"]


@pytest.mark.parametrize("defects, read, low, high", [(0, 20, 0.0, 0.161), (1, 20, 0.009, 0.236),
                                                       (2, 20, 0.028, 0.301), (5, 20, 0.112, 0.469)])
def test_wilson_interval_at_95_percent(defects, read, low, high):
    found_low, found_high = audit_protocol.wilson(defects, read)
    assert found_low == pytest.approx(low, abs=0.002)
    assert found_high == pytest.approx(high, abs=0.002)


def test_a_zero_defect_sample_states_its_upper_bound_never_none():
    assert audit_protocol.wilson(0, 12)[1] == pytest.approx(0.242, abs=0.002)


def test_an_empty_sample_has_no_interval():
    assert audit_protocol.wilson(0, 0) is None


def test_the_sample_subcommand_lists_each_class_with_its_n_and_k():
    done = subprocess.run([sys.executable, "-B", str(PROTOCOL), "sample", str(FIXTURE)],
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    assert "rules" in done.stdout and "N=" in done.stdout and "n=" in done.stdout and "k=" in done.stdout
    assert "rules/troubleshooting/alert-opens-case" in done.stdout
    again = subprocess.run([sys.executable, "-B", str(PROTOCOL), "sample", str(FIXTURE)],
                           capture_output=True, text=True)
    assert again.stdout == done.stdout, "the same root must give the same sample"


def test_the_sample_leaves_out_logs_and_projections():
    done = subprocess.run([sys.executable, "-B", str(PROTOCOL), "sample", str(FIXTURE)],
                          capture_output=True, text=True)
    assert ".log" not in done.stdout and "projections/" not in done.stdout


def test_the_wilson_subcommand_prints_the_interval():
    done = subprocess.run([sys.executable, "-B", str(PROTOCOL), "wilson", "1", "20"],
                          capture_output=True, text=True)
    assert done.returncode == 0 and "0.9%" in done.stdout and "23.6%" in done.stdout, done.stdout


def test_a_root_that_is_no_directory_cannot_run():
    done = subprocess.run([sys.executable, "-B", str(PROTOCOL), "sample", "/nonexistent-root"],
                          capture_output=True, text=True)
    assert done.returncode == 2
