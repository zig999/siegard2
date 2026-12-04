"""`tools/replay_beside.py` builds the beside-demotion experiment and grades it the same way every time.

No model runs here: what the variant pack keeps, how a finding is classified and how a variant's
return is compared with the recorded one are held over small fixtures.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("replay_beside", REPO / "tools/replay_beside.py")
rb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rb)

PACK = """# Node pack for src/a.ts — derived by trace.py --stage
#   nodes verbatim: constraints/own
#   (beside): read beside this file's bindings

=== constraints/own
source: x
digest: sha256:1
---
statement: own fact

=== constraints/neighbour-one (beside)
source: y
digest: sha256:2
---
statement: neighbour fact

=== constraints/neighbour-two (beside)
source: z
digest: sha256:3
---
statement: another neighbour fact
"""


def finding(node, kind, file="src/a.ts"):
    return {"file": file, "where": "l1", "evidence": "e", "cost": "c", "kind": kind, "node": node}


def test_the_variant_pack_keeps_only_the_file_s_own_nodes_and_says_so():
    out = rb.variant_pack(PACK)
    assert "=== constraints/own" in out
    assert "neighbour" not in out.replace("the nodes the batch binds to other files", "")
    assert "#   (beside): none in this pack" in out
    assert out.count("=== ") == 1


def test_a_pack_is_classified_by_the_mark_on_each_block():
    _, blocks = rb.split_pack(PACK)
    assert [(n, k) for n, k, _ in blocks] == [
        ("constraints/own", "bound"), ("constraints/neighbour-one", "beside"),
        ("constraints/neighbour-two", "beside")]
    assert rb.classify("constraints/neighbour-one", blocks) == "beside"
    assert rb.classify("constraints/elsewhere", blocks) == "outside the pack"


def test_a_return_with_a_fence_is_read_and_a_non_mapping_is_not():
    assert rb.parse_return("```yaml\nread: []\n```")["read"] == []
    assert rb.parse_return("just words") is None
    assert rb.parse_return("") is None


def test_a_recorded_finding_is_kept_moved_or_lost():
    recorded = [("a.ts", "n/one", "unstated"), ("a.ts", "n/two", "contradicts"),
                ("a.ts", "n/three", "unstated")]
    other = [("a.ts", "n/one", "unstated"), ("a.ts", "n/other", "contradicts")]
    kept, lost, moved = rb.compare(recorded, other)
    assert kept == [("a.ts", "n/one", "unstated")]
    assert moved == [("a.ts", "n/two", "contradicts")]
    assert lost == [("a.ts", "n/three", "unstated")]


def test_a_finding_is_matched_once_however_often_the_other_arm_repeats_it():
    recorded = [("a.ts", "n/one", "unstated"), ("a.ts", "n/one", "unstated")]
    kept, lost, moved = rb.compare(recorded, [("a.ts", "n/one", "unstated")])
    assert len(kept) == 1 and len(lost) + len(moved) == 1


def _review(tmp_path, ret):
    pack = tmp_path / "ws" / "packs" / "src__a.ts.md"
    pack.parent.mkdir(parents=True)
    pack.write_text(PACK, encoding="utf-8")
    sub = tmp_path / "proj" / "s1" / "subagents"
    sub.mkdir(parents=True)
    prompt = (f"file set: /r/src/a.ts\nnode set (node pack): {pack}\n"
              f"candidates: {tmp_path}/ws/candidates.txt\n")
    (tmp_path / "ws" / "candidates.txt").write_text("# index\n", encoding="utf-8")
    rows = [{"timestamp": "2026-12-04T10:00:00Z", "message": {"role": "user", "content": prompt}},
            {"timestamp": "2026-12-04T10:01:00Z", "message": {
                "role": "assistant", "content": [{"type": "text", "text": yaml.safe_dump(ret)}]}}]
    (sub / "agent-abc.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    (sub / "agent-abc.meta.json").write_text(
        json.dumps({"agentType": "siegard:specification-conformance-reviewer"}), encoding="utf-8")
    return tmp_path / "proj"


def test_sample_then_grade_reports_what_a_variant_lost(tmp_path, capsys):
    ret = {"findings": [finding("constraints/neighbour-one", "contradicts")], "read": []}
    proj = _review(tmp_path, ret)
    out = tmp_path / "out"
    assert rb.main(["sample", str(proj), str(out), "--clean", "0"]) == 0
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert [m["stratum"] for m in manifest] == ["beside-findings"]
    case = manifest[0]["case"]
    assert (out / "cases" / case / "pack.b.md").read_text(encoding="utf-8").count("=== ") == 1
    prompt_b = (out / "cases" / case / "prompt.b.txt").read_text(encoding="utf-8")
    assert "pack.b.md" in prompt_b and str(tmp_path / "ws" / "packs") not in prompt_b
    a, b = tmp_path / "ra", tmp_path / "rb"
    a.mkdir()
    b.mkdir()
    (a / f"{case}.yaml").write_text(yaml.safe_dump(ret), encoding="utf-8")
    (b / f"{case}.yaml").write_text(yaml.safe_dump({"read": []}), encoding="utf-8")
    capsys.readouterr()
    assert rb.main(["grade", str(out), "--control", str(a), "--variant", str(b)]) == 0
    text = capsys.readouterr().out
    control, variant = text.split("== variant (b)")
    assert "beside            contradicts  recorded   1: kept 1" in control
    assert "lost 1" in variant and "lost: case" in variant and "constraints/neighbour-one" in variant


def test_a_missing_return_is_counted_and_never_read_as_clean(tmp_path, capsys):
    proj = _review(tmp_path, {"findings": [finding("constraints/neighbour-one", "unstated")]})
    out = tmp_path / "out"
    rb.main(["sample", str(proj), str(out), "--clean", "0"])
    empty = tmp_path / "none"
    empty.mkdir()
    capsys.readouterr()
    rb.main(["grade", str(out), "--control", str(empty), "--variant", str(empty)])
    assert "missing 1" in capsys.readouterr().out


def test_beside_only_leaves_out_the_reviews_whose_findings_are_not_on_a_beside_node(tmp_path):
    proj = _review(tmp_path, {"findings": [finding("constraints/own", "unstated")], "read": []})
    both, only = tmp_path / "both", tmp_path / "only"
    rb.main(["sample", str(proj), str(both), "--clean", "0"])
    rb.main(["sample", str(proj), str(only), "--clean", "0", "--beside-only"])
    assert [m["stratum"] for m in json.loads((both / "manifest.json").read_text())] == ["other-findings"]
    assert json.loads((only / "manifest.json").read_text()) == []
