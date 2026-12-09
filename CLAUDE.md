# Siegard Generator

This repository is `siegard-generator`. It authors the framework's source under `src/claude/`;
`dist/.claude/` is assembled from it and kept in step with it. It is not the framework: the
framework is what an assembly of `src/claude/` produces. This repository does not build a business
application.

## Golden rule: this file

**`CLAUDE.md` is the maintainer's file. Only the maintainer changes it.**

An agent proposes; it never applies. Write the exact text, say where it goes and what it displaces, and
stop there. Authorization is per change and stated in the session: it covers the edit that was
described, never a standing license, and approval of one edit does not carry to the next.

Proposals are wanted, not merely tolerated. A rule this file should carry and does not is a gap worth
naming — as a proposal.

This binds this file only. Everything else — schemas, templates, and code — is ordinary work that an
agent creates and changes without asking. **No artifact needs approval to take effect. It takes
effect because it exists.** An artifact that is wrong is corrected by the next change, not held
behind a gate.

## Whose rules apply where

This file binds the work on this repository and nothing else. It never ships, and no consumer
session reads it, as no consumer reads `specs/`. What binds a consumer project is what the plugin
ships: `src/claude/hooks/rules.md`, which the hooks place in every session and every agent of a
project declaring `siegard.json`, and each skill, agent, schema and script in the flow it runs. A
consumer's own `CLAUDE.md` is that project's, never the framework's.

A rule this file sets for the framework's behaviour reaches a consumer only through a shipped
artifact that states it, and a change that relies on one names that artifact. An argument about
what a consumer session does cites what ships to it; this file is cited only as the reason the
shipped artifact was designed so, never as a rule that session obeys.

## Language

Write every artifact in this repository in English (en-US): source, generated distribution, specs,
schemas, tests, fixtures, and commit messages. Conversation with a maintainer may use any
language; committed content may not, with one exception.

Data a mechanism reads in another language — a marker word, a fixed word a record's language
selects, a fixture or an example quoting a person's words verbatim — is not prose, and stays in
that language.

Explanatory material — a manual, a glossary, a README, a guide — may be written in another
language. It explains and never governs: it states no requirement, and where it disagrees with a
specification, a schema or code, those win. Its reserved terms stay in English, always: every
identifier the framework defines — a field, a flag, a command, a skill, an agent, a class, an
enumerated value, a file or directory name — and every command, path and quoted output, spelled
exactly as the framework spells it and never translated. A translation of an English document sits
beside its original as `<name>.<locale>.md`, and the English one governs where the two differ.

## Decision order

Two tiers. A valid option must preserve, in order:

1. correctness and safety;
2. explicit, testable contracts and stated compatibility guarantees;
3. deterministic control flow, validation, and state;
4. traceability and reproducibility.

Among options that satisfy all four, prefer, in order: the smallest sufficient design; lower runtime and
context cost; easier testing, recovery, and maintenance.

A later criterion never overrides an earlier one, and no tier-two criterion settles a question tier one
has already settled. Recoverability and diagnosability are criterion 1. Human convenience sits outside
both tiers: these artifacts are consumed by agents, and a form that reads pleasantly to a person while
leaving a contract implicit is the worse form.

## Where authority lives

A specification states what the framework must do. Where nothing states it, the specification is what
gains the statement — there is no second authority to decide it elsewhere. A schema encodes the
structure a contract requires and fixes what a term means. Code and tests implement them, and
documentation explains them. When two disagree, the earlier one in that list wins, and the change that
resolves it updates both — never one alone.

Keep one authoritative definition per concept, in one place. A prompt may say how to apply a rule; it
must not be the sole home of one a specification, a schema, or a validator could hold.

Use one name for a concept across specs, schemas, code, and tests.

A distributed artifact that cites a specification requirement carries, in `«…»` beside the
citation, a sentence of that requirement verbatim. The pointer is this repository's — the consumer
never receives `specs/` — and the sentence is the consumer's: it reads the rule in the words it was
decided in. `tests/test_spec_citations.py` keeps the two from drifting; a spec that changes its
words leaves the test red until what cites it follows.

When two sources genuinely conflict and neither wins, say so in the change: name the files and the
incompatible statements, then proceed under the reading that constrains more. Silently merging them, or
picking one without saying so, is the failure to avoid.

## What ships is timeless

Everything under `src/` states what the framework is — never what it was, what it replaced, or
what incident produced it. No shipped artifact — a rule, a skill, an agent, a script's docstring,
a schema's description — carries a measurement from a named consumer, an observed anecdote, an
"until this existed", or the form a rule superseded. The reason a rule holds is stated as a
standing fact where it calibrates the agent executing it; the evidence that produced the rule
lives in this repository's commits, session records and proposals, which the distribution does
not carry.

Justification has one placement per artifact class. `src/claude/hooks/rules.md` states rules
directively — the prohibition and the operative instruction, no why. Skills, agents, scripts and
schemas may carry the timeless why, never the history. A change grounded in a measurement cites
it in the commit message.

Operational time is not history. A consumer project's own lifecycle — an earlier bind, a node the
specification no longer holds, a plan evolving toward closure — is what these artifacts exist to
describe, and stays. And this boundary binds `src/` alone: this file, `specs/`, the repository's
own schemas and its tests are the maintainer's memory, and may say what happened. What a
specification says about what happened is not quotable: the `«…»` a distributed artifact carries
beside a citation is the requirement's statement, and it crosses into `src/` as shipped text — a
history sentence is a substring the test accepts and a history the distribution then carries.

## The session rules

`src/claude/hooks/rules.md` is the one text the plugin places in every session and every agent of
a consumer project, at start and again after every compaction. Every line is paid in thousands of
contexts and competes for the attention the others need. Anthropic's guidance for instruction
files holds here: a target under 200 lines, headers and bullets over dense paragraphs, specific
instructions over general ones, and no two instructions that contradict
(code.claude.com/docs/en/memory). These rules apply it:

- **A rule enters only if it binds every context, whatever skill runs.** What binds one skill
  lives in that skill's file; what a script or a hook can decide lives there, and the rules name
  at most the command. A change that adds to the file says in its commit message why the rule's
  home is not a skill, a script or a hook, read from that home's record.
- **Each bullet opens with its rule in one bold sentence, then says what to do.** Directive only:
  the prohibition and the instruction, no why, no history, no measurement. A bullet that needs a
  paragraph of conditions is a skill's text written in the wrong place.
- **The file's size is a ratchet, never a drift.** `tests/test_rules_health.py` pins the line and
  character counts the file holds. A change that grows it raises the pin in the same change, and
  its commit message says what the growth bought and what was removed or weighed for removal; a
  change that shrinks it lowers the pin. No pin rises past the guidance's 200 lines.
- **Every name the file uses resolves to what ships.** A skill, a script, a flag, a schema or a
  key that ships nowhere fails the test. A statement of what a command prints is checked against
  what it prints when the rule is written. A change that renames, removes or changes the output of
  something the rules name updates the rules in the same change.
- **The rules never disagree with a specification, a skill or this file.** Where they do, the
  earlier source in the authority order wins, and the change that finds it corrects the rules.
- **A release that touches the file reads it whole once more** against the rules above. The test
  reports each bullet's length and names the longest, so the reading starts there; it refuses
  nothing on a length no rule states.
- **Loading is verified, not assumed.** `tests/test_hooks.py` holds that the hooks place the file
  verbatim; a release that changes the hooks reads one consumer transcript for the marker line
  before it is done.

## Change size

A change is **minor** when it alters no specification, no schema, no contract version, and no generated
output — a typo, a comment, a clarification that narrows nothing, a test for behavior already specified.
It runs the validation for the area it touches and stops there.

A change that is not minor is ordinary: it runs the whole suite, and one that touches `src/` is a
release. When unclear, treat the change as ordinary and say so.

## Determinism and state

- Treat conversation history and auto memory as non-authoritative. Verify any claim they make against
  persisted state or source before acting on it.
- Decide mechanically decidable checks in hooks or scripts. Use agents for work that genuinely requires
  model judgment.
- What no mechanism decides is not left unmeasured: a script reports it, names the far end of the
  distribution so a reader can open it, and refuses nothing on a threshold this repository invented.
  A limit stated nowhere is a limit nobody can dispute, and a report that always finds something is
  a floor, not a finding.
- Record the inputs, outputs, evidence, and contract version needed to reproduce a decision.
- A proposal declined is recorded with its reason and the criterion that would reverse it; a
  decline nobody can reopen is a decision nobody can reproduce.
- A change justified by cost cites the measurement and the estimator that produced it. A figure
  read from a record is not a figure read from what ran, and the two disagree; where a later
  measurement supersedes an earlier one, the change corrects it where it was recorded rather than
  leaving two numbers for the next reader to choose between.
- A change to the specification format cites the read volume it moves — per class, from consumer
  transcripts — and the estimator that produced it; a form whose cost lands on every task is
  weighed by what every task pays.
- A proposal to add a field, a check, a channel or an agent first names what already exists for the
  need and shows why it does not suffice — read from that thing's record, never from its
  description. A mechanism's prompt or docstring is what it says it does; its returns, its outputs
  and its history are what it did, and the two disagree often enough that a proposal grounded in
  the first alone is a proposal to build a second copy of the second.
- A red suite stops the change until it is green on the change's own terms. A test anchored on
  words the change rewrote is re-anchored on the new words and never loosened to pass; a test
  asserting that something is absent is re-read whenever the words it looks for change, because
  "not found" is true of a fragment that no longer exists and proves nothing about what replaced it.

## Execution authority

The framework executes. A skill installs what a consumer's own registry authorizes and runs the
steps it declares, so a delivery hands over a project that installs and builds rather than source
alone. It was granted deliberately; widening or withdrawing it is the maintainer's.

Five bounds hold it, and giving up any of them is a proposal, never a change:

- **No agent holds a shell.** The skills run; the shipped agents do not, and
  `tests/test_agent_contract.py` is what enforces it. An agent that gained one would run outside
  the capture, where what it saw exists only in a context nobody else can open.
- **Every execution goes through `bin/run.py`,** which refuses a run under a name that already
  exists. That refusal is what replaced the older rule that a producer must not witness its own
  work: iterating is permitted because every attempt stays readable. A run narrated instead of
  captured did not happen.
- **This repository composes no command and authorizes no package.** Every command, bound and
  package name is the consumer registry's; a default shipped from here would be a stack this
  framework says it does not know. Approval of a package or a step is that registry gaining an
  entry, never an answer given in a session, which the next invocation does not have. The person
  edits their own file, or a session writes an entry the person's own words name — the package or
  the step, by name — once `bin/ask.py` has recorded those words, and commits it alone,
  pathspec-scoped, under a message citing the ask's digest. Words that name no entry approve none,
  and no agent, skill or grant writes the registry unasked.
- **Every route skill commits what its own invocation wrote, and only under bounds.** Once its
  validator passes, a skill commits the files that invocation wrote — pathspec-scoped to them, one
  commit per invocation, under a message naming the skill and the slug — and never a file it found
  pending, a sweep, a branch, a push or a rewrite. A path it would commit that holds a change the
  invocation did not make is a stop, and the commit is never widened to take it. `/adopt-scope`
  commits its own logs and measures the same way, one per step, and invokes `/analyse`, because
  writing the specification from adopted source is its route. Under a grant the person armed whose
  doors are not empty, the steps between route skills — the orchestration log, the measure, a
  stopped delivery's passed runs — are committed pathspec-scoped under `siegard <slug>: <step>`, one
  commit per step, whether or not the grant holds `commits`. A specification `/analyse` commits is
  disclosed by its ledger, its decision log and its report rather than reviewed before the commit,
  and the person reviews it after the fact. A session's own commit, made outside a skill, commits
  only under a grant the person armed holding `commits`, which `bin/grant.py --commit` accepts over
  its paths, or under the person's own words in that session — a commit word, a go-ahead naming the
  next step, or an ask `bin/ask.py` recorded verbatim; the same holds for the one write a session
  makes itself: the registry entry the bound above admits. A branch or a history rewrite is
  never a skill's or a grant's: where a grant is armed, the plugin's `PreToolUse` hook refuses it;
  outside one, a session runs one only where the person's own words in that session name it. A push
  is refused by no hook in any state. A route
  that stops commits what its own invocation wrote before the stop as work in progress —
  pathspec-scoped to those files, one commit, under `<skill> <slug>: wip <task>`, naming any run
  that ended red — so the next route opens on a clean tree and nothing the stop left is lost; the
  task's next delivery builds on it.
- **Only what a delivery is made of holds a write.** `task-implementer` and `test-author` grant
  `Write` and `Edit`; every other agent returns content and the caller writes it, and
  `tests/test_agent_contract.py` is what enforces it. The grant cannot be scoped to a path —
  `schemas/agent.json` admits tool names and nothing narrower — so a reviewer that gained one
  could edit what it flagged, and a finding nobody can disagree with is a decision wearing a
  finding's clothes. Widening it is a proposal, never a change.

## Decision authority

The framework decides. Where planning or a delivery finds a fact no specification node states, the
specification gains the statement with a decided value rather than stopping for a person
whose only move is to trigger the decision — SPEC-001 R13 is the rule, and it was granted
deliberately, after measurement showed the stop guarded a species that never occurred.

Three bounds hold it, and giving up any of them is a proposal, never a change:

- **The decision is made blind.** The context that decides never sees the task cut that surfaced the
  fact — a decision made where the cut is visible is the specification bent to fit it. A grant's
  `criterion` — one sentence of the person's own, recorded verbatim under its digest — is handed to
  the deciding context as data: it is the person's rule for breaking a tie, and it carries no cut.
- **Every decision is disclosed, and disclosure is never a gate.** The decided value lands
  in the specification and its entry in the node's decision log; a human reviews after the fact,
  and disagreement is an ordinary change. A decided fact with no log entry is invention.
- **A contradiction is never decided.** A node stating the opposite turns the route back into the
  standing stop — the scope and the specification disagreeing is the one thing only a person
  settles, and the only fact planning or a delivery finds that stops a task. A contradiction the
  person's own words state is not one: where the recorded ask a run carries states the fact a node
  contradicts, the ask is `/analyse`'s material and the node changes as any analysed change does,
  before the plan reads it.

## Recommendation authority

The framework recommends. Every handoff that hands more than one door names the one it
recommends, or says why the choice is the person's alone — SPEC-006 R2 is the rule. It was
granted deliberately, and widened after measurement showed the person asking for the
recommendation after 11 of 14 handoffs that withheld it.

A recommendation is one of two kinds, and the handoff says which. **Derived**, where a fact on
disk decides — a door its own entry point refuses, a door that breaks a rule this framework
states, a door whose work is already done, a reading paid twice. **Judged**, only where no fact
decides and the choice is one of cost or of reading the ask — by the first rung of SPEC-006's
one ladder that separates the doors.

Which route a request takes is a recommendation like any other door: derived where a fact decides
it, judged where none does, and taken under the same arming. A grant the person armed holds the
choice of route as it holds the choice of door; without one, the route is the person's to name or to
accept. The route a finding deserves stays the person's, as SPEC-006 R3 reserves it, save where a
findings policy the grant holds applies. A corrective increment over a red no change to the task's
own files answers is a door a grant may take, once per task; `/adopt-scope` is never a grant's
route.

Four bounds hold it, and giving up any of them is a proposal, never a change:

- **A recommendation carries its reason and its reversal.** The door, why it, and the fact that
  would change it; a judged one says it is a judgment, and a goal it serves is quoted from the
  ask or its intake, never supplied.
- **Three questions are never recommended over.** A contradiction between scope and specification,
  two readings of one piece of evidence, and a finding's worth are the person's — a finding's worth
  decided by the person in advance where the grant holds a findings policy, and then applied by
  class, never judged; the handoff says what decides each side, and the reviewing agents stay
  evidence-only.
- **A recommendation is taken only where the person armed it.** Under a grant the person armed with
  `/siegard-grant`, a derived recommendation is taken once `bin/door.py --check` accepts the door,
  and a judged one as the door decider returned it — reading the grant's `criterion` and nothing
  else of the grant — within the grant's budget for that initiative; each taken door is one
  `decided:` line in the run's orchestration log. Without a grant, every door is the person's: a
  derived recommendation is taken only where the person's own message names the route or says to
  proceed and every other door is excluded, and a judged one never. Whether a taken door held is a
  person's reading of the commit that followed: taken judged doors read as reverted outnumbering
  those that held is the criterion that narrows the grant back to derived ones, and a reverted
  derived one is a defect in the fact that decided it.
- **A grant's continuation reaches the project and never beyond the person's words.** Under a
  grant the person armed, the bound session's stop is not allowed for want of a named
  initiative: the grant continues over what the project holds live and what the recorded words
  still ask for, and a stop is allowed only on a stop line of a class SPEC-008 R21 holds or
  where the session records that those words are met. It opens no initiative and takes no door
  that the recorded words do not reach.
