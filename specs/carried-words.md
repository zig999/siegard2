---
id: "SPEC-010"
title: The person's words, carried
status: proposed
contract_version: spec/1
---

# The person's words, carried

## Scope

This specification fixes how the person's own words cross two boundaries a session cannot carry
them over by itself: a compaction, after which the session holds a summary of what was said
rather than what was said; and a sibling project, whose session is another context the words must
be handed to. It binds `bin/ask.py`, `bin/relay.py`, and the session rules that read what they
write. And it fixes the one choice the person makes before saying anything: the project a skill
runs over, named in the invocation or chosen by opening the session in it. That binds
`bin/project.py --here` and every shipped skill that takes the project root as an input. Last,
it fixes which acts on the repository the person's words alone open — a push, a branch, a history
rewrite — and which files no session writes by hand, and it binds the plugin's `PreToolUse` hook,
`hooks/bounds.py`, that refuses both where a script can tell.

Grounds for R6, read from consumer transcripts on 2026-11-07: of the invocations of the skills
that take a project root, `/siegard-status` ran 24 times and `/siegard-progress` 6 times with no
argument at all, and `/deliver-scope`, `/siegard-telemetry`, `/siegard-standard` and
`/siegard-config` were invoked in prose naming no root; every `/siegard-status` read ran
`project.py` over the working directory without asking. The skills' own text said "named by the
human; inferred rather than named, its absence is a stop", which reads both ways, while
`/siegard-goal` already stated the working directory's git toplevel as the root none names.

Grounds, as the maintainer relayed them on 2026-10-31 and not yet read from transcripts here:
commit authorizations were asked for again and again — after a compaction, because the session
rules make a resumed route re-authorize and "a summary of an earlier context is not an
authorization", and once right after the person had written "comits estão autorizados"; the
operator wrote standing authorizations by hand into long pasted prompts. Separately, the operator
relayed prompts between sibling projects' sessions by copy and paste 11 times, once into the wrong
project, and a ready command saved under `/tmp` was gone when it was needed.

### Decided elsewhere, deliberately not restated here

- What authorizes a commit, and which commit a word covers — the session rules
  (`src/claude/hooks/rules.md`) and this repository's `CLAUDE.md`.
- An objective a goal carries by path and digest — `specs/goal.md` (SPEC-008 R6), whose file
  form this one follows.
- What a run that stopped may still commit — `specs/goal.md` (SPEC-008 R18).

## Definitions

- **Ask** — the person's own words, given in a session, that authorize what the session does next.
- **Recorded ask** — an ask written by `ask.py --record` to `ask-<stamp>.md` under the telemetry
  root.
- **Sibling project** — another project that declares its own `siegard.json`, worked in a session
  of its own.
- **Relay file** — text for a sibling project's session, written by `relay.py` to
  `relay-<stamp>-<sibling>.md` under the origin project's telemetry root.
- **Stamp** — the UTC instant a file was written, `YYYYMMDDTHHMMSSZ`.

## Requirements

### An ask across a compaction

- **R1** — An ask is recorded by `bin/ask.py --record` to `ask-<stamp>.md` under the telemetry root, its bytes the person's own words copied whole and never edited, and is named by its path and its sha256 digest, which the script prints. A recorded ask is never overwritten: a path already taken is refused, and an empty text is refused.
- **R2** — `bin/ask.py --read` prints the newest recorded ask, or the one named by path, verbatim beneath its path and digest, and refuses a digest named beside it that the file no longer holds. A path outside the telemetry root, or not named `ask-<stamp>.md`, is no recorded ask and is refused.
- **R3** — A route resumed after a compaction reads its authorization from the armed grant, or else from a recorded ask, printed by `ask.py --read`, in place of a summary of an earlier context: a grant's words and a recorded ask are the person's words, and a summary is the session's. A recorded ask says what the run carries; whether it goes on without the person is the grant's alone. What an ask authorizes is read from its words under the session rules, and recording it widens nothing.

### A relay to a sibling project

- **R4** — Text for a sibling project's session is written by `bin/relay.py` to `relay-<stamp>-<sibling>.md` under the origin project's telemetry root, and never into the sibling's repository. Its first line is the invocation the receiving session runs to confirm it; then, each on a line of its own, the sibling's root, the plugin version the receiving session must run — read from the plugin manifest `project.py` reads — the origin's root and the text's digest; then a blank line and the text verbatim. A sibling that declares no `siegard.json`, or that resolves to the origin project itself, is refused and nothing is written.
- **R5** — `bin/relay.py --confirm` prints the relay's text only where the session running it is in the sibling's project, as `project.py` resolves the working directory, runs the plugin version the relay names, and holds the text the relay's digest names. Any one of these failing is a refusal, and the text is withheld.

### The project an invocation runs over

- **R6** — A skill runs over the project root its invocation names. Where the invocation names none, the project root is the git toplevel of the session's working directory, as `bin/project.py --here` resolves it, and only where that toplevel holds `siegard.json`. An unnamed root that holds none is a stop, and `siegard.json` is never created under a root the invocation did not name.

### Who commits what a skill wrote

- **R7** — A route skill — `/analyse`, `/plan-work`, `/implement-task`, `/review-change`, `/reconcile` — commits what its own invocation wrote once its validator passes: one commit, pathspec-scoped to the roots it held clean before its first write, under the message `<skill> <slug>: <step>`, and never a push, a branch, a stash or a rewrite. A root it would commit that holds a change it did not make is a stop, and the commit is never widened to take it. Invoked under a grant's continuation, it commits the same way, and the steps between route skills — the log, the measure and the captured runs that passed — are committed as SPEC-011 R17 hands them, under `siegard <slug>: <step>`. A delivery that stops before its validator passes commits what it wrote once, as work in progress, under SPEC-008 R18. A session commits anything else only under a grant holding `commits` whose gate accepts it, or under the person's own words.

  Grounds, read on 2026-11-09 from the transcripts of five sales consumers between 2026-11-02 and
  2026-11-09: 92 of the person's messages authorized a commit — 48 with nothing beside the commit,
  41 with the next step, 3 with a push — almost all after a route skill run alone (`/plan-work`
  21, `/implement-task` 18, `/analyse` 15, `/review-change` 11) and 3 inside `/deliver-scope`,
  which commits already. The classification is a word match, so a share of the 48 carried a
  question beside the commit. The skills' own clean-tree checks are what make every pending
  change under their roots, at their last step, the invocation's own.

- **R8** — A push, a branch or a history rewrite is never a skill's or a grant's. Where a grant is armed through the framework, the plugin's `PreToolUse` hook refuses a shell command that runs `git push`; creates, renames or deletes a branch; rewrites history — `git rebase`, `git commit --amend`, `git reset --hard`, `git filter-branch`, `git filter-repo`; stashes; or stages or commits all that is tracked. Outside one, a session runs one only where the person's own words in that session name it.

  Grounds, read on 2026-11-15 from 16,779 transcript files of the sales consumers, `eternal` and
  `ifsora`: every command was split into its shell commands, heredoc bodies left out, and each
  `git` invocation classified by its verb and flags: 69 such acts over 31,549 shell calls. About
  28 distinct pushes ran, each after a message of the person's naming it — "pode comitar e
  pushar", "faça o push", "pode pushar a master" — three of them in a session that had armed a goal
  or a grant earlier, two of those on 2026-11-15 under a grant, which holds until the person
  clears it; 3 branches were created, after a pasted brief, "siga as
  três recomendações" and "pode fazer os commits"; about 6 amends ran inside `/implement-task`, after
  a compaction or under a standing go-ahead; one stash and one rebase ran, the rebase before a push
  the person asked for. Under a goal or a grant armed in the session, the acts no word of the
  person's named were two amends inside `/implement-task` under a standing go-ahead
  (2026-11-11), a `git stash` and `git stash pop` around a check inside `/implement-task` twice,
  and a `git add -A .` inside `/analyse` (2026-11-15); no shipped skill states any of them. The
  written rule said "never a push" and was crossed at the person's request every time, so a hook
  that refused in every state would have refused all 28 and prevented nothing. A goal or a grant is the state in which no person reads the next command, and
  the one a script can read from disk. Most `git add -A` ran with a pathspec, which bounds it as a
  path does, so only one with no path is all that is tracked. A first count by pattern alone
  matched "push" inside heredoc text 70 times, which is why the hook reads commands, not text.
  Reversal: a push, a branch or a rewrite a session ran with no goal or grant armed and no word of
  the person's naming it, read from a consumer transcript, narrows the outside half to the hook's
  refusal in every state; refusals of a push the person's own words named while only a grant was
  armed, read as outnumbering the acts the hook refused that no word named, narrow the armed
  state to a goal.

### What a script alone writes

- **R9** — A file a script derives or captures is written by that script alone. In a project that declares `siegard.json`, the plugin's `PreToolUse` hook refuses a `Write` or an `Edit` of `siegard-trace.json`, of `plan.json` in an initiative under the work root, of `delivery.json` in an initiative under the delivery root, and of any path under an initiative's `run/` under the delivery root; `siegard.json`, which `/siegard-config` writes, is not refused.

  Grounds, read on 2026-11-15 from the same transcripts: of 29,051 `Write` and `Edit` calls, none
  named `plan.json`, `delivery.json`, `siegard-trace.json` or a path under `run/`, and two named
  `siegard.json`, both `/siegard-config`'s. The refusal costs no measured session anything. What
  it holds is the evidence: `task-implementer` and `test-author` hold `Write` and no shell, so a
  `run.json` they could write is the one way an agent could make `bin/deliver.py` read a run that
  never happened. A shell command that writes the same files is not refused here; the session
  rules state the writers.

- **R10** — `/siegard-standard` invoked by a session, rather than typed by the person, writes only the rules, packages or steps a recorded ask names: the invocation names the ask by its path and digest, `ask.py --read` prints the words it transcribes, and an invocation naming no ask, or an ask naming no entry, is a stop that asks for the words. It writes nothing the tree's tooling alone would show, and commits the standard's file alone, pathspec-scoped, under a message citing the ask's digest, once `bin/deliver.py --standard` accepts it.

  Grounds, read on 2026-11-23 from a week of the sales consumers' transcripts (2026-11-16 to
  2026-11-23): seven times the person's own words named a change to a standard. Three times the
  session refused, because `/siegard-standard` was closed to it and the project's own rules
  forbid editing a standard outside a route, and the person typed the skill — three to five of
  their turns each, the last after "eu aceito as três regras do standards, pode implementar elas
  no arquivo". Four times the session wrote `standards/backend.json` by hand, outside the route
  and with no ask recorded — once in inventory two hours after refusing the same kind of change.
  Opened behind a recorded ask, the skill is the one way a standard changes in a session, its
  words the person's and its result validated. Reversal: an entry written by a session-invoked
  run that no recorded ask names, or one the person reverts as not what they said.

## Validation required before acceptance

1. Tests hold `ask.py` to R1 and R2 over a fixture project: an ask recorded byte for byte and its
   digest printed; an empty text refused; the newest ask read verbatim; a named ask read; a digest
   that no longer matches refused with nothing of the text printed; a path outside the telemetry
   root refused; a project declaring no telemetry root refused.
2. Tests hold `relay.py` to R4 and R5 over two fixture projects: the relay file written under the
   origin's telemetry root with its header and the text verbatim, and nothing written in the
   sibling; a sibling without `siegard.json` refused; `--to` equal to `--from` refused;
   `--confirm` printing the text from the sibling's working directory and refusing it from the
   origin's, under another version, and over a text changed since it was written.
3. A consumer session resumed after a compaction under this specification is read for the
   commit authorizations the person was asked for again; each one asked while a recorded ask
   covered the commit is a defect in what reads the ask, never grounds to widen what it covers.
4. Tests hold `project.py --here` to R6 over fixture trees: run from a subdirectory of a project
   that declares `siegard.json`, it prints the toplevel as `project_root:` and then every field;
   from a tree whose toplevel holds no `siegard.json`, it refuses and prints no field; combined
   with a named root, it refuses. A test holds every shipped skill that lists the project root as
   a required input to quote R6 in that input.
5. For R7: each route skill states the commit, its roots and its message at its last step, and
   none of them states that it never commits; the session rules state the mechanism once; and
   telemetry reads a commit whose subject opens with a route skill's name and a slug as the
   framework's, never as a hand edit — `tests/test_skill_contract.py`, `tests/test_rules_health.py`
   and `tests/test_telemetry.py` prove each.
6. For R8: over fixture repositories, with a grant armed, with a record of another contract and
   with neither, the hook refuses each act R8 names under an armed grant and lets it run otherwise; it lets
   a pathspec-scoped `git add -A` and a commit naming paths run in every state, reads no `git`
   word inside a heredoc, a quoted argument or another command's arguments, reads the command
   handed to `bash -c`, and never fails a session over input it cannot read — `tests/test_bounds.py`
   proves each.
7. For R9: over a fixture project, the hook refuses a `Write` and an `Edit` of each file R9 names,
   lets `siegard.json`, a `plan.json` outside an initiative of the work root and every file of a
   project that declares no `siegard.json` be written — `tests/test_bounds.py` proves each; the
   session rules name the hook in the commit bullet — `tests/test_rules_health.py`.

## Readings

- 2026-10-31 — not yet read: no session has recorded an ask or relayed a text under this
  specification.

- 2026-11-28 — 6.0.0: R3 reads a resumed route's authorization from the armed grant first, and a
  recorded ask says what the run carries; R7's orchestrator is the grant's continuation, its steps
  committed as `siegard <slug>: <step>`; R8 loses the goal (SPEC-011, 2026-11-28 reading;
  `CLAUDE.md` at 4594375). Reversal: a commit after a compaction that neither the grant nor a
  recorded ask authorized, read from a consumer's history.
