---
id: "SPEC-004"
title: Test discipline
status: proposed
contract_version: spec/1
---

# Test discipline

## Scope

This specification fixes how the framework derives, sizes and certifies the automated tests that
prove a delivered task: what a test is owed to, when one is written, when writing stops, and when
a test rather than a reading decides that a specification node's fact still holds. It binds the
agent that writes a proof, the agent that audits coverage, and the entry points that hand them
their inputs.

It decides the obligation set, the necessity and stopping rules, the partition of inputs, the
preference for a test over a reading wherever a finite test decides a fact, that no test a
delivery changes goes unnamed by its records, and which halves the validator enforces
mechanically. It also decides where a proof is cut (R18–R21, R23), when an implementation that stands still stands (R26), who answers a red build or a
red suite (R24, R25, R32), what a review answers for (R22), and what a run records of the tree it
ran over (R31), when a review's capture is a run already captured (R33), and how a wave of
subagents is waited for (R36).

Grounds: measured over 483 proof records and 95 reviews of two consumer projects in September
2026, the share of criteria a coverage audit found covered rose from 60% at one test per
criterion to 83% at two, and stayed between 78% and 82% at three or more. The proofs averaged
2.5 tests per criterion, the test code ran to 3.6 times the source it proved, and no specification
node of either project was decided by a test. Over the same period, 13 of 97 delivery commits of
one of the two projects changed a file under the target that no record of the delivery named —
every one of them a test file or a test's helper, an existing test adjusted as often as a new one
left out — so the file set the review that followed was handed never held them.

### Decided elsewhere, deliberately not restated here

- The shape of a proof record, a coverage entry and a certification return —
  `delivery-node.json` and `certification-return.json`.
- How a certified test becomes a binding's decider, and what a drift on the test does —
  `trace.json` and `bin/trace.py`.
- How a project arranges its tests — file placement, naming, stand-ins, levels, table-driven
  cases — the project's own standard under `standard.json`, never this framework.
- What a task's criteria are and how a plan words them — the plan-work skill and its decomposer;
  which task a proof belongs to is R18 and R19.

## Definitions

- **Obligation** — one condition a proof owes evidence to: a criterion of the task as the task
  states it; the fact of a specification node the task implements; an `UNDERDETERMINED` entry of
  the task's notes.
- **Evidence** — a test that fails when the obligation it protects is violated.
- **Finite test** — a test that decides a fact whole: one input against one expected result, or
  every pairing of a declared finite set.
- **Equivalence class** — inputs an obligation treats alike. A **boundary** is the input at which
  the obligation changes what it requires.
- **Redundant test** — a test whose removal leaves every obligation with evidence and every
  boundary protected.

## Requirements

### Derivation

- **R1** — Every test is derived from an obligation, never from the structure of the source: a
  class, a method, a branch or an internal call is not a reason for a test to exist.
- **R2** — Every test states what would have to break for it to fail. A test that cannot fail, or
  that asserts a literal or a value it computed itself, is not evidence and is not written.
- **R3** — A test asserts observable behavior — what is returned, answered, refused or recorded —
  and never which internal call happened; two implementations that both satisfy the obligation
  both pass it.
- **R4** — A behavior no obligation states is not tested. An inference the implementation recorded
  is not an obligation: an inference about arrangement gets no test, and an inference about
  behavior is a fact the specification does not hold, recorded as unproven and never pinned by a
  test.

### Size

- **R5** — A test is written only where it protects an obligation, or a stated part of one, that
  no other test protects. A test whose removal would leave every obligation protected is
  redundant and is not written.
- **R6** — Inputs are partitioned into equivalence classes; one representative per class is
  tested, and each boundary at which the obligation changes behavior is tested. A dimension of
  input that does not alter what the obligation requires never multiplies the set.
- **R7** — At most one test per valid behavior that is semantically distinct; a second example of
  the same valid behavior is redundant.
- **R8** — Writing stops when every obligation has evidence and no test is redundant. A test
  beyond that point names the distinct boundary it protects, or it is not written.
- **R9** — A test fails for one reason. Obligations share a test only where a failure still names
  which obligation was violated.

### What a test decides

- **R10** — Where a node the task implements states a fact a finite test decides, the proof
  carries a test that fails if that fact stops holding, whole, and names the node on that test.
  A finite test is preferred to a reading, and to a registry step's decision, wherever one exists:
  a reading or a step is the fallback for a fact no finite test decides, never the default for one
  a test could.
- **R11** — A declared transition set is finite: a node stating every pairing of a state and a
  trigger as a transition or a rejection is decided by a test over every pairing.
- **R12** — A fact no finite test decides — an identity spanning files, a totality over a set
  nothing enumerates — is recorded as unproven with why, and is never approximated by a test
  that asserts part of it as the whole.
- **R13** — Every claim that a test demonstrates a node is carried to certification by the review
  that reads the proof, and a node the task implements that no test claims is named in that
  review's report with the reason the proof gives; a claim certified is what makes the binding
  one a test decides.

### Coverage

- **R14** — Coverage is stated per obligation, never as a figure: the state of each criterion a
  review answers for, and of each node fact a certification reads, is named, and no percentage,
  line or branch measure stands in for it. An `UNDERDETERMINED` note is owed evidence by the test
  author and holds no coverage state of its own.
- **R15** — The coverage audit names every test in the set that no criterion it was handed
  derives, with what the test asserts. It is R1 and R4 read from the evidence side: a test with no
  obligation is a proof of something nobody stated. It is a reading and never a verdict — a test
  proving a node's fact under R10 stands there until the certification R13 carries claims it, and
  which of the two a test is, and what follows, is a person's.

### What a delivery names

- **R16** — Every path a delivery created, modified or deleted under its target source root is
  named by one of the delivery's records: the implementation's `files`, or the proof's `tests` or
  `files`. The file set a review is handed is the one the records name, so a path none names is a
  change no review reads, and a test changed there is changed where nobody would see it. A
  delivery whose tree holds such a path is refused before it is validated, and the refusal names
  the path.
- **R17** — A proof's `tests` name files its target source root holds while its plan is live. A
  test that moved or went is proved again, by the proof written anew; over a closed plan the
  record stands as written, and a test the tree no longer holds is reported, never refused.

  Grounds: on 2026-10-19 one consumer's proofs named 381 test paths its tree no longer held, a
  test directory having moved by hand, and `deliver.py --check` passed every delivery root that
  held them; all 381 sat in closed plans. A second consumer held none.

### Where a proof is cut

- **R18** — A task writes source, or its implementation already stands. A task planned to write no source carries `stands`, and before the task is written the trace binds each node the task implements to a file it names, and each file it names to a node the task implements. A task whose delivery finds its implementation already standing carries `stands` in its implementation record instead, held to the same bindings before the record is written (R20). A fact the plan's own deliveries will write into source is proven by the task that writes it, as that task's criterion, never by a task of its own.
- **R19** — A node whose fact already stands in source the trace does not bind to it gets no proof task. The plan reports the reconciliation that would bind it, over the files that hold it, and the proof waits for that binding.

  Grounds: on 2026-10-26 three successive plans of one consumer cut proof-only tasks in the
  ordinary decomposition, and none could be delivered — the record writer accepts a task that
  writes no source only with `stands`, and `stands` confirms only bindings the trace already
  holds. Two plans named files whose bindings did not cover the task's nodes, one of them a node
  the same run had just created (7 of 7 tasks, then 1 of 1); the third cut a proof of a
  constraint sibling tasks of the same plan implemented, and carried no `stands` at all. Each was
  refused at delivery, after the plan was committed; a goal over the third ended there. A
  plan-shape rule for the third form — a task whose nodes its dependencies all implement — fires
  on 96 tasks across five consumers, 94 of which wrote source, so R18's second sentence is held by
  the decomposer's judgment and not by a validator.

- **R20** — A delivery whose implementer finds every criterion of the task already met by source the tree holds writes no source: its implementation record carries `stands` over the files that hold the fact, and its proof follows as for any task. Where the trace does not hold the bindings R26 reads between those files and the task's nodes, the record writer refuses the record and names the reconciliation that would write them — an adoption over those files whose candidates are the task's nodes bound to none of them, or an ordinary one where every node is bound and a binding moved — and that reconciliation is the delivery's one door: an orchestrating run takes it, once per task, and delivers the task again. A node the task implements that the trace binds to a file whose binding is current is answered without a door: the refusal names that file, and the implementation stands where `stands` names it. A node bound only to files that moved has the ordinary reconciliation over those files as its door, and an adoption is the door only for a node the trace binds to no file. A node the adoption leaves bound to none of the files is a stop, and the person's: the implementer and the reconciliation's judges read the same files two ways. Where an adoption is the door, its candidates are the nodes bound to none of the files and also every node the `stands` files leave unbound that the trace binds to other files with a current binding: a file that extends the files a node already holds is bound to it by the judges' reading, and naming one of the others would claim the implementation stands at a file this task did not write. A node an adoption committed over the same files left bound to none of them is never an adoption's candidate again: the refusal names that adoption, hands no door for the node, and the stop is the person's. A task that implements no node is held to no binding: its record carries `stands` over the files that hold the fact and no `nodes`, and the writer reads no trace for it. A node the task implements that the trace binds to no file, where a `stands` file is a declared test, has no adoption to bind it, since a declared test is never adopted as source: the record writer writes the record as a delivery's, the `stands` files under `files` and each node's `encoded_at` naming them, and the review that follows judges each pair the delivery's bind stamps.

  Grounds: on 2026-10-30, reading every `orchestration.md` under the delivery roots of the sales consumers
  for a line naming a task whose implementer found the criteria met and wrote no file, 20 tasks in 5
  plans of two consumers stopped with `files` empty and no `stands` (13 of them in one plan); the estimator is that
  line match, so a stop logged in other words is not counted. The record writer refuses such a
  return, and nothing stated what the delivery then hands: each orchestration chose its own door,
  withdrawing the task from the plan in some and planning it again with `stands` in others.

  Grounds for the record carrying `stands` and the reconciliation being an adoption, read on
  2026-11-09 from the orchestration logs and transcripts of five sales consumers between
  2026-11-07 and 2026-11-09 (Siegard 5.47.1 to 5.79.1): about ten tasks in four plans stopped on
  this requirement's earlier form, which wrote no record and handed the person the plan over the
  slug carrying `stands`, or the reconciliation. Every one was taken by the person after the stop,
  and none reached a record without a loss: one delivery added a field to the logger's redaction
  list so the writer would admit a record (productorder `762ba5d`), one plan withdrew its last task
  (configurator `1dab02b`), and one run deleted six records and the review naming them (partymgmt
  `968d87c`). Where the trace bound a node to none of the files, the reconciliation handed was an
  ordinary one, which judges a file against the nodes the trace already binds to it: in partymgmt
  it read the two unbound nodes as candidates only and bound neither, so that door could not have
  closed. An adoption reads every candidate it is handed on every file and binds each where the
  judgment holds its fact (SPEC-005 R3, R4).

  On 2026-11-12 a delivery over `domain/product-configuration/price-line`, a node 10 of a plan's 21
  tasks implement, was refused three times for a task that wrote no source: each sibling delivery bound the node
  to the files it wrote and left the bindings of other nodes on a file it changed out of date, so the
  implementer's list, read from the criteria, named files the trace held for no node of the task or held
  stale. The retry and the two reconciliations cost 3 invocations of about 130k, 165k and 145k fresh tokens, and the
  goal ended in state B. The trace held the node bound to 7 files, 6 of them current, which the refusal did not say.

  Reading of 2026-11-16, from the `salese2e` stop of `inventory-real-nas-jornadas`: a task copying a contract and its generated client implemented seven nodes; the writer refused 9 problems and handed an adoption whose three candidates were the nodes bound to nothing, and the four bound to the other contract copies were left to be answered by naming one of those copies, which the task did not write. Replayed in a scratch clone with those four as candidates, the judges bound three nodes, 5 of the 9 problems went, and the 4 left were the nodes every judge answered `nowhere`; the second refusal then repeated the same adoption, and the nodes it named were exactly the reconciliation's `unheld`. Reversal: an adoption over candidates that already held a current binding binding a file whose judge read nothing of the node's fact.

  Grounds for the declared-test case, 2026-12-05: productorder's `ligar-nos-ja-cumpridos` stopped twice on this requirement (`100ad85e`, `acf3601b`): the writer refused `stands` over `tests/support/conformance-issuer-settings.ts`, `tests/support/conformance-issuer.ts` and `package.json` and handed an adoption, which `trace.py` refused because two of the files are declared tests (SPEC-005 R6), and the session handed the person a choice between leaving the nodes unbound and moving test support out of `tests/`. Of the nodes bound to no file in the three sales consumers (productorder 50, bff 1, salese2e 36), 13 of productorder's, each read by a subagent against the tree, hold their fact only in declared tests, every one about the module's own test tooling; none in the other two. Deliveries had already bound 33 of productorder's nodes and 51 of salese2e's to declared tests alone, by the record and the review this requirement now writes. A/B over the real refused return, the scripts at 6.6.1 against a prototype: 6.6.1 refused it and printed the adoption; the prototype wrote the record, `--bind-record` bound the three files and the review staged the pair in each pack. The conformance reviewer (sonnet, as the plugin pins it) then judged 26 pairs: the 13 nodes each over its own file and over a file of another area — 12 of 13 held, 13 of 13 crossed pairs answered `nowhere`, and the one own file answered `nowhere` holds a check of the node and not its fact; a file rewritten to skip an unknown argument and one rewritten to pass when the pinned copy is missing were each returned `contradicts`, and a first rewrite that still failed downstream was rightly held. One held pair also returned a `contradicts` the stop had hidden: the answer check exempts `@type` beside `@schemaLocation`.

- **R21** — A re-delivery of a task whose own earlier implementation record names every file that holds the fact writes no `stands`: the record is written again over those files, answering the task as it stands. A re-delivery names a file the tree did not change only where the record it replaces named it. A re-delivery that writes no source and finds the fact held in a file the earlier record does not name is R20's: its record replaces the earlier one carrying `stands`.

  Grounds: on 2026-10-30 one consumer re-bound eight delivered tasks whose implemented nodes had
  moved; the re-bind widened what each task implements and changed no criterion, so `deliver.py
  --check` refused all eight records (50 problems) for answering nodes they never read. The
  implementer of each re-delivery finds every criterion met by the files its own first delivery
  wrote, and R20 then stopped it; over three of the eight, `trace.py --encodes` bound 5, 5 and 10
  of the task's nodes to nothing, so the door R20 hands was `/reconcile`, then the plan carrying
  `stands`, then the delivery again — for a task whose files were already its own.

- **R23** — A task delivered as the substrate alone — it declares `produces`, and nothing it wrote is a file a rule of its standard reaches — owes no proof. Every other task owes one, a task that built the substrate and also wrote a file a rule reaches included.

  Grounds: `/implement-task` wrote no proof for any task that produced the substrate, while the
  validator exempted only the substrate alone from the proof a dependent needs. On 2026-10-30,
  across seven consumers, four substrate tasks held an implementation record and no proof; two
  of them had written test files the standard's rules reach and implemented 3 and 5
  specification nodes. No route returns to a delivered task, so neither proof was ever written:
  one plan was closed over it, and a goal over the other ended in state B with every other task
  of its scope delivered — while the full suite of its last review ran that task's 9 test files
  green.

- **R34** — A task carrying `stands` binds nothing at its delivery, so it leaves no file to a delivery. The file set a reconciliation is offered over a target leaves out a file bound to a node whose binding moved while a live task not yet delivered implements the node, because that task's delivery rebinds it; a task carrying `stands` is never such a task, and a file only such tasks would leave out is in the set — the reconciliation R20 names as their door. A bound file the tree no longer holds is in no set: it is named apart, with its node, as `trace.py --release`'s to answer.

  Grounds: `trace.py --check --reconcile-set` counted every undelivered task of a live plan as
  one whose delivery rebinds its nodes, and a delivery whose implementation stands binds nothing
  (R20). Replayed on 2026-11-18 over the 36 states of six sales consumers where a live plan held
  an undelivered task carrying `stands`: in 6, files were left "to a delivery" only because every
  live implementer of the moved node carried `stands` — 89 files, 11 of them the `stands` tasks'
  own, which the door of their refusal names. In a `claude -p` replay of `/deliver-scope` over one
  such state, one run read that set, concluded the reconciliation would not clear the refusal,
  and stopped where SPEC-008 R8 takes the door.

### Where a plan is cut over a red suite

- **R35** — A plan is cut over the suite as it stands. Before a planning invocation hands its scope to the decomposer, it runs the target's review phase — every step but one that writes, the suite last — once over the tree as it stands, through `bin/run.py`, and where that run ends red it hands the decomposer the run's name and what it printed. A run that passed and stands for the tree as R33 reads it is that run, and nothing executes. Every delivery runs the whole suite, so a test red before the plan is turned green by one task that holds all the work the test needs, and every other task whose suite would run it depends on that task. A target whose standard names no commands, or whose standard presupposes an artifact the tree does not hold, runs nothing here.

  Grounds: a suite red before the plan stops every task delivered ahead of the one that turns it
  green, each as a red no change to its own files answers. Read on 2026-11-18 from the sales
  consumers' orchestration logs since 5.116.0: 9 plans, 67 deliveries, 6 `outside-task` stops, 4
  of them a red only a sibling of the same plan answers — 2 over a suite already red at `HEAD`
  from committed partial work (`inventory` `e789ff4`, `salese2e` `a2b93306`), 2 over an existing
  test coupling files two tasks write (`salese2e`). A lookup of a captured red suite over the
  tree as it stands found neither red: in `inventory` the specification changed between the run
  and the plan. A replay of `backlog-decomposer` over the frozen inputs of the `inventory` plan
  `057c367` (`claude -p --agent`, opus, 3 runs per arm) cut the comparison task first, every other
  task depending on it, in 3 of 3 runs with this rule and the red handed to it, and in 0 of 3 with
  the rule alone, the red alone, or neither; over the `salese2e` plan `6349b12f` the rule alone
  changed nothing (0 of 3), since no input says which existing test checks which file; over the
  control plan `47e9041` it cut 16 and 19 tasks against 19 and 21.

### Who answers a red build

- **R24** — A build red whose fix lies only in files the project declares as its tests is answered by the delivery's test author, before the implementation record is written: the implementer writes no test, and the record cites the build that passed once the test author answered. A test the proof of another task names is answered here only where this delivery's files include one that task's implementation record names, or where every plan whose proof names it is closed; otherwise the red is a stop.

  Grounds: the build runs every step of the registry but the suite, the record is written only
  over a build that passed, and the test author was handed that record — so a red only a test
  could answer had no producer. On 2026-10-31, reading the build runs under the delivery roots
  of the consumer trees on one workstation (each `-build` run's `run.json` and the log of its
  failed step, for a test named missing or failing to compile), 68 were red and 2 were that red.
  One consumer's layout check requires a contract test for every routes file; its first task
  writing one stopped at the build as `outside-task`, handing `/plan-work`, which no re-plan
  answers, since every task writing a routes file meets the same build. Another consumer's
  typecheck reached an earlier task's test whose call the delivery's source legitimately
  changed; the session handed the test author a red build and no record, outside any stated
  route. A red worded otherwise in its log is not counted.

- **R25** — A suite red on a test the proof of an earlier task names is answered by this delivery only where its files include one that task's implementation record names, or where no plan whose proof names the test is live: the test author rewrites the test whole and it joins this delivery's proof. Where every plan whose proof names the test is closed, this delivery adopts the test whatever the files share: a closed plan takes no further record, so no re-delivery answers it. The rewrite keeps every condition an owning proof says the test fails when, except where a node as it stands states otherwise; one a node still states is never rewritten away, and the red is then a contradiction only a person settles. The proof's notes name each owning task. Which answer a red takes is printed by `bin/deliver.py --test-owner`, and only a red the diagnosis reads as `test` takes one. Otherwise the test is not edited here: the answer is a proof-only re-delivery of the owning task, which only a person names, which rewrites the proof and never the implementation record unless R32 finds that the implementation does not stand, and which runs only while every binding of a node that task implements to a file its implementation record names is current. A binding of another node to one of those files does not close it: the review that follows reads that binding, as it does for a task carrying `stands` (R26).

  Grounds: stated in `/implement-task` since the proof-only re-delivery shipped (9a2a3df) and in
  no specification until the audit of 2026-11-01 found the route with no requirement to hold it;
  it is the suite-time counterpart of R24's second sentence, and no measurement reopens it.

  The last sentence read any drift on the owning task's files as closing the route, whichever
  node it named, until R26 decided the same question for `stands`. On 2026-11-04, reading the
  trace at the commits of the two orchestration logs that recorded the route closed by drift (a
  file digest or a node digest out of date against each binding), the route was closed over four
  tasks: three had a binding of their own nodes out of date on a named file, and one —
  carrying a testable remainder — only other nodes' bindings, so the same question gets the
  same answer on both routes.

  The closed-owner answer was added on 2026-11-11. One consumer's delivery stopped twice that
  day on a suite red over tests whose every owning plan was closed — once on a scope table that
  lacked the identities the delivery added, once on two scans a node had just exempted generated
  clients from — and the proof-only re-delivery this requirement named could not run, because
  `/implement-task` writes nothing into a closed plan: the tasks were parked outside the tree and
  three test files were edited by hand at the person's dictation. Read from the sales consumers'
  commits of the four days before (40 commits × files modifying a test another plan's proof
  names; temp/20261111-adopt-scenarios/shared.py): 26 shared a file with the owner, 14 did not,
  and 12 of those 14 owners' plans were closed at the commit. Eleven of the 14 were edited inside
  the delivery under the agent text that admits "an existing test adjusted", and every one of the
  eight whose runs were read had passed its first suite: the test was changed before any red, so
  this requirement never ran. Replayed before the change: a test
  author handed the owning proofs' entries adopted the three tests with the person's own edits
  (2a49391, 5159eba), the whole suite green; with the node unchanged it returned the test
  contested rather than exempting the files; with a genuine code defect the adopted test stayed
  red on it.

- **R26** — A task carrying `stands`, in its plan or in its implementation record, is delivered only while the trace holds the bindings R18 requires and every binding of a node the task implements to a file `stands` names is current: a node the task implements bound to no `stands` file, a `stands` file bound to no node the task implements, a file changed since the binding was written, or a node whose text moved since the file was read against it makes the implementation not stand, and the record writer refuses the record. A node the task implements and a `stands` file the trace does not bind to each other are never that refusal while the node is bound to another `stands` file and the file to another node the task implements: the files hold the implementation together, and no file need hold all of it. A binding of a node the task does not implement to one of those files is never that refusal: the review that follows reads each `stands` file against every node the trace binds to it. A task that implements no node has no binding to read, and its `stands` files are held to the tree alone.

  Grounds: `/implement-task` held every `stands` file to `trace.py --check --all` and read any
  finding on it as "stands" false, whichever node the finding named — a reading inherited from
  the proof-only re-delivery, whose files are the task's own (R25), and decided nowhere for
  `stands`. On 2026-11-04, reading the trace at the commit that wrote each `stands` in the four
  consumer trees that carry one (sha256 of each named file at that commit against each binding's
  digest; file digests only, so a moved node is not counted), 23 tasks carried `stands` since R18
  shipped: none had a binding of its own nodes out of date, and 8 had another node's binding to
  a `stands` file out of date. Of those, one plan stopped — and resumed only after the person had
  the file released from three other nodes' bindings, dropping 11 more drifted files from them —
  and four deliveries proceeded, one disclosing it in its notes. Since 3.37.0 the review's
  conformance pass reads every file it reviews against every node the trace binds to it and
  restamps what that judgment clears, and a review of a `stands` task lists the `stands` files.

  The bindings R18 requires were read two ways until 2026-11-08: R20's door, `/plan-work`'s
  `--encodes` check and validation item 13 asked that every node be bound to some `stands` file,
  while R18 and the record writer asked that every file be bound to every node. One consumer
  plan's last task, its seven nodes held across four files that bound one to three of them each,
  was handed the plan's door, given `stands`, refused by the writer, reverted and withdrawn from
  the plan. Reading every task carrying `stands` in the four consumer trees that carry one
  against today's trace, 57 tasks: 38 bind every file to every node, 12 bind every node and every
  file to some node of the task, 2 name a file bound to no node of the task, 2 cover neither way
  and 3 name files the tree no longer holds. The 12 and the 2 were all written before the writer
  held the bindings (5.53.0), so the writer's form never refused a `stands` the other form admits
  but the one above; their reviews were not read for this measurement. The two forms that name a file bound to no node the task implements were so at the
  commit that wrote each record, and are refused by this requirement: such a file is not where
  the implementation stands.

- **R27** — A record writer reads the producer's return as one YAML mapping. Where it does not parse, each line whose key the record's contract types as a string, and whose single-line value does not stand alone as a string, has that value quoted whole, and the return is read again; the writer names each line it quoted and repairs nothing else. A return that still does not parse, that opens with a code fence, or that carries text before or after its mapping is refused, and the producer answers again.

  Grounds: on 2026-11-09, every mapping reply of `task-implementer` and `test-author` in the five
  `sales*` consumers' subagent transcripts (2026-10-10..11-09), read by the writer's own loader:
  of first replies, 6.1% did not parse in October (127 of 2,069) and 6.5% in November (48 of
  734), with the agents' instruction to quote such a value in place since 3.48.2. The failing line
  was a text field holding `: ` — `how` 73 times, `proves` 30, `effect` 21 — mostly code quoted in
  a sentence. Quoting those values whole read 151 of the 198 failing replies and changed none of
  the 3,180 that parse; where the producer answered again, its next reply was identical to the
  quoted one in 21 of 71 and at least 95% the same text in 41 more. Each answer again cost the
  subagent a median of $0.07 and 43 seconds (90th percentile 522 s), and opens a branch where one
  consumer committed a delivery with the previous proof. The 47 left are text before or after
  the mapping, a fence, or list items — two answers or prose, which no reading decides.

### What a review answers for

- **R22** — A review answers for its tasks as they stood when it was written. A task is reviewed as it stands where a review naming it lists every file the task's records name that its target source root holds and, where its coverage pass ran, answers every criterion the task states; a task some review names and none answers as it stands is owed a review, and a review written before the task or its records changed is never refused for it. A delivered task no review names is reported as never reviewed beside the outstanding tasks, and refused nowhere. The review being written is held to its tasks as they stand, and refused where it falls short. A path the records name that the target source root no longer holds — a file the delivery deleted — or that lies outside that root has no bytes a review reads: no review is held to list it, and the review's report names it as not read.

  Grounds: a review carries no pin, and every review was held, for as long as its plan was live,
  to the records and criteria of today. On 2026-10-29 one consumer's proof-only re-delivery wrote a
  helper after the first review of its task; the second review listed it, and the first was
  refused from then on — `deliver.py --check` failed, `/review-change` refuses to run over a
  delivery that fails it, and `--outstanding` refused to derive. On 2026-10-20 another consumer's
  re-plan reworded the criteria of reviewed tasks; its one review drew 17 refusals no later
  review could clear, and the person closed the plan to carry the work into a new initiative.
  Across seven consumers on 2026-10-30, these were the only two plans whose reviews drew either
  refusal.
  On 2026-11-02 a third consumer's goal ended in state B on the review alone: one task deleted
  seven files, as R16 requires its record to name, and another changed the repository's own
  `CLAUDE.md`, outside the target; `--stage` reads neither, `/review-change` handed 113 of the 121
  paths, and `--review` refused the record for the 8 it could not read. A deleted path holds
  nothing a judge opens and a path outside the target answers to no standard of it, so the
  review is held to what the root holds and says what it did not read.

- **R28** — A run's number is the runner's, never its caller's. A delivery names each run by its task and phase; an attempt under a name a run already holds lands one past the greatest number that name holds, never less than 2, so the runs of one name read in the order they ran.

  Grounds: on 2026-11-10, the run directories of every consumer delivery root on this machine
  (278 roots, 5,229 runs, 922 names retried) held 15 runs a session numbered against the rule
  the skill stated — "the next free `-N` suffix": a jump over a free number (`setup-9` over a
  free `-2`; `suite-6` over a free `-5`), a first retry named `-1`, and one attempt counter shared
  across phases (`setup-2`, `suite-3`, `build-4`); 7 more names begin at `-2` where nothing ever
  held the bare name. Six of the 15 fell in one partymgmt session on 2026-11-09..10, the `-9`
  after the session had listed `run/` and seen `-2` free. Nothing refused any of them:
  `bin/run.py` refused only a name already held, so the choice of number was a prompt's.

- **R29** — A review's report relays, whole and by task, every disagreement the proof of a task it reviews recorded under `contested`, as the person's to settle; the review neither settles nor ranks it. `bin/deliver.py --findings` prints them beside the counts it opens the report with, and the report carries what it printed.

  Grounds: on 2026-11-12, partymgmt's proofs held 21 `contested` entries over 19 proofs, and none
  of its 25 review records names one. Of its 59 person-facing reports, one deliver-scope report
  (20261105T084345Z) folded six of them into a single "disclosures" bullet, without the test
  author's ask that "the rule and the transactional-outbox constraint need an explicit decision".
  The retention it named, personal data left in `outbox_events` after a delete, still stood seven
  days later. Across the five sales consumers, 258 entries sat over 1,113 proofs, and 5 of 205
  review records mention the word. `/review-change` situated on the field and relayed nothing,
  and `/deliver-scope` relayed the review's findings, which held none of them, so whether a
  disagreement reached the person rested on an orchestrator choosing to compress it. The
  estimator was the YAML front matter of every `proof/**/*.md`, with each entry's distinctive
  terms searched in review records and in `.git/siegard/handoff/`. The relay costs about 750
  characters per review on average and 14.5k once at the worst delivery measured
  (productcatalog `dominio-inicial`, 24 entries). It lands on reviews and never on a task.


### Who answers a red suite on the delivery's own test

- **R30** — A suite red on a test the delivery's own test author wrote, which the diagnosis reads as `test`, is answered by that test author, re-entered once with the diagnosis: it rewrites the test whole, and the rewrite replaces the test in the proof. The rewrite keeps every condition the proof says the test fails when, except where a node as it stands states otherwise; a condition a node still states is never rewritten away, and the test then stays, the disagreement is recorded under `contested` quoting the node, and the red is the stop for a person. A red on a test the rewrite answered is that stop too. The diagnosis reads `test` only where the specification settles it against the test, so the rewrite overrules nothing a producer decided, and the runs on disk show the test between attempts.

  Grounds: 16 failures-pass diagnoses read from five sales consumers' transcripts between
  2026-11-11 and 2026-11-13 (Siegard 5.89.0–5.94.0), counted by the `failures_counted` field of
  each return: 6 `code`, 6 `setup`, 4 `test`. Of the 4, three were on a test an earlier task owned
  and took R25's rewrite or adoption, ending in a committed delivery with no stop; one was on a
  test the delivery's own test author wrote, and ended the goal in the stop `producers`
  (`configurator`, `provas-preco-desconto-catalogo`, 2026-11-13): the test expected a catalog price
  of "-5.00" to give a price line of -5, `rules/product-configuration/reduced-amount-is-never-below-zero`
  says neither amount of a price line is below zero, and the diagnosis read the code as right and
  named three ways to prove the reading where the floor does not hide it. The stop came after a suite run of about 10 minutes, the person's answer 7 minutes after it,
  and a rerun followed; the answer deleted the test, which dropped the proof of the node's reading of "-5.00" altogether. A replay of the
  re-entry, three independent test-author runs over the sandbox copy of that tree with the test
  as it was, produced the same rewrite each time — a negative tax amount of "-5.00" on a price of
  100.00, expecting a tax-included amount of 95 — changed three lines of the file and left the
  other 19 tests as they were; each run of the file passed 20 of 20, and two injected defects, a
  reader that refuses every text starting with "-" and a reader that reads "-5.00" as 5, each
  made the rewritten test, and only it, fail. Estimator: transcripts and subagent transcripts of
  the five projects, 48 hours; the replay ran `vitest` on the one file, not the whole suite.
  Reversal: a rewrite under R30 that a later review finds weaker than the proof's `fails_when` it
  was to keep, or a rewrite that dropped a condition a node still stated, narrows R30 to the stop
  alone.

### What a run saw

- **R31** — A captured run records the tree it ran over. At the run's end `bin/run.py` writes the git toplevel of its working directory, the commit `HEAD` named, and the sha256 digest of every path `git status` reports changed or untracked outside the delivery root's `run/`, a deleted path as null. `bin/trace.py --bind-record` refuses a record whose file it would bind where the file's bytes are not what a run that the task's implementation or proof record points at saw; a run recorded without a tree is named in a receipt and refuses nothing.

  Grounds: until this requirement a run recorded each step's command, outcome and clock, and
  nothing of the tree, so whether the source a record bound was the source its green run built
  could be read from nothing on disk; `bin/deliver.py` held a record to its run's outcome, steps
  and directory, never to its bytes. The proof's run is admitted beside the implementation's
  because a red suite answered `code` sends the implementer back into the source after the
  implementation record was written, and the suite run that follows is the one that saw the
  source the bind pins. Reversal: a bind this refuses where the person reads the file as unchanged
  in substance — a formatter's rewrite a step made — read in more than one of ten refusals, moves
  the comparison to what the run printed rather than the bytes.

- **R33** — A review captures a run only where none stands for it. A run of the delivery that passed the steps the review would run, in the working directory it would run them in, over a tree whose every path outside the framework's records holds the bytes the tree holds now, is the review's capture, and `bin/run.py --reuse` names it and executes nothing. The framework's records are the delivery root, the delivery, work and telemetry roots `siegard.json` declares, `siegard-trace.json` and `siegard-reconcile/`; the specification root is not one of them, since a project's tests may read it.

  Grounds: a review's capture answers whether the delivered tasks pass together, since two
  deliveries that each passed alone are not a change that passes together; a run that passed
  over the tree as it stands ran them together. Read on 2026-11-17 by
  `temp/20261117-goal/c4/scan_review_capture.py` over the sales consumers: of 258 review records,
  11 captured a run that recorded its tree; 8 followed an earlier passed run of the same steps in
  the same directory, and in 6 (`productorder` 4, `salese2e` 2) every path outside the
  framework's records held the same bytes. Each of the six re-ran 268 to 564 seconds of suite,
  2,310 seconds in all, and passed again; the paths that differed were the delivery's records,
  the reconciliation's returns and the trace. The other two (`inventory`) had changed test files
  and ran. A path git does not report, an ignored one, lies outside both trees alike, as it lies
  outside R31's. Reversal: a run of the same steps that ends red over a tree a reused capture
  saw, before any path outside the records changed, in more than one of ten reuses, withdraws
  `--reuse` from the review.

- **R36** — A wave of subagents is waited for in one command. After a skill spawns a wave whole in one message, it waits for that wave inside the one command `bin/trace.py --save-returns <target-root> <workspace> <transcripts-dir> --wait <wave>`, which saves every return that has arrived, repeats until the receipt reads `0 pending` for that wave or `--within` seconds have passed, and exits 0 for a closed wave and 1 for an open one. A session never ends its turn between a wave's spawn and the wave's close, and never repeats a command across turns to see whether a wave has closed. A command that ends with the wave open and saved no return in its run ends the wave as cut too wide, reported as the staging reports it.

  Grounds: each subagent's notification wakes a session that has ended its turn, and each wake
  reads the whole context again; the harness holds the notifications that arrive while a command
  runs and delivers them together when it returns. Read on 2026-12-04 by `measure.py` over the
  `bff` session transcript for 13:14 to 14:14 local: 25 waves of 20 subagents took 314 turns, 173
  woken by a notification, and the turns woken by a notification that only waited were 39% of the
  hour's relative cost (cache reads at a tenth of an input token, cache writes at 1.25, output at
  5). A synthetic pilot of two waves of 12 subagents, run once each way over the same sleeps,
  took 17 turns and 0.45M units ending the turn, and 2 turns and 0.08M units in one command; both
  closed 12 of 12. The earlier rule that a session never sleeps (5.11.0) answered 7,539 turns spent
  polling across turns; one command that polls inside itself spends none. The pilot polled files,
  not the receipt, and ran no subagent that never answered. Reversal: over at least four waves
  of a real review or reconciliation, fewer than 40% fewer turns per wave than the 12.6 the hour
  above held, or a wave whose command ended open while its returns arrived after, withdraws
  `--wait` from the skills.

- **R37** — A reading of what decides the nodes a trace binds counts nodes and never a rate. `bin/trace.py --owed` states, per class of node, how many are decided by a certification that still stands, how many by a reading with a test a refused certification said would close it, and how many by a reading alone; the count names a state of each node, and no percentage stands in for it (R14).

### When a proof-only re-delivery finds the implementation does not stand

- **R32** — A proof-only re-delivery whose suite is red on a test its own test author wrote, which the diagnosis reads as `code`, has found that the implementation does not stand, and the same invocation goes on as the task's re-delivery, once: the task implementer is handed the failing test and the diagnosis as the red it must answer, writes the source, the build runs, the implementation record is rewritten whole over that build, and the suite runs again. The implementer changes no file the project declares as its tests but those the test-author already wrote, and a declared test changed since the implementer was spawned is put back and ends the invocation: `bin/deliver.py --red-guard` holds the tree before the spawn, checks it after each return, and restores what moved. The test is not edited to answer it, and the proof is written over the suite that passed. A second suite red the diagnosis reads as `code`, or an implementer that returns no mapping, ends the invocation as a red no change to the task's own files can answer.

  Grounds: a test the proof-only re-delivery writes names, under `demonstrates`, a node the task
  implements, so a `code` red on it says the task's own implementation misses its own node — the
  case R25's premise that "the implementation stands" excludes. The route held no producer for it:
  `/implement-task` sends a `code` red to the task implementer, re-entered, and a proof-only
  re-delivery spawns none, so the red was logged as the stop `outside-task` and handed
  `/plan-work`, the person's. Read on 2026-11-17 by
  `temp/20261117-goal/c1/scan_proofonly_code.py` over the sales consumers' orchestration logs:
  92 stop lines, 21 `outside-task`, 4 a proof-only re-delivery red diagnosed `code`. In three
  (`partymgmt` 2026-11-01, `inventory` 2026-11-16, `salese2e` 2026-11-17) the failing test
  demonstrated a node the task implements and the fix lay in source; each ended its run, the
  person answered with a corrective increment over the same fact, and in one the corrective
  task was implemented outside the gate and the next run ended in a second stop. In the fourth
  (`salese2e` 2026-11-12) the fix lay in journeys the project declares as tests and the test
  author contested the node's reach: that red answers to no implementer, and the stop stands.
  Replayed in clones, an implementer handed that red edited the four journeys of other tasks,
  which that project's implementation records name and its `tests` declaration also matches —
  with leave to write any file holding the node's fact, and again when told in words that a file
  the declaration matches was never its own. The declaration is the boundary, since it is the
  project's own and a script reads it, and a script holds it: an instruction alone did not.
  Reversal: a re-delivery under R32 whose source a later review finds written against a test
  the diagnosis misread — a `code` red the specification settles against the test — in more than
  one of five, narrows R32 to the stop alone.

## Validation required before acceptance

1. The test author's judgment states R1 to R12 and cites each in the words above; the coverage
   auditor's judgment states R14 and R15 and the finite-test rule of R11; `tests/test_spec_citations.py`
   proves each quote is a substring of the requirement it names.
2. The delivery-node contract requires of every test what R2 requires, refuses a proof naming a
   node the task does not implement, refuses an unpaired list under a coverage pass that did not
   run, and admits a review written before the list existed — reporting it as one whose tests
   were never read for what no criterion derives, never refusing the delivery root that holds it
   — `tests/test_deliver.py` proves each.
3. The certification contract admits a remainder a test can close and one no test can, and names
   as examples of the second only facts R12 names; `tests/test_reconcile.py` proves the contract
   demonstrates every outcome.
4. `bin/deliver.py --unrecorded` refuses a tree holding a path under the target that no named
   record names, admits a helper the proof's `files` names and a deleted path a record names, and
   never counts the framework's own roots as the delivery's change; `tests/test_unrecorded.py`
   proves each.
5. For R17: `bin/deliver.py --check` refuses a live plan's proof naming a test its target does
   not hold, names the path, and hands the proof's rewrite; over a closed plan it prints the same
   finding as a receipt and exits as it would without it; a proof whose tests the target holds
   draws neither — `tests/test_deliver.py` proves each
   (`test_a_live_proof_naming_a_test_the_target_does_not_hold_is_refused`,
   `test_a_closed_proof_naming_a_test_the_target_does_not_hold_is_a_receipt`).
6. For R18 and R19: `/plan-work` holds every task carrying `stands` to `trace.py --encodes`
   before it writes it — every node the task implements listed for some file, and every file
   listing some node the task implements — and states both requirements in the words above; the backlog decomposer
   states R18's last sentence; `tests/test_spec_citations.py` proves each quote is a substring of
   the requirement it names.
7. For R20: the task implementer returns that case as a mapping carrying `stands`;
   `bin/deliver.py --check` admits an implementation record carrying `stands` over a task that
   carries none, and still refuses one whose task carries other files;
   `--write-implementation` refuses such a record where a node is bound to none of its files and
   prints the adoption that would bind it, its candidates those nodes, or the ordinary
   reconciliation where only a binding moved, and writes the record over `files` with each node's
   `encoded_at` where a `stands` file is a declared test and a node is bound to no file;
   `/implement-task` hands that line as its one door,
   and a run under a grant takes it once per task — `tests/test_deliver.py`, `tests/test_skill_contract.py` and `tests/test_deliver_next.py` prove each.
8. For R21: `bin/deliver.py --unrecorded` refuses a re-delivered implementation naming a file the
   tree did not change that the record it replaces did not name, and admits one the record it
   replaces named; `--write-implementation --replace` writes a re-delivered record carrying
   `stands` over files the earlier record did not name; `/implement-task` hands the implementer the
   record a re-delivery replaces — `tests/test_unrecorded.py`, `tests/test_deliver.py` and
   `tests/test_skill_contract.py` prove each.
9. For R22: `bin/deliver.py --check` admits a review that lists fewer files than its tasks'
   records now name, or answers criteria its tasks no longer state, and refuses it under `--review`
   naming it; `--outstanding` names a task some review names and none answers as it stands, and
   no task one review answers; and neither holds a review to list a path the records name that
   the target source root no longer holds or that lies outside it — `tests/test_deliver.py`
   proves each.
10. For R23: `bin/deliver.py --outstanding` names a task delivered as the substrate alone apart
    from a task implemented and unproven, and counts it delivered; `/implement-task` writes no
    proof only for a task that report names so — `tests/test_deliver.py` and
    `tests/test_skill_contract.py` prove each.
11. For R24: `bin/project.py --declared-tests` says which paths a red's fix names are tests the
    target declares; `/implement-task` hands the red to the test author only where every path is
    one, with the implementer's return in the record's place — its final reply, which
    `bin/deliver.py --implementer-return` writes outside the tree, never the transcript — and the
    test author takes that return; a declared test another task's proof names is answered only
    where this delivery's files include one that task's record names, and is otherwise the stop —
    `tests/test_project.py`, `tests/test_deliver.py` and `tests/test_skill_contract.py` prove
    each.
12. For R25: `bin/deliver.py --test-owner` prints, per test, every other task's proof naming
    it, that proof's plan live or closed, the files the two implementation records share, and
    `adopt`, `rewrite` or `re-deliver` — `tests/test_test_owner.py` proves each shape;
    `/implement-task`'s suite step runs it only on a `test` diagnosis, rewrites or adopts the
    test as it prints, hands the test author each owning proof's entry, stops on a `contested`
    adopted test, and otherwise hands the proof-only re-delivery, which only a person names and
    which runs `trace.py --check --all` before anything is written and reads the findings naming
    a node the owning task implements — `tests/test_skill_contract.py` proves each.
13. For R26: `bin/deliver.py --write-implementation` refuses a record carrying `stands` where a
    node the task implements has no binding to a `stands` file, where a `stands` file has no
    binding to a node the task implements, or where a binding between them has a file changed or
    a node moved since it was written; it writes the record where the files hold the nodes between
    them and no file binds every node, and where only a node the task does not implement has a
    binding out of date on one; where a node is bound to no `stands` file it names the files the
    trace binds it to that are current, prints no door for it while it names one, the ordinary
    reconciliation over them while all have moved, and the adoption only where it binds none; `/implement-task` states the requirement in the words above
    — `tests/test_deliver.py` and `tests/test_spec_citations.py` prove each.
14. For R29: `bin/deliver.py --findings` prints, after its counts, every `contested` entry of the
    proof of each task the review record names, whole and under the task's id, and names a proof
    it could not read; `/review-change`'s report states the requirement in the words above, and
    a run under a grant relays the disagreements the review relayed, each whole — `tests/test_deliver.py` and `tests/test_spec_citations.py`
    prove each.
15. Over the next consumer deliveries the measurement in the scope above is repeated: tests per
    criterion, covered share per review, and the count of nodes decided by a test. A covered share
    that falls below the two-tests-per-criterion figure recorded there is what reopens R5 to R8.
16. For R30: `/implement-task`'s red-suite file sends a `test` diagnosis on a test the delivery
    wrote to the test author, once, where the stop sat before, and keeps the stop for a second red
    on that test and for a test the author returns under `contested`; `agents/test-author.md`
    names the input that carries it, and SPEC-008 R21 holds `producers` to those two — `tests/test_skill_contract.py` proves each.
17. For R31: `bin/run.py` records the toplevel, `HEAD` and the changed and untracked paths' digests
    of a run in a repository, null where no repository holds the working directory, and never a
    path under the delivery root's `run/` — `tests/test_run.py`; `bin/trace.py --bind-record`
    binds a file unchanged since the implementation's or the proof's run, refuses one changed after
    both, refuses one changed after a run of a tree whose `HEAD` held it unchanged, and binds over a
    run recorded without a tree with a receipt naming it — `tests/test_run_tree.py` proves each.
18. For R32: `/implement-task`'s re-delivery file sends a `code` red on a test the proof-only
    re-delivery wrote to a task implementer handed it as the red it must answer, holds the tree
    with `--red-guard` before the spawn and checks it after each return, then the build and the
    implementation record rewritten whole, once; its red-suite file and
    `agents/task-implementer.md` name the same input, and a run under a grant commits what that re-delivery wrote under the prove message `siegard <slug>: prove <task>` — `tests/test_skill_contract.py` proves
    each. `bin/deliver.py --red-guard` accepts a source change and a held test left as held,
    refuses a declared test changed, added or deleted since the hold — another task's or the
    test author's own — and restores each to its held or `HEAD` state —
    `tests/test_red_guard.py` proves each.
19. For R33: `bin/run.py --reuse` executes nothing and prints the standing run's record where a
    passed run of the same steps in the same directory saw the tree as it stands outside the
    framework's records, and runs where a path outside them changed, the steps or the directory
    differ, or the earlier run did not pass; `/review-change` captures with `--reuse` and names
    the run the record says — `tests/test_run.py` and `tests/test_skill_contract.py` prove each.
20. For R34: `bin/trace.py --check --reconcile-set` keeps in the set a file of a moved node that
    only an undelivered task carrying `stands` implements, and leaves to a delivery one an
    undelivered task writing source implements — `tests/test_trace.py` proves each.
21. For R35: `/plan-work` runs the review phase through `bin/run.py --reuse` before it spawns the
    decomposer and hands it a red run's name and excerpt, and the decomposer's text turns a test
    red in the tree green in one task every other task depends on — `tests/test_skill_contract.py`
    proves each.
22. For R36: `bin/trace.py --save-returns <target-root> <workspace> <transcripts-dir> --wait
    <wave>` exits 0 and prints `0 pending` for a wave whose returns have all arrived, exits 1 and
    names what is pending for a wave still open once `--within` seconds have passed, saves a
    return that arrives while it waits, refuses a wave number the staging did not cut and
    `--wait` or `--within` beside any mode but `--save-returns` — `tests/test_stage_fold.py`
    proves each; `/review-change` and `/reconcile` wait for a wave in that one command, end no
    turn before it returns and name no sleep of their own — `tests/test_skill_contract.py` proves
    each.
23. For R37: `bin/trace.py --owed <target-root>` prints, per class of node the trace binds, the nodes decided by a
    certification that still stands, the nodes decided by a reading with a testable remainder a refused certification named, and the
    nodes decided by a reading alone, prints no percentage, prints nothing over a trace that binds nothing, and exits as it did without the
    block — `tests/test_reconcile.py` proves each. Read on 2026-12-09 over the trace of three consumer repositories, the trace
    recorded `decided_by: test` on 38 of 122 bindings (`bff`), 92 of 356 (`productorder`) and 205 of 596 (`salese2e`), a figure
    no form printed per class until this one.

## Readings

- 2026-10-07 — not yet read: the measurement has no measurer in the distribution — the grounding
  figures were produced by throwaway scripts outside this repository — so it waits on a telemetry
  section over proof and review records (tests per criterion as a histogram, coverage states per
  review, bindings decided by a test) and on consumer deliveries made after it ships. Verdict
  pending.
- 2026-11-01 — the measurer ships: telemetry's `proofs` (`siegard-telemetry/19`) counts, over the
  reviews whose last commit falls in its window, the criteria by state and by how many tests each
  names, names the review naming the most, and counts the bindings a test decides. The reading
  above now waits only on consumer deliveries made after it ships.
- 2026-10-31 — the delegation returns of a delivery and of its plan, read for characters no
  consumer reads, by the method SPEC-005 R12 was cut by; nothing was cut. Returns: the last
  assistant text of every subagent transcript under the five `sales*` consumers' Claude Code
  project directories (2026-10-10..31): `execution-contract-binder` 3,193 runs, 16.3M characters;
  `test-author` 1,072 runs, 13.1M; `task-implementer` 1,050 runs, 11.6M. Shares are of each
  parsed return's top-level fields, each serialized alone by one `yaml.safe_dump`, summed.
  Binder: `notes` 93.8% (`note` 66.6%, `passes` 14.5%, `belongs` 6.0%, `fact` 2.5%), `implements`
  6.2%; by class, underdetermined 39.3%, remainder 21.1%, advisory 20.8%, unstated 7.9%,
  blocking 2.8%, compound 0.9%. Test author: `tests` 56.6% (`proves` 21.0%, `fails_when` 15.5%,
  `name` 11.6%), `untested` 24.6%, `not_applicable` 10.8%. Implementer: `criteria` 32.5% (`how`
  18.5%), `nodes` 21.6% (`how` 13.8%), `inferences` 15.9%, `files` 14.6% (`effect` 12.0%),
  `deferred` 7.0%, `preserved` 4.8%. Readers, from code: `deliver.py --write-implementation` and
  `--write-proof` write the return whole as the record's frontmatter (`front.update(returned)`),
  dropping only empty lists — so the records under four consumers' delivery roots (725
  implementation records, 7.65M characters; 719 proofs, 8.57M) carry the same shares to within a
  point; `plan-work` transcribes `implements` into the task and every note but `compound` into its
  `## Notes` under its class's opening, with `passes` and `belongs` beside it (772 task files hold
  3.15M characters of notes: UNDERDETERMINED 44.0%, ADVISORY 22.1%, REMAINDER 20.4%), hands
  `compound`'s `criterion` and `conditions` to the decomposer and `unstated`'s `fact` to the
  decider. Scripts read, of the records: `criteria[].criterion` and `met`, `nodes[].node` and
  `encoded_at`, `files[].path`, `tests[].file` and `demonstrates`, `divergences`' `cites`,
  `file` and `from`, `installed`, `stands`, `title`, `summary`; of the task notes, the BLOCKING and
  UNDERDETERMINED openings. What no script reads — the `how`s, `effect`s, `inferences`,
  `deferred`, `preserved`, `proves`, `fails_when`, `not_applicable`, `untested`, `contested`, the
  REMAINDER and ADVISORY notes — sits in a persisted record a later step is handed whole: the test
  author reads the implementation record (R4 names its inferences), the task implementer and
  test author read the task file's `## Notes`, `/review-change` situates on the records'
  inferences, departures, `untested` and `contested`, `/implement-task`'s report lists each, and
  `git diff` over every one is the person's review. A field situated on is not a field relayed: on 2026-11-12 the
  `contested` entries met this paragraph's own reopening criterion, and R29 is their relay. R12's cut was of entries quoted into no
  record; by that criterion the share here is 0%, and a cut would be a cut from the records. What
  reopens this: a field a record carries that no step is handed and no person reads in a review.
  The measured lever is elsewhere: over the four consumers whose work roots were read, the binder
  ran 1,856 times for 772 task files on disk, a ratio this reading did not break down by cause.
