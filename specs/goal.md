---
id: "SPEC-008"
title: The orchestration log and the completion state
status: proposed
contract_version: spec/1
---

# The orchestration log and the completion state

## Scope

This specification fixes what a run writes to its initiative's orchestration log, what its stop
lines are and which class each carries, and the completion state that a grant's continuation and
its closing read from disk and git (SPEC-011). It binds `bin/goal.py`, which computes that state
and holds the log's line forms as a library; `bin/deliver.py --log`, which writes a line; the
plugin's `Stop` hook over a stop continuation does not answer, where it holds the message the
session stopped on to SPEC-006's check; the plugin's `PreToolUse` commit check where it reads a
stop line; the plugin's `UserPromptSubmit` hook; and telemetry's count of the harness's own goal
evaluations and of the stops that check read.

The harness's `/goal` is a condition the person sets, repeated whenever the session tries to stop,
until a model reading the transcript judges it met. This framework neither composes nor arms one
from 6.0.0; telemetry counts what the harness recorded (R7). Before 6.0.0 this specification also
fixed a goal armed through the framework and the skill that composed it; those requirements are
removed, and what decides whether a session goes on is the grant's (SPEC-011 R16).

Grounds: every `/goal` session of three consumers (`newcatalog`, `productcatalog`,
`productorder`) between 2026-10-13 and 2026-10-25, Siegard 5.18.0–5.28.1, read from their
transcripts on 2026-10-25 — 15 sessions. The harness recorded 467 evaluations judging the
condition not met and 10 judging it met; six sessions never ended met. Read session by session,
each park had one of four causes: a decision this framework reserves to a person — a finding's
worth, a plan's closure, a standing BLOCKING note, `--bind --replace`, a skill closed to the
model — which the condition demanded and the session could not take; an environment the run could
not have, such as a container engine or production data; a condition the evaluator could never
read as met — an order of steps, "follow the standards", an item that did not exist; and a
session that stopped while its subagents were still running. The harness refuses a condition longer than
4,000 characters, and the conditions written by hand restated rules the skills already hold.

### Decided elsewhere, deliberately not restated here

- Whether a session goes on at a stop, and the next step it takes — `specs/grant.md` (SPEC-011
  R16, R17).
- What a handoff opens with and recommends — `specs/handoff.md` (SPEC-006).
- What authorizes a commit — this repository's `CLAUDE.md` and the session rules; how the
  person's authorizing words are recorded so a resumed route reads them — `specs/carried-words.md`
  (SPEC-010). What a stopped run may still commit is R18's.
- What a handoff written as free text is held to, and the functions that decide it —
  `specs/handoff.md` (SPEC-006 R8); R15 decides only when the `Stop` hook runs them and what it
  records.

## Definitions

- **Scope** — what a run carries: an initiative's whole plan, one epic of a live plan, or a set
  of tasks of a live plan.
- **Window** — the commits since the later of the grant's arming and the initiative's `run:` line
  (SPEC-011), read over the initiative's roots.
- **Stop line** — the last line of a stopped run's orchestration log: `stop: <class> — <fact>`.
- **State A** — the scope is delivered, proven, reviewed and measured; the substrate alone is delivered and owes no proof.
- **State B** — the run stopped where only a person moves it, and what it did is committed and
  measured.

## Requirements

### What an initiative's completion state is

- **R1** — An initiative's completion state is a script's answer, read from disk and git alone: its first line is `state A`, `state B` or `not yet`, and every check it ran follows with its output verbatim.
- **R2** — State A holds when every task of the scope holds an implementation record and a proof record, or an implementation record of the substrate alone, which owes no proof; no implementation record of the scope records a criterion unmet that R12 does not answer; every task of the scope whose records changed in the window is named by a review record committed after them; each certification the first review committed in the window refused with a testable remainder, over the proof of a task of the scope, is answered by a proof-only re-delivery of one such task committed after that review; the delivery and the plan check against their sources; the specification is sound; a measure is committed after the last record and the last review; the tree holds no change but the paths the grant recorded pending at arming; every commit in the window names a skill, or `siegard`, and the slug, or is a reconciliation that touches only the trace and its own record; and none of those commits is on a remote.
- **R3** — State B holds when the initiative's orchestration log, changed in the window, ends with a stop line whose class is one of `blocking`, `silence`, `rebind`, `producers`, `gave-up`, `infrastructure`, `project-file`, `pending-change`, `specification`, `contradiction`, `stands`, `analyse`, `outside-task`, `already-met`, `unclassified`, and the measure, commit and remote conditions of R2 hold; what the tree still holds is reported as left for the person: what a stopped delivery wrote was committed as work in progress before its stop line (R18), and anything else the tree holds is the person's to read. A commit in the window that touches the project file or a standard it declares is state B on its own: what only the person authors changed under a grant.
- **R11** — A commit in the window that names no skill, nor `siegard`, and the slug, and is no reconciliation R2 admits, is state B on its own: the route never rewrites history, so that commit stands until a person reads it, and a continuation waiting for it to disappear never ends.
- **R12** — A scope that holds every condition of R2 but one — an implementation record of it records a criterion unmet — is state B, each such criterion named beside its task: the record says the source does not satisfy the criterion, and state A would say the scope is delivered. A criterion recorded `met: false` is answered, and no longer one recorded unmet, where a review committed in the window names the criterion's task and gives the criterion `covered` by a test in a file the task's own proof record names: the implementer writes no test, so a criterion that asks for one is recorded before the test exists, and the test the proof names, in a suite the proof's run passed, is the answer. The answer names each criterion so answered beside the test that answers it. A task whose proof record is not yet written names no file, so no test answers its criteria and they stay recorded unmet.
- **R13** — The answer names every criterion that a review committed in the window, naming a task of the scope, left other than covered, beside that review; the list fails no check, because a criterion no suite reaches is a reading for a person, not a state.

### What a stopped run writes

- **R4** — A run a stop ended closes its orchestration log with one stop line: its class names the stop from the list R3 holds, and its fact is the stopping report's own words. Each class is defined in R21, and every stop carries exactly one. A stop no other class names carries `unclassified`, and its fact is the whole of what a person reads. A run that resumes an initiative whose log closes on a stop line appends its lines after it and never removes it: the stop stays the record of the run it ended, and the state is read from the line the resumed run ends on.

  Grounds: the 19 stop lines the sales consumers' orchestration logs held on 2026-10-30, read
  against their own facts. Seven carried `gave-up`, and one of those was a delivery that gave up;
  two were a red whose fix lay in files the task does not write — another task's, or none's — two
  a task whose implementer found every criterion already met by source the task never wrote, and
  two framework defects since corrected. Two more carried `unclassified`, outside the list: a
  build red over a tree the delivery had not changed, and a fix that needed another task's file.
  Under a goal, `gave-up` is a judged choice the door decider may answer by trying the same
  delivery again, which a fix outside the task cannot reward; and a class outside the list left
  the goal without state B, though only a person could move the run.

### What a run carries

- **R5** — A scope restricted to an epic or a set of tasks carries with it every task of the same plan it depends on that holds no record, transitively, and the deliverable set within a scope is a script's answer.
- **R6** — Removed in 6.0.0: the framework composes no goal condition; what a run carries and under
  which authority is the grant's (SPEC-011 R17).

### How an armed goal ended

- **R14** — Removed in 6.0.0: a session goes on, or stops, as the grant's continuation answers
  (SPEC-011 R16), and a goal record written before 6.0.0 is ended at a session's start (SPEC-011 R3).

### What a stop continuation does not answer holds

- **R15** — Where continuation (SPEC-011 R16) does not answer the stop in a project that declares `siegard.json`, the plugin's `Stop` hook reads the event's `last_assistant_message` and the session's turn record, and where `bin/handoff.py`'s own reading says the message hands a decision, or the turn ran a skill whose run ends on a render, appends one line to `siegard/handoff-checks.jsonl` under the repository's git directory — never in the tree the state reads — holding `at`, `session_id`, `characters`, `hands_decision`, `route`, `rendered`, `mode`, `violations` as `handoff.py --check` prints them, `kinds`, `blocked` and `released`. The turn record is what the plugin's `PostToolUse` hook wrote since the session's last allowed stop, from the calls the harness hands it and never from the transcript: the instant of the last `Skill` invocation of a skill whose run ends on `bin/handoff.py --render`, which makes the line's `route`; the line's `rendered` is a record that command keeps under `siegard/handoff/` newer than that instant, a refused render keeping none; an allowed stop clears the record. The mode is the environment variable `SIEGARD_HANDOFF_STOP`, which a project declares in the harness's own settings: `measure` is the default and the reading of every value but `enforce`, and under it the hook never blocks; under `enforce` a stop whose turn ran such a skill and printed no render is blocked once, `{"decision": "block", "reason": …}`, the reason asking for the render and for a recommended door over a stated answer, and the next stop of the same session is allowed whatever its message holds and recorded `released`. The violations of a message's form are recorded and never block. A stop while the session holds background work in flight is not read, a stop continuation answers with a door or a step is continuation's alone, and a stop it allows is read here — and every failure allows the stop and prints nothing.

### What a session starts on

- **R16** — Removed in 6.0.0: the start lines a grant places are SPEC-011's (R3, R7, R14, R16).

### What a run answers without a person

- **R8** — In a run under a grant, a delivery that stopped over a fact no node states is answered by planning's decided-fact route, a task waiting on a re-bind by planning over its slug, and a delivery whose `stands` does not stand — a record carrying it the writer refused, or a planned one `/implement-task` read out of date on a node the task implements before writing — by the reconciliation the refusal names (SPEC-004 R20), each once per task, before the run resumes; a second time over one task is a stop.

  Reading of 2026-11-18, from the `configurator` run of `pendencias-tmforum-do-configurator`:
  three planned `stands` tasks whose files were stamped against an earlier text of the contract
  each implements — moved by the run's own `/analyse` — were read out of date by
  `/implement-task` before any write, as SPEC-004 R26 asks, and never reached the writer; the
  run's door was written for the writer's refusal alone, so it took none and closed on
  `stop: stands`, a class meant for a refusal after the reconciliation. The person ran the
  reconciliation by hand. Replayed with `claude -p` (Sonnet, the run resumed at the task, three
  runs per arm over that state and over a `partymgmt` one): the reconciliation was taken in 1 of
  6 runs under the writer-only wording — the one run that skipped the earlier reading and was
  refused by the writer — and in 5 of 6 under this one; a blind Opus judge scored the route 1.67
  and 4.17 of 5.
- **R9** — Removed in 6.0.0: a findings policy is a grant's clause (SPEC-011 R20).

- **R10** — Removed in 6.0.0: `/analyse` over the recorded ask is the first door a grant's run takes
  where the ask states a fact the specification does not hold (SPEC-011 R17); the two line forms
  of its stop that change nothing are R21's.

### What the classes are

- **R21** — Each stop line carries one class, and each class names one stop:
  - `blocking` — a `BLOCKING, from the specification —` note standing on every task the set has left;
  - `silence` — a silence over a task the decided-fact route already answered in this run;
  - `rebind` — a task waiting on a re-bind a second time in this run;
  - `producers` — a test of this delivery's own proof still red after the test-author's one
    rewrite, or left under `contested`;
  - `gave-up` — a delivery that gave up, a red the task's own files could still answer and its
    producer did not;
  - `infrastructure` — an infrastructure failure the diagnosis read twice;
  - `project-file` — a field `siegard.json` does not declare, or a standard that resolves nowhere;
  - `pending-change` — a pending change the run did not make, anywhere the pathspec of the tree
    check reaches;
  - `specification` — a specification the gate does not pass;
  - `contradiction` — a fact the decided-fact route returns as one the specification contradicts;
  - `stands` — a planned `stands` that does not stand again after its reconciliation, read by
    `/implement-task` or refused by the writer;
  - `analyse` — a stop of `/analyse` taken under a grant, other than one over material that states
    no fact or names nodes and changes none;
  - `outside-task` — a red no change to the task's own files can answer — a build red over a tree
    the delivery left unchanged, or a fix the report places in files no record of the task names,
    another task's or none's; its door is a corrective `/plan-work` over the slug, a grant's door
    once per task under SPEC-011 R8 and otherwise the person's, never the same delivery again; a
    fix that lies only in tests the target declares is not this stop;
  - `already-met` — a task found already met that the record writer refuses again after its
    reconciliation, or whose door `bin/door.py --check` refuses;
  - `unclassified` — a stop no class above names, its fact the stopping report's own words, which
    is the whole of what the person reads.
  A stop of `/analyse` over material that states no fact, or that names nodes and changes none, is
  nothing to specify, and the plan follows; each is printed as one line of its own, `stop: no-fact
  — <what the material would have to state>` or `stop: no-change — <the nodes it names>`.

### What is counted

- **R7** — Telemetry counts the goal evaluations the harness recorded in each session of its window, those judging the condition met and those judging it not met.
- **R17** — Telemetry reads `siegard/handoff-checks.jsonl` beside the transcript-derived form of the handoffs and counts, over the lines inside its window, the stops checked, those violating, each violation kind, those blocked and those released, and names the longest message checked by session and instant; a log that does not exist is reported unavailable with its path, never as a count of zero, and a line that does not parse is counted apart.

- **R18** — A run whose orchestration log closes on a stop line commits nothing after it but the measure: the telemetry root, the log that carries the stop line, and the captured runs of the initiative that ended `passed`. A captured run that ended other than `passed`, that git does not hold, that no record under the initiative's delivery root names and that no later attempt under the same run name passed, is refused to a commit that reaches that delivery root: a red attempt a record names, or a later attempt answers, is the delivery's own evidence, and one neither answers is a red nothing answered. A delivery that stops commits what its own invocation wrote before its stop line is written, once, as work in progress: pathspec-scoped to those files, under `<skill> <slug>: wip <task>`, its message naming every run among them that ended red, so the next route opens on a clean tree and nothing the stop left is lost; `bin/door.py --check commit --wip` accepts such a red as the stopped delivery's own evidence and lists it. The stop line a commit is held to is the one it adds to the log: a stop line already committed binds the run that wrote it, and the commit of a later invocation of the initiative is not refused for it. Whether a commit breaks either is `bin/door.py --check commit`'s answer, read from the log and the runs as they stand on disk before the commit is made, over the paths the commit names; a commit that names none is read as one of the delivery. Whether the person's words authorize the commit is no file's answer, and the check lists it as not decided.

  Grounds, as the maintainer relayed them on 2026-10-31 and not yet read from a transcript here:
  a session committed a delivery whose orchestration log said the suite was red and that nothing
  of the delivery was committed. The log's stop line was already the record that the run ended;
  nothing read it before the commit.

  Reading of 2026-11-16, from the sales consumers' commits of the preceding 48 hours (213 that touched a delivery root, each rebuilt as its parent tree plus its pending changes and put through the check): a log read by its last line refused 18 commits for a stop line, 1 of them the commit that recorded the stop (R19), 3 of a resumed `/deliver-scope` run that appends its first line after its first commit, 11 of `/implement-task` and `/review-change` run directly after a stop, which write no log line, and 3 corrections the person asked for. A red run no record names refused 2 ordinary deliveries whose red build was followed by a green one; of the 10 red builds in the window, every one had a later green attempt and 5 were named by no record. Reversal: a run that commits after its own committed stop line without a line of its own, or a red whose later green attempt hid a cause nobody wrote down.

- **R19** — A `git commit` a session runs in a project that declares `siegard.json` is refused by the plugin's `PreToolUse` hook where it adds a stop line to an initiative's orchestration log and carries a path other than an orchestration log, a path under the telemetry root or a captured run of that initiative whose record ended `passed`: the commit that records a stop is the measure alone, and the delivery's files, a red run no record names among them, are never carried by it: R18's work-in-progress commit carried them before the stop line. A run that passed is the evidence the delivery captured and no delivery file, so it rides with the measure and leaves no pending change for the next arming to refuse. A commit that adds no stop line is not read by this requirement.

  Grounds, as read on 2026-11-16 from the inventory session that stopped `token-do-catalogo`: the commit carrying the stop line also carried the red run `...-suite-2`, and R18's check, which the session was told to run before committing, was not run. Replayed over the 213 commits of six consumer repositories that touched a delivery root in the preceding 48 hours, the refusal reads the stop line itself, so it refuses that commit and no other; the wider reading of R18, a log closing on a stop line at the time of any later commit, refused 20 commits more, of which the doors a stop hands (`/implement-task` re-delivery, `/review-change`) and the person's own corrections after a stop were most.

  Reading of 2026-11-16, from the `salese2e` session that stopped `inventory-real-nas-jornadas`: the stop left the setup run, which `passed`, uncommitted under the delivery root; `goal.py --arm` refuses a change pending under that root, so the person's own word to commit was the only way to arm again, 48 minutes later. R18 admits a run that passed to every other commit, so the refusal of R19 over it protected no red. Replayed over R19's tests with a passed run beside the stop, the commit goes ahead; a red run, an unreadable record and a delivery file beside the stop are still refused. Reversal: a run that passed and hid a cause nobody wrote down, committed with a stop.

- **R20** — Where a person's message in a project that declares `siegard.json` asks what comes next, the plugin's `UserPromptSubmit` hook places one line of context beside it: the answer is given by `/siegard-status`, and the person is handed what `bin/handoff.py --render` prints. A message asks what comes next where a clause of it that is a question carries one of the fixed phrases the hook holds as data, in each language the handoff record admits; a message that opens with a slash command or a word of going ahead hands the step and gains nothing, as does any other message. The hook never blocks a message, and every failure — a project it cannot resolve, a record it cannot read — prints nothing.

## Validation required before acceptance

1. Tests hold the completion state `goal.checks` computes to R2, R3, R11, R12 and R13 over fixture
   repositories: one answering each state, one per condition of R2 failing alone, a foreign commit
   answering state B, a commit `siegard <slug>: <step>` on the route, a commit outside the
   initiative's roots outside the window, a criterion recorded unmet answering state B with the
   criterion named, a criterion recorded
   unmet that a review gives `covered` by a test in a file the task's own proof names answering state A
   with the test named, one a review gives `covered` by a test in no file the proof names staying
   state B, a criterion a review left uncovered named under state A, a commit naming the skill and the slug with
   nothing after them and a reconciliation naming its slug alone both on the route, a
   reconciliation touching another reconciliation's record off it, and a run resumed after a
   stop line answering from the line it ends on — `tests/test_goal.py`.
2. A test holds R21's classes to the classes `goal.STOP_CLASSES` holds and `bin/deliver.py --log`
   prints, one class per stop, and the two `/analyse` line forms to `skills/analyse/SKILL.md`.
3. A test holds `deliver.py --outstanding --scope` to R5: an epic, a task set, a dependency
   outside the scope, and an id the plan does not hold.
4. Telemetry counts the harness's goal evaluations per session (R7) over a fixture transcript.
5. Tests hold the `Stop` hook to R15 by running it as the harness does: with no grant bound to the
   session, a message handing a decision and violating appends one line and allows the stop under
   `measure` and under `enforce` alike; one that hands no decision in a turn that ran no
   rendering skill appends nothing; a turn that ran one appends its line whatever the message
   holds, `route` true and `rendered` as the turn record says; under `enforce` such a turn with
   no render is blocked with a reason asking for the render, and the next stop of the same
   session is allowed and recorded `released`, while one that rendered is allowed; an allowed
   stop clears the turn record and a blocked one keeps it; the `PostToolUse` hook records the
   instant of a `Skill` call to a skill whose run ends on a render and of no other, and a turn
   reads `rendered` where a kept record is newer than that instant and not otherwise; a stop with
   background work in flight appends nothing; a stop continuation answers with a door appends
   nothing, and one it allows is read here; a log that cannot be written allows the stop with
   nothing printed — `tests/test_hooks.py`, `tests/test_continuation.py`.
6. A test holds telemetry to R17 over a fixture log: lines inside and outside the window, a line
   that does not parse, every violation kind, a block and its release, and a project with no log
   reported unavailable.
7. Tests hold `door.py --check commit` to R18 over the fixture repositories: a log closing on a
   stop line refusing a commit naming no path and one naming the delivery, and accepting one
   naming only the telemetry root and the log; a red run uncommitted and named by no record
   refused; the same run named by a record, or committed, accepted; a commit naming no path
   under the delivery root reading no run; a red run under `--wip` accepted and listed; and the
   authorization listed as not decided.
8. Tests hold a run under a grant to R8: the re-bind, the decided-fact route and the
   reconciliation a `stands` refusal names, by `/implement-task` before writing or by the record
   writer, each answered by `deliver.py --next` once per task, a second time over one task a stop
   — `tests/test_deliver_next.py`.
9. Tests hold the completion state to R2's proof clause: a certification the first review left
   with a testable remainder over the proof of a task of the scope is `not yet` under `prove`
   until a `siegard <slug>: prove <task>` commit of one such task follows the review — the task
   named by its id, or by its bare name where one task of the scope alone carries it, a bare
   name none carries answering nothing — and a remainder over a proof no task of the scope holds
   owes nothing — `tests/test_goal.py`.
10. Tests hold the commit hook to R19 over fixture repositories: a commit adding a stop line and
   carrying a run directory refused, and the same with a commit of all that is tracked; a commit
   of the log alone, of the log and the measure, and of a log whose added line names no stop
   class going ahead; a commit after the stop adding no stop line going ahead; a staged file the
   commit's pathspec leaves out not counted; and a project without `siegard.json`, or a log that
   cannot be read, going ahead.
11. Tests hold the `UserPromptSubmit` hook to R20 by running it as the harness does: a message
   carrying a phrase of each language in a question in a project declaring `siegard.json` gains
   exactly one line of `additionalContext` naming `/siegard-status` and `--render`; a message
   carrying none, one carrying a phrase outside a question, one opening with a word of going
   ahead or a slash command, a project without `siegard.json`, and a record that is not JSON
   print nothing and exit 0; the phrases hold every language the handoff record admits.

## Readings

- 2026-11-25 (cycle 4 of the improvement goal) — grounds for R20. Replayed under 5.145.0 with the
  session rules whole and `SIEGARD_HANDOFF_STOP=enforce`, turns of no skill in which the person
  asked what comes next ("E agora?", "E qual caminho?", "Acho q mudar é melhor. Qual a
  recomendação?", from configurator, inventory and productorder, 2026-11-20..23): 0 of 9 runs
  rendered, each answering in free text, two recommending a route door the armed grant could have
  judged; the session rules already said a next-step answer runs `/siegard-status`. On 2026-11-24
  24 of 49 consumer stops were such turns. Extending R15's block to turns of no skill was weighed
  and refused: R15's reversal is the person's reading, and the reading of 2026-11-23 found most of
  its false positives in exactly those turns. SPEC-011's reading of the same day reopens a
  `UserPromptSubmit` hook on a measured miss rate; this is one. Measured by
  `temp/goal-melhoria/20261124-2334/c4/` (`tools/replay_stops.py --cut ask`). Reversal: stops in
  free text after a next-step question in the week after the release in the proportion before
  (24 of 49), or turns the person redirects after the line was placed on a message that asked
  no status, counted from the transcripts. Under a grant covering the initiative the status's
  recommended step is answered by the grant (SPEC-006 R11), so a question of what comes next may
  be followed by the step taken; a person reading a step so taken as unwanted counts toward the
  reversal too.

- 2026-11-24 — grounds for R14's answer line in a `not yet`'s reason. The session rules told a
  session how to answer a `not yet`, but they had grown past the 10,000 characters Claude Code
  places whole from a hook, and since 2026-10-31 that line reached no session. The block reason is
  read at the one moment the rule binds, by the one session it binds, so it carries the line and
  the session rules keep only that arming and disarming are the person's. Reversal: a session that
  answers a `not yet` with another stop or with work the route does not name while the reason
  carried the line.
- 2026-11-23 — grounds for R18's work-in-progress commit, the maintainer's bound changed to state
  it the same day. Read from a week of the sales consumers' transcripts (2026-11-16 to
  2026-11-23): about 11 times, in five projects, a stopped delivery left what it wrote in the
  tree, every next route refused the pending change, and about 20 stops asked the person to keep
  or discard it. The person's answers were "pode comitar", "1", "segue o sugerido", "pode mover o
  run" and "pode fazer o deliver scope" — never a discard by choice. One delivery's code was
  discarded with `git restore` and `git clean` so that a goal could be armed again
  (configurator, 2026-11-23), and one session moved a stopped delivery's files to `/tmp`
  (salese2e, 2026-11-16). The one work-in-progress commit the person chose (`f767b55`,
  productorder, 2026-11-22, carrying an implementation record, three specs and a red suite run)
  was followed by fourteen deliveries of the same run without a refusal. The commit precedes the
  stop line, so R18's after-the-stop clause and R19's measure-alone refusal are unchanged; its
  subject names the skill and the slug, which the state's `commits` check reads as on the route,
  and `wip` in it says the delivery is not delivered, which is what R18 was written to keep
  apart. Reversal: a work-in-progress commit that no later delivery of its task builds on within
  a week, or one a person reverts.

- 2026-11-23 — grounds for validation 13's bare name. `references/prove.md` of `/deliver-scope`
  says to commit `deliver-scope <slug>: prove <task>`, and `goal.py` read only `<epic>/<task>`
  there. inventory's `party-ref-published` committed `prove
  characteristic-received-with-null-value-held-without-a-value` (`9763282`), the task's own name
  as the reference wrote it, and the goal stayed `not yet — failing: prove` over a re-delivery it
  had made; the session asked the person seven times, over 15 hours, whether to add an empty
  commit carrying the epic. A task's name is unique within an epic, not across a plan, so the
  bare name answers only where one task of the scope carries it. Reversal: two tasks of one scope
  sharing a name and a run proving one of them under it, which reads as no answer and names the
  id form in the stop.

- 2026-11-23 — grounds for R15's turn record and for what `enforce` blocks. Read from the
  inventory, productorder and configurator transcripts and their `handoff-checks.jsonl` under
  5.136.0/5.136.1. A week of lines under `measure` held 456 stops checked and 340 violating; 40
  of the 340 — the 10 longest, then 30 drawn with seed 22 — were read by a session the person
  delegated to and the person confirmed it: 6 handed no decision, 19 a vague or buried one, 15 a
  clear one. The 6 are 15%, over the one in ten the earlier reading set, so a block on the
  message's form stays off. Of the 6, 4 answered the person's own question in free conversation,
  where no skill ran and no render applies, and 2 closed a route without a choice (a goal ended
  state A; a review recorded). Which signal of `bin/handoff.py`'s reading fired was counted over
  the 40: a decision word anywhere fired on 38, and no signal of the words separated the two
  route closings from the route stops whose decision was buried. The turn record is what
  separates them without the words: a turn that ran a skill whose run ends on a render owes that
  render, whatever its message holds. Replayed with `tools/replay_stops.py` over 24 stops the
  person answered with a go-ahead or a "what now?" (live grant, one run each): the block asking
  for a render or a rewrite rendered 4 of 24 and the sessions rewrote instead; the block asking
  for the render alone rendered 19 of 24 and its message carried a recommendation in 6, the
  others handed as the person's own; over the 14 of those whose render handed a decision, the
  same block without naming `settles` rendered 14 of 14, carried a recommendation in 9 against
  3, handed 7 as the person's own against 12, and the grant took 2 against 1. Estimator: the
  grant's lines in each run's stream, the intercept log and the clone's check log; $0.75–$0.95 a
  run. Reversal for the default: a week of lines under `measure`, the far end named first, read
  for those with `route` true and `rendered` false; where a person judges at most one in ten a
  turn that owed no render, the default becomes `enforce`; above it, the set of skills read as a
  route narrows first. This replaces the 2026-10-31 reversal, which read the violating lines.

- 2026-11-15 — grounds for R2's proof clause: `/deliver-scope`'s step 5 «runs once per run», and
  runs skipped it with reasons the step does not state. Read from the sales consumers' git and
  orchestration logs since the step's present form (5.68.0): of the first reviews of a run that
  left a testable remainder over a task of its own, eleven were followed by proof-only
  re-deliveries, one began its re-delivery and stopped, and five did not run the step — productcatalog `remover-tmf679-qualificacao-oferta` ("not
  run" by a `decided:` line, cost given as the reason in the report), inventory
  `product-inventory` (skipped "por custo" until the person answered "1"), `salese2e`
  `prontidao-em-duas-ondas` (a drift elsewhere), `configurator-no-e2e-etapas` (tests "no task of
  this run owns") and `troca-origem-tmf679-productorder` (a stop line). Two of those ended their
  goal in state A, which the state could not see. Replayed over every goal ended in state A, the
  clause fails exactly those two. A certification names under `read_at` the proof files it read,
  and the step's run in `salese2e` `perfis-de-acesso-do-bff` answered five certifications with two
  re-deliveries, one task per certification, so one re-delivery among the tasks a certification
  read closes it. A run without a goal is not read by the state, and keeps the step's text alone.
  Reversal: a goal held at `not yet` on `prove` whose re-delivery the step's own text would not
  owe.

- 2026-11-15 — grounds for leaving the telemetry root out of what a condition declares untouched,
  read from `goals-ended.jsonl` and git of five sales consumers (Siegard 5.89.0 to 5.106.0). The
  condition declared untouched every pending path, so the asks `ask.py --record` writes and a
  grant's words — which `ask.py`, `/siegard-grant` and R18 each say the measure commits with the
  telemetry root — were also "never edit, commit or discard". Of the 29 pairs of a goal and a
  telemetry file it declared untouched, four measures committed six against the condition
  (configurator `cb3097c`, `7fc90b4`; partymgmt `a61f6c8`, which the session reported as its own
  mistake; productorder `0df5ef7`), the person committed five such files by hand afterwards
  (configurator `b2049d8`, productorder `f51b502`), and nine stay untracked on this date
  (configurator 3, `salese2e` 5, productcatalog 1), each declared untouched again by the next goal. `state` saw none of it: a path committed leaves no pending change for `tree` to
  read. Leaving the measure only its own report instead was weighed and set aside: it contradicts
  three shipped statements, and the asks would never be committed. Reversal: a file the person
  placed under the telemetry root by hand, committed by a measure against their wish.

- 2026-11-14 — grounds for specifying a prose objective by default, read from
  `goals-ended.jsonl` of every sales consumer (Siegard 5.43.0 to 5.100.0): of 27 goals armed over
  an objective in prose, 19 asked to specify. Of the 8 that did not, 2 ended within about two
  minutes on a contradiction between the objective and the specification — `configurator`
  2026-11-13 19:10 and 23:01 — and were armed again with `--specify` over the same objective; the
  other 6 would now run `/analyse` they did not ask for, which the person accepted when asked.
  Grounds for handing one line where a goal is composed: the line after `/goal` a composing
  report handed was last pasted on 2026-11-01, and every goal armed since went through
  `/siegard-goal --arm`. Reversal: a goal stopped by an `/analyse` that wrote a fact the person
  then reverts, more often than a contradiction stop, narrows the default back to the flag.

- 2026-11-13 — grounds for R12's second sentence, read from the git history of `configurator`,
  `productorder`, `salese2e`, `partymgmt` and `productcatalog`: 146 distinct criteria were
  recorded `met: false` across their implementation records. The first review naming the task
  after the record gave 54 of them `covered`, and 48 of those by a test in a file the task's own
  proof names; the other 6 were covered by tests of no such file, among them three criteria of the
  form "in a pnpm e2e run … the journey passes", which no suite the proof ran decides. Read by
  their text, 45 of the 48 are criteria about a test or a suite ("a unit test fails when X is
  removed", "the route sweep passes") and 3 are two migration outcomes and one refusal that a test
  of the same task holds; none of them was a source that failed the criterion. In `salese2e`,
  `configurator-no-e2e-etapas` ended state B over 5 such criteria in 3 tasks while its review
  gave all 5 `covered`; the person's re-delivery of the 3 tasks wrote the same records again with
  `met: true`, each `how` citing the test, at the cost of 3 full deliveries. The estimator reads
  each record's front matter at the first commit holding the entry and the review's `coverage` at
  the first review commit after it; the proof is read at the repository's `HEAD`, which may
  postdate the review. A review and a proof quote a parametrized test under different names, so
  the answer matches on the file: matching on the name as well cleared 38 of the 48. Reversal: a
  criterion answered here that a later review, run or person finds the source did not satisfy
  returns R12 to the record alone.

- 2026-11-01 — grounds for R6's arming by invocation, read from every consumer transcript on
  that date: `/siegard-goal` ran 129 times, 109 typed by the person and 20 invoked by the model,
  each of those on a message asking for a goal; in at least two of them the objective the skill
  received was the model's own wording — a scope it drafted from "what is still left", and a
  citation it chose — though the skill takes the objective only as the person's words, verbatim.
  `goal.py --arm` ran once, on "arme o goal pelo framework"; one message, "pode armar o novo
  goal", named no route between the harness and the framework. The word to arm was a reading of
  a message; an argument the person typed into a skill the model cannot invoke is not. The same
  reading found the skill's report filling a decision record where `handoff.py --prepare` had
  prepared a report, which holds no line to paste: the two lines follow the rendered handoff
  instead, inside fences, which `--check` reads as no prose. Reversal: a person asking a session
  to compose a goal and the session handing back the invocation to paste, measured as friction
  the person names, reopens model invocation for composing alone, with `--arm` still the
  person's argument.
- 2026-11-14 — grounds for reading the stop on which a goal ends, under R15: the one goal of
  the 12 hours to 2026-11-14T10:41Z that ended in `state A`, in `configurator` (Siegard 5.100.0),
  closed on a 3,670-character message the session wrote in English to a person writing in
  Portuguese, without `bin/handoff.py`, saying so itself. Run over it afterwards, `handoff.py
  --check` names three violations — a term of the closed list in the opening, the length, and the
  first decision word at character 2,484 — and none was recorded, because R15 left every stop R14
  answered to R14, the one that ends the goal among them. That stop answers nothing R14 still
  needs: the goal is over and control returns to the person on it.

- 2026-10-31 — grounds for R15–R17, read before any of them had run in a consumer. SPEC-006's
  baseline of the same date read 251 handoffs over four consumers: 62% over 1500 characters, 33%
  carrying a framework term in their first 450, 42% with no word of recommendation or decision;
  R8 moves the opening into a rendered record, and telemetry measures it only after the fact,
  from transcripts, when a person runs it. The `Stop` hook reads the message as it is handed, so
  the count accrues at every stop rather than at every telemetry run. Measured live the same day
  with `claude -p --plugin-dir dist/.claude`, CLI 2.1.316: the harness honoured a plugin `Stop`
  hook's `{"decision": "block", "reason": …}` — the session received the reason as hook feedback
  and resumed work — and a stop allowed with a `systemMessage` reached the session as an
  informational event; `last_assistant_message` on `Stop` is the harness's published hooks
  reference as read on this date, and `background_tasks` was not exercised. The mode is an
  environment variable rather than a key of `siegard.json` because `schemas/project.json` admits
  no property it does not list and the project file holds what entry points resolve — roots, the
  standard, the tests — while the mode is a harness setting the harness's own `env` already
  declares per project. The check is `goal_stop.py`'s path where no goal is armed rather than a
  second `Stop` hook, because the harness runs a stop's hooks in parallel: a second hook reading
  whether a goal is armed could read it in the instant the first ends it, and block the stop the
  armed goal just released. R16 reads only the armed goal: no delivery record — implementation,
  proof or review — carries the plugin version it was written under, and the armed goal's
  `version` is the one persisted record of the version an initiative runs under. Reversal for
  the default (superseded by the 2026-11-23 reading, which reads the turn record instead): a
  week of `siegard/handoff-checks.jsonl` under `measure` across the consumers,
  read with R17's counts, where the share of checked stops violating has not fallen and a person
  reading the violating lines — the far end named first — judges at most one in ten a false
  positive, switches the default to `enforce`; a false-positive share above that narrows what
  `--check` decides before anything is enforced. The figure is this reading's, for a person to
  apply, and no script applies it. Reversal for R16: a version line at a start whose next stop
  answered other than state B is a defect in the line, and it is withdrawn until the state and
  the line read the version the same way.

- 2026-10-31 — grounds for R14, and R6's amendment, read from the transcripts of four consumer
  projects over the four days before it: the harness's `/goal` evaluator judged a stop
  not met 119 times, 95 of them after `goal.py --state` had already printed `state B` in the same
  session — a terminal state R3 defines — and every one of those 95 was answered by another stop
  and no work. Eight goals were paused by the harness after nine consecutive blocks and needed the
  person to send a message to go on. Validation item 4 already named this a defect in what the
  condition says; no wording of the condition removed it, because the evaluator is a reading and
  R1 makes the answer a script's. R14 takes the reading out for a goal armed through the
  framework: the stop is answered by `--state`'s own computation, and a loop the harness would cut
  at nine is ended at four and said. The record lives in the git directory because the measure
  commits the telemetry root whole and the `tree` check reads everything else. The harness
  `/goal` path stays the person's alternative. Read without a live run: the hook's protocol —
  `decision: "block"` with `reason`, `systemMessage`, `session_id`, `cwd`, `background_tasks` on
  `Stop`, and a cap of eight consecutive continuations reset by a tool call — is the harness's
  published hooks reference as read on this date, not yet observed from a consumer session.
  Reversal: the hook releasing a stop at `state B` while a run could have delivered without a
  person — a state B whose stop class R8 or R9 answers by itself under the armed condition — is a
  release that ended a goal early, and the hook gains the route that answers that class before it
  ends; a paused end the person resumes by re-arming, with the run then reaching `state A` without
  a change the person made, narrows the pause bound.

- 2026-10-31 — read from `salese2e`'s transcript and repository under Siegard 5.40.0, over the
  goal `prova-recusas-registro-pedidos` (armed 15:14Z, `--since 65a7394`). R11 as `goal.py` read
  it: the goal ended state B on `commits` alone, over `d041459 reconcile
  adocao-precedencia-endereco-pedidos`, which touches `siegard-trace.json` and its own record and
  nothing else — a reconciliation R2 admits, under the message form the consumer rules state,
  "naming the skill and the slug". The script demanded a colon after the slug, which no artifact
  states; 4 of the 36 reconciliation commits in the sales consumers carry none. Run over the
  commit the goal ended on, the corrected script answers `commits: pass`, and the goal would
  have ended state A at its first review. The script now reads "its own record" as R2 writes it:
  the record under the slug the message names. Of those 36 commits, none touches another
  reconciliation's record. Grounds for R4's last sentence: each of this initiative's 4 resumes
  removed the stop line that ended the run before it, with `sed -i '/^stop:/d'`, and 7 stop lines
  were removed outright across `salese2e`, `productorder` and `productcatalog` — the 19 stop
  lines R4's grounds read were a count after those removals. The orchestrating skill's file said
  nothing is appended after the stop line and said nothing of a resume; the state was read from
  the last line, so appending after it already sufficed. Reversal: a stop line removed under the
  version that states this is a removal no prose prevents, and the state script gains the check
  that reports it.

- 2026-10-28 — grounds for R11–R13, read from `salese2e`'s transcript and repository under
  Siegard 5.35.1. R11: the person committed `aa7b89c` from another session inside the first
  goal's window; `commits` failed for good, neither state could be reached, the harness judged
  the condition not met 12 times in 67 seconds and paused the goal after 9 consecutive blocks, and
  the person cleared it by hand. R12: the walking-skeleton delivery held 7 criteria recorded unmet
  in two implementation records — six of `fictitious-module-entry`, each needing a repository no
  task writes — and R2 as it then stood would have answered state A over them. R13: the second goal
  ended state A over a review leaving one criterion partial, and the walking-skeleton review left
  59 criteria uncovered or partial, the exit criterion of the phase among them, with no line of the
  state's answer saying so. Reversal for R12: a run that ends state B on criteria recorded unmet
  which a later delivery of the same task meets without a person is a route the goal should take
  itself, and narrows R12 to what that route cannot answer.

- 2026-10-26 — grounds for R10, read before it had run: `/analyse`-origin decisions were revised
  31 of 162 times (19%, eternal, read 2026-10-07), and the person's review before a
  specification commit took a median 1.7 minutes over 108 consumer transcripts (2026-10-06) — the
  gate R10 removes was mostly nominal. Its reversal: decisions landed by a goal's `analyse`
  commit revised at a higher rate than `/analyse`'s outside a goal narrow the goal back to a
  closed specification.

- 2026-10-25 — not yet read: no goal has been composed under this specification.

- 2026-11-28 — 6.0.0: this specification keeps the orchestration log, its classes and the
  completion state, and loses the goal armed through the framework (R6, R9, R10, R14, R16
  removed). The grant is the one authority a session goes on under (SPEC-011, 2026-11-28 reading;
  `CLAUDE.md` at 4594375). The classes move from `/deliver-scope`'s stop list, which leaves the
  framework, into R21 word for word, `analyse` read under a grant and `outside-task` naming the
  grant's door; R10's two `/analyse` line forms move with them. The completion state's window is
  the initiative's (later of the grant's arming and its `run:` line), because a grant spans
  initiatives and days, and the commit prefix `siegard <slug>:` is on the route, because the steps
  between route skills are no skill's. The version clause of R2 and R3 leaves with R3 of
  SPEC-011, under which a version change ends no grant. Reversal: a continuation that reads state
  B over a commit the run itself made, or state A over a scope a person reads as undelivered.
