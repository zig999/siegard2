# Replaying conformance reviews without their beside nodes

`tools/replay_beside.py` answers one question about a change before it is made: **had a conformance
review been handed only the nodes bound to its file, with the nodes the batch binds to other files
left to the candidate index, what would it have found?**

This document explains; it governs nothing. The tool's docstring is its usage, and its tests are
`tests/test_replay_beside.py`.

## Why the question

In the bff transcripts of 2026-12-04, a review's node pack held ~1 node bound to the file and ~47
marked `(beside)`; 46 of those beside nodes recurred in at least half of the 985 packs, 95% of the
beside nodes were answered `nowhere`, and they produced 25 of the 64 findings (4 `contradicts`, 21
`unstated`). Beside nodes are most of a pack's bytes and a minority of its findings, not none. A
change that demotes them changes the contract each reviewer answers to (every node of its set is
answered once), so it is measured on the reviews that were recorded before it is written.

## The experiment

1. **Sample.** `sample` reads the reviewer subagents of one day from a consumer project's
   transcripts, keeps the reviews whose pack held at least one beside node, and picks every review
   with a finding plus `--clean N` reviews that found nothing (seeded); `--beside-only` keeps
   only the reviews with a finding on a beside node, the ones the variant can lose. It writes, per case, the
   recorded pack (`pack.a.md`), the variant pack (`pack.b.md`, beside blocks removed), the two
   prompts (`prompt.a.txt`, `prompt.b.txt`, differing only in the pack path) and the recorded
   return. `prompts.jsonl` lists every prompt with the file its return is to be saved as.
2. **Run.** Each prompt runs as one `siegard:specification-conformance-reviewer` subagent, in a
   consumer checkout of the project. What it returns is saved verbatim as `<case-id>.yaml` in one
   directory per arm. The tool runs no model.
3. **Grade.** `grade <out> --control <dir-a> --variant <dir-b>` compares each arm with the
   recorded returns: a recorded finding is *kept* where the arm returns the same node and kind,
   *moved* where it returns the same file and kind under another node, *lost* otherwise; findings
   the record did not have are counted, and lost ones are listed by case, file, node and kind.

The control arm reruns the recorded input unchanged. The recorded findings it fails to reproduce
are the noise of the model, and the variant's losses are read against that number, never against
zero. The tool states no threshold: it reports what was kept and lost and names the findings, so a
reader can open them.

`grade <out> --self` grades the recorded returns against themselves and must report every finding
kept and none gained; it is the check that a sample is readable before a model is paid for.

## What a replay does not hold

- The reviewer opens candidate nodes and the source from the checkout it runs in, not from the
  commit the recorded review ran at. A specification or source edited since the review moves the
  inputs of both arms alike; a run close to the recording, or from a checkout at its commit, keeps
  that smaller.
- Findings are matched by node and kind, not by their evidence text.
- A sample of one day of one project says nothing about another project's packs: productorder's
  packs hold ~1 node each and a different mix of findings.
- Cost is read from the transcripts of the runs, by the same estimator the transcripts of the
  recorded reviews were read with; the tool reports pack bytes only.
