#!/usr/bin/env python3
"""Replay recorded conformance reviews with their `(beside)` nodes demoted to the candidate tier.

A review's node pack holds the nodes bound to the file under judgment and, marked `(beside)`, the
nodes the same batch binds to other files. Every beside node is answered once — `read` or
`nowhere` — and, in the consumer transcripts this tool was written from, ~97% of the nodes in a
pack were beside nodes and ~95% of them were answered `nowhere`; they also produced some findings.
Whether the findings they produce are worth their cost is a question about what the reviews would
have said without them, and this tool builds that experiment from recorded reviews.

Two arms are built from the same sample:

- **control (a)** — the recorded prompt and the recorded pack, run again. A model's rerun of an
  unchanged input differs from the recorded answer; the share of recorded findings the control
  fails to reproduce is the noise floor the variant is read against.
- **variant (b)** — the same prompt, with a pack that holds only the file's own nodes. The beside
  nodes are not removed from the review: the candidate index the prompt already names lists every
  node the batch answers for, and the reviewer opens one on demand (`candidates_opened`).

The tool runs no model. `sample` writes the cases and the prompts; the caller runs each prompt as
one `siegard:specification-conformance-reviewer` subagent and saves what it returned, one YAML file
per case and arm; `grade` compares those returns with the recorded ones and prints what the
variant lost, kept and gained. It reports and refuses nothing on a threshold: a lost finding is
listed with the file, node and kind so a reader can open it.

Usage:
    python3 tools/replay_beside.py sample <transcripts-dir> <out-dir> [--day YYYY-MM-DD]
                                   [--clean N] [--seed S] [--beside-only]
    python3 tools/replay_beside.py grade  <out-dir> --control <returns-a-dir> --variant <returns-b-dir>
    python3 tools/replay_beside.py grade  <out-dir> --self     # the recorded returns against themselves

<transcripts-dir> is a consumer project's directory under ~/.claude/projects/; the sample is read
from the subagent transcripts of its sessions. A case's returns are `<case-id>.yaml`.
"""
from __future__ import annotations

import argparse
import collections
import json
import random
import re
import shutil
import sys
from pathlib import Path

import yaml

try:
    LOADER = yaml.CSafeLoader
except AttributeError:  # pragma: no cover - PyYAML without libyaml
    LOADER = yaml.SafeLoader

AGENT = "conformance-reviewer"
BESIDE_NOTE = ("#   (beside): none in this pack — the nodes the batch binds to other files are in "
               "the candidate index; open one only where a fact points there")
PACK_PATH = re.compile(r"(/[^\s]*?/packs/[^\s]+?\.md)")
CANDIDATES_PATH = re.compile(r"(/[^\s]*candidates\.txt)")
BLOCK = re.compile(r"^=== ", re.M)


def text_of(content) -> str:
    if isinstance(content, str):
        return content
    return "".join(b.get("text", "") for b in content or [] if isinstance(b, dict) and
                   b.get("type") in (None, "text") and "text" in b)


def result_text(block: dict) -> str:
    c = block.get("content")
    return c if isinstance(c, str) else "".join(x.get("text", "") for x in c or [])


def read_review(path: Path) -> dict | None:
    """One recorded reviewer: its prompt, the pack it read, and its last message."""
    uses: dict = {}
    chunks: dict = {}
    prompt = None
    last = ""
    ts = None
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        ts = ts or rec.get("timestamp", "")
        msg = rec.get("message") or {}
        content = msg.get("content")
        if msg.get("role") == "user" and prompt is None:
            prompt = content if isinstance(content, str) else json.dumps(content)
        if msg.get("role") == "assistant":
            said = text_of(content)
            if said:
                last = said
        if isinstance(content, list):
            for b in content:
                if b.get("type") == "tool_use":
                    uses[b["id"]] = b.get("input") or {}
                elif b.get("type") == "tool_result":
                    inp = uses.get(b["tool_use_id"], {})
                    if "/packs/" in inp.get("file_path", ""):
                        chunks[inp.get("offset", 0)] = result_text(b)
    if not prompt:
        return None
    pack = "".join(chunks[k] for k in sorted(chunks))
    return {"id": path.stem.replace("agent-", ""), "ts": ts or "", "prompt": prompt,
            "pack_read": re.sub(r"^\d+\t", "", pack, flags=re.M), "return": last}


def split_pack(pack: str) -> tuple[str, list[tuple[str, str, str]]]:
    """The header, and the blocks as (identity, class, text); class is `beside` or `bound`."""
    parts = BLOCK.split(pack)
    blocks = []
    for raw in parts[1:]:
        head = raw.split("\n", 1)[0].strip()
        node = re.sub(r"\s*\((beside|verbatim)\)\s*$", "", head)
        blocks.append((node, "beside" if head.endswith("(beside)") else "bound", "=== " + raw))
    return parts[0], blocks


def variant_pack(pack: str) -> str:
    """The pack with every beside block removed and the header saying so."""
    header, blocks = split_pack(pack)
    lines = [BESIDE_NOTE if ln.startswith("#   (beside):") else ln for ln in header.split("\n")]
    return "\n".join(lines) + "".join(t for _, k, t in blocks if k == "bound")


def parse_return(text: str):
    body = re.sub(r"^```\w*\n|\n```\s*$", "", (text or "").strip())
    try:
        data = yaml.load(body, Loader=LOADER)
    except yaml.YAMLError:
        return None
    return data if isinstance(data, dict) else None


def finding_keys(ret: dict | None) -> list[tuple[str, str, str]]:
    return [(str(Path(str(f.get("file", ""))).name), str(f.get("node", "")), str(f.get("kind", "")))
            for f in (ret or {}).get("findings") or [] if isinstance(f, dict)]


def classify(node: str, pack_blocks: list[tuple[str, str, str]]) -> str:
    return next((k for n, k, _ in pack_blocks if n == node), "outside the pack")


def collect(transcripts: Path, day: str) -> list[dict]:
    found = []
    for path in sorted(transcripts.glob("*/subagents/*.jsonl")):
        meta = path.with_suffix(".meta.json")
        if not meta.exists() or AGENT not in meta.read_text(encoding="utf-8"):
            continue
        rev = read_review(path)
        if rev and rev["ts"].startswith(day):
            found.append(rev)
    return found


def prompt_with(rev: dict, pack_file: Path, candidates: Path | None) -> str:
    prompt = PACK_PATH.sub(str(pack_file), rev["prompt"], count=1)
    if candidates is not None:
        prompt = CANDIDATES_PATH.sub(str(candidates), prompt, count=1)
    return prompt


def sample(transcripts: Path, out: Path, day: str, clean: int, seed: int,
           beside_only: bool = False) -> int:
    revs = collect(transcripts, day)
    strata = collections.defaultdict(list)
    skipped = collections.Counter()
    for rev in revs:
        m = PACK_PATH.search(rev["prompt"])
        disk = Path(m.group(1)) if m else None
        pack = disk.read_text(encoding="utf-8") if disk and disk.exists() else rev["pack_read"]
        if not pack:
            skipped["pack on neither disk nor transcript"] += 1
            continue
        header, blocks = split_pack(pack)
        if not any(k == "beside" for _, k, _ in blocks):
            skipped["no beside node: the variant equals the recording"] += 1
            continue
        ret = parse_return(rev["return"])
        if ret is None:
            skipped["recorded return unparseable"] += 1
            continue
        keys = finding_keys(ret)
        classes = {classify(n, blocks) for _, n, _ in keys}
        stratum = ("beside-findings" if "beside" in classes else
                   "other-findings" if keys else "clean")
        rev.update(pack=pack, ret=ret, stratum=stratum, source=disk if disk and disk.exists() else None)
        strata[stratum].append(rev)
    rnd = random.Random(seed)
    picked = strata["beside-findings"] + ([] if beside_only else strata["other-findings"])
    cleans = sorted(strata["clean"], key=lambda r: r["id"])
    rnd.shuffle(cleans)
    picked += cleans[:clean]
    out.mkdir(parents=True, exist_ok=True)
    manifest = []
    prompts = []
    for rev in picked:
        cdir = out / "cases" / rev["id"]
        cdir.mkdir(parents=True, exist_ok=True)
        (cdir / "pack.a.md").write_text(rev["pack"], encoding="utf-8")
        (cdir / "pack.b.md").write_text(variant_pack(rev["pack"]), encoding="utf-8")
        (cdir / "return.recorded.yaml").write_text(
            yaml.safe_dump(rev["ret"], sort_keys=False, allow_unicode=True), encoding="utf-8")
        cm = CANDIDATES_PATH.search(rev["prompt"])
        cand = None
        if cm and Path(cm.group(1)).exists():
            cand = cdir / "candidates.txt"
            shutil.copyfile(cm.group(1), cand)
        for arm in ("a", "b"):
            text = prompt_with(rev, cdir / f"pack.{arm}.md", cand)
            (cdir / f"prompt.{arm}.txt").write_text(text, encoding="utf-8")
            prompts.append({"case": rev["id"], "arm": arm, "prompt_file": str(cdir / f"prompt.{arm}.txt"),
                            "return_file": f"{rev['id']}.yaml"})
        sizes = (len(rev["pack"]), len(variant_pack(rev["pack"])))
        manifest.append({"case": rev["id"], "stratum": rev["stratum"], "pack_bytes_a": sizes[0],
                         "pack_bytes_b": sizes[1], "candidates_copied": cand is not None})
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    (out / "prompts.jsonl").write_text("".join(json.dumps(p) + "\n" for p in prompts),
                                        encoding="utf-8")
    print(f"reviews read: {len(revs)}; skipped: {dict(skipped)}")
    print(f"strata available: { {k: len(v) for k, v in strata.items()} }; picked: {len(picked)} "
          f"({"every review with a finding on a beside node" if beside_only else "every review with a finding"}, {min(clean, len(cleans))} clean, seed {seed})")
    a = sum(m["pack_bytes_a"] for m in manifest)
    b = sum(m["pack_bytes_b"] for m in manifest)
    print(f"pack bytes: recorded {a:,}, variant {b:,} ({(1 - b / max(a, 1)) * 100:.0f}% fewer)")
    print(f"wrote {out}/manifest.json and {out}/prompts.jsonl ({len(prompts)} prompts, two per case)")
    return 0


def load_returns(directory: Path | None, cases: list[dict], out: Path) -> dict:
    result = {}
    for c in cases:
        if directory is None:
            path = out / "cases" / c["case"] / "return.recorded.yaml"
        else:
            path = directory / f"{c['case']}.yaml"
        result[c["case"]] = (parse_return(path.read_text(encoding="utf-8"))
                             if path.exists() else "missing")
    return result


def compare(recorded: list, other: list) -> tuple[list, list, list]:
    """Recorded findings kept, lost and moved; a finding is kept where node and kind recur."""
    kept, lost, moved = [], [], []
    pool = collections.Counter((n, k) for _, n, k in other)
    files = collections.Counter((f, k) for f, _, k in other)
    for f, n, k in recorded:
        if pool[(n, k)] > 0:
            pool[(n, k)] -= 1
            files[(f, k)] -= 1
            kept.append((f, n, k))
        elif files[(f, k)] > 0:
            files[(f, k)] -= 1
            moved.append((f, n, k))
        else:
            lost.append((f, n, k))
    return kept, lost, moved


def grade(out: Path, control: Path | None, variant: Path | None, self_check: bool) -> int:
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    recorded = load_returns(None, manifest, out)
    arms = {"recorded-against-itself": recorded} if self_check else {
        "control (a)": load_returns(control, manifest, out),
        "variant (b)": load_returns(variant, manifest, out)}
    for name, returns in arms.items():
        print(f"== {name}")
        missing = [c for c, r in returns.items() if r == "missing"]
        bad = [c for c, r in returns.items() if r is None]
        usable = [c for c in returns if c not in missing and c not in bad]
        print(f"cases {len(manifest)}; usable {len(usable)}; missing {len(missing)}; unparseable {len(bad)}")
        tally = collections.Counter()
        lost_list = []
        gained_clean = 0
        gained = 0
        for m in manifest:
            c = m["case"]
            if c not in usable:
                continue
            pack = (out / "cases" / c / "pack.a.md").read_text(encoding="utf-8")
            blocks = split_pack(pack)[1]
            rec, new = finding_keys(recorded[c]), finding_keys(returns[c])
            kept, lost, moved = compare(rec, new)
            _, unmatched, shifted = compare(new, rec)
            extra = unmatched + shifted
            for _, n, k in kept:
                tally[("kept", classify(n, blocks), k)] += 1
            for _, n, k in moved:
                tally[("moved", classify(n, blocks), k)] += 1
            for f, n, k in lost:
                tally[("lost", classify(n, blocks), k)] += 1
                lost_list.append((c, f, n, k, classify(n, blocks)))
            gained += len(extra)
            if not rec and new:
                gained_clean += 1
        print("recorded findings, by class and kind -> outcome in this arm:")
        for cls in ("bound", "beside", "outside the pack"):
            for kind in ("contradicts", "unstated", "restates"):
                row = {o: tally[(o, cls, kind)] for o in ("kept", "moved", "lost")}
                if any(row.values()):
                    total = sum(row.values())
                    print(f"  {cls:17s} {kind:12s} recorded {total:3d}: kept {row['kept']}, "
                          f"same file and kind under another node {row['moved']}, lost {row['lost']}")
        print(f"findings the arm made that the record did not: {gained}; "
              f"recorded-clean cases that gained a finding: {gained_clean}")
        for c, f, n, k, cls in lost_list:
            print(f"  lost: case {c}  {f}  {n}  [{k}, {cls}]")
    return 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sample")
    s.add_argument("transcripts", type=Path)
    s.add_argument("out", type=Path)
    s.add_argument("--day", default="2026-12-04")
    s.add_argument("--clean", type=int, default=40)
    s.add_argument("--seed", type=int, default=1)
    s.add_argument("--beside-only", action="store_true",
                   help="keep only the reviews with a finding on a beside node, besides the clean ones")
    g = sub.add_parser("grade")
    g.add_argument("out", type=Path)
    g.add_argument("--control", type=Path)
    g.add_argument("--variant", type=Path)
    g.add_argument("--self", dest="self_check", action="store_true")
    args = ap.parse_args(argv)
    if args.cmd == "sample":
        return sample(args.transcripts, args.out, args.day, args.clean, args.seed, args.beside_only)
    if not args.self_check and not (args.control and args.variant):
        ap.error("grade needs --control and --variant, or --self")
    return grade(args.out, args.control, args.variant, args.self_check)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
