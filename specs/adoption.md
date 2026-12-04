---
id: "SPEC-005"
title: Adoption of existing source
status: proposed
contract_version: spec/1
---

# Adoption of existing source

## Scope

This specification fixes how source no delivery wrote enters a Siegard project: how its facts
reach the specification, how its files reach the trace, and how a project reads how much of its
tree has been adopted. It binds the reconciliation route's adoption staging, the fold that writes
its record, and the report that counts a target's files.

It decides where an adopted system's first specification comes from, what a binding of adopted
source rests on, which files an adopted node is bound to, the states a tracked file is in, and
when an adoption is complete. Four requirements reach past adoption to every reconciliation: R10,
which pairs a judgment binds, R11, which pairs a declared rewrite carries without one, R12, what a
judgment returns for each node it was handed, and R13, which pairs a change of a node's form
carries without one. Each is one rule whether the source was
adopted or delivered, and is stated here beside R3 and R4, which say what a binding rests on,
rather than in a second home. R14, which nodes a review's judge is handed, is stated beside R12
for the same reason: it is the other half of what a judgment answers for.

Grounds: a pilot over one context of a consumer backend in September 2026 — 15 source files, 69
nodes written from a survey of the source alone — found every node held by at least one file and
none held by no file; 35 findings, 18 of them facts the survey had left out or misread; and a
documentation increment that followed corrected 4 nodes, one of them a behavior the source
exhibits and the documentation forbids. A later consumer, read on 2026-10-01, held 286 tracked
files under one adopted target, 117 of them unsurveyed: 115 were tests, 7 of those already a
certification's proof. No route gave a test any other state, and the rule that tests are never
an area lived in a skill's prose, kept by a person filtering each area by hand. The same consumer
then read its uncertified tests into free-form notes and analysed them into 62 new nodes and 8
amended ones with no ledger: the adoption that followed named every candidate on every file, so
2007 of the 2093 node-file pairs one round judged came back `nowhere`, and a first round over its
constraints spent 26 judges on files the notes never cited while the notes named
`src/config/env.ts` beside ten of their facts.

### Decided elsewhere, deliberately not restated here

- What a specification holds, how material becomes nodes, and what is decided and disclosed —
  `specs/minimal-documentation.md` (SPEC-001), applied by the analyse skill.
- What an upstream system imposes that a consumed contract may name —
  `specs/metamodel.md` (SPEC-003 §Contract).
- How a test becomes a binding's decider — `specs/test-discipline.md` (SPEC-004).
- The shape of a reconciliation record — `reconciliation.json`; of survey material —
  `survey.json`; of intent material — `intent.json`; of the ledger — `ledger.json`.

## Definitions

- **Adopted source** — source under a target that no delivery wrote and the trace binds nothing
  to.
- **Candidate** — a node an analysis wrote from material read from adopted source, named to the
  staging that judges that source — by the ledger, per file the material read it at or governs,
  or by the invocation; or a node a delivery found held in source the trace binds it to none of,
  named by the invocation its record writer printed (R3).
- **Intent material** — material read from a target's declared tests: what the source should do,
  each fact beside the test it was read at and the file of the source it governs.
- **Ledger** — the record beside survey or intent material saying, per fact line, the node that
  holds the fact or why none does, kept while its material is in use.
- **Adoption** — a reconciliation whose record carries `adopted`: every candidate read on every
  file of its set.
- **Test scope** — the files of a target the project declares as its tests, in `siegard.json`
  under `tests`. A test is a certification's material and never a survey's: it states what the
  source should do, and a survey reads what the source does. What a test states reaches the
  specification as intent material.

## Requirements

### Where the facts come from

- **R1** — Source no delivery wrote is adopted, never re-delivered: its facts reach the
  specification as material, and its files reach the trace through a judgment recorded per node.
- **R2** — The first material of an adopted system is read from its source alone, stating
  observable behavior, each fact beside the path it was read at. Documentation and intent
  material are material for the increments that follow, never merged into the first: the first
  specification is one every node of which the source holds, and what either corrects arrives as
  an ordinary change to it. Text that only names a control — a button, column, tab or menu label,
  an accessible name, a placeholder — and a client's tuning of its own requests — a cache
  lifetime, a retry count — are what the implementation chose and never a fact of the domain;
  text that changes what a person can learn or do — a refusal or failure message, a closed
  vocabulary's label, an outcome notice — is one.

### What a binding rests on

- **R3** — A binding of adopted source rests on a reconciliation record whose judgment cleared
  the pair. The candidates are named in the invocation, never discovered; a raw bind the caller
  states is not an adoption. A delivery that finds its task already met by source names the
  adoption itself (SPEC-004 R20): its files are those the implementer found holding the fact, and
  its candidates the task's nodes the trace binds to none of them, as the record writer printed
  them.
- **R4** — An adopted node binds the files whose judgment holds its fact and no others. A
  candidate no file of the set holds is reported and bound to nothing; a file the trace already
  binds it to must still hold it.

- **R10** — A reconciliation binds each pair on its own file's judgment. Where a node's fact is
  still held in some files bound to it and read nowhere in another, with nothing found against
  the node, the files that hold it are bound, and the file that stopped holding it is released by
  the bind where a second judgment, blind to the first, also reads the fact nowhere in it and the
  node stays bound to a file whose binding is current; where the second judgment reads it held in
  whole or in part, or no other file bound to the node is current, the release is a person's to
  decide, never one a fold or a bind makes. That release drops the pair alone, and so does
  the release of a pair read nowhere where no file of the set holds the fact: every other file
  bound to the node keeps the stamp it had, and a pair no record reads nowhere is never released.

  Grounds: an audit of two consumers on 2026-10-19 re-judged, blind, pairs a node-level fold had
  left unbound because a sibling file read nowhere. A fresh judge failed 8 of 43 such pairs
  against 25 of 65 pairs of nodes that had cleared whole, and a judge read twice disagreed with
  itself on 2 of 35. Releasing the pair read nowhere was not settled: a fresh judge found the
  fact held, in part, in 5 of 73 such pairs no reading had ever held.

  Grounds for the release dropping the pair alone, read on 2026-10-31 over five consumers
  (`salese2e`, `productorder`, `productcatalog`, `partymgmt`, `eternal`): of 1,266 stale pairs, 541
  had a last reading `nowhere` made after the file's last change, and nothing but a release
  clears them. The receipt then handed `--bind ... --replace` naming the holders, which writes the
  entry in full: of 284 entries still owed a release, 188 would also have dropped files of the node
  outside the reconciled set, read by nobody there — a median of 3 to 7 per node, 140 at most —
  and run in a clone it dropped one such file beside the pair. Where no file of the set held the
  fact, the bind handed no release at all, and 731 such entries were still bound; one session
  built the release by hand and dropped four files the person had not been asked about.

  Grounds for the release on two readings, read on 2026-11-09 over the traces and the 223
  reconciliation records of five sales consumers: 1,229 pairs a record read `nowhere` were still
  bound, 1,194 of them to a node that stayed bound to a file whose binding was current, and
  releasing those would have cleared 543 of the 1,008 stale pairs the traces held. Thirty of them,
  drawn across the five, were each read again by two judges blind to the first reading and to
  each other: 28 read the fact nowhere, 2 split one reading part and one nowhere, and none read it
  held. The release waits for a second reading because one reading is the judgment the 2026-10-19
  audit found wrong in part on 5 of 73 such pairs; the two that split are the kind it sends back
  to the person.

- **R11** — A pair whose file changed by a rewrite the reconciliation declares is carried to the
  file as it stands without a judgment, where the declared rewrite applied to the text the binding
  pinned reproduces the current text exactly and every step the declaration names passed over that
  tree. The rewrite and its claim to change no behavior are the declaration's; the reproduction and
  the run are the evidence. A pair the rewrite does not reproduce, whose node moved, whose pinned
  text the repository's history does not hold, or that an open finding stands against, is judged. A
  carried pair is no reading: it clears no finding and closes none.

  Grounds: on 2026-10-20 one consumer (productorder, HEAD 55b4e44) carried 347 `code` bindings over
  144 files, all made by a single commit outside any task (21f9639, a build migration to NodeNext).
  Recovering each pinned text from git and comparing: 143 files (346 bindings) differed only in
  relative module specifiers, each resolving to the same module, and one declared rewrite — a `.js`
  suffix on relative specifiers — reproduced all 143 byte for byte and 7 of the 8 certified tests
  whose text had moved; `package.json` was the one real change. Staged with that rewrite, 236 of the
  346 were carried and 110 stayed owed a judge, because an open finding in the consumer's own corpus
  stood against each. A clone that staged only the 72 files whose every drifted pair was carried
  bound 202 pairs with no judge, leaving 145 `code` bindings over 72 files where there had been 347
  over 144, and 1 `proof` finding where there had been 9. The same rewrite reproduced none of the
  other consumer's 193 drifted files whose pinned text git still held (newcatalog, HEAD c340af4),
  whose drift is content its own deliveries changed. No existing route answered such a pair without
  a judge: the omission needs identical bytes, the mechanical tier refuses a certification whose
  test moved, and a raw bind is recorded by nothing.

- **R12** — A judgment answers for every node it was handed, each once. A node bound to the file
  it read is answered with where its fact is held, or nowhere, and with what was read to say so.
  A node read beside the file's bindings that the file does not hold is answered by its identity
  alone: no record quotes that reading and no release rests on it.

  Grounds: read on 2026-10-31 over the saved returns of four consumers (`salese2e`,
  `productorder`, `productcatalog`, `partymgmt`) — 4,625 file returns, 44.7M characters, every
  `.returns/` directory whose record parses. Of 200,860 `read` entries, 187,199 answered
  `nowhere` (93.2%) and made 73.3% of the characters. Classified by whether the pair appears
  under the record's `encoded_at` or `observed_at` for that node — the only places the fold
  writes a pair, and the pairs `--release` reads — 3,190 were bound pairs (2.0% of the
  characters) and 184,009 were pairs read beside the bindings (71.3%), whose `held_at` and
  `evidence` the fold reads only to count where a candidate was judged and a review reads not
  at all. 4,228 of the returns were a review's. Carried as a list of identities, those entries
  shrink the returns by 49.3% (each entry's YAML serialization less one list line, summed: 22.06M
  characters; median 3,309 of a median 7,229 per return) to 54.4% (each whole return serialized
  before and after with one dumper). The returns are what the session that spawned the judges
  receives as notifications: over 10 consumer sessions in four days the reviewer ran 1,139 times,
  its returns a median 13.7k characters and 60% of all subagent return text (17.5M of 28.9M), and
  one session alone received 662 of them, 8.2M characters, in a project that compacted 19 times —
  figures as the evaluation that asked for this change reported them, not re-read here.

- **R13** — A pair whose node changed in form alone is carried to the node as it stands without a
  judgment, where the text the file was stamped against, recovered from the repository's history,
  has the reading the node has now (SPEC-003 R7). A pair whose stamped text the history does not
  hold, whose reading differs, that an open finding stands against, or whose node a live plan pins
  at the earlier text, is left as it stood. A carried pair is no reading: it clears no finding and
  closes none, and the file's own digest and judgment stay as they were.

- **R14** — A review hands each file's judge the nodes the trace binds to that file and no others. The plan's nodes are candidates: the candidate index names every one of them, and a judge opens one where a fact in its file points to it. A file the trace binds nothing to is still judged, over no node of its own. A target with no trace file at all has nothing bound, and its review's one judge reads the file set over the plan's nodes.

  Grounds: read on 2026-12-04 over the conformance reviewers that three consumers (`bff`,
  `productorder`, `salese2e`) started that day — 985, 236 and 191 of them. Before this, every plan
  node rode on every file as a node read beside its bindings. In `bff` that was 36,782 of the
  37,866 nodes in its packs (97%); 95% of them came back `nowhere`, the packs repeated 0.31 MB of
  distinct node text 146 times over, and 27 of 984 returns were refused for skipping the list
  (a median 47 nodes unanswered), each paid again as a fresh subagent. The reviewer was 55%, 46%
  and 31% of the three consumers' subagent cost that day, by cache_read×0.1 + cache_creation×1.25
  + output×5 + input×1 over assistant turns deduplicated by message id. The nodes read beside
  produced 25 of `bff`'s 64 findings (21 `unstated`, which a judge raises by searching the whole
  specification whatever its set, and 4 `contradicts`, all four in test-support files and two of
  them one finding repeated), 1 of `productorder`'s 19 and 6 of `salese2e`'s 46. Dropping them is
  estimated to save 17.6%, 3.4% and 7.0% of that subagent cost. An A/B replay of 42 `bff` reviews
  (`tools/replay_beside.py`) did not decide what the cut loses: its control, the recorded input
  run again, reproduced 0 of 25 recorded findings. The person weighed the four contradictions
  against the saving and accepted the loss on 2026-12-04. Keeping the plan's nodes on files the
  trace binds nothing to — where all four contradictions and 22 of the 25 findings were read —
  was weighed and set aside: it saves 7.8%, 1.0% and 1.9%. It is the reversal to take first, and
  is reopened when a record or a replay over a frozen input lists a `contradicts` on a plan node
  that the narrower judge did not return and the person reads it as real.

### What the tree holds

- **R5** — Every tracked file under a target is in exactly one state: bound — a binding names it,
  as a file it encodes or as the proof a certification pinned; holds-nothing — an adoption judged
  it and bound none of its candidates to it; outside — an adoption kept it out of the judgment;
  uncertified — the target's test scope holds it and no certification names it; unsurveyed —
  none of these. A file more than one of these describes is in the first of them, in that order:
  what a record judged is read before what a declaration or an exclusion says, and no record is
  rewritten. The states are computed from the trace, the reconciliation corpus and the
  project file, and the report refuses nothing. A tracked file is every entry git tracks under the
  target, a submodule included; a submodule holds no content of the repository, so outside is the
  one state an adoption can move it to.
- **R6** — Adoption changes no source. Tests already in the tree are certified where the human
  offers them, and prose in source is answered by the routes that already answer it. A declared
  test is never adopted as source: an area leaves it out, survey material or an adoption that
  names one is refused, and intent material names one only as the place a fact was read.
- **R7** — Adoption is complete when no file is unsurveyed and no node is unreached. Completion is
  computed, never recorded, and it is no gate: work may begin before it, at the cost the unbound
  files carry into the first review that reaches them. An uncertified test does not hold
  completion back: a test is certified where the human offers it, never owed.

### What the material owes

- **R8** — Every fact line of the material lands in a node or is left out with a stated reason,
  recorded per line in a ledger beside the material and outside the specification root. A line
  with neither is a fact the analysis dropped, and the ledger is refused. The ledger discloses
  where each fact went; it holds no fact, and no node carries it. An adoption reads a ledger only
  where all its material is survey or intent material and no line of it is left open, and refuses
  any other ledger (SPEC-001 R16). The adoption that reads a ledger removes it in the commit that
  takes its bindings, and a stopped adoption leaves it; a file that adoption kept outside is
  adopted later with its candidates named.
- **R9** — Every fact line of intent material names a test the material read and a file of the
  source it governs, and a line that names no test or no governed file is refused. An adoption
  over its ledger hands each governed file the nodes its facts landed in; a test is never a file
  of that set.

## Validation required before acceptance

1. For R3 and R4: an adoption stages without a trace and reads every candidate on every file of
   its set, a staging that names no candidate is refused, each cleared candidate is bound to the
   files whose judgment holds its fact and no others, and a candidate held nowhere is reported and
   bound to nothing — `tests/test_stage_fold.py` proves each
   (`test_an_adoption_stages_without_a_trace_and_reads_every_candidate_on_every_file`,
   `test_an_adoption_needs_candidates_and_is_no_other_staging`,
   `test_the_fold_binds_each_adopted_node_to_the_files_that_hold_its_fact`,
   `test_a_fact_held_nowhere_with_no_finding_binds_nothing_and_says_why`); an adoption a
   delivery names over files already bound to other nodes binds its candidate beside them and
   leaves their intact bindings as they were
   (`test_an_adoption_a_delivery_names_binds_its_candidate_beside_a_file_s_own_nodes`).
   For R10: `trace.py --stage-release` stages a second reading only of a pair a record read
   `nowhere` whose node stays bound to a current file or to a holder the record clears, telling
   the judge nothing of the first reading; `--bind-record` releases that pair only where the saved
   second reading also names it `nowhere` and the node keeps a current file once stamped, and
   leaves it to the person where the second reading finds the fact in whole or in part, where none
   was saved, or where no current file is left — `tests/test_stage_fold.py` proves each
   (`test_a_pair_read_nowhere_twice_is_released_by_the_bind_and_its_holder_kept` and the four
   beside it).
2. For R5: `trace.py --untraced` puts every tracked file in exactly one of the five states, a
   certification's proof counts as bound, a declared test no certification names counts as
   uncertified and that line is absent where no test is declared, and a submodule is kept outside
   and never handed to a survey, and a file two states describe is in the first — 
   `tests/test_stage_fold.py` and `tests/test_trace.py` prove each
   (`test_untraced_tells_the_four_states_apart_after_an_adoption`,
   `test_a_file_one_adoption_kept_outside_and_another_judged_holds_nothing`,
   `test_a_test_an_earlier_adoption_judged_stays_holds_nothing_once_tests_are_declared`,
   `test_untraced_counts_a_certification_s_proof_as_bound`,
   `test_untraced_counts_a_declared_test_no_certification_names_as_uncertified`,
   `test_untraced_prints_no_uncertified_line_where_no_tests_are_declared`,
   `test_a_submodule_is_kept_outside_and_never_handed_to_a_survey`).
3. For R6: survey material listing a declared test is refused, an adoption whose file set holds
   one is refused and hands the certification route, and a declared test offered as a proof is
   still certified — `tests/test_ledger.py` and `tests/test_stage_fold.py` prove each
   (`test_survey_refuses_material_that_lists_a_declared_test`,
   `test_an_adoption_refuses_a_declared_test_in_its_file_set_and_hands_the_certification`,
   `test_an_adoption_still_certifies_a_declared_test_offered_as_proof`).
4. For R7: `trace.py --convergence` puts every node in exactly one state, counts the files no
   binding names, and counts uncertified tests only where they are declared; no record of any
   contract carries a completion — `tests/test_trace.py` proves each
   (`test_convergence_puts_every_node_in_exactly_one_state`,
   `test_convergence_counts_the_files_no_binding_names`,
   `test_convergence_counts_uncertified_tests_only_where_they_are_declared`).
5. For R8: a fact line with no entry, an entry at no fact line, an entry naming a node the
   specification does not hold, and an entry naming both a node and a reason are each refused,
   and a complete ledger prints the candidates per file — `tests/test_ledger.py` proves each
   (`test_a_fact_line_with_no_entry_refuses_the_ledger`, `test_an_entry_at_no_fact_line_is_refused`,
   `test_a_node_the_specification_does_not_hold_is_refused`,
   `test_an_entry_naming_both_a_node_and_a_reason_is_refused_by_the_contract`,
   `test_a_complete_ledger_is_sound_and_prints_the_candidates_per_file`). An adoption staged over
   a ledger holding an open line, or material that is not survey or intent material, is refused —
   `tests/test_stage_fold.py` proves each
   (`test_an_adoption_refuses_a_ledger_with_an_open_line`,
   `test_an_adoption_refuses_a_ledger_over_prose_material`). The reconcile skill's adoption and
   the adopt-scope skill state that the adoption's commit removes the ledger it read —
   `tests/test_skill_contract.py` holds the sentence.
6. For R9: a fact line naming no test or no governed file is refused by line, a listed test the
   scope does not declare and a governed file that is a declared test are refused, a target
   declaring no tests refuses intent material, and an adoption over the ledger hands each
   governed file the nodes its facts landed in — `tests/test_intent.py` proves each
   (`test_a_fact_line_naming_no_test_is_refused_by_line`,
   `test_a_fact_line_naming_no_governed_file_is_refused_by_line`,
   `test_a_listed_test_the_scope_does_not_declare_is_refused`,
   `test_a_governed_file_that_is_a_declared_test_is_refused`,
   `test_a_target_declaring_no_tests_refuses_intent_material`,
   `test_an_adoption_over_intent_material_routes_each_governed_file`).
7. For R10: a node whose fact is held in some bound files and read nowhere in another, with
   nothing found against it, folds not cleared with the holders under `encoded_at` and binds
   them alone; a finding against the node, or an unattributed finding on a file bound to it,
   binds none of its files; the bind's receipt hands the release ready to run, over the pair read
   nowhere and nothing else, whether or not another file of the set holds the fact, and running it
   leaves a file bound outside the set at the stamp it had; a release of a pair no record reads
   nowhere is refused whole; and a record naming under `encoded_at` a path its `observed_at` does
   not is refused — `tests/test_stage_fold.py` proves each
   (`test_a_sibling_read_nowhere_leaves_the_holders_bound_and_a_release_owed`,
   `test_the_handed_release_drops_the_pair_read_nowhere_and_no_file_outside_the_set`,
   `test_a_node_no_file_of_the_set_holds_is_handed_its_release_too`,
   `test_a_pair_no_record_reads_nowhere_is_never_released`,
   `test_a_finding_against_the_node_binds_none_of_its_files`,
   `test_a_record_encoding_a_path_it_did_not_observe_is_refused`).
8. For R11: a pair a declared rewrite reproduces is staged for no judge and binds once every
   named step passed; a pair it does not reproduce, whose node moved, whose pinned text git does
   not hold, or that an open finding stands against, is judged; a red step binds none of them; the
   bind refuses a record whose rewrite no longer reproduces the file; a rewritten certified test
   keeps its certification live; and a carried pair is neither a clearance nor a finding in the
   corpus — `tests/test_stage_fold.py` proves each
   (`test_a_declared_rewrite_carries_the_pairs_it_reproduces_without_a_judge`,
   `test_a_pair_the_rewrite_does_not_reproduce_is_judged_and_named`,
   `test_a_rewrite_carries_no_pair_whose_node_moved_or_that_owes_a_finding`,
   `test_a_rewrite_whose_pinned_text_git_does_not_hold_carries_nothing`,
   `test_a_red_step_carries_no_rewritten_pair`,
   `test_the_bind_refuses_a_rewritten_pair_the_file_no_longer_reproduces`,
   `test_a_rewritten_proof_keeps_its_certification_live`,
   `test_a_rewritten_pair_is_neither_a_clearance_nor_a_finding_in_the_corpus`).
9. For R12: a node the pack marks read beside the file's bindings and the return names under
   `nowhere` folds as a `read` entry answering `nowhere` does — never a holder, still counted
   where the node was judged — a bound node named there refuses the return, a node answered in
   both `read` and `nowhere` refuses it, and a return answering every node in `read` still folds
   — `tests/test_stage_fold.py` proves each
   (`test_a_node_read_beside_and_named_nowhere_folds_as_a_read_nowhere`,
   `test_a_bound_node_named_nowhere_is_a_delegation_to_run_again`,
   `test_a_node_answered_in_read_and_in_nowhere_is_refused`,
   `test_the_pack_marks_every_node_read_beside_the_files_bindings`).
10. For R1 and R2, which no validator decides: the adopt-scope, survey and analyse skills and the
   domain surveyor cite the requirement each step carries in «…», `tests/test_spec_citations.py`
   proves each quote is a substring of the requirement it names, and `tests/test_adopt_scope.py`
   holds the skill's R1, R6 and R8 sentences.
11. For R13: a pair whose stamped text has the node's present reading is carried without a judge;
   a pair whose body or frontmatter value changed, whose stamped text git does not hold, that an
   open finding stands against, or whose node a live plan pins, is left as it stood; the carry
   keeps the file's digest, `judged`, `decided_by` and `proof`; a file stamped against an earlier
   equivalent text is carried and one stamped against a non-equivalent text is not; and a second
   carry changes nothing — `tests/test_trace_carry.py` proves each.
12. For R14: a review's pack holds the file's bound nodes and no plan node, the candidate index
   names every plan node, a bound one beside its files and an unbound one apart, a file the trace
   binds nothing to is staged for a judge over no node, a return answering a plan node is refused
   as answering outside its set, and the fold says the plan's nodes were left to the index —
   `tests/test_stage_fold.py` proves each
   (`test_the_plans_nodes_reach_no_pack_and_every_one_is_in_the_candidate_index`,
   `test_a_return_that_answers_a_plan_node_is_a_delegation_to_run_again`,
   `test_a_file_the_trace_binds_nothing_to_is_judged_over_no_node_of_its_own`).
