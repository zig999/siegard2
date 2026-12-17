#!/usr/bin/env python3
"""Resolve and maintain the trace: which specification node produced which file, once the plan
that wrote it is gone.

Planning and delivery are disposable — a task exists to get code written, and nothing requires
its files to survive that. `siegard-trace.json`, beside `siegard.json` at the git toplevel of the
target source root, is the one fact this framework keeps instead: for a node it has bound, the
digest it read and the file(s) it produced, each pinned the same way. A later run recomputes both
digests from what is on disk now and compares — a node whose digest no longer matches moved in
the specification since the bind; a file whose digest no longer matches moved in the code without
a rebind. Either is drift, and this script is what says so without any plan's history to consult.

What this script does, and nobody else does any of it:

    trace.py <target-root>                                        read and validate the file
    trace.py --check <target-root> [--all]                        the same, then report drift
    trace.py --check <target-root> --reconcile-set                the same, then the file set one
                                                                  /reconcile over this target
                                                                  reads, a slug no reconciliation
                                                                  holds yet, and what it leaves out
    trace.py --bind <target-root> <spec-root> <node> <file> ...    write or extend one binding
    trace.py --bind-record <target-root> <spec-root> <record>     every binding that record states
    trace.py --bind-record ... --workspace <dir>                  the same, refusing a file or a
                                                                  node that moved since the
                                                                  staging in that workspace read it
    trace.py --bind ... --replace                                 write it in full instead
    trace.py --prune <target-root>                                drop the bindings nothing can fix,
                                                                  following a node git renamed
    trace.py --release <target-root> <file> ...                   drop a file the tree no longer
                                                                  holds from every binding naming it
    trace.py --carry <target-root> [--node <node> ...]            restamp every pair whose node
                                                                  changed in form alone to the node
                                                                  as it stands
    trace.py --release <target-root> <file> ... --node <node>     drop only those files from one
                                                                  node's binding, each a pair a
                                                                  reconciliation read `nowhere`
    trace.py --stage-release <target-root> <spec-root> <record> <workspace>
                                                                  stage the second reading a
                                                                  release by the bind rests on
    trace.py --reconciliation <record>                            hold a reconciliation to its
                                                                  contract before it is bound
    trace.py --owed <target-root> [--all] [--plan <work-root>]    what the reconciliations found
                                                                  and no bind could close, and
                                                                  the nodes a test would close;
                                                                  with --plan, the owed nodes
                                                                  are kept to the ones a task of
                                                                  that plan implements, read from
                                                                  its plan.json
    trace.py --encodes <target-root> <file> ...                   which nodes each file is bound to
    trace.py --convergence <target-root> <spec-root> <work-root> [--all]
                                                                  every node of the specification
                                                                  in one state, across the trace
                                                                  and every initiative, with the
                                                                  judged side kept apart
    trace.py --encodes --changed <target-root> [<ref>]            the same, over the files the
                                                                  tree changed rather than a set
                                                                  a caller spelled out
    trace.py --stage <target-root> <spec-root> <slug> <workspace> <file> ...
                                                                  prepare a reconciliation's
                                                                  workspace: node sets, packs,
                                                                  candidates, omittable pairs
    trace.py --stage ... --audit                                  the same, omitting no pair:
                                                                  every standing claim is judged
    trace.py --stage ... --review [--node <node> ...]             a review's staging: omitting no
                                                                  pair, keeping the candidate
                                                                  tier, and listing each --node in
                                                                  it without binding it
    trace.py --stage ... --review --demonstrated <proof-record> ...
                                                                  also stage one certification per
                                                                  node the proofs' tests claim to
                                                                  demonstrate, composed here
    trace.py --stage ... --adopt --node <node> ... [--outside <file> ...]
                                                                  an adoption's staging: source no
                                                                  delivery wrote, read on every
                                                                  file against the candidates an
                                                                  analysis wrote from it; no trace
                                                                  needed to begin
    trace.py --stage ... --adopt --ledger <ledger.md> [<file> ...]
                                                                  the same, each file read against
                                                                  the candidates the ledger landed
                                                                  its own facts in; the file set
                                                                  defaults to the material's areas
    trace.py --stage ... --node <node> ...                        name nodes written since the bind:
                                                                  they join the candidate index,
                                                                  recorded with their digests, and
                                                                  bind nowhere; never an audit's
    trace.py --stage ... --concurrency <n>                        cut the subagents into waves
                                                                  of at most n, in the manifest
                                                                  and the receipt; the default is
                                                                  the harness's own ceiling on
                                                                  subagents running at once
    trace.py --stage ... --certify <file>                         also stage a certification per
                                                                  node the file names: its pack,
                                                                  the proof offered and the step
                                                                  that runs it, omitting no pair
                                                                  of a node being certified
    trace.py --stage ... --rewrite <file>                         hand no judge a drifted pair the
                                                                  file's declared rewrite
                                                                  reproduces from the text its
                                                                  binding pinned; a run of the
                                                                  steps it names answers it
    trace.py --save-return <target-root> <workspace> <file> <transcript>
                                                                  save one subagent's final
                                                                  reply, verbatim, as the return
                                                                  for a staged file (or a node
                                                                  staged for certification)
    trace.py --save-returns <target-root> <workspace> <transcripts-dir> [--wait <wave> [--within <seconds>]]
                                                                  save every pending return at
                                                                  once, each from the transcript
                                                                  whose prompt names its pack;
                                                                  --wait holds the one command
                                                                  until the wave reads 0 pending
    trace.py --fold <target-root> <workspace> <premise> <record>  fold the subagents' returns
                                                                  into the reconciliation record
    trace.py --fold ... --run <run-dir>                           the same, the mechanical tier
                                                                  answered by the run bin/run.py
                                                                  wrote
    trace.py --encodes --rank <target-root> [--all]               the accretion axes: files by
                                                                  bindings held, nodes by files
                                                                  bound
    trace.py --untraced <target-root> [--all]                     every tracked file under the
                                                                  target no binding names
    trace.py --area <target-root> <path-or-dir> ...               the tracked files an area holds,
                                                                  with the target's declared tests
                                                                  left out and named
    trace.py --survey <material.md> ...                           hold survey or intent material
                                                                  to its contract and count its
                                                                  fact lines per heading
    trace.py --ledger <ledger.md> <spec-root>                     hold a material ledger to the
                                                                  material it accounts for and the
                                                                  nodes it names; print the lines
                                                                  still open, the reasons lines
                                                                  were left out by count, the file
                                                                  set and candidates per file

Drift is reported in four classes, because a caller can act on each differently and could act on
none of them if all four arrived as one list. A node the specification no longer holds is
`orphaned`: the fact it named is gone, and no operation here can repair the entry — `--bind`
refuses a node the specification does not hold, and this script is the trace's one writer, so the
finding repeats on every run forever. A node whose text moved is `moved`, and a file that changed
or vanished is `code`; both are true statements about real drift, and each has one route, stated
in the class's own line: `/reconcile` over the bound files re-reads them against the node as it
stands, a delivery of a task implementing the node restamps the files its record names and no
other, and a file gone from the tree is `--release`'s. A file is stamped against the node's text it was last read at, and a bind stamps only the files its
record names: a node bound in two targets and rebound from one keeps the other's files at the
earlier text, and each of those is `moved` on its own until something reads it. A binding a test decides whose test's text changed is `proof`:
the certification was of that text, and until a judgment certifies the test as it now stands the
binding is decided by reading again — its `code` drift, if any, is still listed, and still a
reconciliation's. Only the first is `--prune`'s, and `--prune` touches only it:
dropping a binding whose file moved would discard the one record of which node that code answers
to, which is the whole of what this file keeps.

Left unpruned, the orphaned class is what makes the others unreadable. A tree carrying eighty
stale entries reports eighty-three findings the day three files drift, and nobody reads the three:
the report a caller stops reading is a report that says nothing, however true every line of it is.

`--prune` follows a rename before it drops. A node whose file git moved is the node under a new
identity, not a node that left: the fact stands, the code still answers it, and the binding is
the one link between the two. So where git records the orphaned node's file as renamed to a node
the specification holds now, the binding is rewritten to that identity with its files and its
digest kept — a digest that no longer computes is a `moved` finding on the next `--check`, which
is the true statement about it — and the receipt names both identities. A chain of renames is
followed to its latest link. `--check` says on the orphaned line where git says the node went, so
a reader knows before pruning which entries will be followed and which dropped. No git, no
commit, or no rename, and `--prune` drops the entry as it otherwise would.

`--release` answers the one drift no other form reaches: a bound file the tree no longer holds. A
reconciliation reads a file, and there is nothing to read; `--prune` touches the orphaned class
alone; a bind stamps a file that exists. Left there, the binding reports `code` on every run for
a path nothing will ever restamp. So this form drops the path from every binding that names it,
drops a binding left holding nothing, writes once, and prints a receipt per node — the same
receipt `--replace` prints for a path it stops claiming, because the loss is the same loss. It
refuses a path the tree still holds: a file that exists is reconciled, never released, since the
only thing releasing it would buy is a clean report over a link somebody deleted by hand. And it
refuses the whole call before writing any of it, so a release of three paths of which one still
stands is no release at all.

`--release ... --node <node>` is the release a person decides over a pair a reconciliation read
`nowhere`, the file still in the tree: it drops exactly the named files from that one node's
binding, leaves every other file of the node at the stamp it had, and refuses the whole call
where a pair is not the node's or no record reads it `nowhere`. `--replace` cannot stand in for
it — it writes the entry in full and stamps every file it names at the content it reads now, so
naming the rest restamps files nobody read and leaving them off drops them unread.

The `code` class has the same arithmetic inside itself, and the listing answers it the same way.
One file bound by sixteen nodes drifts sixteen findings the day it changes once — one shared
file buries the report on every edit — so the
listing prints that class per file: one line naming the file, the reason, and every binding the
change staled. The findings are still counted per binding, because that is what they are; the
grouping is the listing's, because the remedy for this class is a reconciliation and a
reconciliation is invoked over a file set — the report is keyed the way the remedy consumes it.

The same arithmetic is what `edits_freely` answers, one class over. A target whose surface changes
for reasons no node governs — a label, a colour, a column's order — produces a `code` finding per
edit, weekly, and buries `moved` and `orphaned` under a list nobody finishes. So a project may name
those targets in `siegard.json`, and `--check` stops listing that class for files sitting under
them. Three things this deliberately is not. It is not per-invocation: the declaration is read from
the project file beside this one, so a check run from anywhere reports the same tree the same way,
and a check over a traced target never loses a finding because a sibling target is exempt. It is
not a change to what is bound — `--bind-record` still writes the link, `moved` still says the
specification shifted under those files, `orphaned` still says the node is gone. And it is not
silence: a receipt says how many findings were held back and `--all` lists them, which is what
keeps a declaration a consumer can measure from becoming one it forgets it made. The per-file
`moved` findings are folded the same way and for the same reason: one line per node, since one
edit of a node bound to forty files is one reading owed, and `--all` lists every file.

`--untraced` is the one report keyed by the tree rather than by the trace. Every other form reads
what a binding holds, so code no delivery wrote and no reconciliation judged is in none of them:
nothing binds it, so nothing drifts. This lists every file git tracks under the target that no
binding names, ranked by directory, and `--convergence` prints the same count beside the node
states. It refuses nothing: most files of a real system carry no domain fact and are never bound,
so the count is a fact about the tree and never a floor to reach.

A context descriptor, `domain/<context>/_context`, is never bound and never staged. It carries a
context's description and classification and no operative claim, so no file holds it and no
return contract can name it: `--bind` refuses it, and so does `--stage --review --node`.

`--bind-record` is the form a delivery uses. An implementation record names every node the source
encodes and
every file each one reached; binding them one invocation at a time pays a full specification
validation and a full read-and-rewrite of the trace per node, and leaves the rule that a bind states
exactly what the record says — never a second judgment about it — resting on prose. This reads the
record: a node it does not name cannot be bound from this form, and one it does cannot be skipped.
The whole of it is refused before anything is written, because a delivery half bound describes a
link nobody made while reading exactly like a complete one. A record naming no node with
`encoded_at` is not a failure: the nodes it answers only by `how` reached no file, a bind with none
is refused, and there is simply nothing to write.

That refusal is over form — a node this specification does not hold, a file that is not there — and
it is not the reconciliation route's judgment. A reconciliation record answers node by node and
binds pair by pair: a pair the judgment did not clear is under no `encoded_at`, and the pairs that
cleared are written — a node whose fact left part of its ground with nothing found against it
binds the files that still hold it, and the file read `nowhere` is a release the receipt hands a
person. Refusing the record over it would make a judgment that resolved
thirty-eight of forty nodes worth exactly as much as one that resolved none, and buy nothing for
it: the two nodes it could not write stay precisely as they were, and what the next `--check`
says about them depends on whether a binding held each pair — `--owed` is the form that says it
either way. What the bind owes instead is a receipt naming them, so a partial bind never reads
like a complete one.

An implementation record's bind is also held to what its runs saw: «`bin/trace.py --bind-record`
refuses a record whose file it would bind where the file's bytes are not what a run that the task's
implementation or proof record points at saw» (SPEC-004 R31). The runs are the record's own and
the proof's beside it, at the same path under `proof/`, because a red suite answered `code` sends
the implementer back into the source after the implementation record was written, and the suite
run that follows is the one that saw the source the bind pins. A file passes where any of those
runs saw its bytes: a path the run's `tree.changed` names, by its digest; any other, by the blob
the run's `HEAD` holds, compared through git so that a checkout filter reads the same both ways. A
run written before the tree was recorded holds nothing of the files to it: the bind names it in a
receipt. A reconciliation record names no run and is never held here.

A bind stamps what a judge read, and the workspace is where the staging recorded what that was.
`--bind-record --workspace <dir>` reads the staging's manifest back — the digest of every staged
file and of every node it pinned — and refuses the whole record where any of them differs from
what stands now: the judgment was over those bytes and that sentence, and a bind over what
replaced them would stamp a claim nobody read, with no later `--check` able to tell, because the
bind writes the new digest itself. The fold holds the same guard at its own moment; the interval
between the fold and the bind is the workspace's to close. An implementation record has no
workspace, and a bind without the flag reads each file fresh and stamps what stands.

`--reconciliation` is the one form here that writes nothing. It holds a reconciliation record —
source that changed outside any task, at `siegard-reconcile/<slug>.md` beside this file — to
`schemas/reconciliation.json`, so that `--bind-record` can then read it exactly as it reads an
implementation record. That split is deliberate and it is the same one the delivery route already
has: `bin/deliver.py` validates an implementation record and this script binds what it says, never
holding a second opinion about a contract it does not own. What is different is that nobody else
owns this one. A reconciliation record has no life outside the trace — it exists to justify a bind
and nothing reads it for any other purpose — so the validation lands here rather than in a script
invented to hold it. The check that matters is the accounting: every path a node claims is a path
the record's own file set names, and every file it names is claimed by a node or declared unbound.
A record that binds a file nobody declared would widen the reconciliation past what a person
scoped, silently, and the trace would carry the result forever.

`--bind` validates <spec-root> the way spec.py does, refuses a node it does not hold, reads that
node's digest and each file's digest fresh, and writes the entry. It is the one bind no record
backs — every skill binds through `--bind-record`, where an implementation or reconciliation
record holds the judgment — so every `--bind` prints a receipt saying the judgment behind this
entry lives nowhere, because the trace it writes reads afterwards exactly like one a record
justified. By default it extends whatever
that node already held: a file this call does not name but an earlier bind of the same node did
stays bound, at the digest that earlier bind recorded, because two tasks landing the same rule in
two different files is not one of them undoing the other's work. A file this call does name is
written at the digest read just now, whether or not an earlier bind already held that path.
`--replace` writes the entry in full instead: a file left off the
list is a file this bind no longer claims — for the case where a fact genuinely moved out of a
file rather than into an additional one. **It substitutes the whole entry, not the files this call
names**, so where two records answer one node, replacing from the second drops what the first
bound. That is legitimate and often intended, and it is never silent: every path a `--replace`
stops claiming is printed as a receipt once the write succeeds, because the trace it leaves is
internally consistent and `--check` would come back clean over the loss. The first bind for a
target root creates the trace file;
every later one is held to the same specification, named once, and a bind naming a different one
is refused rather than silently repointed.

`--owed` is the only form here that reads `siegard-reconcile/` as a corpus, and it exists because
the rest of this script cannot answer the question it answers. A record under that directory
nobody can read is named, never skipped: it may hold an open finding, so `--owed` lists it and
exits non-zero, and `--stage` refuses to run while it stands — an omission guard that borrows a
judgment over a corpus it could not finish reading borrows one no record is known to contest.
Drift is computed from the bindings: a judgment that found against a node writes no binding, so
there is nothing for the next `--check` to compare. Where the pair was bound before, the old
digest still reports it and the report is honest. Where it was not — a node the judge opened as a
candidate, bound to some sibling file and not to this one — or where a later bind stamped the very
content the finding was read in, `--check` is silent, and silent permanently: nothing about that
file has to change again. The findings are never lost — every one is in a record, and
`/siegard-archive` refuses to remove them — and this form is what reads them back: it says which
of three states each finding is in, writes nothing, decides nothing, and every line names the
record its finding came from.

`--encodes` answers the other question the drift report cannot. `--check` is keyed by drift, so a
file is in it because it changed: a file whose bindings are intact is absent from it and reads
exactly like a file the trace binds nothing to. Telling those two apart is what a reconciliation's
locate step needs before it can hand a judge a node set, and the only way to get it was to open the
trace and read the bindings by hand — which is unvalidated, and where a binding is missed the judge
is handed an incomplete node set and the record that results reads exactly like a complete one.

`--encodes --changed` asks that question of what the tree changed rather than of a set a caller
spelled out. Impact runs forward everywhere else here — `spec.py --impact` opens from node
identities somebody already holds, and `--encodes` from paths somebody already listed — and the
question a change actually raises runs the other way: these files moved, which nodes do they
encode. Composing it by hand means converting every path git prints from the toplevel anchor to
the target source root's, and a caller who gets that conversion wrong is handed a refusal per
path rather than an answer. With no `<ref>` the file set is what the working tree holds against
`HEAD`, tracked and untracked alike, which is the set standing before a commit; with one, it is
what the branch changed since that ref. Paths outside the target source root are dropped rather
than refused: a commit that touched a sibling target is an ordinary commit, and the answer over
this target is still the whole answer over this target.

`--convergence` is the one reading that composes what `--check`, `--owed`, `deliver.py
--outstanding` and `plan.py --unplanned` each say alone. Each is correct alone, and a reader
composing them by hand gets the composition wrong in ways that are not visible from any one of
them: a plan `/siegard-archive` removed still planned what it named, an epic's `uncovered` is a
decision, a node honored without being encoded is bound to nothing by design, and a freely-edited
target is stale in fact while held back on purpose. This form encodes those once and answers per
node, by class, in five states — and prints the judged side beside them, kept apart, because a
binding that computes and a record that found against a node are facts about different things.
A query, exit 0 always, no figure.

A CI runs `--check` and reads its exit code: non-zero is drift of any class, and the listing says
which. `moved` is the ordinary state of a tree between a specification's change and the delivery
that answers it, so a caller that runs on every push reads the classes in the listing rather than
the status alone.

`--stage` is `--encodes` carried to where the locate step actually spends: it computes each named
file's node set once, writes it where every consumer of it reads the same copy, and prepares what
each judgment needs before any judgment runs. Into a caller-named workspace it writes a manifest —
the node set per file, the candidate index for the whole batch, and every pair it found omittable —
and one node pack per file: the full text of every node that file's judge must read, each under a
header naming its source path and the digest the bind will stamp. A pack is a reading copy and
never a home — it is derived from the specification at the moment of staging, lives in a workspace
nothing commits, and a judge who doubts a line in it opens the source path its header names. It
exists because a judge's node set is known mechanically before the judge is spawned, and a context
that opens fifteen files one call at a time pays its own accumulated history fifteen times for
content one staged read carries whole. A pair is omittable only where the judgment it would buy
already exists: the binding computes at the file's content as it stands — the pair was judged over
these exact bytes and stamped by that judgment's bind — and no record in `siegard-reconcile/` holds
an open finding against it. Re-judging such a pair buys a second reading of text that did not move,
and what a second reading of unchanged input adds is not confidence. Both halves of that rule are
recomputed by `--bind-record` at bind time; the manifest's list is a preparation, never an
authority. `--stage` also reserves the reconciliation's own ground: it refuses a slug whose record
or returns directory already exists, and creates `siegard-reconcile/<slug>.returns/` empty — the
returns saved there are the evidence the record is folded from, and they outlive the workspace.
`--save-return` writes one there from the subagent's own transcript: the last assistant message,
byte for byte, under the name the fold reads for the staged file. A notification relays that reply
re-rendered for display — an entity-escaped `&gt;` reads as text inside a scalar and parses — so a
return copied from what was shown can carry characters the subagent never wrote. The save then
reports two things read from disk: whether the fold will refuse what was just saved, by the
fold's own rule, while the subagent can still run again inside its wave; and what the wave
still waits for, by name — the one count of pending returns, because the harness delivers
several notifications in one turn and some inside the turn that spawned the wave, and a tally
the session keeps undercounts what has arrived.

`--audit` inverts that one omission, deliberately. Every report keyed by change has a blind spot:
a binding over-broad from the day it was written never drifts, so nothing that watches for drift
ever re-examines it, and the claim stands for as long as the file does. An audit is the
re-judgment of exactly those pairs — the person names a file set whose bindings did not move, and
the staging hands every standing claim to a judge, omitting nothing. Everything downstream is the
ordinary pipeline: a claim the judge confirms is restamped with a record justifying it, a fact
held nowhere blocks its node and hands the `--release ... --node` release ready to run, and a finding
nobody acts on stays in the corpus where `--owed` repeats it. `--rank` is where an audit's file
set comes from: the two accretion counts, files by bindings held and nodes by files bound, stated
as facts — which of them is worth a judge is a person's reading.

A constraint some step of the project's registry `decides` is answered by running that step, not
by a reading. The registry's `commands[].decides` is the join that keeps which command checks a
constraint the project's choice and never the node's; a reading that judged such a pair would
re-decide what the step decides, at a model's recall and at the price of the whole file's
subagent, since one judge is spawned per file and reads it whole. So `--stage` hands no judge
such a pair and lists it in the manifest under `mechanical`, `--check` says which `code` findings
sit on one, `--encodes` marks the binding, and `--rank` counts a file's bindings by whether a
reading decides them at all. The omission guard still runs first: a pair that is current and owes
nothing needs no judge and no run either.

A binding may also be decided by a test, and that is the trace's own join rather than the
registry's. `--stage --certify <file>` takes the person's certifications — a node, the test file(s)
offered as its proof, and the registry step that runs them — refuses a node the named files do not
encode, a proof that is not there or a step the registry does not declare, never omits a pair of a
node being certified, and writes one certification pack per node beside the file packs. The
judgment that certifies is the coverage auditor's and its rule is the whole of the test: the
named tests would fail if the node's fact stopped holding. Its return is saved like every other
under `<slug>.returns/certify__<node>.yaml`; `--fold` reads it against
`schemas/certification-return.json`, and writes `decided_by: test` on a node only where the
auditor answered `covered` and the node's own reading cleared — a certification never rides a node
the judgment refused. Where the auditor answered short of `covered`, the node stays decided by
reading and its entry carries the auditor's `remainder`: whether a test could close what the
offered tests left unexercised. `--owed` lists the testable ones, each with the assertion that
would close it and the file's own count of bindings a reading decides — the saving is per file,
so a node is priced where its judge is paid. `--bind-record` then pins the proof's digests beside the files', so the
binding names the test that decides it and the text that was certified. From there `--check`
reports a changed test under `proof`, a bind over the node carries the certification forward
while the proof's text stands and releases it with a receipt the moment it does not, and every
listing that names a step-decided pair names a test-decided one the same way. What a test decides
is whether the fact holds; which file holds it stays the source's, which is why `files` and their
digests are untouched by any of this.

`--stage --review --demonstrated <proof-record> ...` composes those certifications from the
proofs themselves, for the review route. «Every claim that a test demonstrates a node is carried
to certification by the review that reads the proof» (SPEC-004 R13) — and a proof record's
`tests[]` is where the claim lives, one `demonstrates` per test. Composing the certifications
file from those entries in prose would leave it a step a skill performs in prose, which is a step
that gets skipped. So the staging reads the records: every test naming a node under
`demonstrates` is one entry per node, its `proof` the files of every such test, its `step` the
registry's command whose `role` is `suite` — the one step that proves the work, and the one
`deliver.py` holds to being declared once. A record `deliver.py` did not first hold to its
contract is read defensively, the way every record here is; a node no test claims gets no entry,
and a registry declaring no suite step is a refusal, because a certification with no step to run
its proof is one nothing can ever answer for. The person's `--certify` may ride beside it, for a
claim no proof carries; one node certified from both is refused, the way one node certified twice
in one file already is.

`--stage --rewrite <file>` answers drift no reading needs to answer: a file that changed by a
mechanical rewrite alone — a module specifier gaining a suffix, an import path following a move —
and nothing else. The file declares the rewrite, a `pattern` and a `replacement` as Python's
`re.sub` reads them, and the registry `steps` whose run answers for the rewritten tree. For each
drifted pair the staging recovers the text the binding pinned from git — the commits that touched
the path, newest first, until one holds bytes whose digest is the pin — and hands no judge a pair
whose pinned text, rewritten, is the file as it stands, byte for byte. A pair whose node moved, that
an open finding stands against, whose pinned text git does not hold, or that the rewrite does not
reproduce is judged as without the declaration, and the staging says which and why. The framework
knows no language and learns none here: that the rewrite changes no behavior is the declaration's
claim, the reproduction and the run are its evidence, and a fold whose run did not pass every
named step writes nothing. The record lists the carried pairs under `rewritten` with the commit
each pinned text was read at; `--bind-record` recomputes every reproduction before it writes, keeps
each carried file's `judged` as it stood, and restamps a carried node's certified tests where the
same rewrite reproduced every one that moved. A carried pair was read by no judge, and `--owed`
counts it as neither a clearance nor a finding.

`--carry` answers the one `moved` drift no reading needs to answer: a node whose text changed in
form alone — key order, quoting, wrapping — while what it obliges stayed. For each file of each
binding it recovers from git the node text the file was stamped against and compares its reading
with the node's now, through `spec.reading_of`; where they are equal the pair is restamped to the
node as it stands, «A carried pair is no reading: it clears no finding and closes none»
(SPEC-005 R13). A pair is left as it stood, with the reason on its own line, where git holds no
text at the stamped digest, the reading changed, an open finding stands against it, or a live
plan pins the node at the stamped digest. The file's own digest, its `judged`, `decided_by` and
proof are never touched, so `code` and `proof` drift report as before. A second run carries
nothing the first left.

`--fold` writes the reconciliation record from the subagents' returns, mechanically. Every rule
it applies is a fold over structured answers — a node conforms exactly where every subagent that
read one of its files cleared it; a finding naming a node lands on that node wherever its own judge
stood; a finding naming none holds every node of the file that produced it *that its judge was
handed* — a node a run decided reached no judge, and what answered it is the step's own outcome
rather than a reading's silence about which node it meant; a node whose fact no
named file holds any more binds nothing — and none of those rules asks for judgment, so none of
them is applied by a context that could misremember one. The caller supplies the one part that is
not mechanical: a premise file carrying the person's `title`, `summary`, `target` and per-file
`change` lines. A return that does not satisfy `schemas/conformance-return.json`, answers for a
node set other than the manifest's, or is missing for a staged file refuses the fold naming the
subagent to run again — the correction for an unusable return is a fresh subagent, never a
repair applied to its answer here. The record it writes is validated against
`schemas/reconciliation.json` and its own accounting before it lands, and is then read by
`--reconciliation` and `--bind-record` exactly like one written any other way.

Every path this file holds — `specification`, and every binding's `files[].path` — is relative to
this file's own directory, exactly the way `siegard.json`'s `standard` is. `<target-root>` and
`<file>` on the command line are relative to the target source root instead, the anchor every other
contract in this framework uses — and so is every path a record's `encoded_at` carries; this script
converts, so a caller working the way every other skill already does never computes the git
toplevel itself.

Declared dependencies: PyYAML, jsonschema (this script also imports spec.py and project.py, its
siblings under bin/).

Usage:  trace.py <target-root>
        trace.py --check <target-root> [--all]
        trace.py --check <target-root> --reconcile-set
        trace.py --bind <target-root> <spec-root> <node> <file> [<file> ...] [--replace]
        trace.py --bind-record <target-root> <spec-root> <implementation-record> [--replace]
        trace.py --bind-record <target-root> <spec-root> <reconciliation-record>
                 [--workspace <workspace-dir>] [--replace]
        trace.py --prune <target-root>
        trace.py --release <target-root> <file> [<file> ...] [--node <node>]
        trace.py --carry <target-root> [--node <node> ...]
        trace.py --reconciliation <reconciliation-record>
        trace.py --owed <target-root> [--all] [--plan <work-root>]
        trace.py --encodes <target-root> <file> [<file> ...]
        trace.py --encodes --changed <target-root> [<ref>]
        trace.py --convergence <target-root> <spec-root> <work-root> [--all]
        trace.py --stage <target-root> <spec-root> <slug> <workspace-dir> <file> [<file> ...]
                 [--audit | [--node <node> ...] | --review [--node <node> ...] [--demonstrated <proof-record> ...]
                  | --adopt (--node <node> ... [--outside <file> ...] | --ledger <ledger.md>)]
                 [--certify <certifications-file>] [--rewrite <rewrite-file>]
                 [--concurrency <n>]
        trace.py --save-return <target-root> <workspace-dir> <file> <transcript>
        trace.py --save-returns <target-root> <workspace-dir> <transcripts-dir>
                 [--wait <wave> [--within <seconds>]]
        trace.py --stage-release <target-root> <spec-root> <record> <workspace>
        trace.py --fold <target-root> <workspace-dir> <premise-file> <record> [--run <run-dir>]
        trace.py --encodes --rank <target-root> [--all]
        trace.py --untraced <target-root> [--all]
        trace.py --area <target-root> <path-or-dir> [<path-or-dir> ...]
        trace.py --survey <material.md> [<material.md> ...]
        trace.py --ledger <ledger.md> <spec-root>
        trace.py --help
                print this text and stop
Exit:   0 sound / drift-free / bound / pruned / released / carried / the record holds / nothing is owed /
          staged / folded
        1 problems: an invalid file, drift found, an unsound specification, an unknown node
          or file, a record its contract refuses, a finding no bind closed, a return a
          subagent owes again
        2 cannot run
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path, PurePosixPath
from typing import Callable, NoReturn

CANNOT_RUN = 2

try:
    import yaml
    from jsonschema import Draft202012Validator
except ImportError:  # pragma: no cover - exercised by the environment, not the suite
    print("cannot run: PyYAML and jsonschema are required (pip install pyyaml jsonschema)",
          file=sys.stderr)
    raise SystemExit(CANNOT_RUN)

import plan
import project
import spec
import telemetry

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
TRACE_CONTRACT = PLUGIN_ROOT / "schemas" / "trace.json"
RECONCILE_CONTRACT = PLUGIN_ROOT / "schemas" / "reconciliation.json"
RETURN_CONTRACT = PLUGIN_ROOT / "schemas" / "conformance-return.json"
TRACE_FILE = "siegard-trace.json"
RECONCILE_DIR = "siegard-reconcile"
MANIFEST_FILE = "manifest.json"
RUN_DIR = "run"
# The harness's own ceiling on subagents running at once, read from the refusal it prints past
# it; `--concurrency` overrides it where a harness sets another. Not this framework's number.
CONCURRENCY = 20
# How long `--save-returns --wait` holds one command for a wave: under the ten minutes the
# harness lets a command run, so the wait ends in this command's own receipt and never in the
# harness cutting it. `--within` overrides it where a harness sets another ceiling.
WAIT_WITHIN = 540
WAIT_EVERY = 5.0
WAVE_OPEN = 1


def held_nowhere(held_at: object) -> bool:
    """Whether a judge's `held_at` answers that the node's fact is not in the file. The contract
    asks for the bare word, and judges write it with a reason after it — `nowhere. The file does
    no ranking.` — often enough that comparing the whole string against the word binds a node to
    a file its own judge said does not hold it. The answer is the first word, whatever follows."""
    return isinstance(held_at, str) and re.match(r"\s*nowhere\b", held_at, re.IGNORECASE) is not None

UNSEEN, COVERED, REPORTED = "unseen", "covered", "reported"
UNSTATED_FACT = "unstated"
RESTATED_FACT = "restates"
OWED_CLASSES = {
    UNSEEN: "nothing binds the pair — `--check` has no digest to compare and never will",
    COVERED: "bound at the content on disk now — a bind wrote over the only symptom `--check` "
             "had, and the finding stands under it",
    REPORTED: "the binding is stale, so `--check` already carries this one — the record is what "
              "says what was found",
}

ORPHANED, MOVED, PROOF, CODE = "orphaned", "moved", "proof", "code"
CLASSES = {
    ORPHANED: "bound to a node the specification no longer holds — no bind can repair these, "
              "and `--prune` is the only thing that clears them",
    MOVED: "bound to a node whose text moved since the bind, or a file stamped against an "
           "earlier text of a node a later bind restamped elsewhere; `/reconcile` over the bound "
           "files re-reads them against the node as it stands; a delivery of a task "
           "implementing the node restamps only the files its record names, and the node's "
           "other files stay `moved` until a reading reaches them",
    PROOF: "decided by a test whose text changed since it was certified — the binding is "
           "decided by reading again until a judgment certifies the test as it now stands",
    CODE: "bound to a file that changed or is gone; `/reconcile` over the files re-reads a file "
          "that changed, and `--release` answers one the tree no longer holds",
}
CURRENT, STALE, PLANNED_UNBOUND, DECLARED_UNCOVERED, UNREACHED = (
    "current", "stale", "planned-unbound", "declared-uncovered", "unreached")
CONVERGENCE = {
    CURRENT: "bound, and every binding computes to what was recorded — the specification and the "
             "code stand as they did when the node was last answered",
    STALE: "bound, and some binding no longer computes — `--check` lists each by class, and its "
           "route is that class's",
    PLANNED_UNBOUND: "a task implements it or an epic covers it, and no binding holds it — whether "
                     "the task was delivered, and honored the node without encoding it, is "
                     "`deliver.py --outstanding`'s answer per initiative",
    DECLARED_UNCOVERED: "an epic looked at it and wrote down why it is not being built; a decision "
                        "somebody made, never a gap",
    UNREACHED: "no initiative names it and nothing binds it — a specification describes more than "
               "the work has reached, and this is the part it has not",
}
DECIDED_BY_TEST = "test"
JUDGED = "judged"
NODE_DIGEST = "node_digest"


def stamped_against(entry: dict, held: dict) -> str | None:
    """The node's digest this file was last stamped against. Written per file since a bind
    stamps only the files its record names; a file written before that carries none, and the
    binding's own digest — the node as the entry was last written — is what it was stamped
    against, exactly as every reader took it before the field existed."""
    return held.get(NODE_DIGEST) or entry.get("digest")
# The reason a review writes on a pair it omits. `omitted_problems` reads it back to know the
# omission rests on a judgment and not only on current digests, so it is matched, never paraphrased.
CLEARED_BY_JUDGMENT = ("cleared by a judgment at these bytes: a reconciliation's judgment read "
                       "this pair over the file's content and the node's text as both stand, "
                       "and no finding stands open against it")
RECORD_VERSION = "siegard-reconcile/11"
# What a record says of a pair that stopped holding a fact other files of its node still hold. The
# route is structural, not this text: an entry carrying both `encoded_at` and `observed_at` exists
# only where nothing stands against the node, so each observed pair it does not encode is a release.
RELEASE_OWED = ("the pair that stopped holding it is released by the bind where a second blind "
                "reading also finds it nowhere and the node keeps a current file, and is otherwise "
                "a release a person decides — `--release ... --node` naming that pair alone — and "
                "never one a fold makes")
TESTABLE = "testable"
CERTIFY_PREFIX = "certify__"
RELEASE_PREFIX = "release__"
CERTIFICATION_CONTRACT = PLUGIN_ROOT / "schemas" / "certification-return.json"
SURVEY_CONTRACT = PLUGIN_ROOT / "schemas" / "survey.json"
INTENT_CONTRACT = PLUGIN_ROOT / "schemas" / "intent.json"
INTENT_VERSION = "siegard-intent/1"
LEDGER_CONTRACT = PLUGIN_ROOT / "schemas" / "ledger.json"
FACT_HEADINGS = ("Facts", "Answers", "Vocabularies", "Upstream artifacts")


def home_of(target: Path) -> Path:
    """Where the trace file sits: the same directory `siegard.json` sits in."""
    return project.toplevel_of(target)


def freely_edited(home: Path) -> list[str]:
    """The path prefixes whose `code` findings this tree asked not to be listed, read from the
    project file sitting beside the trace.

    Read here rather than taken as a flag, because which targets those are is the consumer's
    standing declaration and not a thing an invocation gets to answer differently each time. Read
    defensively: a project file that does not parse, or does not declare the field, suppresses
    nothing — `project.py` is what holds that file to its contract and says so properly, and a
    drift report is the wrong place to learn the project file is broken.

    The prefixes come back spelled from this file's own directory, which is the anchor every path
    in the trace already uses, so the comparison below is a prefix test and never a pattern."""
    declared_at = home / project.PROJECT_FILE
    if not declared_at.is_file():
        return []
    try:
        declared = json.loads(declared_at.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    if not isinstance(declared, dict):
        return []
    named = declared.get("edits_freely") or []
    targets = declared.get("targets") or {}
    if not isinstance(named, list) or not isinstance(targets, dict):
        return []
    prefixes = []
    for key in named:
        where = targets.get(key) if isinstance(key, str) else None
        if isinstance(where, str) and where:
            prefixes.append(PurePosixPath(where).as_posix().rstrip("/"))
    return sorted(set(prefixes))


def target_roots(home: Path) -> dict[str, str]:
    """Each target key's source root, spelled from this file's own directory, read from the
    project file sitting beside the trace.

    Read the way `freely_edited()` reads the same file and for the same reason: `project.py` is
    what holds that file to its contract, and a report is the wrong place to learn it is broken.
    What a caller does with a target this map does not hold is the caller's: a record naming one
    is reported rather than anchored on a guess, because its paths are spelled from a root nobody
    can resolve, and resolving them wrongly would name files the judgment never read."""
    declared_at = home / project.PROJECT_FILE
    if not declared_at.is_file():
        return {}
    try:
        declared = json.loads(declared_at.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    if not isinstance(declared, dict):
        return {}
    targets = declared.get("targets") or {}
    if not isinstance(targets, dict):
        return {}
    return {key: PurePosixPath(where).as_posix().rstrip("/")
            for key, where in targets.items()
            if isinstance(key, str) and isinstance(where, str) and where}


def test_scopes_of(home: Path, offset: str) -> list[dict] | None:
    """The scopes the project declares its tests in for the target whose source root is
    `offset`, or None where it declares none — read the way `target_roots()` reads the same file,
    for the same reason. None is not an empty list: a project that has not declared its tests
    has no uncertified file and refuses no test, because nothing says which files those are."""
    declared_at = home / project.PROJECT_FILE
    if not declared_at.is_file():
        return None
    try:
        declared = json.loads(declared_at.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(declared, dict) or not isinstance(declared.get("tests"), dict):
        return None
    for key, where in target_roots(home).items():
        if where == offset.rstrip("/"):
            scopes = declared["tests"].get(key)
            if isinstance(scopes, list) and scopes:
                return [scope for scope in scopes if isinstance(scope, dict)]
    return None


def declared_test(scopes: list[dict] | None, path: str) -> bool:
    """Whether a path spelled from the target source root is one of the target's declared
    tests, read by the one matcher a standard rule's scope is read by."""
    return bool(scopes) and any(project.reaches(scope, path) for scope in scopes)


def from_target(path: str, offset: str) -> str | None:
    """A path spelled from the toplevel, spelled from the target source root instead; None where
    it sits under another target."""
    if offset in (".", ""):
        return path
    prefix = f"{offset.rstrip('/')}/"
    return path[len(prefix):] if path.startswith(prefix) else None


def registry_of(home: Path, offset: str) -> dict | None:
    """The standard the project declares for the target whose source root is `offset`, read as
    YAML and nothing more. `deliver.py --standard` is what holds a registry to its contract, and a
    report is the wrong place to learn it is broken — so a registry that does not parse, or a
    project that declares none for this target, reads as no registry at all. The path is relative
    to the project file's own directory, the way `siegard.json` spells it."""
    declared_at = home / project.PROJECT_FILE
    if not declared_at.is_file():
        return None
    try:
        declared = json.loads(declared_at.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(declared, dict):
        return None
    roots = target_roots(home)
    keys = [key for key, where in roots.items() if where == offset]
    standard = declared.get("standard")
    if isinstance(standard, dict):
        named = next((standard[key] for key in keys if isinstance(standard.get(key), str)), None)
    elif isinstance(standard, str) and len(roots) <= 1:
        named = standard
    else:
        named = None
    if not named:
        return None
    try:
        loaded = spec.load_yaml((home / named).read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        return None
    return loaded if isinstance(loaded, dict) else None


def decided_constraints(home: Path, offset: str) -> dict[str, list[str]]:
    """Every constraint a step of this target's registry `decides`, with every step that does.

    Several steps may decide one constraint, and a registry writing it that way is saying each
    decides a part: a lint that finds no forbidden import decides half of "the domain reaches
    infrastructure only through ports", and the test that finds no second implementer decides the
    other. So they come back as a list and every one of them has to pass — keyed by name alone,
    one would silently win by its position in the file and the evidence the other named would
    never be run.

    This is the join `standard.json` holds so that which command checks a constraint stays the
    project's choice and never the node's. A binding on one of these is a pair a reading would
    re-decide at a model's recall, when the step already decides it over the tree — so every form
    here that hands pairs to a judge or lists them names these apart, and a caller that runs the
    step knows which pairs its run answers."""
    registry = registry_of(home, offset)
    decided: dict[str, list[str]] = {}
    for command in (registry or {}).get("commands") or []:
        if not isinstance(command, dict) or not isinstance(command.get("step"), str):
            continue
        for identity in command.get("decides") or []:
            if isinstance(identity, str) and command["step"] not in decided.setdefault(identity, []):
                decided[identity].append(command["step"])
    return decided


def offset_of(target: Path, home: Path) -> str:
    """The target source root spelled from the trace's own directory — `.` where the two are one."""
    return Path(os.path.relpath(target.resolve(), home.resolve())).as_posix()


def under(path: str, prefixes: list[str]) -> bool:
    """Whether one path of the trace sits under any of those prefixes. A prefix of `.` — a target
    that is the toplevel itself — reaches everything, which is what a project declaring its whole
    tree freely edited asked for."""
    parts = PurePosixPath(path).parts
    for prefix in prefixes:
        if prefix in (".", ""):
            return True
        if parts[:len(PurePosixPath(prefix).parts)] == PurePosixPath(prefix).parts:
            return True
    return False


def cannot_run(message: str) -> NoReturn:
    """Refuse and stop. A trace this script cannot read is never repaired into a default: the
    file is the record, and a default would bind against a record nobody wrote."""
    print(f"cannot run: {message}", file=sys.stderr)
    raise SystemExit(CANNOT_RUN)


def trace_path(target: Path) -> Path:
    return home_of(target) / TRACE_FILE


def load(target: Path) -> dict | None:
    """The trace declared at <target-root>, or None where none has been bound yet.

    A trace that does not parse, or that parses to anything but a mapping, is refused here rather
    than carried further. This is the one file the framework keeps after a plan is history, and
    it is one of the two that conflict in a worktree batch — so a trace holding merge markers is
    a state that happens, and every form of this script would otherwise end in a traceback over
    it instead of saying which file to fix."""
    path = trace_path(target)
    if not path.is_file():
        return None
    try:
        declared = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as broken:
        cannot_run(f"{path} does not parse: {broken}")
    if not isinstance(declared, dict):
        cannot_run(f"{path} holds a {type(declared).__name__}, not a trace; a trace is an object "
                   f"with a specification and its bindings")
    return declared


def problems_of(declared: dict) -> list[str]:
    """Everything wrong with a trace on its own terms: the schema, plus one entry per node."""
    schema = json.loads(TRACE_CONTRACT.read_text(encoding="utf-8"))
    problems = [f"{'.'.join(str(part) for part in error.absolute_path) or 'top level'}: "
                f"{error.message}"
                for error in sorted(Draft202012Validator(schema).iter_errors(declared), key=str)]
    counted: dict[str, int] = {}
    for entry in declared.get("bindings") or []:
        if isinstance(entry, dict) and isinstance(entry.get("node"), str):
            counted[entry["node"]] = counted.get(entry["node"], 0) + 1
    problems += [f"bindings: {node} is bound {count} times; one entry per node"
                 for node, count in sorted(counted.items()) if count > 1]
    return problems


def drift_of(declared: dict, home: Path,
             steps_for: Callable[[dict], set[str] | None] | None = None
             ) -> tuple[list[tuple[str, str, str | None, str]], list[str]]:
    """Every binding that no longer computes to what was recorded for it, each under the class its
    remedy belongs to — and, separately, whatever stopped the reading before any of that.

    A finding carries the path it is about where it has one, so that a caller filtering by where
    the file sits reads the path rather than the sentence. The classes about a node carry none:
    a node moved or gone is not a fact about any one file.

    The classes are not three flavours of one fact, and a caller who cannot tell them apart cannot
    act on any of them. `orphaned` is the one only `--prune` fixes: the node left the specification, `--bind` refuses a node the specification does not hold, and this
    script is the trace's one writer — so the entry stays, its finding repeats on every run, and a
    file drift that arrived today reads as one more line in a list nobody finishes. `moved` and
    `code` are the drift this file exists to report, and neither is `--prune`'s business: a
    reconciliation over the files, or the delivery that implements the node, is the answer, and
    dropping the entry instead would throw away the one record of which node that code answers
    to. The one `code` finding no reading reaches — a file the tree no longer holds — is
    `--release`'s, which drops the path and nothing else. An orphaned finding says where git
    records the node's file as having gone, when it does: the reader of the report is deciding
    whether to prune, and which entries a prune will follow rather than drop is part of that.

    Refusals come back apart from findings because they are not findings. A specification that does
    not resolve or does not hold together says nothing about any binding — reporting `orphaned` for
    every node of a specification nobody could read would be this script inventing drift out of its own
    blindness.

    A `code` finding's message carries the reason alone — the node and the path already ride the
    tuple's own slots, and the report lists this class per file (`code_report`), so a message
    restating either would be parsed back out of prose to group it. The pinned digests are not in
    the message either: the trace file holds them, and a reconciliation reads them there."""
    spec_root = home / declared["specification"]
    if not spec_root.is_dir():
        return [], [f"specification: {spec_root} is not a directory; "
                    f"{declared['specification']} no longer resolves"]
    nodes, node_problems = spec.collect(spec_root, spec.contracts())
    node_problems += spec.cross_problems(nodes, spec_root)
    if node_problems:
        return [], [f"specification: {spec_root} is not sound; run spec.py against it directly"]

    findings: list[tuple[str, str, str | None, str]] = []
    for entry in declared.get("bindings") or []:
        node_id, digest = entry["node"], entry["digest"]
        current = nodes.get(node_id)
        if current is None:
            findings.append((ORPHANED, node_id, None,
                             f"{node_id}: no longer in the specification; the binding is stale"))
        elif current["digest"] != digest:
            findings.append((MOVED, node_id, None,
                             f"{node_id}: bound at {digest}, now {current['digest']}; "
                             f"the specification moved since this bind"))
        else:
            # The node stands where the entry was last written, and a file of it may still have
            # been stamped against an earlier text: a bind restamps the files its record names,
            # and the rest keep the digest they were read against. Such a file is `moved` on its
            # own — nobody read it against the node as it stands — and a reader who saw only the
            # entry's digest would take the whole node for current.
            for file_entry in entry.get("files") or []:
                stamped = stamped_against(entry, file_entry)
                if stamped != digest:
                    findings.append((MOVED, node_id, file_entry["path"],
                                     f"{node_id}: {file_entry['path']} was stamped against "
                                     f"{stamped}, and the node now reads {digest}; a later bind "
                                     f"restamped the node on other files and nobody read this "
                                     f"one against it"))
        for file_entry in entry.get("files") or []:
            where = file_entry["path"]
            path = home / where
            if not path.is_file():
                findings.append((CODE, node_id, where, "the file no longer exists — `--release` "
                                                       "is what answers a deleted file"))
                continue
            if spec.digest_of(path) != file_entry["digest"]:
                findings.append((CODE, node_id, where, "the file changed without a rebind"))
        # A test-decided binding's proof is pinned the way its files are, and moves the same way;
        # what differs is the remedy — a fresh certification of the test as it now stands, never
        # a rebind of the file — so the class is its own.
        if entry.get("decided_by") == DECIDED_BY_TEST:
            declared_steps = steps_for(entry) if steps_for is not None else None
            if declared_steps is not None and entry.get("step") not in declared_steps:
                findings.append((PROOF, node_id, None,
                                 f"{node_id}: certified as decided by the step "
                                 f"`{entry.get('step')}`, which the project's registry no longer "
                                 f"declares; nothing can run it, so the binding is decided by "
                                 f"reading until a judgment certifies it against a step that "
                                 f"exists"))
            for proof_entry in entry.get("proof") or []:
                where = proof_entry["path"]
                path = home / where
                if not path.is_file():
                    findings.append((PROOF, node_id, where,
                                     f"{node_id}: certified over {where}, and the test no longer "
                                     f"exists; the binding is decided by reading until a judgment "
                                     f"certifies a test that does"))
                elif spec.digest_of(path) != proof_entry["digest"]:
                    findings.append((PROOF, node_id, where,
                                     f"{node_id}: certified over {where}, whose text changed "
                                     f"since; the binding is decided by reading until a judgment "
                                     f"certifies the test as it now stands"))
    orphaned = [finding[1] for finding in findings if finding[0] == ORPHANED]
    if orphaned:
        followed = rename_targets(spec_root, orphaned, nodes)
        findings = [(cls, node_id, where,
                     f"{why} — renamed to {followed[node_id]}; `--prune` follows it"
                     if cls == ORPHANED and node_id in followed else why)
                    for cls, node_id, where, why in findings]
    return findings, []


def renamed_nodes(spec_root: Path) -> dict[str, str]:
    """Every node identity git records as renamed under the specification root, mapped to the
    identity its file carries now — the latest link of a chain. Empty where git is not on this
    machine, does not hold the root, or holds no commit: a rename nobody committed is a rename
    nothing can read, and the answer then is the one `--prune` gives without it."""
    try:
        probe = subprocess.run(["git", "-C", str(spec_root), "log", "-M", "--diff-filter=R",
                                "--name-status", "--format=", "--", "."],
                               capture_output=True, text=True)
    except OSError:
        return {}
    if probe.returncode != 0:
        return {}
    toplevel = project.toplevel_of(spec_root)
    try:
        prefix = spec_root.resolve().relative_to(toplevel.resolve()).as_posix()
    except ValueError:
        return {}

    def identity_of(spelled: str) -> str | None:
        path = PurePosixPath(spelled)
        if path.suffix != ".md":
            return None
        if prefix != ".":
            if path.parts[:len(PurePosixPath(prefix).parts)] != PurePosixPath(prefix).parts:
                return None
            path = PurePosixPath(*path.parts[len(PurePosixPath(prefix).parts):])
        return "/".join(path.with_suffix("").parts) or None

    later: dict[str, str] = {}
    for line in probe.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) != 3 or not parts[0].startswith("R"):
            continue
        old, new = identity_of(parts[1]), identity_of(parts[2])
        if old is None or new is None or old == new:
            continue
        if old.endswith(".log") or new.endswith(".log"):
            continue  # a decision log moves with its node; the node's own rename is the record
        later.setdefault(old, new)

    def latest(identity: str) -> str:
        seen = {identity}
        while identity in later and later[identity] not in seen:
            identity = later[identity]
            seen.add(identity)
        return identity

    return {old: latest(old) for old in later}


def rename_targets(spec_root: Path, orphaned: list[str],
                   nodes: dict[str, dict]) -> dict[str, str]:
    """Each orphaned node whose file git moved to a node the specification holds now, mapped to
    that identity. A rename whose target is gone too is no rename to follow."""
    if not orphaned:
        return {}
    renamed = renamed_nodes(spec_root)
    return {old: renamed[old] for old in orphaned if old in renamed and renamed[old] in nodes}


def traced_files_of(target: Path, home: Path, files: list[str]) -> tuple[list[dict], list[str]]:
    """Each named file as the trace stores it: the path re-anchored on this file's own directory,
    and the digest read now. A file that does not exist is a problem rather than an omission —
    binding a node to a path nothing holds would record a link to nowhere.

    The refusal names the anchor, because the anchor is what is usually wrong. Every path this
    script prints back — a drift finding, an entry of the trace — is spelled from the target's git
    toplevel, and every path it reads is spelled from the target source root. A caller who copies
    one into the other gets a path that is neither, and `<target>/<target>/...` is a stranger thing
    to be handed than the reason it happened."""
    offset = Path(os.path.relpath(target.resolve(), home.resolve()))
    entries, problems = [], []
    claimed: set[str] = set()
    for given in files:
        source = target / given
        if not source.is_file():
            said = (f"{source} does not exist; a path is read relative to {target}, the "
                    f"target source root, never from the repository around it")
            # The commonest wrong spelling is the right path under the toplevel anchor — this
            # script's own output spells paths that way, so a caller copying one back in makes
            # exactly this error. Naming the rule alone sent each occurrence into its own
            # fix-and-rerun cycle; handing the corrected spelling ends the class in one.
            anchored = home / given
            if anchored.is_file():
                try:
                    corrected = anchored.resolve().relative_to(target.resolve()).as_posix()
                    said += (f" — the file stands at {anchored}, which is the toplevel's "
                             f"spelling; from the target it is `{corrected}`")
                except ValueError:
                    said += (f" — a file does stand at {anchored}, and it sits outside "
                             f"{target}, where no binding can name it")
            problems.append(said)
            continue
        try:
            source.resolve().relative_to(target.resolve())
        except ValueError:
            # The sentence above is the whole rule, and `../` is the one spelling that passes
            # `is_file()` while breaking it. Stored unnormalised it would also alias: one file
            # under two spellings is two entries no reader can tell apart.
            problems.append(f"{given} climbs out of {target}, the target source root; a bound "
                            f"path is read from inside it, never from the repository around it")
            continue
        stored = given if str(offset) == "." else (offset / given).as_posix()
        if stored in claimed:
            problems.append(f"{stored} is named twice in one bind; a second entry for one path "
                            f"carries nothing the first does not, and every later reading of the "
                            f"trace would count the file twice")
            continue
        claimed.add(stored)
        entries.append({"path": stored, "digest": spec.digest_of(source)})
    return entries, problems


def fold(declared: dict, node_id: str, digest: str, traced_files: list[dict],
         replace: bool, certification: dict | None = None) -> tuple[int, list[str]]:
    """Fold one binding into the trace in place; say how many files that node now holds, and which
    ones this call stopped claiming.

    Extending what the node already held is the default: two tasks landing one node in two
    different files is not one of them undoing the other's work. `--replace` writes the entry in
    full instead, for the case where a fact genuinely moved out of a file rather than into an
    additional one.

    The second return value is why this reports at all. `--replace` substitutes the whole entry,
    not the files this call names, so a path an earlier bind put there and this one leaves off is
    gone — and gone invisibly, because the trace it writes is internally consistent and `--check`
    comes back clean over it. That is the same silent loss the union default exists to end,
    surviving behind a flag. Nothing here refuses it: dropping a file is exactly what `--replace`
    is for, and the caller who omitted a vanished path meant to. What this owes is the receipt —
    the two sides are both in hand at this moment, and one of them would otherwise be discarded
    unread.

    Paths, never records. Which delivery put a file here is not something this file stores, so the
    receipt names what stopped being claimed and says nothing about who claimed it."""
    existing = next((entry for entry in declared["bindings"]
                     if entry.get("node") == node_id), None)
    given = {entry["path"] for entry in traced_files}
    dropped = (sorted(entry["path"] for entry in existing.get("files") or []
                      if entry["path"] not in given)
               if replace and existing is not None else [])
    stamped_now = [dict(entry, **{NODE_DIGEST: digest}) for entry in traced_files]
    if replace or existing is None:
        files = stamped_now
    else:
        # A file this bind does not name keeps the digest it was stamped against — the entry's
        # own where it carried none — so the node moving on is drift on that file, never a
        # restamp nobody read.
        files = [dict(entry, **{NODE_DIGEST: stamped_against(existing, entry)})
                 for entry in existing.get("files") or [] if entry["path"] not in given] + stamped_now
    files = sorted(files, key=lambda entry: entry["path"])
    bindings = [entry for entry in declared["bindings"] if entry.get("node") != node_id]
    written = {"node": node_id, "digest": digest, "files": files}
    # The certification is the caller's to supply, fresh from a record or carried from the entry
    # this write replaces; supplied, it is written whole, and absent, the binding is a reading's.
    if certification is not None:
        written["decided_by"] = DECIDED_BY_TEST
        written["step"] = certification["step"]
        written["proof"] = sorted(certification["proof"], key=lambda entry: entry["path"])
    bindings.append(written)
    declared["bindings"] = sorted(bindings, key=lambda entry: entry["node"])
    return len(files), dropped


def carried_certification(declared: dict, node_id: str,
                          home: Path) -> tuple[dict | None, str | None]:
    """The certification the node's standing entry holds, carried whole — and the receipt where
    its proof's text no longer stands.

    A bind rewrites the whole entry, and a bind over a file the node encodes is not a judgment
    about the test that decides the node — so the certification is carried forward, not dropped
    with the entry it rode. It is carried whether or not the proof's digests still compute. A
    test whose text changed is what `--check` reports under `proof`, and what every reader of a
    certification recomputes before trusting it: `test_decided` holds a certification live only
    while its proof's bytes are the certified ones, so a carried certification over moved text
    decides nothing, stages nothing into a mechanical tier, and is re-read by the next judgment
    exactly as an uncertified node is. Dropping it instead would throw away the one record of
    which test decided the node — and drop it silently, since the entry written afterwards reads
    exactly like one never certified, and no report ever says a certification was lost. Kept, the
    loss is a `proof` finding with its route: a reconciliation that certifies the test as it now
    stands. The receipt says so at the one moment both sides are in hand."""
    existing = next((entry for entry in declared.get("bindings") or []
                     if entry.get("node") == node_id), None)
    if existing is None or existing.get("decided_by") != DECIDED_BY_TEST:
        return None, None
    carried = {"step": existing["step"], "proof": list(existing["proof"])}
    stale = []
    for proof_entry in existing.get("proof") or []:
        source = home / proof_entry["path"]
        if not source.is_file() or spec.digest_of(source) != proof_entry["digest"]:
            stale.append(proof_entry["path"])
    if stale:
        return carried, (f"  {node_id} is decided by a test whose text moved: "
                         f"{', '.join(stale)} changed since it was certified. The certification "
                         f"is carried as it was, decides nothing until the test is certified as it "
                         f"now stands, and `--check` reports it under `proof` until a "
                         f"reconciliation does — or a judgment refuses it")
    return carried, None


def certified(node_id: str, certification: dict) -> str:
    """The receipt for a certification written. A statement, and the one place the act is said at
    the moment it happens: the entry afterwards carries the fields, and nothing else says a bind
    just changed what decides a node."""
    return (f"  {node_id} is decided by a test from here: step `{certification['step']}` over "
            f"{', '.join(entry['path'] for entry in certification['proof'])}; a drift on its files "
            f"is that step's to answer, a drift on the test is a fresh certification's")


def released(node_id: str, dropped: list[str], act: str = "--replace") -> str:
    """The receipt for what a `--replace` stopped claiming, or what a `--release` dropped. A
    statement, never a warning: the ordinary use of either is a file that genuinely left, and an
    alarm on the correct path is an alarm nobody reads by the third time. It ends by pointing at
    where the entry before this write survives if it survives anywhere, which is git — stated as
    a direction rather than a guarantee, because a trace that was never committed has no earlier
    state to return to."""
    if act == "--node":
        return (f"  --release released {len(dropped)} pair(s) a reconciliation read `nowhere`; "
                f"{node_id} no longer claims {', '.join(dropped)}, and every other file it is "
                f"bound to keeps the stamp it had. The link those pairs held is gone from here, "
                f"and the last committed trace is where it survives if anywhere")
    if act == "--release":
        return (f"  --release released {len(dropped)} path(s) the tree no longer holds; "
                f"{node_id} no longer claims {', '.join(dropped)}. The link those paths held is "
                f"gone from here, and the last committed trace is where it survives if anywhere")
    return (f"  --replace released {len(dropped)} path(s) this call did not name; "
            f"{node_id} no longer claims {', '.join(dropped)}. Where the fact moved out of those "
            f"files, that is what --replace is for; where another delivery had bound one of them, "
            f"that binding is gone from here, and the last committed trace is where it survives "
            f"if anywhere")


def emptied(node_id: str) -> str:
    """The receipt for a binding a `--release` dropped whole: its last path left the tree, so the
    entry linked the node to nothing. Said apart from the path receipt, because a node the trace
    stopped holding is a different fact from a path a node stopped claiming, and the route back
    is named where the loss is."""
    return (f"  {node_id} held nothing else and is gone from the trace; a delivery of a task "
            f"implementing it, or a reconciliation over the files that hold its fact now, is what "
            f"binds it again")


def unrecorded(node_id: str) -> str:
    """The receipt for a bind no record backs. A statement, never a refusal: `--bind` is the
    general form and stays open — it is the one door a tree with untraced code has — but every
    other bind this framework writes rests on a record that says which node the source encodes
    and why, and this one rests on the caller's say-so alone. The receipt is the only trace of
    that difference, because the entry this bind writes reads afterwards exactly like one a
    record justified — and how often this line shows up in reports is what will say whether the
    raw form costs more than it serves."""
    return (f"  this binding rests on no record: --bind wrote what the caller stated, and the "
            f"judgment behind it lives nowhere a reader can reopen. A delivery's record or a "
            f"reconciliation is the recorded route — for a hand edit over bound source, "
            f"/reconcile writes the same binding with the judgment kept. The trace carries no "
            f"mark of the difference on {node_id}; this line is the only one")


def stale_after(declared: dict, home: Path, acted: dict[str, str],
                bound: set[str]) -> list[tuple[str, str, str]]:
    """The bindings this act left stale, found at the one moment both sides are in hand.

    A bind restamps only the nodes it was handed, and of those only the files its record names.
    That leaves three kinds of binding asserting what the tree no longer holds, all knowable right
    now and all silent afterwards until somebody runs `--check`: another node's binding over a
    path this act just restamped — the fresh digest is already in memory and differs — a path a
    bound node carried forward from an earlier bind whose file changed on its own, and a path a
    bound node carried forward that was last read against an earlier text of the node. Only this
    act's neighborhood is read — the bound nodes' own entries and the paths this act wrote, never
    the whole trace: a receipt that restated every standing drift would bury the ones this act
    just made or met."""
    stale = []
    for entry in declared["bindings"]:
        node = entry["node"]
        for held in entry.get("files") or []:
            path, stored = held["path"], held["digest"]
            if node not in bound:
                if path in acted and stored != acted[path]:
                    stale.append((node, path, "this act restamped the file under another node"))
            elif path not in acted:
                source = home / path
                if not source.is_file():
                    stale.append((node, path,
                                  "carried forward from an earlier bind, and the file is gone"))
                elif spec.digest_of(source) != stored:
                    stale.append((node, path, "carried forward from an earlier bind, and the "
                                              "file has since changed"))
                if stamped_against(entry, held) != entry["digest"]:
                    stale.append((node, path, "carried forward from an earlier bind, and last "
                                              "read against an earlier text of the node"))
    return sorted(stale)


def code_report(findings: list[tuple[str, str, str | None, str]]) -> list[str]:
    """The `code` class, listed per file rather than per binding.

    A file bound by sixteen nodes that changes once is one act to take, not sixteen lines to
    read — one shared file buries
    the report every time it moves. The remedy for this class is a reconciliation, and a
    reconciliation is invoked over a file set, so the listing is keyed the way the remedy
    consumes it: one line per file, naming every binding the change staled. Nothing about the
    findings themselves changes — the tally still counts bindings, `suppressed()` still counts
    both, and the trace still holds one entry per node — grouping is the listing's business
    and stops there."""
    grouped: dict[tuple[str, str], list[str]] = {}
    for _, node_id, where, why in findings:
        grouped.setdefault((where, why), []).append(node_id)
    return [f"{where}: {why} — {len(nodes)} binding(s): {', '.join(sorted(nodes))}"
            for (where, why), nodes in sorted(grouped.items())]


def suppressed(held: list[tuple[str, str, str | None, str]], prefixes: list[str]) -> str:
    """The receipt for the `code` findings a declared target held back. A count, never silence,
    and it follows the same discipline `released()` already sets for the trace's other loss: what
    a report stops saying it says once, in a line, so the reader can tell a clean tree from a tree
    whose findings were filed elsewhere. Without it the declaration would be the one thing in this
    framework a consumer could turn on and never measure again.

    The number is the point rather than the list, which is why the paths are behind `--all`: a
    surface that moves weekly produces this count by the hundred, and reprinting them here would
    rebuild exactly the unreadable report the declaration exists to prevent."""
    files = sorted({finding[2] for finding in held})
    return (f"  suppressed {len(held)} `code` finding(s) over {len(files)} file(s) under "
            f"{', '.join(prefixes)} — declared freely edited in {project.PROJECT_FILE}. "
            f"`--all` lists them, and that list is what /check-source reads to hold those files "
            f"to the rules a reading decides")


def partitioned(findings: list[tuple[str, str, str | None, str]],
                prefixes: list[str]) -> tuple[list, list]:
    """The findings a report lists, and the `code` findings a freely-edited target holds back.

    One home for the partition, because two readers now compute it: the drift report, and the
    session-start receipt that prints its tally. A second copy of this predicate would be a
    receipt that counts a suppression the report does not, and the two disagreeing about what a
    tree holds is worse than neither existing."""
    def held_back(finding) -> bool:
        return finding[0] == CODE and bool(finding[2]) and under(finding[2], prefixes)
    # Partitioned by the predicate rather than by membership in the held list: two findings that
    # compare equal would suppress each other, and a membership test walks that list once per
    # finding.
    return ([f for f in findings if not held_back(f)], [f for f in findings if held_back(f)])


def work_root_of(home: Path, field: str = "work_root") -> Path | None:
    """The work root the project file declares — or the root another field names — read as
    defensively as `freely_edited` reads its field: a project file that does not parse or
    declares none leaves the reconcile set without the list a live plan would have kept out of
    it, and says so on its own line."""
    declared_at = home / project.PROJECT_FILE
    if not declared_at.is_file():
        return None
    try:
        declared = json.loads(declared_at.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    named = declared.get(field) if isinstance(declared, dict) else None
    return home / named if isinstance(named, str) and named else None


def live_implementers(work_root: Path | None,
                      delivery_root: Path | None = None) -> dict[str, list[str]]:
    """Node -> every task of a live initiative that implements it and is not yet delivered, as
    `<slug> <task id>`. A closed initiative implements nothing now, and a task whose
    implementation record exists has already restamped what its delivery will ever restamp. A
    task carrying `stands` is never one: its delivery binds nothing, and the reconciliation over
    its files is the door its own refusal names — «A task carrying `stands` binds nothing at its
    delivery, so it leaves no file to a delivery» (SPEC-004 R34)."""
    held: dict[str, list[str]] = {}
    if work_root is None or not work_root.is_dir():
        return held
    for initiative in sorted(p for p in work_root.iterdir() if p.is_dir()):
        if (initiative / plan.CLOSURE_FILE).is_file() or not (initiative / "task").is_dir():
            continue
        nodes, _ = plan.collect(initiative, plan.contract())
        for nid, node in nodes.items():
            if not nid.startswith("task/"):
                continue
            if delivery_root is not None and (
                    delivery_root / initiative.name / "implementation"
                    / f"{nid.removeprefix('task/')}.md").is_file():
                continue
            if spec.listed(node.get("front") or {}, "stands"):
                continue
            for ref in spec.listed(node.get("front") or {}, "implements"):
                if isinstance(ref, str):
                    held.setdefault(ref, []).append(f"{initiative.name} {nid}")
    return held


def uncommitted_under(home: Path, root: Path) -> set[str]:
    """The paths git reports pending under one root, spelled from the toplevel."""
    done = subprocess.run(["git", "-C", str(home), "status", "--porcelain", "--", str(root)],
                          capture_output=True, text=True)
    if done.returncode != 0:
        return set()
    return {line[3:].strip() for line in done.stdout.splitlines() if len(line) > 3}


def free_slug(home: Path, label: str | None) -> str:
    """A slug no reconciliation holds yet: `reconcile-<UTC date>`, the target key after it where
    the set is one of several, and the first `-<n>` from 2 that frees it. The staging refuses a
    slug whose record or returns directory exists; a name printed free by the same test is a door
    handed whole, and a person asked for a name the tree already decides is a stop for nothing."""
    from datetime import datetime, timezone
    base = f"reconcile-{datetime.now(timezone.utc):%Y%m%d}" + (f"-{label}" if label else "")
    taken = home / RECONCILE_DIR
    slug, n = base, 1
    while (taken / f"{slug}.md").exists() or (taken / f"{slug}.returns").exists():
        n += 1
        slug = f"{base}-{n}"
    return slug


def reconcile_set_report(declared: dict, home: Path, target: Path,
                         listed: list[tuple[str, str, str | None, str]],
                         held: list[tuple[str, str, str | None, str]]) -> list[str]:
    """The file set one `/reconcile` over a target reads, composed from the drift the report
    above listed, and — kept apart, each under the reason — the files it leaves out.

    The remedy for `code` and `moved` is one reconciliation over a file set, and the drift
    report lists them the other way round: `code` per file, `moved` per node. A reader composing
    the set by hand from the two listings answers it wrongly in a way nothing above catches —
    a node's files taken for one file's nodes, a file of another target taken for this one's, a
    node whose text is pending in the working tree reconciled against text the next checkout
    erases. So the set is printed here, spelled from the target source root the way
    `/reconcile` reads it. Where the root this was invoked over holds more than one target the
    project declares, one set is printed per target, each from its own root: a reconciliation
    is invoked over one target, and a set spelled from the toplevel is a set the staging
    refuses. A file under no declared target is listed apart, spelled from the toplevel.

    The set is composed from the findings the report listed, never from the ones it held back:
    a `code` finding under a target declared freely edited is answered by `/check-source` and
    the next review, and a set that named those files would reconcile what the project said
    not to. The count held back is said.

    Three things are left out and said: a file bound to a node whose own file is uncommitted
    under the specification root — a bind stamps the digest on disk, and a digest of pending
    text is a binding to a specification that may never exist; a file bound to a node whose
    entry moved and which a live task not yet delivered implements — that task's delivery
    rebinds the node, and a reconciliation first pays the reading twice, unless the task carries
    `stands`, whose delivery binds nothing; and a certified test that changed, which a certification the person offers
    answers, never a reading owed. Any of the three the person still wants read is named to
    `/reconcile` by hand, which is why each is listed by path. A file gone from the tree is no reading at all: the
    staging refuses a path that does not exist, and `--release` is what answers it, so it is
    named apart with its node."""
    spec_relative = declared["specification"]
    spec_root = home / spec_relative
    offset = offset_of(target, home)
    files_of: dict[str, list[str]] = {}
    for entry in declared.get("bindings") or []:
        files_of[entry["node"]] = [f["path"] for f in entry.get("files") or []]
    pending = uncommitted_under(home, spec_root)
    implementers = live_implementers(work_root_of(home), work_root_of(home, "delivery_root"))
    roots = target_roots(home)
    declared_under = {key: root for key, root in roots.items() if under(root, [offset])}
    if len(declared_under) > 1 or (declared_under and set(declared_under.values()) != {offset}):
        blocks = sorted(declared_under.items(), key=lambda kv: kv[1])
    else:
        blocks = [(next(iter(declared_under), None), offset)]

    def node_pending(node_id: str) -> bool:
        return f"{PurePosixPath(spec_relative) / (node_id + '.md')}" in pending

    def block(label: str | None, root: str, exclude: list[str]) -> list[str]:
        def within(path: str) -> bool:
            return under(path, [root]) and not under(path, exclude)

        def spelled(path: str) -> str:
            return path if root == "." else PurePosixPath(path).relative_to(root).as_posix()

        reasons: dict[str, set[str]] = {}
        retained: dict[str, set[str]] = {}
        planned: dict[str, set[str]] = {}
        proofs: dict[str, set[str]] = {}
        gone: dict[str, set[str]] = {}
        for cls, node_id, where, _ in listed:
            if cls == CODE:
                if where and within(where):
                    if (home / where).is_file():
                        reasons.setdefault(where, set()).add("code")
                    else:
                        gone.setdefault(where, set()).add(node_id)
            elif cls == MOVED:
                for path in ([where] if where else files_of.get(node_id, [])):
                    if not within(path):
                        continue
                    if not (home / path).is_file():
                        gone.setdefault(path, set()).add(node_id)
                    elif node_pending(node_id):
                        retained.setdefault(path, set()).add(node_id)
                    elif where is None and node_id in implementers:
                        # Only a node whose entry moved is a delivery's to answer: a file the
                        # node carries at an earlier text after a later bind is one no delivery
                        # restamps unless its record names it, so it stays in the set.
                        planned.setdefault(path, set()).add(node_id)
                    else:
                        reasons.setdefault(path, set()).add(f"moved: {node_id}")
            elif cls == PROOF:
                for path in files_of.get(node_id, []):
                    if within(path):
                        proofs.setdefault(path, set()).add(node_id)
        for path in list(reasons):
            if path in retained or path in planned:
                # A file is one reading: where one of its nodes holds it back, the set does not
                # name it, and the line that holds it back says every node the reading would
                # have covered.
                kept = retained if path in retained else planned
                kept[path].update(r.removeprefix("moved: ") for r in reasons.pop(path)
                                  if r != "code")
        named = f"target {label} ({root})" if label else (
            "files under no declared target, spelled from the toplevel" if root == "."
            else root)
        lines = [f"\nreconcile set over {named}, spelled from the target source root — one "
                 f"/reconcile invocation reads it whole:"]
        if reasons:
            for path in sorted(reasons):
                lines.append(f"  {spelled(path)}  ({', '.join(sorted(reasons[path]))})")
            lines.append(f"  {len(reasons)} file(s)")
            lines.append(f"  free slug: {free_slug(home, label)}")
        else:
            lines.append("  nothing: no drift this target holds is a reconciliation's to read")
        if retained:
            lines.append(f"retained — bound to a node whose file is uncommitted under "
                         f"{spec_relative}; a bind would stamp text the next checkout may erase. "
                         f"Committing or discarding it is what returns these to the set:")
            for path in sorted(retained):
                lines.append(f"  {spelled(path)}  ({', '.join(sorted(retained[path]))})")
        if planned:
            lines.append("left to a delivery — a live task not yet delivered implements the node, "
                         "and its delivery rebinds it; reconciling first reads the file twice:")
            for path in sorted(planned):
                tasks = sorted({t for n in planned[path] for t in implementers.get(n, [])})
                lines.append(f"  {spelled(path)}  ({', '.join(sorted(planned[path]))}; "
                             f"{', '.join(tasks)})")
        if gone:
            lines.append("gone from the tree — `trace.py --release <target-root> <file> ...` "
                         "answers it, never a reading:")
            for path in sorted(gone):
                lines.append(f"  {spelled(path)}  ({', '.join(sorted(gone[path]))})")
        if proofs:
            lines.append("decided by a certified test whose text changed — a certification of "
                         "the test as it now stands is what answers it, offered by the person and "
                         "never a reading owed:")
            for path in sorted(proofs):
                lines.append(f"  {spelled(path)}  ({', '.join(sorted(proofs[path]))})")
        return lines

    out: list[str] = []
    for label, root in blocks:
        out += block(label, root, [])
    if len(blocks) > 1 or (blocks and blocks[0][1] != offset):
        # Whatever sits under the invoked root and under none of the declared targets.
        stray = block(None, offset, [root for _, root in blocks])
        if "nothing:" not in stray[1] or len(stray) > 2:
            out += stray
    if held:
        held_files = {f[2] for f in held if under(f[2] or "", [offset])}
        if held_files:
            out.append(f"  {len(held_files)} file(s) with `code` drift held back — under a target "
                       f"declared freely edited — are not in any set above; `--all` lists them, "
                       f"and /check-source is what reads them")
    if work_root_of(home) is None:
        out.append("  (no work_root in the project file: nothing was held back for a live task)")
    return out


def tally_of(target: Path) -> tuple[dict[str, int], int, list[str], dict[str, int]] | None:
    """The drift a target holds, counted by class, with the count held back, the files a
    reconciliation would be invoked over and the bindings each class's findings sit on — or
    nothing where there is no trace to read, nothing the trace can be held to, or no git to
    resolve the tree.

    A tally and never a listing. What a reader acts on is the count per class and the door it
    opens; the lines themselves are `--check`'s to print, and printing them anywhere a caller did
    not ask for them is how a report becomes something nobody finishes."""
    try:
        if not target.is_dir():
            return None
        declared = load(target)
        if declared is None or problems_of(declared):
            return None
        home = home_of(target)
        findings, refusals = drift_of(declared, home, certifying_steps(home, offset_of(target, home)))
        if refusals:
            return None
        listed, held = partitioned(findings, freely_edited(home))
    except (Exception, SystemExit):
        # Every caller of this is a report beside the answer somebody actually asked for. A trace
        # this cannot read is the drift report's to refuse properly, with the reason; here it is
        # silence, because a receipt that raised would take the invocation down with it. SystemExit
        # is named because `cannot_run` is how this script refuses, and it is not an `Exception`.
        return None
    counts = {cls: sum(1 for f in listed if f[0] == cls) for cls in (ORPHANED, MOVED, PROOF, CODE)}
    bound = {cls: len({f[1] for f in listed if f[0] == cls}) for cls in counts}
    return counts, len(held), sorted({f[2] for f in listed if f[0] == CODE and f[2]}), bound


def as_list(value: str | list[str]) -> list[str]:
    """One step name or several, always as a list. `--check`'s receipt serves both a certification,
    which names the one step that runs its proof, and a constraint, which may name several."""
    return [value] if isinstance(value, str) else list(value)


def step_decided(findings: list[tuple[str, str, str | None, str]],
                 decided: dict[str, str | list[str]],
                 what: str = "a constraint a registry step decides") -> str:
    """The receipt for `code` findings that sit on a binding a run decides — a constraint the
    registry's step decides, or a node a certified test decides. A statement, never a second
    class: the drift is real and the pair is still listed — what this adds is that a reading
    would re-decide what the run decides, so a reader weighing the list knows which lines a run
    of the step answers."""
    lines = [f"  {len(findings)} of the `code` finding(s) sit on {what}; the step's run over the "
             f"tree is what decides each:"]
    lines += [f"    {node} over {where} "
              f"({'steps' if len(as_list(decided[node])) > 1 else 'step'} "
              f"{', '.join(f'`{s}`' for s in as_list(decided[node]))})"
              for _, node, where, _ in sorted(findings, key=lambda f: (f[2] or "", f[1]))]
    return "\n".join(lines)


def moved_files_report(findings: list[tuple[str, str, str | None, str]]) -> list[str]:
    """The per-file `moved` findings, one line per node. A node edited once moves every file it
    binds, so listed per file the class reads as many acts where it is one, and a hub node buries
    every other line of the report; the reading owed is per node, and `--all` lists the files."""
    by_node: dict[str, list[str]] = {}
    for _, node_id, where, _ in findings:
        by_node.setdefault(node_id, []).append(where)
    return [f"{node_id}: {len(paths)} file(s) stamped against an earlier text of the node; a "
            f"later bind restamped the node on other files and nobody read these against it — "
            f"`--all` lists them" for node_id, paths in sorted(by_node.items())]


def left_stale(stale: list[tuple[str, str, str]]) -> str:
    """The receipt for the bindings a bind left stale. A statement, never a warning, the same as
    `released()`: nothing here is wrong yet — a bind restamps exactly the files its record names
    under the nodes it was handed, and that is the contract — but each line below is a `code` or
    `moved` drift finding on the next `--check`, and this is the one moment the maker of the
    change is still holding it."""
    lines = [f"  this act leaves {len(stale)} binding(s) stale — a bind restamps only the files "
             f"its record names under the nodes it was handed:"]
    lines += [f"    {node}: {path} — {why}" for node, path, why in stale]
    lines.append("    each is a `code` or `moved` drift finding on the next --check; a "
                 "reconciliation over these paths is the route, whatever wrote the change")
    return "\n".join(lines)


def opened(target: Path, spec_root: Path,
           home: Path) -> tuple[dict | None, str | None]:
    """The trace as it stands, ready to be folded into, or nothing and the reason. The first bind
    for a target root creates it; every later one is held to the same specification, and one
    naming a different specification is refused rather than silently repointed."""
    spec_relative = Path(os.path.relpath(spec_root.resolve(), home.resolve())).as_posix()
    declared = load(target) or {"specification": spec_relative, "bindings": []}
    if not isinstance(declared.get("specification"), str) or \
            not isinstance(declared.get("bindings"), list):
        return None, (f"{trace_path(target)} carries no specification and bindings; it is not a "
                      f"trace this can fold into — validate it first")
    if declared["specification"] != spec_relative:
        return None, (f"{trace_path(target)} already traces against "
                      f"{declared['specification']}, not {spec_relative}; a trace names one "
                      f"specification")
    return declared, None


def is_descriptor(node_id: str) -> bool:
    """A context descriptor — `domain/<context>/_context` — and not a node a file can answer to.

    It holds a context's description, responsibility and strategic classification, and no
    operative claim: «every operative claim lives in exactly one addressable home» (SPEC-001 R7),
    and that home is an element, a rule, a scenario, a contract or a constraint. So no file holds
    it, no judgment can return it — every return contract spells a node without the underscore —
    and a binding to it would assert a link to a fact that does not exist."""
    parts = node_id.split("/")
    return len(parts) == 3 and parts[0] == "domain" and parts[2] == "_context"


DESCRIPTOR_REFUSAL = ("is a context descriptor: it carries no operative claim, so no file holds "
                      "it and no judgment can return it")


def sound_specification(spec_root: Path) -> tuple[dict[str, dict] | None, int]:
    """Every node the specification holds, or nothing and the exit status. Read through spec.py's
    own pipeline, because a trace bound against a specification that does not hold together records
    a link to a fact nobody validated."""
    nodes, problems = spec.collect(spec_root, spec.contracts())
    problems += spec.cross_problems(nodes, spec_root)
    if problems:
        for problem in sorted(set(problems)):
            print(problem)
        print(f"\n{spec_root} is not sound; nothing was bound.")
        return None, 1
    return nodes, 0


def write_trace(target: Path, declared: dict, act: str = "bind") -> int:
    problems = problems_of(declared)
    if problems:
        for problem in problems:
            print(f"cannot {act}: {problem}")
        return 1
    trace_path(target).write_text(json.dumps(declared, indent=2) + "\n", encoding="utf-8")
    return 0


def bind(target: Path, spec_root: Path, node_id: str, files: list[str],
         replace: bool = False) -> int:
    if not target.is_dir():
        print(f"cannot run: {target} is not a directory", file=sys.stderr)
        return CANNOT_RUN
    if not spec_root.is_dir():
        print(f"cannot run: {spec_root} is not a directory", file=sys.stderr)
        return CANNOT_RUN

    nodes, status = sound_specification(spec_root)
    if nodes is None:
        return status
    if node_id not in nodes:
        print(f"cannot bind: {spec_root} holds no node {node_id}")
        return 1
    if is_descriptor(node_id):
        print(f"cannot bind: {node_id} {DESCRIPTOR_REFUSAL}")
        return 1

    home = home_of(target)
    traced, problems = traced_files_of(target, home, files)
    for problem in problems:
        print(f"cannot bind: {problem}")
    if problems:
        return 1

    declared, refusal = opened(target, spec_root, home)
    if declared is None:
        print(f"cannot bind: {refusal}")
        return 1

    carried, let_go = carried_certification(declared, node_id, home)
    held, dropped = fold(declared, node_id, nodes[node_id]["digest"], traced, replace, carried)
    if write_trace(target, declared) != 0:
        return 1
    print(f"bound {node_id} to {held} file(s) at {trace_path(target)}")
    print(unrecorded(node_id))
    if dropped:
        print(released(node_id, dropped))
    if let_go:
        print(let_go)
    stale = stale_after(declared, home, {e["path"]: e["digest"] for e in traced}, {node_id})
    if stale:
        print(left_stale(stale))
    return 0


FRONTMATTER_READ: dict[tuple[str, int, int], tuple[dict | None, str | None]] = {}


def frontmatter_of(record: Path) -> tuple[dict | None, str | None]:
    """One record's frontmatter as a mapping, or nothing and the reason it could not be read.

    Every way a file fails to be a record at all is the same failure to both callers here, and
    saying it twice is how the two drift into disagreeing about what a record even is.

    Read once per process: the walkers over the reconciliation corpus each open every record,
    and a record is hundreds of kilobytes of frontmatter, so the parse is the cost and the walks
    are its multiplier. The key carries the file's size and modification time, so a record
    rewritten by this same process is read again; the mapping is shared, and every reader
    builds its own structures from it rather than writing into it."""
    if not record.is_file():
        return None, f"{record} does not exist"
    stat = record.stat()
    key = (str(record.resolve()), stat.st_mtime_ns, stat.st_size)
    if key in FRONTMATTER_READ:
        return FRONTMATTER_READ[key]
    FRONTMATTER_READ[key] = read = frontmatter_read(record)
    return read


def frontmatter_read(record: Path) -> tuple[dict | None, str | None]:
    text, unreadable = spec.read_node(record)
    if text is None:
        return None, f"{record}: {unreadable}"
    match = spec.FENCE.match(text)
    if not match:
        return None, f"{record} carries no frontmatter fence; it is not a record this can read"
    try:
        front = spec.load_yaml(match.group(1)) or {}
    except yaml.YAMLError as broken:
        return None, f"{record}: frontmatter does not parse: {broken}"
    if not isinstance(front, dict):
        return None, f"{record}: frontmatter is not a mapping"
    return front, None


def accounted(front: dict) -> list[str]:
    """Every way a reconciliation's own paths fail to add up, once the contract has held.

    The schema says what a field may hold; this says whether the fields agree with each other, and
    it is the half that carries the risk. `--bind-record` binds every path a node's `encoded_at`
    names, so a path that reached the record without reaching its file set is ground the person
    never scoped, asserted in the one file this framework keeps after every plan is gone. The
    accounting runs both ways for the same reason a bind and a drift check do: a named file no node
    accounts for is a file somebody meant to reconcile and nothing did, and it would leave the
    record reading complete."""
    named = [entry["path"] for entry in front["files"]]
    problems = [f"files: {path} is named {named.count(path)} times; one entry per file"
                for path in sorted(set(named)) if named.count(path) > 1]

    seen: dict[str, int] = {}
    claimed: set[str] = set()
    for entry in front["nodes"]:
        node_id = entry["node"]
        seen[node_id] = seen.get(node_id, 0) + 1
        where = "encoded_at" if entry["conforms"] else "observed_at"
        for path in entry[where]:
            claimed.add(path)
            if path not in named:
                problems.append(f"{node_id}: {where} names {path}, which this record's file set "
                                f"does not; a reconciliation reaches only what the person scoped")
        if not entry["conforms"] and entry.get("encoded_at"):
            problems += [f"{node_id}: encoded_at names {path}, which its observed_at does not; a "
                         f"node not cleared binds only pairs of the ground it was read on"
                         for path in entry["encoded_at"] if path not in entry["observed_at"]]
            if set(entry["observed_at"]) <= set(entry["encoded_at"]):
                problems.append(f"{node_id}: encoded_at names every file its observed_at does; a "
                                f"node not cleared binds the files that still hold its fact beside "
                                f"one that stopped, and a node holding it everywhere it was read "
                                f"is cleared or contested, never both")
    problems += [f"nodes: {node_id} appears {count} times; one entry per node"
                 for node_id, count in sorted(seen.items()) if count > 1]

    unbound = front.get("unbound") or []
    for path in unbound:
        if path not in named:
            problems.append(f"unbound: {path} is not in this record's file set")
        if path in claimed:
            problems.append(f"unbound: {path} is also accounted for by a node; a file is one or "
                            f"the other, and the trace either holds a binding to it or does not")

    answered_pairs = {(entry["node"], path) for entry in front["nodes"]
                      for path in entry["encoded_at" if entry["conforms"] else "observed_at"]}
    omitted_files: set[str] = set()
    for entry in front.get("pairs_omitted") or []:
        omitted_files.add(entry["file"])
        if entry["file"] not in named:
            problems.append(f"pairs_omitted: {entry['file']} is not in this record's file set")
        if (entry["node"], entry["file"]) in answered_pairs:
            problems.append(f"pairs_omitted: {entry['node']} over {entry['file']} is also "
                            f"answered by a node entry; a pair was judged or omitted, never both")
        if entry["file"] in unbound:
            problems.append(f"pairs_omitted: {entry['file']} is also under `unbound`; a pair "
                            f"can only be omitted where a binding holds it")

    problems += [f"outside: {path} is also in `files`; a file is judged or kept out of the "
                 f"judgment, never both" for path in front.get("outside") or [] if path in named]
    listed = {entry["node"] for entry in front["nodes"]}
    unheld = [entry.get("node") for entry in front.get("unheld") or []]
    problems += [f"unheld: {node} is listed {unheld.count(node)} times; one entry per node"
                 for node in sorted(set(unheld)) if unheld.count(node) > 1]
    problems += [f"unheld: {node} is also answered under `nodes`; a candidate no file holds has "
                 f"no pair to answer" for node in sorted(set(unheld) & listed)]

    for path in sorted(set(named) - claimed - set(unbound) - omitted_files):
        problems.append(f"files: {path} is named and no node accounts for it; a file the trace "
                        f"binds nothing to belongs under `unbound`, said rather than left out")

    # A carried pair is still answered by its node's entry — which is what says whether it binds
    # — and never by an omission as well: the rewrite stands where a judgment would, not beside one.
    rewritten = front.get("rewritten") or {}
    carried = [(pair["node"], pair["file"]) for pair in rewritten.get("pairs") or []]
    every_answered = answered_pairs | {(entry["node"], path) for entry in front["nodes"]
                                       for path in entry.get("encoded_at") or []}
    omitted_pairs = {(entry["node"], entry["file"]) for entry in front.get("pairs_omitted") or []}
    for node_id, path in sorted(set(carried)):
        if carried.count((node_id, path)) > 1:
            problems.append(f"rewritten: {node_id} over {path} is listed "
                            f"{carried.count((node_id, path))} times; one entry per pair")
        if path not in named:
            problems.append(f"rewritten: {path} is not in this record's file set")
        if (node_id, path) not in every_answered:
            problems.append(f"rewritten: {node_id} over {path} is answered by no node entry; "
                            f"whether a carried pair binds is said by its node's entry")
        if (node_id, path) in omitted_pairs:
            problems.append(f"rewritten: {node_id} over {path} is also under `pairs_omitted`; a "
                            f"pair was carried or omitted, never both")
    carried_nodes = {node_id for node_id, _ in carried}
    for proof in rewritten.get("proofs") or []:
        if proof["node"] not in carried_nodes:
            problems.append(f"rewritten: the proof {proof['file']} is carried for "
                            f"{proof['node']}, which carries no pair here; a certification is "
                            f"carried with its node's pairs, never apart from them")
    return problems


def reconciliation(record: Path) -> int:
    """Hold one reconciliation record to its contract, and write nothing.

    It is validated here and bound by `--bind-record`, the same split the delivery route already
    has between `bin/deliver.py` and this script. The difference is that no other script owns this
    contract: a reconciliation record exists to justify a bind and is read for nothing else, so
    inventing a script to hold it would be a fourth validator for one file class."""
    if not RECONCILE_CONTRACT.is_file():
        print(f"cannot run: {RECONCILE_CONTRACT} is missing; nothing can be validated without it",
              file=sys.stderr)
        return CANNOT_RUN

    front, refusal = frontmatter_of(record)
    if front is None:
        print(f"cannot run: {refusal}", file=sys.stderr)
        return CANNOT_RUN

    if record.parent.name != RECONCILE_DIR:
        print(f"cannot run: {record} does not sit under {RECONCILE_DIR}/; a record that justifies "
              f"a bind lives where the trace it justifies lives, and one filed anywhere else is a "
              f"judgment the next reader has no way to find", file=sys.stderr)
        return CANNOT_RUN

    schema = json.loads(RECONCILE_CONTRACT.read_text(encoding="utf-8"))
    problems = [f"{'/'.join(str(part) for part in error.path) or 'record'}: {error.message}"
                for error in Draft202012Validator(schema).iter_errors(front)]
    if not problems:
        problems = accounted(front)
    home = home_of(record.parent)
    project_file = home / project.PROJECT_FILE
    if not problems and isinstance(front.get("target"), str) and project_file.is_file():
        if front["target"] not in target_roots(home):
            problems.append(f"target: names {front['target']!r}, which {project.PROJECT_FILE} "
                            f"does not declare as a key under `targets`; `--owed` cannot resolve "
                            f"this record's paths from a root nothing here can find, and would "
                            f"read it as unreadable forever")
    if problems:
        for problem in sorted(set(problems)):
            print(f"{record.name}: {problem}")
        print(f"\n{len(set(problems))} problem(s); this record binds nothing until they are gone.")
        return 1

    binds = [entry for entry in front["nodes"] if entry["conforms"]]
    held = [entry for entry in front["nodes"] if not entry["conforms"]]
    print(f"{record.name} holds: {len(front['files'])} file(s), {len(binds)} node(s) the judgment "
          f"cleared, {len(held)} it did not, {len(front.get('unbound') or [])} file(s) the trace "
          f"binds nothing to.")
    certifies = [entry for entry in binds if entry.get("decided_by") == DECIDED_BY_TEST]
    if certifies:
        print(f"{len(certifies)} node(s) certified as decided by a test — "
              + "; ".join(f"{entry['node']} by step `{entry['step']}` over "
                          f"{', '.join(entry['proof'])}" for entry in certifies)
              + ": --bind-record writes each binding as one a test decides, pinning the proof "
                "beside the files.")
    if held:
        print(f"--bind-record will write {len(binds)} binding(s) from this record and none for "
              f"{', '.join(entry['node'] for entry in held)}: a node without `encoded_at` is a "
              f"node this form cannot bind.")
    return 0


def encoded_in(record: Path) -> tuple[list[tuple[str, list[str]]], list[str]]:
    """Every node one implementation record says the source encodes, with the files it names.

    The record is the only thing that knows which nodes reached the code and where, and a caller
    that retyped both — one node per invocation — would hold the rule that a bind states exactly
    what the record says, and never a second judgment about it, by prose alone. Reading the record
    here makes that rule structural: a node it does not name cannot be bound from this
    form, and one it does cannot be skipped.

    A node the record answers only by `how` — constrained, encoded nowhere — is not here, and that
    is not an omission: there is no file to name, and a bind with none is refused.

    Nothing here validates the record as a delivery node. `bin/deliver.py` did that before this
    runs, and a second opinion about a contract this script does not own would be a second home for
    it. What this reads is two field names, defensively — which is also why a reconciliation record
    is read by this same form: it declares the same two, and `--reconciliation` is what held it to
    its own contract first."""
    front, refusal = frontmatter_of(record)
    if front is None:
        return [], [refusal]

    pairs = []
    for entry in front.get("nodes") or []:
        if not isinstance(entry, dict) or not isinstance(entry.get("node"), str):
            continue
        where = entry.get("encoded_at")
        if not isinstance(where, list):
            continue
        files = [f for f in where if isinstance(f, str)]
        if files:
            pairs.append((entry["node"], files))
    return pairs, []


def released_in(record: Path) -> set[str]:
    """Every node a reconciliation record says a certification was asked for and did not hold.

    A record answers the certification question three ways, and the third one has to be structural
    like the other two. `decided_by: test` certifies; absence says the reconciliation never asked,
    so a standing certification is none of its business and carries forward; `decided_by: reading`
    says it asked and the auditor refused — and the bind must then release what stands, or the
    trace goes on deciding by a test a judgment has just found cannot fail while the record's own
    notes say the node is decided by reading."""
    front = as_reconciliation(record)
    if front is None:
        return set()
    return {entry["node"] for entry in front.get("nodes") or []
            if isinstance(entry, dict) and isinstance(entry.get("node"), str)
            and entry.get("decided_by") == "reading"}


def withdrawn_receipt(declared: dict, node_id: str) -> str | None:
    """The receipt for a certification this bind released because the record refused it. Nothing
    where the node had none: a record may refuse a certification for a node that was never
    certified, and a receipt for a release that did not happen is noise."""
    existing = next((entry for entry in declared.get("bindings") or []
                     if entry.get("node") == node_id), None)
    if existing is None or existing.get("decided_by") != DECIDED_BY_TEST:
        return None
    return (f"  {node_id} is decided by reading from here: this record asked whether "
            f"{', '.join(e['path'] for e in existing.get('proof') or [])} still decides it and "
            f"the judgment answered that it does not, so the standing certification is released "
            f"rather than carried past the reading that refused it")


def certified_in(record: Path) -> dict[str, dict]:
    """Every node a reconciliation record certifies as decided by a test, with the step and the
    proof paths it names — spelled from the target source root, as the record spells everything.
    Empty for a delivery record and for a reconciliation that certified nothing. Read the way
    `encoded_in` reads its two field names: defensively, because `--reconciliation` is what held
    the record to its contract first, and a second opinion here would be a second home for it."""
    front = as_reconciliation(record)
    if front is None:
        return {}
    found: dict[str, dict] = {}
    for entry in front.get("nodes") or []:
        if not isinstance(entry, dict) or entry.get("decided_by") != DECIDED_BY_TEST:
            continue
        node_id, step, proof = entry.get("node"), entry.get("step"), entry.get("proof")
        if isinstance(node_id, str) and isinstance(step, str) and isinstance(proof, list):
            paths = [p for p in proof if isinstance(p, str)]
            if paths:
                found[node_id] = {"step": step, "proof": paths}
    return found


def reconciliation_or_reason(record: Path) -> tuple[dict | None, str | None]:
    """The record read as a reconciliation, or nothing — and, where it sits under
    `siegard-reconcile/` and cannot be read at all, the reason.

    Every reader here needs the same three-part guard — it sits under `siegard-reconcile/`, its
    frontmatter parses, and it declares this contract — and a delivery record must fall through
    every one of them, since `--bind-record` serves both forms. A record under the corpus
    directory whose frontmatter does not parse is the one case that comes back with a reason:
    it may hold an open finding, and a walk over the corpus that skipped it would report the
    corpus as holding none. The gates that read one record on its way through already refused
    it by name; the walkers are what must not lose it."""
    if record.parent.name != RECONCILE_DIR:
        return None, None
    front, why = frontmatter_of(record)
    if not isinstance(front, dict):
        said = why or "unreadable"
        if said.startswith(str(record)):
            said = said[len(str(record)):].lstrip(": ")
        return None, said
    version = front.get("contract_version")
    if not isinstance(version, str) or not version.startswith("siegard-reconcile/"):
        return None, None
    return front, None


def as_reconciliation(record: Path) -> dict | None:
    """The record read as a reconciliation, or nothing where it is not one — the single-record
    reading, for the gates that already refused an unreadable record by name once."""
    return reconciliation_or_reason(record)[0]


def withheld(record: Path) -> list[str]:
    """Every node a reconciliation record answered for and did not clear. Empty for a delivery
    record, which has no such class.

    A reconciliation is bound node by node — a node without `encoded_at` is one this form cannot
    reach, which is the whole of the join between the judgment and the trace — so a record
    carrying a finding writes the bindings that cleared and stops there. That is the right act:
    every line it writes is one a judgment stands behind, and the node it could not write stays
    exactly as it stood — reported by the next `--check` where a binding holds the pair, and by
    `--owed` alone where none does.

    The bind owes saying so here. `--reconciliation` names the held nodes before anything
    is written; without the receipt below, the bind's own output lists what it bound and nothing
    else, and a partial bind reads exactly like a complete one at the only moment the person who
    ran it is still looking.
    A bind that quietly reconciles thirty-eight of forty is the report this framework spends its
    receipts preventing."""
    front = as_reconciliation(record)
    if front is None:
        return []
    return sorted({entry["node"] for entry in front.get("nodes") or []
                   if isinstance(entry, dict) and isinstance(entry.get("node"), str)
                   and entry.get("conforms") is False and not entry.get("encoded_at")})


def read_nowhere(path: str, how: str) -> bool:
    """Whether a record entry's `how` says its judge read this file `nowhere` for the node. The
    fold writes each such pair as `<file> read `<held_at>``, and `held_nowhere()` is what decides
    the judge's answer from the first word of it."""
    said = re.search(rf"(?:^|[\s;:,]){re.escape(path)} read `([^`]*)", how)
    return said is not None and held_nowhere(said.group(1))


def nowhere_readings(home: Path) -> dict[tuple[str, str], list[str]]:
    """Every node/file pair a reconciliation record reads `nowhere`, spelled from this file's own
    directory, with the records that say so.

    Read from the corpus the way `judged()` reads it, and narrower: a finding against a pair says
    the file states something the node does not, which a correction answers, while a `nowhere`
    says the file does not carry the node's fact at all — the one answer a release rests on. No
    chronology is computed, for `judged()`'s reason; a pair also cleared elsewhere is disclosed by
    the release, never resolved here."""
    readings: dict[tuple[str, str], list[str]] = {}
    directory = home / RECONCILE_DIR
    if not directory.is_dir():
        return readings
    roots = target_roots(home)
    for record in sorted(directory.glob("*.md")):
        front, _ = reconciliation_or_reason(record)
        if front is None:
            continue
        named = front.get("target")
        where = roots.get(named) if isinstance(named, str) else None
        if where is None:
            continue
        for entry in front.get("nodes") or []:
            if (not isinstance(entry, dict) or not isinstance(entry.get("node"), str)
                    or entry.get("conforms") is True):
                continue
            encoded = [p for p in entry.get("encoded_at") or [] if isinstance(p, str)]
            how = str(entry.get("how") or "")
            for path in entry.get("observed_at") or []:
                if isinstance(path, str) and path not in encoded and read_nowhere(path, how):
                    anchored = path if where == "." else f"{where}/{path}"
                    readings.setdefault((entry["node"], anchored), []).append(record.name)
    return readings


def releases_owed(record: Path) -> list[tuple[str, list[str], list[str]]]:
    """Every node a reconciliation left with a file it is bound to that its judge read `nowhere`:
    the node, the files that still hold its fact — none, where no file of the set does — and the
    pairs a release is owed for.

    The holders are bound because each pair rests on its own file's judgment. The rest is not
    released here, and never by a fold: a file read `nowhere` may hold part of the fact a judge did
    not count, and dropping the claim ends every later check's reach over that pair, so whether it
    goes is a person's reading of the evidence the record quotes."""
    front = as_reconciliation(record)
    if front is None:
        return []
    owed = []
    for entry in front.get("nodes") or []:
        if not isinstance(entry, dict) or entry.get("conforms") is not False:
            continue
        holders = [p for p in entry.get("encoded_at") or [] if isinstance(p, str)]
        how = str(entry.get("how") or "")
        lost = [p for p in entry.get("observed_at") or [] if isinstance(p, str)
                and p not in holders and read_nowhere(p, how)]
        if lost:
            owed.append((entry["node"], holders, lost))
    return owed


def release_receipt(owed: list[tuple[str, list[str], list[str]]], target: Path,
                    declared: dict) -> str | None:
    """The receipt for the releases a reconciliation's bind leaves owed, each ready to run, over
    the pairs the trace still binds — a pair nothing binds has no claim to release.

    The invocation names the pairs read `nowhere` and nothing else: `--release ... --node` drops
    exactly those and leaves every other file of the node at the stamp it had, where a `--replace`
    naming the holders would also drop every file of the node outside this record's set, read by
    nobody here."""
    offset = offset_of(target, home_of(target))
    bound = {entry["node"]: {f["path"] for f in entry.get("files") or []}
             for entry in declared.get("bindings") or []}
    standing = []
    for node, holders, lost in owed:
        claimed = [p for p in lost
                   if (p if offset == "." else (PurePosixPath(offset) / p).as_posix())
                   in bound.get(node, set())]
        if claimed:
            standing.append((node, holders, claimed))
    if not standing:
        return None
    lines = [f"  {len(standing)} node(s) still bound to a file the judgment read `nowhere` — a "
             f"release is owed, and it is a person's decision:"]
    for node, holders, lost in standing:
        held = (f"still held in {', '.join(holders)}" if holders
                else "no file of the set holds it")
        lines.append(f"    {node}: {', '.join(lost)} read `nowhere`, {held} — to release those "
                     f"pairs alone, run trace.py --release {target} {' '.join(lost)} --node {node}")
    lines.append("    until then each such pair stays as it stood, and `--owed` keeps the "
                 "record's reading of it")
    return "\n".join(lines)


def current_holders(entry: dict, home: Path, leaving: str) -> list[str]:
    """The files a node stays bound to, other than `leaving`, whose binding is current: the file
    on disk still has the digest the binding stamped."""
    return [held["path"] for held in entry.get("files") or []
            if isinstance(held, dict) and held.get("path") != leaving
            and (home / held["path"]).is_file()
            and spec.digest_of(home / held["path"]) == held.get("digest")]


def read_nowhere_again(answer: object, node_id: str) -> bool:
    """Whether a second reading names the node under `nowhere` and holds it nowhere in `read`."""
    if not isinstance(answer, dict) or node_id not in (answer.get("nowhere") or []):
        return False
    return not any(isinstance(e, dict) and e.get("node") == node_id
                   and not str(e.get("held_at") or "").strip().lower().startswith("nowhere")
                   for e in answer.get("read") or [])


def releasable(record: Path, target: Path, declared: dict) -> tuple[dict[str, list[str]],
                                                                    list[str]]:
    """The pairs a reconciliation read `nowhere` that a second reading may release, by file, and
    the ones it may not, each with why: «the file that stopped holding it is released by the bind
    where a second judgment, blind to the first, also reads the fact nowhere in it and the node
    stays bound to a file whose binding is current» (SPEC-005 R10)."""
    home = home_of(target)
    offset = offset_of(target, home)
    entries = {e.get("node"): e for e in declared.get("bindings") or []}
    staged: dict[str, list[str]] = {}
    kept: list[str] = []
    for node_id, holders, lost in releases_owed(record):
        entry = entries.get(node_id)
        if entry is None:
            continue
        bound = {held["path"] for held in entry.get("files") or [] if isinstance(held, dict)}
        for given in lost:
            stored = given if offset == "." else (PurePosixPath(offset) / given).as_posix()
            if stored not in bound:
                continue
            # A holder the record clears is stamped by the bind that follows, so it counts as
            # current here; the bind checks again once it has stamped.
            if holders or current_holders(entry, home, stored):
                staged.setdefault(given, []).append(node_id)
            else:
                kept.append(f"{node_id}: {given} — no other file bound to the node is current, so "
                            f"its release stays a person's")
    return staged, kept


def confirmed_releases(record: Path, target: Path, declared: dict) -> list[tuple[str, str, str]]:
    """Drop from `declared` every pair the record read `nowhere` that a second reading, saved
    beside the record's returns, also read `nowhere`, where the node stays bound to a current
    file once this bind has stamped it. Anything less leaves the pair as it stood, its release a
    person's: «where the second judgment reads it held in whole or in part, or no other file
    bound to the node is current, the release is a person's to decide, never one a fold or a
    bind makes» (SPEC-005 R10)."""
    home = home_of(target)
    offset = offset_of(target, home)
    returns_dir = record.parent / f"{record.stem}.returns"
    entries = {e.get("node"): e for e in declared.get("bindings") or []}
    done: list[tuple[str, str, str]] = []
    for node_id, _, lost in releases_owed(record):
        entry = entries.get(node_id)
        if entry is None:
            continue
        for given in lost:
            answer_path = returns_dir / (RELEASE_PREFIX + return_name(given))
            if not answer_path.is_file():
                continue
            try:
                answer = load_return(answer_path.read_text(encoding="utf-8"))
            except yaml.YAMLError:
                continue
            stored = given if offset == "." else (PurePosixPath(offset) / given).as_posix()
            bound = {held["path"] for held in entry.get("files") or [] if isinstance(held, dict)}
            if (stored not in bound or not read_nowhere_again(answer, node_id)
                    or not current_holders(entry, home, stored)):
                continue
            entry["files"] = [held for held in entry["files"] if held.get("path") != stored]
            done.append((node_id, stored, answer_path.name))
    return done


def stage_release(target: Path, spec_root: Path, record: Path, workspace: Path) -> int:
    """Stage the second reading a release by the bind rests on: one pack per file holding the
    pairs the record read `nowhere` whose node stays bound to a current file, each node marked
    `(beside)` so the judge names it under `nowhere` or reads it held. The judge is told nothing
    of the first reading. Its return is saved with `--save-return` into this workspace and lands
    beside the record's returns as `release__<file>.yaml`, which `--bind-record` reads."""
    if not target.is_dir() or not spec_root.is_dir():
        print(f"cannot run: {target} and {spec_root} must both be directories", file=sys.stderr)
        return CANNOT_RUN
    if workspace.exists() and any(workspace.iterdir()):
        print(f"cannot run: {workspace} is not empty; a staging writes into a fresh workspace",
              file=sys.stderr)
        return CANNOT_RUN
    if as_reconciliation(record) is None:
        print(f"cannot run: {record} is no reconciliation record", file=sys.stderr)
        return CANNOT_RUN
    declared = load(target)
    if declared is None:
        print(f"cannot run: {trace_path(target)} does not exist; nothing is bound to release",
              file=sys.stderr)
        return CANNOT_RUN
    returns_dir = record.parent / f"{record.stem}.returns"
    if not returns_dir.is_dir():
        print(f"cannot run: {returns_dir} does not exist; the second reading is saved beside the "
              f"first", file=sys.stderr)
        return CANNOT_RUN
    nodes, status = sound_specification(spec_root)
    if nodes is None:
        return status
    staged, kept = releasable(record, target, declared)
    staged = {given: [n for n in found if n in nodes] for given, found in staged.items()}
    staged = {given: found for given, found in staged.items() if found}
    packs_dir = workspace / "packs"
    packs_dir.mkdir(parents=True, exist_ok=True)
    files: dict[str, dict] = {}
    for given, found in sorted(staged.items()):
        pack = packs_dir / (given.replace("/", "__") + ".md")
        lines = [f"# Node pack for {given} — derived by trace.py --stage-release from the "
                 f"specification; a reading copy, never a home. Doubt a line, open the source it "
                 f"names.",
                 f"# resolved, nothing here needs searching for — "
                 f"file under judgment: {(target / given).resolve()}",
                 f"# named in a finding's `file` as: {given} — copy this spelling; never "
                 f"compose one",
                 f"#   return contract: {RETURN_CONTRACT}",
                 "#   (beside): read beside this file's bindings — one the file does not hold is "
                 "named under `nowhere`, by identity alone"]
        for node_id in found:
            source = spec_root / f"{node_id}.md"
            lines += [f"\n=== {node_id} (beside)", f"source: {source}",
                      f"digest: {nodes[node_id]['digest']}", "---",
                      source.read_text(encoding="utf-8").rstrip("\n")]
        pack.write_text("\n".join(lines) + "\n", encoding="utf-8")
        files[given] = {"nodes": [], "also": found, "pack": str(pack)}
    (workspace / "manifest.json").write_text(json.dumps(
        {"slug": record.stem, "release": True, "record": str(record), "files": files},
        indent=2) + "\n", encoding="utf-8")
    pairs = sum(len(found) for found in staged.values())
    print(f"staged a second reading of {pairs} pair(s) over {len(staged)} file(s) — one judge per "
          f"file, its pack below, its return saved with --save-return {target} {workspace} "
          f"<file> <transcript>:")
    for given, entry in sorted(files.items()):
        print(f"  {given}: {entry['pack']}")
    for line in kept:
        print(f"  not staged: {line}")
    return 0


def left_owed(held: list[str], record: Path) -> str:
    """The receipt for the nodes a reconciliation did not clear, printed by the bind that wrote
    the rest. The same discipline `left_stale()` sets one class over: nothing here is wrong — the
    bind stated exactly what the judgment cleared — but each node below is still owed, and this is
    the one moment the person who ran it is still holding the whole set."""
    lines = [f"  {len(held)} node(s) of {record.name} the judgment did not clear, and this bind "
             f"wrote none of them:"]
    lines += [f"    {node}" for node in held]
    lines.append("    each stays as it stood — its drift, where the file was bound before, is "
                 "still a finding on the next --check; where it was not, --owed is the only "
                 "report that will ever say so. The record says what was found against it")
    return "\n".join(lines)


def judged(home: Path) -> tuple[dict[tuple[str, str], list[str]],
                                dict[tuple[str, str], list[str]], list[str]]:
    """Every node/file pair the reconciliation records answered for, split by the answer, with the
    records each answer came from.

    This is the one place anything reads `siegard-reconcile/` as a corpus rather than as a single
    record on its way through a gate. `--reconciliation` reads a record to decide whether it holds;
    `--bind-record` reads the nodes it may write. Neither comes back, and what stays behind is the
    framework's only account of a conformance question a judgment answered and a bind could not
    close.

    Paths come back spelled from this file's own directory, the anchor the trace already uses,
    because that is what they are compared against. A record spells its own from its target's
    source root, and which root that is comes from the project file.

    No chronology is computed, and none is available to compute one from. A record carries no
    timestamp, and the commit that added it is not the moment its judgment ran: several land in a
    single commit, and a batch that reconciles twice in one session commits both at the end — so
    ordering by commit date reverses exactly the pair a reader most wants ordered. A pair with
    answers on both sides is therefore reported as answered both ways, and never resolved in favour
    of whichever looks later. Which judgment is current is a reading of the records; it is not a
    fact about their file dates, and inventing it here would put this framework's most durable
    claim on its thinnest evidence."""
    found: dict[tuple[str, str], list[str]] = {}
    cleared: dict[tuple[str, str], list[str]] = {}
    unreadable: list[str] = []
    directory = home / RECONCILE_DIR
    if not directory.is_dir():
        return found, cleared, unreadable
    roots = target_roots(home)
    for record in sorted(directory.glob("*.md")):
        front, why = reconciliation_or_reason(record)
        if front is None:
            if why is not None:
                unreadable.append(f"{record.name}: {why} — a record nobody can read may hold an "
                                  f"open finding, and nothing here reads around it")
            continue
        named = front.get("target")
        where = roots.get(named) if isinstance(named, str) else None
        if where is None:
            unreadable.append(f"{record.name}: names target {named!r}, which "
                              f"{project.PROJECT_FILE} does not declare — its paths are spelled "
                              f"from a root nothing here can resolve, so it is read by nothing")
            continue
        # A pair the declared rewrite carried was read by no judge: it answers the conformance
        # question neither way, so it is neither a clearance nor a finding here.
        rewritten = front.get("rewritten")
        carried = {(pair.get("node"), pair.get("file"))
                   for pair in (rewritten.get("pairs") or [] if isinstance(rewritten, dict) else [])
                   if isinstance(pair, dict)}
        for entry in front.get("nodes") or []:
            if not isinstance(entry, dict) or not isinstance(entry.get("node"), str):
                continue
            node, conforms = entry["node"], entry.get("conforms")
            encoded = [p for p in entry.get("encoded_at") or [] if isinstance(p, str)]
            for path in (encoded if conforms is True else
                         [p for p in entry.get("observed_at") or [] if p not in encoded]):
                if not isinstance(path, str) or (node, path) in carried:
                    continue
                anchored = path if where == "." else f"{where}/{path}"
                (cleared if conforms is True else found).setdefault(
                    (node, anchored), []).append(record.name)
            if conforms is not True:
                # A pair a node not cleared still encodes is one its own judgment cleared.
                for path in encoded:
                    if (node, path) in carried:
                        continue
                    anchored = path if where == "." else f"{where}/{path}"
                    cleared.setdefault((node, anchored), []).append(record.name)
        # An adoption's unheld candidate was read on every file of its set and found neither held
        # nor contradicted there: a later reading of the pair that owes nothing, which closes an
        # earlier finding on it the way a clearance does.
        if front.get("adopted") is True:
            judged_paths = [e["path"] for e in front.get("files") or []
                            if isinstance(e, dict) and isinstance(e.get("path"), str)]
            for entry in front.get("unheld") or []:
                if not isinstance(entry, dict) or not isinstance(entry.get("node"), str):
                    continue
                for path in judged_paths:
                    anchored = path if where == "." else f"{where}/{path}"
                    cleared.setdefault((entry["node"], anchored), []).append(record.name)
    return found, cleared, unreadable


def remainders_of(home: Path) -> tuple[dict[str, list[dict]], set[str]]:
    """Every node a refused certification left with a testable remainder, with the record that
    said so, the auditor's sentence and the files the node was cleared at — and, apart, every
    node some record certified as decided by a test.

    Read from the corpus the way `judged()` reads it, and for the same reason it is kept apart:
    a pair's finding is owed to a bind, a fact no node holds is owed to the analysis, and a
    testable remainder is owed to whoever writes the test — three debts to three parties, and
    one list would let a reader take the third for the first. Only the testable ones come back.
    An untestable remainder was said once, in its record, and a list that repeated it every time
    this ran would find something forever.

    Paths come back spelled from this file's own directory, the anchor the trace uses. No
    chronology is computed: a node with a testable remainder in one record and a certification in
    another is reported as answered both ways, never resolved in favour of whichever looks later."""
    testable: dict[str, list[dict]] = {}
    certified: set[str] = set()
    directory = home / RECONCILE_DIR
    if not directory.is_dir():
        return testable, certified
    roots = target_roots(home)
    for record in sorted(directory.glob("*.md")):
        front, _ = reconciliation_or_reason(record)
        if front is None:
            continue
        named = front.get("target")
        where = roots.get(named) if isinstance(named, str) else None
        if where is None:
            continue
        for entry in front.get("nodes") or []:
            if not isinstance(entry, dict) or not isinstance(entry.get("node"), str):
                continue
            if entry.get("decided_by") == DECIDED_BY_TEST:
                certified.add(entry["node"])
            if entry.get("remainder") != TESTABLE or not isinstance(entry.get("remainder_why"), str):
                continue
            files = [path if where == "." else f"{where}/{path}"
                     for path in entry.get("encoded_at") or [] if isinstance(path, str)]
            testable.setdefault(entry["node"], []).append(
                {"record": record.name, "why": entry["remainder_why"], "files": files})
    return testable, certified


def restated_of(home: Path) -> list[dict]:
    """Every place a record names where text in the source restates a fact a node holds while the
    code holds it too — a comment or a docstring, never text the system emits. Kept apart
    from the pair's findings because the pair conforms: what is owed is the text's removal, by
    the route that answers prose, and no bind is. Only `siegard-reconcile/8` and later records
    carry the list; an earlier one filed the same observation as `contradicts`.

    Each entry carries `standing`: whether the text the record quoted is still in the file.
    The corpus is appended to and never rewritten, so a record keeps naming prose long after
    the comment route removed it, and a count over the records alone grows forever; the quoted
    evidence is what the finding was read in, so its presence on disk is what says the finding
    still stands. Whitespace is folded on both sides, because a quote wraps where the file does
    not. A later judgment's silence is not used: a judge names what it read and does not list
    every comment, so a file re-judged without the entry proves nothing about the prose.
    Where the record's target resolves to no root, the entry stands — a finding nobody can
    check is not a finding that closed — and `unresolved` says so."""
    restated: list[dict] = []
    directory = home / RECONCILE_DIR
    if not directory.is_dir():
        return restated
    roots = target_roots(home)
    folded_files: dict[Path, str | None] = {}

    def folded_text(path: Path) -> str | None:
        if path not in folded_files:
            try:
                folded_files[path] = fold_space(path.read_text(encoding="utf-8",
                                                               errors="replace"))
            except OSError:
                folded_files[path] = None
        return folded_files[path]

    for record in sorted(directory.glob("*.md")):
        front, _ = reconciliation_or_reason(record)
        if front is None:
            continue
        root = roots.get(front.get("target")) if isinstance(front.get("target"), str) else None
        for entry in front.get("restates") or []:
            if isinstance(entry, dict) and all(isinstance(entry.get(f), str)
                                               for f in ("file", "where", "evidence", "cost")):
                if root is None:
                    standing, unresolved = True, True
                else:
                    text = folded_text(home / root / entry["file"])
                    quoted = fold_space(entry["evidence"])
                    standing = text is not None and bool(quoted) and quoted in text
                    unresolved = False
                restated.append(dict(entry, record=record.name, standing=standing,
                                     unresolved=unresolved))
    return restated


def fold_space(text: str) -> str:
    return " ".join(text.split())


def unstated_of(home: Path) -> list[dict]:
    """Every fact the records name that the source states and no node holds, with the record that
    named it and the file it was read in.

    Read from the corpus the same way `judged()` reads it, and kept apart from it for the reason
    the class exists: a pair's finding is owed to a bind, and a fact no node holds is owed to the
    analysis that gives it one. A record that cannot be read is `judged()`'s to name, once.
    Only `siegard-reconcile/3` and later records carry the list — an earlier record folded the
    same observation into a node's `conforms`, where it is indistinguishable from a
    contradiction, and nothing here rewrites one to say otherwise."""
    stated: list[dict] = []
    directory = home / RECONCILE_DIR
    if not directory.is_dir():
        return stated
    for record in sorted(directory.glob("*.md")):
        front, _ = reconciliation_or_reason(record)
        if front is None:
            continue
        for entry in front.get("unstated") or []:
            if not isinstance(entry, dict):
                continue
            if not all(isinstance(entry.get(f), str) for f in ("file", "where", "evidence", "cost")):
                continue
            stated.append(dict(entry, record=record.name))
    return stated


def owed_reading(target: Path) -> tuple[dict | None, list[str]]:
    """Everything `--owed` says, computed and not yet printed: the findings no bind closed by class,
    the pairs the records answer both ways, the unstated facts, and the nodes a refused
    certification left with a testable remainder — or the problems that stopped the reading.

    One home for the reading, because two forms now print from it: `--owed` in full, and
    `--convergence` as a tally kept beside the binding states. A second walk over the corpus
    would be a second reader of `siegard-reconcile/`, and the one thing this file says about that
    corpus is that `--owed` is its only reader."""
    home = home_of(target)
    offset = Path(os.path.relpath(target.resolve(), home.resolve())).as_posix()
    found, cleared, unreadable = judged(home)

    declared = load(target)
    bound: dict[tuple[str, str], str] = {}
    if declared is not None:
        problems = problems_of(declared)
        if problems:
            return None, [f"{trace_path(target)}: {problem}" for problem in problems]
        for entry in declared.get("bindings") or []:
            for held in entry.get("files") or []:
                if isinstance(held, dict) and isinstance(held.get("path"), str):
                    bound[(entry.get("node"), held["path"])] = held.get("digest")

    listed: dict[str, list[tuple[str, str, str]]] = {UNSEEN: [], COVERED: [], REPORTED: []}
    answered_both_ways = []
    for (node, path), records in sorted(found.items()):
        if not under(path, [offset]):
            continue
        where = ", ".join(sorted(set(records)))
        source = home / path
        stored = bound.get((node, path))
        if (node, path) in cleared:
            answered_both_ways.append((node, path, where,
                                       ", ".join(sorted(set(cleared[(node, path)]))),
                                       "no binding" if stored is None else
                                       "bound, and stale" if not source.is_file()
                                       or spec.digest_of(source) != stored else "bound, and current"))
            continue
        if stored is None:
            listed[UNSEEN].append((node, path, where))
        elif not source.is_file() or spec.digest_of(source) != stored:
            listed[REPORTED].append((node, path, where))
        else:
            listed[COVERED].append((node, path, where))

    testable, certified = remainders_of(home)
    restated = restated_of(home)
    live = test_decided(declared, home, offset) if declared is not None else {}
    by_reading = reading_counts(declared, home, offset) if declared is not None else {}
    listed_nodes = {node: said for node, said in testable.items()
                    if node not in live and node not in certified
                    and any(under(f, [offset]) for s in said for f in s["files"])}
    both_ways = sorted(node for node in testable if node in certified and node not in live)
    # What decides each bound node of this target, per class: a certification that still stands, a
    # reading with a test a refused certification said would close it, or a reading alone. A node
    # is this target's when a file it is bound to sits under it. Counted by node and
    # never as a rate: «counts nodes and never a rate» (SPEC-004 R37). The trace counts bindings
    # by file, and a reader took that count for one of nodes.
    deciders: dict[str, list[int]] = {}
    for node in sorted({e.get("node") for e in (declared or {}).get("bindings") or []
                        if isinstance(e, dict) and isinstance(e.get("node"), str)
                        and any(isinstance(f, dict) and isinstance(f.get("path"), str)
                                and under(f["path"], [offset]) for f in e.get("files") or [])}):
        slot = deciders.setdefault(node.split("/")[0], [0, 0, 0])
        slot[0 if node in live else 1 if node in listed_nodes else 2] += 1
    return {"home": home, "offset": offset, "unreadable": unreadable, "listed": listed,
            "deciders": deciders,
            "both_ways_pairs": answered_both_ways, "stated": unstated_of(home),
            "restated": [e for e in restated if e["standing"]],
            "restated_gone": [e for e in restated if not e["standing"]],
            "testable_nodes": listed_nodes, "both_ways_nodes": both_ways,
            "by_reading": by_reading,
            "total": sum(len(rows) for rows in listed.values())}, []


def planned_nodes_of(plan_root: Path) -> set[str]:
    """The specification nodes some task of the plan implements, read from the derived index's
    `implements` edges — never from a reading of the tasks."""
    try:
        graph = json.loads((plan_root / plan.PLAN_FILE).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return set()
    return {edge["to"] for edge in graph.get("edges") or []
            if isinstance(edge, dict) and edge.get("kind") == "implements"
            and isinstance(edge.get("from"), str) and edge["from"].startswith("task/")
            and isinstance(edge.get("to"), str)}


def owed(target: Path, show_all: bool = False, plan_root: Path | None = None) -> int:
    """What the reconciliation records found against and no bind could close, by whether the drift
    report says it too.

    Three states, and only the third is one a reader already had. A pair nothing binds is one no
    `--check` can ever reach — the judge opened it as a candidate, or the fact it names lives in a
    file this one is not bound to — so its finding has exactly one home and this is it. A pair
    bound at the content on disk now is worse: it was reachable, and a bind stamped the very
    content the finding was read in, so the symptom is gone while the finding stands. A pair whose
    binding is stale is already in the drift report, and what this adds is the record that says
    what was found in it.

    A finding some record cleared is not listed. A clearance in the corpus is a closure, and
    printing every remediated pair would rebuild the unreadable report this file spends its
    receipts preventing — wherever remediation happens at all, the remediated pairs outnumber
    everything else here. The count rides a receipt instead, and `--all` lists them, exactly as
    the same flag already works one form over: two judgments answering one pair both ways is what
    that list shows, and it is worth a reader's attention for a different reason than a finding is."""
    if not target.is_dir():
        print(f"cannot run: {target} is not a directory", file=sys.stderr)
        return CANNOT_RUN

    reading, problems = owed_reading(target)
    if reading is None:
        for problem in problems:
            print(problem)
        return 1
    home, offset = reading["home"], reading["offset"]
    for problem in reading["unreadable"]:
        print(f"{RECONCILE_DIR}/{problem}")
    listed, answered_both_ways, total = reading["listed"], reading["both_ways_pairs"], reading["total"]

    if not total and not answered_both_ways and not reading["unreadable"]:
        # Said, and not returned on: what follows is owed to other parties than a bind — the
        # analysis, a test's author — and a record holding only those is not a record holding
        # nothing. Not said over a record nobody could read: what it holds is exactly what is
        # not known.
        print(f"nothing owed: no reconciliation record under {home / RECONCILE_DIR} holds a "
              f"finding against a node under {offset} that no record cleared")

    for cls in (UNSEEN, COVERED, REPORTED):
        rows = listed[cls]
        if not rows:
            continue
        print(f"{cls}: {OWED_CLASSES[cls]}")
        grouped: dict[str, list[tuple[str, str]]] = {}
        for node, path, where in rows:
            grouped.setdefault(path, []).append((node, where))
        for path, pairs in sorted(grouped.items()):
            print(f"  {path}")
            for node, where in sorted(pairs):
                print(f"    {node} — found against in {where}")

    if total:
        files = {path for rows in listed.values() for _, path, _ in rows}
        print(f"\n{total} finding(s) no bind closed, over {len(files)} file(s):")
        for cls in (UNSEEN, COVERED, REPORTED):
            print(f"  {len(listed[cls])} {cls}: {OWED_CLASSES[cls]}")
        silent = len(listed[UNSEEN]) + len(listed[COVERED])
        if silent:
            print(f"  {silent} of them appear in no --check report, and nothing about the files "
                  f"has to change for that to stay true; this form is where they are said")

    if answered_both_ways:
        print(f"\n{len(answered_both_ways)} pair(s) the records answer both ways are not listed "
              f"above: a clearance closes a finding here. No chronology is available — a record "
              f"carries no timestamp and several land in one commit — so which judgment is "
              f"current is a reading of the records themselves.")
        if show_all:
            for node, path, against, by, state in answered_both_ways:
                print(f"  {path}")
                print(f"    {node} — found against in {against}; cleared in {by}; "
                      f"the trace holds it {state}")
        else:
            print("  `--all` lists them, each with what the trace holds for it now")

    # Reported apart from everything above, because it is owed to somebody else. A pair's finding
    # waits on a bind; a fact no node holds waits on the analysis that gives it one, and counting
    # the two together is what let a correct binding read as contested for as long as the gap stood.
    stated = reading["stated"]
    if stated:
        print(f"\n{len(stated)} unstated fact(s) the records name, over "
              f"{len({e['file'] for e in stated})} file(s) — the source states them and no node "
              f"holds them. No bind closes one and none is counted above:")
        rows = sorted(stated, key=lambda e: (e["file"], e["where"]))
        for entry in (rows if show_all else rows[:RANK_HELD_BACK]):
            print(f"  {entry['file']} — {entry['where']}: {entry['cost']} [{entry['record']}]")
        if not show_all and len(rows) > RANK_HELD_BACK:
            print(f"  ... and {len(rows) - RANK_HELD_BACK} more; `--all` lists them")
        print("  each is the analysis's to close, through the node that gives the fact a home")

    # Owed to nobody's judgment: the pair conforms, and the text restating it is prose the
    # comment route removes. Listed so the removal has a list; counted nowhere above.
    restated = reading["restated"]
    gone = reading["restated_gone"]
    if restated:
        unresolved = sum(1 for e in restated if e["unresolved"])
        print(f"\n{len(restated)} place(s) the records name where text in the source restates a "
              f"node's fact the code holds, over {len({e['file'] for e in restated})} file(s), "
              f"the quoted text still in the file"
              + (f" — {unresolved} of them on a target the project file does not resolve, "
                 f"so unchecked and kept" if unresolved else "")
              + ". The pair conforms and none is counted above:")
        rows = sorted(restated, key=lambda e: (e["file"], e["where"]))
        for entry in (rows if show_all else rows[:RANK_HELD_BACK]):
            print(f"  {entry['file']} — {entry['where']}"
                  + (f" ({entry['node']})" if isinstance(entry.get("node"), str) else "")
                  + f" [{entry['record']}]")
        if not show_all and len(rows) > RANK_HELD_BACK:
            print(f"  ... and {len(rows) - RANK_HELD_BACK} more; `--all` lists them")
        print("  a comment is removed, never refreshed, and the file reconciled after")
    if gone:
        print(f"{'' if restated else chr(10)}{len(gone)} more the records name whose quoted text "
              f"is no longer in the file: answered, and kept in the record that read it")

    # Owed to a third party again: a certification the auditor refused while saying a test could
    # close what is left. Nothing here binds anything and nothing counts above. The file's own
    # count of bindings a reading decides is printed beside each, because the saving a test buys
    # is per file — a judge reads the whole file for the first binding a reading still decides —
    # and a node closed on a file with nine reading-decided siblings frees no judge yet.
    listed_nodes, both_ways, by_reading = (reading["testable_nodes"], reading["both_ways_nodes"],
                                           reading["by_reading"])
    if plan_root is not None:
        # A closure reads what its own plan leaves owed: the filter is the index's `implements`
        # edges, so a node the plan never named is not this plan's debt whatever its state.
        planned = planned_nodes_of(plan_root)
        kept = {node: said for node, said in listed_nodes.items() if node in planned}
        kept_both = [node for node in both_ways if node in planned]
        print(f"\n{len(kept)} of {len(listed_nodes)} node(s) owed a test are implemented by a task "
              f"of {plan_root.name}"
              + (f", and {len(kept_both)} of {len(both_ways)} answered both ways" if both_ways
                 else ""))
        listed_nodes, both_ways = kept, kept_both
    if listed_nodes:
        print(f"\n{len(listed_nodes)} node(s) a refused certification left decided by reading with "
              f"a testable remainder — the auditor named the assertion that would close each, and "
              f"a node a certified test decides pays no judge again:")
        rows = sorted(listed_nodes.items())
        for node, said in (rows if show_all else rows[:RANK_HELD_BACK]):
            records = ", ".join(sorted({s["record"] for s in said}))
            print(f"  {node} [{records}]")
            for why in sorted({s["why"] for s in said}):
                print(f"    would close it: {why}")
            for path in sorted({f for s in said for f in s["files"] if under(f, [offset])}):
                spelled = (path if offset in (".", "")
                           else PurePosixPath(path).relative_to(offset).as_posix())
                counts = by_reading.get(path)
                if counts is None:
                    print(f"    {spelled} — the trace binds nothing to this file now")
                    continue
                reading_n, step, test = counts
                print(f"    {spelled} — {reading_n} binding(s) a reading decides on this file"
                      + (f", {step} by a registry step" if step else "")
                      + (f", {test} by a certified test" if test else "")
                      + ("; closing this one frees its judge" if reading_n == 1 else ""))
        if not show_all and len(rows) > RANK_HELD_BACK:
            print(f"  ... and {len(rows) - RANK_HELD_BACK} more; `--all` lists them")
        print("  each is closed by writing the test named, and the route that writes it is a "
              "proof increment: `/plan-work` and `/implement-task` under a grant, with an ask naming the proof increment and, "
              "per fact to close, the node, the assertion verbatim, the record in brackets and "
              "the files above, spelled from the target source root as printed — /plan-work "
              "plans one task per fact, /implement-task writes the "
              "proof alone, and the review certifies it. Which facts are worth a test is the "
              "asker's; name the ones wanted, under a new slug")
    if both_ways:
        print(f"\n{len(both_ways)} node(s) with a testable remainder in one record and a "
              f"certification in another are not listed above, and the trace holds no live "
              f"certification for them; which is current is a reading of the records: "
              f"{', '.join(both_ways)}")
    if reading["deciders"]:
        print("\nwhat decides the nodes the trace binds, per class — a count of nodes, never a "
              "coverage figure:")
        for cls, (test, owed_test, by_reading_alone) in sorted(reading["deciders"].items()):
            print(f"  {cls}: {test} by a certified test, {owed_test} by reading with a test owed, "
                  f"{by_reading_alone} by reading")
    return 1 if total or reading["unreadable"] else 0


def convergence(target: Path, spec_root: Path, parent: Path, show_all: bool = False) -> int:
    """Every node of the specification in exactly one state, read across the trace and every
    initiative — live, closed, or archived out of the tree — with the judged side kept beside it.

    The four readings this composes exist and are each correct alone: `--check` says which
    bindings moved, `--owed` what the records found, `deliver.py --outstanding` what a live plan
    still owes, `plan.py --unplanned` what no plan named. Composed by hand they answer wrongly,
    and the ways they answer wrongly are the semantics this form encodes once: an initiative
    `/siegard-archive` removed still planned what it named; an epic's `uncovered` is a decision
    and not a gap; a node a delivery honored without encoding is bound to nothing by design; a
    file a project declared freely edited is stale in fact and held back from the report on
    purpose. A reader who knows three of the four reports a healthy tree as one carrying dozens of
    nodes nobody asked for.

    A query and never a check: exit 0 over whatever it finds, counted by class, no figure. A node
    the work has not reached is an ordinary state of a specification, and a form that graded it
    would be a number that must rise — and satisfying it produces bindings nobody needed. The
    judged side is printed apart and said to be apart: a binding that computes is a fact about
    bytes, and a record that found against a node is a fact about a reading, and a tally that
    added them would be a reading of neither."""
    for where, what in ((target, "target source root"), (spec_root, "specification root")):
        if not where.is_dir():
            print(f"cannot run: {what} {where} is not a directory", file=sys.stderr)
            return CANNOT_RUN
    # A work root nobody has planned into yet does not exist, and that is the ordinary state of a
    # project whose code arrived by adoption: no initiative is a count of zero, not a stop. A path
    # that exists and is not a directory is still one.
    planned_in = parent.is_dir()
    if parent.exists() and not planned_in:
        print(f"cannot run: work root {parent} is not a directory", file=sys.stderr)
        return CANNOT_RUN
    if planned_in and any((parent / kind).is_dir() for kind in plan.KINDS):
        print(f"cannot run: {parent} holds {'/'.join(plan.KINDS)} directories of its own, so it "
              f"is one initiative rather than the directory they sit in; name its parent",
              file=sys.stderr)
        return CANNOT_RUN

    spec_nodes, spec_problems = plan.load_base(spec_root)
    if spec_problems:
        for problem in spec_problems:
            print(problem, file=sys.stderr)
        print(f"cannot run: the specification at {spec_root} does not hold together "
              f"({len(spec_problems)} problem(s) above); fix it with spec.py first",
              file=sys.stderr)
        return CANNOT_RUN
    normative = {nid: node for nid, node in spec_nodes.items()
                 if node["cls"] not in ("log", "context")}

    home = home_of(target)
    declared = load(target)
    bound: set[str] = set()
    stale: set[str] = set()
    held_only: set[str] = set()
    bindings = 0
    if declared is not None:
        problems = problems_of(declared)
        if problems:
            for problem in problems:
                print(f"{trace_path(target)}: {problem}")
            return 1
        written_against = (home / declared["specification"]).resolve()
        if written_against != spec_root.resolve():
            print(f"cannot run: the trace at {trace_path(target)} was written against "
                  f"{written_against}, and a convergence read against {spec_root} would be an "
                  f"answer about a different specification", file=sys.stderr)
            return CANNOT_RUN
        bindings = len(declared.get("bindings") or [])
        bound = {e["node"] for e in declared.get("bindings") or [] if isinstance(e.get("node"), str)}
        findings, refusals = drift_of(declared, home, certifying_steps(home, offset_of(target, home)))
        if refusals:
            for refusal in refusals:
                print(refusal)
            return 1
        listed, held = partitioned(findings, freely_edited(home))
        stale = {f[1] for f in findings}
        held_only = {f[1] for f in held} - {f[1] for f in listed}

    how, read, unreadable = (plan.naming_on_disk(parent, plan.contract()) if planned_in
                             else ({}, [], []))
    archived_how, archived, unparsed, no_git = plan.naming_archived(parent)
    for node, fields in archived_how.items():
        how.setdefault(node, set()).update(fields)

    state_of: dict[str, str] = {}
    for nid in normative:
        if nid in bound:
            state_of[nid] = STALE if nid in stale else CURRENT
        elif fields := how.get(nid):
            # An epic declares a node uncovered only over a node it covers, so `covers` rides
            # beside `uncovered` on the same node and decides nothing by itself. What says the work
            # reaches a node is a task implementing it anywhere, or a cover no epic declared
            # uncovered.
            reached = "implements" in fields or ("covers" in fields and "uncovered" not in fields)
            state_of[nid] = PLANNED_UNBOUND if reached else DECLARED_UNCOVERED
        else:
            state_of[nid] = UNREACHED
    bound_unplanned = sorted(nid for nid in bound & set(normative) if nid not in how)

    print(f"{len(normative)} node(s) of {spec_root}; "
          + (f"{bindings} binding(s) in {trace_path(target)}" if declared is not None
             else f"no trace file at {trace_path(target)} — nothing has been bound yet"))
    print(f"{len(read)} initiative(s) read under {parent}"
          + ("" if planned_in else " — it does not exist, so none stands on disk")
          + (f"; {len(unreadable)} do not hold together and were read for what they state "
             f"({', '.join(unreadable)})" if unreadable else ""))
    if no_git is not None:
        print(f"  initiatives archived out of this tree, if any, were not read: {no_git}; a node "
              f"such a plan named is counted below as one nothing planned")
    else:
        print(f"  {len(archived)} archived initiative(s) read from git at the commit before each "
              f"was removed" + (f"; {unparsed} file(s) could not be parsed" if unparsed else ""))

    print()
    for state in (CURRENT, STALE, PLANNED_UNBOUND, DECLARED_UNCOVERED, UNREACHED):
        members = sorted(nid for nid, s in state_of.items() if s == state)
        by_cls: dict[str, int] = {}
        for nid in members:
            by_cls[normative[nid]["cls"]] = by_cls.get(normative[nid]["cls"], 0) + 1
        print(f"{len(members)} {state}: {CONVERGENCE[state]}")
        if by_cls:
            print("    " + ", ".join(f"{cls} {n}" for cls, n in sorted(by_cls.items())))
        if show_all:
            for nid in members:
                print(f"      {nid}")
    if held_only:
        print(f"  of the stale, {len(held_only)} node(s) are stale only under a target this project "
              f"declares freely edited — `--check` holds those back, and this form counts them")
    files, why = untraced_of(target, declared)
    if files is None:
        print(f"\nfiles under the target: not counted — {why}")
    else:
        print(f"\nfiles under {files['offset']}: {len(files['tracked'])} tracked, "
              f"{len(files['bound'])} bound, {len(files['untraced'])} no binding names "
              f"({len(files['unsurveyed'])} unsurveyed"
              + (f", {len(files['uncertified'])} uncertified" if files["declares_tests"] else "")
              + ") — `--untraced` lists them")
    if bound_unplanned:
        print(f"\n{len(bound_unplanned)} bound node(s) no initiative names — bound by a "
              f"reconciliation over source that entered outside any task, or by a raw --bind; "
              + ("each:" if show_all else "`--all` lists them"))
        if show_all:
            for nid in bound_unplanned:
                print(f"    {nid}")

    reading, problems = owed_reading(target)
    print()
    if reading is None:
        for problem in problems:
            print(problem)
    else:
        listed = reading["listed"]
        print(f"Kept apart — the judged side, which no state above counts: "
              f"{reading['total']} finding(s) past reconciliations left open and no bind closed "
              f"({len(listed[UNSEEN])} unseen, {len(listed[COVERED])} covered, "
              f"{len(listed[REPORTED])} reported); {len(reading['both_ways_pairs'])} pair(s) the "
              f"records answer both ways; {len(reading['stated'])} unstated fact(s) the source "
              f"states and no node holds; {len(reading['restated'])} place(s) text restates a "
              f"node's fact, the quoted text still in the file, and "
              f"{len(reading['restated_gone'])} the records name whose text is gone; "
              f"{len(reading['testable_nodes'])} node(s) a refused "
              f"certification left with a testable remainder. A binding that computes is a fact "
              f"about bytes and a record that found against a node is a fact about a reading — "
              f"`--owed` names each record.")
    return 0


def encodes(target: Path, files: list[str]) -> int:
    """Which specification nodes the trace binds to each named file, and whether each binding still
    computes.

    The drift report cannot answer this and was never meant to: it is keyed by drift, so a file is
    in it because it changed. A file whose bindings are all intact is absent from it and reads
    exactly like a file the trace binds nothing to — two states a reconciliation's locate step has
    to tell apart before it can hand a judge a node set, since the second is a file to report and
    the first is a file whose nodes still have to be read. Getting it meant opening the trace and
    reading the bindings by hand, which nothing validates: a binding missed there is a judge handed
    a node set short one node, and the record that comes back reads exactly like a complete one.

    A query and never a check. Every stale binding it prints is a `code` finding `--check` already
    reports, so reporting it as a failure here would give one drift two exit statuses."""
    if not target.is_dir():
        print(f"cannot run: {target} is not a directory", file=sys.stderr)
        return CANNOT_RUN

    home = home_of(target)
    declared = load(target)
    if declared is None:
        print(f"no trace file: {trace_path(target)} does not exist; nothing has been bound in "
              f"this target, so every named file is one the trace binds nothing to")
        return 0

    traced, problems = traced_files_of(target, home, files)
    for problem in problems:
        print(f"cannot run: {problem}", file=sys.stderr)
    if problems:
        return CANNOT_RUN

    index: dict[str, list[tuple[str, str]]] = {}
    # A test the trace pins as some node's proof is a file this form is asked about like any
    # other, and answering that the trace binds nothing to it is false where the trace names it
    # by path. It is not a binding — the node is not encoded there — so it is said apart: what a
    # proof answers for is whether the fact holds, never where it lives.
    proves: dict[str, list[tuple[str, str]]] = {}
    for entry in declared.get("bindings") or []:
        for held in entry.get("files") or []:
            if isinstance(held, dict) and isinstance(held.get("path"), str):
                index.setdefault(held["path"], []).append((entry.get("node"),
                                                           held.get("digest")))
        for held in entry.get("proof") or []:
            if isinstance(held, dict) and isinstance(held.get("path"), str):
                proves.setdefault(held["path"], []).append((entry.get("node"),
                                                            held.get("digest")))
    decided = decided_constraints(home, offset_of(target, home))
    by_test = test_decided(declared, home, offset_of(target, home))

    def proof_lines(path: str, now: str) -> list[str]:
        return [f"  proof of {node} — "
                f"{'certified over this text' if stored == now else 'the test changed since it was certified'}"
                for node, stored in sorted(proves.get(path) or [])]

    for held in traced:
        path, now = held["path"], held["digest"]
        rows = sorted(index.get(path) or [])
        if not rows:
            if path in proves:
                print(f"{path}: the trace binds no node to this file, and pins it as the proof "
                      f"of {len(proves[path])} binding(s)")
                for line in proof_lines(path, now):
                    print(line)
            else:
                print(f"{path}: the trace binds nothing to this file")
            continue
        print(f"{path}: {len(rows)} binding(s)")
        for node, stored in rows:
            if node in by_test:
                beside = f"; a certified test decides it (step `{by_test[node]}`)"
            elif node in decided:
                beside = (f"; a registry step decides it "
                          f"({', '.join(f'`{s}`' for s in decided[node])})")
            else:
                beside = ""
            print(f"  {node} — "
                  f"{'matches' if stored == now else 'stale: the file changed without a rebind'}"
                  f"{beside}")
        for line in proof_lines(path, now):
            print(line)
    return 0


def changed_paths(home: Path, ref: str | None) -> tuple[list[str], str | None]:
    """Every path the tree changed, spelled from the git toplevel, and what went wrong instead.

    With no ref this is the working tree against `HEAD` — staged, unstaged and untracked
    together, which is the set standing in front of a caller about to commit. With one it is what
    the branch changed since that ref, which is the set a reviewer of the branch is holding."""
    if ref is None:
        try:
            has_head = subprocess.run(["git", "-C", str(home), "rev-parse", "--verify", "HEAD"],
                                      capture_output=True, text=True)
        except OSError:
            return [], "git is not on this machine, and the changed set is git's to name"
        if has_head.returncode != 0:
            # Git's own message for this is its usage blurb, which says nothing a reader can act
            # on. Before the first commit there is no HEAD to compare against and every file is
            # new, so the whole tree would be the answer — which is no answer about a change.
            return [], (f"{home} holds no commit yet, so there is no HEAD to compare against and "
                        f"every file in it is new; commit the tree, or name a ref this form can "
                        f"read the change against")
        commands = [["diff", "--name-only", "HEAD"],
                    ["ls-files", "--others", "--exclude-standard"]]
    else:
        commands = [["diff", "--name-only", f"{ref}...HEAD"]]
    found: list[str] = []
    for command in commands:
        try:
            probe = subprocess.run(["git", "-C", str(home), *command],
                                   capture_output=True, text=True)
        except OSError:
            return [], "git is not on this machine, and the changed set is git's to name"
        if probe.returncode != 0:
            said = probe.stderr.strip().splitlines()
            return [], (said[-1] if said else f"git {' '.join(command)} failed in {home}")
        found += [line for line in probe.stdout.splitlines() if line]
    return sorted(set(found)), None


def encodes_changed(target: Path, ref: str | None) -> int:
    """`--encodes` over what the tree changed rather than over a set a caller spelled out.

    The conversion is the whole of what this adds. Git names every path from the toplevel and
    `--encodes` reads every path from the target source root, so composing the two by hand is the
    one step a caller gets wrong — and gets wrong silently where the wrong spelling happens to
    name a file that exists. A path outside this target is dropped rather than refused: one
    commit touching two targets is an ordinary commit, and the answer over this one is still
    whole. A file the tree deleted is dropped the same way and counted in the receipt: it has no
    digest to read, and what its bindings are now is `--check`'s question, not this one."""
    if not target.is_dir():
        print(f"cannot run: {target} is not a directory", file=sys.stderr)
        return CANNOT_RUN
    home = home_of(target)
    if home.resolve() == target.resolve() and not (home / ".git").exists():
        # `toplevel_of` answers the directory itself where git does not hold it, which every
        # other form treats as an ordinary anchor. Here it would mean an empty changed set
        # reported as a clean answer, which is the one reading this must not produce.
        print(f"cannot run: git does not hold {target}, and the changed set is git's to name",
              file=sys.stderr)
        return CANNOT_RUN
    paths, refused = changed_paths(home, ref)
    if refused is not None:
        print(f"cannot run: {refused}", file=sys.stderr)
        return CANNOT_RUN

    inside, outside, gone = [], 0, 0
    for path in paths:
        whole = home / path
        try:
            spelled = whole.resolve().relative_to(target.resolve()).as_posix()
        except ValueError:
            outside += 1
            continue
        if not whole.is_file():
            gone += 1
            continue
        inside.append(spelled)

    said = (f"against {ref}" if ref is not None else "in the working tree against HEAD")
    print(f"{len(paths)} path(s) changed {said}; {len(inside)} under {target}"
          + (f", {outside} under another target" if outside else "")
          + (f", {gone} no longer on disk — `--check` is what answers for a file that is gone"
             if gone else ""))
    if not inside:
        print("nothing changed under this target source root; no binding is in question here")
        return 0
    print()
    return encodes(target, inside)


def registry_steps(home: Path, offset: str) -> set[str] | None:
    """Every step name this target's registry declares, or nothing where the project declares no
    registry for it — which is not the same as a registry declaring no step, and is why the
    absence is `None` rather than an empty set. Nothing is held to a registry nobody named."""
    registry = registry_of(home, offset)
    if registry is None:
        return None
    return {c["step"] for c in registry.get("commands") or []
            if isinstance(c, dict) and isinstance(c.get("step"), str)}


def certifying_steps(home: Path, offset: str) -> Callable[[dict], set[str] | None]:
    """For each test-decided binding, the step names of the registry its certification is held
    to: the registry of the target whose source root holds the binding's proof — or, with no proof
    named, its files — read once per target.

    The trace is one file per git toplevel and every target under it reads the same one, so a
    report run from one target reads certifications another target's tests made. A step is a
    command of the registry that runs the test, and that is the registry of the target the test
    sits under: held to the registry of whichever target the report was run from, a certification
    the backend's `test` step decides reads as lapsed from a target whose registry names no such
    step, and the same trace reports a different drift from each of its targets. Where no one
    target's root holds every path, the certification is held to `offset`'s registry, the one the
    caller was asked about."""
    roots = sorted(set(target_roots(home).values()),
                   key=lambda root: -len(PurePosixPath(root).parts) if root not in (".", "") else 1)
    read: dict[str, set[str] | None] = {}

    def steps_for(entry: dict) -> set[str] | None:
        held = [p["path"] for p in entry.get("proof") or []
                if isinstance(p, dict) and isinstance(p.get("path"), str)]
        paths = held or [f["path"] for f in entry.get("files") or []
                         if isinstance(f, dict) and isinstance(f.get("path"), str)]
        owner = next((root for root in roots if paths and all(under(p, [root]) for p in paths)),
                     offset)
        if owner not in read:
            read[owner] = registry_steps(home, owner)
        return read[owner]
    return steps_for


def test_decided(declared: dict, home: Path, offset: str | None = None) -> dict[str, str]:
    """Every node the trace binds as decided by a test *and whose certification still stands*,
    with the step that runs it.

    Two things are recomputed rather than taken from the fields, because a certification is a
    claim about the world and the fields are only what it claimed. The proof's digests: a
    certification whose test's text moved is what `drift_of` reports under `proof`, and what it
    says there is that the binding is decided by reading until a judgment certifies the test as it
    now stands — a reader built on the field alone would be told by one line of a report that the
    certification lapsed and by another that the step's run answers for the pair, and acting on the
    second skips the reading the first says is owed. And the step: a registry that renamed or
    dropped it leaves the binding naming a step nothing can run, which `--stage` would then put in
    a mechanical tier no run could ever answer — a pair with no judge and no runnable step is the
    one state this route has no exit from."""
    steps_for = certifying_steps(home, offset) if offset is not None else None
    live = {}
    for entry in declared.get("bindings") or []:
        if not isinstance(entry, dict) or entry.get("decided_by") != DECIDED_BY_TEST \
                or not isinstance(entry.get("step"), str):
            continue
        steps = steps_for(entry) if steps_for is not None else None
        if steps is not None and entry["step"] not in steps:
            continue
        proof = entry.get("proof") or []
        if all(isinstance(held, dict) and (home / held["path"]).is_file()
               and spec.digest_of(home / held["path"]) == held["digest"] for held in proof):
            live[entry["node"]] = entry["step"]
    return live


RANK_HELD_BACK = 15


def read_material(path: Path) -> tuple[dict | None, list[dict], list[str]]:
    """One file of material: its frontmatter held to the contract its `contract_version` names —
    `intent.json` for material read from tests, `survey.json` otherwise — and every fact line, a
    top-level bullet under Facts, Answers, Vocabularies or Upstream artifacts, with its line number
    in the file and the files of `files` it names in backticks. On intent material each fact also
    carries the tests of `tests` it names, and a line naming no test or no governed file is
    refused by number: «Every fact line of intent material names a test the material read and a
    file of the source it governs, and a line that names no test or no governed file is refused»
    (SPEC-005 R9). Exactly one of the mapping and a non-empty problem list is set."""
    if not path.is_file():
        return None, [], [f"{path} does not exist"]
    text, unreadable = spec.read_node(path)
    if text is None:
        return None, [], [f"{path}: {unreadable}"]
    match = spec.FENCE.match(text)
    if not match:
        return None, [], [f"{path} carries no frontmatter fence; material opens with one"]
    try:
        front = spec.load_yaml(match.group(1)) or {}
    except yaml.YAMLError as broken:
        return None, [], [f"{path}: frontmatter does not parse: {broken}"]
    intent = isinstance(front, dict) and front.get("contract_version") == INTENT_VERSION
    contract = INTENT_CONTRACT if intent else SURVEY_CONTRACT
    if not contract.is_file():
        return None, [], [f"{contract} is missing; nothing can be validated without it"]
    schema = json.loads(contract.read_text(encoding="utf-8"))
    problems = [f"{path}: {'/'.join(str(part) for part in error.path) or 'frontmatter'}: "
                f"{error.message}" for error in Draft202012Validator(schema).iter_errors(front)]
    if problems:
        return None, [], problems
    area = set(front["files"])
    read = set(front["tests"]) if intent else set()
    facts: list[dict] = []
    heading = None
    offset = match.group(0).count("\n")
    for number, line in enumerate(text[match.end():].split("\n"), start=offset + 1):
        if line.startswith("## "):
            heading = line[3:].strip()
            continue
        if heading in FACT_HEADINGS and line.startswith("- "):
            quoted = re.findall(r"`([^`]+)`", line)
            named = [token for token in quoted if token in area]
            fact = {"at": f"{path.name}:{number}", "line": number, "text": line[2:],
                    "files": sorted(set(named)), "heading": heading}
            if intent:
                fact["tests"] = sorted({token for token in quoted if token in read})
                missing = [what for what, held in (("a test of `tests`", fact["tests"]),
                                                   ("a file of `files`", fact["files"]))
                           if not held]
                if missing:
                    problems.append(f"{path}:{number}: the fact names {' or '.join(missing)} "
                                    f"nowhere in backticks — an intent fact names the test it "
                                    f"was read at and each source file it governs: "
                                    f"{line[2:][:90]}")
            facts.append(fact)
    if problems:
        return None, [], problems
    return front, facts, []


MATERIAL_CONTRACT_PREFIX = "siegard-"
PROSE_HEADING = re.compile(r" {0,3}#{1,6}(\s|$)")
PROSE_RULE = re.compile(r" {0,3}([-*_])( *\1){2,} *$")
PROSE_BOLD = re.compile(r" {0,3}(\*\*|__)\S")
PROSE_LIST = re.compile(r"([-*+]|\d{1,9}[.)])(\s|$)")
PROSE_TABLE_SEPARATOR = re.compile(r"\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$")
PROSE_FENCE = re.compile(r" {0,3}(`{3,}|~{3,})")


def declares_material_contract(path: Path) -> bool:
    """Whether the file opens with frontmatter naming a Siegard contract — survey, intent, or one
    this reader does not know, which `read_material` then refuses rather than reading as prose."""
    text, _ = spec.read_node(path)
    match = spec.FENCE.match(text or "")
    if not match:
        return False
    try:
        front = spec.load_yaml(match.group(1)) or {}
    except yaml.YAMLError:
        return False
    version = front.get("contract_version") if isinstance(front, dict) else None
    return isinstance(version, str) and version.startswith(MATERIAL_CONTRACT_PREFIX)


def prose_item_lines(text: str) -> list[tuple[int, str]]:
    """The item lines of material that declares no Siegard material contract — «a line opening
    with bold text, a list item opening at the line's start, a table body row, or the first line
    of any other paragraph, outside frontmatter, code fences and headings» (SPEC-001 R16) — each
    with its number in the file. A table's header row, the row its separator follows, is no body
    row; a thematic break and an HTML comment are no paragraph."""
    lines = text.split("\n")
    first = 0
    match = spec.FENCE.match(text)
    if match:
        first = match.group(0).count("\n")
    items: list[tuple[int, str]] = []
    fence: str | None = None
    comment = False
    previous = "boundary"
    for index in range(first, len(lines)):
        line = lines[index]
        stripped = line.strip()
        if fence is not None:
            if stripped.startswith(fence):
                fence = None
                previous = "boundary"
            continue
        if comment:
            if "-->" in line:
                comment = False
                previous = "boundary"
            continue
        opened = PROSE_FENCE.match(line)
        if opened:
            fence = opened.group(1)[0] * 3
            previous = "boundary"
            continue
        if stripped.startswith("<!--"):
            comment = "-->" not in stripped
            previous = "boundary"
            continue
        if not stripped or PROSE_HEADING.match(line) or PROSE_RULE.match(line):
            previous = "boundary"
            continue
        if stripped.startswith("|"):
            following = lines[index + 1].strip() if index + 1 < len(lines) else ""
            separator = PROSE_TABLE_SEPARATOR.match(stripped)
            header = following.startswith("|") and PROSE_TABLE_SEPARATOR.match(following)
            if not separator and not header:
                items.append((index + 1, stripped))
            previous = "boundary"
            continue
        if PROSE_BOLD.match(line) or PROSE_LIST.match(line) or previous == "boundary":
            items.append((index + 1, stripped))
        previous = "paragraph"
    return items


def read_prose(path: Path) -> tuple[dict | None, list[dict], list[str]]:
    """One file of material that declares no Siegard material contract, read as `read_material`
    reads survey material: every item line, with its number in the file. Prose names no area, so
    no fact carries files and an adoption has nothing to judge from it."""
    if not path.is_file():
        return None, [], [f"{path} does not exist"]
    text, unreadable = spec.read_node(path)
    if text is None:
        return None, [], [f"{path}: {unreadable}"]
    facts = [{"at": f"{path.name}:{number}", "line": number, "text": line, "files": [],
              "heading": None} for number, line in prose_item_lines(text)]
    return {"prose": True, "files": []}, facts, []


def survey(paths: list[Path]) -> int:
    """Hold material to its contract, file by file, and count what each holds: fact lines per
    heading, and the files of the area no fact names — on intent material also the tests no fact
    was read at. Refused whole where one file fails — a material file the adoption reads later as
    if it held together is material nobody held."""
    problems: list[str] = []
    counted: list[tuple[Path, dict, list[dict]]] = []
    for path in paths:
        front, facts, held = read_material(path)
        if front is None:
            problems += held
            continue
        if front["contract_version"] == INTENT_VERSION:
            problems += intent_scope_problems(path, front)
        else:
            problems += [f"{path}: lists {given}, which the target's declared test scope holds; "
                         f"a test is a certification's material and never a survey's"
                         for given in declared_tests_of_material(path, front)]
        counted.append((path, front, facts))
    if problems:
        for problem in problems:
            print(f"cannot run: {problem}", file=sys.stderr)
        return CANNOT_RUN
    for path, front, facts in counted:
        per_heading = {heading: sum(1 for f in facts if f["heading"] == heading)
                       for heading in FACT_HEADINGS}
        named = {given for f in facts for given in f["files"]}
        silent = [given for given in front["files"] if given not in named]
        print(f"{path}: {len(facts)} fact line(s) over {len(front['files'])} file(s) — "
              + ", ".join(f"{heading} {n}" for heading, n in per_heading.items()))
        if silent:
            print(f"  {len(silent)} file(s) no fact names: {', '.join(silent)}")
        if front["contract_version"] == INTENT_VERSION:
            cited = {given for f in facts for given in f["tests"]}
            unread = [given for given in front["tests"] if given not in cited]
            if unread:
                print(f"  {len(unread)} test(s) no fact was read at: {', '.join(unread)}")
    return 0


def scopes_of_material(path: Path, front: dict) -> tuple[bool, list[dict] | None]:
    """Whether the material's `target` is one `siegard.json` declares, and the test scopes it
    declares for that target, read from the project the material sits in."""
    home = home_of(path.resolve().parent)
    where = target_roots(home).get(front.get("target")) if isinstance(front.get("target"), str) \
        else None
    if where is None:
        return False, None
    return True, test_scopes_of(home, where)


def declared_tests_of_material(path: Path, front: dict) -> list[str]:
    """The files survey material lists that its target declares as tests. Asked only of the
    `--survey` form: a ledger rereads its material through `read_material`, and material held
    before a project declared its tests is read as it was held."""
    _, scopes = scopes_of_material(path, front)
    return [given for given in front.get("files") or [] if declared_test(scopes, given)]


def intent_scope_problems(path: Path, front: dict) -> list[str]:
    """Every way intent material disagrees with the test scope its target declares: a target
    `siegard.json` does not hold, a target that declares no tests — so no file is known to be
    one — a listed test the scope does not hold, and a governed file it does hold."""
    known, scopes = scopes_of_material(path, front)
    if not known:
        return [f"{path}: target {front['target']} is no key of siegard.json's `targets`"]
    if scopes is None:
        return [f"{path}: the project declares no tests for target {front['target']}, so no "
                f"file is known to be one — declare them in siegard.json's `tests` through "
                f"/siegard-config, then hold this material again"]
    return ([f"{path}: lists {given} under `tests`, which the target's declared test scope "
             f"does not hold; intent material is read from declared tests"
             for given in front["tests"] if not declared_test(scopes, given)]
            + [f"{path}: lists {given} under `files`, which the target's declared test scope "
               f"holds; a test is where an intent fact was read and never a file it governs"
               for given in front["files"] if declared_test(scopes, given)])


def read_ledger(ledger: Path) -> tuple[dict | None, dict[str, list[dict]], list[str]]:
    """The ledger held to its contract, with every material file it names read against its own
    contract — keyed by the path the ledger spells — or the problems that stop the reading."""
    front, why = frontmatter_of(ledger)
    if front is None:
        return None, {}, [why or f"{ledger} cannot be read"]
    if not LEDGER_CONTRACT.is_file():
        return None, {}, [f"{LEDGER_CONTRACT} is missing; nothing can be validated without it"]
    schema = json.loads(LEDGER_CONTRACT.read_text(encoding="utf-8"))
    problems = [f"{'/'.join(str(part) for part in error.path) or 'ledger'}: {error.message}"
                for error in Draft202012Validator(schema).iter_errors(front)]
    if problems:
        return None, {}, problems
    surveys: dict[str, list[dict]] = {}
    fronts: dict[str, dict] = {}
    digests = front.get("digests") or {}
    for relative in front["material"]:
        path = ledger.parent / relative
        prose = path.is_file() and not declares_material_contract(path)
        reader = read_prose if prose else read_material
        material_front, facts, held = reader(path)
        if material_front is None:
            problems += held
            continue
        recorded = digests.get(relative)
        if recorded is not None or prose:
            now = spec.digest_of(path)
            if recorded is None:
                problems.append(f"digests: {relative} has none — «The ledger records the sha256 "
                                f"digest of every such file» (SPEC-001 R16); as it stands now it "
                                f"is {now}")
            elif recorded != now:
                problems.append(f"digests: {relative} is {now} now, not {recorded} — «a ledger "
                                f"whose digest no longer matches its file is refused, because its "
                                f"line numbers no longer locate the items» (SPEC-001 R16); answer "
                                f"the ledger again over the material as it stands")
        for fact in facts:
            fact["at"] = f"{relative}:{fact['line']}"
        surveys[relative] = facts
        fronts[relative] = material_front
    if problems:
        return None, {}, problems
    front["_surveys"] = fronts
    return front, surveys, []


def open_lines(ledger: Path) -> int | None:
    """How many lines of the material the ledger leaves open — the count «leads the state the
    analysis's handoff carries» (SPEC-001 R16) — read from its frontmatter alone; None where
    the ledger cannot be read as one."""
    front, _ = frontmatter_of(ledger)
    if not isinstance(front, dict) or not isinstance(front.get("entries"), list):
        return None
    return len({entry.get("at") for entry in front["entries"]
                if isinstance(entry, dict) and "open" in entry})


def ledger_candidates(front: dict, surveys: dict[str, list[dict]]) -> dict[str, set[str]]:
    """Per file of the material's areas, the nodes the ledger lands its facts in — what an
    adoption's judge of that file is handed as its candidates. A file no fact names is a key with
    an empty set: it is judged for what it states that no node holds, against nothing in
    particular."""
    by_at = {fact["at"]: fact for facts in surveys.values() for fact in facts}
    per_file: dict[str, set[str]] = {}
    for material_front in front["_surveys"].values():
        for path in material_front["files"]:
            per_file.setdefault(path, set())
    for entry in front["entries"]:
        fact = by_at.get(entry["at"])
        if fact is None or "node" not in entry:
            continue
        for path in fact["files"]:
            per_file.setdefault(path, set()).add(entry["node"])
    return per_file


def ledger(path: Path, spec_root: Path) -> int:
    """Hold a ledger to the material it accounts for and to the specification it names.

    «Every item line of a material file the analysis is given lands in a node, is left out with a
    stated reason, or is left open with what remains to answer» (SPEC-001 R16); on survey and
    intent material those lines are its fact lines, and «Every fact line of the material lands in
    a node or is left out with a stated reason» (SPEC-005 R8). Every line has at least one
    entry; every entry names a line; every node named is one the specification holds; every file
    that declares no material contract carries its digest, matching. Refused whole otherwise: a
    ledger short one line reads exactly like a complete one, and the line it is short is the one
    the analysis dropped. Sound, it prints the lines still open, the reasons lines were left out
    grouped by count, and what an adoption reads from it — the file set, and the candidates per
    file."""
    if not spec_root.is_dir():
        print(f"cannot run: {spec_root} is not a directory", file=sys.stderr)
        return CANNOT_RUN
    front, surveys, problems = read_ledger(path)
    if front is None:
        for problem in problems:
            print(f"cannot run: {problem}", file=sys.stderr)
        return CANNOT_RUN
    nodes, status = sound_specification(spec_root)
    if nodes is None:
        return status
    by_at = {fact["at"]: fact for facts in surveys.values() for fact in facts}
    prose = {relative for relative, held in front["_surveys"].items() if held.get("prose")}
    landed: dict[str, list[dict]] = {}
    for index, entry in enumerate(front["entries"]):
        if entry["at"] not in by_at:
            if entry["at"].rsplit(":", 1)[0] in prose:
                problems.append(f"entries[{index}]: {entry['at']} is no item line of the material "
                                f"— a line opening with bold text, a list item at the line's "
                                f"start, a table body row or the first line of a paragraph")
            else:
                problems.append(f"entries[{index}]: {entry['at']} is no fact line of the material "
                                f"— a top-level bullet under {', '.join(FACT_HEADINGS)}")
            continue
        node = entry.get("node")
        if node is not None and node not in nodes:
            problems.append(f"entries[{index}]: {spec_root} holds no node {node}")
        if node is not None and is_descriptor(node):
            problems.append(f"entries[{index}]: {node} {DESCRIPTOR_REFUSAL}")
        landed.setdefault(entry["at"], []).append(entry)
    dropped = [fact for facts in surveys.values() for fact in facts if fact["at"] not in landed]
    for fact in dropped:
        problems.append(f"{fact['at']}: no entry — «Every fact line of the material lands in a "
                        f"node or is left out with a stated reason» (SPEC-005 R8): {fact['text'][:90]}"
                        if fact["at"].rsplit(":", 1)[0] not in prose else
                        f"{fact['at']}: no entry — «Every item line of a material file the analysis "
                        f"is given lands in a node, is left out with a stated reason, or is left open "
                        f"with what remains to answer» (SPEC-001 R16): {fact['text'][:90]}")
    if problems:
        for problem in problems:
            print(f"{path}: {problem}")
        print(f"\n{len(problems)} problem(s); a fact with no entry is a fact the analysis "
              f"dropped — land it in a node, say why none holds it, or say what remains open.")
        return 1
    facts_total = sum(len(f) for f in surveys.values())
    in_nodes = sum(1 for at, entries in landed.items() if any("node" in e for e in entries))
    still_open = sorted((at for at, entries in landed.items() if any("open" in e for e in entries)),
                        key=lambda at: (at.rsplit(":", 1)[0], int(at.rsplit(":", 1)[1])))
    outside = sum(1 for at, entries in landed.items()
                  if all("outside" in e for e in entries))
    per_file = ledger_candidates(front, surveys)
    every_node = sorted({e["node"] for e in front["entries"] if "node" in e})
    print(f"ledger sound: {facts_total} fact line(s) over {len(surveys)} material file(s) — "
          f"{in_nodes} landed in {len(every_node)} node(s), {outside} left out with a reason, "
          f"{len(still_open)} open")
    if still_open:
        print(f"  open: {len(still_open)} line(s) the analysis has not answered yet — «so an "
              f"analysis with lines open is never handed as complete» (SPEC-001 R16):")
        for at in still_open:
            remains = "; ".join(e["open"] for e in landed[at] if "open" in e)
            print(f"    {at}: {remains[:160]}")
    reasons: dict[str, int] = {}
    for entries in landed.values():
        for entry in entries:
            if "outside" in entry:
                reasons[entry["outside"]] = reasons.get(entry["outside"], 0) + 1
    if reasons:
        print(f"  left out, by reason ({len(reasons)} distinct, largest first):")
        for reason, count in sorted(reasons.items(), key=lambda item: (-item[1], item[0])):
            print(f"    {count} × {reason[:160]}")
    if len(prose) == len(surveys):
        print(f"  candidates, all: {' '.join(every_node)}")
        print(ledger_fate(len(still_open), bool(prose)))
        return 0
    print(f"  file set: {len(per_file)} file(s) the material read; candidates per file:")
    for given in sorted(per_file):
        print(f"    {given}: {len(per_file[given])}")
    empty = sorted(g for g, ns in per_file.items() if not ns)
    if empty:
        print(f"  {len(empty)} file(s) no fact names; an adoption over this ledger hands them no "
              f"judge and leaves them unbound: {', '.join(empty)}")
    print(f"  candidates, all: {' '.join(every_node)}")
    print(ledger_fate(len(still_open), bool(prose)))
    return 0


def ledger_fate(still_open: int, any_prose: bool) -> str:
    """What the commit of the increment does with a sound ledger: «The ledger lives while its
    material is in use» (SPEC-001 R16). Kept while a line is open, or while an adoption still
    reads it — every material is survey or intent material; removed otherwise, because nothing
    reads it again."""
    if still_open:
        return (f"ledger: keep — {still_open} line(s) open; the commit takes the ledger, and a "
                f"later increment answers them")
    if not any_prose:
        return ("ledger: keep — an adoption reads it; the commit takes the ledger, and the "
                "adoption's commit removes it")
    return ("ledger: remove — no line open and no adoption reads it; the commit of this "
            "increment removes it, its message carrying this output")


def tracked_under(target: Path, home: Path) -> tuple[list[str] | None, str | None]:
    """Every file git tracks under the target, spelled from the toplevel as the trace spells a
    path, or nothing and why. Tracked and not merely present: an ignored or never-added file is
    no part of the tree a delivery or a reconciliation could bind."""
    offset = offset_of(target, home)
    try:
        listed = subprocess.run(["git", "-C", str(home), "ls-files", "--", offset],
                                capture_output=True, text=True)
    except OSError:
        return None, "git is not on this machine, and which files the tree tracks is git's to name"
    if listed.returncode != 0:
        said = listed.stderr.strip().splitlines()
        return None, said[-1] if said else f"git ls-files failed in {home}"
    return sorted(line for line in listed.stdout.splitlines() if line), None


def kept_out_problems(target: Path, home: Path, outside: list[str]) -> list[str]:
    """What is wrong with the paths an adoption keeps out of its judgment, read as a bound file
    is read — except that a path git tracks under the target and the working tree holds no file
    at is kept out as it stands. A submodule is the one such path a tree carries by design: git
    tracks it as one entry, and no judgment, binding or certification can ever name it — «a
    submodule holds no content of the repository, so outside is the one state an adoption can
    move it to» (SPEC-005 R5).
    Nothing an outside entry records is read back as bytes — the record keeps the path alone — so
    a path nothing is read from is never asked to be a file."""
    tracked, _ = tracked_under(target, home)
    offset = offset_of(target, home)
    held = set(tracked or [])

    def stored(given: str) -> str:
        spelled = PurePosixPath(given).as_posix().strip("/")
        return spelled if offset in (".", "") else f"{offset}/{spelled}"
    as_files = [given for given in outside
                if (target / given).is_file() or stored(given) not in held]
    _, problems = traced_files_of(target, home, as_files)
    return problems


def adopted_ground(home: Path) -> tuple[set[str], set[str], list[str]]:
    """What the adoptions in the corpus judged and what they kept out, spelled from the toplevel
    as the trace spells a path, and every record that could not be read. Only a record carrying
    `adopted` counts: any other reconciliation judged files the trace already bound, so a file it
    named and left unbound says nothing about whether the file holds a fact."""
    judged_files: set[str] = set()
    kept_out: set[str] = set()
    unreadable: list[str] = []
    directory = home / RECONCILE_DIR
    if not directory.is_dir():
        return judged_files, kept_out, unreadable
    roots = target_roots(home)
    for record in sorted(directory.glob("*.md")):
        front, why = reconciliation_or_reason(record)
        if front is None:
            if why is not None:
                unreadable.append(f"{record.name}: {why}")
            continue
        if front.get("adopted") is not True:
            continue
        where = roots.get(front.get("target")) if isinstance(front.get("target"), str) else None
        if where is None:
            unreadable.append(f"{record.name}: names target {front.get('target')!r}, which "
                              f"{project.PROJECT_FILE} does not declare")
            continue
        spelled = (lambda path: path) if where in (".", "") else (lambda path: f"{where}/{path}")
        judged_files |= {spelled(e["path"]) for e in front.get("files") or []
                         if isinstance(e, dict) and isinstance(e.get("path"), str)}
        kept_out |= {spelled(path) for path in front.get("outside") or [] if isinstance(path, str)}
    return judged_files, kept_out, unreadable


def untraced_of(target: Path, declared: dict | None) -> tuple[dict | None, str | None]:
    """The tracked files under the target in exactly one state each — «Every tracked file under
    a target is in exactly one state» (SPEC-005 R5): bound; judged by an adoption that bound
    none of its candidates to it; kept outside an adoption's judgment; a test the target declares
    that nothing judged, uncertified; or unsurveyed — and a file more than one of these describes
    is in the first of them, in that order. A binding
    names a file either as one it encodes or as the proof a certification pinned, and both are
    bound: the trace pins the proof's digest and reports its drift the way it does the files'."""
    home = home_of(target)
    tracked, why = tracked_under(target, home)
    if tracked is None:
        return None, why
    bindings = (declared or {}).get("bindings") or []
    encoded = {f["path"] for entry in bindings for f in entry.get("files") or []
               if isinstance(f, dict) and isinstance(f.get("path"), str)}
    proven = {p["path"] for entry in bindings for p in entry.get("proof") or []
              if isinstance(p, dict) and isinstance(p.get("path"), str)}
    bound = encoded | proven
    judged_files, kept_out, unreadable = adopted_ground(home)
    offset = offset_of(target, home)
    scopes = test_scopes_of(home, offset)
    split = {"offset": offset, "tracked": tracked, "unreadable": unreadable,
             "declares_tests": scopes is not None, "bound": [], "as_proof": [],
             "holds_nothing": [], "outside": [], "uncertified": [], "unsurveyed": []}
    for path in tracked:
        state = ("bound" if path in bound else "holds_nothing" if path in judged_files
                 else "outside" if path in kept_out
                 else "uncertified" if declared_test(scopes, from_target(path, offset) or "")
                 else "unsurveyed")
        split[state].append(path)
        if path in proven and path not in encoded:
            split["as_proof"].append(path)
    split["untraced"] = (split["holds_nothing"] + split["outside"] + split["uncertified"]
                         + split["unsurveyed"])
    return split, None


UNTRACED_STATES = (("holds_nothing", "judged by an adoption, which bound none of its candidates to it"),
                   ("outside", "kept outside an adoption's judgment"),
                   ("uncertified", "in the target's declared test scope, and no certification "
                                   "names it"),
                   ("unsurveyed", "no binding and no adoption names it"))


def untraced_states(split: dict) -> list[tuple[str, str]]:
    """The states a report prints for this target: `uncertified` only where the project
    declares the target's tests, since without the declaration no file can be in it."""
    return [(state, meaning) for state, meaning in UNTRACED_STATES
            if state != "uncertified" or split["declares_tests"]]


def area(target: Path, given: list[str]) -> int:
    """The tracked files an area holds, each spelled from the target source root, with the
    target's declared tests left out and named. An area is named by a person as paths or
    directories, and a directory holds the tests beside the source they test; the survey reads
    what the source does, and a test states what it should do, so the declaration — not the
    caller — is what takes them out. A test named as a file of the area is a stop rather than a
    silent drop: whoever named it meant it, and what they meant is a certification. A submodule
    git tracks under the area is left out too: it is one entry holding no source of this
    repository, and a survey handed it would be handed a directory to read as a file."""
    if not target.is_dir():
        print(f"cannot run: {target} is not a directory", file=sys.stderr)
        return CANNOT_RUN
    home = home_of(target)
    offset = offset_of(target, home)
    scopes = test_scopes_of(home, offset)
    held: list[str] = []
    problems: list[str] = []
    for name in given:
        spelled = PurePosixPath(name).as_posix().strip("/")
        anchored = spelled if offset in (".", "") else f"{offset}/{spelled}"
        try:
            listed = subprocess.run(["git", "-C", str(home), "ls-files", "--", anchored],
                                    capture_output=True, text=True)
        except OSError:
            print("cannot run: git is not on this machine, and which files an area holds is "
                  "git's to name", file=sys.stderr)
            return CANNOT_RUN
        if listed.returncode != 0:
            said = listed.stderr.strip().splitlines()
            print(f"cannot run: {said[-1] if said else 'git ls-files failed in ' + str(home)}",
                  file=sys.stderr)
            return CANNOT_RUN
        lines = [line for line in listed.stdout.splitlines() if line]
        submodules = [line for line in lines if (home / line).is_dir()]
        files = [from_target(line, offset) for line in lines if line not in submodules]
        files = [f for f in files if f]
        if not files and submodules:
            problems.append(f"{spelled} is a submodule git tracks as one entry under {target}; it "
                            f"holds no source of this repository to survey — keep it outside "
                            f"the adoption instead")
        elif not files:
            problems.append(f"{spelled} names no file git tracks under {target}; an area is "
                            f"spelled from the target source root")
        elif files == [spelled] and declared_test(scopes, spelled):
            problems.append(f"{spelled} is a declared test; a test is a certification's "
                            f"material and never a survey's — offer it as a certification's "
                            f"proof instead")
        held += files
    if problems:
        for problem in problems:
            print(f"cannot run: {problem}", file=sys.stderr)
        return CANNOT_RUN
    held = sorted(set(held))
    tests = [f for f in held if declared_test(scopes, f)]
    source = [f for f in held if f not in tests]
    print(f"{len(source)} file(s) in the area under {offset}"
          + (f", {len(tests)} left out as declared tests" if tests else "")
          + ("" if scopes is not None
             else " — the project declares no tests for this target, so none was left out"))
    for path in source:
        print(f"  {path}")
    if tests:
        print("\nleft out as declared tests:")
        for path in tests:
            print(f"  {path}")
    return 0


def untraced(target: Path, show_all: bool = False) -> int:
    """Every file git tracks under the target that no binding names, in the state it is in.

    Drift is keyed by change and `--rank` by what the trace holds, so neither can see code the
    trace never reached: a file no delivery wrote and no reconciliation judged is in no report,
    however much of the system it carries. This names it, and tells apart the ways a file can be
    unbound — an adoption judged it and bound none of its candidates to it, the person kept it out
    of an adoption's judgment, it is a test the project declares and no certification names, or
    nothing has looked at it at all — because only the last is ground an adoption has not
    covered. A test is never that ground: it is a certification's material, offered or not. «Adoption is complete when no file is unsurveyed and no
    node is unreached» (SPEC-005 R7); `--convergence` counts the second half. It refuses nothing:
    most files of a real system carry no domain fact and are never bound, so a count here is a
    fact about the tree and never a floor to reach. The unsurveyed directories are ranked, the
    tail held back as `--rank` holds it; `--all` lists every file of every state."""
    if not target.is_dir():
        print(f"cannot run: {target} is not a directory", file=sys.stderr)
        return CANNOT_RUN
    declared = load(target)
    if declared is not None:
        problems = problems_of(declared)
        if problems:
            for problem in problems:
                print(f"{trace_path(target)}: {problem}")
            return 1
    split, why = untraced_of(target, declared)
    if split is None:
        print(f"cannot run: {why}", file=sys.stderr)
        return CANNOT_RUN
    print(f"{len(split['tracked'])} tracked file(s) under {split['offset']}: "
          f"{len(split['bound'])} bound"
          + (f" ({len(split['as_proof'])} as a certification's proof)" if split["as_proof"] else "")
          + f", {len(split['untraced'])} no binding names"
          + ("" if declared is not None
             else f" — no trace file at {trace_path(target)}, so nothing has been bound yet"))
    for state, meaning in untraced_states(split):
        print(f"  {len(split[state])} {state.replace('_', '-')}: {meaning}")
    for problem in split["unreadable"]:
        print(f"  unread: {RECONCILE_DIR}/{problem} — the files it judged or kept out count as "
              f"unsurveyed here")
    if show_all:
        for state, _ in untraced_states(split):
            if split[state]:
                print(f"\n{state.replace('_', '-')}:")
                for path in split[state]:
                    print(f"  {path}")
        return 1 if split["unreadable"] else 0
    if split["unsurveyed"]:
        per_dir: dict[str, int] = {}
        for path in split["unsurveyed"]:
            parent = PurePosixPath(path).parent.as_posix()
            per_dir[parent] = per_dir.get(parent, 0) + 1
        rows = sorted(per_dir.items(), key=lambda row: (-row[1], row[0]))
        print("\ndirectories by unsurveyed files:")
        for name, count in rows[:RANK_HELD_BACK]:
            print(f"  {count:3d}  {name}")
        if len(rows) > RANK_HELD_BACK:
            print(f"  ({len(rows) - RANK_HELD_BACK} more directories; --all lists every file)")
        else:
            print("  (--all lists every file)")
    return 1 if split["unreadable"] else 0


def rank(target: Path, show_all: bool = False) -> int:
    """The trace's two accretion axes, as counts: files by how many bindings claim them, and
    nodes by how many of this target's files they are bound to. Facts and never verdicts — a
    count high on either axis is where an audit pays for itself, and which counts those are is a
    person's reading, not this script's.

    This is the question drift cannot ask. Every other report here is keyed by change: a binding
    over-broad from the day it was written never drifts, so nothing keyed by change ever
    re-examines it, and the only symptom it has is a count that keeps growing. Filtered to the
    named target the way `--owed` filters, because that is the scope an audit's file set is
    named in. The listing holds back the tail the way `--check` holds back a suppressed class:
    the top of a ranking is what a reader acts on, and `--all` lists every row."""
    if not target.is_dir():
        print(f"cannot run: {target} is not a directory", file=sys.stderr)
        return CANNOT_RUN
    declared = load(target)
    if declared is None:
        print(f"no trace file: {trace_path(target)} does not exist; nothing has been bound in "
              f"this target, so there is nothing to rank")
        return 0
    problems = problems_of(declared)
    if problems:
        for problem in problems:
            print(f"{trace_path(target)}: {problem}")
        return 1

    home = home_of(target)
    offset = Path(os.path.relpath(target.resolve(), home.resolve())).as_posix()
    per_file: dict[str, int] = {}
    per_node: dict[str, int] = {}
    for entry in declared.get("bindings") or []:
        held = [f["path"] for f in entry.get("files") or []
                if isinstance(f, dict) and isinstance(f.get("path"), str)
                and under(f["path"], [offset])]
        if held:
            per_node[entry["node"]] = len(held)
        for path in held:
            per_file[path] = per_file.get(path, 0) + 1

    pairs = sum(per_file.values())
    print(f"{pairs} binding pair(s) over {len(per_file)} file(s) and {len(per_node)} node(s) "
          f"under {offset}")
    for title, counted in (("files by bindings held", per_file),
                           ("nodes by files bound", per_node)):
        rows = sorted(counted.items(), key=lambda row: (-row[1], row[0]))
        shown = rows if show_all else rows[:RANK_HELD_BACK]
        print(f"\n{title}:")
        for name, count in shown:
            print(f"  {count:3d}  {name}")
        if len(rows) > len(shown):
            print(f"  ({len(rows) - len(shown)} more; --all lists every one)")

    # The third axis is the one a reconciliation's cost turns on. A judge is spawned per file and
    # reads every binding on it, so a file pays that judge in full for the one binding a reading
    # still decides — however many of its siblings a registry step already settles. Counted here
    # by what a reading decides, with the step-decided remainder beside it, so a reader sees which
    # files a tool already answers for and which still need a judge at all.
    by_reading = reading_counts(declared, home, offset)
    rows = sorted(by_reading.items(), key=lambda row: (-row[1][0], row[0]))
    shown = rows if show_all else rows[:RANK_HELD_BACK]
    print(f"\nfiles by bindings a reading decides (a judge reads the whole file for the first of "
          f"them):")
    for name, (reading, step, test) in shown:
        parts = ([f"{step} decided by a registry step"] if step else []) \
            + ([f"{test} by a certified test"] if test else [])
        beside = f"  ({', '.join(parts)})" if parts else ""
        print(f"  {reading:3d}  {name}{beside}")
    if len(rows) > len(shown):
        print(f"  ({len(rows) - len(shown)} more; --all lists every one)")
    return 0


def reading_counts(declared: dict, home: Path, offset: str) -> dict[str, tuple[int, int, int]]:
    """Each file's bindings under the offset, counted by what decides them: a reading, a registry
    step, a certified test — in that order. The first count is what a reconciliation's cost turns
    on, and `--rank` and `--owed` both print it so a reader prices a file the same way in each."""
    decided = decided_constraints(home, offset)
    by_test = test_decided(declared, home, offset)
    by_reading: dict[str, tuple[int, int, int]] = {}
    for entry in declared.get("bindings") or []:
        for held in entry.get("files") or []:
            path = held.get("path") if isinstance(held, dict) else None
            if not isinstance(path, str) or not under(path, [offset]):
                continue
            reading, step, test = by_reading.get(path, (0, 0, 0))
            if entry["node"] in by_test:
                by_reading[path] = (reading, step, test + 1)
            elif entry["node"] in decided:
                by_reading[path] = (reading, step + 1, test)
            else:
                by_reading[path] = (reading + 1, step, test)
    return by_reading


def return_name(given: str) -> str:
    """The filename one subagent's return is saved under, computed from the path it judged.
    Flat on purpose: the returns directory is read as a set keyed by file, and a nested copy of
    the source tree would make a stray return — one no staged file explains — hard to even see."""
    return given.replace("/", "__") + ".yaml"


def certify_return_name(node_id: str) -> str:
    """The filename a certification's return is saved under: the node's identity flattened like a
    file's, behind the prefix that keeps it apart from any staged file's return."""
    return CERTIFY_PREFIX + node_id.replace("/", "__") + ".yaml"


def expected_returns(manifest: dict) -> dict[str, str]:
    """Every return filename a staging waits for, each mapped to the subagent the manifest's
    waves name it by — the staged file's path, or `certify__<node>` for a certification. The one
    definition the save and the fold both read, so what one reports pending is what the other
    refuses to fold without."""
    prefix = RELEASE_PREFIX if manifest.get("release") else ""
    expected = {prefix + return_name(given): given for given in manifest["files"]}
    for entry in manifest.get("certify") or []:
        expected[certify_return_name(entry["node"])] = f"{CERTIFY_PREFIX}{entry['node']}"
    return expected


def wave_of(manifest: dict) -> dict[str, int]:
    """Which wave each subagent belongs to, by the name the manifest's waves spell."""
    return {name: number for number, wave in enumerate(manifest.get("waves") or [], start=1)
            for name in wave}


def pending_receipt(manifest: dict, returns_dir: Path, subagent: str) -> str:
    """What a staging still waits for, read from the returns on disk and never from a count kept
    anywhere else — the harness delivers several notifications in one turn, and some inside the
    turn that spawned the wave, so a tally kept by the session undercounts what has arrived. Where
    the manifest cuts waves, the line is the wave's this subagent belongs to; where it cuts none,
    it is the staging's. Saved is the whole claim: a return on disk the fold will refuse is saved,
    and the fold is where it is refused."""
    expected = expected_returns(manifest)
    present = {p.name for p in returns_dir.iterdir()} if returns_dir.is_dir() else set()
    waves = wave_of(manifest)
    if subagent in waves:
        number = waves[subagent]
        members = [name for name, key in expected.items() if waves.get(key) == number]
        label = f"wave {number}"
    else:
        members = list(expected)
        label = "staging"
    pending = [expected[name] for name in sorted(members) if name not in present]
    saved = len(members) - len(pending)
    if pending:
        return f"{label}: {saved} of {len(members)} saved, {len(pending)} pending: {', '.join(pending)}"
    return f"{label}: {saved} of {len(members)} saved, 0 pending"


def open_owed(home: Path, corpus: tuple | None = None) -> set[tuple[str, str]]:
    """Every node/file pair the reconciliation corpus holds an open finding against — found by
    some record and cleared by none. A pair answered both ways is not here: a clearance in the
    corpus closes a finding, which is the same reading `--owed` already reports by. A caller
    that already walked the corpus hands it over as `corpus`, and it is not walked again."""
    found, cleared, _ = corpus if corpus is not None else judged(home)
    return {pair for pair in found if pair not in cleared}


def certifications_of(path: Path) -> tuple[list[dict], list[str]]:
    """The certifications a caller asks a staging for, read from their file: a YAML list, each
    entry a `node`, its `proof` — one or more test paths spelled from the target source root — and
    the registry `step` that runs them. Shape alone is decided here; whether each names a node the
    set encodes, a test that exists and a step the registry declares is the staging's, which has
    the trace, the tree and the registry in hand."""
    if not path.is_file():
        return [], [f"{path} does not exist"]
    try:
        loaded = spec.load_yaml(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as broken:
        return [], [f"{path} does not parse: {broken}"]
    if isinstance(loaded, dict) and isinstance(loaded.get("certify"), list):
        loaded = loaded["certify"]
    if not isinstance(loaded, list) or not loaded:
        return [], [f"{path} holds no list of certifications; each entry is a node, its proof "
                    f"and the step that runs it"]
    problems, entries = [], []
    for index, entry in enumerate(loaded):
        if not isinstance(entry, dict):
            problems.append(f"{path}: entry {index} is not a mapping")
            continue
        node_id, proof, step = entry.get("node"), entry.get("proof"), entry.get("step")
        if isinstance(proof, str):
            proof = [proof]
        if not isinstance(node_id, str) or not isinstance(step, str) \
                or not isinstance(proof, list) or not proof \
                or not all(isinstance(p, str) for p in proof):
            problems.append(f"{path}: entry {index} needs `node`, `step` and a non-empty `proof` "
                            f"list of paths")
            continue
        entries.append({"node": node_id, "proof": list(dict.fromkeys(proof)), "step": step})
    named = [entry["node"] for entry in entries]
    problems += [f"{path}: {node_id} is certified {named.count(node_id)} times; one certification "
                 f"per node" for node_id in sorted(set(named)) if named.count(node_id) > 1]
    return entries, problems


REWRITE_FIELDS = ("pattern", "replacement", "steps")


def rewrite_of(path: Path) -> tuple[dict | None, list[str]]:
    """The rewrite a caller declares, read from its file: a `pattern` and a `replacement` as
    Python's `re.sub` reads them, and the registry `steps` whose run answers for the rewritten
    tree. Shape alone is decided here; whether each step is one the registry declares is the
    staging's, which has the registry in hand.

    The framework knows no language, and nothing here learns one. What the pattern rewrites and
    why that changes no behavior is the declaration's claim, the way a premise's `summary` is;
    what the staging adds is the evidence — the pinned text rewritten is the current text, byte
    for byte — and the run adds that the rewritten tree still builds and passes."""
    if not path.is_file():
        return None, [f"{path} does not exist"]
    try:
        loaded = spec.load_yaml(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as broken:
        return None, [f"{path} does not parse: {broken}"]
    if not isinstance(loaded, dict):
        return None, [f"{path} holds no mapping; a rewrite is a `pattern`, a `replacement` and "
                      f"the `steps` whose run answers for the rewritten tree"]
    problems = [f"{path}: `{key}` is no field of a rewrite, which is "
                f"{', '.join(f'`{field}`' for field in REWRITE_FIELDS)} and nothing else"
                for key in sorted(map(str, loaded)) if key not in REWRITE_FIELDS]
    pattern, replacement, steps = (loaded.get(field) for field in REWRITE_FIELDS)
    if isinstance(steps, str):
        steps = [steps]
    if not isinstance(pattern, str) or not pattern:
        problems.append(f"{path}: `pattern` is a non-empty string, as Python's `re` reads it")
    if not isinstance(replacement, str):
        problems.append(f"{path}: `replacement` is a string, as `re.sub` reads it — empty is one")
    if not isinstance(steps, list) or not steps \
            or not all(isinstance(step, str) and step for step in steps):
        problems.append(f"{path}: `steps` names one or more registry steps; a rewrite no run "
                        f"answers for is a claim with no evidence that the tree still builds")
    if problems:
        return None, problems
    try:
        compiled = re.compile(pattern)
        compiled.sub(replacement, "")
    except re.error as broken:
        return None, [f"{path}: the rewrite does not compile: {broken}"]
    return {"pattern": pattern, "replacement": replacement,
            "steps": list(dict.fromkeys(steps)), "compiled": compiled}, []


def pinned_text(home: Path, stored: str, digest: str) -> tuple[str | None, bytes | None]:
    """The commit whose tree holds `stored` at the bytes `digest` pins, and those bytes — or
    nothing, where the history reachable from HEAD holds no such text.

    The trace pins a digest and never a text, so the text a binding was stamped over is recovered
    from git: the commits that touched the path, newest first, until one holds bytes whose digest
    is the pin. A text bound and never committed, or committed under another path, is not found,
    and a pair whose pinned text nobody can open is a pair nobody can show was rewritten."""
    listed = subprocess.run(["git", "-C", str(home), "log", "--format=%H", "--", f"./{stored}"],
                            capture_output=True, text=True)
    if listed.returncode != 0:
        return None, None
    for commit in listed.stdout.split():
        shown = subprocess.run(["git", "-C", str(home), "show", f"{commit}:./{stored}"],
                               capture_output=True)
        if shown.returncode == 0 and \
                "sha256:" + hashlib.sha256(shown.stdout).hexdigest() == digest:
            return commit, shown.stdout
    return None, None


def rewrites_to(rewrite: dict, old: bytes, new: bytes) -> bool:
    """Whether the declared rewrite applied to `old` is `new`, byte for byte. Text that is not
    UTF-8 is never rewritten: a pattern over characters says nothing about bytes it cannot read."""
    try:
        old_text, new_text = old.decode("utf-8"), new.decode("utf-8")
    except UnicodeDecodeError:
        return False
    return rewrite["compiled"].sub(rewrite["replacement"], old_text) == new_text


def reproduced(rewrite: dict, home: Path, stored: str, digest: str,
               cache: dict[tuple[str, str], tuple[str | None, str | None]]
               ) -> tuple[str | None, str | None]:
    """The commit holding the text `digest` pins at `stored`, where the declared rewrite of that
    text is the file as it stands — or, where it is not, why. Cached per pinned text, because
    every node bound to a file was stamped over the same bytes as often as not."""
    key = (stored, digest)
    if key not in cache:
        source = home / stored
        commit, old = pinned_text(home, stored, digest)
        if commit is None or old is None:
            cache[key] = (None, "git holds no text of it at the digest the binding pinned")
        elif not source.is_file():
            cache[key] = (None, "the tree no longer holds it")
        elif not rewrites_to(rewrite, old, source.read_bytes()):
            cache[key] = (None, "the rewrite of its pinned text is not its text as it stands")
        else:
            cache[key] = (commit, None)
    return cache[key]


def demonstrated_certifications(records: list[Path], home: Path,
                                offset: str) -> tuple[list[dict], list[str]]:
    """One certification per node the named proof records' tests claim to demonstrate: its proof
    the file of every test carrying that claim, its step the registry's `role: suite` command.

    Read defensively: `deliver.py` is what holds a proof record to its contract, and a record
    that does not parse or carries no `tests` composes nothing and says so. The step is the
    registry's to name and never this script's to guess — a registry declaring no suite step, or
    a project declaring no registry for this target, refuses the composition whole, since a
    certification names the step that runs its proof and one with none can never be answered."""
    entries: dict[str, set[str]] = {}
    problems: list[str] = []
    for record in records:
        front, _, unreadable = spec.parse_node(record)
        if front is None or not isinstance(front, dict):
            problems.append(f"{record}: {unreadable or 'carries no frontmatter this can read'}")
            continue
        tests = front.get("tests")
        if not isinstance(tests, list):
            continue
        for test in tests:
            if not isinstance(test, dict):
                continue
            node_id, path = test.get("demonstrates"), test.get("file")
            if isinstance(node_id, str) and isinstance(path, str):
                entries.setdefault(node_id, set()).add(path)
    if not entries:
        return [], problems
    registry = registry_of(home, offset)
    suite = [c["step"] for c in (registry or {}).get("commands") or []
             if isinstance(c, dict) and c.get("role") == "suite" and isinstance(c.get("step"), str)]
    if len(suite) != 1:
        problems.append(
            f"the proofs claim {len(entries)} node(s) demonstrated and "
            + ("the project declares no registry for this target" if registry is None else
               f"the registry declares {len(suite)} step(s) carrying `role: suite`")
            + "; a certification names the step that runs its proof, and the suite step is the "
              "registry's to declare, once")
        return [], problems
    composed = [{"node": node_id, "proof": sorted(paths), "step": suite[0]}
                for node_id, paths in sorted(entries.items())]
    return composed, problems


def stage(target: Path, spec_root: Path, slug: str, workspace: Path,
          files: list[str], audit: bool = False, review: bool = False,
          also: list[str] | None = None, certify: Path | None = None,
          demonstrated: list[Path] | None = None, adopt: bool = False,
          outside: list[str] | None = None, ledger_path: Path | None = None,
          concurrency: int = CONCURRENCY, rewrite: Path | None = None,
          named: list[str] | None = None) -> int:
    """Prepare a reconciliation's workspace: the node set per file, one node pack per file, the
    batch's candidate index, and every pair whose re-judgment would buy a second reading of text
    that did not move. Everything here is computed from the trace, the specification and the
    corpus — nothing is chosen, so nothing here is a judgment.

    The subagents are also cut into waves of at most `concurrency`, in the manifest and in the
    receipt: a judge per file and an auditor per certification, in the order staged. A session
    dispatches one wave whole, saves every return, then the next. A wave is the harness's ceiling
    made a list, so that "no larger than the harness runs at once" is read rather than guessed
    at, and a launch the harness refused is a wave cut too wide rather than a judge to try again.

    A review stages the files a delivery just wrote, and two things differ from a reconciliation
    over a hand edit. The omission narrows to what a judgment read: a delivery's own bind stamped
    its nodes over these exact bytes without anyone reading them against the node, so current
    digests alone would hand the review's judge every binding except the ones the review exists to
    re-read. A pair
    is omitted only where its file entry carries `judged` — a reconciliation's judgment cleared it
    at these bytes — its node's text is unchanged, no finding stands against it in the corpus, and
    its node is not one of the delivery's own under `also`. And the candidate tier stays, unlike an
    audit's, because here a misattribution reported as a gap is a false finding against a collateral
    node — a binding the delivery never claimed and its record never justified — and a false finding
    blocks that node's rebind. The nodes given as `also` are the plan's, and they reach no pack:
    «A review hands each file's judge the nodes the trace binds to that file and no others. The
    plan's nodes are candidates: the candidate index names every one of them, and a judge opens one
    where a fact in its file points to it.» (SPEC-005 R14) A plan node in every pack is paid on
    every file and answered `nowhere` on almost all of them; a fact the delivery wrote against a
    plan node its record did not bind is reached from the index by the judge that meets it. They
    are never bound from here — a binding the review wrote would be a
    claim no implementation record made. A file the trace binds nothing to is still handed a judge,
    over no node of its own, where it would otherwise be reported and skipped: it is part of the
    change, and its judge still raises what it states that no node holds.

    The workspace is a reading copy and never a home. The packs restate node text so a judge
    reads its whole set in one act instead of one call per node, and they are trustworthy for
    exactly as long as nothing moves — which is the reconciliation's own precondition, since the
    named files must be committed and the bind stamps what is on disk. Each pack entry names its
    source path and the digest staging read, so a doubted line has one authority to open.

    The returns directory is the one thing staged outside the workspace, because it outlives it:
    the returns are the evidence the record is folded from, and a record whose raw answers
    survive nowhere is a judgment nobody can reopen. It is created empty beside the record's own
    reserved path, and a slug either of them already holds is the same stop a taken record slug
    has always been.

    An adoption stages source no delivery wrote. The nodes given as `also` are the candidates an
    analysis wrote from that source, and every file's judge reads them all; unlike a review's,
    they are bound from the fold — each to the files whose judgment holds its fact — because
    «A binding of adopted source rests on a reconciliation record whose judgment cleared the
    pair» (SPEC-005 R3). No trace is needed to begin: the first adoption of a target is the one
    that writes it. A candidate is never omitted and never answered by a run here, since its
    reading is what decides whether it is bound at all. `outside` names tracked files the person
    keeps out of the judgment; they are reserved in the manifest and judged by no one.

    With a ledger, the candidates are per file: each file's judge is handed the nodes the ledger
    landed that file's own facts in, and the file set is the material's areas where the caller
    named none. A file no fact names is not judged — its judge would answer for no node — and
    stays unbound. The candidate index lists every ledger node with the files it is read on, so a
    judge can still attribute a fact to a node another file's pack carries. Nodes given as
    `--node` beside a ledger are read on every file, as without one.

    With a declared rewrite, a drifted pair the rewrite reproduces is handed no judge: «A pair
    whose file changed by a rewrite the reconciliation declares is carried to the file as it
    stands without a judgment, where the declared rewrite applied to the text the binding pinned
    reproduces the current text exactly and every step the declaration names passed over that
    tree» (SPEC-005 R11). The guards come first and each sends the pair to a judge: a node whose
    text moved was never read against the sentence that replaced it, a pair an open finding
    stands against would carry the very text the finding was read in, and a node being certified
    rides a fresh reading. A certified test of a carried node whose text moved is carried with it
    where the same rewrite reproduces it — and where any one of the node's moved tests is not
    reproduced, none is, and the certification stays as it stood."""
    also = list(dict.fromkeys(also or []))
    named = list(dict.fromkeys(named or []))
    outside = list(dict.fromkeys(outside or []))
    per_file_ledger: dict[str, set[str]] = {}
    if ledger_path is not None:
        ledger_front, surveys, ledger_problems = read_ledger(ledger_path)
        if ledger_front is None:
            for problem in ledger_problems:
                print(f"cannot run: {ledger_path}: {problem}", file=sys.stderr)
            return CANNOT_RUN
        prose = sorted(r for r, held in ledger_front["_surveys"].items() if held.get("prose"))
        still_open = sorted({e["at"] for e in ledger_front["entries"] if "open" in e})
        if prose or still_open:
            print(f"cannot run: {ledger_path}: «An adoption reads a ledger only where all its "
                  f"material is survey or intent material and no line of it is left open» "
                  f"(SPEC-005 R8)"
                  + (f"; not survey or intent material: {', '.join(prose)}" if prose else "")
                  + (f"; open: {', '.join(still_open)}" if still_open else ""), file=sys.stderr)
            return CANNOT_RUN
        per_file_ledger = ledger_candidates(ledger_front, surveys)
        if not files:
            files = sorted(per_file_ledger)
        strangers = [given for given in files if given not in per_file_ledger]
        if strangers:
            print(f"cannot run: {', '.join(strangers)} is not a file the ledger's material read; "
                  f"an adoption over a ledger judges the material's areas, and a file outside "
                  f"them is surveyed first", file=sys.stderr)
            return CANNOT_RUN
    ledger_nodes = sorted({n for ns in per_file_ledger.values() for n in ns})
    adopted_all = set(also) | set(ledger_nodes)
    if not target.is_dir():
        print(f"cannot run: {target} is not a directory", file=sys.stderr)
        return CANNOT_RUN
    if not spec_root.is_dir():
        print(f"cannot run: {spec_root} is not a directory", file=sys.stderr)
        return CANNOT_RUN
    declared = load(target)
    if declared is None and not adopt:
        print(f"no trace file: {trace_path(target)} does not exist; nothing has been bound in "
              f"this target, so there is no binding to reconcile — what the caller wants is a "
              f"delivery, or, for source no delivery wrote, an adoption (--adopt)",
              file=sys.stderr)
        return CANNOT_RUN
    if declared is not None:
        problems = problems_of(declared)
        if problems:
            for problem in problems:
                print(f"{trace_path(target)}: {problem}")
            return 1
    else:
        declared = {"bindings": []}
    if adopt and not adopted_all:
        print("cannot run: --adopt reads the candidates an analysis wrote from this source, and "
              "none was named; pass a ledger with --ledger, or each with --node", file=sys.stderr)
        return CANNOT_RUN
    nodes, status = sound_specification(spec_root)
    if nodes is None:
        return status
    unknown = [node_id for node_id in sorted(adopted_all | set(named)) if node_id not in nodes]
    if unknown:
        print(f"cannot run: {spec_root} holds no node {', '.join(unknown)}; a --node is read on "
              f"every file as the specification states it, and one the specification does not "
              f"hold is nothing to read", file=sys.stderr)
        return CANNOT_RUN
    descriptors = [node_id for node_id in sorted(adopted_all) if is_descriptor(node_id)]
    if descriptors:
        print(f"cannot run: --node {', '.join(descriptors)} {DESCRIPTOR_REFUSAL}; name the "
              f"context's elements, rules, scenarios, contracts or constraints instead",
              file=sys.stderr)
        return CANNOT_RUN

    home = home_of(target)
    record_path = home / RECONCILE_DIR / f"{slug}.md"
    returns_dir = home / RECONCILE_DIR / f"{slug}.returns"
    for taken in (record_path, returns_dir):
        if taken.exists():
            print(f"cannot run: {taken} already exists; a slug is one reconciliation's name, and "
                  f"what stands there is the justification for bindings still in the trace",
                  file=sys.stderr)
            return CANNOT_RUN

    traced, path_problems = traced_files_of(target, home, files)
    by_name: dict[str, list[str]] = {}
    for given in dict.fromkeys(files):
        by_name.setdefault(return_name(given), []).append(given)
    path_problems += [f"{' and '.join(same)} share the pack and return name {name}; one would "
                      f"overwrite the other and be bound on a reading of the other file — judge "
                      f"them in separate rounds"
                      for name, same in sorted(by_name.items()) if len(same) > 1]
    if adopt:
        scopes = test_scopes_of(home, offset_of(target, home))
        path_problems += [f"{given} is a declared test; a test is a certification's material and "
                          f"never adopted source — leave it out of the file set and offer it with "
                          f"--certify as {{node: <the node it proves>, proof: [{given}], step: "
                          f"<the registry step that runs it>}}"
                          for given in files if declared_test(scopes, given)]
    if outside:
        path_problems += [f"--outside {problem}"
                          for problem in kept_out_problems(target, home, outside)]
        path_problems += [f"--outside {given} is also in the file set; a file is judged or kept "
                          f"out of the judgment, never both" for given in outside if given in files]
    for problem in path_problems:
        print(f"cannot run: {problem}", file=sys.stderr)
    if path_problems:
        return CANNOT_RUN
    current = {entry["path"]: entry["digest"] for entry in traced}

    offset = Path(os.path.relpath(target.resolve(), home.resolve())).as_posix()
    stored_of = {given: (given if offset == "." else f"{offset}/{given}") for given in files}

    index: dict[str, list[tuple[str, str]]] = {}
    pair_node_digest: dict[tuple[str, str], str | None] = {}
    judged_pairs: set[tuple[str, str]] = set()
    for entry in declared.get("bindings") or []:
        for held in entry.get("files") or []:
            if isinstance(held, dict) and isinstance(held.get("path"), str):
                index.setdefault(held["path"], []).append((entry["node"], held["digest"]))
                pair_node_digest[(entry["node"], held["path"])] = stamped_against(entry, held)
                if held.get(JUDGED) is True:
                    judged_pairs.add((entry["node"], held["path"]))

    # A certification asks the staging to hand a node and its offered tests to the auditor. It is
    # refused before anything is written where the ask cannot be judged: a node no named file
    # encodes has no reading here to ride, a proof that is not there is a test nobody can open,
    # and a step the registry does not declare is one no run will ever answer for.
    certify_entries: list[dict] = []
    certify_problems: list[str] = []
    if certify is not None:
        certify_entries, certify_problems = certifications_of(certify)
    if demonstrated:
        composed, composed_problems = demonstrated_certifications(demonstrated, home, offset)
        certify_problems += composed_problems
        twice = sorted({e["node"] for e in composed} & {e["node"] for e in certify_entries})
        certify_problems += [f"{node_id} is certified by --certify and claimed by a proof under "
                             f"--demonstrated; one certification per node, and a claim a proof "
                             f"carries needs no second statement" for node_id in twice]
        certify_entries += [e for e in composed if e["node"] not in twice]
    if certify_entries or certify_problems:
        registry = registry_of(home, offset) or {}
        steps = {c["step"] for c in registry.get("commands") or []
                 if isinstance(c, dict) and isinstance(c.get("step"), str)}
        for entry in certify_entries:
            node_id = entry["node"]
            if node_id not in nodes:
                certify_problems.append(f"{spec_root} holds no node {node_id}; a certification "
                                        f"is of a node the specification holds")
                continue
            bound_here = [given for given in files
                          if any(n == node_id for n, _ in index.get(stored_of[given]) or [])]
            if not bound_here and not (adopt and node_id in adopted_all):
                prefix = "" if offset == "." else f"{offset}/"
                holding = sorted(path.removeprefix(prefix) for path, rows in index.items()
                                 if any(n == node_id for n, _ in rows)
                                 and path.startswith(prefix))
                where = (f"; the trace binds it to {', '.join(holding)}" if holding
                         else "; the trace binds it to no file of this target")
                certify_problems.append(
                    f"{node_id} is bound to none of the named files"
                    + (" and is no candidate of this adoption; a certification rides the reading "
                       "that decides the node, so name it with --node or name a file the trace "
                       "binds it to" if adopt else
                       "; a certification rides the reading of a file that encodes the node, so "
                       "name one the trace binds it to")
                    + where)
            proof, absent = traced_files_of(target, home, entry["proof"])
            certify_problems += [f"{node_id}: proof {problem}" for problem in absent]
            if entry["step"] not in steps:
                certify_problems.append(
                    f"{node_id}: the registry declares no step `{entry['step']}`"
                    + (f"; it declares {', '.join(sorted(steps))}" if steps else
                       "; the project declares no registry for this target, and a step that "
                       "runs the proof has to be one the registry names"))
            entry["proof_resolved"] = [str((target / p).resolve()) for p in entry["proof"]]
            # What the auditor is about to read, pinned now: a refusal carries these digests so
            # a later staging can tell an unchanged pair from one that moved.
            entry["proof_digests"] = [{"file": given, "digest": read["digest"]}
                                      for given, read in zip(entry["proof"], proof)]
        for problem in certify_problems:
            print(f"cannot run: {problem}", file=sys.stderr)
        if certify_problems:
            return CANNOT_RUN
    certify_nodes = {entry["node"] for entry in certify_entries}

    # A declared rewrite is refused before anything is written where no run could answer it: a
    # step the registry does not declare is one no run will ever pass.
    declared_rewrite: dict | None = None
    if rewrite is not None:
        declared_rewrite, rewrite_problems = rewrite_of(rewrite)
        if declared_rewrite is not None:
            registry = registry_of(home, offset) or {}
            steps = {c["step"] for c in registry.get("commands") or []
                     if isinstance(c, dict) and isinstance(c.get("step"), str)}
            rewrite_problems += [
                f"{rewrite}: the registry declares no step `{step}`"
                + (f"; it declares {', '.join(sorted(steps))}" if steps else
                   "; the project declares no registry for this target, and the run that answers "
                   "a rewrite is of steps the registry names")
                for step in declared_rewrite["steps"] if step not in steps]
        for problem in rewrite_problems:
            print(f"cannot run: {problem}", file=sys.stderr)
        if rewrite_problems:
            return CANNOT_RUN
    reproductions: dict[tuple[str, str], tuple[str | None, str | None]] = {}

    # What a run decides is not handed to a judge. A constraint some registry step decides and a
    # node a certified test decides are both answered by running that step over the tree, and a
    # reading of either re-decides mechanically what a run settles exactly — at a model's recall,
    # and at the price of the whole file's subagent. Two guards hold the tier honest, and both
    # send the pair back to a judge rather than widening it: the certification must still be live,
    # which `test_decided` recomputes from the proof's own digests, and the node's text must not
    # have moved since the bind — a step or a test decided the fact as the node then stated it,
    # and neither was asked about the sentence that replaced it.
    decided = {} if (audit or review) else decided_constraints(home, offset)
    by_test = {} if (audit or review) else test_decided(declared, home, offset)
    def decides(node_id: str, stored: str) -> tuple[str, list[str]] | None:
        if pair_node_digest.get((node_id, stored)) != nodes[node_id]["digest"]:
            return None
        if node_id in by_test:
            return DECIDED_BY_TEST, [by_test[node_id]]
        if node_id in decided:
            return "step", list(decided[node_id])
        return None

    # One walk over the corpus, read for two questions. The omission guard borrows a judgment
    # only where no record holds an open finding against the pair, and a record it cannot read
    # is one it cannot answer that question over — so an unreadable record is a refusal here,
    # before anything is written, naming the record.
    corpus = judged(home)
    _found, _cleared, unreadable = corpus
    if unreadable:
        for problem in unreadable:
            print(f"cannot run: {RECONCILE_DIR}/{problem}", file=sys.stderr)
        print(f"cannot run: {len(unreadable)} record(s) under {home / RECONCILE_DIR} cannot be "
              f"read, and the omission guard borrows no judgment over a corpus it could not "
              f"finish reading; repair or remove each, then stage again", file=sys.stderr)
        return CANNOT_RUN
    owed_pairs = open_owed(home, corpus)
    # A pair the corpus answers both ways is not owed — a clearance closes a finding, which is the
    # same reading `--owed` reports by — but the omission's reason may not say no record holds a
    # finding against it, because one does. `--owed` states plainly that which judgment is current
    # cannot be settled mechanically, and a reason that claimed otherwise would put that sentence
    # and this one in a committed record together.
    both_ways = {pair for pair in _found if pair in _cleared}
    judged_files: dict[str, list[str]] = {}
    all_current: list[str] = []
    unbound: list[str] = []
    omitted: list[dict] = []
    orphaned: list[dict] = []
    mechanical: list[dict] = []
    answered_by_run: list[str] = []
    rewritten: list[dict] = []
    answered_by_rewrite: list[str] = []
    not_reproduced: dict[str, list[str]] = {}
    for given in files:
        stored = stored_of[given]
        rows = sorted(index.get(stored) or [])
        assigned = []
        held_current = False
        held_mechanical = False
        held_rewritten = False
        for node_id, pinned in rows:
            if node_id not in nodes:
                orphaned.append({"node": node_id, "file": given})
                continue
            # An omission borrows an earlier judgment, and a pair has two sides: the file's bytes
            # and the node's. Comparing only the file's let a node whose text moved be omitted as
            # "current" — the pair the drift report was calling `moved` at the same moment — so a
            # reconciliation over it staged no judge, folded a record saying the binding was
            # current, and bound nothing, forever. Both digests, or the pair is owed a reading.
            #
            # An audit is the deliberate re-judgment of exactly the pairs this omission
            # skips: a binding that never drifts is a claim nothing else ever re-examines.
            # A review re-reads what a delivery just stamped, which is the same set; the one
            # pair it may skip is the one a judgment already read, and the branch below is it.
            # A node being certified is read whatever its digest says: the certification rides
            # a fresh reading of the node against the file, and an omission would leave it none.
            if not (audit or review) and pinned == current[stored] \
                    and pair_node_digest.get((node_id, stored)) == nodes[node_id]["digest"] \
                    and (node_id, stored) not in owed_pairs and node_id not in certify_nodes \
                    and node_id not in adopted_all:
                omitted.append({"node": node_id, "file": given,
                                "reason": "the binding computes at the file's content and at the "
                                          "node's text as both stand, and no finding stands open "
                                          "against the pair"
                                          + (" — the corpus answers it both ways, and a clearance "
                                             "closes a finding here as it does in `--owed`"
                                             if (node_id, stored) in both_ways else "")})
                held_current = True
                continue
            # A review omits only what a judgment already read at these bytes. A delivery's bind
            # stamps what it wrote, not what anyone read against the node, so a pair a delivery
            # or a hand stamped goes to the judge; and a pair of one of the delivery's own nodes,
            # named by `--node`, is read on every file it is bound to whatever the trace says
            # about it. A pair the
            # corpus answers both ways is read too: `judged` records the clearance, and a finding
            # standing beside it is a judgment the clearance does not settle.
            if review and not audit and pinned == current[stored] \
                    and pair_node_digest.get((node_id, stored)) == nodes[node_id]["digest"] \
                    and (node_id, stored) in judged_pairs \
                    and (node_id, stored) not in owed_pairs \
                    and (node_id, stored) not in both_ways \
                    and node_id not in certify_nodes and node_id not in adopted_all:
                omitted.append({"node": node_id, "file": given, "reason": CLEARED_BY_JUDGMENT})
                held_current = True
                continue
            # A drifted pair the declared rewrite reproduces from its pinned text is answered by
            # the reproduction and the run, never by a judge — after the guards, each of which
            # sends the pair to a judge and says why. Before the mechanical tier, because the run
            # that answers a rewrite is owed whatever else decides the node.
            if declared_rewrite is not None and pinned != current[stored]:
                if pair_node_digest.get((node_id, stored)) != nodes[node_id]["digest"]:
                    why = ("its node's text moved since the bind, and a rewrite of the file says "
                           "nothing about the sentence that replaced it")
                elif (node_id, stored) in owed_pairs:
                    why = ("an open finding stands against the pair, and the rewritten text is "
                           "the text it was found in")
                elif node_id in certify_nodes:
                    why = "its node is being certified, which rides a fresh reading"
                else:
                    commit, why = reproduced(declared_rewrite, home, stored, pinned, reproductions)
                    if commit is not None:
                        rewritten.append({"node": node_id, "file": given, "pinned_at": commit})
                        held_rewritten = True
                        continue
                not_reproduced.setdefault(given, []).append(f"{node_id}: {why}")
            # After the omission guard and never before it: a pair nothing has to re-decide needs
            # no run either, and a tier that claimed it would make a caller capture a run to
            # answer a question the last bind already answered over these exact bytes.
            run_decides = decides(node_id, stored)
            if run_decides is not None and node_id not in certify_nodes \
                    and node_id not in adopted_all:
                kind, step_names = run_decides
                mechanical.append({"node": node_id, "file": given, "steps": step_names,
                                   "decided_by": kind})
                held_mechanical = True
                continue
            assigned.append(node_id)
        # Whether a file is judged and whether the trace binds anything to it are two questions.
        # A review with a plan hands an untraced file a judge over no node of its own, the
        # plan's nodes in the candidate index beside it, and the record still
        # owes the fact that no binding claims it: a file under `files` that no node accounts
        # for and no `unbound` names is a record the fold refuses to write. A file whose only
        # bindings are orphaned is unbound the same way — nothing standing claims it.
        if not assigned and not held_current and not held_mechanical and not held_rewritten:
            unbound.append(given)
        if assigned or also or per_file_ledger.get(given):
            judged_files[given] = assigned
        elif held_current:
            all_current.append(given)
        elif held_mechanical:
            # Not unbound and not judged: every pair this file carries is one a run answers, so
            # no judge is spawned for it and the record accounts for it through those nodes.
            answered_by_run.append(given)
        elif held_rewritten:
            answered_by_rewrite.append(given)

    # A carried node's certified tests whose text moved, carried with it where the same rewrite
    # reproduces every one of them. One test left unreproduced and the node's certification stays
    # as it stood: a certification pins all its proof, and half a proof restamped is a claim
    # about a test nobody showed was only rewritten.
    rewritten_proofs: list[dict] = []
    if declared_rewrite is not None and rewritten:
        by_node = {entry["node"]: entry for entry in declared.get("bindings") or []
                   if isinstance(entry, dict)}
        for node_id in sorted({pair["node"] for pair in rewritten}):
            entry = by_node.get(node_id) or {}
            if entry.get("decided_by") != DECIDED_BY_TEST:
                continue
            moved_proof = [held for held in entry.get("proof") or []
                           if isinstance(held, dict) and isinstance(held.get("path"), str)
                           and (not (home / held["path"]).is_file()
                                or spec.digest_of(home / held["path"]) != held.get("digest"))]
            carried_proof: list[dict] | None = []
            for held in moved_proof:
                commit, _ = reproduced(declared_rewrite, home, held["path"], held["digest"],
                                       reproductions)
                spelled = from_target(held["path"], offset)
                if commit is None or spelled is None:
                    carried_proof = None
                    break
                carried_proof.append({"node": node_id, "file": spelled, "pinned_at": commit})
            rewritten_proofs += carried_proof or []

    candidates: dict[str, list[str]] = {}
    for given, assigned in judged_files.items():
        for node_id in assigned:
            candidates.setdefault(node_id, []).append(given)

    # Every path a judge needs beside the nodes, resolved here rather than searched for there. A
    # specification root's own layout is not obvious from its root — a projection may or may not
    # exist — and a judge that hunts for one spends a call per subagent to learn what one
    # listing already knows. Only what is on disk is named: a path offered and absent is the same
    # hunt with an extra step. The labels are the shortest thing that identifies each path,
    # because this block is re-read on every turn of every subagent: what each file means is
    # stated where that file is authoritative, and a sentence repeated here would be bought once
    # per turn to say what the file itself says once.
    projections = [(label, spec_root / relative) for label, relative in
                   (("nodes verbatim", "projections/full-text.md"),)]
    beside = [f"{label}: {path}" for label, path in projections if path.is_file()]
    beside.append(f"decision logs: <node>.log.md beside each node under {spec_root}, where "
                  f"one exists")
    if not audit:
        beside.append(f"candidate index: {workspace / 'candidates.txt'}")
    beside.append(f"return contract: {RETURN_CONTRACT}")

    packs_dir = workspace / "packs"
    packs_dir.mkdir(parents=True, exist_ok=True)
    manifest_files: dict[str, dict] = {}
    # The node text this staging read, pinned — every node a pack restated, and below every node
    # the mechanical tier holds. A pack header calls this "the digest the bind will stamp", and
    # the bind reads the node fresh, so a node edited between the staging and the fold is one
    # nothing here answered while the trace goes on to assert the new wording.
    staged_nodes: dict[str, str] = {}
    for given, assigned in sorted(judged_files.items()):
        pack = packs_dir / (given.replace("/", "__") + ".md")
        lines = [f"# Node pack for {given} — derived by trace.py --stage from the specification; "
                 f"a reading copy, never a home. Doubt a line, open the source it names.",
                 f"# resolved, nothing here needs searching for — "
                 f"file under judgment: {(target / given).resolve()}",
                 f"# named in a finding's `file` as: {given} — copy this spelling; never "
                 f"compose one"]
        lines += [f"#   {entry}" for entry in beside]
        # A review's plan nodes are candidates and reach no pack, as the staging's docstring
        # quotes; an adoption's are the very nodes its judgment decides, and ride on every file
        # it names.
        read_also = [node_id for node_id in ([] if review else also)
                     + sorted(per_file_ledger.get(given, set()))
                     if node_id not in assigned]
        read_also = list(dict.fromkeys(read_also))
        if read_also:
            lines.append("#   (beside): read beside this file's bindings — one the file does "
                         "not hold is named under `nowhere`, by identity alone")
        for node_id in assigned + read_also:
            source = spec_root / f"{node_id}.md"
            lines += [f"\n=== {node_id}" + (" (beside)" if node_id in read_also else ""),
                      f"source: {source}",
                      f"digest: {nodes[node_id]['digest']}",
                      "---",
                      source.read_text(encoding="utf-8").rstrip("\n")]
        pack.write_text("\n".join(lines) + "\n", encoding="utf-8")
        manifest_files[given] = {"nodes": assigned,
                                 "also": read_also,
                                 "pack": str(pack)}
        staged_nodes.update({node_id: nodes[node_id]["digest"]
                             for node_id in assigned + read_also})

    # A pair the mechanical tier holds reaches no pack, and its node is pinned all the same. The
    # staging separated it because a step or a certified test decides the fact as the node then
    # stated it — neither was asked about the sentence that replaces it, so a node edited before
    # the fold is one the run did not answer, exactly as an edited node is one no judge read.
    staged_nodes.update({entry["node"]: nodes[entry["node"]]["digest"] for entry in mechanical})
    # A carried pair's node likewise: the reproduction carried a pair stamped against the node as
    # it stands, and a node edited before the fold is one the carried claim was never about.
    staged_nodes.update({entry["node"]: nodes[entry["node"]]["digest"] for entry in rewritten})

    # One certification pack per node, beside the file packs: the node's text with its source
    # named, the tests offered as its proof already resolved, and the contract the return is held
    # to. The auditor reads one thing and hunts for nothing.
    for entry in certify_entries:
        node_id = entry["node"]
        source = spec_root / f"{node_id}.md"
        pack = packs_dir / (CERTIFY_PREFIX + node_id.replace("/", "__") + ".md")
        lines = [f"# Certification pack for {node_id} — derived by trace.py --stage from the "
                 f"specification; a reading copy, never a home. Doubt a line, open the source it "
                 f"names.",
                 f"# question: would the proof below fail if this node's fact stopped holding?",
                 f"# proof under judgment: {', '.join(entry['proof_resolved'])}",
                 f"# step that runs it: {entry['step']}",
                 f"# return contract: {CERTIFICATION_CONTRACT}",
                 f"\n=== {node_id}",
                 f"source: {source}",
                 f"digest: {nodes[node_id]['digest']}",
                 "---",
                 source.read_text(encoding="utf-8").rstrip("\n")]
        pack.write_text("\n".join(lines) + "\n", encoding="utf-8")
        entry["pack"] = str(pack)

    # An audit stages no candidate tier, and the omission is the route's own logic rather than a
    # saving taken off it. A candidate exists so a judge can say a fact its own nodes do not hold
    # is held by a node another file carries — an attribution, not an absence. An audit asks one
    # thing of a pair: does this file still carry this node's fact, so that this claim stands?
    # Both answers a candidate separates lead to the same act on that pair — the claim is not
    # carried and the release is what the report hands over — and binding the node that does hold
    # the fact is a delivery's act, which no reconciliation performs. So the tier refines an
    # attribution an audit cannot act on, at the cost of every candidate a judge opens to make it.
    # The reconcile route keeps it: there a misattribution reported as a gap is a false finding,
    # and a false finding blocks a node and costs a fresh subagent to undo.
    if audit:
        candidates = {}
    else:
        lines = [f"# Candidate index — every node this batch's judgments answer for, with the "
                 f"file(s) the trace binds it to. Grep for a fact's own terms; open the node under "
                 f"the specification root before claiming anything about it."]
        for node_id in sorted(candidates):
            lines.append(f"{node_id} — bound in this batch to: "
                         f"{', '.join(sorted(candidates[node_id]))}")
        read_on: dict[str, list[str]] = {}
        for given, node_ids in per_file_ledger.items():
            for node_id in node_ids:
                read_on.setdefault(node_id, []).append(given)
        for node_id in sorted(read_on):
            if node_id not in candidates:
                lines.append(f"{node_id} — a candidate of this adoption, read against: "
                             f"{', '.join(sorted(read_on[node_id]))}")
        for node_id in named:
            if node_id not in candidates:
                lines.append(f"{node_id} — named by the caller as written since the bind; bound "
                             f"nowhere, read where a fact needs it")
        if review:
            for node_id in also:
                if node_id not in candidates and node_id not in named:
                    lines.append(f"{node_id} — a node of the plan under review; bound in this "
                                 f"batch to no file, read where a fact needs it")
        (workspace / "candidates.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    mechanical = sorted(mechanical, key=lambda e: (e["file"], e["node"]))
    subagents = list(manifest_files) + [f"{CERTIFY_PREFIX}{e['node']}" for e in certify_entries]
    waves = [subagents[at:at + concurrency] for at in range(0, len(subagents), concurrency)]
    manifest = {"slug": slug,
                "concurrency": concurrency,
                "waves": waves,
                "audit": audit,
                "review": review,
                "adopt": adopt,
                "also": also,
                "named": {node_id: nodes[node_id]["digest"] for node_id in named},
                "ledger": str(ledger_path) if ledger_path is not None else None,
                "outside": sorted(outside),
                "specification_root": str(spec_root),
                "files": manifest_files,
                "digests": {given: current[stored_of[given]] for given in files},
                "node_digests": staged_nodes,
                "all_current": sorted(all_current),
                "unbound": sorted(unbound),
                "omitted": sorted(omitted, key=lambda e: (e["file"], e["node"])),
                "orphaned": sorted(orphaned, key=lambda e: (e["file"], e["node"])),
                "mechanical": mechanical,
                "answered_by_run": sorted(answered_by_run),
                "rewrite": ({field: declared_rewrite[field] for field in REWRITE_FIELDS}
                            if declared_rewrite is not None else None),
                "rewritten": sorted(rewritten, key=lambda e: (e["file"], e["node"])),
                "rewritten_proofs": sorted(rewritten_proofs, key=lambda e: (e["node"], e["file"])),
                "answered_by_rewrite": sorted(answered_by_rewrite),
                "not_reproduced": {given: whys for given, whys in sorted(not_reproduced.items())},
                "certify": [{"node": e["node"], "proof": e["proof"],
                             "proof_resolved": e["proof_resolved"],
                             "proof_digests": e["proof_digests"], "step": e["step"],
                             "pack": e["pack"]} for e in certify_entries],
                "candidates": {n: sorted(fs) for n, fs in sorted(candidates.items())}}
    (workspace / MANIFEST_FILE).write_text(json.dumps(manifest, indent=2) + "\n",
                                           encoding="utf-8")
    returns_dir.mkdir(parents=True)

    to_judge = sum(len(a) for a in judged_files.values())
    if audit:
        shape = "staged as an audit — no pair omitted, every standing claim goes to a judge"
    elif review:
        # A plan node the trace binds to a file of the batch is that file's own, in its pack or
        # omitted as cleared; only the rest sit in the index alone.
        apart = [node_id for node_id in also if node_id not in candidates]
        shape = (f"staged by a review — {len(omitted)} pair(s) omitted as cleared by a judgment "
                 f"at these bytes, and {len(apart)} plan node(s) bound to no file of the batch, "
                 f"in the candidate index, in no pack and bound from nowhere")
    elif adopt:
        per_file_counts = [len(per_file_ledger.get(g, set())) for g in judged_files]
        shape = (f"staged as an adoption — "
                 + (f"{len(ledger_nodes)} candidate node(s) from the ledger, "
                    f"{sum(per_file_counts)} pair(s) over {len(judged_files)} file(s) "
                    f"({max(per_file_counts) if per_file_counts else 0} at most on one file)"
                    + (f", and {len(also)} node(s) read on every file" if also else "")
                    if ledger_path is not None else
                    f"{len(also)} candidate node(s) read on every file")
                 + f", each bound by the fold to the files that hold its fact; {len(outside)} "
                 f"file(s) kept outside the judgment")
    else:
        shape = (f"{len(omitted)} pair(s) omittable — the binding is current and nothing is "
                 f"owed on them"
                 + (f"; {len(named)} node(s) named as written since the bind join the candidate "
                    f"index" if named else ""))
    judged_unbound = [given for given in unbound if given in judged_files]
    judged_over = "over the candidates alone" if adopt else "over no node of their own"
    print(f"staged {slug}: {len(judged_files)} file(s) to judge over {to_judge} node(s); "
          f"{shape}; {len(all_current)} file(s) with nothing left to judge; {len(unbound)} "
          f"file(s) the trace binds nothing to"
          + (f", {len(judged_unbound)} of them judged {judged_over}"
             if judged_unbound else ""))
    print(f"  manifest and packs at {workspace}; "
          + (f"candidate index at {workspace / 'candidates.txt'}" if not audit else
             "no candidate index — an audit asks whether a claim stands, and both answers a "
             "candidate separates release the same claim"))
    print(f"  save each subagent's return verbatim at "
          f"{returns_dir}/<file path with '/' as '__'>.yaml")
    if waves:
        print(f"  dispatch in {len(waves)} wave(s) of at most {concurrency} subagent(s) — a "
              f"wave spawned whole in one message, the next only after every return of the "
              f"last is saved; a launch the harness refuses is a wave cut too wide, and "
              f"--concurrency <fewer> is its route:")
        for number, wave in enumerate(waves, start=1):
            print(f"    wave {number}: {len(wave)} — {', '.join(wave)}")
    if orphaned:
        print(f"  {len(orphaned)} binding(s) name a node the specification no longer holds — "
              f"no judge is handed those, no bind repairs them, and --prune is their route:")
        for entry in orphaned:
            print(f"    {entry['node']} — bound to {entry['file']}")
    if mechanical:
        steps = sorted({s for entry in mechanical for s in entry["steps"]})
        print(f"  {len(mechanical)} pair(s) are decided by a run, not by a judge — no judge is "
              f"handed one, and the fold answers each from the run you capture. Run "
              f"{', '.join(f'`{s}`' for s in steps)} into "
              f"{returns_dir}, then pass --run to the fold:")
        for entry in mechanical:
            what = ("a certified test decides it" if entry["decided_by"] == DECIDED_BY_TEST
                    else "a registry step decides the constraint")
            print(f"    {entry['node']} — bound to {entry['file']}: {what} "
                  f"({'steps' if len(entry['steps']) > 1 else 'step'} "
                  f"{', '.join(f'`{s}`' for s in entry['steps'])}"
                  + (", and every one of them has to pass)" if len(entry['steps']) > 1 else ")"))
    if declared_rewrite is not None:
        carried_files = sorted({entry["file"] for entry in rewritten})
        print(f"  the declared rewrite reproduces {len(rewritten)} pair(s) over "
              f"{len(carried_files)} file(s) from the text each binding pinned — no judge is "
              f"handed one, and each binds only where every step the declaration names passes "
              f"({', '.join(f'`{s}`' for s in declared_rewrite['steps'])})"
              + (f"; {len(rewritten_proofs)} certified test(s) of theirs are reproduced too, and "
                 f"their certifications carried" if rewritten_proofs else ""))
        if not rewritten:
            print("  it reproduces no pair of this set: every drifted pair goes to a judge, and a "
                  "declaration that matches nothing is worth reading again before the judges run")
        if not_reproduced:
            print(f"  {len(not_reproduced)} file(s) carry a drifted pair the rewrite does not "
                  f"carry, and a judge reads each:")
            for given, whys in not_reproduced.items():
                print(f"    {given} — {'; '.join(whys)}")
    run_steps = sorted({s for entry in mechanical for s in entry["steps"]}
                       | (set(declared_rewrite["steps"])
                          if declared_rewrite is not None and rewritten else set()))
    if run_steps:
        if not mechanical:
            print(f"  run {', '.join(f'`{s}`' for s in run_steps)} into {returns_dir}, then "
                  f"pass --run to the fold:")
        print(f"    python3 -B {Path(__file__).resolve().parent / 'run.py'} {returns_dir} "
              f"--run {slug} --cwd {target.resolve()} --timeout-seconds <the registry's bound> "
              + " ".join(f'--step {s}="<the registry\'s command>"' for s in run_steps))
    if certify_entries:
        print(f"  {len(certify_entries)} certification(s) staged — one coverage-auditor "
              f"subagent each, over the node's pack and its proof; save each return verbatim at "
              f"{returns_dir}/{CERTIFY_PREFIX}<node with '/' as '__'>.yaml:")
        for entry in certify_entries:
            print(f"    {entry['node']} — proof {', '.join(entry['proof'])} (step "
                  f"`{entry['step']}`); pack {entry['pack']}")
    return 0


class ReturnLoader(yaml.SafeLoader):
    """A judge's return read with every mapping key once. A key given twice is two answers to one
    question, and a plain load keeps the last and drops the first without a word, so the fold
    would compose from whichever block the judge happened to write second."""

    def construct_mapping(self, node, deep=False):
        seen = set()
        for key_node, _ in node.value:
            key = self.construct_object(key_node, deep=deep)
            if key in seen:
                raise yaml.constructor.ConstructorError(
                    None, None, f"`{key}` is given twice; a return answers once, and two answers "
                                f"void each other", key_node.start_mark)
            seen.add(key)
        return super().construct_mapping(node, deep=deep)


def load_return(text: str):
    return yaml.load(text, Loader=ReturnLoader)


HANDBACK_TOOL = "SubagentHandback"


def final_reply_of(transcript: Path) -> tuple[str | None, str | None]:
    """The text a subagent answered with, read from its own transcript. A subagent answers in
    one of two forms. It hands back: a `SubagentHandback` call whose `message` the harness confirms
    delivered (`success: true` on the call's result) — the last such call is the answer, and text
    written after it never reached the caller. Or it ends: the last assistant message, which must
    carry text and no tool call. A notification relays either re-rendered for display, so what it
    shows is not what the subagent wrote; the transcript is. The format is the harness's and
    undocumented, read here the way the telemetry reads it, and a transcript that does not hold
    one of the two shapes is refused rather than guessed at."""
    if not transcript.is_file():
        return None, f"{transcript} is not a file"
    last, handbacks, delivered = None, [], set()
    for entry in telemetry.entries_of(transcript):
        if entry.get("type") == "assistant" and isinstance(entry.get("message"), dict):
            last = entry
            handbacks += [block for block in telemetry.blocks_of(entry)
                          if block.get("type") == "tool_use" and block.get("name") == HANDBACK_TOOL]
        elif entry.get("type") == "user":
            result = entry.get("toolUseResult")
            if isinstance(result, dict) and result.get("success") is True:
                delivered |= {block.get("tool_use_id") for block in telemetry.blocks_of(entry)
                              if block.get("type") == "tool_result"}
    handed = [block for block in handbacks if block.get("id") in delivered]
    if handed:
        message = (handed[-1].get("input") or {}).get("message")
        if not isinstance(message, str) or not message.strip():
            return None, f"{transcript}'s delivered hand-back carries no text in `message`"
        return message, None
    if last is None:
        return None, f"{transcript} holds no assistant message; it is not a subagent's transcript"
    blocks = telemetry.blocks_of(last)
    if any(block.get("type") == "tool_use" for block in blocks):
        return None, (f"{transcript} ends in a tool call and holds no delivered hand-back; the "
                      f"subagent has not answered yet, so there is no return to save")
    text = "".join(block["text"] for block in blocks
                   if block.get("type") == "text" and isinstance(block.get("text"), str))
    if not text.strip():
        return None, f"{transcript}'s last assistant message carries no text"
    return text, None


def save_return_from(target: Path, workspace: Path, given: str, transcript: Path) -> int:
    """Save one subagent's return, verbatim, where the fold reads it. The bytes are the final
    reply's and nothing else: no fence is stripped and nothing is trimmed, because a return the
    saving reshaped carries a judgment the subagent never made, and one the fold refuses names
    the subagent to run again."""
    manifest_path = workspace / "manifest.json"
    if not manifest_path.is_file():
        print(f"cannot run: {workspace} holds no manifest.json; save into a staged workspace",
              file=sys.stderr)
        return CANNOT_RUN
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    certified = {entry["node"]: entry for entry in manifest.get("certify") or []}
    # A certification is named either by its node's identity or as the waves spell it,
    # `certify__<node>`: the receipt lists the second, and what a receipt lists is what this accepts.
    node_id = given[len(CERTIFY_PREFIX):] if given.startswith(CERTIFY_PREFIX) else given
    ask = None
    if given in manifest["files"]:
        name, subagent = ((RELEASE_PREFIX if manifest.get("release") else "") + return_name(given),
                          given)
    elif node_id in certified:
        name, subagent, ask = (certify_return_name(node_id), f"{CERTIFY_PREFIX}{node_id}",
                                 certified[node_id])
    else:
        print(f"cannot run: {given} is neither a staged file nor a node staged for "
              f"certification in {workspace}; a return answers a question the staging asked",
              file=sys.stderr)
        return CANNOT_RUN
    text, problem = final_reply_of(transcript)
    if problem is not None:
        print(f"cannot run: {problem}", file=sys.stderr)
        return CANNOT_RUN
    returns_dir = home_of(target) / RECONCILE_DIR / f"{manifest['slug']}.returns"
    if not returns_dir.is_dir():
        print(f"cannot run: {returns_dir} does not exist; --stage creates it", file=sys.stderr)
        return CANNOT_RUN
    path = returns_dir / name
    replaced = path.exists()
    path.write_text(text, encoding="utf-8")
    print(f"{'replaced' if replaced else 'saved'} {path} — {len(text.encode('utf-8'))} byte(s) "
          f"of the subagent's final reply, verbatim")
    # The fold's own reading, run now so a return it will refuse is known while the wave is
    # still open and the subagent can run again with its prompt fixed; the bytes stay as
    # written, and the fold is still where the refusal happens.
    held = return_refusals(manifest, text, subagent, ask)
    if held:
        print(f"  the fold will refuse it: {'; '.join(held)} — a subagent to run again with "
              f"its prompt fixed")
    print(f"  {pending_receipt(manifest, returns_dir, subagent)}")
    return 0


def first_prompt_of(transcript: Path) -> str:
    """The text a subagent was spawned with: its transcript's first user message."""
    for entry in telemetry.entries_of(transcript):
        if entry.get("type") != "user" or not isinstance(entry.get("message"), dict):
            continue
        content = entry["message"].get("content")
        if isinstance(content, str):
            return content
        return "".join(block.get("text", "") for block in content or []
                       if isinstance(block, dict) and block.get("type") == "text")
    return ""


def save_returns_from(target: Path, workspace: Path, directory: Path) -> int:
    """Save every return a staging still waits for, each from the transcript of the subagent that
    was handed its pack. Every subagent of a staging is handed one pack whose path is unique to
    its file or its certification, so the transcript whose spawning prompt names that path is the
    one that answered it — found by reading, never by a mapping kept by hand. Where several
    transcripts name one pack, the subagent ran again, and the one that answered last is saved.
    A transcript that has not answered yet leaves its return pending; each save is the one
    `--save-return` writes, verbatim, and is held to the fold's reading at once."""
    manifest_path = workspace / "manifest.json"
    if not manifest_path.is_file():
        print(f"cannot run: {workspace} holds no manifest.json; save into a staged workspace",
              file=sys.stderr)
        return CANNOT_RUN
    if not directory.is_dir():
        print(f"cannot run: {directory} is not a directory; name the one the harness writes the "
              f"spawned agents' output files to", file=sys.stderr)
        return CANNOT_RUN
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    returns_dir = home_of(target) / RECONCILE_DIR / f"{manifest['slug']}.returns"
    if not returns_dir.is_dir():
        print(f"cannot run: {returns_dir} does not exist; --stage creates it", file=sys.stderr)
        return CANNOT_RUN
    prefix = RELEASE_PREFIX if manifest.get("release") else ""
    wanted: dict[str, tuple[str, str, dict | None]] = {}
    for given, staged_for in manifest["files"].items():
        if staged_for.get("pack"):
            wanted[staged_for["pack"]] = (prefix + return_name(given), given, None)
    for entry in manifest.get("certify") or []:
        if entry.get("pack"):
            wanted[entry["pack"]] = (certify_return_name(entry["node"]),
                                     f"{CERTIFY_PREFIX}{entry['node']}", entry)
    answered: dict[str, tuple[float, Path, str]] = {}
    waiting: set[str] = set()
    for transcript in sorted(set(directory.glob("*.jsonl")) | set(directory.glob("*.output"))):
        prompt = first_prompt_of(transcript)
        packs = [pack for pack in wanted if pack in prompt]
        if len(packs) != 1:
            continue
        text, problem = final_reply_of(transcript)
        if problem is not None:
            waiting.add(packs[0])
            continue
        when = transcript.stat().st_mtime
        if packs[0] not in answered or when > answered[packs[0]][0]:
            answered[packs[0]] = (when, transcript, text)
    saved, refused = [], []
    for pack, (when, transcript, text) in sorted(answered.items()):
        name, subagent, ask = wanted[pack]
        path = returns_dir / name
        if path.is_file() and path.read_text(encoding="utf-8") == text:
            continue
        path.write_text(text, encoding="utf-8")
        saved.append(subagent)
        held = return_refusals(manifest, text, subagent, ask)
        if held:
            refused.append(f"{subagent}: {'; '.join(held)}")
    print(f"saved {len(saved)} return(s) verbatim from {directory}"
          + (f": {', '.join(saved)}" if saved else ""))
    still = sorted(wanted[pack][1] for pack in waiting if pack not in answered)
    if still:
        print(f"  {len(still)} subagent(s) have not answered yet: {', '.join(still)}")
    for line in refused:
        print(f"  the fold will refuse {line} — a subagent to run again with its prompt fixed")
    print(f"  {pending_receipt(manifest, returns_dir, '')}")
    for number in range(1, len(manifest.get("waves") or []) + 1):
        wave = manifest["waves"][number - 1]
        print(f"  {pending_receipt(manifest, returns_dir, wave[0])}")
    return 0


def wait_for_wave(target: Path, workspace: Path, directory: Path, wave: int,
                  within: float) -> int:
    """Hold one command until the wave's receipt reads `0 pending`, saving what arrives. Each
    pass is `save_returns_from` over the same transcripts, so what is saved, and what the fold
    will refuse, is what a bare `--save-returns` saves. Only the last pass is printed, with one
    closing line naming whether the wave closed and how many returns this command saved: a
    session reads that line instead of a count of notifications, and a command that ends with
    the wave open and saved nothing is the wave cut too wide."""
    manifest_path = workspace / "manifest.json"
    if not manifest_path.is_file():
        print(f"cannot run: {workspace} holds no manifest.json; save into a staged workspace",
              file=sys.stderr)
        return CANNOT_RUN
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    waves = manifest.get("waves") or []
    if wave < 1 or wave > max(len(waves), 1):
        print(f"cannot run: the staging cut {max(len(waves), 1)} wave(s); --wait {wave} names "
              f"none of them", file=sys.stderr)
        return CANNOT_RUN
    returns_dir = home_of(target) / RECONCILE_DIR / f"{manifest['slug']}.returns"
    member = waves[wave - 1][0] if waves else ""
    started = time.monotonic()
    saved_here = 0
    while True:
        captured = io.StringIO()
        with contextlib.redirect_stdout(captured):
            code = save_returns_from(target, workspace, directory)
        output = captured.getvalue()
        if code != 0:
            print(output, end="")
            return code
        for line in output.splitlines():
            found = re.match(r"saved (\d+) return\(s\)", line)
            if found:
                saved_here += int(found.group(1))
        receipt = pending_receipt(manifest, returns_dir, member)
        closed = receipt.endswith(" 0 pending")
        waited = time.monotonic() - started
        if closed or waited >= within:
            break
        time.sleep(min(WAIT_EVERY, max(within / 4, 0.05)))
    print(output, end="")
    verdict = "closed" if closed else f"open after {waited:.0f} s"
    print(f"  wave {wave} {verdict}: {receipt}; this command saved {saved_here} return(s)")
    return 0 if closed else WAVE_OPEN


def return_refusals(manifest: dict, text: str, subagent: str, ask: dict | None) -> list[str]:
    """Why the fold would refuse this return, by the rule the fold applies: a file's return is
    held to the node set its subagent was handed, a certification's to its node and proof."""
    try:
        front = load_return(text)
    except yaml.YAMLError as broken:
        return [f"the return does not parse: {broken}"]
    if ask is not None:
        return certification_problems(front, ask["node"], ask["proof"])
    staged_for = manifest["files"][subagent]
    return return_problems(front, staged_for["nodes"], staged_for.get("also", []), subagent)


def return_problems(front, bound: list[str], beside: list[str], given: str) -> list[str]:
    """Every way one subagent's saved return fails its contract or its assignment. The schema
    holds the shape; this holds the relation the schema cannot see — that `read` and `nowhere`
    together answer for exactly the node set the subagent was handed, since a return short one
    node reads exactly like a complete one and the fold would clear the missing node by silence;
    and that `nowhere` names only nodes read beside the file's bindings, since a bound pair read
    nowhere is quoted into the record a release is decided from, and a bare name quotes nothing."""
    if not isinstance(front, dict):
        return ["the return is not a mapping"]
    schema = json.loads(RETURN_CONTRACT.read_text(encoding="utf-8"))
    problems = [f"{'/'.join(str(part) for part in error.path) or 'return'}: {error.message}"
                for error in Draft202012Validator(schema).iter_errors(front)]
    if problems:
        return problems
    assigned = bound + beside
    absent = front.get("nowhere") or []
    answered = [entry["node"] for entry in front["read"]] + absent
    problems += [f"read: {node} appears {answered.count(node)} times; a subagent answers once, "
                 f"and two answers for one node void each other"
                 for node in sorted(set(answered)) if answered.count(node) > 1]
    held_bare = sorted(node for node in set(absent) if node in bound)
    if held_bare:
        problems.append(f"nowhere: {', '.join(held_bare)} is bound to {given}; a bound node read "
                        f"nowhere is answered in `read`, with what was looked at quoted, because "
                        f"a release of the pair is decided from that quote")
    missing = sorted(set(assigned) - set(answered))
    extra = sorted(set(answered) - set(assigned))
    if missing:
        problems.append(f"read: no entry for {', '.join(missing)}; the return answers for the "
                        f"node set the subagent was handed, whole")
    if extra:
        problems.append(f"read: {', '.join(extra)} is not in this subagent's node set; a "
                        f"candidate is opened to attribute a finding, never answered for in "
                        f"`read`")
    for finding in front.get("findings") or []:
        named = finding.get("file")
        if named is not None and named != given:
            problems.append(f"findings: a finding names {named}, and this subagent read "
                            f"{given}, which is the spelling its pack header hands it; one "
                            f"file per subagent is the shape of this pass")
    return problems


def certification_problems(front, node_id: str, proof: list[str]) -> list[str]:
    """Every way one certification's saved return fails its contract or its ask. The schema holds
    the shape; this holds what the schema cannot see — that the return answers for exactly the node
    it was handed, and cites no test outside the proof the person offered, because the binding pins
    exactly that proof and a test cited from elsewhere would be certified by nobody."""
    if not isinstance(front, dict):
        return ["the return is not a mapping"]
    if not CERTIFICATION_CONTRACT.is_file():
        return [f"{CERTIFICATION_CONTRACT} is missing; nothing can be validated without it"]
    schema = json.loads(CERTIFICATION_CONTRACT.read_text(encoding="utf-8"))
    problems = [f"{'/'.join(str(part) for part in error.path) or 'return'}: {error.message}"
                for error in Draft202012Validator(schema).iter_errors(front)]
    if problems:
        return problems
    answered = [entry["node"] for entry in front["certified"]]
    if answered != [node_id]:
        problems.append(f"certified: the return answers for {', '.join(answered)}; this "
                        f"subagent was handed {node_id} alone")
    for entry in front["certified"]:
        for test in entry.get("tests") or []:
            if test["file"] not in proof:
                problems.append(f"certified: {test['file']} is not among the proof offered "
                                f"({', '.join(proof)}); a certification is of the tests the person "
                                f"named, and the binding pins exactly those")
    return problems


def run_problems(captured: dict, target: Path, steps: set[str],
                 registry: dict | None = None) -> list[str]:
    """Every way one captured run fails to answer for this reconciliation's mechanical tier.

    A run is evidence exactly where it ran: the same command in two trees is two runs, so a run
    whose `cwd` is not this target answers about a tree nobody staged. And the tier is answered
    per step rather than by the run's own outcome — a run that stopped at a failed step never
    attempted the later ones, and a step never attempted decided nothing either way.

    The command is held to the registry's own, because a step name is only worth what the command
    behind it does. `--step lint="echo nothing"` records a step called `lint` that passed, and
    without this the fold would read it as the registry's lint deciding a constraint. Compared as
    argument vectors, the way `bin/run.py` split it, so quoting that changes nothing is nothing."""
    problems = []
    where = captured.get("cwd")
    if not isinstance(where, str) or Path(where).resolve() != target.resolve():
        problems.append(f"the run records cwd {where!r} and this reconciliation is over "
                        f"{target.resolve()}; the same command in two trees is two runs")
    steps_held = captured.get("steps")
    if steps_held is not None and not isinstance(steps_held, list):
        return problems + [f"the run's `steps` is a {type(steps_held).__name__}, not a list; "
                           f"bin/run.py writes one entry per step attempted"]
    attempted = {step["name"] for step in steps_held or []
                 if isinstance(step, dict) and isinstance(step.get("name"), str)}
    missing = sorted(steps - attempted)
    if missing:
        problems.append(f"the run holds no step named {', '.join(missing)}; the mechanical tier "
                        f"is answered by those steps and a run without one answers nothing for it")
    wanted = {c["step"]: c.get("command") for c in (registry or {}).get("commands") or []
              if isinstance(c, dict) and isinstance(c.get("step"), str)}
    for step in captured.get("steps") or []:
        if not isinstance(step, dict) or step.get("name") not in steps:
            continue
        declared_command = wanted.get(step["name"])
        if not isinstance(declared_command, str) or not isinstance(step.get("command"), str):
            continue
        if shlex.split(step["command"]) != shlex.split(declared_command):
            problems.append(
                f"the run's `{step['name']}` step ran {step['command']!r} and the registry "
                f"declares {declared_command!r} for that step; a step name is worth what the "
                f"command behind it does, and this run did something else")
    return problems


def step_outcomes(captured: dict) -> dict[str, dict]:
    """Each step of a captured run by name, so a pair reads the outcome of the step that decides
    it rather than the run's own — the two differ the moment a run stops at a failure."""
    held = captured.get("steps")
    return {step["name"]: step for step in (held if isinstance(held, list) else [])
            if isinstance(step, dict) and isinstance(step.get("name"), str)}


def run_beside_judge(judged: dict, ran: dict) -> dict:
    """One record entry for a node a judge read on some files and a run answered on others.

    The staging decides the tier per pair, so one node can reach both: a pair whose node text
    still reads as the bind stamped it goes to the run, and a sibling pair stamped over an earlier
    text goes to a judge. The record still holds one entry per node, and «A reconciliation binds
    each pair on its own file's judgment» (SPEC-005 R10): the run's files are bound where the run
    passed beside the files the judgment bound, and held back wherever the judgment held the node
    back. A step or a certified test that did not pass is found against the node, and holds back
    every file of it, as it does when it answers the node alone."""
    how = f"{judged['how']}\n{ran['how']}"
    run_files = set(ran.get("encoded_at") or ran.get("observed_at") or [])
    if judged["conforms"] and ran["conforms"]:
        return {"node": judged["node"], "conforms": True, "how": how,
                "encoded_at": sorted(set(judged["encoded_at"]) | run_files)}
    seen = set(judged.get("observed_at") or judged.get("encoded_at") or [])
    entry = {"node": judged["node"], "conforms": False, "how": how,
             "observed_at": sorted(seen | run_files)}
    if ran["conforms"] and not judged["conforms"]:
        if judged.get("encoded_at"):
            entry["encoded_at"] = sorted(set(judged["encoded_at"]) | run_files)
        if judged.get("collateral"):
            entry["collateral"] = True
    return entry


def fold_returns(target: Path, workspace: Path, premise_path: Path, record_out: Path,
                 run_dir: Path | None = None) -> int:
    """Write the reconciliation record from the subagents' saved returns, mechanically.

    Every rule here is a fold over structured answers, applied the same way every time: a node
    conforms exactly where every subagent that read one of its files cleared it; a finding
    naming a node lands on that node wherever its own judge stood; a finding naming none holds
    every node of the file that produced it, marked `collateral` on the nodes nothing contested
    directly; a node whose fact no named file holds any more binds nothing, because a binding
    asserts the file answers for the node and the judge just read that it does not. None of that
    asks for judgment, which is why none of it is applied by a context that could misremember a
    rule between node forty and node eighty.

    What the caller owes is the premise — title, summary, target, one `change` line per named
    file — because that half is the person's assertion and no fold can write it. What the fold
    owes back is refusal by name: a return that does not hold, or one missing for a staged file,
    is a subagent to run again with its prompt fixed, never an answer to repair here."""
    if not target.is_dir():
        print(f"cannot run: {target} is not a directory", file=sys.stderr)
        return CANNOT_RUN
    manifest_path = workspace / MANIFEST_FILE
    if not manifest_path.is_file():
        print(f"cannot run: {manifest_path} does not exist; --stage is what writes it",
              file=sys.stderr)
        return CANNOT_RUN
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not premise_path.is_file():
        print(f"cannot run: {premise_path} does not exist", file=sys.stderr)
        return CANNOT_RUN
    try:
        premise = spec.load_yaml(premise_path.read_text(encoding="utf-8"))
    except yaml.YAMLError as broken:
        print(f"cannot run: {premise_path} does not parse: {broken}", file=sys.stderr)
        return CANNOT_RUN
    if not isinstance(premise, dict):
        print(f"cannot run: {premise_path} is not a mapping", file=sys.stderr)
        return CANNOT_RUN

    home = home_of(target)
    offset = offset_of(target, home)
    problems = [f"premise: `{field}` is missing" for field in
                ("title", "summary", "target", "files") if field not in premise]
    # Whose word the premise rests on is a field, never a sentence of the summary: a person's
    # words, quoted as they were typed, or the review whose delivery wrote the files. A premise
    # carrying neither is one nobody asserted, and a record built on it binds on no one's word.
    vouched = [field for field in ("said", "delivered")
               if isinstance(premise.get(field), str) and premise[field].strip()]
    if len(vouched) != 1:
        problems.append("premise: carries exactly one of `said` — the person's own words that "
                        "asked for this reconciliation, quoted verbatim — or `delivered` — the "
                        "review whose delivery wrote these files; a premise vouched for by "
                        "neither, or by both, asserts nothing anyone said")
    if "target" in premise and isinstance(premise["target"], str) \
            and (home / project.PROJECT_FILE).is_file() \
            and premise["target"] not in target_roots(home):
        problems.append(f"premise: `target` names {premise['target']!r}, which "
                        f"{project.PROJECT_FILE} does not declare as a key under `targets`; "
                        f"a record naming it would bind here and read as unreadable everywhere "
                        f"else that reads `siegard-reconcile/` back")
    named = {}
    if isinstance(premise.get("files"), list):
        for entry in premise["files"]:
            if isinstance(entry, dict) and isinstance(entry.get("path"), str) \
                    and isinstance(entry.get("change"), str):
                named[entry["path"]] = entry["change"]
            else:
                problems.append("premise: every `files` entry carries `path` and `change`")
    every_named = (set(manifest["files"]) | set(manifest["all_current"])
                   | set(manifest["unbound"]) | set(manifest.get("answered_by_run") or [])
                   | set(manifest.get("answered_by_rewrite") or []))
    if not problems:
        absent = sorted(every_named - set(named))
        stray = sorted(set(named) - every_named)
        if absent:
            problems.append(f"premise: no `change` line for {', '.join(absent)}; the premise "
                            f"accounts for every staged file")
        if stray:
            problems.append(f"premise: {', '.join(stray)} was never staged; the file set is the "
                            f"staged one, and widening it here reconciles ground nobody scoped")
    if problems:
        for problem in problems:
            print(f"cannot fold: {problem}")
        return 1

    # Every node the staging pinned, held to the text it pinned — the ones a pack restated and
    # the ones the mechanical tier holds alike. The bind reads each node fresh, so a node edited
    # between the staging and the fold is one no judge read and no run answered, while the trace
    # goes on to assert the new wording — and no later `--check` can tell, because the bind
    # stamped the new digest itself. This is the specification-side twin of the guard the run
    # already has over the files, and it covers the pairs the run answers as well as the rest:
    # a tier separated on the node's text as it stood is not answered by a step that ran before
    # the sentence changed.
    spec_root_at = Path(manifest.get("specification_root") or "")
    shifted = []
    for node_id, digest in sorted((manifest.get("node_digests") or {}).items()):
        source = spec_root_at / f"{node_id}.md"
        if not source.is_file() or spec.digest_of(source) != digest:
            shifted.append(node_id)
    if shifted:
        print(f"cannot fold: {', '.join(shifted)} moved in the specification since the staging "
              f"read it, so this fold would stamp a wording neither the judgments nor the run "
              f"answered; the route is a fresh invocation under a new slug, which reads each "
              f"node as it now stands")
        return 1
    # The files' side of the same guard, on every tier. Each judge read a file as the staging
    # pinned it, and the bind stamps what is on disk; a file edited between the two is one no
    # judge read and no run proved, while the trace would go on to assert the new bytes with
    # no `--check` able to tell — the bind stamps the new digest itself.
    moved = sorted(given for given, digest in (manifest.get("digests") or {}).items()
                   if not (target / given).is_file()
                   or spec.digest_of(target / given) != digest)
    if moved:
        print(f"cannot fold: {', '.join(moved)} changed since the staging, so every judgment "
              f"and every run this fold would read answered over content it would not bind; "
              f"the route is a fresh invocation under a new slug, never a bind around the "
              f"answers")
        return 1

    returns_dir = home / RECONCILE_DIR / f"{manifest['slug']}.returns"
    if not returns_dir.is_dir():
        print(f"cannot fold: {returns_dir} does not exist; --stage is what creates it, and the "
              f"returns are saved into it verbatim as each subagent answers", file=sys.stderr)
        return CANNOT_RUN

    expected = {return_name(given): given for given in manifest["files"]}
    certify_expected = {certify_return_name(e["node"]): e for e in manifest.get("certify") or []}
    # `run.py`'s own directory lives here too, because the runs a reconciliation captures are
    # evidence of the same kind as the returns and outlive the workspace the same way.
    stray = sorted(p.name for p in returns_dir.iterdir()
                   if p.name not in expected and p.name not in certify_expected
                   and not p.name.startswith(RELEASE_PREFIX)
                   and not (p.name == RUN_DIR and p.is_dir()))
    if stray:
        print(f"cannot fold: {returns_dir} holds {', '.join(stray)}, which no staged file "
              f"explains; a return nobody staged is an answer to a question nobody asked")
        return 1

    returns: dict[str, dict] = {}
    rerun: list[str] = []
    waves = wave_of(manifest)
    for name, given in sorted(expected.items()):
        path = returns_dir / name
        if not path.is_file():
            rerun.append(f"{given}: no return at {path}"
                         + (f" (wave {waves[given]} has not finished)" if given in waves
                            else ""))
            continue
        try:
            front = load_return(path.read_text(encoding="utf-8"))
        except yaml.YAMLError as broken:
            rerun.append(f"{given}: the return does not parse: {broken}")
            continue
        staged_for = manifest["files"][given]
        held = return_problems(front, staged_for["nodes"], staged_for.get("also", []), given)
        if held:
            rerun += [f"{given}: {problem}" for problem in held]
            continue
        returns[given] = front
    # A certification's return is read by the same rule as a file's: saved verbatim, held to its
    # own contract, and refused by name where it does not hold — the subagent runs again.
    certified_returns: dict[str, dict] = {}
    for name, ask in sorted(certify_expected.items()):
        path = returns_dir / name
        if not path.is_file():
            key = f"{CERTIFY_PREFIX}{ask['node']}"
            rerun.append(f"certification of {ask['node']}: no return at {path}"
                         + (f" (wave {waves[key]} has not finished)" if key in waves
                            else ""))
            continue
        try:
            front = load_return(path.read_text(encoding="utf-8"))
        except yaml.YAMLError as broken:
            rerun.append(f"certification of {ask['node']}: the return does not parse: {broken}")
            continue
        held = certification_problems(front, ask["node"], ask["proof"])
        if held:
            rerun += [f"certification of {ask['node']}: {problem}" for problem in held]
            continue
        certified_returns[ask["node"]] = front["certified"][0]
    if rerun:
        for problem in rerun:
            print(f"cannot fold: {problem}")
        print(f"\n{len(rerun)} problem(s); each names a subagent to run again with its prompt "
              f"fixed — an unusable return is never repaired here, and a follow-up question to "
              f"the subagent that already answered is not a fresh judgment.")
        return 1

    # The mechanical tier is answered by a run, and the run is refused before anything is written
    # where it cannot answer: absent while the tier is not, over another tree, missing a step the
    # tier names, or captured over content that has moved since. The last is the one that matters
    # most, and the file-digest guard above is what holds it — a run proved the tree as it stood,
    # and binding what stands now on the strength of it would stamp a claim over bytes the run
    # never saw.
    tier = manifest.get("mechanical") or []
    carried = manifest.get("rewritten") or []
    rewrite_steps = list((manifest.get("rewrite") or {}).get("steps") or []) if carried else []
    steps_named = {s for entry in tier for s in entry.get("steps") or []} | set(rewrite_steps)
    captured: dict | None = None
    if tier or carried:
        if run_dir is None:
            subject = ([f"{len(tier)} pair(s) are decided by a run"] if tier else []) \
                + ([f"{len(carried)} pair(s) are carried by a declared rewrite a run answers"]
                   if carried else [])
            print(f"cannot fold: {' and '.join(subject)} and none was given; capture "
                  f"{', '.join(sorted(steps_named))} with bin/run.py into {returns_dir} and pass "
                  f"--run <its directory>")
            return 1
        # The run must live under this reconciliation's own returns directory, and that is the
        # half of the content guard the digests cannot supply. `--stage` refuses a slug whose
        # returns directory exists and creates it empty, so anything under it postdates the
        # staging — which closes the interval the digest check leaves open. Without it the digests
        # bound only [stage, fold], and a run captured before the very edit under reconciliation
        # would clear the node while its `how` said the step passed over the tree as it stands.
        try:
            inside = run_dir.resolve().is_relative_to(returns_dir.resolve())
        except OSError:
            inside = False
        if not inside:
            print(f"cannot fold: {run_dir} does not sit under {returns_dir}; a run this fold reads "
                  f"is one this reconciliation captured, and the staging created that directory "
                  f"empty — a run from anywhere else may predate the very edit being reconciled",
                  file=sys.stderr)
            return CANNOT_RUN
        record_json = run_dir / "run.json"
        if not record_json.is_file():
            print(f"cannot fold: {record_json} does not exist; --run names a directory bin/run.py "
                  f"wrote", file=sys.stderr)
            return CANNOT_RUN
        try:
            captured = json.loads(record_json.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as broken:
            print(f"cannot fold: {record_json} does not parse: {broken}", file=sys.stderr)
            return CANNOT_RUN
        if not isinstance(captured, dict):
            print(f"cannot fold: {record_json} holds a {type(captured).__name__}, not a run "
                  f"record; bin/run.py writes a mapping", file=sys.stderr)
            return CANNOT_RUN
        held = run_problems(captured, target, steps_named, registry_of(home, offset))
        if held:
            for problem in held:
                print(f"cannot fold: {problem}")
            return 1
        # A rewrite is carried only where its run passed: the reproduction says the text is the
        # old text rewritten, and the run is the whole of the evidence that the rewritten tree
        # still builds and passes. Red, the carried pairs are owed what every other drifted pair
        # gets — a judge — and a fold cannot spawn one, so it writes nothing rather than a
        # record that would bind them, or leave them reading as a finding no judge made.
        if carried:
            outcomes_now = step_outcomes(captured)
            short = [step for step in rewrite_steps
                     if outcomes_now.get(step, {}).get("outcome") != "passed"]
            if short:
                print(f"cannot fold: the declared rewrite's step(s) "
                      f"{', '.join(f'`{s}`' for s in short)} did not pass in {captured.get('run')}"
                      f", and {len(carried)} pair(s) are carried on that run alone. A rewrite is "
                      f"carried only where every step it names passes; the route is a run that "
                      f"passes, captured under a new name beside this one, or a fresh staging "
                      f"under a new slug without the rewrite, which hands each pair a judge")
                return 1
    elif run_dir is not None:
        print(f"cannot fold: --run was given and no pair of this staging is decided by a run; a "
              f"run nothing reads is evidence for a question nobody asked", file=sys.stderr)
        return CANNOT_RUN

    batch_nodes = {node for entry in manifest["files"].values() for node in entry["nodes"]}
    adopted = ({n for meta in manifest["files"].values() for n in meta.get("also") or []}
               | set(manifest.get("also") or [])) if manifest.get("adopt") else set()
    against: dict[str, list[tuple[str, dict]]] = {}
    out_of_scope: list[tuple[str, dict]] = []
    named_mechanical: list[tuple[str, dict]] = []
    named_rewritten: list[tuple[str, dict]] = []
    carried_by_node: dict[str, list[str]] = {}
    for pair in carried:
        carried_by_node.setdefault(pair["node"], []).append(pair["file"])
    tainted: dict[str, list[dict]] = {}
    unstated: list[dict] = []
    restated: list[dict] = []
    landing_nowhere: list[str] = []
    for given, front in returns.items():
        for finding in front.get("findings") or []:
            # `unstated` answers the other question the pair's own conformance never asked: the
            # source states a fact no node holds. Its subject is the specification, its route is
            # the analysis that gives the fact a node, and no rebind reaches it — so it neither
            # lands on a node nor taints one, however its judge filled `node`. Routed on the word
            # rather than on whether a node was named, because a judge naming the node it read
            # the fact beside is naming where it stood, not what the fact belongs to.
            if finding.get("kind") == RESTATED_FACT:
                # The code holds the fact and the text beside it says it again: the pair
                # conforms, so this lands on no node and blocks no binding. What it owes is the
                # text's removal, and the record lists it for the route that removes prose.
                entry = {"file": given, "where": finding["where"],
                         "evidence": finding["evidence"], "cost": finding["cost"]}
                if isinstance(finding.get("node"), str):
                    entry["node"] = finding["node"]
                restated.append(entry)
                continue
            if finding.get("kind") == UNSTATED_FACT:
                unstated.append({"file": given, "where": finding["where"],
                                 "evidence": finding["evidence"], "cost": finding["cost"]})
                continue
            node = finding.get("node")
            if node is None:
                # An unattributed finding holds every node of its file, and a file the trace
                # binds nothing to has none: it would land nowhere, and the record would carry
                # no sign of it. A contradiction names the node it contradicts; over such a
                # file, a fact no node holds is `unstated`, and that is the word owed.
                if not manifest["files"][given]["nodes"]:
                    landing_nowhere.append(
                        f"{given}: a `contradicts` finding naming no node "
                        f"({finding['where']}: {finding['evidence']} — {finding['cost']}) over "
                        f"a file the trace binds nothing to would land on no node and leave the "
                        f"record; a contradiction names the node it contradicts, and over a file "
                        f"the trace binds nothing to a fact no node holds is `unstated`")
                    continue
                tainted.setdefault(given, []).append(finding)
            elif node in batch_nodes or node in adopted:
                against.setdefault(node, []).append((given, finding))
            elif node in {pair["node"] for pair in tier}:
                # A judge may name a node a run decided — it read the file, not that node's text,
                # since a mechanical node reaches no pack. The run is what answers the pair, so
                # the finding does not land on it; what it must not do is vanish behind a sentence
                # saying no file here is bound to the node, which is the opposite of true.
                named_mechanical.append((given, finding))
            elif node in carried_by_node:
                # The same for a node the declared rewrite carried: its judge read the file and
                # not that node's text, and the reproduction is what answered the pair.
                named_rewritten.append((given, finding))
            else:
                out_of_scope.append((given, finding))

    if landing_nowhere:
        for problem in landing_nowhere:
            print(f"cannot fold: {problem}")
        print(f"\n{len(landing_nowhere)} problem(s); each names a subagent to run again with "
              f"its prompt fixed — a finding that would vanish from the record is never folded "
              f"around, and the judge that filed it is the one that says which word it meant.")
        return 1

    read_of = {(given, entry["node"]): entry
               for given, front in returns.items() for entry in front["read"]}
    # A node read beside a file's bindings and answered by name alone is `nowhere` on that file:
    # it counts where the file was judged and never where the fact is held. No pair it names is
    # bound, so nothing below quotes it — the return contract refuses a bound node named there.
    named_nowhere = {(given, node)
                     for given, front in returns.items() for node in front.get("nowhere") or []}

    entries = []
    unheld: list[dict] = []
    for node in sorted(adopted):
        # A file the trace already binds the node to must still hold it, as on any
        # reconciliation; a file it was only read on is ground it may or may not reach —
        # «An adopted node binds the files whose judgment holds its fact and no others» (SPEC-005 R4).
        bound_in = sorted(given for given, meta in manifest["files"].items()
                          if node in meta["nodes"])
        judged_in = sorted(given for given in manifest["files"]
                           if (given, node) in read_of or (given, node) in named_nowhere)
        holders = [given for given in judged_in if (given, node) in read_of
                   and not held_nowhere(read_of[(given, node)]["held_at"])]
        found = against.get(node) or []
        taint = [given for given in bound_in if given in tainted]
        lost = [given for given in bound_in if given not in holders]
        if holders and not found and not taint and not lost:
            how = "\n".join(f"{given}: held at {read_of[(given, node)]['held_at']} — "
                            f"{read_of[(given, node)]['evidence']}" for given in holders)
            entries.append({"node": node, "conforms": True, "how": how,
                            "encoded_at": holders})
            continue
        if not holders and not found and not taint and not lost:
            # Nothing was found against it and nothing holds it: the answer is about the node,
            # not about any pair, so it is listed apart and claims no file — a pair listed per
            # file would read as an open finding on every file of the set.
            unheld.append({"node": node,
                           "how": f"read on {len(judged_in)} file(s), and every judge answered "
                                  f"`nowhere`: no file of the set holds this fact"})
            continue
        parts = [f"{given}, {finding['where']}: {finding['evidence']} — {finding['cost']}"
                 for given, finding in found]
        if not holders:
            parts.append("no file of the set holds this fact beside what was found against it")
        if lost and not found:
            still = [given for given in bound_in if given in holders]
            if still:
                parts.append(f"the fact left part of its ground: still held in "
                             f"{', '.join(holders)}, each pair of which is bound, and "
                             f"{', '.join(lost)} is bound to this node and no longer holds it — "
                             f"{RELEASE_OWED}")
            else:
                parts.append(f"{', '.join(lost)} is bound to this node and no longer holds "
                             f"its fact")
        parts += [f"{given} returned a finding naming no node ({finding['where']}: "
                  f"{finding['evidence']} — {finding['cost']}), and an unattributed finding "
                  f"holds every node of that file its judge was handed"
                  for given in taint for finding in tainted[given]]
        # Every file the trace binds the node to is named, holder or not: a bound pair the
        # record does not answer is one the bind cannot account for, and a holder left out
        # would reach no node of the record at all.
        entry = {"node": node, "conforms": False, "how": "\n".join(parts),
                 "observed_at": sorted({given for given, _ in found} | set(bound_in))}
        if holders and lost and not found and not taint:
            entry["encoded_at"] = holders
        entries.append(entry)
    outcomes = step_outcomes(captured) if captured is not None else {}
    run_named = captured.get("run") if captured is not None else None

    def carried_how(files_carried: list[str]) -> str:
        """What answered a node's carried pairs, said beside whatever answered the rest."""
        return (f"{', '.join(files_carried)}: carried by the declared rewrite — the text the "
                f"binding pinned, rewritten, is the file as it stands, and {run_named} passed "
                f"{', '.join(f'`{s}`' for s in rewrite_steps)}. No judge read "
                f"{'this pair' if len(files_carried) == 1 else 'these pairs'}")

    for node in sorted(batch_nodes - adopted):
        bound_in = sorted(given for given, meta in manifest["files"].items()
                          if node in meta["nodes"])
        holders = [given for given in bound_in
                   if not held_nowhere(read_of[(given, node)]["held_at"])]
        found = against.get(node) or []
        taint = [given for given in bound_in if given in tainted]
        # A pair the declared rewrite carried holds the fact its binding was stamped over, so it
        # sits among the holders, and a finding against the node holds it back like any other.
        rewritten_here = sorted(carried_by_node.get(node) or [])
        if not found and not taint and holders == bound_in:
            how = "\n".join(f"{given}: held at {read_of[(given, node)]['held_at']} — "
                            f"{read_of[(given, node)]['evidence']}" for given in holders)
            if rewritten_here:
                how += "\n" + carried_how(rewritten_here)
            entries.append({"node": node, "conforms": True, "how": how,
                            "encoded_at": sorted(holders + rewritten_here)})
            continue
        parts = []
        collateral = False
        if found:
            parts += [f"{given}, {finding['where']}: {finding['evidence']} — {finding['cost']}"
                      for given, finding in found]
        left = [given for given in bound_in if given not in holders]
        still_held = sorted(holders + rewritten_here)
        if left and not found:
            said = "; ".join(f"{given} read `{read_of[(given, node)]['held_at']}` — "
                             f"{read_of[(given, node)]['evidence']}" for given in left)
            if still_held:
                parts.append(f"the fact left part of its ground: still held in "
                             f"{', '.join(still_held)}, each pair of which is bound, and {said} — "
                             f"{RELEASE_OWED}")
            else:
                parts.append(f"no named file holds this fact now: {said}")
        if taint:
            parts += [f"{given} returned a finding naming no node ({finding['where']}: "
                      f"{finding['evidence']} — {finding['cost']}), and an unattributed finding "
                      f"holds every node of that file its judge was handed"
                      for given in taint for finding in tainted[given]]
            collateral = not found and holders == bound_in
        if rewritten_here:
            parts.append(carried_how(rewritten_here)
                         + ("; bound beside the holders" if left and not found and not taint
                            else "; held back with the node"))
        entry = {"node": node, "conforms": False, "how": "\n".join(parts),
                 "observed_at": sorted(bound_in + rewritten_here)}
        if collateral:
            entry["collateral"] = True
        if still_held and left and not found and not taint:
            # A pair is answered by its own file's judgment: a sibling that stopped holding the
            # fact is that sibling's open pair, and blocking the holders on it would leave pairs
            # a judgment cleared reported as drift by every later check.
            entry["encoded_at"] = still_held
        entries.append(entry)

    # The mechanical tier's own entries, written from the run and from nothing else. A node here
    # was handed no judge, so there is no reading to fold: what the step's outcome says is the
    # whole answer, and it is said per step because a run that stopped at a failure never
    # attempted what came after it.
    by_run: dict[str, list[dict]] = {}
    for pair in tier:
        by_run.setdefault(pair["node"], []).append(pair)
    for node, pairs in sorted(by_run.items()):
        # Every step the registry named for this node, and every one of them has to have passed:
        # a registry naming two is saying each decides a part, so one green beside one red leaves
        # the constraint half answered, which is not answered.
        step_names = list(dict.fromkeys(s for pair in pairs for s in pair.get("steps") or []))
        what = ("a certified test decides this node" if pairs[0]["decided_by"] == DECIDED_BY_TEST
                else "a registry step decides this constraint")
        where = sorted(pair["file"] for pair in pairs)
        rewritten_here = sorted(carried_by_node.get(node) or []) if node not in batch_nodes \
            else []
        beside = f"\n{carried_how(rewritten_here)}" if rewritten_here else ""
        ran = [(name, outcomes.get(name, {})) for name in step_names]
        short = [(name, o) for name, o in ran if o.get("outcome") != "passed"]
        said = ", ".join(f"`{name}` {o.get('outcome')}"
                         + (f" (exit {o.get('exit_code')})" if o.get("exit_code") is not None
                            else "")
                         + f" over {o.get('command')}" for name, o in ran)
        if not short:
            answered = {
                "node": node, "conforms": True,
                "how": f"{what}, and every step the registry named for it passed over the tree as "
                       f"these files stand — {run_named}: {said}. No judge read this pair, and "
                       f"the run is the whole of what answered it" + beside,
                "encoded_at": sorted(where + rewritten_here)}
        else:
            answered = {
                "node": node, "conforms": False,
                "how": f"{what}, and {'a step' if len(short) == 1 else 'steps'} the registry "
                       f"named for it did not pass — {run_named}: {said}. The run is the answer, "
                       f"and what each step printed is in the run's own log"
                       + ("; the constraint is answered only where every step the registry named "
                          "for it passes" if len(step_names) > 1 else "") + beside,
                "observed_at": sorted(where + rewritten_here)}
        judged_entry = next((entry for entry in entries if entry["node"] == node), None)
        if judged_entry is None:
            entries.append(answered)
        else:
            entries[entries.index(judged_entry)] = run_beside_judge(judged_entry, answered)

    # A node every pair of which in this set the declared rewrite carried: the reproduction and
    # the run are the whole of what answered it, and it binds the files they answered for.
    for node in sorted(set(carried_by_node) - batch_nodes - set(by_run)):
        entries.append({"node": node, "conforms": True,
                        "how": carried_how(sorted(carried_by_node[node])),
                        "encoded_at": sorted(carried_by_node[node])})

    # A certification lands on a node only where the auditor answered `covered` and the node's own
    # reading cleared it. Anything else is said in the notes and writes nothing: a certification
    # is a claim about what decides a binding, and a binding the judgment refused has none.
    certification_notes: list[str] = []
    by_node = {entry["node"]: entry for entry in entries}
    for ask in manifest.get("certify") or []:
        node_id = ask["node"]
        answer = certified_returns[node_id]
        entry = by_node.get(node_id)
        if entry is None:
            certification_notes.append(
                f"Certification of {node_id} was asked and the node was judged over no named "
                f"file; nothing here carries it.")
            continue
        if answer["state"] != "covered":
            # Said structurally as well as in prose: `--bind-record` releases a standing
            # certification on this node, which the note below would otherwise only claim. The
            # remainder rides the same entry: whether a test could close what is left is a fact
            # about the node, and `--owed` lists the testable ones as the work a test closes.
            remainder = answer.get("remainder")
            if entry["conforms"]:
                entry["decided_by"] = "reading"
                if remainder is not None:
                    entry["remainder"] = remainder
                    entry["remainder_why"] = answer["remainder_why"]
                # The refusal is pinned at what was read: the node's digest and each offered
                # proof's, as the staging took them. A later staging compares a pair to this
                # and names this record where nothing moved; the judgment itself is not reused.
                node_digest = (manifest.get("node_digests") or {}).get(node_id)
                if isinstance(node_digest, str) and "proof_digests" in ask:
                    entry["read_at"] = {"node": node_digest, "proof": ask["proof_digests"]}
            said_remainder = "" if remainder is None else (
                f" The remainder is {remainder}: {answer['remainder_why']}.")
            certification_notes.append(
                f"Certification of {node_id} did not hold: the auditor answered `{answer['state']}` "
                f"— {answer.get('why', '')}. The node is decided by reading, and a certification "
                f"standing on it from an earlier reconciliation is released by the bind."
                + said_remainder)
            continue
        if not entry["conforms"]:
            certification_notes.append(
                f"Certification of {node_id} held ({', '.join(t['file'] for t in answer['tests'])} "
                f"would fail if the fact stopped holding) and is not written: the judgment did not "
                f"clear the node, and a test-decided binding rests on a reading that did.")
            continue
        entry["decided_by"] = DECIDED_BY_TEST
        entry["step"] = ask["step"]
        # What is pinned is what the auditor cited, never the whole set the person offered. A file
        # offered and not cited bears on nothing the certification rests on, and pinning it would
        # make an edit to it lapse a certification no reading of it supported.
        entry["proof"] = sorted({test["file"] for test in answer["tests"]})
        certification_notes.append(
            f"Certified {node_id} as decided by step `{ask['step']}`: "
            + "; ".join(f"{t['file']}" + (f" ({t['name']})" if t.get("name") else "")
                        for t in answer["tests"])
            + " would fail if the fact stopped holding.")

    notes = [f"Judged by {len(returns)} subagent(s), one per file; folded mechanically by "
             f"trace.py --fold from the returns under {RECONCILE_DIR}/{manifest['slug']}.returns/."]
    if tier:
        notes.append(
            f"{len(tier)} pair(s) over {len(by_run)} node(s) were decided by {run_named} rather "
            f"than by a judge — a registry step decides the constraint, or a certified test "
            f"decides the node — with step(s) {', '.join(sorted(steps_named))}. No subagent read "
            f"them; the run's own log is the evidence, and it sits beside these returns.")
    if carried:
        rewritten_proofs = manifest.get("rewritten_proofs") or []
        notes.append(
            f"{len(carried)} pair(s) over {len({pair['file'] for pair in carried})} file(s) were "
            f"carried by the declared rewrite rather than read by a judge: the text each binding "
            f"pinned, recovered from git at the commit listed under `rewritten`, rewritten, is the "
            f"file as it stands, and {run_named} passed "
            f"{', '.join(f'`{s}`' for s in rewrite_steps)}. That the rewrite changes no behavior "
            f"is the declaration's claim, not a judgment's"
            + (f"; {len(rewritten_proofs)} certified test(s) of theirs were reproduced by the same "
               f"rewrite, and their certifications are carried." if rewritten_proofs else "."))
    notes += certification_notes
    if manifest.get("audit"):
        notes.append("Staged as an audit: the source did not drift — every pair the trace held "
                     "for these files was re-judged deliberately, standing claims included.")
    if manifest.get("adopt"):
        notes.append(f"Staged as an adoption of source no delivery wrote: "
                     f"{len(adopted)} candidate node(s) were read on every file, and each "
                     f"cleared one is bound to the files whose judgment holds its fact"
                     + (f"; {len(manifest.get('outside') or [])} file(s) were kept outside the "
                        f"judgment, listed under `outside`." if manifest.get("outside") else "."))
    if manifest.get("review"):
        bound_here = manifest.get("candidates") or {}
        read_also = [node for node in manifest.get("also") or [] if node not in bound_here]
        notes.append("Staged by a review over files a delivery wrote: every pair a delivery "
                     "or a hand stamped was judged, and a pair was omitted only where a "
                     "reconciliation's judgment had cleared it at these very bytes"
                     + (f"; the plan's node(s) {', '.join(read_also)} were in the candidate "
                        f"index and in no pack, opened by a judge where a fact pointed to one, "
                        f"and bound from nowhere here — a binding this record writes is one the "
                        f"trace already held."
                        if read_also else "."))
    if manifest.get("named"):
        notes.append(f"Node(s) named as written since the bind joined the candidate index and were "
                     f"bound from nowhere here: {', '.join(manifest['named'])}.")
    if isinstance(premise.get("notes"), str) and premise["notes"].strip():
        notes.insert(0, premise["notes"].strip())
    for given, finding in out_of_scope:
        notes.append(f"A finding in {given} names {finding['node']}, which no file of this set "
                     f"is bound to: {finding['where']}: {finding['evidence']} — "
                     f"{finding['cost']}. It blocks nothing here; it is owed a route of its own.")
    for given, finding in named_mechanical:
        notes.append(f"A finding in {given} names {finding['node']}, which this set is bound to "
                     f"and a run decided rather than a judge: {finding['where']}: "
                     f"{finding['evidence']} — {finding['cost']}. The judge that filed it was "
                     f"handed the file and not that node's text, and the step's own outcome is "
                     f"what answered the pair — so it does not land on the node. It is owed a "
                     f"reading of its own, and a reconciliation that names this file without the "
                     f"node in its mechanical tier is what gives it one.")
    for given, finding in named_rewritten:
        notes.append(f"A finding in {given} names {finding['node']}, which this set is bound to "
                     f"and the declared rewrite carried rather than a judge: {finding['where']}: "
                     f"{finding['evidence']} — {finding['cost']}. The judge that filed it was "
                     f"handed the file and not that node's text, so it does not land on the node. "
                     f"It is owed a reading of its own, and a reconciliation that names this file "
                     f"without the rewrite is what gives it one.")
    for entry in manifest["orphaned"]:
        notes.append(f"{entry['node']} is bound to {entry['file']} and the specification no "
                     f"longer holds it; no judge was handed it, and --prune is its route.")
    opened_count = sum(len(front.get("candidates_opened") or []) for front in returns.values())
    with_any = sum(1 for front in returns.values() if front.get("candidates_opened"))
    notes.append(f"Candidates: {opened_count} opened across {with_any} of {len(returns)} "
                 f"subagent(s); each return lists its own under `candidates_opened`.")
    if unstated:
        notes.append(f"Unstated: {len(unstated)} fact(s) the source states that no node holds, "
                     f"over {len({e['file'] for e in unstated})} file(s), listed under "
                     f"`unstated`. They block no binding here and no rebind closes them — the "
                     f"route is the analysis that gives each fact a node.")
    if restated:
        notes.append(f"Restates: {len(restated)} place(s) where text in the source restates a "
                     f"node's fact the code holds, over {len({e['file'] for e in restated})} "
                     f"file(s), listed under `restates`. The pair conforms, so none blocks a "
                     f"binding — the route is removing the text, and reconciling the file after.")

    front = {"contract_version": RECORD_VERSION,
             "title": premise["title"],
             "summary": premise["summary"],
             **{field: premise[field] for field in ("said", "delivered") if field in premise},
             "target": premise["target"],
             "files": [{"path": path, "change": named[path]} for path in sorted(every_named)],
             "nodes": entries}
    if unstated:
        front["unstated"] = sorted(unstated, key=lambda e: (e["file"], e["where"]))
    if restated:
        front["restates"] = sorted(restated, key=lambda e: (e["file"], e["where"]))
    claimed = {path for entry in entries
               for path in (entry.get("encoded_at") or []) + (entry.get("observed_at") or [])}
    unbound_now = [given for given in manifest["unbound"] if given not in claimed]
    if unbound_now:
        front["unbound"] = unbound_now
    if manifest.get("adopt"):
        front["adopted"] = True
        if manifest.get("outside"):
            front["outside"] = manifest["outside"]
        if unheld:
            front["unheld"] = unheld
    if carried:
        front["rewritten"] = {**{field: manifest["rewrite"][field] for field in REWRITE_FIELDS},
                              "run": run_named,
                              "pairs": [{"node": pair["node"], "file": pair["file"],
                                         "pinned_at": pair["pinned_at"]} for pair in carried]}
        if manifest.get("rewritten_proofs"):
            front["rewritten"]["proofs"] = manifest["rewritten_proofs"]
    if manifest["omitted"]:
        front["pairs_omitted"] = manifest["omitted"]
    front["notes"] = "\n".join(notes)

    schema = json.loads(RECONCILE_CONTRACT.read_text(encoding="utf-8"))
    held = [f"{'/'.join(str(part) for part in error.path) or 'record'}: {error.message}"
            for error in Draft202012Validator(schema).iter_errors(front)]
    if not held:
        held = accounted(front)
    if held:
        for problem in sorted(set(held)):
            print(f"cannot fold: {problem}")
        print(f"\n{len(set(held))} problem(s) in what the fold composed; this is a defect in the "
              f"staging, the premise or the fold itself, never in a judgment, and nothing was "
              f"written.")
        return 1

    if record_out.parent.name != RECONCILE_DIR:
        print(f"cannot run: {record_out} does not sit under {RECONCILE_DIR}/; the record lives "
              f"where the trace it justifies lives", file=sys.stderr)
        return CANNOT_RUN
    if record_out.exists():
        print(f"cannot run: {record_out} already exists; a slug is one reconciliation's name",
              file=sys.stderr)
        return CANNOT_RUN
    text = yaml.safe_dump(front, sort_keys=False, allow_unicode=True, width=100)
    record_out.write_text(
        f"---\n{text}---\n\n## Folded\nThis record was folded by `trace.py --fold` from the "
        f"subagent returns under `{RECONCILE_DIR}/{manifest['slug']}.returns/`, which are the "
        f"evidence behind every entry above.\n", encoding="utf-8")

    cleared = sum(1 for entry in entries if entry["conforms"])
    blocked = [entry for entry in entries if not entry["conforms"]]
    marks = sum(1 for entry in blocked if entry.get("collateral"))
    print(f"folded {record_out.name}: {cleared} node(s) cleared, {len(blocked)} not — "
          f"{marks} of those collateral, blocked only by an unattributed sibling finding — "
          f"{len(manifest['omitted'])} pair(s) omitted as current and unowed"
          + (f"; {len(carried)} pair(s) carried by the declared rewrite, listed under `rewritten`"
             if carried else "")
          + (f"; {len(unheld)} candidate(s) no file of the set holds, listed under `unheld`"
             if unheld else ""))
    print(f"  next: trace.py --reconciliation {record_out}")
    return 0


def unaccounted(record: Path, declared: dict, nodes: dict[str, dict],
                offset: Path) -> list[str]:
    """Every node the trace binds to a file this reconciliation names and the record says nothing
    about. Empty for a record that accounts for all of them, and for any record this does not apply
    to.

    `reconciliation.json` defines the node set as "every specification node the trace binds to a
    named file", and the skill that writes one says it in as many words — "what you keep is every
    node those findings name, and never a subset … reconciling a file against the part of the
    specification that happens to agree with it is the failure this whole route exists to prevent".
    Without this check, nothing holds a record to it: a record naming a file and answering for one
    of the two nodes bound to it would rebind that one and leave the other asserting a link nobody
    re-read, while reading exactly like a complete reconciliation.

    An orphaned binding is excluded. Its node is gone from the specification, no bind can repair it
    and `--prune` is the only thing that clears it, so demanding an answer for it would refuse a
    record over ground the route explicitly hands elsewhere.

    This is the one place this script reads a record as a reconciliation rather than as two field
    names. It is not a second opinion about somebody else's contract: `schemas/reconciliation.json`
    is trace.py's own, and `--reconciliation` is where it is enforced."""
    front = as_reconciliation(record)
    if front is None:
        return []

    named = {entry["path"] for entry in front.get("files") or []
             if isinstance(entry, dict) and isinstance(entry.get("path"), str)}
    if not named:
        return []
    # The record spells its paths from the target source root; the trace spells them from its own
    # directory. Compare in the trace's spelling, the way a bind writes them.
    anchored = named if str(offset) == "." else {(offset / p).as_posix() for p in named}

    # A pair the record declares omitted is not unanswered — it points at the judgment an earlier
    # bind already stamped over these exact bytes. The declaration is form; whether each pair
    # really is current and unowed is `omitted_problems`, checked live at bind time.
    omitted = {(entry["node"], entry["file"]) for entry in front.get("pairs_omitted") or []
               if isinstance(entry, dict)
               and isinstance(entry.get("node"), str) and isinstance(entry.get("file"), str)}
    # Pair by pair, not node by node: a record answering one node over one of its two named
    # files, silent on the other, reads exactly like a complete one at node granularity — and
    # `--bind-record` writes by union, so the silent pair's stale claim would simply stand.
    answered_pairs = {(entry["node"], path) for entry in front.get("nodes") or []
                      if isinstance(entry, dict) and isinstance(entry.get("node"), str)
                      for path in ((entry.get("encoded_at") or []) + (entry.get("observed_at") or []))
                      if isinstance(path, str)}
    given_of = {(p if str(offset) == "." else (offset / p).as_posix()): p for p in named}
    problems = []
    for entry in declared.get("bindings") or []:
        node_id = entry.get("node")
        if not isinstance(node_id, str) or node_id not in nodes:
            continue
        for held in entry.get("files") or []:
            if not isinstance(held, dict) or held.get("path") not in anchored:
                continue
            given = given_of[held["path"]]
            if (node_id, given) in answered_pairs or (node_id, given) in omitted:
                continue
            problems.append(
                f"{node_id} is bound to {held['path']}, which this record names, and the "
                f"record answers for the pair nowhere; a reconciliation reads every node a named "
                f"file answers to, never the subset that happened to agree — a pair whose "
                f"binding is current and unowed may be omitted, said under `pairs_omitted`")
    return sorted(problems)


def omitted_problems(record: Path, declared: dict, home: Path,
                     offset: Path, nodes: dict[str, dict] | None = None) -> list[str]:
    """Every `pairs_omitted` entry whose claim does not hold at this moment. The record's list is
    a declaration; this is the authority, recomputed at bind time, because an omission is a
    judgment borrowed from an earlier bind and the borrowing only stands while both halves do:
    the binding still computes at the file's content — the pair was judged over these exact
    bytes — and no reconciliation record holds an open finding against it. A pair that fails
    either half was owed a judge, and binding around it would stamp a claim nobody re-read."""
    front = as_reconciliation(record)
    if front is None:
        return []
    listed = front.get("pairs_omitted") or []
    if not listed:
        return []

    bound: dict[tuple[str, str], str] = {}
    judged_pairs: set[tuple[str, str]] = set()
    node_pin: dict[tuple[str, str], str | None] = {}
    for entry in declared.get("bindings") or []:
        for held in entry.get("files") or []:
            if isinstance(held, dict) and isinstance(held.get("path"), str):
                bound[(entry.get("node"), held["path"])] = held.get("digest")
                node_pin[(entry.get("node"), held["path"])] = stamped_against(entry, held)
                if held.get(JUDGED) is True:
                    judged_pairs.add((entry.get("node"), held["path"]))

    owed_pairs = open_owed(home)
    problems = []
    for entry in listed:
        if not isinstance(entry, dict):
            continue
        node_id, given = entry.get("node"), entry.get("file")
        if not isinstance(node_id, str) or not isinstance(given, str):
            continue
        stored = given if str(offset) == "." else (offset / given).as_posix()
        pinned = bound.get((node_id, stored))
        if pinned is None:
            problems.append(f"pairs_omitted: nothing binds {node_id} to {stored}; a pair can "
                            f"only be omitted where a binding holds the judgment being pointed at")
            continue
        source = home / stored
        if not source.is_file() or spec.digest_of(source) != pinned:
            problems.append(f"pairs_omitted: {node_id} over {stored} is stale — the file moved "
                            f"since the binding was stamped, so the judgment the omission points "
                            f"at was over different bytes; the pair was owed a judge")
            continue
        if nodes is not None and node_pin.get((node_id, stored)) != (nodes.get(node_id) or {}).get("digest"):
            problems.append(f"pairs_omitted: {node_id} over {stored} is stale on the node's own "
                            f"side — its text moved since the binding was stamped, so the "
                            f"judgment the omission points at was over a different sentence; the "
                            f"pair was owed a judge")
            continue
        if (node_id, stored) in owed_pairs:
            problems.append(f"pairs_omitted: {node_id} over {stored} carries an open finding in "
                            f"the reconciliation corpus; a bind already covered its only symptom "
                            f"once, and omitting it here would do it again")
            continue
        if entry.get("reason") == CLEARED_BY_JUDGMENT and (node_id, stored) not in judged_pairs:
            problems.append(f"pairs_omitted: {node_id} over {stored} was omitted as cleared by a "
                            f"judgment, and the binding no longer says a judgment cleared it — a "
                            f"bind since stamped it from a delivery or by hand; the pair was owed "
                            f"a judge")
    return sorted(problems)


def staged_problems(workspace: Path, target: Path,
                    nodes: dict[str, dict]) -> tuple[list[str], str | None]:
    """Every staged file and every pinned node the workspace's manifest holds at a digest other
    than what stands now — or the reason the manifest could not be read.

    A bind stamps what a judge read, and the manifest is where the staging recorded what that
    was: the digest of each file it handed a judge and of each node it pinned. The fold held
    both at its own moment; between the fold and the bind the interval is open, and this is
    what closes it. A file or a node that moved in it is one the judgment never saw, and a bind
    over it would stamp a claim nobody read."""
    manifest_path = workspace / MANIFEST_FILE
    if not manifest_path.is_file():
        return [], f"{manifest_path} does not exist; --stage is what writes it"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as broken:
        return [], f"{manifest_path} does not parse: {broken}"
    if not isinstance(manifest, dict):
        return [], f"{manifest_path} holds a {type(manifest).__name__}, not a manifest"
    problems = []
    for given, digest in sorted((manifest.get("digests") or {}).items()):
        if not (target / given).is_file() or spec.digest_of(target / given) != digest:
            problems.append(f"{given} changed since the staging read it, so the judgment this "
                            f"record carries was over different bytes; the route is a fresh "
                            f"invocation under a new slug, never a bind around the judgment")
    for node_id, digest in sorted((manifest.get("node_digests") or {}).items()):
        if (nodes.get(node_id) or {}).get("digest") != digest:
            problems.append(f"{node_id} moved in the specification since the staging read it, "
                            f"so the judgment this record carries was over a different "
                            f"sentence; the route is a fresh invocation under a new slug, which "
                            f"reads the node as it now stands")
    return problems, None


def rewritten_of(record: Path, offset: str) -> tuple[dict | None, set[tuple[str, str]],
                                                    dict[str, set[str]]]:
    """A reconciliation record's `rewritten`, with its carried pairs and its carried proofs per
    node — every path spelled as the trace stores it. Nothing where the record carries none."""
    front = as_reconciliation(record)
    rewritten = front.get("rewritten") if front is not None else None
    if not isinstance(rewritten, dict):
        return None, set(), {}

    def stored(given: str) -> str:
        return given if offset in (".", "") else f"{offset}/{given}"

    pairs = {(pair["node"], stored(pair["file"])) for pair in rewritten.get("pairs") or []
             if isinstance(pair, dict) and isinstance(pair.get("node"), str)
             and isinstance(pair.get("file"), str)}
    proofs: dict[str, set[str]] = {}
    for proof in rewritten.get("proofs") or []:
        if isinstance(proof, dict) and isinstance(proof.get("node"), str) \
                and isinstance(proof.get("file"), str):
            proofs.setdefault(proof["node"], set()).add(stored(proof["file"]))
    return rewritten, pairs, proofs


def rewrite_problems(rewritten: dict, declared: dict, home: Path, offset: str) -> list[str]:
    """Every carried pair and carried proof whose reproduction no longer holds, recomputed now.

    The record says which commit held each pinned text; this reads it again and asks the two
    questions the staging asked — is it the text the binding pinned, and is the declared rewrite
    of it the file as it stands. A file edited after the fold is one the rewrite no longer
    reproduces, and a bind over it would stamp bytes nobody showed were only rewritten. A pin
    already restamped to the bytes on disk is this same record bound once before, and holds."""
    try:
        compiled = re.compile(rewritten["pattern"])
        compiled.sub(rewritten["replacement"], "")
    except (re.error, KeyError, TypeError) as broken:
        return [f"rewritten: the declared rewrite does not compile: {broken}"]
    rewrite = {"compiled": compiled, "replacement": rewritten["replacement"]}
    pins: dict[tuple[str, str], str] = {}
    for entry in declared.get("bindings") or []:
        for held in entry.get("files") or []:
            pins[(entry["node"], held["path"])] = held["digest"]
        for held in entry.get("proof") or []:
            pins[(entry["node"], held["path"])] = held["digest"]
    owed_pairs = open_owed(home)
    problems = []
    for kind, listed in (("pair", rewritten.get("pairs") or []),
                         ("proof", rewritten.get("proofs") or [])):
        for pair in listed:
            node_id, given, commit = pair["node"], pair["file"], pair["pinned_at"]
            at = given if offset in (".", "") else f"{offset}/{given}"
            label = f"rewritten {kind} {node_id} over {given}"
            pin = pins.get((node_id, at))
            source = home / at
            if kind == "pair" and (node_id, at) in owed_pairs:
                problems.append(f"{label}: an open finding stands against the pair in the "
                                f"reconciliation corpus, and the rewritten text is the text it "
                                f"was found in; the pair is owed a judge")
                continue
            if pin is None:
                problems.append(f"{label}: the trace pins no such {kind}, so there is no pinned "
                                f"text the rewrite could have reproduced")
                continue
            if not source.is_file():
                problems.append(f"{label}: the tree no longer holds the file")
                continue
            current = source.read_bytes()
            shown = subprocess.run(["git", "-C", str(home), "show", f"{commit}:./{at}"],
                                   capture_output=True)
            if shown.returncode != 0:
                problems.append(f"{label}: git holds no such file at {commit}")
                continue
            current_digest = "sha256:" + hashlib.sha256(current).hexdigest()
            if pin != current_digest and \
                    "sha256:" + hashlib.sha256(shown.stdout).hexdigest() != pin:
                problems.append(f"{label}: the text at {commit} is not the text the binding "
                                f"pinned, so its rewrite says nothing about what was stamped")
            elif not rewrites_to(rewrite, shown.stdout, current):
                problems.append(f"{label}: the declared rewrite of the text at {commit} is no "
                                f"longer the file as it stands; the route is a fresh "
                                f"invocation under a new slug, never a bind around it")
    return problems


def restamped_certification(declared: dict, node_id: str, home: Path,
                            carried_proof: set[str]) -> tuple[dict | None, str | None]:
    """The node's standing certification with each moved test restamped, where the declared rewrite
    reproduced every one of them — and the receipt that says so. Nothing where a moved test is
    one the rewrite did not reproduce: the certification then stays as it stood."""
    existing = next((entry for entry in declared.get("bindings") or []
                     if entry.get("node") == node_id), None)
    if existing is None or existing.get("decided_by") != DECIDED_BY_TEST:
        return None, None
    moved = [held["path"] for held in existing.get("proof") or []
             if not (home / held["path"]).is_file()
             or spec.digest_of(home / held["path"]) != held["digest"]]
    if not moved or not set(moved) <= carried_proof:
        return None, None
    proof = [{"path": held["path"], "digest": spec.digest_of(home / held["path"])}
             for held in existing.get("proof") or []]
    return ({"step": existing["step"], "proof": proof},
            f"  {node_id} stays decided by step `{existing['step']}`: the declared rewrite "
            f"reproduces {', '.join(moved)} from the text the certification pinned, and each "
            f"test's digest is restamped")


def task_runs(record: Path) -> list[tuple[str, dict]]:
    """The runs the task's implementation and proof records point at, each with its captured
    record, for an implementation or proof record at `<root>/<kind>/<epic>/<slug>.md`; none for any
    other record."""
    kind_dir = record.resolve().parent.parent
    if kind_dir.name not in ("implementation", "proof"):
        return []
    root = kind_dir.parent
    within = record.resolve().relative_to(kind_dir)
    runs, seen = [], set()
    for kind in ("implementation", "proof"):
        front, _ = frontmatter_of(root / kind / within)
        where = (front or {}).get("run")
        if not isinstance(where, str) or Path(where).is_absolute() or where in seen:
            continue
        seen.add(where)
        try:
            captured = json.loads((root / where / "run.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(captured, dict):
            runs.append((where, captured))
    return runs


def git_out(home: Path, *args: str) -> str | None:
    done = subprocess.run(["git", "-C", str(home), *args], capture_output=True, text=True,
                          check=False)
    return done.stdout.strip() if done.returncode == 0 else None


def saw(tree: dict, home: Path, name: str, digest: str) -> bool:
    """Whether the run that left `tree` saw the file's bytes as they are now. The path is read as
    the trace spells it, from the toplevel, and git is asked here: a run captured in a worktree of
    this repository spells its paths the same way and its `HEAD` is a commit this repository
    holds."""
    changed = tree.get("changed") if isinstance(tree.get("changed"), dict) else {}
    if name in changed:
        return changed[name] == digest
    head = tree.get("head")
    if not isinstance(head, str):
        return False
    held = git_out(home, "rev-parse", "-q", "--verify", f"{head}:{name}")
    now = git_out(home, "hash-object", f"--path={name}", str(home / name))
    return held is not None and held == now


def run_tree_problems(record: Path, home: Path,
                      folded: list[tuple[str, list[dict], dict | None]]) -> tuple[list[str], list[str]]:
    """The files a record binds whose bytes no run of its task saw, refused, and the receipt for
    runs that carry no tree."""
    runs = task_runs(record)
    if not runs:
        return [], []
    trees = [(where, captured["tree"]) for where, captured in runs
             if isinstance(captured.get("tree"), dict)]
    untreed = [where for where, captured in runs if not isinstance(captured.get("tree"), dict)]
    receipt = []
    if untreed:
        receipt.append(f"  {', '.join(untreed)} recorded no tree, so the files bound from "
                       f"{record.name} were not held to what {'it' if len(untreed) == 1 else 'they'}"
                       f" saw; a run captured by this version records one")
    if not trees:
        return [], receipt
    names = ", ".join(where for where, _ in trees)
    found, checked = [], set()
    for _, traced, _ in folded:
        for entry in traced:
            if entry["path"] in checked:
                continue
            checked.add(entry["path"])
            if not any(saw(tree, home, entry["path"], entry["digest"]) for _, tree in trees):
                found.append(f"{entry['path']}: its bytes are not what {names} saw — it changed "
                             f"after every run the task's records point at; capture a run of the "
                             f"tree as it stands with `bin/run.py --next` and point the record at "
                             f"it, or restore the file")
    return found, receipt


def bind_record(target: Path, spec_root: Path, record: Path, replace: bool = False,
                workspace: Path | None = None) -> int:
    """Every binding one implementation record states, written as one act.

    Bound one node at a time, a record pays a full specification validation and a full
    read-and-rewrite of the trace per node. Here they are paid once, and the whole of it is
    refused before anything is written:
    a delivery half bound describes a link nobody made, and the file it would leave behind reads
    exactly like a complete one.

    Refused means over form. What a reconciliation's judgment held back is a different thing and
    is not refused here: those nodes carry no `encoded_at`, the rest are written, and `left_owed()`
    is what keeps the partial act legible.

    Given the staging's workspace, refused also means over time: a staged file or a pinned node
    that moved since the staging read it refuses the record whole, because the bind stamps
    what a judge read and the workspace is the record of what that was. An implementation
    record has no workspace, and without one each file is read fresh."""
    if not target.is_dir():
        print(f"cannot run: {target} is not a directory", file=sys.stderr)
        return CANNOT_RUN
    if not spec_root.is_dir():
        print(f"cannot run: {spec_root} is not a directory", file=sys.stderr)
        return CANNOT_RUN

    pairs, problems = encoded_in(record)
    for problem in problems:
        print(f"cannot run: {problem}", file=sys.stderr)
    if problems:
        return CANNOT_RUN
    if not pairs:
        print(f"nothing to bind: {record} names no node with `encoded_at`; a node the record "
              f"answers only by `how` reached no file, and a bind with none is refused")
        return 0

    nodes, status = sound_specification(spec_root)
    if nodes is None:
        return status

    home = home_of(target)
    certifications = certified_in(record)
    declared_steps = registry_steps(home, offset_of(target, home))
    refusals, folded = [], []
    # A reconciliation's bind stamps what a judgment read, and says so per file: `judged` is what
    # lets a later review borrow that reading instead of buying it twice. An implementation
    # record's bind stamps what a delivery wrote, which nobody has read against the node yet, so
    # its entries carry no `judged` — and replacing an entry by path is what clears one.
    judged_here = as_reconciliation(record) is not None
    if workspace is not None:
        stale_since_staging, cannot = staged_problems(workspace, target, nodes)
        if cannot is not None:
            print(f"cannot run: {cannot}", file=sys.stderr)
            return CANNOT_RUN
        refusals += stale_since_staging
    for node_id, files in pairs:
        if node_id not in nodes:
            refusals.append(f"{spec_root} holds no node {node_id}, which {record.name} says the "
                            f"source encodes")
            continue
        traced, missing = traced_files_of(target, home, files)
        refusals += [f"{node_id}: {problem}" for problem in missing]
        # A certification's proof is pinned the way the files are, read now, and a proof that is
        # not there refuses the record whole: a binding naming a test nobody can open decides
        # nothing.
        certification = None
        if node_id in certifications:
            proof, absent = traced_files_of(target, home, certifications[node_id]["proof"])
            refusals += [f"{node_id}: proof {problem}" for problem in absent]
            # Symmetric with `--stage --certify`, which refuses the same string. A binding naming
            # a step the registry does not declare names one nothing can run, and every later
            # form would read it as decided by a run that can never happen.
            named_step = certifications[node_id]["step"]
            if declared_steps is not None and named_step not in declared_steps:
                refusals.append(
                    f"{node_id}: the record certifies it as decided by the step `{named_step}`, "
                    f"which {project.PROJECT_FILE}'s registry for this target does not declare"
                    + (f"; it declares {', '.join(sorted(declared_steps))}" if declared_steps
                       else " — it declares none"))
            elif not absent:
                certification = {"step": named_step, "proof": proof}
        if not missing and (node_id not in certifications or certification is not None):
            if judged_here:
                traced = [{**entry, JUDGED: True} for entry in traced]
            folded.append((node_id, traced, certification))

    tree_receipt = []
    if not judged_here:
        stale_since_run, tree_receipt = run_tree_problems(record, home, folded)
        refusals += stale_since_run
    declared, refusal = opened(target, spec_root, home)
    if refusal is not None:
        refusals.append(refusal)
    rewritten, carried_pairs, carried_proofs = rewritten_of(record, offset_of(target, home))
    if declared is not None:
        offset = Path(os.path.relpath(target.resolve(), home.resolve()))
        refusals += unaccounted(record, declared, nodes, offset)
        refusals += omitted_problems(record, declared, home, offset, nodes)
        if rewritten is not None:
            refusals += rewrite_problems(rewritten, declared, home, offset_of(target, home))
            # A carried pair was read by no judge, so its file entry keeps the `judged` it held:
            # the rewrite moved the bytes and nothing else, and a judgment over the pinned text
            # is a judgment over this one rewritten — which is the declaration's whole claim.
            judged_before = {(entry["node"], held["path"])
                             for entry in declared.get("bindings") or []
                             for held in entry.get("files") or [] if held.get(JUDGED) is True}
            folded = [(node_id,
                       [({**entry, JUDGED: True} if (node_id, entry["path"]) in judged_before
                         else {k: v for k, v in entry.items() if k != JUDGED})
                        if (node_id, entry["path"]) in carried_pairs else entry
                        for entry in traced],
                       certification)
                      for node_id, traced, certification in folded]
    if refusals:
        for problem in refusals:
            print(f"cannot bind: {problem}")
        print(f"\n{len(refusals)} problem(s); nothing was bound. A record's bindings are one act, "
              f"so a trace holding some of them would say this delivery is linked when it is not.")
        return 1

    withdrawn = released_in(record)
    held = []
    for node_id, traced, certification in folded:
        let_go = None
        if certification is not None:
            fresh = True
        elif node_id in withdrawn:
            # This record asked whether the test still decides the node and the auditor said it
            # does not. Carrying the standing certification would leave the trace deciding by a
            # test a judgment has just refused, and the record's own notes saying otherwise.
            let_go = withdrawn_receipt(declared, node_id)
            fresh = False
        else:
            certification, let_go = carried_certification(declared, node_id, home)
            if node_id in carried_proofs:
                restamped, receipt = restamped_certification(declared, node_id, home,
                                                             carried_proofs[node_id])
                if restamped is not None:
                    certification, let_go = restamped, receipt
            fresh = False
        count, dropped = fold(declared, node_id, nodes[node_id]["digest"], traced, replace,
                              certification)
        held.append((node_id, count, dropped, certification if fresh else None, let_go))
    confirmed = confirmed_releases(record, target, declared)
    if write_trace(target, declared) != 0:
        return 1
    for node_id, count, dropped, fresh_certification, let_go in held:
        print(f"bound {node_id} to {count} file(s)")
        if dropped:
            print(released(node_id, dropped))
        if fresh_certification is not None:
            print(certified(node_id, fresh_certification))
        if let_go:
            print(let_go)
    print(f"{len(held)} binding(s) written at {trace_path(target)}, read from {record.name}")
    for line in tree_receipt:
        print(line)
    let_go_paths = sum(len(dropped) for _, _, dropped, _, _ in held)
    if let_go_paths:
        print(f"{let_go_paths} path(s) released across {sum(1 for _, _, d, _, _ in held if d)} "
              f"node(s); a total is here because one node's receipt is easy to read past in a "
              f"record that bound twenty")
    acted = {entry["path"]: entry["digest"]
             for _, traced, _ in folded for entry in traced}
    stale = stale_after(declared, home, acted, {node_id for node_id, _, _ in folded})
    if stale:
        print(left_stale(stale))
    owed = withheld(record)
    if owed:
        print(left_owed(owed, record))
    if confirmed:
        print(f"  released {len(confirmed)} pair(s) read `nowhere` twice — by {record.name} and by a "
              f"second reading blind to it — each node still bound to a file whose binding is "
              f"current:")
        for node_id, stored, answer in confirmed:
            print(f"    {node_id}: {stored} (second reading: {answer})")
    releases = release_receipt(releases_owed(record), target, declared)
    if releases:
        print(releases)
    return 0


def prune(target: Path) -> int:
    """Drop every binding to a node the specification no longer holds, and nothing else.

    This is the only thing here that deletes, and it exists because one class of drift had no exit
    at all. A node the specification dropped cannot be rebound — `--bind` refuses a node that is
    not there — and a trace is hand-edited by nobody, this script being its one writer. So the
    entry stayed, its finding repeated on every `--check`, and the pile of them is what a real
    drift arriving later disappears into.

    It refuses the two classes it is not for, and the refusal is the point rather than a
    conservatism. A file that moved or vanished is drift with an owner and a remedy: the node is
    still in the specification, still answered by code, and deleting the binding would destroy the
    one record of which node that code answers to while reporting the tree as clean. The narrow
    class is safe for the opposite reason — the node is gone, so the entry links code to nothing,
    and nothing downstream can ask a question of it that an absence does not already answer.

    It reads the specification through the same pipeline `--check` does, and refuses over one that
    does not hold together. Pruning against a specification nobody could read would delete bindings for
    nodes that exist, on the strength of not having been able to see them."""
    if not target.is_dir():
        print(f"cannot run: {target} is not a directory", file=sys.stderr)
        return CANNOT_RUN

    path = trace_path(target)
    declared = load(target)
    if declared is None:
        print(f"no trace file: {path} does not exist; there is nothing to prune")
        return 0

    problems = problems_of(declared)
    if problems:
        for problem in problems:
            print(f"{path}: {problem}")
        return 1

    findings, refusals = drift_of(declared, home_of(target))
    if refusals:
        for refusal in refusals:
            print(refusal)
        print(f"\nnothing was pruned: a specification this cannot read says nothing about which "
              f"bindings it still holds")
        return 1

    stale = sorted({finding[1] for finding in findings if finding[0] == ORPHANED})
    if not stale:
        held = len(declared.get("bindings") or [])
        print(f"nothing to prune: every one of {held} binding(s) names a node the specification "
              f"still holds")
        return 0

    spec_root = home_of(target) / declared["specification"]
    nodes, _ = spec.collect(spec_root, spec.contracts())
    followed = rename_targets(spec_root, stale, nodes)
    by_node = {entry["node"]: entry for entry in declared["bindings"]}
    kept: list[dict] = []
    receipts: list[str] = []
    dropped: list[str] = []
    for entry in declared["bindings"]:
        node_id = entry["node"]
        if node_id not in followed:
            if node_id in stale:
                dropped.append(node_id)
                receipts.append(f"dropped {node_id}: the specification no longer holds it")
            else:
                kept.append(entry)
            continue
        new_id = followed[node_id]
        existing = by_node.get(new_id)
        if existing is None:
            entry["node"] = new_id
            kept.append(entry)
            receipts.append(f"followed rename {node_id} → {new_id} "
                            f"({len(entry['files'])} file(s) kept)")
            continue
        held = {file_entry["path"] for file_entry in existing["files"]}
        joined = [file_entry for file_entry in entry["files"] if file_entry["path"] not in held]
        existing["files"] = sorted(existing["files"] + joined,
                                   key=lambda file_entry: file_entry["path"])
        receipts.append(f"followed rename {node_id} → {new_id} ({len(joined)} file(s) kept, "
                        f"joined to the binding {new_id} already holds)")
    declared["bindings"] = sorted(kept, key=lambda entry: entry["node"])
    if write_trace(target, declared, act="prune") != 0:
        return 1
    for receipt in receipts:
        print(receipt)
    remaining = len(declared["bindings"])
    print(f"\n{len(dropped)} binding(s) pruned and {len(followed)} followed to a renamed node "
          f"at {path}; {remaining} remain."
          + (" What was dropped was a link to a node that is gone — every drift with a node "
             "still in the specification is still here, and still owed a rebind." if dropped
             else ""))
    return 0


def release(target: Path, files: list[str]) -> int:
    """Drop a file the tree no longer holds from every binding that names it, and drop a binding
    left holding nothing.

    A path is read the way the trace stores it — from the trace's own directory, exactly as
    `--check` prints it — and, failing that, from the target source root, the anchor every other
    form reads. The whole call is refused before anything is written: a path the tree still holds
    is reconciled and never released, and a path no binding names has nothing to release."""
    if not target.is_dir():
        print(f"cannot run: {target} is not a directory", file=sys.stderr)
        return CANNOT_RUN

    path = trace_path(target)
    declared = load(target)
    if declared is None:
        print(f"cannot release: {path} does not exist; nothing has been bound, so no binding "
              f"names any of these paths")
        return 1
    problems = problems_of(declared)
    if problems:
        for problem in problems:
            print(f"{path}: {problem}")
        return 1

    home = home_of(target)
    offset = offset_of(target, home)
    bound = {file_entry["path"] for entry in declared["bindings"]
             for file_entry in entry.get("files") or []}
    gone: list[str] = []
    unknown: list[str] = []
    standing: list[str] = []
    for given in files:
        anchored = given if offset == "." else (PurePosixPath(offset) / given).as_posix()
        stored = given if given in bound else anchored if anchored in bound else None
        if stored is None:
            unknown.append(f"{given}: no binding names it — a path is spelled as the trace "
                           f"stores it, from {home}, or from {target}, the target source root; "
                           f"`--encodes` says what a file is bound to")
            continue
        if (home / stored).is_file():
            standing.append(stored)
        elif stored not in gone:
            gone.append(stored)
    for stored in standing:
        print(f"cannot run: {stored} still exists; a file that exists is reconciled, never "
              f"released", file=sys.stderr)
    if standing:
        return CANNOT_RUN
    for said in unknown:
        print(f"cannot release: {said}")
    if unknown:
        return 1

    kept: list[dict] = []
    receipts: list[str] = []
    for entry in declared["bindings"]:
        dropped = sorted(file_entry["path"] for file_entry in entry["files"]
                         if file_entry["path"] in gone)
        if not dropped:
            kept.append(entry)
            continue
        receipts.append(released(entry["node"], dropped, act="--release"))
        remaining = [file_entry for file_entry in entry["files"]
                     if file_entry["path"] not in gone]
        if remaining:
            entry["files"] = remaining
            kept.append(entry)
        else:
            receipts.append(emptied(entry["node"]))
    declared["bindings"] = kept
    if write_trace(target, declared, act="release") != 0:
        return 1
    for receipt in receipts:
        print(receipt)
    print(f"\n{len(gone)} path(s) released at {path}; {len(kept)} binding(s) remain.")
    return 0


def release_pairs(target: Path, node_id: str, files: list[str]) -> int:
    """Drop the named files from one node's binding, each a pair some reconciliation record read
    `nowhere`, and leave every other file of the node at the stamp it had.

    The release a person decides over a pair the judgment says does not carry the node's fact:
    «That release drops the pair alone, and so does the release of a pair read nowhere where no
    file of the set holds the fact: every other file bound to the node keeps the stamp it had,
    and a pair no record reads nowhere is never released.» (SPEC-005 R10) `--replace` cannot be
    that release: it writes the entry in full and stamps
    every file it names at the content it reads now, so naming the rest would restamp files nobody
    read and leaving them off would drop them unread. A pair no record reads `nowhere` has no
    judgment to rest on, and the whole call is refused before anything is written."""
    if not target.is_dir():
        print(f"cannot run: {target} is not a directory", file=sys.stderr)
        return CANNOT_RUN
    path = trace_path(target)
    declared = load(target)
    if declared is None:
        print(f"cannot release: {path} does not exist; nothing has been bound")
        return 1
    problems = problems_of(declared)
    if problems:
        for problem in problems:
            print(f"{path}: {problem}")
        return 1
    entry = next((e for e in declared["bindings"] if e.get("node") == node_id), None)
    if entry is None:
        print(f"cannot release: no binding holds {node_id}; `--encodes` says what a file is "
              f"bound to")
        return 1

    home = home_of(target)
    offset = offset_of(target, home)
    claimed = {file_entry["path"] for file_entry in entry.get("files") or []}
    readings = nowhere_readings(home)
    chosen: list[str] = []
    refused: list[str] = []
    for given in files:
        anchored = given if offset == "." else (PurePosixPath(offset) / given).as_posix()
        stored = given if given in claimed else anchored if anchored in claimed else None
        if stored is None:
            refused.append(f"{given}: {node_id} is not bound to it — a path is spelled as the "
                           f"trace stores it, from {home}, or from {target}, the target source "
                           f"root")
        elif (node_id, stored) not in readings:
            refused.append(f"{stored}: no reconciliation record reads it `nowhere` for "
                           f"{node_id}; a pair is released on a judgment that the file does not "
                           f"carry the node's fact, and `/reconcile` over the file is what reads it")
        elif stored not in chosen:
            chosen.append(stored)
    for said in refused:
        print(f"cannot release: {said}")
    if refused:
        return 1

    _, cleared, _ = judged(home)
    entry["files"] = [f for f in entry["files"] if f["path"] not in chosen]
    receipts = [released(node_id, sorted(chosen), act="--node")]
    for stored in sorted(chosen):
        receipts.append(f"    {stored}: read `nowhere` in "
                        f"{', '.join(readings[(node_id, stored)])}")
        if (node_id, stored) in cleared:
            receipts.append(f"    {stored}: also cleared in "
                            f"{', '.join(cleared[(node_id, stored)])} — the records answer it "
                            f"both ways, and this release is the reading the person chose")
    if not entry["files"]:
        declared["bindings"] = [e for e in declared["bindings"] if e is not entry]
        receipts.append(emptied(node_id))
    if write_trace(target, declared, act="release") != 0:
        return 1
    for receipt in receipts:
        print(receipt)
    print(f"\n{len(chosen)} pair(s) released at {path}; {len(declared['bindings'])} binding(s) "
          f"remain.")
    return 0


def live_pins(home: Path) -> set[tuple[str, str]]:
    """Every (node, digest) a live plan's `implements` edges pin. A plan derived against a node's
    text holds its tasks to that text: carrying a pair past it would leave the plan pinning a
    digest no file of the trace was stamped against, so such a pair is left for the plan to close."""
    pins: set[tuple[str, str]] = set()
    work_root = work_root_of(home)
    if work_root is None or not work_root.is_dir():
        return pins
    for initiative in sorted(p for p in work_root.iterdir() if p.is_dir()):
        index = initiative / "plan.json"
        if (initiative / plan.CLOSURE_FILE).is_file() or not index.is_file():
            continue
        try:
            derived = json.loads(index.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        for edge in derived.get("edges") or [] if isinstance(derived, dict) else []:
            if isinstance(edge, dict) and edge.get("kind") == "implements" \
                    and isinstance(edge.get("to"), str) and isinstance(edge.get("digest"), str):
                pins.add((edge["to"], edge["digest"]))
    return pins


def carry(target: Path, named: list[str]) -> int:
    """Restamp every pair whose node changed in form alone to the node as it stands.

    For each file of each binding, the node text it was stamped against is recovered from git
    and its reading compared with the node's now — «A pair whose node changed in form alone is
    carried to the node as it stands without a judgment» (SPEC-005 R13). A carried pair gets the
    node's present digest as the text it was stamped against, and nothing else of it changes: its
    file digest, `judged`, `decided_by` and proof stay as they were, so `code` and `proof` drift
    still report. A pair is left as it stood, and the receipt says why, where git holds no text at
    the stamped digest, the reading differs, an open finding stands against it, or a live plan pins
    the node at the stamped digest. Nothing here is a reading: the carry clears no finding."""
    if not target.is_dir():
        print(f"cannot run: {target} is not a directory", file=sys.stderr)
        return CANNOT_RUN
    path = trace_path(target)
    declared = load(target)
    if declared is None:
        print(f"no trace file: {path} does not exist; nothing has been bound, so nothing moved "
              f"and nothing is carried")
        return 0
    problems = problems_of(declared)
    if problems:
        for problem in problems:
            print(f"{path}: {problem}")
        return 1
    home = home_of(target)
    spec_rel = PurePosixPath(declared["specification"])
    spec_root = home / spec_rel
    nodes, status = sound_specification(spec_root)
    if nodes is None:
        return status
    bound = {entry["node"] for entry in declared["bindings"]}
    unknown = [node_id for node_id in named if node_id not in bound]
    if unknown:
        print(f"cannot carry: {', '.join(unknown)} — no binding names it; `--check` lists what "
              f"the trace binds")
        return 1

    open_pairs = open_owed(home)
    pins = live_pins(home)
    texts: dict[tuple[str, str], bytes | None] = {}
    carried: dict[str, tuple[str, str, int]] = {}
    left: list[str] = []
    for entry in declared["bindings"]:
        node_id = entry["node"]
        if (named and node_id not in named) or node_id not in nodes:
            continue
        current = nodes[node_id]["digest"]
        now = spec.reading_of(nodes[node_id]["path"].read_bytes())
        files = entry.get("files") or []
        for file_entry in files:
            stamped = stamped_against(entry, file_entry)
            if stamped == current:
                continue
            why = None
            if (node_id, file_entry["path"]) in open_pairs:
                why = "an open finding stands against this pair"
            elif (node_id, stamped) in pins:
                why = "a live plan pins the node at the text this file was stamped against"
            else:
                key = (node_id, stamped)
                if key not in texts:
                    texts[key] = pinned_text(home, (spec_rel / f"{node_id}.md").as_posix(),
                                             stamped)[1]
                old = texts[key]
                if old is None:
                    why = "git holds no text of the node at the digest this file was stamped against"
                elif now is None or spec.reading_of(old) != now:
                    why = "the node's reading changed, not its form alone"
            if why is not None:
                left.append(f"left {node_id} {file_entry['path']}: {why}")
                continue
            file_entry[NODE_DIGEST] = current
            was, _, count = carried.get(node_id, (stamped, current, 0))
            carried[node_id] = (was, current, count + 1)
        if files and entry["digest"] != current and all(
                stamped_against(entry, file_entry) == current for file_entry in files):
            entry["digest"] = current

    if carried and write_trace(target, declared, act="carry") != 0:
        return 1
    for node_id, (was, now_digest, count) in sorted(carried.items()):
        print(f"carried {node_id}: {count} pair(s), stamped {was[7:19]}… -> {now_digest[7:19]}…; "
              f"same reading, no judgment")
    for line in left:
        print(line)
    total = sum(count for _, _, count in carried.values())
    print(f"\n{total} pair(s) carried over {len(carried)} node(s) at {path}; "
          f"{len(left)} left as they stood.")
    return 0


def main() -> int:
    args = sys.argv[1:]
    if "--help" in args:
        # The docstring is this script's one home of what it does and how it is called,
        # so `--help` prints that rather than a second copy of it that could drift.
        print(__doc__.strip())
        return 0
    check = "--check" in args
    show_all = "--all" in args
    reconcile_set = "--reconcile-set" in args
    do_bind = "--bind" in args
    do_record = "--bind-record" in args
    do_prune = "--prune" in args
    do_release = "--release" in args
    do_carry = "--carry" in args
    do_reconciliation = "--reconciliation" in args
    do_owed = "--owed" in args
    do_encodes = "--encodes" in args
    do_stage = "--stage" in args
    do_fold = "--fold" in args
    do_save_return = "--save-return" in args
    do_save_returns = "--save-returns" in args
    do_stage_release = "--stage-release" in args
    replace = "--replace" in args
    do_rank = "--rank" in args
    do_changed = "--changed" in args
    do_convergence = "--convergence" in args
    do_audit = "--audit" in args
    do_review = "--review" in args
    do_untraced = "--untraced" in args
    do_adopt = "--adopt" in args
    do_ledger = "--ledger" in args and not do_stage
    do_survey = "--survey" in args
    do_area = "--area" in args
    also: list[str] = []
    while "--node" in args:
        at = args.index("--node")
        if at + 1 >= len(args) or args[at + 1].startswith("--"):
            print("cannot run: --node takes a specification node identity", file=sys.stderr)
            return CANNOT_RUN
        also.append(args[at + 1])
        del args[at:at + 2]
    ledger_given: Path | None = None
    if do_stage and "--ledger" in args:
        at = args.index("--ledger")
        if at + 1 >= len(args) or args[at + 1].startswith("--"):
            print("cannot run: --ledger takes the path of the ledger /analyse wrote beside the "
                  "material", file=sys.stderr)
            return CANNOT_RUN
        ledger_given = Path(args[at + 1])
        del args[at:at + 2]
        if "--ledger" in args:
            print("cannot run: --ledger is given once; one ledger accounts for one increment's "
                  "material", file=sys.stderr)
            return CANNOT_RUN
    outside: list[str] = []
    while "--outside" in args:
        at = args.index("--outside")
        if at + 1 >= len(args) or args[at + 1].startswith("--"):
            print("cannot run: --outside takes a file spelled from the target source root",
                  file=sys.stderr)
            return CANNOT_RUN
        outside.append(args[at + 1])
        del args[at:at + 2]
    demonstrated: list[Path] = []
    while "--demonstrated" in args:
        at = args.index("--demonstrated")
        if at + 1 >= len(args) or args[at + 1].startswith("--"):
            print("cannot run: --demonstrated takes the path of a proof record", file=sys.stderr)
            return CANNOT_RUN
        demonstrated.append(Path(args[at + 1]))
        del args[at:at + 2]
    captured_run: Path | None = None
    if "--run" in args:
        at = args.index("--run")
        if at + 1 >= len(args) or args[at + 1].startswith("--"):
            print("cannot run: --run takes the directory bin/run.py wrote", file=sys.stderr)
            return CANNOT_RUN
        captured_run = Path(args[at + 1])
        del args[at:at + 2]
        if "--run" in args:
            print("cannot run: --run is given once; one run answers this fold's mechanical tier",
                  file=sys.stderr)
            return CANNOT_RUN
    workspace_given: Path | None = None
    if "--workspace" in args:
        at = args.index("--workspace")
        if at + 1 >= len(args) or args[at + 1].startswith("--"):
            print("cannot run: --workspace takes the directory --stage wrote", file=sys.stderr)
            return CANNOT_RUN
        workspace_given = Path(args[at + 1])
        del args[at:at + 2]
        if "--workspace" in args:
            print("cannot run: --workspace is given once; one staging read what this bind stamps",
                  file=sys.stderr)
            return CANNOT_RUN
    concurrency = CONCURRENCY
    if "--concurrency" in args:
        at = args.index("--concurrency")
        if at + 1 >= len(args) or not args[at + 1].isdigit() or int(args[at + 1]) < 1:
            print("cannot run: --concurrency takes a whole number of subagents a wave holds, "
                  "at least 1", file=sys.stderr)
            return CANNOT_RUN
        concurrency = int(args[at + 1])
        del args[at:at + 2]
        if not do_stage:
            print("cannot run: --concurrency is a mode of --stage; the waves are cut where the "
                  "subagents are", file=sys.stderr)
            return CANNOT_RUN
    wait_wave: int | None = None
    if "--wait" in args:
        at = args.index("--wait")
        if at + 1 >= len(args) or not args[at + 1].isdigit() or int(args[at + 1]) < 1:
            print("cannot run: --wait takes the number of the wave to wait for, at least 1",
                  file=sys.stderr)
            return CANNOT_RUN
        wait_wave = int(args[at + 1])
        del args[at:at + 2]
        if not do_save_returns:
            print("cannot run: --wait is a mode of --save-returns; it holds the one command "
                  "that saves a wave until the wave has answered", file=sys.stderr)
            return CANNOT_RUN
    within = float(WAIT_WITHIN)
    if "--within" in args:
        at = args.index("--within")
        given = args[at + 1] if at + 1 < len(args) else ""
        if not re.fullmatch(r"\d+(\.\d+)?", given) or float(given) <= 0:
            print("cannot run: --within takes the seconds one --wait command holds, above 0",
                  file=sys.stderr)
            return CANNOT_RUN
        within = float(given)
        del args[at:at + 2]
        if wait_wave is None:
            print("cannot run: --within is a mode of --wait", file=sys.stderr)
            return CANNOT_RUN
    certify: Path | None = None
    if "--certify" in args:
        at = args.index("--certify")
        if at + 1 >= len(args) or args[at + 1].startswith("--"):
            print("cannot run: --certify takes the path of a YAML file listing the "
                  "certifications — node, proof, step", file=sys.stderr)
            return CANNOT_RUN
        certify = Path(args[at + 1])
        del args[at:at + 2]
        if "--certify" in args:
            print("cannot run: --certify is given once; one file lists every certification",
                  file=sys.stderr)
            return CANNOT_RUN
    rewrite: Path | None = None
    if "--rewrite" in args:
        at = args.index("--rewrite")
        if at + 1 >= len(args) or args[at + 1].startswith("--"):
            print("cannot run: --rewrite takes the path of a YAML file declaring the rewrite — "
                  "pattern, replacement, steps", file=sys.stderr)
            return CANNOT_RUN
        rewrite = Path(args[at + 1])
        del args[at:at + 2]
        if "--rewrite" in args:
            print("cannot run: --rewrite is given once; one declaration says how the files "
                  "changed", file=sys.stderr)
            return CANNOT_RUN
    args = [a for a in args
            if a not in ("--check", "--all", "--bind", "--bind-record", "--replace", "--prune",
                         "--release", "--carry", "--reconciliation", "--owed", "--encodes", "--stage",
                         "--fold", "--save-return", "--save-returns", "--stage-release", "--rank", "--changed", "--audit", "--review",
                         "--convergence", "--untraced", "--adopt", "--ledger", "--survey",
                         "--area", "--reconcile-set")]
    if reconcile_set and not check:
        print("cannot run: --reconcile-set is a mode of --check", file=sys.stderr)
        return CANNOT_RUN
    named = [name for name, given in (("--check", check), ("--bind", do_bind),
                                      ("--bind-record", do_record),
                                      ("--prune", do_prune),
                                      ("--release", do_release),
                                      ("--carry", do_carry),
                                      ("--reconciliation", do_reconciliation),
                                      ("--owed", do_owed),
                                      ("--encodes", do_encodes),
                                      ("--stage", do_stage),
                                      ("--fold", do_fold),
                                      ("--save-return", do_save_return),
                                      ("--save-returns", do_save_returns),
                                      ("--stage-release", do_stage_release),
                                      ("--convergence", do_convergence),
                                      ("--untraced", do_untraced),
                                      ("--ledger", do_ledger),
                                      ("--survey", do_survey),
                                      ("--area", do_area)) if given]
    if len(named) > 1:
        print(f"cannot run: {' and '.join(named)} are mutually exclusive", file=sys.stderr)
        return CANNOT_RUN
    if replace and not (do_bind or do_record):
        print("cannot run: --replace only applies to --bind and --bind-record", file=sys.stderr)
        return CANNOT_RUN
    if show_all and not (check or do_owed or do_rank or do_convergence or do_untraced):
        print("cannot run: --all only applies to --check, --owed, --rank, --convergence and "
              "--untraced; in each it is what lists the rows the report holds back",
              file=sys.stderr)
        return CANNOT_RUN
    if do_rank and not do_encodes:
        print("cannot run: --rank is a mode of --encodes", file=sys.stderr)
        return CANNOT_RUN
    if do_changed and not do_encodes:
        print("cannot run: --changed is a mode of --encodes", file=sys.stderr)
        return CANNOT_RUN
    if do_changed and do_rank:
        print("cannot run: --changed names a file set and --rank reads them all; a ranking over "
              "the files one change touched is a ranking of that change, not of the tree",
              file=sys.stderr)
        return CANNOT_RUN
    if do_audit and not do_stage:
        print("cannot run: --audit is a mode of --stage", file=sys.stderr)
        return CANNOT_RUN
    if do_review and not do_stage:
        print("cannot run: --review is a mode of --stage", file=sys.stderr)
        return CANNOT_RUN
    if do_adopt and not do_stage:
        print("cannot run: --adopt is a mode of --stage", file=sys.stderr)
        return CANNOT_RUN
    if do_adopt and (do_audit or do_review):
        print("cannot run: --adopt is its own staging; an adoption reads source no delivery "
              "wrote against the candidates an analysis wrote from it, an audit re-reads claims "
              "nothing moved, and a review re-reads files a delivery wrote", file=sys.stderr)
        return CANNOT_RUN
    if ledger_given is not None and not do_adopt:
        print("cannot run: --ledger with --stage is a mode of --adopt; the ledger says which "
              "candidates each file of adopted source is read against", file=sys.stderr)
        return CANNOT_RUN
    if outside and not do_adopt:
        print("cannot run: --outside is a mode of --stage --adopt; it names the files an "
              "adoption keeps out of the judgment", file=sys.stderr)
        return CANNOT_RUN
    if do_audit and do_review:
        print("cannot run: --audit and --review are two stagings; a review re-reads files a "
              "delivery wrote, an audit re-reads claims nothing moved", file=sys.stderr)
        return CANNOT_RUN
    if demonstrated and not (do_stage and do_review):
        print("cannot run: --demonstrated is a mode of --stage --review; a proof's claim is "
              "settled by the review that reads the proof, and by nothing else", file=sys.stderr)
        return CANNOT_RUN
    if also and not (do_stage or do_release or do_carry) or also and do_audit:
        print("cannot run: --node is a mode of --stage, --release or --carry, and never of an "
              "audit; an "
              "audit stages no candidate index, and a reconciliation's node set is the trace's "
              "alone", file=sys.stderr)
        return CANNOT_RUN
    if captured_run is not None and not do_fold:
        print("cannot run: --run is a mode of --fold; it names the run that answers the "
              "mechanical tier a staging separated", file=sys.stderr)
        return CANNOT_RUN
    if workspace_given is not None and not do_record:
        print("cannot run: --workspace is a mode of --bind-record; it names the staging whose "
              "digests the bind holds the record to", file=sys.stderr)
        return CANNOT_RUN
    if certify is not None and (not do_stage or do_audit):
        print("cannot run: --certify is a mode of --stage, and never of an audit; an audit "
              "re-examines standing claims over a tree nothing changed, and a certification is a "
              "claim about a test a delivery just wrote", file=sys.stderr)
        return CANNOT_RUN
    if rewrite is not None and (not do_stage or do_audit or do_review or do_adopt):
        print("cannot run: --rewrite is a mode of --stage over drift, and never of an audit, a "
              "review or an adoption; it carries a pair whose file changed by the declared "
              "rewrite alone, and an audit re-reads what did not change, a review re-reads what "
              "a delivery wrote, and an adoption binds what no binding pinned", file=sys.stderr)
        return CANNOT_RUN

    if do_survey:
        if not args or any(a.startswith("--") for a in args):
            print("cannot run: expected --survey <material.md> [<material.md> ...]",
                  file=sys.stderr)
            return CANNOT_RUN
        return survey([Path(a) for a in args])

    if do_area:
        if len(args) < 2 or any(a.startswith("--") for a in args):
            print("cannot run: expected --area <target-root> <path-or-dir> [<path-or-dir> ...]",
                  file=sys.stderr)
            return CANNOT_RUN
        return area(Path(args[0]), args[1:])

    if do_ledger:
        if len(args) != 2 or any(a.startswith("--") for a in args):
            print("cannot run: expected --ledger <ledger.md> <spec-root>", file=sys.stderr)
            return CANNOT_RUN
        return ledger(Path(args[0]), Path(args[1]))

    if do_reconciliation:
        if len(args) != 1 or args[0].startswith("--"):
            print("cannot run: expected --reconciliation <reconciliation-record>", file=sys.stderr)
            return CANNOT_RUN
        return reconciliation(Path(args[0]))
    if not TRACE_CONTRACT.is_file():
        print(f"cannot run: {TRACE_CONTRACT} is missing; nothing can be validated without it",
              file=sys.stderr)
        return CANNOT_RUN

    if do_record:
        if len(args) != 3:
            print("cannot run: expected --bind-record <target-root> <spec-root> "
                  "<record> [--workspace <workspace-dir>] [--replace]", file=sys.stderr)
            return CANNOT_RUN
        target, spec_root, record = args
        return bind_record(Path(target), Path(spec_root), Path(record), replace, workspace_given)

    if do_prune:
        if len(args) != 1 or args[0].startswith("--"):
            print("cannot run: expected --prune <target-root>", file=sys.stderr)
            return CANNOT_RUN
        return prune(Path(args[0]))

    if do_release:
        if len(args) < 2 or any(a.startswith("--") for a in args):
            print("cannot run: expected --release <target-root> <file> [<file> ...], every file "
                  "spelled as the trace stores it or from the target source root",
                  file=sys.stderr)
            return CANNOT_RUN
        if len(also) > 1:
            print("cannot run: --release takes one --node; a release of pairs is one node's",
                  file=sys.stderr)
            return CANNOT_RUN
        if also:
            return release_pairs(Path(args[0]), also[0], args[1:])
        return release(Path(args[0]), args[1:])

    if do_carry:
        if len(args) != 1 or args[0].startswith("--"):
            print("cannot run: expected --carry <target-root> [--node <node> ...]",
                  file=sys.stderr)
            return CANNOT_RUN
        return carry(Path(args[0]), also)

    if do_owed:
        plan_root: Path | None = None
        if "--plan" in args:
            at = args.index("--plan")
            if at + 1 >= len(args) or args[at + 1].startswith("--"):
                print("cannot run: --plan takes a work root whose plan.json names the nodes to "
                      "keep", file=sys.stderr)
                return CANNOT_RUN
            plan_root = Path(args[at + 1])
            del args[at:at + 2]
            if not (plan_root / plan.PLAN_FILE).is_file():
                print(f"cannot run: {plan_root / plan.PLAN_FILE} does not exist; --plan reads the "
                      f"derived index, and plan.py is what writes it", file=sys.stderr)
                return CANNOT_RUN
        if len(args) != 1 or args[0].startswith("--"):
            print("cannot run: expected --owed <target-root> [--all] [--plan <work-root>]",
                  file=sys.stderr)
            return CANNOT_RUN
        return owed(Path(args[0]), show_all, plan_root)

    if do_untraced:
        if len(args) != 1 or args[0].startswith("--"):
            print("cannot run: expected --untraced <target-root> [--all]", file=sys.stderr)
            return CANNOT_RUN
        return untraced(Path(args[0]), show_all)

    if do_convergence:
        if len(args) != 3 or any(a.startswith("--") for a in args):
            print("cannot run: expected --convergence <target-root> <spec-root> "
                  "<work-root-parent> [--all]; the last is the directory the initiatives sit in, "
                  "not one initiative", file=sys.stderr)
            return CANNOT_RUN
        return convergence(Path(args[0]), Path(args[1]), Path(args[2]), show_all)

    if do_encodes:
        if do_rank:
            if len(args) != 1 or args[0].startswith("--"):
                print("cannot run: expected --encodes --rank <target-root> [--all]",
                      file=sys.stderr)
                return CANNOT_RUN
            return rank(Path(args[0]), show_all)
        if do_changed:
            if len(args) not in (1, 2) or any(a.startswith("--") for a in args):
                print("cannot run: expected --encodes --changed <target-root> [<ref>]",
                      file=sys.stderr)
                return CANNOT_RUN
            return encodes_changed(Path(args[0]), args[1] if len(args) == 2 else None)
        if len(args) < 2 or any(a.startswith("--") for a in args):
            print("cannot run: expected --encodes <target-root> <file> [<file> ...], every file "
                  "spelled from the target source root", file=sys.stderr)
            return CANNOT_RUN
        return encodes(Path(args[0]), args[1:])

    if do_stage:
        least = 4 if ledger_given is not None else 5
        if outside and ledger_given is None and len(args) == 4 \
                and not any(a.startswith("--") for a in args):
            print("cannot run: --outside names the files an adoption keeps out of its judgment, "
                  "and this staging judges no file; an outside set is named with the adoption of "
                  "the context whose files it borders, never recorded without a judgment",
                  file=sys.stderr)
            return CANNOT_RUN
        if len(args) < least or any(a.startswith("--") for a in args):
            print("cannot run: expected --stage <target-root> <spec-root> <slug> "
                  "<workspace-dir> <file> [<file> ...] [--audit | --review [--node <node> ...] | "
                  "--adopt (--ledger <ledger.md> [<file> ...] | --node <node> ...) "
                  "[--outside <file> ...]] [--certify <file>] [--rewrite <file>], every file "
                  "spelled from the target source root; with --ledger the files default to the "
                  "material's areas", file=sys.stderr)
            return CANNOT_RUN
        target, spec_root, slug, workspace, *files = args
        ordinary = not (do_review or do_adopt)
        return stage(Path(target), Path(spec_root), slug, Path(workspace), files, do_audit,
                     do_review, [] if ordinary else also, certify, demonstrated, do_adopt,
                     outside, ledger_given, concurrency, rewrite, also if ordinary else [])

    if do_stage_release:
        if len(args) != 4 or any(a.startswith("--") for a in args):
            print("cannot run: expected --stage-release <target-root> <spec-root> <record> "
                  "<workspace>", file=sys.stderr)
            return CANNOT_RUN
        target, spec_root, record, workspace = args
        return stage_release(Path(target), Path(spec_root), Path(record), Path(workspace))

    if do_save_returns:
        if len(args) != 3 or any(a.startswith("--") for a in args):
            print("cannot run: expected --save-returns <target-root> <workspace-dir> "
                  "<transcripts-dir>", file=sys.stderr)
            return CANNOT_RUN
        target, workspace, directory = args
        if wait_wave is not None:
            return wait_for_wave(Path(target), Path(workspace), Path(directory), wait_wave,
                                 within)
        return save_returns_from(Path(target), Path(workspace), Path(directory))

    if do_save_return:
        if len(args) != 4 or any(a.startswith("--") for a in args):
            print("cannot run: expected --save-return <target-root> <workspace-dir> <file> "
                  "<transcript>", file=sys.stderr)
            return CANNOT_RUN
        target, workspace, given, transcript = args
        return save_return_from(Path(target), Path(workspace), given, Path(transcript))

    if do_fold:
        if len(args) != 4 or any(a.startswith("--") for a in args):
            print("cannot run: expected --fold <target-root> <workspace-dir> <premise-file> "
                  "<record> [--run <run-dir>]", file=sys.stderr)
            return CANNOT_RUN
        target, workspace, premise, record = args
        return fold_returns(Path(target), Path(workspace), Path(premise), Path(record),
                            captured_run)

    if do_bind:
        if len(args) < 4:
            print("cannot run: expected --bind <target-root> <spec-root> <node> "
                  "<file> [<file> ...] [--replace]", file=sys.stderr)
            return CANNOT_RUN
        target, spec_root, node_id, *files = args
        return bind(Path(target), Path(spec_root), node_id, files, replace)

    if len(args) != 1 or args[0].startswith("--"):
        print("cannot run: expected [--check [--all]] <target-root>", file=sys.stderr)
        return CANNOT_RUN

    target = Path(args[0])
    if not target.is_dir():
        print(f"cannot run: {target} is not a directory", file=sys.stderr)
        return CANNOT_RUN

    path = trace_path(target)
    declared = load(target)
    if declared is None:
        print(f"no trace file: {path} does not exist; nothing has been bound yet")
        return 0

    problems = problems_of(declared)
    if problems:
        for problem in problems:
            print(f"{path}: {problem}")
        return 1

    count = len(declared.get("bindings") or [])
    if not check:
        by_test = len(test_decided(declared, home_of(target),
                                   offset_of(target, home_of(target))))
        print(f"trace sound: {count} binding(s)"
              + (f", {by_test} of them decided by a certified test" if by_test else "")
              + f", traced against {declared['specification']}")
        return 0

    home = home_of(target)
    # The report names the file it read, the way the absent case already does. A drift report is
    # a claim about a tree, and the trace is its source; naming it also makes the one redundant
    # invocation visible — a trace is one file per git toplevel, so a second target under the
    # same toplevel re-reads this exact file and prints this exact report.
    print(f"trace: {path} — one file per git toplevel; every target under it reads this same one")
    findings, refusals = drift_of(declared, home,
                                  certifying_steps(home, offset_of(target, home)))
    if refusals:
        for refusal in refusals:
            print(refusal)
        return 1

    # What a target declared freely edited is held back from the listing, never from the reading:
    # the finding was computed either way, and `--all` prints it. Suppression is a report's
    # decision about what a reader can act on, so nothing above it knows this happened.
    prefixes = [] if show_all else freely_edited(home)
    listed, held = partitioned(findings, prefixes)

    if listed:
        # Class by class rather than one flat list: the tally is what a reader acts on, and the
        # orphaned count is what says how much of this report no rebind will ever shorten.
        # `code` alone is listed per file (code_report): its remedy is a reconciliation, which
        # is invoked over a file set, so its listing is keyed the way the remedy consumes it.
        for cls in (ORPHANED, MOVED, PROOF):
            for finding in [f for f in listed if f[0] == cls and (show_all or not
                                                                    (cls == MOVED and f[2]))]:
                print(finding[3])
            if cls == MOVED and not show_all:
                for line in moved_files_report([f for f in listed if f[0] == MOVED and f[2]]):
                    print(line)
        code_listed = [f for f in listed if f[0] == CODE]
        for line in code_report(code_listed):
            print(line)
        decided = decided_constraints(home, offset_of(target, home))
        on_step = [f for f in code_listed if f[1] in decided]
        if on_step:
            print(step_decided(on_step, decided))
        by_test = test_decided(declared, home, offset_of(target, home))
        on_test = [f for f in code_listed if f[1] in by_test and f[1] not in decided]
        if on_test:
            print(step_decided(on_test, by_test, "a binding a certified test decides"))
        # A finding is one binding for some classes and one node–file pair for others, so the
        # finding count has no denominator of its own: the line names the bindings the findings
        # sit on and the pairs the trace holds, and each class line names its own bindings.
        pairs = sum(len(entry.get("files") or []) for entry in declared.get("bindings") or [])
        print(f"\n{len(listed)} drift finding(s) on {len({f[1] for f in listed})} of {count} "
              f"binding(s), {pairs} node–file pair(s):")
        for cls in (ORPHANED, MOVED, PROOF, CODE):
            # The suppressed count rides its own class's line rather than sitting under the tally:
            # `0 code` printed above a receipt saying one was held back is a line a reader can
            # finish and walk away from.
            also = f" ({len(held)} suppressed)" if cls == CODE and held else ""
            tally = sum(1 for f in listed if f[0] == cls)
            # The file count rides the code tally because the listing above is keyed by file:
            # `16 code over 2 file(s)` is what says sixteen findings are two acts, not sixteen.
            bound = len({f[1] for f in listed if f[0] == cls})
            over = (f" over {len({f[2] for f in code_listed})} file(s), {bound} binding(s)"
                    if cls == CODE and code_listed else
                    f" over {bound} binding(s)" if tally else "")
            print(f"  {tally} {cls}{over}{also}: {CLASSES[cls]}")
    else:
        print(f"no drift: {count} binding(s) match the specification and the code as both stand "
              f"now" if not held else
              f"no drift to act on: {count} binding(s), and every difference found sits under a "
              f"target this project declares freely edited")
    if held:
        print(suppressed(held, prefixes))
    if reconcile_set:
        for line in reconcile_set_report(declared, home, target, listed, held):
            print(line)
    return 1 if listed else 0


if __name__ == "__main__":
    # A reader that stops early — `| head` — ends this quietly, as it ends any command-line
    # tool, never as a traceback and a failing exit over output that was sound.
    import signal
    if hasattr(signal, "SIGPIPE"):
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    raise SystemExit(main())
