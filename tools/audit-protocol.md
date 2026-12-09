# Auditing a project's specification, standard and fidelity

The maintainer's method, beside `tools/audit_protocol.py`, which fixes which nodes are read and how
a count over them is bounded. It is never shipped and states no requirement: where it disagrees
with a specification or a schema, those win. A node is judged by the reader; the reader's
judgment is anchored below so two readers score one pattern alike.

## Sample

`python3 tools/audit_protocol.py sample <specification-root>` lists, per class, the nodes to read:
every k-th in byte order from the first, k being the class size divided by 20 rounded down; a class
of 20 or fewer is read whole. Record N, n and k with the result. A node that cannot be decided is
**undecidable** and counts outside the numerator, never replaced by another.

`python3 tools/audit_protocol.py wilson <defects> <read>` states the 95% Wilson interval of the
defects found. Report the upper bound per class: a zero over 20 nodes is a bound of 16%, and over
12 nodes 24%, never "none".

## Fidelity classes (one per sampled node)

| Class | Means | Evidence owed |
|---|---|---|
| held | the code does what the node says | the code's file and line, and a test or a reading |
| contradicts | code exists and does otherwise, or ignores an answer or its order | the node and the code side by side |
| held nowhere | no file holds the node's fact | the search made, and its empty result |
| outdated | the code removed it on purpose, or nothing reaches it | the commit, or the absence of every reference |
| undecidable | the evidence does not reach | the attempt made |

In doubt between held and contradicts, record contradicts; between held nowhere and outdated,
record held nowhere and say so. The reviewer's `kind` values (`contradicts`, `unstated`,
`restates`) and its `nowhere` are the same classes read per file by `/reconcile` and
`/review-change`: this table names no second definition, it reads the sample.

## Specification (score each 0 to 3)

Measure over the whole root where a script can, and over the sample where a reader must.

| Dimension | Measure | 3 | 0 |
|---|---|---|---|
| Clarity | vague words (adequate, fast, etc., and/or, as needed, TBD, TODO) per node | none | 30% of nodes or more |
| Testability | state the test of a node in one sentence | over 95% | under 50% |
| Completeness | answer five questions of comprehension from the specification alone | all five | three or more unanswered |
| Consistency | contradictions, two names for one term, references that do not resolve | none | two contradictions or more |
| Atomicity | one condition per `statement`; modals per `statement` (`spec.py --shape`) | none joined | over 30% joined |
| Traceability | node to file, to test, to decision log | over 95% | under 40% |
| What, not how | stack, command, table or framework named in a node | none | 20% or more |
| Contracts | direction, answers, refusals with their order | none incomplete | 30% or more |
| Acceptance | rules a scenario is anchored to; rules a refusal names with none (`--shape`) | over 90% | under 30% |
| Errors and edges | refusals listed, state machine total, numeric edges | all covered | none |
| Uniqueness | one fact in two nodes; prose arguing consistency | none | three or more |
| Reading cost | bytes per node: median, maximum, five largest | no outlier dominates | outliers dominate |
| Self-sufficiency | a node needing another document to be read | none | 20% or more |

## Standard (score each 0 to 3)

| Dimension | Measure |
|---|---|
| Origin | `because` names a consequence; `seen_at` names a file of the tree (`deliver.py --standard --against`) |
| Mechanical decidability | a `reading` rule a configured tool and a declared step already decide; a `tool` rule with no step |
| Scope | `applies_to` reaches files; a rule that reaches none (`--against`) |
| No conflict | rules against each other, against the specification, against the code |
| Coverage | conventions seen in ten sampled files that no rule states |
| One condition | a rule a reader applies to one file without judgment |
| Stable identity | no severity, no reused id |
| Declarations | `commands`, `presupposes` and `dependencies` match the tree |

## Reading the result

Report per project: the inventory, the sample (N, n, k), the score per dimension with the evidence
that earned it, the divergences with both sides, the behaviour in the code no node states, and
what was not verified. A figure from a script and a figure from a reader are reported apart. A
report that always finds something is a floor: name the far end of each distribution and stop.
