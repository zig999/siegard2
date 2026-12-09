#!/usr/bin/env python3
"""The part of auditing a specification no reader's judgment should vary: which nodes are read, and
how far a count over them reaches.

An audit read by several readers scored one pattern 2, 1 and 3 across three projects. What a node
is judged as — held, contradicted, held nowhere, outdated — stays the reader's, and the rubric in
`tools/audit-protocol.md` says how. This script fixes the rest, so two audits of one root read the
same nodes and state the same interval for the same count.

    audit_protocol.py sample <spec-root> [--n 20]   the nodes to read, per class
    audit_protocol.py wilson <defects> <read>       the 95% Wilson interval of a count of defects

The sample is every k-th node of a class, in byte order, from the first, with k the class size
divided by the sample size, rounded down; a class no larger than the sample is read whole. The
order the nodes are listed in never decides it. A class is the first directory of a node's
identity; decision logs and projections are not nodes of the sample.

Nothing here refuses a specification, and no threshold is held: a sample states how far it
reaches, and a zero in it is a bound and never an absence.

Exit: 0 answered, 2 cannot run.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

SAMPLE = 20
Z = 1.96


def sample(identities: list[str], size: int = SAMPLE) -> tuple[list[str], int]:
    """The identities to read and the step between them. Byte order, so an uppercase name sorts
    before a lowercase one on every machine."""
    ordered = sorted(identities, key=lambda name: name.encode("utf-8"))
    if len(ordered) <= size:
        return ordered, 1
    step = len(ordered) // size
    return ordered[::step][:size], step


def wilson(defects: int, read: int, z: float = Z) -> tuple[float, float] | None:
    """The Wilson score interval of `defects` in `read`; none where nothing was read. Wilson and
    not the normal approximation, because a sample of twenty holding none still has an upper
    bound, and the normal interval says it has none."""
    if read <= 0:
        return None
    share = defects / read
    centre = share + z * z / (2 * read)
    spread = z * math.sqrt(share * (1 - share) / read + z * z / (4 * read * read))
    scale = 1 + z * z / read
    return max(0.0, (centre - spread) / scale), min(1.0, (centre + spread) / scale)


def classes(root: Path) -> dict[str, list[str]]:
    held: dict[str, list[str]] = {}
    for path in sorted(root.rglob("*.md")):
        identity = path.relative_to(root).with_suffix("").as_posix()
        if identity.endswith(".log") or identity.startswith("projections/") or "/" not in identity:
            continue
        held.setdefault(identity.split("/", 1)[0], []).append(identity)
    return held


def sample_command(root: Path, size: int) -> int:
    if not root.is_dir():
        print(f"cannot run: {root} is not a directory", file=sys.stderr)
        return 2
    held = classes(root)
    if not held:
        print(f"nothing to sample: {root} holds no node")
        return 0
    for name, identities in sorted(held.items()):
        chosen, step = sample(identities, size)
        print(f"{name}: N={len(identities)} n={len(chosen)} k={step}"
              + ("  (read whole)" if len(identities) <= size else ""))
        for identity in chosen:
            print(f"  {identity}")
    return 0


def main(args: list[str]) -> int:
    if args[:1] == ["sample"] and len(args) in (2, 4) and (len(args) == 2 or args[2] == "--n"):
        try:
            size = int(args[3]) if len(args) == 4 else SAMPLE
        except ValueError:
            size = 0
        if size < 1:
            print("cannot run: --n takes a whole number of at least 1", file=sys.stderr)
            return 2
        return sample_command(Path(args[1]), size)
    if args[:1] == ["wilson"] and len(args) == 3:
        try:
            defects, read = int(args[1]), int(args[2])
        except ValueError:
            defects, read = -1, 0
        if not 0 <= defects <= read:
            print("cannot run: wilson takes defects and read, whole numbers with 0 <= defects <= "
                  "read", file=sys.stderr)
            return 2
        low, high = wilson(defects, read)
        print(f"{defects} of {read}: {low:.1%} to {high:.1%} at 95%")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
