# Siegard

Siegard is a framework for [Claude Code](https://claude.com/claude-code), shipped as a plugin. It
keeps **one written specification of what a project decided** and makes the code answer to it:
the specification is markdown a script validates, the work is planned and delivered against it,
and a trace records which file holds which decision, so a change made outside the route is found
and not trusted.

```
/analyse ──► SPECIFICATION (markdown nodes) ──► /plan-work ──► /implement-task ──► SOURCE + TESTS
                       ▲                                                                │
                       └──────────────── /review-change · /reconcile ◄─── trace ◄───────┘
```

## What it gives a project

- **A specification that refuses what does not hold together.** Five classes of node — Domain
  Model, Rule, Scenario, Contract, Architecture Constraint — recorded as markdown and checked by
  `spec.py`. A node carries no status.
- **A plan whose every task names the nodes it implements.** `/siegard:plan-work` cuts a stated
  scope into tasks, and the plan is validated against the specification before any code is written.
- **Delivery that proves itself.** `/siegard:implement-task` writes the source and the tests that
  prove it, and runs the steps your own registry declares until the project builds and its suite
  passes. Every execution is captured through `bin/run.py`; no agent holds a shell.
- **Judgments made by a context that did not write the thing.** `/siegard:review-change` and
  `/siegard:reconcile` delegate to separate agents and save what they return verbatim.
- **A trace.** `siegard-trace.json` binds each node to the files that hold its fact, pinned with
  SHA-256 digests. `trace.py --check` reports a file that changed without a rebind, and
  `/siegard:reconcile` re-reads it.
- **A way in for code that already exists.** `/siegard:survey`, `/siegard:analyse` and
  `/siegard:reconcile` adopt source no delivery wrote, one context at a time.
- **One authority for going on: your grant.** `/siegard:siegard-grant` records what you grant
  for the project, until you clear it with `/siegard:siegard-grant --clear` (or `--slug` to limit
  it to one initiative). With a grant armed, the session you armed it in goes on by itself: you
  ask for the work in your own words, and at each stop the plugin's `Stop` hook reads the next step
  the initiative takes (`deliver.py --next`) and the grant decides it — a door its own check leaves
  alone is taken, a choice of cost goes to a decider that reads only your `--criterion`, within
  `--budget` judged doors per initiative, and a choice that is yours stays yours. The grant takes
  the doors you name (all five — `analyse`, `plan-work`, `implement-task`, `review-change`,
  `reconcile` — unless `--doors` narrows them), the route of a request that names none where
  `analyse` or `plan-work` is among them, the commits (`--commits`; the steps between routes — the
  log, the measure — commit under any grant with doors), the closing of an initiative once
  everything in it is delivered, proven and reviewed (`--close`, your words being the reason), and,
  with `--correct contradicts`, one corrective increment per contradicting finding of the run's first review, where the correction offers one way and changes neither the specification nor a binding. It stops where
  nothing is left, where a stop is classed, where it does not hold the door, or after the same
  answer four times running, which pauses it until your next message. A contradiction, two
  readings of one piece of evidence, a finding's worth without a policy, a standard,
  `siegard.json`, `CLAUDE.md`, a credential, a push and a branch stay yours. Without a grant,
  every next step is yours to choose.
- **A route skill commits what its own invocation wrote; a session commits anything else only
  under your own words in that session.** `/analyse`, `/plan-work`, `/implement-task`,
  `/review-change` and `/reconcile` commit, once their validator passes, the roots they held clean
  before their first write, and stop on a root holding a change they did not make. For any other
  commit, say "commit", say to proceed with a named next step (which covers the one commit that
  step needs before it runs, never a push), or state the whole route end to end in your ask. A
  summary of an earlier context is not an authorization: after a compaction, a resumed route reads
  your recorded words back (`bin/ask.py --read`) or asks again before its next commit. Each commit
  is pathspec-scoped, one per invocation — never a branch, a push, a stash or a rewrite.
- **A question about where the project stands is answered from disk.** Ask it, and the session
  runs `/siegard:siegard-status` (the whole project) or `/siegard:siegard-progress` (one
  initiative) rather than recalling the conversation; the framework's version is the one the
  rules' first line states.
- **A decision is handed to you rendered, short, and with its recommendation first.** `bin/handoff.py --render` prints it from a record; the state it opens with is a script's line, never the session's — `bin/handoff.py --prepare` writes it, with each next door already checked, and `--render` refuses a state that no longer matches its script; the full report stays on disk, and telemetry's `handoff_form` (`siegard-telemetry/17`) counts how many handed decisions ran long, opened in framework words or carried no recommendation. `bin/door.py --check` tells, before a door is handed, whether its own entry point would refuse it. For a running count without asking, ask `/siegard:siegard-config` to set the status line: `bin/progress.py --install` writes `statusLine` into the project's `.claude/settings.local.json` with this machine's absolute path, merged with what the file holds — one line, read from disk, empty outside a Siegard project. A plugin update leaves the entry on the earlier version and the line says so; run the step again. `--uninstall` removes it. `bin/door.py --check commit` tells, before a delivery is committed, whether its log closed on a stop line or a red run went unanswered. `bin/ask.py --record` keeps the words you authorized with, verbatim under a digest, so a session resumed after a compaction reads them back with `--read` instead of asking again.
- **The message a session stops on is checked as it is handed.** In a project with no armed goal, the plugin's `Stop` hook holds it to `bin/handoff.py --check` and records the result outside the tree, in `<git-common-dir>/siegard/handoff-checks.jsonl`; telemetry counts it under `handoff_form.stop_checks` (`siegard-telemetry/18`). It only measures by default; `SIEGARD_HANDOFF_STOP=enforce` in the project's settings `env` blocks a violating stop once and allows the next. A session that starts under a different plugin version than an armed goal began under is told so in one line.
- **A report opens with what needs you, and a finding stops nothing.** Its first lines are what
  must be done before a named step runs, what you alone decide, and what it suggests and why — in
  plain words. A review's findings are evidence for you to route; only a stop the skill's own file
  names ends a run.

A project that placed an earlier release's rules at its root as `CLAUDE.md` hears about it: the
first thing every skill runs is `project.py`, and where the root file carries a Siegard marker
line it prints one `rules:` line asking for the Siegard portion to be removed, keeping anything
the project added. Hooks are what carry the rules, so a session with hooks disabled runs the
skills without them.

One file does ship for the project root, and a person copies it: `siegard-clean-zone-identifiers.sh`,
a command no skill invokes. It removes every `<name>:Zone.Identifier` file from the root down —
what Windows leaves under WSL when material is copied in — printing each removal; `--dry-run`
prints without removing.

### 5. Declare the project

```
/siegard:siegard-config
```

writes `siegard.json` — the specification root, targets, work and delivery roots, and the
standard each target follows. Commit `siegard.json` and `.claude/settings.json`: those two
make the install reproducible for everyone on the project. Ask it to set the status line too, and it writes `.claude/settings.local.json`, which stays uncommitted: the path it holds is your machine's.

What else the file declares, and what each declaration changes, is `schemas/project.json`'s to
say; three of its fields are worth deciding before any work starts:

- **`standard`, one registry per target.** `/siegard:siegard-standard` writes a target's registry
  from the project's own configuration; a project with more than one target declares `standard`
  keyed by target. This repository's `src/standards/` holds worked registries that do not ship —
  read them in a clone, as with `tools/` below. Every delivery record pins the registry it was
  delivered under, and `deliver.py --outstanding` — so `/siegard:siegard-status`,
  `/siegard:siegard-progress` and a grant's run — lists every record pinning none, or
  another than the one `siegard.json` declares for its target. Declared late, a registry leaves
  every record delivered before it on that list for good: a fact, never a refusal.
- **`tests`, per target.** Declare which files are a target's tests before the first survey:
  a declared test is never read as source, and `--untraced` counts it `uncertified` until a
  certification names it.
- **`edits_freely`**, for a target whose bytes change without a task — what it holds back from
  `trace.py --check`, and what answers it instead (`/siegard:check-source`), is in the schema.

### 6. Verify

- `/plugin` → **Installed** lists `siegard` at the current version.
- `/siegard:siegard-status` runs with no `rules:` line — no copy of the rules sits at the root.
- Skills are invoked as `/siegard:<name>`; the bare form (`/analyse`, `/plan-work`, …) also works
  where no other plugin claims the name.
- Five skills are closed to the model and run only when you type them: `siegard-config`,
  `siegard-archive`, `clarify-request`, `enrich-request` and `siegard-grant`.
  A skill that needs one of them hands you the invocation ready to paste.

`/siegard:clarify-request <your request>` makes a request precise before anything acts on it. Given a
request in your own words, it reads the conversation and the project to settle what "this", "the
standard" or "the plan above" points at — an earlier message entering quoted and named as yours or
the assistant's, a recommendation you never took staying an option — asks you only the decisions
that are yours — at most twice — and hands back one instruction
held to `schemas/clarified-request.json`: a mode (`ANALYZE`, `PLAN`, `OPERATE`, `IMPLEMENT`,
`IMPLEMENT_AND_VALIDATE`), the task, and every reading it took without asking listed under
`ASSUMPTIONS`. An instruction that only reads or plans (`ANALYZE`, `PLAN`) it then carries out in
the same turn, by reading only, the result following the instruction; any other — one that runs a
command, calls something or changes the project — you send yourself, or say what to change. It
does not rewrite a request that is already a skill invocation.

## Adopting an existing project

A project whose code was written before Siegard is adopted, never re-delivered. One context at a
time, after steps 1–6 above:

1. **Measure the start, and sort the tree.** `python3 -B <plugin>/bin/trace.py --untraced
   <target-source-root>` lists every tracked file no binding names. Before an adoption every
   file is `unsurveyed`, except the declared tests, which are `uncertified`. Decide each one's
   place before the first survey: a context's source, or outside — configuration, wiring, a
   submodule — named with the adoption of the context it borders.
2. **`/siegard:survey`** over the context's source, cut into areas you name. One surveyor per
   area reads the code — never its documentation or comments — and returns material: every
   observable behavior, every refusal with its answer, the closed vocabularies, what upstream
   imposes, each fact beside the path it was read at. The material lands under
   `siegard-survey/<slug>/`, held to `schemas/survey.json`.
3. **`/siegard:analyse`** over that material. Beside the nodes it writes a ledger saying where
   every fact line went — a node, or a stated reason none holds it — and `trace.py --ledger`
   refuses a ledger short one fact. Its report hands the adoption invocation ready to fill. The
   ledger lives while its material is in use: the adoption's commit removes it, and an analysis
   over other material removes it in the commit that leaves no line open.
4. **`/siegard:reconcile` as an adoption** over the ledger, with the files to keep out of the
   judgment (configuration, wiring) named as outside. Each file's judge reads the candidates that
   file's own facts reached; each cleared node is bound to the files that hold its fact; the
   first adoption writes `siegard-trace.json`. Tests you know assert a node's own condition may
   be offered as certifications in the same run. The judges run in waves of at most twenty, the
   harness's ceiling on agents running at once, and a wave ends when `trace.py --save-returns`
   prints `0 pending` for it. A launch the harness refuses anyway is a wave cut too wide: the
   report hands `trace.py --stage … --concurrency <fewer>` ready to run again.
5. **Read what it hands back.** A candidate no file holds, a `contradicts` and an `unstated`
   finding all go back to `/siegard:analyse`. A `restates` finding is a comment saying a node's
   fact: remove every comment the file carries, not only the one cited, and reconcile the file
   again.
6. **Then the documentation**, as an ordinary `/siegard:analyse` increment over the adopted
   specification. What it corrects surfaces as drift, and a behavior the business wants changed is
   a corrective increment of `/siegard:plan-work`.
7. **And the tests, where the target declares them.** `/siegard:survey` in its tests form reads
   the declared tests instead of the source and writes intent material, held to
   `schemas/intent.json`: what the source should do, each fact beside the test it was read at and
   the source file it governs. `/siegard:analyse` writes its ledger as in step 3, and the adoption
   over that ledger judges each governed file against the nodes its own facts reached — never
   every candidate on every file, and never the tests themselves.

Steps 2–4 run as one under `/siegard:adopt-scope`, given an ask in your own words naming the
context, its areas and what stays outside: it invokes the three, commits after each with a
pathspec, and reports every decision, finding and count for you to review afterwards; you invoke
it once per context, since an adoption is never a grant's route.

The adoption is complete when `--untraced` shows no `unsurveyed` file and `--convergence` no
`unreached` node; `/siegard:siegard-status` prints both. Nothing waits for it: new work may start
before, and the first review that reaches an unsurveyed file pays for it.

## When an update arrives

After `/reload-plugins`, the skills, the rules and the hooks are the new version together: the
rules travel inside the plugin, and the next session or agent start places the current ones.
Nothing at the project root needs to change.

A record already on disk is read as the contract it names. A reconciliation record keeps its
`siegard-reconcile/<n>` and a telemetry report its `siegard-telemetry/<n>`; neither is rewritten
to the newer shape, and a field a newer version adds is absent from an older record, which is not
a count of zero. Where a newer version counts a figure differently, its schema says which earlier
figures it is not comparable to: under `siegard-telemetry/12` a repeated agent is the same prompt
handed to the same agent type, and an `/11` report's repeats — the same description — are not
that count. A report run from inside a linked git worktree counts that worktree's sessions alone
and names it under `harness.worktree`.

### Across a major

A major changes something a consumer's own files hold, and says so in its version: the files a
consumer already has stop satisfying the contract, and the plugin refuses them rather than
reading them differently. The rewrite that brings them across is a tool in this repository's
`tools/`, which the plugin does not carry — clone this repository and run it from there, once
per project, over the project's own files.

**7.0.0 — the grant holds for every session.** Before 7.0.0 a grant was bound to the one
session that armed it or that the person last typed in, and every other session's stop went
unanswered. From 7.0.0 the grant record `grant-armed/3` holds the authorization alone and is
written once, at arming; each session keeps its own turn, pause, answer count and reach beside it,
under `.git/siegard/grant-session/`, and the plugin's `Stop` hook answers every session's stop.
Two sessions are never continued over the same door and task at once: the second is allowed with
class `claimed-elsewhere` until the first invokes the door or stops. A `grant-armed/2` record is
not carried across: at the first session start the plugin ends it in the ended log as `contract`
and says so in one line, and `/siegard:siegard-grant` arms a new one. No rewrite tool is needed:
re-arming is the migration.

**6.0.0 — the grant is the one authority.** A grant armed before 6.0.0 held `commits` as a
filter; from 6.0.0 it is the authorization, and the session you arm it in goes on by itself from
the work you ask for. A grant record of the earlier contract is not carried across: at the first
session start the plugin ends it in the ended log as `contract`, says so in one line, and
`/siegard:siegard-grant` arms a new one — the words it recorded were given for less. A goal armed
through the framework is ended the same way, as `major`. `/siegard-goal` and `/deliver-scope` no
longer exist: arm a grant and ask for the work; without a grant, every next step is yours to
choose. `--routes` is no clause any more: a grant whose doors hold `analyse` or `plan-work` routes
a request that names none. Orchestration logs and commits named `deliver-scope <slug>:` stay as
history and are read as such; from 6.0.0 the steps between routes commit as `siegard <slug>:`. No
rewrite tool is needed: re-arming is the migration. A telemetry report written from 6.0.0 is
`siegard-telemetry/20`, and its commit authorizations count `grant` apart.

**5.0.0 — one decision log beside each node.** Before 5.0.0 a specification held a single
`decision-log.md` at its root, each entry naming the file it filled under `location`. From 5.0.0
the log is `<slug>.log.md` beside the node it discloses, an entry names only its `field`, an
entry is written by `spec.py --decide` and never by hand, and the derived
`projections/decisions-by-node.md` no longer exists. A project still holding the root log has it
reported as a file that computes to no identity, which is the sign the rewrite has not run.

To migrate a project:

1. Update the plugin to 5.0.2 or later, so `spec.py` is the version that reads the new logs.
2. Commit or stash what the working tree holds. The rewrite touches only the specification
   root; a commit of that path keeps the rest of the tree out of it.
3. Preview it, then run it, from a clone of this repository:

   ```sh
   python3 tools/migrate_decision_log.py --dry-run <project>/<specification-root>
   python3 tools/migrate_decision_log.py <project>/<specification-root>
   ```

   It reads every YAML block of the root log, not only the first, groups the entries by
   `location`, writes one log per node, refuses unless the entries written equal the entries
   read, removes the root log and the projection, and runs `spec.py` over the root.
4. If it refuses an entry as not YAML, it names the lines: usually a colon inside an unquoted
   scalar. Quote the value, or turn it into a `|-` block with the text unchanged, and rerun.
   Nothing is written until every entry parses.
5. If `spec.py` then reports a log beside no node, a node left the specification without its
   decisions being retired; append the retirement with `spec.py --decide <identity> <root>` —
   a decision about where the fact went is the project's, and the tool makes none.
6. Run `spec.py --project <specification-root>` and commit the specification root in one commit.

A telemetry report written before 5.0.0 is the count it was and is read as such; the first
report written after it is `siegard-telemetry/8`, and its decision figures are not comparable
to a `/7` report's over the same window.

## For maintainers: what publishes a version

The consumer's update check compares the version in the installed plugin's manifest against the
one on this repository's default branch. A release is therefore: bump the version in
`src/claude/.claude-plugin/plugin.json`, `dist/.claude/.claude-plugin/plugin.json` and the
marker line of `src/claude/hooks/rules.md` (the suite refuses a mismatch among the three), assemble
`dist/`, run `python3 -m pytest`, and land it on `main`. No bump, no update.

Assembling `dist/` is two copies, and the suite refuses a release missing either:
`src/claude/` to `dist/.claude/` (a byte-for-byte copy, `__pycache__` left out), and what
`src/consumer/` authors for the consumer's root to `dist/`, beside the plugin.

```sh
rsync -a --delete --exclude '__pycache__' src/claude/ dist/.claude/
cp src/consumer/* dist/
```

A major is a version whose contract a persisted record no longer satisfies, and it ships with the
rewrite a consumer runs once, under `tools/` — outside `src/claude/`, so no assembly distributes it.
The consumer's sequence is fixed: update the plugin, run the migration from this repository against
the project root, run `deliver.py --check` over every delivery root and `plan.py --check` over every
plan, and land the rewrite as one commit. Between the update and the migration every root reads as
broken, so the two happen in one sitting. 4.0.0 is `tools/migrate_delivery_targets.py`: every
delivery record gains `target`, the key of `siegard.json`'s `targets` its paths are anchored at.
