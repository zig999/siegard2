#!/usr/bin/env python3
"""Run the caller's build and test commands, capture what they printed, and record the outcome.

This exists so that nothing which judges a run also performs it. The review reads what this
writes and executes nothing, which is what keeps a run reproducible independently of the
judgment about it: a reviewer that ran its own suite would be the only witness to what happened,
and an implementer that could run its own tests would be the only witness to whether its work
passed. The mechanical half — invoke, capture, record the exit status — is decidable, so it is a
script's and not an agent's.

**It holds no knowledge of any technology.** The commands are the caller's: this composes none of
them, infers none from what it finds in the repository, and has no notion of which step is a
compile and which is a test. A runner that guessed the test command would be answering a
question about the consumer's project, and the guess would be wrong in the project that
mattered.

**The path is the identity.** A run is named by the caller and lands at `run/<slug>/` under the
delivery root, beside the nodes, kept the way `intake/` is kept under a work root: it is the
material a judgment was read from, never a node and never validated as one. A slug that already
exists is a refusal — evidence is not overwritten, and a second run says so with a second name.

**`--next` makes the second name this script's.** With it, `--run` names a base: the run lands at
the base where no run holds it or a number of it, and otherwise at `<base>-<N>`, N one past the greatest number any
run under that base already holds, and never less than 2. Which number is free is read from the
directory, so it is decided here and never composed by a caller; one past the greatest, never the
least free, so the names of one base read in the order their runs began: «A run's number is the runner's,
never its caller's» (SPEC-004 R28). The record's `run` says where it landed.

**No shell.** Each command is split into an argument vector with `shlex.split` and executed
directly. Nothing expands `&&`, `|`, `>`, `$VAR`, or a glob, and nothing a command prints can
start another one. A caller who needs a pipeline writes it into a file and names that file as
the command.

**No default timeout, and no default working directory.** A number this framework ships is a
number nobody calibrated, and an unbounded run is worse — so the timeout is a required input,
stated per run by whoever knows how long the suite takes, and recorded with the run. The directory
is required for the same reason: the commands only mean anything where the project sits, and a
directory this script chose in silence would produce a run against a tree nobody named, whose
every step failed for a reason the record could not show.

**A step that fails stops the run.** Later steps are recorded as not run rather than executed,
because a suite run against a tree that did not compile reports failures about a binary nobody
built. Which step compiles is not known here; that a failed step invalidates what follows it is.

**What lands on disk is whatever the commands printed, verbatim.** The environment is neither
recorded nor logged, but a command that prints a secret puts it in the log this writes. Nothing
here can tell a secret from a string shaped like one, and a redaction heuristic that guessed
would remove evidence a diagnosis needs while still missing the secret it was written for. Run
commands that do not print secrets.

**This script counts no tests.** It records what each command exited with and what it printed;
how many tests failed and why is read out of that output by whoever diagnoses it. Parsing a
reporter's format is knowledge of a stack, and this holds none.

**Each attempted step records when it started and when it ended.** Until siegard-run/2 the
record carried no clock on purpose, so two records of one command differed only where the
command did — and what that byte-comparability cost was that nobody, inside a session or after
it, could say what any step of any run took. When a run happened and how long each step held
the wall is the one fact that cannot be reconstructed once the run is over, so the record is
where it lives. A step never attempted carries null for both: nothing happened, and a clock
reading would claim something did.

**`--excerpt N` prints the tail of the step that failed, and to stdout alone.** What lands on
disk is unchanged by it: a run holds what the commands printed, verbatim, and the record's shape
is the contract above. The excerpt is for whoever has to send a failure back to whoever must fix
it. Without one a caller reaches for the log itself and has two ways to go wrong: read all of it,
since a failing step's output is unbounded, or invent a pattern that cuts it down, which is a
guess about a reporter's format that this script refuses to make anywhere else. The excerpt
guesses nothing. It is the end of what the command printed, bounded twice — to N lines, and to
500 characters of each of them, because a line count alone bounds nothing when one line can
hold a minified trace. It prints before the record, so a caller piping this output through `tail`
keeps the record and loses only the convenience. And it is never a diagnosis's input: whoever
says why a run failed reads the whole log from the run directory, which is why the record names
it.

**The record says what tree the run saw.** «A captured run records the tree it ran over.»
(SPEC-004 R31) At the run's end, after every step, `tree` holds the git toplevel of the working
directory, the commit `HEAD` named, and `changed`: the sha256 digest of every path `git status`
reported changed or untracked, spelled from the toplevel, a deleted path as null, and nothing under
this delivery root's `run/`, which holds this run's own logs and every earlier run's. A path
`changed` does not name is the bytes `HEAD` holds for it. Taken at the end, because a step may
rewrite what it read — a formatter the registry declares — and the tree a record binds is the one
the run left. Where no repository holds the working directory, `tree` is null. This is what
`bin/trace.py --bind-record` holds a record's files to: a file whose bytes no run of the task saw
is not bound.

**`--reuse` names a run that already stands, and executes nothing.** «A run of the delivery that
passed the steps the review would run, in the working directory it would run them in, over a tree
whose every path outside the framework's records holds the bytes the tree holds now, is the
review's capture, and `bin/run.py --reuse` names it and executes nothing.» (SPEC-004 R33) With it,
before anything is created, the tree as it stands is compared with the tree each earlier run under
this delivery root's `run/` recorded — one that passed, in the same directory, whose steps carry
the same names and commands in the same order — newest first. Where every path outside the
framework's records holds the same bytes in both, the first line printed is `standing: <run>`, the
record printed after it is that run's, whose `run` says which run to name, and nothing is
written. Where none stands, the run proceeds under `--run` as it would without the flag. The
records are the delivery root itself, the delivery, work and telemetry roots `siegard.json`
declares where one sits at or above it, and `siegard-trace.json` and `siegard-reconcile/` at the
toplevel: what the framework writes and no build reads. The specification root is compared, since
a project's tests may read it. A path git does not report — an ignored one — is outside both trees
alike, so a change to one does not stop a reuse.

Declared dependencies: none beyond the standard library.

Usage:  run.py <delivery-root> --run <slug> [--next] [--reuse] --cwd DIR --timeout-seconds N
               --step NAME="COMMAND" [--step NAME="COMMAND" ...] [--excerpt N]
        run.py --help    print this text and stop
Exit:   0 every step passed, or --reuse found a run that stands
        1 a step failed, timed out, or could not be found
        2 cannot run
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shlex
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import NoReturn

CANNOT_RUN = 2
CONTRACT = "siegard-run/3"
RUN_DIR = "run"
COMBINED_LOG = "run.log"
EXCERPT_LINE = 500
GIT_TIMEOUT_SECONDS = 60
SLUG = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def cannot_run(message: str) -> NoReturn:
    """Refuse before anything is executed or created. A bad input is never repaired into a
    default."""
    print(f"cannot run: {message}", file=sys.stderr)
    raise SystemExit(CANNOT_RUN)


def next_name(runs: Path, base: str) -> str:
    """The base where no run holds it or any number of it; otherwise one past the greatest."""
    numbered = re.compile(re.escape(base) + r"-([0-9]+)")
    held = [int(m.group(1)) for entry in (runs.iterdir() if runs.is_dir() else ())
            if (m := numbered.fullmatch(entry.name))]
    if not held and not (runs / base).exists() and not (runs / base).is_symlink():
        return base
    return f"{base}-{max([1, *held]) + 1}"


def git_answer(cwd: Path, *args: str) -> str | None:
    """What git printed, or nothing where it did not answer: a run is never refused for the tree."""
    try:
        done = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True,
                              timeout=GIT_TIMEOUT_SECONDS, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return done.stdout.decode("utf-8", errors="surrogateescape") if done.returncode == 0 else None


def tree_of(cwd: Path, runs: Path) -> dict | None:
    """The tree the run left: toplevel, `HEAD`, and the digest of every changed or untracked path
    outside `runs`; null where no repository holds the working directory."""
    top = git_answer(cwd, "rev-parse", "--show-toplevel")
    if top is None:
        return None
    toplevel = Path(top.strip()).resolve()
    head = git_answer(toplevel, "rev-parse", "--verify", "-q", "HEAD")
    status = git_answer(toplevel, "status", "--porcelain=v1", "-z", "--untracked-files=all",
                        "--no-renames")
    changed: dict[str, str | None] = {}
    entries = (status or "").split("\0")
    for entry in entries:
        if len(entry) < 4:
            continue
        name = entry[3:]
        full = toplevel / name
        if full.resolve().is_relative_to(runs.resolve()):
            continue
        if full.is_file():
            changed[name] = "sha256:" + hashlib.sha256(full.read_bytes()).hexdigest()
        elif not full.exists():
            changed[name] = None
    return {"root": str(toplevel), "head": head.strip() if head else None,
            "changed": dict(sorted(changed.items()))}


def record_places(delivery: Path, toplevel: Path) -> tuple[set[str], tuple[str, ...]]:
    """The framework's records, spelled from the toplevel: the files and the directory prefixes a
    reused run's tree may differ in, since no build reads them."""
    places = [delivery.resolve()]
    for home in (delivery.resolve(), *delivery.resolve().parents):
        declared_file = home / "siegard.json"
        if declared_file.is_file():
            try:
                declared = json.loads(declared_file.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                declared = {}
            for key in ("delivery_root", "work_root", "telemetry_root"):
                if isinstance(declared, dict) and isinstance(declared.get(key), str):
                    places.append((home / declared[key]).resolve())
            break
        if home == toplevel:
            break
    prefixes = tuple(sorted({place.relative_to(toplevel).as_posix() + "/" for place in places
                             if place.is_relative_to(toplevel) and place != toplevel}))
    return {"siegard-trace.json"}, prefixes + ("siegard-reconcile/",)


def bytes_at(toplevel: Path, tree: dict, path: str, cache: dict) -> str | None:
    """The digest a recorded tree holds for a path: what `changed` says, else the blob at `head`,
    else nothing — an absent path and a deleted one read alike."""
    if path in tree["changed"]:
        return tree["changed"][path]
    key = (tree["head"], path)
    if key not in cache:
        try:
            done = subprocess.run(["git", "-C", str(toplevel), "cat-file", "blob",
                                   f"{tree['head']}:{path}"], capture_output=True,
                                  timeout=GIT_TIMEOUT_SECONDS, check=False)
            cache[key] = ("sha256:" + hashlib.sha256(done.stdout).hexdigest()
                          if done.returncode == 0 else None)
        except (OSError, subprocess.TimeoutExpired):
            cache[key] = "unreadable"
    return cache[key]


def standing_run(delivery: Path, cwd: Path, steps: list[tuple[str, list[str]]]) -> dict | None:
    """The newest passed run of these steps in this directory whose recorded tree holds, outside
    the framework's records, the bytes the tree holds now; nothing where none does."""
    runs = delivery / RUN_DIR
    current = tree_of(cwd, runs)
    if current is None or not current["head"] or not runs.is_dir():
        return None
    toplevel = Path(current["root"])
    files, prefixes = record_places(delivery, toplevel)
    wanted = [[name, shlex.join(argv)] for name, argv in steps]
    found = []
    for path in runs.glob("*/run.json"):
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        tree = record.get("tree") if isinstance(record, dict) else None
        recorded = record.get("steps") if isinstance(record, dict) else None
        if record.get("outcome") != "passed" or record.get("cwd") != str(cwd) \
                or not isinstance(tree, dict) or tree.get("root") != current["root"] \
                or not tree.get("head") or not isinstance(tree.get("changed"), dict) \
                or not isinstance(recorded, list) \
                or [[s.get("name"), s.get("command")] for s in recorded
                    if isinstance(s, dict)] != wanted:
            continue
        found.append((str(recorded[-1].get("ended_at") or ""), record))
    cache: dict = {}
    for _, record in sorted(found, key=lambda pair: pair[0], reverse=True):
        tree = record["tree"]
        paths = set(tree["changed"]) | set(current["changed"])
        if tree["head"] != current["head"]:
            moved = git_answer(toplevel, "diff", "--name-only", "-z", "--no-renames",
                               tree["head"], current["head"])
            if moved is None:
                continue
            paths |= {name for name in moved.split("\0") if name}
        if all(path in files or path.startswith(prefixes)
               or bytes_at(toplevel, tree, path, cache) == bytes_at(toplevel, current, path, cache)
               for path in paths):
            return record
    return None


def now() -> str:
    """The wall clock, UTC, to the millisecond — the resolution a step's duration is read at.
    UTC because a record is read on machines the run never saw, and an offset that moved with
    the runner's locale would make two steps of one run appear to overlap."""
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def parse_steps(raw: list[str]) -> list[tuple[str, list[str]]]:
    """Turn each NAME=COMMAND into a name and an argument vector, refusing anything ambiguous."""
    steps: list[tuple[str, list[str]]] = []
    seen: set[str] = set()
    for item in raw:
        name, separator, command = item.partition("=")
        if not separator:
            cannot_run(f"step {item!r} is not NAME=COMMAND")
        if not SLUG.fullmatch(name):
            cannot_run(f"step name {name!r} must be lowercase words joined by hyphens")
        if f"{name}.log" == COMBINED_LOG:
            cannot_run(f"step {name!r} would write {COMBINED_LOG}, which is the combined log of "
                       f"every step; the run would overwrite this step's own output — name it "
                       f"differently")
        if name in seen:
            cannot_run(f"step {name!r} is named twice; a run records one outcome per step")
        try:
            argv = shlex.split(command)
        except ValueError as broken:
            cannot_run(f"step {name!r}: {broken}")
        if not argv:
            cannot_run(f"step {name!r} has an empty command")
        seen.add(name)
        steps.append((name, argv))
    return steps


def run_step(argv: list[str], cwd: Path, timeout: int, log: Path) -> tuple[str, int | None]:
    """Execute one command, write everything it printed to log, and return how it ended."""
    try:
        completed = subprocess.run(argv, cwd=cwd, stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, timeout=timeout, check=False)
    except FileNotFoundError:
        log.write_text(f"command not found: {argv[0]}\n", encoding="utf-8")
        return "not_found", None
    except OSError as broken:
        # The command exists and still could not be invoked: not executable, a directory, a
        # binary this kernel cannot load. Letting it escape would end the run in a traceback
        # after the run directory was created — burning the name for a run with no record.
        log.write_text(f"cannot invoke {argv[0]}: {broken}\n", encoding="utf-8")
        return "not_found", None
    except subprocess.TimeoutExpired as expired:
        log.write_bytes(expired.output or b"")
        with log.open("a", encoding="utf-8") as handle:
            handle.write(f"\n[run] terminated after {timeout}s; what it printed up to then "
                         f"is above\n")
        return "timed_out", None
    log.write_bytes(completed.stdout)
    return ("passed" if completed.returncode == 0 else "failed"), completed.returncode


def excerpt(log: Path, lines: int) -> str:
    """The end of what one step printed, bounded to `lines` lines and to EXCERPT_LINE characters
    of each. A line cut says how many characters went with it, so a reader can tell a message
    that ended from one this bound ended. An unreadable log returns nothing: the record already
    names it, and a run is not made worse by a convenience that could not be had."""
    try:
        text = log.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    kept = []
    for line in text.splitlines()[-lines:]:
        if len(line) > EXCERPT_LINE:
            line = f"{line[:EXCERPT_LINE]} [+{len(line) - EXCERPT_LINE} characters]"
        kept.append(line)
    return "\n".join(kept)


def main() -> int:
    # add_help was always here; the description is what makes `--help` answer with this
    # script's own docstring, the same text its six siblings print, rather than a bare
    # flag list that says nothing about what a run records or refuses.
    parser = argparse.ArgumentParser(
        add_help=True, description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("delivery_root")
    parser.add_argument("--run", required=True, metavar="SLUG")
    parser.add_argument("--next", action="store_true")
    parser.add_argument("--reuse", action="store_true")
    parser.add_argument("--timeout-seconds", required=True, type=int)
    parser.add_argument("--step", action="append", required=True, metavar="NAME=COMMAND")
    parser.add_argument("--cwd", required=True)
    parser.add_argument("--excerpt", type=int, metavar="N")
    args = parser.parse_args()

    root = Path(args.delivery_root)
    if not root.is_dir():
        cannot_run(f"delivery root {root} is not a directory")
    if not SLUG.fullmatch(args.run):
        cannot_run(f"run name {args.run!r} must be lowercase words joined by hyphens; "
                   f"the path is the identity and this one computes to none")
    if args.timeout_seconds <= 0:
        cannot_run("--timeout-seconds must be a positive whole number of seconds")
    if args.excerpt is not None and args.excerpt <= 0:
        cannot_run("--excerpt must be a positive whole number of lines; a bound of none is the "
                   "flag left off")
    cwd = Path(args.cwd).resolve()
    if not cwd.is_dir():
        cannot_run(f"working directory {cwd} does not exist")

    # Every input is validated before anything is created. A refusal that had already made the
    # run directory would leave an empty one behind and, worse, burn the name: the next run
    # under it would be refused for a run that never happened.
    steps = parse_steps(args.step)

    if args.reuse:
        standing = standing_run(root, cwd, steps)
        if standing is not None:
            print(f"standing: {standing.get('run')} passed these steps in this directory over this "
                  f"tree, outside the framework's records; nothing ran, and that run is the capture")
            print(json.dumps(standing, indent=2, ensure_ascii=False))
            return 0

    while True:
        name = next_name(root / RUN_DIR, args.run) if args.next else args.run
        where = f"{RUN_DIR}/{name}"
        run_dir = root / where
        if run_dir.exists():
            cannot_run(f"{run_dir} already exists; a second run under one name would overwrite "
                       f"the evidence of the first — run again with --next, which names it")
        try:
            run_dir.mkdir(parents=True)
            break
        except FileExistsError:
            # The check above is advisory; this is the guard. A dangling symlink slips past
            # `exists()`, and two concurrent runs can both reach here — only one mkdir wins,
            # and under --next the loser reads the directory again.
            if not args.next:
                cannot_run(f"{run_dir} already exists; a second run under one name would "
                           f"overwrite the evidence of the first — run again with --next, "
                           f"which names it")
        except OSError as broken:
            cannot_run(f"cannot create {run_dir}: {broken}")

    recorded: list[dict[str, object]] = []
    stopped = False
    for name, argv in steps:
        if stopped:
            recorded.append({"name": name, "command": shlex.join(argv), "outcome": "not_run",
                             "exit_code": None, "output": None,
                             "started_at": None, "ended_at": None})
            continue
        log = run_dir / f"{name}.log"
        started = now()
        outcome, code = run_step(argv, cwd, args.timeout_seconds, log)
        recorded.append({"name": name, "command": shlex.join(argv), "outcome": outcome,
                         "exit_code": code, "output": f"{name}.log",
                         "started_at": started, "ended_at": now()})
        if outcome != "passed":
            stopped = True

    combined = run_dir / COMBINED_LOG
    with combined.open("w", encoding="utf-8") as handle:
        for step in recorded:
            handle.write(f"===== {step['name']} :: {step['command']} :: "
                         f"{step['outcome']} =====\n")
            if step["output"]:
                # The encoding is stated: a step log holds whatever bytes the command printed,
                # and reading it under the machine's locale would make one run's combined log
                # differ between two machines.
                handle.write((run_dir / str(step["output"]))
                             .read_text(encoding="utf-8", errors="replace"))
            handle.write("\n")

    failed = next((s for s in recorded if s["outcome"] not in ("passed", "not_run")), None)
    record = {
        "contract_version": CONTRACT,
        "run": where,
        "cwd": str(cwd),
        "timeout_seconds": args.timeout_seconds,
        "outcome": "passed" if failed is None else str(failed["outcome"]),
        "failed_step": None if failed is None else failed["name"],
        "steps": recorded,
        "combined_output": COMBINED_LOG,
        "tree": tree_of(cwd, root / RUN_DIR),
    }
    (run_dir / "run.json").write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n",
                                      encoding="utf-8")
    if args.excerpt is not None and failed is not None and failed["output"]:
        tail = excerpt(run_dir / str(failed["output"]), args.excerpt)
        if tail:
            print(f"===== {failed['name']} :: last {args.excerpt} line(s) of "
                  f"{failed['output']} :: {failed['outcome']} :: the whole of it is at "
                  f"{where}/{failed['output']} =====")
            print(tail)
    print(json.dumps(record, indent=2, ensure_ascii=False))
    return 0 if failed is None else 1


if __name__ == "__main__":
    # A reader that stops early — `| head` — ends this quietly, as it ends any command-line
    # tool, never as a traceback and a failing exit over output that was sound.
    import signal
    if hasattr(signal, "SIGPIPE"):
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    raise SystemExit(main())
