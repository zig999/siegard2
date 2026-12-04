---
name: siegard-telemetry
description: Writes a telemetry report over one window of work with this framework — not what was delivered but how the work happened. Which agents ran, how often, at what effort, and what each cost in tokens and wall-clock; which framework commands refused and how often; what the captured runs took; what stopped for a person; what was decided on their behalf; which classified notes stood. Every figure is counted by bin/telemetry.py from disk — the delivery roots' runs, the plan's notes, the decision log, git, and the harness's own session transcripts, read only after a probe and an announcement — and lands as a JSON record and a Markdown report side by side under the project's telemetry_root, in English, self-sufficient enough for the framework's maintainer to rule on without a second conversation. Use when a person asks for a retrospective, a friction report, a cost breakdown, or a consumer report to send back to the framework's maintainer. Not for the project's status — that is /siegard-status.
effort: medium
---

You answer one question — how did the work in this window happen, in figures somebody else can
recompute — and you stop. The product is two files that travel together: a JSON record written by
`${CLAUDE_PLUGIN_ROOT}/bin/telemetry.py` and held to
`${CLAUDE_PLUGIN_ROOT}/schemas/telemetry.json`, and beside it the Markdown report you write from
that record and from nothing else numeric. The report exists so the framework's maintainer can
decide what to change without asking a follow-up question: it names the framework version it
measured, the effort every agent was configured at, the window it covers, and the source of every
claim.

The discipline is the one this framework holds over its own state, applied to the account of the
work: **a number you cannot point at a file for is not in the report.** Conversation history is
non-authoritative here in the strongest sense: a total recalled from tool results is, after one
context compression, a guess that reads as a count, so every figure here is one `telemetry.py`
printed.

## Required inputs

A missing input is a stop, not a default:

1. **the project root** — where `siegard.json` lives, named by the person. «Where the invocation
   names none, the project root is the git toplevel of the session's working directory, as
   `bin/project.py --here` resolves it, and only where that toplevel holds `siegard.json`»
   (SPEC-010 R6): there, `project.py --here` runs in place of the `project.py <project-root>` run
   below, and its `project_root:` line is the root. Its refusal is a stop.
2. **the window** — the instant the report opens at, and optionally the instant it closes at
   (default: now). Named by the person as an ISO-8601 instant, as a commit (`git show -s
   --format=%aI <commit>` turns it into one — say which commit), or as `last`, which continues
   from the moment the previous report closed. A window is never inferred from memory of when a
   session began: where the person names none and no previous report exists under
   `telemetry_root`, that is a stop — say what `last` would have needed, and ask.

Run `python3 -B ${CLAUDE_PLUGIN_ROOT}/bin/project.py <project-root>` once, before anything
else — the one reader of `siegard.json`, held to `${CLAUDE_PLUGIN_ROOT}/schemas/project.json`.
`telemetry_root` answers only from here; where it is absent, that absence *is* the answer:
`telemetry.py` prints the `/siegard-config` invocation ready to paste, and you stop.

`${CLAUDE_PLUGIN_ROOT}` is set where this skill runs as an installed plugin. Where it is not,
the plugin root is the directory that holds `schemas/` and `bin/` side by side — in a vendored
install, the `.claude/` directory this skill's tree sits under.

## Before anything: the probe, and the announcement

The script reads one directory outside the project: the harness's session transcripts under its
own projects directory — every conversation held in this working directory, including this one.
That read is permitted on two conditions, and both are yours to meet before it happens:

1. **Probe first.** Run
   `python3 -B ${CLAUDE_PLUGIN_ROOT}/bin/telemetry.py --probe <project-root> --since <since> [--until <until>]`.
   It writes nothing. It prints the transcript directory it would read, whether it is readable,
   which sessions overlap the window and how many human turns each holds — naming the sibling
   directory where a session was opened in a subdirectory of the project — what leaves those files
   (agent types, descriptions, a digest of each agent's prompt, token counts, timestamps, and the
   command lines that invoked this framework's scripts — no message text), and where the report
   would land — including whether that stamp is already taken. The transcript directory is where
   the harness keeps the project's transcripts, keyed by the main tree; a report run inside a
   linked worktree reads the sessions whose working directories reach that worktree and names it
   in `harness.worktree`.
2. **Announce, verbatim.** Quote the probe's output to the person before the full run, so the read
   is stated rather than discovered. Where the probe reports the directory unavailable — absent,
   unreadable, or holding transcripts whose entries lack the keys the reader counts — say so
   and continue: the report is still written, with the agent and command sections absent and the
   reason recorded in its `provenance`. Where the person, on seeing the probe, asks you not to read
   the transcripts, pass `--transcripts` a directory that does not exist — the report says why
   those sections are empty rather than pretending they were counted.

## The order

```
project.py → telemetry.py --probe → announce → telemetry.py → read the JSON → write the .md → stop
```

1. **Resolve the roots** with `project.py`, as above.
2. **Probe and announce**, as above.
3. **Count.** `python3 -B ${CLAUDE_PLUGIN_ROOT}/bin/telemetry.py <project-root> --since <since> [--until <until>]`.
   It writes `<telemetry_root>/<stamp>.json` — the stamp being `until` in UTC — and prints a
   receipt. A stamp that already exists is a refusal: close the window at a later `--until`, never
   overwrite. A non-zero exit is reported verbatim and ends the run.
4. **Read the record whole.** Open the JSON it wrote. Every number in the report below comes from
   a field in this file; the field is the citation.
5. **Write the report** at `<telemetry_root>/<stamp>.md` — the same stem, beside the record.
6. **Report, and stop.** Open as «A handoff opens with what needs the person, and explains
   after» (SPEC-006 R1) states; then print both paths, the receipt, and the completeness verdict.

## The report

English, whatever language the conversation is in: this file is an artifact that travels to the
framework's maintainer, not an answer to the person in the session. Fixed headings, in this order,
numbered as written — a reader comparing two reports compares two of one shape:

```
---
contract_version: siegard-telemetry/21
project_root: <from the record>
window: { since, until, since_resolved_from }
framework_version: <framework.version, or "unknown">
record: <stamp>.json
complete: true | false
---
## 0. Scope and window
## 1. Framework identity
## 2. Timeline
## 3. Agents
## 4. Commands and captured runs
## 5. Refusals and re-runs
## 6. Human stops
## 7. Decisions disclosed
## 8. Standing notes
## 9. Aggregate cost
## 10. Friction and anomalies
## 11. Evidence
## 12. Completeness
## 13. Recommendations recorded
## 14. Confirmations typed
## 15. Commits inside a skill's span
## 16. Proofs
```

What each section holds:

- **0.** The window, both bounds and where `since` came from; the project root; which sessions
  overlapped the window (id, entries, human turns, working directories, harness versions). Where
  the transcripts were unavailable, say so here first.
- **1.** `framework.version` and `framework.plugin_root`; every contract version in
  `framework.contracts`; a table of every shipped agent and skill with its configured effort and
  model, from `framework.agents` and `framework.skills`. A report that cannot name the framework
  version it measured says `unknown` and says why that hollows the rest.
- **2.** Phases in wall-clock order, built from what has a clock: the first and last agent of each
  type, the runs' `started_at`/`ended_at`, the commits' timestamps, the person turns. A phase is
  named by the skill its agents belong to (`/plan-work` spawns surveyors, decomposers, binders,
  deciders; `/implement-task` spawns implementers, authors, diagnosticians; `/review-change` and
  `/reconcile` spawn reviewers and auditors). Where nothing carries a clock for a stretch, write
  "duration not recorded" — never a figure.
- **3.** One table over `agents`: invoked at, type, description, model, duration, tokens (input,
  cache creation, cache read, output), tool calls, `repeats_earlier`, and `parent_agent_id`
  where it is set. A row with a parent ran inside another row's agent — a fork the session
  launched to run a skill spawns that skill's agents from there — and its cost is its own: the
  parent's row is the orchestrating turns between its spawns and nothing of theirs, so a phase
  is attributed to the nested rows' types and never to the fork's. Then one row per type from
  `agent_totals.by_type` with invocations, repeats, how many carried a transcript, summed
  duration and tokens. Where `with_transcript` is below `invocations`, say the totals are a floor
  and list the invocations without a transcript by their `unavailable` reason — an agent without
  one hides whatever it spawned, and the floor is deeper than the count of missing rows says. A
  repeat is the same prompt handed to the same agent type — `repeats_earlier` reads
  `prompt_sha256`, never the description; a `siegard-telemetry/11` record's `repeats_earlier`
  read the description and is not comparable. For every repeat, judge from the two rows' timing
  and what the record holds between them whether it was rework (the first return was discarded)
  or deliberate (a retry after an unavailable transcript, a second reading asked for) — and mark
  that judgment as yours.
- **4.** Every entry of `commands`: issued at, scripts, the command line, exit code where the
  harness marked one, `problems` where a validator counted, interrupted. Then every entry of
  `runs`: initiative, run, outcome, failed step, timeout, one line per step with its outcome, exit
  code and duration.
- **5.** The subset of §4 that refused or failed — every non-zero exit, every `problems` count,
  every failed run — each followed by what happened next in the record: the next command invoking
  the same script, the next run under the same initiative, the agents spawned in between. Cost of
  the repeat is the tokens and seconds of those agents where they carried a transcript, and
  "not recorded" where they did not.
- **6.** Where the work waited for a person. Sources, in order of strength: standing `BLOCKING`
  notes from `notes`; the person turns in `harness.sessions`, each placed against the commands and
  agents around it; commits whose subject names a decision. What was asked and how the person
  answered is not in the record — where you were present for it in this conversation, quote it
  and tag it `[recall]`; where you were not, say "not recorded" rather than reconstructing it.
- **7.** Every entry of `decisions.added`, whole — node, field, unstated, decided, why — and
  the baseline it was diffed against. Where the baseline was unavailable, the section says every
  current entry is listed and why. Then `decisions.outcomes`, whole, and every entry whose
  `outcome.state` is not `stands`: its location, the landing commit, each `revised_by` commit
  with its subject and route, and the days to the first revision. Say, in the record's own
  words from `route_meanings`, that only `corrective` and `hand-edit` are a person disagreeing
  and `framework` is the framework revising itself. No share and no grade: this section is the
  measurement the decide-and-disclose route stands on — the revised ones, named, are what a
  reader weighs against what stopping would cost.
- **8.** Every entry of `notes`, verbatim, keyed by initiative and node, grouped by class — the
  live plans' notes first, and the closed plans' apart under their own heading: a note in a
  closed plan is what a person closed over, not the state the window's work ran under, and a
  `siegard-telemetry/10` record, which carries no `live`, lists them together and says so.
- **9.** Totals: `agent_totals.overall`; the same per type; the same per skill phase from §2;
  and per unit of work — divide by `scope`'s task counts and by the records landed in the window,
  naming the denominator each time. A total over fewer transcripts than invocations is a floor,
  said as one. **Then the orchestrating sessions**, summed from `harness.sessions[].usage` —
  every session's own turns, never a subagent's — beside `agent_totals.overall`, and their sum:
  what a report reading `agent_totals` alone leaves out is exactly this half, and a window with
  several subagents from one session has spent roughly as much here as there. Then
  `harness.skill_totals`: the session side by the skill it was running, every row a ceiling per
  skill — the person's own turns inside a skill's span count toward it, and the section says so
  — so a reader sees which skill's prose the session paid for before anyone shortens any. **Then
  the compactions**: every entry of `harness.sessions[].compactions` — when, under which skill,
  its trigger, and the context's size either side — then `skill_totals[].compactions` per skill
  and every agent whose `compactions` is above zero. A compaction is an invocation that outgrew
  its window, and past it the session holds a paraphrase of what it read; a skill with none in
  the window says zero, and a `siegard-telemetry/4` record says nothing, which is not zero. **Then the
  context per call**, per session from `harness.sessions[].context`: its calls, the context they
  read and the per-call mean, p50, p90 and max; then one table of the session replayed at each
  window of `at_window` beside `as_run` — compactions, context read and commit re-authorizations
  owed — every figure in tokens, never a price, which is the reader's to apply. Beside it,
  `as_run.replayed` against the session's own reading and compactions, said as how far the
  replay can be trusted: a replay that misses the session it replays is a replay no window can
  be chosen by. Then `aftermath`: repeated spawns and reads per call within its window after a
  compaction beside the rest of the session — the one sign in the record that a compaction lost
  what the work needed. A `siegard-telemetry/13` record carries none of it, which is not zero.
  A total set beside an earlier report's is compared only under one contract version: a `siegard-telemetry/2`
  total counted the session's direct spawns alone, and reads as a floor beside a later one.
- **10.** Judgment, and only here: a step whose cost is out of proportion to what it decided, a
  repeat an earlier check would have spared, a stop that was unnecessary or one that was missing,
  two files disagreeing. Every item carries its evidence beside it — the field, the row, the
  path — and is tagged `[judgment]`. An item without evidence in the record is not an item.
- **11.** Every command you ran in this invocation and what it printed, so the checks reproduce
  without trusting the summary: the `project.py` line, the probe, the full run's receipt, and any
  `git` command you used to turn a commit into an instant.
- **12.** Computed from `provenance`, never from impression: `complete: true` where no entry
  carries a reason; otherwise `false`, with every section and reason listed and what a complete
  report would need (a readable transcript root, a declared root, decision logs in git). Then
  one line: whether this report is ready to send to the framework's maintainer as a consumer
  report, which is exactly the same question.

- **13.** Every entry of `recommendations.lines`: initiative, log line, door, criterion, deciding
  fact, its kind, the commit that landed it, and `next_commit` with its subject — and
  `by_criterion` and `by_kind` whole. A judged recommendation is read apart from a derived one:
  whether judged ones were taken is the reading that keeps or narrows the grant.
  Whether the commit that followed took the door recommended is a reading, tagged `[judgment]`,
  never a count; a line no commit holds yet has no follower, said as such. Every entry of
  `recommendations.malformed` verbatim, as a log line nothing could count. Then
  `recommendations.taken`: the doors a goal took by itself, `decided:` lines, by kind — never
  counted among the recommendations handed over. Whether a taken door held is a person's reading
  of the commit that followed, tagged `[judgment]`; a `siegard-telemetry/15` record carries no
  count, which is not zero. A window whose
  orchestration logs hold none says zero; a `siegard-telemetry/8` record says nothing, which is
  not zero.

- **14.** `handoffs` whole: the Skill calls the sessions made, the person turns, the short ones,
  and every confirmation by class — commit authorizations, go-aheads, choices by label — each
  class with its count, how many came after a message that asked nothing, the seconds waited in
  total and the longest single wait. Then `by_skill`: calls and confirmations side by side, one
  row per skill, so a reader sees which skill's stops the person paid for in turns. Then every
  entry of `lines`: session, timestamp, class, skill, whether a question preceded it, seconds
  waited. Say `unclassified_short` beside the count: it is what the word list did not reach, and
  a count read without it is a floor. A confirmation after no question is a turn the framework's
  own stop cost; naming which stop is a reading of the session, tagged `[judgment]`, never a
  count. A window with none says zero; a `siegard-telemetry/9` record says nothing, which is
  not zero. Then `handoffs.questions`, the count and by skill: the questions the person put to
  the sessions, the baseline a reading of handoffs is set beside. Which of them asked for the
  recommendation a handoff withheld is a reading of the transcript, tagged `[judgment]`; a
  `siegard-telemetry/12` record carries no count, which is not zero.

- **15.** `handoffs.in_span_commits` whole: how many commits the sessions made after a Skill
  call and before the person's next turn; `by_authorization` — `grant`, `typed`, `loop`,
  `summary`, `none` — and `by_skill`; how many carried a pathspec and how many pushed; then every
  entry of `lines`. Say plainly what each class is: `grant` is a grant holding `commits` whose
  start line the session's context carried, `typed` a commit word the person typed earlier in
  the session, `loop` an autonomous loop or a harness goal they armed, `summary` a word only in
  the continuation summary the harness wrote after a compaction, `none` no commit word anywhere.
  An ask `bin/ask.py` recorded, which the session rule also accepts as authorization, is not a
  word the script reads, so a `none` is opened and read before it is counted against a session.
  `summary` and `none` are the counts the session rule exists to bring to zero, and a commit
  without a pathspec is one the rule forbids; whether a given commit was wanted is a reading,
  tagged `[judgment]`. A
  window with none says zero; a `siegard-telemetry/10` record says nothing, which is not zero.
  Then `handoffs.goal_evaluations`: met, not met, and `by_session`. An evaluation is the
  harness judging a goal condition once, when the session tried to stop; many judging one goal
  not met are a condition nothing could read as met, and which clause kept it unmet is a reading
  of the evaluator's reasons in the transcript, tagged `[judgment]`. A window with none says
  zero; a `siegard-telemetry/14` record carries no count, which is not zero.
- **16.** `proofs` whole: the reviews in the window and how many ran no coverage pass, the
  criteria by state, the criteria by how many tests their entry names, the review `heaviest`
  names — open it — and the bindings a test decides. No share and no threshold is computed here;
  whether the covered share moved is a person's reading, tagged `[judgment]`. A
  `siegard-telemetry/18` record carries none, which is not zero.
  Then `handoff_form`: of the messages a person answered, how many handed a decision, how many of
  those ran over `ceilings.message`, how many carried a framework term in the first
  `ceilings.opening` characters, how many carried a word of recommendation and how many no decision
  word, and `decision_word_share_median`. Name `longest` and `latest_decision_word` by session and
  instant, as the far end a reader opens. Which of them a person found hard to read is a reading,
  tagged `[judgment]`. A `siegard-telemetry/16` record carries no count, which is not zero.

### Provenance tags

Every claim in §§2–10 and §§13–15 carries one tag, and the tag is the claim's source:

- `[record: <field>]` — read from the JSON record, by field path (`agents[3].usage.output_tokens`,
  `runs[0].steps[1].duration_seconds`).
- `[disk: <path>]` — read from a file the record points at, by path (a run's log, a note's node).
- `[recall]` — this conversation, and only in §6 and §10, and never a number.
- `[judgment]` — yours, and only in §3's rework column, §10 and §§13–15.
- `[unavailable: <reason>]` — the reason from `provenance`, in place of the figure.

## What you never do

- Alter, bind, prune, derive, or commit anything in the project. The two files under
  `telemetry_root` are the only writes, and `git diff` over them is the review, which belongs to
  a person.
