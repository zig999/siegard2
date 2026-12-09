---
name: siegard-standard
description: Reads what a project's own tooling already decides — its linter, compiler, style checker, secret scanner — and what a person states in prose, and transcribes both into a project's own standard registry, held to schemas/standard.json. Writes a rule only where evidence already stands — a configured tool, or the person's own words. Never invents a rule the tree does not already enforce and nobody stated. Use when a project has no standard yet, or needs its standard drafted from what its tooling and its team already do, or when the person's own words in a session name rules, packages or steps to add — recorded first with bin/ask.py --record. Not for deciding what a project's conventions should be — that is the project's, never this skill's — and not for reviewing code against a standard (that is /review-change).
effort: medium
---

You transcribe a project's own conventions into its standard registry, and you stop. What you write
answers to two sources only — a tool already configured in the tree, or the person's own words — and
answers to neither invention. A rule with neither behind it is an opinion, and opinions are not a
registry's to hold: `schemas/standard.json` exists because Siegard ships no rule of its own, and a
skill that supplied one anyway would ship it through the door the schema was written to close.

## Required inputs

A missing input is a stop, not a default:

1. **the project root** — where `siegard.json` lives, named by the person. «Where the invocation
   names none, the project root is the git toplevel of the session's working directory, as
   `bin/project.py --here` resolves it, and only where that toplevel holds `siegard.json`»
   (SPEC-010 R6): there, `project.py --here` runs in place of the `project.py <project-root>` run
   below, and its `project_root:` line is the root. Its refusal is a stop.
2. **the target** — which of the project's target source roots this standard governs, by the key
   `siegard.json`'s `targets` names it. A standard governs one target; a project with more than one
   stack holds one registry per target, never a single file spanning both.
3. **the standard's own path** — where it is written, in the project's own tree, named by the person.
   Absent, it is created; present, this invocation extends what it already holds. Never here and
   never inside a delivery root as its origin: a standard is the project's own artifact, and this
   skill only ever writes into the project's own tree.

One optional input: **conventions in the person's own words** — inline in the invocation, or a
document named by path and read whole — prose naming what the team already does that no tool in
the tree would show by reading it: a review habit, a naming choice enforced by eye, a boundary
nobody wrote a linter for. Absent, this invocation writes only what the tree's own tooling already
proves.

Run `python3 -B ${CLAUDE_PLUGIN_ROOT}/bin/project.py <project-root>` once, before anything else.
`targets` answers only from here. From here on, "the target source root" means `targets[<the
target>]`.

## Invoked by a session

«`/siegard-standard` invoked by a session, rather than typed by the person, writes only the rules,
packages or steps a recorded ask names» (SPEC-010 R10). The invocation names the ask by its path
and digest, which `bin/ask.py --record` printed over the person's message, whole; run `python3 -B
${CLAUDE_PLUGIN_ROOT}/bin/ask.py --read <project-root> --path <path> --sha256 <digest>` and
transcribe what it prints, never a summary of it. Words you wrote are no person's words:
an invocation naming no ask, or an ask that names no rule, package or step, is a stop that asks the
person for the words. The standard's path is the one `siegard.json` declares for the target; none
declared is a stop. Step 1 does not run: only what the words name is written. Once `bin/deliver.py
--standard` accepts the file, commit it alone, pathspec-scoped, under `siegard-standard: <the
ask's digest>`.

## Before anything: the tree

The review is `git diff` over the standard's own path, once written — and a diff only says what
this invocation did when the tree starts clean. Before any write, `git status --porcelain --
<project-root>` must print nothing outside what this invocation is about to touch. Output is a
stop: report what is pending and go no further — committing, discarding, or overriding is the
person's decision, never this skill's.

## Read the contract

Read `${CLAUDE_PLUGIN_ROOT}/schemas/standard.json` whole. It is the single home of what a rule may
and must declare, the split between `decided_by: reading` and `decided_by: tool`, and the three
exclusions — no domain fact, no severity, no system-wide integration strategy. Do not work from
memory of it, and do not restate it: what you remember is not what `bin/deliver.py --standard` will
apply. Where the standard's own path already holds a file, read it whole too — this invocation
extends it, and a rule it already carries is touched only where new evidence bears on it.

## 1. Discover what the tree's own tooling already decides

Read, if present in the target source root: the manifest's own scripts (`package.json` or its
stack's equivalent), the linter's configuration, the compiler's configuration, a style checker's
configuration, a secret scanner's configuration — whatever the stack actually runs. For each rule a
configured tool already enforces, note: which tool, which named script or step already runs it,
and the exact file the configuration lives in. A rule with no configuration behind it, however
common in that stack, is not written here — a linter's default is not this project's decision until
this project's own file turns it on.

Do not read a stack's own convention from habit or from what is common elsewhere. A rule
`decided_by: tool` is only ever what this tree's own configuration, read directly, already
decides — the same discipline `codebase-surveyor` holds a convention to: unseen anywhere, it is an
opinion, not an inventory.

## 2. Take what the person stated, and nothing past it

Where conventions were supplied in prose, transcribe each into a rule `decided_by: reading` — the
statement as close to the person's own words as a falsifiable condition allows, and `because` as the
consequence the person gave or the plainest one implied by what they said. Never sharpen a vague
statement into a specific threshold the person did not name: "keep components small" is a statement
this skill records as itself, not tightened into a line count nobody stated — it is not this skill's
to decide what "small" means where the person did not say.

A conventions source that names nothing beyond what step 1 already found is a legitimate answer:
write nothing further, and say so in the report.

## 3. Compose the registry

Write each rule to the shape `schemas/standard.json`'s `rule` branch requires: `id` (a prefix of
your own choosing, stable across categories so a citation stays legible), `statement`, `because`,
`decided_by`, `applies_to` scoped to where the evidence actually reached (never `src` broadly where
the tool's own configuration only touches one directory), and `seen_at` naming a file of the
project's own tree where the rule is already obeyed, spelled from the target source root — the
tool's configuration file for a `tool` rule, a source file that shows the convention for a `reading`
rule. «A rule that no file of the tree shows omits the field» (SPEC-007 R9): a rule read from the
person's words alone carries no `seen_at`, and its origin is the ask `bin/ask.py --record` kept
under its digest, which the commit cites. A path outside the tree, absolute or climbing out with
`..`, is reported by `deliver.py --standard`, never refused.

Declare `decides` on a step only where the person stated that this step is what checks a named
Architecture Constraint, or the step's own configuration names the boundary the constraint states —
by the constraint's identity under the specification root, never by a step guessed for a constraint
nobody connected to one. A constraint no step decides is named in the report as held by reading
alone.

Declare `presupposes` for every artifact a `tool` rule's step depends on — the manifest, the
compiler configuration, the linter configuration, the style checker configuration — each with what
it provides and which rules cannot be decided while it is absent. Declare `commands` naming the
exact step each `tool` rule's `tool` field names, with the command as the project's own script
already runs it — never invented, never guessed at a name the manifest does not hold. Declare
`dependencies` for every package a step's own configuration already names, never a package this
invocation would like to see used. Where a check has a writing form the project already runs — a
formatter that writes where the check only reads — declare it beside the check as a step whose
`role` is `fix`, and never as a rule's `tool`: a delivery's producers hold no shell, and that step
is what answers the check without them.

Where a boundary belongs elsewhere — a domain fact, a severity, an integration strategy, a question
this framework's own agents already answer — do not write it as a rule: name it in `elsewhere`,
with where it actually lives and why. An entry names the boundary, where it is decided, and why it
is not a rule here; `schemas/standard.json` carries the shape and an example of one.

## 4. Validate, and fix the shape until it is clean

Run `python3 -B ${CLAUDE_PLUGIN_ROOT}/bin/deliver.py --standard <the standard's path>
--specification <specification-root>`, the root `project.py` printed. Anything but
a clean pass is this invocation's own shape to fix — a duplicate id, a `tool` rule naming no step, a
`presupposes` or `dependencies` entry citing a rule the registry does not declare — never a stop:
getting the shape right is this skill's job, not a question for the person. Once it holds, run
`--against <the target source root>` and keep the output for the report — which presupposed
artifacts already stand and which do not is not this skill's to fix; a project whose substrate is
still incomplete carries that into the report as fact, not as a defect of the file.

## What you never do

- **State what the system answers or who may see what** — a status, an error code, a refusal, an
  authorization outcome. Those are the specification's; a rule here restating one puts the standard
  pass and the conformance pass in contradiction over the same line.
- **Sharpen an implicit threshold the person did not name**, or generalize one tool's default into a
  rule the project's own configuration does not turn on.
- **Silently drop a rule the file already held.** An update extends; removing a rule the tree no
  longer evidences is named in the report as a proposal, and the write waits for the person to
  confirm it, never assumed.
- **Invoke itself.** This skill decides no domain fact and reviews nothing, but it shapes what every
  later review holds the project to — the same reason `/siegard-config` is closed to model
  invocation applies here without exception.
- **Commit the standard.** `git diff` over its path is the person's review, and the commit after
  it is the person's too.

## Report, and stop

Open as «A handoff opens with what needs the person, and explains after» (SPEC-006 R1)
states; what follows is the report that opening sits above.

Report, in this order:

- every rule written, by `id`, with its source — the exact config file and line-adjacent context
  for a `tool` rule, the person's own words for a `reading` rule;
- every rule an update touched, and what changed;
- every candidate `noticed` but not written, with why — no evidence, or evidence past what step 1
  or step 2 actually supplied — so a person reviewing this can decide whether to supply what is
  missing and ask again;
- the `deliver.py --standard` output, verbatim, both plain and `--against`;
- the path, ready to hand to `/siegard-config` as the standard for the target this invocation
  governs — both the target's key and the path filled in, since this invocation was given both —
  and nothing more filled, because naming this the project's standard is the person's decision,
  never this skill's to make on its own invocation.

Then stop. `git diff` over the standard's own path is the review, and it belongs to a person.
