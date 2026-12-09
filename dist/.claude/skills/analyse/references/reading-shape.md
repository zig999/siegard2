# Reading `--shape`

Read during step 4 of `/analyse`, once `spec.py --shape --of` has printed. Each line is a thing to
open, and each has one answer:

- a node of yours at or past its class's 90th percentile (p90) is a node to reread whole, before any single
  section explains it. The class table is the only line that measures the specification drifting
  rather than one node being wrong, and drift has no defect to point at: every node on that list
  was defensible when it was written. Ask of yours what a reader gets from its length that the
  fields do not already carry, and cut what has no answer;
- a node of yours whose declared fields the log mostly filled is a node the material barely
  described: each decided field is a claim the reviewer accepts or rejects, a node the analysis
  introduced counts its own existence among them, and the count beside the node is what the report
  carries for it — the reviewer reads it before any node, so it must be true of the log as written;
- an `expression` longer than its `statement` has added rather than restated — the claim moves
  into the `statement` or becomes its own rule;
- a phrase two nodes share is one definition kept twice — name what it denotes and reference the
  name, and take the pair to the cross-check below;
- a normative field speaking about the specification is not a falsifiable condition — cut the
  remark;
- a long `statement` no scenario pins is where a concrete case would settle it, unless the rule
  is genuinely abstract;
- a `statement` carrying more than one modal (`MUST`, `MUST NOT`) is one sentence holding several
  obligations — split the second into its own rule unless it is the exception to the first;
- a rule a contract's refusal names, with no scenario anchored, is a condition a caller meets
  that no concrete case pins — anchor a scenario to it, unless the rule is genuinely abstract;
- prose naming more siblings than the fields declare is a node arguing rather than governing —
  «A sentence carrying both keeps the boundary and drops the argument» (SPEC-001 R14);
- a `why` at the far end of the log is where the same argument went instead — «`why` carries one claim a
  reviewer can reject» (SPEC-001 R9);
- a name held nowhere is a node you owe; a bare name two nodes answer to is a reference owed its
  full identity;
- a closure reaching most of the specification is all of the above at once.

Each is yours to fix now, in this invocation. What you leave standing, say so in the report and
say why — a number carried into the report unexamined is a measurement nobody acted on.

## Class signals

`--shape` closes on class signals: a rule or a constraint whose `statement` states what an
operation answers, a constraint declaring no `fitness`, a refusal condition written alike under
more than one operation. Each is a fact that may sit in the wrong home, and none is refused —
«A fact takes the first of these homes that holds it» (SPEC-003 §Rule). For every signal on a node
this analysis wrote, marked `>`, read the node against `references/where-a-behaviour-lives.md`:
move the fact to the home the table names, or, where it stays, say why in the report. A refusal
condition written under several operations is written once under an anchor; a status in a rule's
or a constraint's `statement` moves to the contract's `answers`. Signals on nodes this analysis did
not write are the specification's history, reported and left as they are.
