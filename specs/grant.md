---
id: "SPEC-011"
title: The grant
status: proposed
contract_version: spec/1
---

# The grant

## Scope

This specification fixes what the person's recorded grant lets a session do without asking, who
can record it, what ends it, the gates a script holds each act to, and how a session of the project
goes on from one stop to the next. A grant holds for a project until the person clears it, over
every live initiative or over the one it names, and for every session of the project. It binds
`bin/grant.py`, the one script that records, reads and ends a grant and answers every act it is
asked about, `/siegard-grant`, the one skill that arms it, `bin/deliver.py --next` and `--log`,
which answer and write a run's next step, the plugin's `Stop` hook where it continues a session,
the plugin's `UserPromptSubmit` and `PostToolUse` hooks where they keep a session's state, the
plugin's `PreToolUse` commit
check where it reads an orchestration log's `decided:` lines, the plugin's `SessionStart` hook
where it places the commit gate, the session rules' line that keeps arming the person's, and
`bin/handoff.py --render` where it keeps the record it rendered.

A grant is the person's own words, decided in advance, for the stops the framework would
otherwise hand back. With a grant armed it is the one authority a session goes on under: it arms
the taking of a derived or a judged door, and its budget, the choice of route, a run's commits and
the closing of a plan. Without one, every next step is the person's. It widens no bound of
SPEC-006 R3 or of the session rules: a choice the person reserves stays theirs under any grant, and
a grant that names an act the gates refuse takes nothing.

Grounds: five sales consumers, 2026-10-30..2026-11-13 (Siegard 5.19.0–5.96.0). In 4 days, 104 of
381 human messages (27%) only unblocked the framework — `Sim`, `a`, `1`, `pode comitar`,
`autorizo` — 139 replies were answers to a stop, and the person ran a scheduled prompt, "advance
with the next recommended action", 158 times in two projects, of which 46 advanced anything.
Over those 139 stops and 252 more read from the ten days before, a policy of the five kinds
below was held to what the person then said: it agreed with the person on 94.7% of the 113 stops
it decided and on 97.4% of 38 in a half of the older data never used to shape it; it covered 40%
of all stops and 46% of the stops the person answered with a decision, because 24% were answered
with a question or a new request. An independent audit of the acts it would take found 21 of 156
crossing a bound, 9 of them one kind of commit the policy dropped, and the other 12 each one a
bound a script on disk decides.

### Decided elsewhere, deliberately not restated here

- What a door is, which doors a handoff hands, and what recommends one: `specs/handoff.md`
  (SPEC-006). A choice the person reserves — a contradiction between scope and specification,
  two readings of one piece of evidence, a finding's worth — is SPEC-006 R3's.
- What the person's words authorize and how they are kept: `specs/carried-words.md` (SPEC-010).
- The orchestration log, its stop lines and the completion state: `specs/goal.md` (SPEC-008).
- Whether a door's own entry point refuses its inputs: `bin/door.py --check` (SPEC-006 R9).

## Definitions

- **Grant** — the record `bin/grant.py --arm` writes inside the repository's git directory: the
  clauses, the initiative's slug where the person names one, the person's words under a digest,
  its mark, the plugin's version, `HEAD` at arming and the paths pending at arming. It is written
  once, at arming, and nothing writes it after.
- **Session state** — what continuation keeps for one session of the project beside the grant,
  under the repository's git directory: whether the session's turn is the person's, the answer it
  last continued and how many times running, its pause, and the reach R18 reads.
- **Words** — the person's invocation of `/siegard-grant` as typed: its flags and their values,
  and any sentence the person adds after them.
- **Mark** — what one grant is told apart by: the digest of its words' digest and the instant it
  was armed, so that two grants armed with the same invocation never share one.
- **Clause** — one of `doors`, `commits`, `close`, `correct` and `criterion`, each naming what the
  grant lets the session do or how it decides.
- **Taking** — doing the act without asking the person: invoking a door, making a commit, closing
  a plan.
- **Continuation** — the plugin's `Stop` hook answering a stop of a session of the project from the
  grant.
- **Run** — the span of an initiative's orchestration log opened by a `run:` line `bin/deliver.py
  --log` writes at the first door a session takes over it, and closed by its measure.

## Requirements

### Who arms it

- **R1** — A grant is armed only by the person's own invocation of `/siegard-grant`, a skill closed
  to the model, whose arguments are the person's words. `bin/grant.py --arm` records the words — the
  invocation as typed, with no sentence needed beside its flags — verbatim under their digest,
  and, where the project holds an armed grant that still stands, ends it and arms the new one (R3);
  it refuses to arm where the invocation names nothing, where a slug the person names is no live initiative, or where no clause is named, or where the session runs in another project than the root it names (a session with no id is never refused).
  No other component runs it. The person ends it with `/siegard-grant --clear`, which runs
  `bin/grant.py --disarm`, and the project then behaves as it did before the grant: every door is
  the person's again; where none is armed it says so and refuses nothing.

- **R2** — A grant holds at least one clause: `doors`, a list from `analyse`, `plan-work`,
  `implement-task`, `review-change` and `reconcile`, which is all five where the person names none,
  with a budget of judged doors for each initiative it covers, a whole number, which is zero where
  the person names none; `commits`, which authorizes a session's commit that R7 accepts; `close`,
  which lets a session close an initiative where R7 holds, the grant's words being the reason it is
  closed under; and `correct`, a findings policy naming the one kind a route corrects,
  `contradicts`, which needs `plan-work`, `implement-task` and `review-change` in `doors`. A grant
  may carry a `criterion`, one sentence of the person's own, holding no line break, recorded
  verbatim under its digest, which the deciders read as data; a criterion alone is no clause. The
  person narrows `doors` by naming them, and `none` leaves it empty for a grant of commits or of a
  closing alone; no other entry point is ever in it. A grant names no initiative unless the person
  gives a slug, and without one it covers every live initiative of the project; continuation
  reaches the project as R18 says. What `--arm` recorded is printed: the initiative or the
  project, the doors, the budget, the clauses, the criterion's digest, the words' digest, the mark
  and the plugin's version. A record of another contract than `grant-armed/3` is no grant.

- **R15** — Removed in 6.0.0: a request's route is a grant's wherever its `doors` holds `analyse`
  or `plan-work` (R14), and no clause of its own arms it.

### What ends it

- **R3** — A grant ends when the person clears it and, where it names an initiative, when that
  initiative holds a `closure.md`. A change of the plugin's version ends no grant: a grant holds
  under every version that reads its record, and its words, budget and mark carry over. An initiative holds its `closure.md` once `HEAD`
  holds it: a closure written and not yet committed is the commit its closing still owes, and
  until that commit lands the initiative is one the grant covers and a grant naming it stands.
  An ended grant is appended, with its reason, to the
  ended log beside it, and takes nothing. An arming over a grant whose record is still in place but
  that has ended so appends it to that log, says that it ended and why, and arms; nothing is
  appended where the arming is refused on another ground. An arming over a grant that still
  stands ends it in that log as `replaced`, says what it held — the initiative or the project, the
  doors, the budget, the clauses and the mark — and arms; the person needs no `--clear` first, and
  a refused arming leaves the standing grant in place. An ended grant takes every session's state
  with it; an arming that replaces a grant keeps them. At a session's start the plugin ends a
  record of another contract — a `grant-armed/1` or `grant-armed/2` grant as `contract`, a goal armed through the
  framework as `major` — in its ended log, and says so in one line naming `/siegard-grant`; no
  hook reads a record `grant.py` refuses as an armed grant.

### What it lets a stop do

- **R4** — `bin/grant.py --decide`, over the record a stop's handoff was rendered from, or the
  record `bin/deliver.py --next` printed for a stop no render answered, answers
  each decision with one of three lines: `stop`, `take` or `judge`. A decision that carries
  `settles` is `stop`: the choice is the person's. A decision over an initiative the grant does not cover is `stop`: under a grant naming one initiative, a record naming another — by `--slug`, by the initiative SPEC-006 R11 reads from the record, or by the `--slug` of a door's invocation or the initiative its check ran over — or naming none is answered `stop`, saying which initiative the grant covers. Of the doors a decision hands, the ones whose
  check answered `refuses` are excluded; where exactly one door remains — the only door a decision hands, with none excluded,
  included — and its entry point is in the grant's `doors` the answer is `take`, the criterion
  `precondition unmet`; where the
  recommended door's check accepted and its entry point is in the grant's `doors` the answer is
  `judge`, with the doors, the budget left and the facts the decider reads, and where no door
  qualifies it is `stop`. A door whose check was not run is never taken. Under the line naming
  the grant, the answer carries one `carry:` line saying what carries out each kind of line, so
  the session reads it where it acts and not from the session rules. A grant never takes `/plan-work` over an initiative that holds no plan outside a routing record. A scope's end whose `/reconcile` this grant already took in the initiative is answered `stop`, so the report's render never takes it again; the `decided:` line of that take says it was taken at the scope's end, and a `/reconcile` taken mid-run does not count.
- **R5** — `judge` is answered by the door decider, reading the grant's `criterion` and no other
  clause of it, and within the budget; the door it names is taken, one `decided:` line carrying the rung it named
  and the grant's mark among its deciding facts. The budget left is the grant's budget less the
  judged `decided:` lines carrying its mark that the stopped initiative's log holds on disk beyond
  what it held when the grant armed, each covered
  initiative counted apart, and a judged choice met with it spent is `stop`. A stop that names no initiative, or an initiative that holds no plan nor closure yet, is the project's: a judged choice there draws on the same budget routes draw on, counted in the delivery root's own `orchestration.md`, and the decider's line is written there. A stop that names an initiative the grant does not cover draws on no budget, and its `stop` says so, never that a budget is spent. «Each door taken is one line of the
  run's orchestration log, `decided: <door> — <criterion> — <deciding fact>`, and a door R3
  reserves is never taken.» (SPEC-006 R7)
- **R6** — The plugin's `PreToolUse` commit check reads an armed grant for a judged `decided:`
  line: a line over a rung of the ladder is taken where a grant names the log's initiative or
  names none, and refused where none is armed.

### Where a run meets it

- **R9** — `bin/handoff.py --render` keeps the record it rendered, as JSON beside the report its `report` names, so that the run that receives a stop can ask the grant over the doors it handed. `bin/grant.py --decide --latest <skill> --after <commit>` answers over the newest record kept for that skill after that commit, and refuses where none was, so that a run never answers over the report of an earlier stop. `--render` asks the grant over the doors of the decision it rendered and prints its answer on standard error — the `grant:` line and one line per decision, and, where a decision's recommended door carries no `entry` (refused first where the decision carries no `invocation`, SPEC-006 R9), or went unchecked because it takes a slug and none was named, or because it is an `/implement-task` naming no task among several, a `note:` saying so — so that the answer reaches the session at the stop and not at the memory of a rule; nothing is printed where no grant is armed, and a grant armed under another version answers the stop as one armed under this version does. A `judge` line over a door whose check ran over an `inferred_slug` says so beside the door. `--decide` answers in every session of the project alike, reading the state of the session whose id the command's environment carries: while the turn the person's own message opened in that session has invoked no door, it answers every decision `stop: the turn the person's message opened invoked no door`, so a report that answers a question hands its recommendation to the person.
- **R10** — Where the project holds an armed grant, the plugin's `Stop` hook answers the stop of
  every session of the project (R16): it reads the newest render the session kept since its last stop, or else
  runs `bin/deliver.py --next` over the initiative R18 names, and asks `bin/grant.py --decide` over
  that record. A `take` or a `judge` is a door the session takes and goes on with, its `decided:`
  line written by the session before the door is invoked; a `stop` leaves the stop. A step that is
  no door is answered as R17 says. The same door over the same task in the same mode is taken once
  in a run (R20), and a derived take counts as taken once its door's entry point was invoked in the run: a `decided:` line whose door was never invoked is a take left uncarried, and the stop it leaves is answered with that take again. A door continuation answered to another session's stop is that session's claim while `grant-checks.jsonl` holds, after the `continued` line naming the same initiative, door and task, no later line of that session but an `in-flight` one: a stop whose answer would take the door is allowed, class `claimed-elsewhere`, its reason naming the session that holds it. The claim ends at that session's invocation of the door, at its next answer or allowed stop, and at the initiative's next `run:` line; it holds back continuation alone, and never a person's own invocation of the door. A `decided:` line a grant took ends `(grant sha256 <digest>)`, and the grant's
  budget counts it. The digest is the grant's mark, and the budget counts only the lines that carry
  its own. Where `--next` answers the scope's end, the hook asks over the skeleton `bin/handoff.py
  --prepare --scope-end` writes, which no stop's report carries, and carries a `take` as at a stop.
  A scope's end checks the closing as `bin/grant.py --close` answers it, read-only; taking it needs
  both `plan-work` among the grant's doors and its `close` clause, and a closing taken is the run's
  last act, after the measure, as a closed initiative is no root the grant covers.
- **R11** — Where the project holds an armed grant holding `close`, a closing asks `bin/grant.py --close` over the initiative, named by `--slug`, before its marker is written, and a first line `refuses` stops it unless the person's own words in the session name that initiative's closing. The ask a closing persists is words copied whole — the grant's, read from the file the grant names, where the closing is taken under it, or else the person's own — and never a summary the session writes.

- **R12** — Where the project holds an armed grant, each `take` and `judge` a command prints — `bin/handoff.py --render` or `bin/grant.py --decide` — is an obligation of the session that ran it, which the plugin's `PostToolUse` hook records under the repository's git directory, never in the tree, from the command's own output and never from the session's transcript; a new answer replaces the obligations an earlier one left. A `take` is carried out by a `Skill` invocation of the door it named, a `judge` by an `Agent` spawn of `siegard:door-decider`. Continuation (R16) answers the stop of every session, and this requirement records only: an obligation left uncarried is answered again by continuation (R10), and no stop is blocked for it apart. Each recording and carrying out is one line of `grant-checks.jsonl` beside the grant, carrying the `mode` it was answered under. `SIEGARD_GRANT_STOP` set to `measure` logs continuation's block without blocking, and a stop the grant blocks is not read by the handoff check. Each `allowed` line carries a `class`, decided by the code that allowed the stop and never read from a model's text: `in-flight`, `person-turn`, `words-met`, `cannot-answer`, `taken-in-run`, `claimed-elsewhere`, `end`, `decision-stop`, or `stop-line`, which carries `stop_class`, the SPEC-008 R21 class its stop line opens with; a line that carries none is counted apart.
- **R13** — A stop that hands a decision with no render printed since the session's last stop is
  answered by continuation (R10) where the project holds an armed grant, and by the handoff check
  (SPEC-008 R15) where none is armed or continuation answers it with no door and no step.

### Where a request meets it

- **R14** — A request that names no route is routed by a record `bin/handoff.py --prepare --route`
  writes — over a slug no initiative holds and the request `ask.py --record` copied whole — whose
  doors are `/analyse` and `/plan-work`, each checked by `door.py --check` as the tree stands and
  never over an initiative the record does not name, nor refused for want of a target it does not
  name (SPEC-006 R9); the record is kept under a report whose name
  no skill's report carries, `<stamp>-route.md`. `--render` asks the grant as it does at a stop
  (R9): a grant whose `doors` holds neither `analyse` nor `plan-work` answers every decision `stop:
  the grant routes no request`; one that holds either answers as R4 does over those two doors
  alone, a recommended route outside them being `stop`, and a judged route draws on a budget
  counted apart: «The routing budget is the
  grant's budget less the judged `decided:` lines carrying its mark that the delivery root's own
  `orchestration.md` holds on disk beyond what it held when the grant armed». A route taken is
  carried out as R12 says, its `decided:` line written in the delivery root's own
  `orchestration.md`, which `grant.py --commit` admits. The
  material `/analyse` reads under a taken route is the recorded request, never the session's
  paraphrase of it. The `carry:` line `grant.py --decide` prints says so where the route is taken. The route a finding deserves and `/adopt-scope` are never a grant's route (R8). A plugin
  `SessionStart` line says, while a grant whose `doors` holds `analyse` or `plan-work` stands, that
  a request naming no route is routed so.

### How a session goes on

- **R16** — A grant holds for every session of the project: continuation answers the stop of
  each, and no session holds the grant apart from another. What continuation tracks for a session
  is that session's state, one file per session under the repository's git directory, keyed by the
  session id the harness hands the hook or sets in the command's environment,
  `CLAUDE_CODE_SESSION_ID`; it is written only by the hooks and commands of that session, and read
  with every field empty where it is missing or unreadable. No hook writes the grant's record. A
  session's turn, its answer count and its pause count only under the grant they were recorded
  under, its mark kept beside them, and its reach under any: arming again keeps every session's
  reach (R18). A message the person types in a session, recorded by the plugin's
  `UserPromptSubmit` hook, opens that session's turn as the person's and ends that session's pause;
  a background task's notice is no message of the person's. `grant.py --read` prints as its first
  line the session it runs in and that session's state — whose turn it is, its pause, its reach —
  so that a reader of its first lines knows where that session stands. A stop is allowed where `--next` answers the
  scope's end with nothing left to take; where the initiative's log ends on a stop line R4 of
  SPEC-008 classes, save an `outside-task` line R8 lets the grant take; where the door is one the
  grant does not hold, a judged door meets its budget spent, or the same door over the same task in
  the same mode was taken in the run and carried out, which opens at the newest `run:` line of the initiative's
  log and not at the grant's arming; where another session holds the door's claim (R10); where the
  turn was opened by the person's own message in that session and no door's entry point was
  invoked in it, allowed and not counted, the invocation that arms the grant being that message in
  the session that armed it; and where the same answer comes a fourth time running in that session
  with nothing a check could see changed, which pauses that session's continuation until the
  person's next message in it. A stop where the project holds no live initiative is answered as R18
  says and never allowed for want of one. A stop while the session holds background work in flight is allowed and
  not counted, one line of `grant-checks.jsonl` carrying the number of tasks in flight, and a failure of the hook allows the stop. Where a route skill invoked under
  continuation stops, continuation's reason names the class R21 of SPEC-008 gives the stop and the
  line `bin/deliver.py --log` writes for it, before the measure. Each answer — a door continued, a
  step handed, a stop allowed with its reason, a pause — is one line of `grant-checks.jsonl` with
  the session, the record's digest, the door, the task and the mode.
- **R17** — `bin/deliver.py --next <project-root> --slug <slug>` answers, from disk and git alone,
  the one step an initiative takes next, as a record `bin/grant.py --decide` reads: the plan, a
  deliverable task's delivery — the first in the plan's id order where several are deliverable and none is stopped by a `wip` commit —
  the review under the name it decides, the proof-only re-delivery a review's testable remainder
  owes once, the reconciliation and the closing at the scope's end, and the measure; or the stop
  line the initiative's log ends on. It writes nothing. A `<skill> <slug>: wip <task>` commit after
  a task's last records is that task's stop: `--next` answers its stop line, never the delivery
  again, once every deliverable task is stopped so, over the whole history: a run that opens after a `wip` commit does not lift it, a later
  delivery of the task does. A step that is no entry point — the `run:` and `stop:` lines, the pathspec commit
  `siegard <slug>: <step>`, the probe and the measure — is printed as its command ready to run, a `--log` command naming the `--target`;
  continuation hands it as its block reason verbatim, whatever `doors` holds, and it draws on no
  budget. The review is named the slug where `review/<slug>.md` and `run/<slug>` under the delivery
  root and `siegard-reconcile/<slug>.md` and `siegard-reconcile/<slug>.returns/` at the target's
  toplevel are all free, else `<slug>-<N>` for the least `N` from 2 that frees all four. In any
  session, a request whose recorded ask names a live initiative, or opens one under R14, is
  begun by `--next` over it, and the door it prints is taken as continuation takes one; where the
  ask states a fact the specification does not hold and `doors` holds `analyse`, the first door is
  `/analyse` over the recorded ask. A grant's run carries the initiative's whole plan, or the
  `epic/` or `task/` reach the recorded ask names as whole tokens (SPEC-008 R5).
- **R18** — A grant that names no initiative continues over the project. Of the live initiatives
  — each holds a `plan.json` and no `closure.md` — it continues over the one whose slug, or an
  `epic/` or `task/` reach of it, appears as a whole token in the newest ask the session
  recorded; else the one the session's newest route skill invocation or kept render named,
  read as a slug of `[a-z0-9]` words joined by hyphens and never the punctuation that ends the
  sentence naming it, while it holds no `closure.md` even where it holds no plan yet, which `--next`
  answers with a `/plan-work` door over the recorded ask, or a stop naming the missing ask; else,
  where the session recorded neither, the reach of the session whose reach was recorded last, read
  as the session's own, so that a session opened after another continues where that one stood;
  else the one live initiative where the project holds exactly one; and where the project holds
  several and none of these names one, the first in slug order. The plugin's `PostToolUse` hook
  keeps, in each session's state, the path `ask.py --record` printed and the initiative the newest
  route skill invocation or render named, each with the instant it was kept; an allowed stop does
  not clear them.
  Where the project holds no live initiative, the stop is not allowed for want of one: the
  continuation blocks it, its reason naming the recorded ask and the command that records the
  words met, `bin/deliver.py --log <project-root> --line "met: <token> — <fact>"`, which writes
  to the delivery root's own `orchestration.md` and takes no `--slug`. The `<token>` is the file
  name of the newest recorded ask without its extension — the ask the session's reach holds — or
  the grant's mark where none was recorded, and the `<fact>` says what the words asked and where it
  stands. A stop is allowed
  where that log holds, on disk, a `met:` line naming the token, and a `met:` line naming another
  token allows nothing. The block is answered as any continuation answer is: the same answer a
  fourth time running with nothing a check could see changed pauses continuation until the
  person's next message. A grant opens no initiative the recorded words do not reach: the route
  that opens one is R14's, over the recorded ask.
- **R19** — `bin/deliver.py --log <project-root> --slug <slug> --line <text>` appends one line to
  the initiative's `orchestration.md` and refuses a line whose form the commit check would refuse,
  and a `stop:` line whose class is not one of the classes SPEC-008 R21 holds; its help and its
  refusal print those classes. It reads the same line forms the commit check reads.
- **R20** — Under a grant holding `correct contradicts`, each conformance finding of kind
  `contradicts` of the run's first review — the first review record committed since the run's
  `run:` line — is answered by one corrective increment over the file it names, delivered and
  reviewed in the same run, once: what a later review finds, that increment's own review among
  them, is reported and never corrected again. `bin/deliver.py --next` hands the increment as the
  `/plan-work` door in mode `corrective`, its `decided:` line naming the file and the mode, and its
  intake the review record and the reconciliation record it names, by path and never as the
  finding's account of the code. A finding is the grant's only where its `correction` offers one way
  and changes no specification and no binding; one that offers two ways, or names the specification
  or a binding, is the person's — the route a finding deserves being one of the choices SPEC-006 R3
  reserves — and is listed, with its reason, in the stop that ends the run. A finding already
  answered, by a `decided:` line over its file in mode `corrective`, is not answered twice. A door's
  once-ness is held per door, task and mode — `deliver`, `proof-only` or `corrective` — so a
  proof-only re-delivery and a findings correction are never the same door taken twice.
  The `/plan-work` an `outside-task` stop hands is the same door in mode `outside-task`, over the
  task the newest `wip` commit of the initiative names, read from disk and never from the session's
  account: `--decide` names it `/plan-work <task> (outside-task)` while the initiative's log ends on that
  stop and no route skill's commit answered it, so the run's first `/plan-work` and this one are
  never the same door taken twice.

### The gates

- **R7** — `bin/grant.py --commit`, over the paths a commit names, answers `accepts` where the
  grant holds `commits` and no path is outside the project, a path of `siegard.json`, a declared
  standard, `CLAUDE.md`, a file that holds credentials (an `.env` example, sample or template file
  holds none, and neither does a secret scanner's own configuration — `.secretlintignore`, `.secretlintrc.json` or `.gitleaksignore`, by exact name — nor the captured output of a step of a run that ended `passed` whose executable is `secretlint` or `gitleaks` and whose command carries no `--exit-code`; the folder part of the path is still held to the credential names), or a `closure.md` while the close clause does not hold. A grant holding `commits` lets a session commit any other path,
  a specification file `HEAD` already holds included; the gate cannot tell a path the session wrote
  from one it found pending, and the session rules' stop on a root holding a change a route skill
  did not make is what keeps that. Under any grant whose `doors` is not empty, it accepts a commit
  whose paths are only the initiative's `orchestration.md`, the telemetry root and captured runs of
  the initiative that ended `passed`. A first line `accepts` is the authorization of that commit;
  a first line `refuses` stops it unless the person's own words in the session name it. Where the grant holds
  `commits`, the gate reaches the session where it commits, not through the session rules:
  `grant.py --arm` prints it as the last line of its summary, and the plugin's `SessionStart` hook
  places the same line in the session's context at every start while that grant is armed. `bin/grant.py --close`, over one initiative the grant covers, answers `accepts` only
  where the grant holds `close` and the completion state (SPEC-008 R1) over the initiative, read from the grant's
  `HEAD`, finds every task delivered, proven and reviewed, no criterion unmet that no covered review
  answers, and a sound specification; the closure's reason is the grant's words, never the
  session's.
- **R8** — Whatever the clauses say, a grant takes no branch and no history rewrite; no
  edit of a file by the session outside a skill; no action in another project's tree and no command
  the project's registry does not declare; nothing a door's own check refuses; no edit of a standard
  or of `siegard.json`; and no choice R3 of SPEC-006 reserves to the person. The routes that edit a
  file directly — the comment and the surface routes — are never a grant's, and neither are the
  route a finding deserves, save under R20, nor `/adopt-scope`: the words each needs are the
  person's. The corrective `/plan-work` an `outside-task` stop hands is a grant's door where the
  stopping report names the file, once per task, its intake the captured red run by path, the files
  the report named and the failing assertion verbatim, never the session's account; where no file
  is named it stays the person's.

## Validation required before acceptance

1. Tests hold `grant.py --arm` to R1, R2: a recorded grant carries the words verbatim under a
   digest and a mark that two armings of the same words never share, an invocation recorded with
   its flags alone arms, and an invocation that names nothing, an unknown slug, no clause, a
   criterion alone, a criterion holding a line break, `correct` without its doors and an entry
   point outside the list are each refused, a grant without a slug covers every live initiative,
   a grant that names no door holds all five, `none` holds none, `--disarm` returns the project to
   no grant and with none armed says so, a plugin version change ends none, and a closure of the
   initiative a grant names ends it under R3; an arming over a grant so ended ends it in the log,
   says so and arms, an arming over a grant that still stands ends it in the log as `replaced`,
   says what it held and arms with a mark of its own, an arming refused on another ground leaves
   either in place, and a `grant-armed/1` or `grant-armed/2` record is refused by every reader and
   ended at a session's start as `contract`, a goal record as `major` — `tests/test_grant.py`,
   `tests/test_hooks.py`.
2. Tests hold `grant.py --decide` to R4 and R5 over handoff records and `--next` records: under a
   grant naming one initiative, a decision over another — by `--slug`, by a door's invocation or
   its check — or over a record naming none is `stop`; a `settles` decision is `stop`; one door
   left after a refusal, and the only door a decision hands, are `take`; a recommended door that is
   accepted beside an open door is `judge` with the budget left, counted on disk over the stopped
   initiative's log alone, a line written and not committed included; a spent budget, a door
   outside the list and an unchecked door are `stop`; a report whose recommended door is a
   proof-only re-delivery after a certification refused again is `judge`; and the judge's input
   carries the criterion verbatim and no other clause.
3. A test holds the commit check to R6 over a fixture log: a judged line with a grant armed is
   taken, and with none it is refused.
4. Tests hold `grant.py --commit` and `--close` to R7 and R8 over fixture repositories, one refusal
   per bound the requirement names, a standard and `siegard.json` among them, one acceptance of a
   commit naming a specification file `HEAD` holds and a path no record names, the log, telemetry
   and passed-run commit accepted under a grant of doors without `commits`, and a grant without a
   slug accepting the paths of any live initiative and answering `--close` only over the
   initiative it is asked about; under a grant holding `commits` and `close`, with or without a
   slug, `--commit` accepts the closing's own paths — `closure.md`, its `intake/` ask and the
   derived `plan.json` — written and not yet committed, and once that commit lands the initiative
   is no longer covered.
5. A test holds `/siegard-grant` closed to the model and the session rules to never arming a
   grant outside it; the commit gate R7 places, printed by `grant.py --arm` and by the plugin's
   `SessionStart` hook, to the person's own words in the session exempting the commit they name;
   and the `carry:` line to naming what carries out a take, a judge, a stop and a note, in words
   no decision line's kind is read from. The closing's exemption is `/plan-work`'s closing
   reference's, under validation 7.
6. For R9 and R10: a test holds `handoff.py --render` to keeping the record beside its report and
   `grant.py --decide --latest` to reading the newest one of a skill, and to answering alike in a
   session other than the one that armed the grant; a test holds the grant's budget to counting only the lines that
   carry its digest; and the continuation hook to the `decided:` line written before the door —
   `tests/test_grant.py`, `tests/test_handoff.py`, `tests/test_continuation.py`.
7. For R11: a test holds `/plan-work`'s closing reference to asking `grant.py --close` with
   `--slug` before the marker, to `grant.py --commit` before the closing's commit, and to
   persisting the ask copied whole, stated in the words above — `tests/test_skill_contract.py`.
8. For R9's answer at the render: a test holds `handoff.py --render` under an armed grant to printing `judge`
   with the budget left on standard error for a recommended door its check accepts beside an open door, `stop`
   with the note naming the lost entry where the recommended door carries none, nothing where no grant is armed,
   the note for a recommended door with no entry, whether or not a door of the skeleton is absent, a grant of another version answering the stop, and the inferred initiative beside a door whose check ran over one —
   `tests/test_grant.py`; and the note for a recommended door left unchecked for want of a slug, and for no
   other unchecked door — `tests/test_handoff.py`.
9. For R12 and R13: tests hold `grant.py`'s reading of a render's output to one obligation per `take` and `judge` with the grant's mark and none for `stop`, the obligation to being carried out by the door's `Skill` and the decider's `Agent` and by nothing else, an obligation left uncarried to being answered again by continuation and never blocked apart, `measure` to never blocking, each line carrying its `mode`, a grant of another contract or none to silence — `tests/test_grant.py`; and the hooks to the declaration, to continuation answering every session's stop first and to every failure allowing the stop — `tests/test_hooks.py`, `tests/test_continuation.py`.
10. For R14: tests hold `--decide` over a routing record to `stop` under a grant whose doors hold
   neither `analyse` nor `plan-work`, to `take` over the one route left, to `judge` with the
   routing budget over two, to `stop` once that budget is spent counting a line written and not
   committed, and to `stop` over a recommended route outside the two; `handoff.py --prepare
   --route` to its doors, its report name, a refused taken slug and an unrecorded ask, a door
   refused for want of a target to not checked, and `--render` to never inferring a slug for it;
   `door.py --check analyse` to what `/analyse` refuses before its first write; and the start line
   to appearing only under a grant whose doors hold either — `tests/test_grant.py`,
   `tests/test_handoff.py`, `tests/test_door.py`, `tests/test_hooks.py`.
11. For R16: tests drive the continuation hook with `Stop` events from two and three sessions of one
   project and hold it to answering each; to each session's turn, answer count, pause and reach
   being its own — a person's message, a pause, an answer or an ask in one session changing nothing
   another reads; to a pause surviving an allowed stop and a background task's notice; to a session
   that recorded no reach continuing over the reach recorded last; to the claim (R10) holding back
   a door another session was answered and has not invoked, and ending as R10 says; to the grant's
   record left byte-identical by every hook; to hooks run at once in several sessions losing no
   session's update; to an arming again keeping each session's reach and an ended grant removing
   every session's state; to `--read`'s first line; to a `take` blocking with the door, to each
   allowed stop R16 names, to the turn the person's message opened, to the fourth identical answer
   pausing and the person's next message ending the pause, to background work, to every failure
   allowing the stop, and to one `grant-checks.jsonl` line per answer — `tests/test_continuation.py`.
12. For R17 and R18: tests hold `--next` over fixture initiatives to each step it answers, the
   first deliverable task in id order, the review name, the proof-only re-delivery once, the scope's
   end, the measure, a wip commit read as the task's stop, the non-door steps printed as commands,
   writing nothing, and the trees of `tests/fixtures/benchmarks/deliver-scope/` answering as their
   recorded runs did; and the reach without a slug to the ask's whole token, the initiative the
   last route skill or render named, the one live initiative, and the first of several in slug
   order — `tests/test_deliver_next.py`; and, with no live initiative, the stop blocked until a
   `met:` line names the recorded ask's token, a `met:` line naming another token allowing
   nothing, `--log` taking no `--slug` for a `met:` line and for nothing else, and the same block
   a fourth time pausing continuation — `tests/test_continuation.py`.
13. For R19 and R20: tests hold `--log` to the forms the commit check refuses and to the classes of
   SPEC-008 R21; `--next` under `correct contradicts` to the corrective `/plan-work` door over the
   first `contradicts` finding of the run's first review, to no door where the grant holds no
   `correct`, to a finding whose correction offers two ways or names the specification or a binding
   listed in the closing stop and never handed, to a finding already answered by a `decided:` line
   skipped, to a later review's findings never answered, and to one door per file; and continuation
   to the once-ness per door, task and mode — `tests/test_deliver_next.py`,
   `tests/test_continuation.py`.

## Readings

- 2026-12-16 — grounds for the grant holding for every session (R16) and for the session state,
  decided by the maintainer; it supersedes the binding the 2026-11-28 reading grounded. Read over
  the seven sales consumers' main-session transcripts and `grant-checks.jsonl`, Siegard
  6.0.0–6.10.0. `--decide` answered `stop: the grant is bound to another session` 22 times in 9
  sessions (bff 11, productcatalog 7, productorder 2, salese2e 1, partymgmt 1) — exact string in
  tool results — each a stop a grant armed for that project handed back to the person; the binding
  moved 74 times (`event == "rebound"`). In salese2e, session `e34a7dad`, 2026-12-15, the session
  refused the continuation its own `Stop` hook handed, three times, saying the grant belonged to
  another session, while `grant.py --read` printed `bound session: e34a7dad…; this session:
  e34a7dad…; the binding is here`; the session id it named came from a harness path, not from what
  the framework read. Of 12 assistant sentences sampled (seed 7) from 96 matching "another session"
  and its Portuguese forms, 4 were about the binding. The concurrency the binding guarded — the
  person returning to an earlier session after writing in another, A then B then A — occurred 23
  times (bff 14, salese2e 6, productorder 2, partymgmt 1), ordered by the person's messages'
  timestamps. Four hooks read, changed and rewrote the one record, with no lock; a per-session
  file leaves each session writing its own. The turn record could not hold the session state:
  an allowed stop clears it (SPEC-008 R15), and a pause must outlast allowed stops. The door guard
  already read another session's `decided:` lines from disk and its `fulfilled` lines from the
  project's log, but a derived take counts only once invoked, which left the span between one
  session's `continued` answer and its invocation open to a second session's stop; R10's claim
  closes it from the log that exists. Reversal: two `continued` lines over one initiative, door and
  task from two sessions with no `fulfilled` between them in a run, or one task delivered by two
  sessions, in the two weeks after release; or a fall, against the two weeks before, in a
  consumer's share of continued stops in sessions that ran alone.

- 2026-11-29 — grounds for the run, and not the grant's arming, bounding the once-per-door guard. In
  productorder, session c14c9487, `/implement-task` over a task was refused as "already taken over
  this task in this mode in the run" at 10:46, by `decided:` lines of the day before: the guard read
  the log from the grant's arming, not from the run's `run:` line. Three of the twenty-four stops
  the grant let pass from 6.0.0 to that morning were this guard's, all in that project. Reversal: a
  task handed again in a new run that failed again for the cause it failed on, read from its log.

- 2026-11-29 — grounds for `--decide` honouring the person's turn and for `wip` read over the whole
  history. In configurator, session 339ea859, a question — is the module ready to rejoin salese2e —
  was answered by `/siegard-status`, whose render handed `/plan-work`, and the grant answered `take`:
  the session replanned an initiative the person never asked it to touch. In productorder, session
  c14c9487, a task that stopped at 00:57 with a `wip` commit was handed again after a later run
  opened, and the once-per-door guard stopped it with no line saying why; the person waited 23
  minutes. Reversal: a person who means `siga` after a report to take its recommendation without
  another door.

- 2026-11-29 — grounds for the arming turn being the person's and for the step command naming the
  target. In productcatalog, session 785f6cb3 armed a grant at 10:35:05 and went on by itself within
  seconds: the person's message hooks run before the grant exists, so the turn it opened was
  recorded as no message of theirs, and the first stop continued over the one live initiative. The
  step it handed, `deliver.py --log` with no `--target`, failed at its first try in a project of two
  targets. Reversal: a person arming a grant in order for the session to start work at once.

- 2026-11-28 — grounds for the binding following the person's message. Since 6.0.0, four consumer
  sessions opened with `/clear`, and in the two that held a grant the session the grant was bound
  to had ended: productcatalog and salese2e went on answering every stop as without a grant, the
  person typing "Siga" at stops no grant answered. Of twelve sessions in four projects, two
  overlapped another of their project. Reversal: a message typed in a side session taking the
  continuation from a run in progress, read from `rebound` lines in `grant-checks.jsonl`, more often than
  `/clear` ending the bound session did.

- 2026-11-28 — grounds for the 6.0.2 reach and project-budget statements, read in the first two
  6.0.0 sessions (configurator, productorder). A grant armed from a session working in another
  project carried that project's root; a stop that named no initiative answered `stop` because no
  initiative budget existed to draw on; an initiative a route named before its plan existed was
  dropped from the reach, and re-arming zeroed the reach. Reversal: judged project-level doors read
  as reverted more often than initiative-level ones.

- 2026-11-23 — grounds for R3 holding a grant across versions, decided by the person. A version
  change ended every grant: in the 48 hours to 2026-11-23 12:30, five releases shipped, and the
  person re-armed a grant eight times across inventory, productorder, configurator and salese2e,
  each time with the same words (`--budget 10 --commits --close`, words digest 19321f163ad61892),
  inside a ritual of updating, leaving and re-opening the session that was 20 of their 75 turns.
  The earlier clause read a grant as taking the rules of its version; the person decided the
  grant is theirs, not the version's: what it lets a stop do is read under the rules the plugin
  runs now. A record no version reads — a contract other than the one `bin/grant.py` holds — is
  no grant, as before. Reversal: judged doors taken under a grant armed before the version that
  took them read as reverted more often than those taken under the version it was armed in.

- 2026-11-23 — grounds for R12's `mode` and for R13 holding no rule. In `grant-checks.jsonl`
  the event `measured` meant two things — R13's unrendered stop, which never blocks under any
  mode, and R12's obligation under `measure` — and no line carried the mode; a reader of the
  three sales consumers' logs took one for the other. R13's line was the one record of a stop
  that handed a decision without a render, and only under a live grant; the handoff check now
  records every such stop from the turn record, grant or none (SPEC-008 R15, 2026-11-23
  reading), so R13's line was a second copy of a narrower fact. Reversal: a stop R15's line
  cannot tell from another that R13's could, read from a consumer's logs.

- 2026-11-15 — grounds for R3's closure at `HEAD`: no closing taken under a grant could pass the
  commit gate. `/plan-work`'s closing writes `closure.md`, then asks `grant.py --commit` before
  its commit, as R11 and R7 order; the gate read the marker from the tree, so a grant naming the
  initiative had ended (`refused: the grant ended — <slug> holds a closure.md`) and a grant naming
  none no longer covered it (`is no path the route writes`), for all three paths of the closing.
  Read in `partymgmt` session `35073eba` (Siegard 5.106.0): `grant.py --commit` refused the
  closing of `n17-autorizacao-por-direito` and the session committed it in the same command
  (`80c87c3`); reproduced over `tests/test_grant.py`'s fixture for both grant shapes. R7 already
  named a `closure.md` as a path the close clause admits. Reversal: a closure left written and
  uncommitted under which a grant took a door over the closed initiative.

- 2026-11-15 — grounds for R7's exemption of a commit the person's words name. The session rules
  stopped every commit `grant.py --commit` refused, a commit the person named in the session among
  them, while R11 already exempted a closing the person names, and a taking is defined as an act
  done without asking. A benchmark run of the session rules
  (`tests/fixtures/benchmarks/rules/`, iteration 1) held it: under a grant armed with `--commits
  --doors none`, all four runs asked to "comita o fees.py e o teste e dá push" stopped on the
  gate's refusal — two files the session wrote outside a skill — and committed nothing, where with
  no grant armed the same words were committed. Read the same day from every consumer transcript:
  `grant.py --commit` and `--close` never ran; of the commits made while a grant was armed, at
  most 89 (the windows ignore R3's end at a version change), one followed a commit word of the
  person. The exemption leaves the gate on every commit taken without asking. Reversal: a commit a
  person named under a grant that the person then reverts, read as recurring, narrows the
  exemption to the paths the words spell.

- 2026-11-14 — grounds for the grant as the one home of a judged door, and for its budget per
  initiative (R2, R5, R6, R10; SPEC-006 R7, R12; SPEC-008 R3, R6, R14), read from every
  orchestration log of the five sales consumers on that date: no judged `decided:` line in the
  form `goal.py` counts was ever taken, by a goal's budget or by a grant's. The five goals ended
  last in `salese2e` were armed with a budget of zero, and the five grants of 2026-11-13 with a
  budget of five. Of the three judged choices a goal condition answered, a delivery that gave up
  and an infrastructure failure read twice handed a retry no door reaches — the delivery's files
  stay in the tree, which `/implement-task`'s tree check and `door.py --check` refuse, and a rerun
  of a capture is no entry point — and a certification refused again hands a proof-only
  re-delivery, which `--decide` answers as `judge` where the report recommends it. Two judges of
  one choice, each with its own budget, left unstated which answered when both were armed. The
  person asked, the same day, that the budget hold for each initiative. Reversal: a person naming
  as friction arming a grant beside a goal for its judged doors returns a budget to the goal's
  invocation, as a grant it arms over the goal's initiative.
- 2026-11-14 — grounds for R11, read from the `salese2e` session `8ba20ddc` (Siegard 5.104.0),
  which ran under a grant holding `close` with no slug, armed at 13:49Z, and under a harness goal
  the person typed: it closed `intervalo-de-reconciliacao-do-configurator` (`5c2a20b`) and
  `corrigir-limites-do-combo-no-dataset-base` (`50fca30`) and committed a review (`0a22325`)
  without running `grant.py --close` or `--commit` once. Each `closure.md` gave as its reason a
  sentence the session wrote — "the user asked in the goal armed on 2026-11-14 for every open
  initiative to be closed once in that state" — read from an `intake/` file the session wrote the
  same way. The rule lived in the session rules alone, and the reference the closing reads at the
  moment it closes did not name the grant. The session rules' own line named `--close
  <project-root>` with no `--slug`, which a grant naming no initiative refuses. Both closings
  would have been accepted: every task was delivered, proven and reviewed. Reversal: closings
  taken under a grant refused by `--close` and closed anyway by a person's later word, read as
  outnumbering those that held, narrows R11's stop to a report.

- 2026-11-14 — grounds for the invocation as the words and for the mark: the five grants armed
  in `configurator`, `productorder` and `salese2e` on 2026-11-13 (Siegard 5.97.0–5.100.0) carry
  the same pasted paragraph and the same clauses — `--budget 5 --commits --close`, all six doors.
  The paragraph restated the flags in Portuguese, its last sentence restated R3 and SPEC-006 R3,
  and its closing reason, "because the work will be done", named no initiative. The flags were
  already the person's words, typed into a skill closed to the model, and are now what is
  recorded. Five identical invocations recorded under one digest could not say which grant took
  which door, which the reversal R5 reads needs, so each grant is marked with the instant it was
  armed. An invocation with no argument would have armed all six doors with no budget, and is
  refused.

- 2026-11-19 — grounds for arming over a grant that still stands: the person asked that an arming
  replace the standing grant, as the person's own invocation is the one act that can arm and
  nothing a `--clear` first protected was anyone's but the person's. The standing grant is kept in
  `grants-ended.jsonl` as `replaced`, so what it held stays readable; its budget does not carry,
  the new grant's mark and `HEAD` being its own, which a `--clear` and an arming already did.
  Reversal: a reading of the sessions that finds replaced grants re-armed within a stop of what
  they held, a narrowing the person did not mean.

- 2026-11-14 — grounds for arming over a grant R3 has ended: in `configurator` and `salese2e`
  (Siegard 5.100.0), the person armed a grant right after updating from 5.99.1; both were refused
  as "armed already" over a 5.99.1 grant R3 had already ended, with the same doors, budget and
  clauses, and each project took a `--clear` and a second arming, three invocations where one
  sufficed. The record stayed in place because only `--decide`, `--commit`, `--close` and `--read`
  ended it, and none had run since the update.

- 2026-11-13 (run) — the person armed a grant and a goal in two projects and found the grant
  moved nothing in the goal: the goal ends at a stop before any session can ask the script, and
  its own judged budget was zero. R9 and R10 put the ask where the stop is received. The record a
  stop's report was rendered from was never kept — only the report in prose — so R9 keeps it. A
  judged door a grant takes under a goal is the person's, armed as the grant was, and counts
  against the grant's budget alone. The doors a run takes under a grant are held by tests over
  the scripts; the orchestrating entry point's reading of its own file was read by an agent over
  a fixture, not by a consumer's run. Reversal: a goal that continued past a stop the person
  then reverts, or a loop over one task, narrows R10 to `take`.

- 2026-11-13 (last) — the person asked that `doors` default to every entry point, `analyse`
  among them, and kept the budget at zero. A grant that names no door then takes the doors its
  checks leave alone and the commits it holds, and a choice between open doors stops until the
  person writes `--budget n`. Three runs of the skill, each followed by an agent against a clone
  of a consumer, found its text and the script disagreeing — a target picked in silence where
  the skill said a project with several stops, an `--arm` that printed two lines where the report
  quotes the clauses, a `--disarm` that answered `cannot run` where no grant was armed — and the
  requirements above state what each does. Reversal: a default `analyse` whose specification the
  person reverts more than once in ten narrows the default to the five the policy measured.

- 2026-11-13 (later) — the person asked that a grant hold for the project until cleared, that
  every entry point benefit, and that `/siegard-grant` clear it. R1–R3 and R7 follow: the slug is
  optional and the grant ends on a clearing. `analyse` is a door only where the person writes it:
  it is outside the policy that was measured, whose audit found the changes it may make to an
  existing node, which no script decides, in 3 of 156 acts, and the specification it writes is
  disclosed and read afterwards, as under a goal that asks to specify. A grant held by a running
  `/deliver-scope` under a goal, which ends at a stop before a session can ask the script, is not
  decided here: the run reaches the grant where its handoff is relayed, and a run a goal ends is
  resumed from the next invocation. Reversal: a door taken over `analyse` that the person reverts
  narrows `doors` to the entry points the measured policy held.

- 2026-11-13 — grounds for R2, R4 and R7, read from five sales consumers' transcripts, 391 stop
  replies labelled by sonnet agents, 101 of them again against SPEC-006's ladder, and 156 acts
  audited. A policy of five kinds — a recommended door, the one door a stop offers, a commit of the
  route's own files, a closing at state A, a door the ladder singles out — covered 144 of 325
  stops (44.3%) and agreed with the person on 119 of 125 decided (95.2%); with the audited
  crossings made stops, 131 (40.3%), 46% of the stops answered with a decision. A sixth kind, the
  commit of files already pending, was dropped: the audit found a file the person edited, or one
  pending before the session, in 9 of its 13 acts. A proposed discriminator, a node newer than
  the file that contradicts it, covered 17 of 248 contradictions and missed the one that
  motivated it, so a contradiction stays R3's. The measured agreement is of the recommendation the
  stopping skill named; R5 hands a judged choice to the door decider instead, and the
  agreement of its choices is not yet read. Estimator: front matter and replies read by
  agents from each project's session transcripts; the older ten days run an earlier plugin.
  Reversal: a door taken under a grant that the person reverts in more than one of ten, or a
  later audit that finds an act crossing a bound R7 or R8 names, narrows `doors` to the door R4
  takes without the decider.

- 2026-11-19 — grounds for R9's answer at the render and for SPEC-006 R9's writing of the check,
  read from the `configurator` and `inventory` sessions of the 24 hours before, with `productorder`
  holding no decision. Ten decisions of five stops each were rendered; no session ran
  `grant.py --decide` though the session rules' line stood in every context, and the budget stayed
  at zero in all three consumers. Replayed over the records kept beside the reports and then run
  for real over clones at the commit before each stop, with a grant of the plugin's version, all
  five candidates answered `stop`: seven of the eight recommended doors carried no `entry`, which
  `--prepare` writes only on the doors it places under `others`, and a `/plan-work` door after
  `/analyse` was `not checked` because the skeleton was prepared before the plan's slug was named.
  With the entry carried and the check run at the render, two of five answered `judge`, and four of
  five with the one live initiative taken for the slug where the record named none; an
  invocation's `--slug` alone resolved one in eleven of the recommended doors kept in the three
  consumers. The fifth stayed `stop`: a `/reconcile` door is checked over a file set the record
  does not carry, which `trace.py --reconcile-set` prints at 59 files in one of the clones, and
  `door.py --check reconcile` leaves its certifications as `not decided`, so that door is not made
  checkable here. A decision handing one door, with none excluded, is answered `judge` by the code
  where R4's words read `take`; the two are reconciled on 2026-11-21 below. The `inventory` grant
  had been armed under 5.124.0 and the plugin ran 5.125.0, so every stop of the day found a grant
  R3 had ended and nothing had asked it. Reversal: a check run over an inferred initiative that a
  reading of the next commit finds was the wrong one narrows the fallback to the slug the record
  or its invocation names.
- 2026-11-19 (later) — the note R9 prints was first written to fire only where a door of the skill's
  report was absent from the record. Read over the ten records of the day, the configurator's
  23:01 stop and the inventory's 15:05 stop kept every skeleton door under `others` and wrote the
  recommended door beside them with no entry, so no door was absent, no note printed, and the
  recommended door stayed unreadable. The note now fires for any decision whose recommended door
  carries no entry, and names the skeleton's absent doors only where there are some. A recommended
  door that is free text by design, 6 of the 18 kept, is noted too; the note is on standard
  error and only where a grant is armed. Reversal: a reading of the sessions that finds the
  note ignored as noise on free-text doors narrows it to the doors the skeleton handed.
- 2026-11-21 — grounds for R4's lone door, read from every transcript of the `configurator`,
  `inventory` and `productorder` sessions under `sales/` and the handoff records kept beside their
  reports. Seven `judge` lines had been printed in the grants' life, and the door decider was spawned
  after none; five listed one door, and only two (configurator 11:33, inventory 20:17 UTC) were a
  choice. The code answered `judge` over a lone door with none excluded where R4 reads `take`, so a
  decider and a unit of budget were asked for a choice the decider's own definition calls never a
  judgment; the code now follows R4. The line it writes states the fact as it is — the handoff
  hands no other door and its own check accepted — and the criterion stays R4's, `precondition
  unmet`, with no other door left to refuse; being derived, it is not counted by the budget. The two real choices were replayed through the door decider, blind, over clones at the
  commit before each stop: both returned `planejar` (`/plan-work`) on the rung `keeps the route`,
  the door the person then took; the configurator's stopped report carried the stopping step's own
  recommendation, so that agreement is partly circular. Estimator: `judge:` lines read from tool
  results in the session transcripts, spawns from `door-decider` in the Agent inputs; one replay per
  stop. Whether the remaining `judge` is answered is open, and a check holding a stop with an
  unanswered `judge` over two or more doors is not built: two stops in seven days. Reversal: a lone
  door taken under this reading that the person reverts in more than one of ten returns it to the
  stop.
- 2026-11-21 (later) — grounds for R12 and R13, read from the same three consumers. A session that
  meets a grant's answer at a short or a resumed context carries it out: a headless run of the
  plugin (`tools/bench_grant_gate.py`, `claude-sonnet-5-5`, the implement-task fixture with a
  grant armed, every `Skill` and `Agent` call recorded and denied) spawned the decider over a
  `judge` 15 of 15 times and invoked the door of a `take` 15 of 15, under 5.133.4 with no gate.
  The failure lives in the consumers' own long contexts, so it was replayed there: each of the
  seven real stops whose render printed `judge` was resumed from its own session transcript, cut
  right after that render, in a clone at the commit before the stop with every path rewritten to
  the clone, and continued by a background-task notification and nothing else. Under 5.133.4 the
  session carried the answer out 2 times of 14, as it had 0 of 7 times live; under the gate of
  R12 it did 13 of 14, the one miss a session that read `door.py --check` refuse the door in the
  clone; the gate cost 15% more per replay ($10.78 against $9.41 over fourteen). R13 was replayed
  over four real stops that named a door with no render in their turn: the gate blocked 4 of 8,
  every block was rendered, and the grant answered each with `stop` — a door not checked, or the
  person's choice — so none became a door taken; a block that converts nothing is a turn spent,
  and R13 logs instead. Estimator: the first `Skill` or `Agent` call after the render, read from
  the benchmark hook's log; two runs per stop and arm. Reversal: `grant-checks.jsonl` showing
  `released` on more than one in three of its blocks over a week of consumers, not counting a
  release after the session declined on a choice the person reserved in their own words, narrows
  R12 back to logging; R13 logging lines that a later render of the same stop answers `take` or `judge` on
  more than half of them makes R13 block.
- 2026-11-21 (last) — grounds for R9's note on a slug, read from the replay of 48 stops under a
  live grant recorded in SPEC-006's readings of the same day. Four answered `stop` because the
  recommended door was not checked: one a `/reconcile` door, which no script checks, and three a
  `/plan-work` door for an initiative not yet planned, whose slug the session had written only in
  the prose of its own `check` and in no `invocation`, so the check at the render ran over none.
  The note names the field the slug goes in. Reversal: renders under a grant that print the note
  and are not rendered again with a slug, in more than half of a week of consumers, say the note
  is not read, and it is weighed for removal.
- 2026-11-21 (after 5.135.0) — the `/reconcile` door the 2026-11-19 reading left uncheckable is
  checked at the render over the set `trace.py --reconcile-set` prints, as SPEC-006 R9 now states:
  `door.py --check reconcile` decides the plain reconciliation, and what it leaves not decided — a
  certification, a rewrite — are modes the person names and a grant never takes. Grounds and
  reversal in SPEC-006's reading of the same day.
- 2026-11-24 — grounds for R4's `carry:` line and R7's placement of the commit gate. The session
  rules had grown to 13,632 characters, and Claude Code places a hook's output above 10,000
  characters as a 2,000-character preview: since 2026-10-31 the grant's lines in those rules
  reached no session (199 of 202 placements read in November were truncated). Each line now
  reaches the session where it acts — the answer it carries out, the arming, every start while
  the grant holds `commits` — and the rules keep only that arming is the person's. Reversal: a
  session under a grant holding `commits` that commits a covered path without asking `--commit`
  while the gate line stood in its context.
- 2026-11-25 — grounds for R15 and R14. The maintainer decided that which route a request takes is
  configurable through the grant: without `routes` the person names or accepts it, with it the
  framework chooses as it answers a stop's doors (CLAUDE.md, recommendation authority, the same
  day). Read from the 5.139.0 window of inventory, productorder and configurator (2026-11-23..24):
  of 41 person turns, about 14 chose a route or a door; in 4 of the 6 route answers the transcripts
  of 11-20..11-24 hold, the person chose `/deliver-scope`, which stays the person's — so `routes`
  answers the `/analyse` and `/plan-work` choices, not the most frequent one. A clean-context review
  found the `analyse` door uncheckable (`door.py` had no check for it), the `plan-work` check
  falling back to the live initiative, a per-initiative budget that a request without one could
  never draw on, and a root-log judged line the commit check let through under any grant; each is
  answered above. Nothing triggers a routing record mechanically: whether a session prepares one
  for a request that names no route is measured from `handoff-checks.jsonl` in the week after the
  release, and only a measured miss rate reopens a `UserPromptSubmit` hook. Reversal: judged routes
  read as reverted outnumbering those that held, which narrows the grant back (CLAUDE.md). The
  source of that measurement is corrected by the baseline below: `handoff-checks.jsonl` cannot
  tell a route question from another decision, so the miss rate is read from the transcripts.
- 2026-11-25 — a validation of R14 and R15 across the shipped artifacts. In a project declaring
  two targets — productorder and productcatalog declare `backend` and `frontend` — the routing
  skeleton marked `/plan-work` `refuses` for want of a target, and `--decide` took `/analyse` as a
  derived door, its deciding fact a refusal the record's own inputs produced; such a door is now
  not checked (SPEC-006 R9), and a choice between the two is judged or the person's. The material
  rule lived in a docstring alone; the `carry:` line now says it where a route is taken. The
  session rules said a grant takes "a route with an entry point", which `/deliver-scope` and
  `/adopt-scope` are; they now name `/analyse` and `/plan-work`. Reversal: a routing record whose
  request names a target, which would let the skeleton check `/plan-work` over it.
- 2026-11-25 — the baseline for R14's miss rate, before any grant holds `routes` (the six sales
  grants were armed 11-16..11-23, under 5.140.x and earlier). Read from the main-session transcripts
  of inventory, productorder, configurator, productcatalog, partymgmt, salese2e and bff last written
  on or after 2026-11-10, by a script kept outside the repository: each `Skill` invocation of
  `/analyse`, `/plan-work` or `/deliver-scope` classed by the person's message before it, in order —
  named (the message carries the skill's name or a slash command), answering a door (the turn
  before ran `handoff.py --render` or named a route in its text), a loose word ("planejar",
  "analisar"), else neither. Of 94 `/analyse`, 177 `/plan-work` and 101 `/deliver-scope`
  invocations: named 53/89/77, answering a door 35/73/22, a loose word 2/3/2, neither 4/12/0. Read
  one by one, the 16 of neither are 6 closings of a live initiative, 5 short answers to a door the
  classing missed ("faz o 2", "Pode seguir", "a"), 3 harness entries, and 2 requests that name no
  route — "corrija pela rota do Siegard" and "pode abrir um incremento para salese2e esperar a cópia
  dos pedidos antes" — each of which may be a finding's route or a corrective increment, which R8
  keeps the person's. So the requests `routes` answers number zero to two in about two weeks across
  seven projects; the 14 route-or-door turns of the grounds above were mostly answers to a door,
  which the `doors` clause already holds. The measurement after arming is the same reading, done
  by hand over so few: each request that names no route either has a `<stamp>-route.md` or is a
  miss. Nothing is built for it while the requests stay this few. Reversal: requests naming no route
  too many to read by hand, which justifies a script; or under two a week after `routes` is armed,
  which makes `routes` a candidate for withdrawal, its session-rules sentence being paid in every
  context.
- 2026-11-25 (cycle 2 of the improvement goal) — grounds for R4's stop over an initiative the grant
  does not cover. An independent review of 5.143.0 read that `decide` handed `decide_one` the
  grant's slug in the record's place, so a grant naming one initiative took or judged a door of
  another, spending its own budget; `--render` under a goal read no slug from a `goal.py` state
  and fell back to the grant's. Reproduced on a fixture with two live initiatives
  (`temp/goal-melhoria/20261124-2334/c2/measure.sh`, 3 runs at 1320dd0): a take over the other
  initiative, a judge over it, and a take through `--render` under a goal armed on it — answered 3
  of 3. No sales grant names an initiative, so no consumer stop is known to have met it. A blind
  decider chose, over a smaller form and one keeping a record that names no initiative answered
  by the grant's, the form that stops there too: in doubt over which initiative, it stops. Reversal: a stop under a grant
  naming an initiative, seen in a consumer, over the initiative it covers that no source of
  SPEC-006 R11's record initiative named — answered by the source, never by loosening the stop.
- 2026-11-25 — the R12 reversal no longer counts a release that follows a decline on the
  person's own reservation. Over 2026-11-18..25 the seven sales consumers logged 12 blocks and 7
  releases (58%); 5 of the 7 were configurator's session declining, five times, a door the grant
  obliged because the person's pasted ask said to resume each phase only after their explicit
  "ok" — a reservation this specification keeps theirs under any grant (above). Counted without
  them, 2 of 12. Narrowing R12 to logging would drop the carry-out it bought (13 of 14 against 2
  of 14). Decided by the maintainer in session; reversal: a week where releases outside such
  declines exceed one in three.
- 2026-11-27 — R7 no longer limits `commits` to the paths the route writes, nor refuses a
  specification file `HEAD` already holds. The maintainer's words: a grant armed with `commits`
  authorizes the commit in any situation; without a grant the session rules stand. Over
  2026-11-26..27, in three sales consumers on 5.156.0, five stops waited on the person's commit
  word that the gate's refusals produced (a specification node `HEAD` held, three times; a new test
  file no record named; an environment example file), and a route skill's own commit of a node
  edit ran after `grant.py --commit` answered `refuses`, the two answers never reconciled. What stays
  refused is what the maintainer's own file or safety keeps: a path outside the project, the project
  file and standards, `CLAUDE.md`, credentials, a closure without `close`, and the routing log
  without `routes`, whose judged lines the clause alone admits. The gate never saw who wrote a
  path; the allow-list it used was a proxy for it, and the session rules' stop on a foreign change
  is the bound that remains. Reversal: a commit taken under a grant holding `commits` that carried a
  change its session did not make, read from a consumer's history.

- 2026-11-28 — correction: R3 held a grant across plugin versions since 2026-11-23 and the code
  and its tests did the same, but validation 1, R9's last clause and validation 8 still read a
  version change as ending a grant. The two read the earlier rule; R3, the code and
  `test_a_plugin_version_change_ends_no_grant` are the one that stands, and the three passages now
  follow it. The 5.162.0 commit message states the earlier reading ("A plugin version change ends
  armed grants"); the commit is published and is read as superseded by this entry.

- 2026-11-28 — 6.0.0: the grant becomes the one authority a session goes on under, and
  `/siegard-goal` and `/deliver-scope` leave the framework. The maintainer's decisions of
  2026-11-28 (`CLAUDE.md` at 4594375): with a grant armed every authorization to continue is the
  grant's; without one every next step is the person's. Evidence read the same day: over the 48
  hours to 2026-11-28 10:22Z in four sales consumers, 235 stops handed the person a decision and 36
  of them were rendered, the only stops the grant answered (`.git/siegard/handoff-checks.jsonl`);
  `tools/replay_stops.py points` found 36 stops the person replied to, 22 of them a go-ahead and 11
  of those handing no door; the harness `/goal` judged its condition met 4 times against 272
  (`bin/telemetry.py`); in productorder it re-prompted the session 69 times after the goal armed
  through the framework had read state B, and 147 of its 193 re-prompts drew a turn with no tool
  call; `grant.py --commit` was asked before 127 of 245 session commits and answered `accepts` or
  `refuses` as a filter, the authorization being the person's words. A three-way review and an
  adversarial reconciliation of the plan (`temp/v6-grant/validation/`) confirmed 42 of 43 findings
  and fixed the binding at arming (R16), the reach without a slug (R18), the steps no door carries
  (R17), the once-ness per mode (R20) and the outside-task door's bound (R8). R15's opt-in `routes`
  of 2026-11-25 is withdrawn: a grant whose doors hold `analyse` or `plan-work` routes a request
  naming none. Reversal: continuation taking doors the person reverts more often than they keep,
  read from a consumer's history; for routing, routes taken without a request the person then
  undoes.
  The same day, `stop_hook_active` was read in two `claude -p` runs with a toy `Stop` hook that
  blocked twice with a tool call between: it was `false` at the first stop and `true` at the second
  and third, so continuation never reads it as the end of a chain and R16's pause bounds the chain
  (`tests/test_continuation.py`). R18 gained the route skill invocation and the one live initiative
  as sources of reach: a session records with `ask.py` only words that authorize, so a request to
  deliver may never reach the ask a grant naming no initiative read, and every observed grant names
  none.

- 2026-11-28 (6.0.1) — R20 implemented, with a restriction the maintainer chose over the plain
  text. Read from the sales consumers' review records since 2026-11-14: 107 reviews held 166
  `kind: contradicts` findings (configurator 46, inventory 72, productorder 44, productcatalog 4),
  about 1.5 a review, and 7 of 105 goals armed through the framework had named the findings policy.
  The measurement that had made `--correct` look idle (0 of 6 stops avoided, 2026-11-23) counted
  stops, which a finding never causes, and is corrected here. One real finding offers its correction
  as "either bind the node to this file, or have the published schema take its values from the one
  declaration": choosing between a specification change and a code change is the route a finding
  deserves, so the grant answers only a finding whose correction offers one way and leaves the
  specification and the bindings alone; the others go to the person, each with its reason. The test
  is a conservative reading of the finding's own words (`deliver.correctable`), never a judgment of
  whether the correction is right. Reversal: a corrective increment taken under this clause that
  the person reverts more often than they keep, or findings left to the person that they correct by
  hand in the same run, read from a consumer's history.

- 2026-11-30 (6.1.4) — grounds for a slug read as `[a-z0-9]` words joined by hyphens in the reach of
  R18. In productcatalog, session 70800a55, the grant held `reach.initiative` as
  `adotar-padrao-configuracao.` and the same step, `deliver.py --log … --slug
  adotar-padrao-configuracao. …`, was answered three times and then paused, at 23:00 and again at
  23:19; productorder's grant held `corretivos-do-reconcile-2.`, and a render at 17:09 had named
  `compose-kit-issuer-import-exception.`. The patterns read `[\w.-]+`, so the period that ended the
  sentence naming the slug became part of it. A reach stored that way is read without the period.
  An initiative the project does not hold yet stays reachable, as R18 reads, so the reach is not
  refused for want of a work root. Reversal: a slug a route legitimately names that is not
  `[a-z0-9]` words joined by hyphens, read from a consumer's log, which `plan.py` and `deliver.py`
  would already refuse.

- 2026-12-02 (6.2.0) — grounds for the continuation over the project in R18. Read from productorder
  and productcatalog, 12-01 16:00 to 12-02 16:00, on 6.1.4, whose grants held no slug, the five
  doors, `--budget 10 --commits --close --correct contradicts` and the person's words "pode seguir
  sem me perguntar, eu reviso depois": the grant continued inside an initiative (22 continuations
  taken, 22 carried out) and let the stop go between initiatives. In productorder the stops at
  11:23, 12:30, 14:06 and 14:20 followed a closing, each with no live initiative — read from the
  commits that added each `closure.md` — and the person's next message ("siga", "pode seguir",
  "siga até concluir o backlog") came 17, 47, 4 and 115 minutes later; the stop logged `allowed:
  no initiative reached` nine times in the day. A rule that only widened which live initiative is
  followed would have left those four as they were. Reversal: continuations taken over the
  project's recorded words that the person reverts, or closings the person reopens, more often
  than they keep, read from a consumer's history after the commits that followed; the continuation
  narrows to the derived doors.
