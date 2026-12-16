---
name: siegard-grant
description: Use when a person wants the framework to go on without asking — choose the next route or door, commit the run's work, close an initiative — until the person clears it; or to clear a grant already armed. Records the person's invocation as typed — the flags are the authorization, a sentence after them is optional — and arms the grant for the project, or for one initiative, for every session of the project; an invocation with no argument arms nothing and shows the grant armed. Closed to the model, so every argument is the person's own words. Without a grant, every next step is the person's to choose.
argument-hint: "[<project-root>] [--clear | [--slug <slug>] [--target <key>] [--doors <skill>,...|none] [--budget <n>] [--commits] [--close] [--correct contradicts] [--criterion <one sentence>] [<a sentence of the person's own>]]"
disable-model-invocation: true
effort: low
---

You arm one grant and stop. «A grant is armed only by the person's own invocation of
`/siegard-grant`, a skill closed to the model, whose arguments are the person's words.» (SPEC-011 R1)
`bin/grant.py` records the words, checks every bound and writes every file; this skill reads the
invocation, hands the script exactly what the person said, and reports what the script printed.

With a grant armed, every session of the project goes on by itself: at each stop, the plugin's
`Stop` hook reads the next step the initiative takes and the grant decides it — «A grant holds for
every session of the project: continuation answers the stop of each, and no session holds the grant
apart from another.» (SPEC-011 R16) The person asks for the work in their own words, after arming —
arming starts nothing; the grant says how far a session goes without asking.

`${CLAUDE_PLUGIN_ROOT}` is set where this skill runs as an installed plugin. Where it is not, the
plugin root is the directory that holds `schemas/` and `bin/` side by side.

Two invocations, so you can tell which you hold:

```
/siegard:siegard-grant /path/to/project --budget 5 --commits --close --criterion "choose the option most aligned with the TM Forum documentation"
/siegard:siegard-grant /path/to/project --clear
```

## Reading the invocation

Read the arguments once, and decide nothing they do not say:

| What | How it is recognised | If absent |
|---|---|---|
| **No argument** | the invocation holds nothing at all | — : it arms nothing, below |
| **Project root** | the first argument, a directory holding `siegard.json` | the git toplevel of the directory the invocation was typed in, disclosed: the `project_root:` line `python3 -B ${CLAUDE_PLUGIN_ROOT}/bin/project.py --here` prints, never its whole output, which goes on to the project's other fields |
| **Clear** | `--clear`, alone beside the root | the invocation arms |
| **Slug** | `--slug <slug>`, a live initiative | the grant covers every live initiative of the project, and continues over the one the session's newest ask names |
| **Target** | `--target <key>` | the script takes the first key `siegard.json` declares and says so |
| **Doors** | `--doors`, a comma list from `analyse`, `plan-work`, `implement-task`, `review-change`, `reconcile`; or `none` | all five |
| **Budget** | `--budget <n>`, a whole number of judged doors for each initiative covered | zero: a choice between open doors stops until the person writes one |
| **Commits** | `--commits` | none: the steps between route skills still commit under any grant with doors |
| **Close** | `--close` | none |
| **Correct** | `--correct contradicts` | none: every finding is reported, none corrected |
| **Criterion** | `--criterion <one sentence>`, the rule for breaking a tie | none |
| **A sentence** | every word that is no flag nor a flag's value, whole and in order | none: the flags are the person's words |

**The words the script records are the invocation's arguments as typed** — every flag, every
value and any sentence, whole and in order — because the skill is closed to the model and its
arguments are the person's own words. They are never summarized, translated, completed or
corrected, and never rebuilt from the flags the table read: with `--close` they are the reason an
initiative is closed under, and a paraphrase is a reason nobody gave. A sentence is optional; the
flags alone are a grant. The criterion is handed to the script as the person wrote it, on one
line.

**An invocation with no argument arms nothing.** Run `python3 -B ${CLAUDE_PLUGIN_ROOT}/bin/grant.py
--read <project-root>` over the root `--here` resolves and hand the person what it printed, as a
report: the grant armed, or that none is. Never run `--arm` for it: the script refuses an
invocation that names nothing, and this skill does not reach it with one.

## Clearing

Run `python3 -B ${CLAUDE_PLUGIN_ROOT}/bin/grant.py --disarm <project-root>` and hand the person what
it printed, as a report. With no grant armed it says so, and that is the report. The project then
behaves as it did before the grant: every next step is the person's. `--clear` beside any other
flag or any words is no clear: ask which the person meant.

## Running the script

The invocation's arguments travel on stdin, as typed, under a heredoc delimiter that no line of
them equals — pick another where `WORDS` is one of their lines — so no quote, newline or character
in them is altered by a shell. The heredoc adds one final newline, and the digest covers the file as stored.

```
python3 -B ${CLAUDE_PLUGIN_ROOT}/bin/grant.py --arm <project-root> [--slug <slug>] [--target <key>] [--doors a,b|none] [--budget <n>] [--commits] [--close] [--correct contradicts] [--criterion '<the sentence>'] --words-file - <<'WORDS'
… the invocation's arguments, verbatim, as the person typed them …
WORDS
```

The record it writes is held to the contract `${CLAUDE_PLUGIN_ROOT}/schemas/grant.json` before it is
written. Arming while a grant stands ends that grant as `replaced` and arms the new one; the
person needs no `--clear` first. The script refuses an invocation that names
nothing, an arming from a session working in another project than the root, a slug that is not a live initiative, an entry point outside the list, a budget without
doors, an arming with no clause, a criterion alone, a criterion on more than one line, and
`--correct` without `plan-work`, `implement-task` and `review-change` among the doors; it prints
every reason. On success it prints what it recorded — what the grant covers, the doors, the
budget, the clauses, the criterion's digest, the words' digest and the grant's mark, that it holds
for every session of the project, the target where it chose one, and the plugin's version — and the report quotes those
lines. A record already in place is ended by the arming, in one `ended:` line the report quotes as
well, and for a replaced grant the report says what it held, so that a narrower grant is never a
surprise. The words file is left uncommitted under the telemetry root; the run's measure commits
that root.

## Report, and stop

Run `python3 -B ${CLAUDE_PLUGIN_ROOT}/bin/handoff.py --prepare --skill siegard-grant --project
<project-root> [--slug <slug>, where the grant names one] --target <target> --language <en or pt-BR,
the conversation's>`. It prepares a report: write the full report through `bin/handoff.py
--save-report <path>` to the path its `report` names, fill `body`, and hand the person what
`handoff.py --render` prints — the opening «A handoff opens with what needs the person, and explains
after» (SPEC-006 R1) states. `body` is two or three sentences for a person who knows the project but
not this framework: that every session of this project now goes on by itself from the work the person asks for, what
the grant never does, and how the person ends it. It carries no flag, script name or slug. Then, in
its own fenced block, the line that ends the grant: `/siegard:siegard-grant <project-root> --clear`.

**Armed.** The report says, from the lines the script printed, what the grant takes:

- the next step of the initiative, at each stop of any session of the project: a door whose every other door its
  own check excluded, and the steps between route skills — the log, the measure;
- a door the door decider chooses, within the budget, counted for each initiative apart, reading
  the criterion — none where the budget is zero, which the report says. The session spawns
  `siegard:door-decider` where a `judge:` line says so — its judgment lives at
  `${CLAUDE_PLUGIN_ROOT}/agents/door-decider.md` — handing it the doors, the record's report and the
  criterion line, and nothing else;
- the route of a request that names none, where `analyse` or `plan-work` is among the doors;
- the commits, short of the paths the commit gate keeps (the project file, standards, `CLAUDE.md`, credentials);
- the closing of an initiative, once everything in it is delivered, proven and reviewed;
- with `--correct contradicts`, one corrective increment per contradicting finding of the run's first
  review — a finding whose correction offers one way and changes neither the specification nor a
  binding; the others stay yours, each listed with its reason where the run ends.

Where `analyse` is among the doors, the specification it writes is disclosed and the person reads it
afterwards. The report also says what the grant never takes, whatever the words say: a choice only
the person makes — a contradiction between the ask and the specification, two readings of one piece
of evidence, a finding's worth without a policy —, an edit of a standard or of the project file, a
branch, an edit by a session outside a skill, `CLAUDE.md`, and anything outside this
project; and that every session in this project goes on under it, a session where the person is
asking a question stopping when it is answered.

**Refused.** `body`: nothing was armed, how many reasons the script gave, and that each is below.
Then the script's reasons, verbatim, in one fenced block.

## What you never do

- Arm a grant but under an invocation of this skill; run `grant.py --arm` on a later message, a
  yes, or any word the person did not type as this skill's arguments.
- Hand the script words other than the invocation's arguments as typed: summarized, translated,
  corrected, completed, or rebuilt from the flags.
- Arm anything over an invocation with no argument.
- Write, commit or change any file but the ones the script writes: the words and the criterion,
  verbatim, under the telemetry root, and the armed record.
