---
id: "SPEC-003"
title: Metamodel — the five normative classes
status: proposed
contract_version: spec/1
---

# Metamodel — the five normative classes

## Scope

This specification fixes the ontology of a Siegard specification: which normative classes
exist, their closed subtypes, how nodes anchor to one another, how identity works independent
of storage, where each class is stored, and which projections are derived. It is the authority
the class schemas and the validator implement.

It decides the class set (exactly five), the admission tests that keep the set closed, the
subtype vocabularies, the anchor rules, and the storage mapping.

### Decided elsewhere, deliberately not restated here

- The floor, the ceiling, and the decision logs — `specs/minimal-documentation.md` (SPEC-001).
- The Domain Model element fields, naming derivations, and diagram projection rules —
  `specs/domain-model-files.md` (SPEC-002), which this specification positions as the storage
  chapter of the Domain Model class.

## Admission tests

The class set and every subtype vocabulary stay closed under two tests:

- **Class test** — a normative class exists only if it has its own verification mode: a way of
  being wrong that no other class checks. A candidate that verifies like an existing class is a
  subtype or a reference, never a class.
- **Subtype test** — a subtype exists only if it changes validation or reference rules. A
  subtype that changes neither is a tag, and tags do not exist.

## The five classes

| class | answers | verified by |
|---|---|---|
| Domain Model | what exists and how it is structured | reference resolution, reachability, consistency boundaries |
| Rule | what must always hold (universal) | falsifiable condition → conformance test |
| Scenario | what happens in one concrete case (example) | executable as an acceptance test |
| Contract | what is promised across a boundary | direction and the upstream chain, resolved by the validator; a change over time surfaces as drift on every file the trace binds to the node |
| Architecture Constraint | what limits the solution space | fitness function over the implementation |

Every node of every class is complete: no provenance meta-fields, no open markers (SPEC-001
R8); a fact the material does not state is decided and disclosed in the node's decision log
(SPEC-001 R9–R10).

Any node may declare `excludes`: a list of entries, each a `case` — one sentence naming what
this node does not decide — and the `node` that decides it, written as a reference (R2). It adds
no obligation: what a node obliges is its own fields', and `excludes` says where a neighbouring
obligation lives.

### Domain Model

- **Subtypes** — `aggregate-root`, `entity`, `value-object`, `domain-service`, `enumeration`,
  as SPEC-002 R5–R13 fixes them; each changes required fields or reference rules (the R6
  table), so each passes the subtype test.
- **Context descriptor** — every context directory carries `_context.md`: the context's
  description, responsibility, and `strategic` (`core` | `supporting` | `generic`). The
  underscore keeps it outside the element slug space. It declares no relationships: the context
  map is a projection (below).
- **Where an element is held** — An element is held in a file that declares its shape: a type,
  an interface, a schema, an enumeration, a table, or a row type naming its attributes, whole or
  in part. A file that only passes an element's value along, or reads a field of a shape declared
  elsewhere, does not hold it. This is what a binding of an element claims, and what a judgment
  of a file answers for it.

### Rule

- **Subtypes** — three, each changing validation:
  - `invariant` — `constrains` must resolve inside one aggregate; holds immediately.
  - `policy` — `constrains` may cross aggregates or contexts and `consistency`
    (`immediate` | `eventual`) is then required; immediate across an aggregate boundary is a
    validation error — that demand is a boundary redrawn, not a rule. A `policy` may also
    constrain a Contract: a condition an operation of that boundary meets that no element is the
    subject of — what it notifies, what it leaves unchanged, what it retries. A Contract it names
    counts toward no aggregate.
  - `state-machine` — anchored to one `aggregate-root` and its status `enumeration`, and an
    aggregate root is the subject of at most one; carries `initial` and `transitions`, and
    `terminal` and `rejections` where it has them; the validator checks totality over the set:
    every pairing of a non-terminal state with a mentioned trigger is a transition or a
    rejection, and an undecided pairing is a decision to make and log, never silence. A
    terminal state accepts no trigger: no transition and no rejection leaves it.
- **Structure** — `statement` (one falsifiable condition) is required; `expression` is optional
  on an `invariant` and a `policy`, and a `state-machine` carries none — its transitions are the
  form a consumer evaluates. A rule carries no examples: a concrete case is a Scenario anchored to the rule.
- **One condition is one sentence.** The sentence count is the half of "one falsifiable
  condition" the validator decides; whether one sentence carries one condition is judgment, read
  off `--shape` naming the far end of the class. A second sentence is refused, with no escape
  hatch: it is a definition (SPEC-001 R3, the element's), an example (a Scenario's), or a second
  condition (a second Rule's), and each already has a home. The check is a speed bump, not a
  wall — a semicolon evades it — and its worth is that the rule is named at the moment of
  writing rather than in a report after. `--shape` reads what that check cannot: it counts the
  modals (`MUST`, `MUST NOT`, `SHALL`, `SHALL NOT`) the normative fields carry and names the
  statements carrying more than one — a count and never a refusal, because one condition can
  state a modal and the exception to it.
- **`statement` governs.** Where both are declared, `expression` restates the condition
  `statement` fixes in a form a consumer evaluates directly, and adds no obligation of its
  own. An obligation that reaches the specification through `expression` alone is one no
  reading of `statement` can hold the specification to, and two normative fields with no
  precedence make which one binds a matter of which the reader opened. An `expression` whose
  claims exceed its `statement` is a `statement` owed the claim, or a second rule.
- **Where a behaviour lives.** What an operation answers is its Contract's `answers`
  (§Contract); a condition on an element is a Rule constraining that element; a condition on an
  operation that no element is the subject of is a `policy` constraining its Contract; and an
  Architecture Constraint holds what limits how the solution is built or runs — its integration,
  its storage, its timing and how its processes behave while they run — never a condition a
  caller's request meets or breaks. The stack is never a node: the language, the runtime and its
  version, a package, a tool, a command, an image and how the tests are arranged are the
  project's standard (`schemas/standard.json`), which the person authors. A fact takes the first
  of these homes that holds it.

### Scenario

- **No subtypes** — the subject's class already distinguishes an invariant example from an
  end-to-end acceptance case, so a subtype would be a tag.
- **Structure** — `subject` (exactly one anchor: a Domain Model element, a Rule, or a
  Contract) and `given` / `when` / `then` are required; `involves` optionally lists the other
  identities the scenario touches — the references the capability map derives from.

### Contract

- **Subtypes** — `domain-event` (named in the past tense; `payload` required), `command`
  (`payload` required; may be refused, `refusal` optionally naming the value-object it
  surfaces), `api` (`operations` required), `capability` (a promise made at the system's
  boundary — this system's to its users, or a third party's this system consumes; lives only in
  the reserved `system` namespace).
- **Direction** — `direction: published | consumed` is required on `domain-event`, `command`
  and `api`; `consumed` requires `upstream` naming the published contract it depends on, in
  another context — a context does not consume its own contract. A `capability` is always
  published.
- **Payloads** reference Domain Model elements. A third-party system is a `capability` named by
  what it supplies, never by the vendor, and a contract consuming it names that capability as
  its `upstream`; the vendor is implementation.
- **What an upstream imposes** — a technical artifact is implementation because this system's
  implementation chose it and is free to unpick it. An artifact an upstream system imposes is
  not: the object a consumed api is read from, the column a value is carried in, the coded values
  that column holds, the topic a subscribed event arrives on. Nothing downstream chose those or
  can change them, so a Contract whose `direction` is `consumed` may name them, and only such a
  contract may. A published surface keeps the line: the route, the table and the column it chose
  stay implementation.
- **Answers** — an `api` may declare `answers`: per operation, what it answers when it accepts
  and what each of its refusals answers. An answer is what a caller of the boundary reads, so it
  is the Contract's, published or consumed. The condition a refusal answers is a Rule's, named by
  identity; where no Rule states it and the surface alone refuses, it is stated in `when`, one
  sentence. A Rule states the condition and never the answer. An operation appears in `answers`
  at most once, and only if the contract's `operations` declares it. The route, the table and the
  column a published surface chose stay implementation: an answer is admitted because a caller
  reads it, and nothing the caller does not read is. A failure answer is an answer: what the
  operation answers when it cannot be carried out for a cause no Rule states — a dependency
  unavailable, an internal failure — is read by the caller like any refusal, and enters `answers`
  under `when`. A refusal two operations answer alike is written once, under a YAML anchor,
  and named by alias at its place in each operation's list: the reading is the same data, and
  each operation's order stays its own. An operation's `refusals` are listed in the order it
  considers them: where a request meets more than one, the answer is the first listed, and that
  order is the operation's precedence — never a rule's or a constraint's to state.

### Architecture Constraint

- **No subtypes.** `statement` is required and is one sentence, as a Rule's is; `scope` is
  `system` or a context slug; `fitness` optionally states the mechanical check that verifies it. Integration strategies
  (anti-corruption layer, messaging, storage choices) live here — they constrain the solution,
  never the domain.
- **`fitness` states the condition, never a command or a step.** Which step decides a
  constraint is declared by a project's own registry — `commands[].decides` in
  `schemas/standard.json`, resolved by `bin/deliver.py --standard <file> --specification
  <root>` — so the check runs with that project's suite and is owed by every delivery, the
  node carries no artifact the project chose, and a registry can be reported against the
  constraints it leaves undecided. A step decided by nothing is a constraint held by reading
  alone, and the report says which.
- **Every constraint is a candidate of every planned scope.** A constraint declares no
  reference, so no search over a scope's terms and no closure from the nodes it names reaches it;
  a planning step holds every constraint among its candidates, whatever its search returned.

## Identity and references

- **R1** — Identity is the node's path from the specification root, without `.md` —
  `domain/troubleshooting/case`, `rules/troubleshooting/case-transitions`. Identity is defined
  by the metamodel, not by storage: if a future revision inlines a class into its parent's
  file, identity becomes the parent's path plus a local slug, and every reference survives.
- **R2** — A reference is a bare slug inside the same directory and the full identity
  everywhere else. Every reference must resolve; renaming a node updates every inbound
  reference in the same change. A slug is unique inside a directory and not across the
  specification, so a slug two nodes answer to is written as the full identity wherever it is
  written — in a declared field and in prose alike. Prose is where this bites: a field's
  reference is resolved and checked, while a bare name in a body is resolved by whoever reads
  it, and one that two nodes answer to resolves differently for two readers. What a reader
  cannot resolve, a report names rather than guesses.
- **R3** — `system` is a reserved namespace: no bounded context may take that slug.
- **R7** — A node's reading is its frontmatter as data — keys unordered, each value by what it
  is and never by how it is quoted or wrapped — together with its body's exact bytes. Two texts
  of one node with the same reading oblige the same: what changed between them is form, and
  nothing a file bound to the node answers for moved.

## Storage mapping

```text
<spec-root>/
├── domain/<context-slug>/_context.md, <element-slug>.md     (SPEC-002)
├── rules/<context-slug>/<rule-slug>.md
├── scenarios/<context-slug>/<scenario-slug>.md
├── scenarios/system/<scenario-slug>.md          (a capability's scenario, owned by no context)
├── contracts/system/<capability-slug>.md
├── contracts/<context-slug>/<contract-slug>.md
└── constraints/<constraint-slug>.md

<any node>.log.md                            (its decision log, beside it — SPEC-001 R9)
```

- **R4** — A node gets its own file when something outside its parent references it or when it
  changes independently of its parent; today that is every node of every class, flat per
  context, kebab-case slugs, no type in filenames (SPEC-002 R1–R3 generalized). Moving a class
  to inline storage is a change to this specification, never a per-model choice.
- **R5** — A decision log sits beside the node it discloses, `<slug>.log.md` in that node's
  directory; what it holds and when it exists are SPEC-001 R9's. It is non-normative: it
  constrains nothing; it discloses.

## Projections

- **R6** — A projection is generated from the collection, is never hand-edited, and carries
  nothing normative that the files do not state. The initial closed set:
  - **class diagram** — per context, from Domain Model (SPEC-002 R15);
  - **context map** — from Contracts and from cross-context references: directions and parties
    derive who owes compatibility to whom; a consumed contract whose payload is the upstream's
    own element adopts that model and one whose payload is its own translates it, read from the
    payload and declared nowhere else; an element naming another context's element by identity
    shares that model, drawn apart from consumption; a context pair with neither has gone
    separate ways, and that is the map saying so. How a translation is built — an
    anti-corruption layer, a mapping — stays an Architecture Constraint;
  - **state diagram** — per state-machine rule;
  - **capability map** — capability → contexts, derived from the references of the scenarios
    anchored to each capability;
  - **system overview** — contexts, strategic classification, each aggregate with what it
    holds (counted, never held to a threshold), capabilities, constraints;
  - **full text** — every node's file verbatim under a header naming its identity, in identity
    order: one grep target instead of a walk, so a reader locates where a fact lives and then
    opens the node the match names. It locates and never states: a claim about a node is made
    from the node's own file, and the projection carries nothing that file does not. A pack is
    the full text restricted to the identities a reader is handed, in the order named, each
    under its digest, with the decision log beside each listed by path and never carried: the
    form a candidate set is read in.

## What is not normative

- **System** — the collection itself; its view is the overview projection.
- **Bounded Context** — a namespace (`<context-slug>/`), not a node; its metadata lives in
  `_context.md`, its relationships in the context-map projection.
- **Technical artifacts** — DTOs, repositories, controllers, ORM mappings, tables, topics,
  adapters: they emerge from implementation or derive from constraints, and no class admits
  them — save what an upstream imposes, which a consumed Contract names (§Contract).
- **Provenance machinery** — intake mapping, `sources`, `rationale`, proposals and
  ratification rounds: replaced by the decision log (SPEC-001).

Where the previous vocabulary went: aggregate/entity/value-object/enumeration/domain-service →
Domain Model subtypes; invariant/policy → Rule subtypes; lifecycle → the `state-machine` Rule;
domain-event/command/api → Contract subtypes; use-case/capability/saga → `capability` Contract
with its Scenarios; context relationships and strategic view → projections; anti-corruption
layer → Architecture Constraint.

## Validation required before acceptance

1. One schema per class encodes the subtypes, anchors and vocabularies above, and a validator
   resolves every reference and identity rule (R1–R3), rejects a provenance meta-field, and
   enforces state-machine totality — a fixture collection proves each rejection and one full
   valid specification.
2. Every projection in R6 generates deterministically from the fixture: two runs produce
   identical output, and removing any contributing fact changes it.
3. SPEC-001 and SPEC-002 stay consistent with this specification; where they disagree, this
   one wins, save over what §Decided elsewhere assigns to them, and the change updates both.
4. A rule declaring both `statement` and `expression` states the precedence in one place: the
   schema's own `expression` description says `statement` governs, and a fixture proves an
   `expression` carrying an obligation no reading of its `statement` holds is a defect a reviewer
   sees rather than a reading a consumer has to choose between.
5. For R2: a bare slug two nodes answer to is reported ambiguous and resolved to neither — a
   fixture with a deliberate collision across two classes proves it, because resolving to
   whichever sorts first would be wrong in silence.
6. A `statement` carrying more than one sentence is refused, on a Rule and on an Architecture
   Constraint alike, in the whole run and in `--node` — a fixture proves each — and the sound
   fixture carries none.
7. Every distributed artifact citing a requirement of this specification carries a sentence
   of it verbatim in «…» beside the citation, and `tests/test_spec_citations.py` proves each
   such quote is a substring of the requirement it names.
8. For an api's `answers`: an operation `operations` does not declare, an operation answered
   twice, a refusal naming a rule the specification does not hold, a refusal carrying both `rule`
   and `when` or neither, the same rule refused twice in one operation, and a `when` of more
   than one sentence are each refused — a fixture proves each — and an api declaring `answers`
   validates sound.
9. For `excludes`: an entry whose `node` does not resolve, names the node itself, or repeats a
   node for the same case, and a `case` of more than one sentence, are each refused — a fixture
   proves each — and a node declaring `excludes` validates sound.
10. A `policy` constraining a Contract validates sound, and counts it toward no aggregate; an
    `invariant` or a `state-machine` constraining a Contract is refused — a fixture proves each.
11. `spec.py --shape` reports, and refuses none of: a rule or a constraint whose `statement`
    states what an operation answers, a constraint declaring no `fitness`, a refusal condition
    written alike under more than one operation, a rule a contract's refusal names that no scenario is
    anchored to, and a statement carrying more than one modal — a fixture proves each is reported,
    and that a specification carrying them still validates sound.
