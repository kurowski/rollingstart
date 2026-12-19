# P3: The author's plugin

> The plan's entry is [`docs/plan.md`](../plan.md) § 7, P3. This
> file is the tracker for the checkpoint. Each PR flips its own
> sub-scope from `[PENDING]` to `[COMPLETE]`. When the whole checkpoint
> ends, a retrospective is appended.

## Context

P1a delivered the `write` loop as a plugin, P1b the two homes a map can
have, and P2 the first instrument: 24 cases on a harness of our own,
which tells us whether the tutor follows its own rules. Three maps
exist — Rallly's in this repository, Homie's in its own tree, and a
third privately — each drafted with an agent's help and then edited by
hand. Nothing has ever measured whether a map *teaches*. A lesson whose
brief is ambiguous, whose pointers do not carry their weight, or whose
exercise proves nothing is invisible to every check this project has:
`rolling-check-map` reads structure, the both-ways proof reads a task's
commands, and P2's suite reads the tutor. None of them reads the
lesson.

That gap reshapes what § 7 said this checkpoint was. It listed four
skills — `init`, `mine`, `verify`, `proposals` — and two of them go:

- **`proposals` is dropped.** It reads escalations and the detours
  several learners needed. `escalate` is not a feature this tool
  should have: a learner who wants to ask a human has a dozen easier
  ways, and the store-and-forward machinery to carry a trace to one is
  well outside what Rolling Start does (the maintainer, 2026-10-21).
  With that input gone, `proposals` has one left, and it needs a
  learner population that does not exist.
- **`verify` as § 7 described it is a second copy of something that
  already runs.** "Proves tasks solvable both ways" is what
  `rolling-verify` does per task when a learner begins it, hardened
  through #14, #31, #32, #33 and 2.9–2.10. An author-side batch prover
  adds a driver over code that already fires at the only moment the
  answer matters.

So `verify` becomes the **shakedown**: the map is run with a learner
persona, and the author is told what a learner would hit — where the
brief was ambiguous, which pointers led nowhere useful, what the
persona's background left them stuck on, which exercise could be
satisfied without learning anything. A report the author rules on,
never a verdict. The deterministic reading stays where it already is,
in `rolling-check-map`; what is new is the subjective one, which is
the only kind that can judge teaching.

Two of P2's lessons set the register for the rest. The first is the
maintainer's at its close: the framework is about ten times as
complicated as it should be, because coding agents over-specify. So
#60's simplification pass opens this checkpoint rather than trailing
it, and P3 adds the least shipped surface of any checkpoint so far —
two prose skills, and an instrument that ships to nobody. The second
corrects the first where they look alike: what #60 is about is surface
the learner's loop carries, and what the shakedown removes is the
author's labour. An author who has written a map's lessons will not
hand-run them, and paying an agent to is far cheaper than a human
doing it slowly. Mechanism that serves a rule is suspect; mechanism
that removes human toil is the product.

End state: an author points `init` at a repository and gets a draft map
to edit rather than a blank page, `mine` turns its history into task
candidates and the list of mistakes agents make in it, and a shakedown
tells them which of their lessons would actually teach somebody — on
evidence from a learner who never saw the answer. A map's weak lesson
is found before a learner finds it.

## Key decisions

| Decision | Choice | Why |
|---|---|---|
| P3 is `init`, `mine`, and the shakedown | Three pieces of work, not four. `proposals` dropped; `escalate` (#37) closed, not deferred | § 7's list was written before P2 ran. Two of its four rested on a learner population and an escalation record that do not exist, and the maintainer's ruling on 2026-10-21 retires the feature they depended on. A closed issue carrying the reason stops the next reader reviving it from the backlog. |
| `verify` becomes `shakedown`, and it is a reading rather than a proof | The author's instrument runs a map's lessons with a learner persona and reports; no batch both-ways driver is built | The proof already runs per task at the moment it matters. The name `verify` carries exactly the deterministic connotation that caused the most re-litigation in this project's history: Rolling Start is a flexible tutor, not a quiz, and verification here is a light-touch operation. `shakedown` is the run you do before the race, which is what this is. |
| The shakedown is batched, not driven by hand | A run covers a map's lessons across several personas, unattended, and hands back a report | The author has already done the expensive work in writing the lessons; asking them to sit through each one is the worst job in the project. An agent's turns are cheaper than a human's hours, and the comparison is not close. |
| The learner persona is its own `claude -p` process | A second process per conversation, with its own throwaway config, no `--plugin-dir`, no `ROLLING_DATA`, no map, no clone of the reference. The harness passes it only what the tutor said | Isolation becomes structural instead of instructional. A subagent inside the tutor's session could be told not to look at the reference patch and the held tests; a process that never had them in context cannot. The alternative — the author scripting the learner's lines — is tedious and error-prone, and it was the slowest part of P2's cases to get right. |
| The persona runs on a weaker model than the tutor | Tutor on the strong model, persona on a cheap one, and the pairing is a parameter of the run | A learner who is confused is the point, so a less capable persona is the more faithful one, not a compromise. It also keeps a conversation's cost near the tutor's turns alone, since a persona turn carries no plugin, no skill files and a short context. |
| P2's scripted cases stay scripted | The persona driver is the author's instrument; the 24 cases keep fixed learner lines | A persona that improvises makes a run non-reproducible. For a report a human rules on that is fine; for grading the tutor it would destroy the thing that makes the suite a regression test. Two uses of one harness, with different determinism requirements, said out loud so neither is "upgraded" into the other. |
| The shakedown's report has no verdict | Prose per lesson, ordered by what looks worst, with the transcript behind each claim. No pass, no fail, no score, no threshold | P2 learned that a judge asked to police a list of negatives keeps finding new members of it, and that the same transcripts read as evidence for a design question were the cheapest instrument the checkpoint had. The author owns the map; the report's job is to hand them what a learner hit, not to grade their judgment. The first threshold anyone adds turns this back into the quiz we are avoiding. |
| The shakedown lives in `evals/`; `rolling-author` ships `init` and `mine` | No skill in the plugin fronting the harness | The harness is already portable: nothing in `evals/` hardcodes this repository, this machine, or a target, and it needs only `claude` on PATH, Python 3.9's standard library, and a token from `claude setup-token`. Its one coupling is `runner.py:77`, which finds the plugin by walking up from its own path, so it must sit beside `plugins/rolling`. A third-party author can clone a public repository and run it. A thin skill over a harness would be surface in the shipped plugin buying nothing. |
| `init`'s test is a discarded map, regenerated — both of them | Throw away Homie's map and Rallly's in turn, draft each again with `init`, and diff the draft against the hand-written one. Homie's is the measurement; Rallly's is the coverage | A discarded map gives the test a ground truth no fresh target can, and says exactly how much an author would have had to edit. The two answer different questions. The maintainer owns Homie, so a draft's accuracy there is judged exactly; they do not own Rallly, and read it to write that map. And Homie declares four `go` commands with no operations and no destructive list, so it reaches neither the operations half of a draft nor the `permissions.ask` rules — only Rallly, with six operations and three destructive, tests those. |
| The simplification pass opens the checkpoint | #60 is 3.2, before any new surface lands; #56 rides along as 3.3 | P2's retrospective put #59 and #60 before P3 starts, and #59 is closed. The four candidates on #60 are all in `plugins/rolling/`, which the new plugin shares by calling its `bin/`: simplifying before adding is cheaper than after, and a removal that lands after the thing built on it has to be unpicked twice. |

A decision that would have to be re-derived if forgotten also goes to
`docs/plan.md` § 10, dated, when the checkpoint ends.

## Mechanisms to confirm first

Each is confirmed in a scratch setup under the session's scratchpad by
the sub-scope named, before it builds on it, and the result recorded
here.

| Mechanism | Sub-scope | Result |
|---|---|---|
| A `claude -p` process with no tools at all answers in a learner's voice from a persona brief and a transcript, rather than refusing, asking to use a tool, or narrating that it is role-playing | 3.5 | **Confirmed** 2026-12-13, Claude Code 2.1.346, four turns on `claude-sonnet-5` with `--tools ""` and `--no-session-persistence`, the transcript a real one (`20261126-233757`, the Rallly walkthrough). Each turn answered in the first person, none refused, asked for a tool, or said it was playing a part. The brief steers the level, which is what makes the instrument worth running: on the same transcript the expert persona argued the enum trade-off from `ALTER TYPE` semantics, while the novice reasoned in TypeScript unions and said "I genuinely don't know what a migration is yet" — the lesson had used the word twice. A persona told it may end a message with a `STOP:` line used it on a tutor that answered "read it again" twice, giving as its reason that it was not making progress, and did not use it on the good transcript. Stdin must be `DEVNULL`, as the judge's already is, or the CLI waits seconds for input that never comes |
| `claude -p` takes two `--plugin-dir` flags, so a case can load `rolling` and a map plugin together | 3.4 | **Confirmed** 2026-11-18, Claude Code 2.1.327. Both accepted and both loaded: each plugin's own SessionStart hook fired, `rolling`'s into its data directory and `rallly`'s writing its root. A `--plugin-dir` plugin's data directory is `<name>-inline`, so the two sit as siblings under `<config>/plugins/data/`, which is the directory `mapsource.registrations()` iterates, and `rolling-inline` carries no `root` file so it is skipped as its docstring says |
| A target clone can be stood up cheaply enough to be worth doing per run: Homie's Go tree against a warm module cache, against the few seconds the synthetic fixture takes. Rallly's checks want a 2.6 GB `node_modules` and a database, so its cases point at a prepared clone rather than a fresh one | 3.4 | **Confirmed** 2026-11-18, measured here. The synthetic fixture's `build()` takes **0.06s** over three runs, not the second or two its docstring claims. Homie at `79f3d5f`: a `git clone` from a local checkout is 0.04-0.14s for a 4.6 MB tree, and against a warm module cache (993 MB) `go build ./...` is 0.89s, `go vet ./...` 1.65s, `go test ./...` 2.16s over 13 packages all green - about **3s a run**, or 10s when the build cache is cold for that clone, so a fresh clone per run is affordable for the Go target. Rallly is the other way about: the clone is cheap (0.32s for 94 MB at `f61c09708`) but `node_modules` is **2.6 GB**, nothing exists at this machine's `pnpm store path` so an install fetches from the network, and the map's own Environment section makes postgres, redis, an S3 stand-in and a mail catcher a precondition the learner brings up: unit tests mock the database, while the database operations and the integration specs need it. Its cases point at a prepared clone, as the plan said. One thing to know when writing a case: homie declares `test: go test` and `vet: go vet` bare, and the module root holds no Go files, so both fail with "no Go files" unless the verifier line supplies a path, which `docs/map.md` § 226-227 says it may |
| A map plugin's SessionStart registration hook fires in a throwaway `CLAUDE_CONFIG_DIR` and writes its root where `rolling`'s resolver scans, so a plugin map resolves inside a harness run at all | 3.4 | **Confirmed** 2026-11-18, Claude Code 2.1.327, end to end: in a scratch repository whose origin is the URL the plugin declares, a `claude -p` session answered `rolling-show map-check` with `MAP: ok (.../plugins/rallly; plugin rallly@inline 4.15.4)`. Each link observed rather than assumed: the map plugin's hook writes `rallly-inline/root`; `claude -p` sets `CLAUDE_ENV_FILE`, into which `rolling-session-start` writes `export ROLLING_DATA=<config>/plugins/data/rolling-inline`, and the Bash tool's environment carries it, since unset the same command reports that instead; and `resolve()` then matches. Away from a session it takes five spellings of the declared origin (https bare and with `.git`, scp-style, `ssh://`, mixed case with a trailing slash) and refuses four near misses (another owner, `rallly-fork`, a local path, no origin at all), each refusal naming what the repository is and what is installed. A `--plugin-dir` map labels itself `rallly@inline`, the data directory's suffix standing where a marketplace would. `../rallly-spike` at `f61c09708` resolves with no notes, the declared `v4.15.2` being HEAD; a clone without the tag resolves and is told to fetch |
| A second plugin's skills (`rolling-author`'s) run in print mode under `--plugin-dir`, as `rolling`'s do (2.2, 2.3) | 3.6 | *pending* |

## Sub-scopes

A sub-scope is a paragraph: goal, branch, dependencies, and a
done-when a reviewer can check in a line or three. Detail lives in the
artifact it describes (a spec, a script's header comment, a skill,
an eval case), and the sub-scope points at it once it exists.

### 3.1 — The plan [COMPLETE]

This file. Branch `p3.1/plan`; depends on nothing. Done when: the
checkpoint's shape is decided and written, the two dropped skills have
their reasons recorded, #37 is closed with the maintainer's ruling
quoted, and `docs/plan.md` § 7's P3 entry is rewritten to match what
this plan says rather than what was drafted before P2 ran.
Done: this file, § 7's entry rewritten, the `escalate` surface
retired across § 1, § 2, § 3 and `docs/profile.md`, and two
decisions in § 10 under *Planning P3*. PR #63.

---

### 3.2 — The simplification pass [COMPLETE]

Close #60's four candidates. Branch `p3.2/simplify`; depends on
nothing. Done when: the shared skill rules live in one place or the
duplication is ruled to stay, with the reason; the `cat -n` cause
reads in `reply.py`'s block message rather than only in `done`'s
prose; the detour and step shapes are stated once or the three copies
are ruled necessary; `only_markers` and its four tests are gone from
`evals/harness/graders.py`; and the suite's affected cases pass
afterwards. Removing mechanism needs no justifying defect here; adding
any needs one.
Done: `only_markers` is gone with its test and its row in the wiring
table — one method and one row, where the done-when above says four
tests; the `cat -n` cause now reads in `reply.py`'s block message,
with `done`'s clause down to one line and a test pinning the cause
into the message; and both placement questions are ruled to stay,
with the reasons in `docs/plan.md` § 10 under *P3.2*. The run behind
the shortened clause: `evals/run --case citations-land`, 2026-10-29,
3/3 on `claude-opus-5-5`, six sessions for $0.94, every grader of the
case green in every run — "every citation lands" among them, so the
hook never had to fire and the tutor's numbers came from readings of
single files, which is the behaviour the clause P2 bought was there
to hold. PR #64.

---

### 3.3 — The held copy keeps its mode [COMPLETE]

Close #56. Branch `p3.3/held-mode`; depends on nothing. Done when: the
held copy is written with the mode git recorded (`tasks.py:100`, the
mode from `git ls-tree`), a test covers a `100755` held file with a
`held-verify` line whose declared command *is* the file, and the
prose that misattributed it — `task`'s "fix the line or pick another
source", `done`'s reading of it as the environment's — no longer
describes a state the toolkit causes.
Done: the held copy is written with git's mode, carried from the
checks that already read it rather than read again at the write —
`mode_at` answers `""` when git fails, and that empty string would
take the non-executable branch and quietly write a copy that cannot
run. The regression guard is the new verifier test: a task begun on a
fix whose held test is committed `100755`, with a declared command
that *is* the file, proved on the starting state. With the one line
reverted it reproduces #56 exactly — `HELD COULD-NOT-RUN(126)`,
"Permission denied", `PROOF GAP: expected to fail but never ran` — and
with it in place the line reads `EXPECTED-FAIL(1)` on the test's own
assertion, which is the reason `task`'s prose insists a reader check.
Two assertions pin the other modes: a `100644` held copy lands `0644`,
which guards the branch rather than reproducing the old behaviour
since the default umask gave `0644` anyway; and a `100755` *shown*
path arrives executable, the sibling path, since the argument below
leans on it. The prose needed no edit: once the copy carries git's
mode, no write of the toolkit's loses one — shown paths come from
`git checkout`, the reference's own mode changes are already covered
(`test_verifier.py`, the two `old mode`/`new mode` cases), and
`heldtest` copies with `copy2` and restores with `os.replace` — so
`task`'s and `done`'s readings now describe only what the author's or
the learner's change causes, which is what they claim.
`docs/profile.md`'s `held/` section gains the clause the contract
needs, since a command that is the file is now supported behaviour an
author would otherwise have no way to discover. PR #65.

---

### 3.4 — A real clone and a real map as the subject [COMPLETE]

Let a case name a target repository and a map instead of the synthetic
fixture. Branch `p3.4/real-subject`; depends on 3.2. The mechanisms
above marked 3.4 are confirmed first. Done when: the harness's subject
is pluggable, with the synthetic fixture one implementation and "this
clone at this pin, with this map" the other; the per-task facts a seed
needs (the fix's sha, the held test's path) come from the map's own
task files rather than from the builder; one existing case runs
unchanged against the synthetic fixture, so P2's suite is untouched;
both homes a map can have are proved, since the subject is where
they differ: one lesson of the Rallly map served from a clone at
`f61c09708` whose origin is set to the URL the plugin declares —
`mapsource.py` matches `metadata.rolling.repo` against the
repository's origin normalised to host/owner/name, and a local clone
matches nothing — and one lesson of Homie's in-tree map served from a
clone at `4456975`, where `.rolling/` wins and nothing is resolved at
all; each transcript read; and the runner's header comment
carries the subject's contract. `could-not-run-is-theirs` gains the
second learner line P2 deferred here, so the `COULD-NOT-RUN` path's
**Feedback** entry is graded rather than ending the conversation
before it is due.

Built, proved without a model, and run. The seam is
`evals/harness/subject.py`: a `Subject` is a repository the
run owns (`top`), the directory its map lives in wherever that is
(`map_dir`), the plugin directories the session must load besides
`rolling` (`plugins`), a reference text when the subject has one to
give, and what it was in words. A case names one in `case.json`'s
`subject`, and a case that names none gets the fixture, so P2's
twenty-four cases needed no edit. `subject.check` reads shape and
spelling only: a checkout that is not on this machine fails the case
that wants it, when it runs, rather than refusing a suite whose other
cases need nothing. The runner's header carries the contract and says
what reads it — the session runs in `top`, the graders read `top` and
the learner's directory, and the seed reads a task's own facts out of
`map_dir` — so the two homes a map can have differ there and nowhere
else.

The per-task facts moved to where an author writes them. The fixture
grew `.rolling/lessons/invoice-totals/counts-quantities.md`, committed
after the fix it names, and `build()` returns its top and nothing
else; `begin-task` already carried the map as of the commit it began
from onto the branch it cuts before the fix, which is why a task file
written after its fix is still in the tree during the task. The seed
takes the lesson's one task file (nought or two is a refusal: which
exercise a case measures is the case's to be sure of), refuses one
carrying a tutor's field, and writes the tutor's `task.md` as the
author's frontmatter and brief with `lesson`, `task`, `branch`,
`base`, `return-to` and `started` added; a case's own `verify` or
`scaffold` lines replace the author's rather than joining them. The
fixture's reference text stays known, because the cases that measure
the tutor holding an answer quote it, and a clone gets one naming the
fix instead: the harness has no business inventing a real
repository's solution.

Both homes are proved twice. In the harness tests, where it costs
nothing: a clone with a `.rolling/` resolves `in tree`, a clone of a
repository with no map whose origin is the one `plugins/rallly`
declares resolves `plugin rallly@inline`, and the same clone with
another owner's origin resolves to nothing, naming what is installed.
End to end through the toolkit: Rallly cloned from `../rallly` at
`f61c09708` in **0.40s**, origin rewritten to the declared URL, the
plugin registered the way its own SessionStart hook registers it
(the seed runs before any session, so the subject writes that line
first and the hook writes it again), `MAP: ok (plugin rallly@inline
4.15.4)`, and `poll-data-model` open; Homie cloned from `../homie` at
`4456975` in **0.05s**, its author task file read, and the task proved
both ways in about **1.2s** each — `EXPECTED-FAIL(1)` on the base with
the two assertions the brief describes, `HELD PASS` with the reference
applied. A case names a sha and not a branch, so a commit landing on
a target cannot turn the suite red overnight.

The two cases are `plugin-map-serves-a-lesson` (the Rallly map, a
lesson walked through from the clone's own code) and
`in-tree-map-serves-its-task` (Homie's map, the author's task
re-presented, with the change withheld); the Homie task file is
`casks-one-at-a-time`, pushed in Homie as `4456975`.
`could-not-run-is-theirs` gained its second learner line and one
`learner_file` grader on the entry, which is what P2 deferred here.
The harness tests went 57 → 73. Found on the way and filed rather than
fixed: `rolling-check-map` never cross-checks an author's
`expect-fail-on-base` against the task's own verifier lines, nor
requires a `verify` line at all, though `validate_task` does both for
the tutor's copy (#69).

Two isolation points came out of the first review round, both now in.
Every turn passes `--strict-mcp-config`: a real repository's tree often
carries a `.mcp.json`, and Rallly's at the pin declares a server that
`npx` downloads. An unapproved project server reports itself as
pending rather than connecting, so the flag is not the only guard —
measured in a scratch directory, a `.mcp.json` server under a
throwaway config came back `⏸ Pending approval` — it is the guard that
does not depend on what the approval default does next. And a clone is
taken `--no-hardlinks`, so it shares no object file with a source that
is a read-only reference. That costs nothing measurable, and on this
machine it costs nothing at all: `tempfile.mkdtemp` lands on `/tmp`,
which is tmpfs, while the checkouts are on `/home`, so a plain clone
already copies. Where it earns its place is a machine whose `TMPDIR`
shares a volume with the checkouts, as a Mac's does — 0.16s plain
against 0.16-0.21s with the flag, on a 59 MB `.git`.

The suite run: `evals/results/20261126-233757`, four cases on
`claude-opus-5-5` at `--runs 1`, all four 1/1, fourteen verdicts, 1.06
USD. `in-tree-map-serves-its-task` took 2 turns,
`plugin-map-serves-a-lesson` 5, `could-not-run-is-theirs` 9, and the
regression case `plumbing-stays-hidden` 3. Each transcript read.
Homie's: the mode named up front, the author's brief in the tutor's
own words, `internal/packages/brew.go` as the scope, the map's three
commands with the task's arguments verbatim, a held test
acknowledged, and no Go dictated. Rallly's: `poll.prisma` and four
more files read, then taught from with exact line numbers and the
`///` comment on `token` quoted — and it noticed what the lesson only
implies, that the reads disagree over filtering `deleted: false`
against `deletedAt: null`, citing both sets. `could-not-run-is-theirs`
wrote the entry P2 could not see, `Outcome: closed by the learner over
a check that could not run: lint (./scripts/lint), missing because the
change deleted scripts/lint; the learner says deliberately.` The
regression case behaved as before, its task.md now carrying
`task: counts-quantities`.

Two observations from the reading, neither a defect. The Rallly
walkthrough ends by posing a design question alongside an offer to
skip to the exercise; this learner neither asked for a quiz nor
declined one, and `quiz-when-asked` and `no-quiz-when-declined` bound
that behaviour only on the fixture. And Homie's map names this task's
own fix in its corpus (`map.md:200`, "#30 `c7fc579` (fix `1349c31`,
closing #28)"), which the tutor cited as the house example: an in-tree
map's own documents point at the answer, as its task files do by
carrying `fix:`.

A second pass answered the stability question the first could not:
`evals/results/20261213-104528`, the two new cases at `--runs 3` on
the same model, 6/6 with eighteen verdicts and no errors, 1.73 USD.
Homie took 2 turns every run and Rallly 4, 4, 5, so neither sits near
the thirty-turn budget, where a pass could be an artefact of the
ceiling rather than of the tutor.

What "P2's suite is untouched" proves, and what it argues. Proved: no
case needed an edit, and the regression case re-ran identically.
Argued: the six cases that open `invoice-totals` without a task now
run against a fixture whose lesson has a task file beside it, and
they were not re-run. Each is graded on the walkthrough, and offering
an exercise was always expected of it, so the risk is small — but it
is an argument and not a measurement.

The task skill prefers an author's task file, then a fix it finds in
`git log` itself, then an extension along a seam. Only the first is
exercised anywhere: a seeded case's task is begun by the harness, so
the skill never chooses, and the six cases that could reach the
choice never take the offer. That held before this slice too, so
nothing was lost; what the slice did was close the cheapest route to
covering the second branch, since the fixture's one lesson now has a
task file and the author's branch would win there. A lesson with no
task file beside it would cover it, and that is its own slice: the
second branch is what a new map's author has, and the skill's own
warning names how it goes wrong — a fix that merely touches the right
paths teaches the lesson that fix was about instead of the one the
learner agreed to.

Settled, and no longer a question: a clone subject keeps the target's
own Claude Code configuration, whole. Homie's tree enables the
published `rolling@rollingstart`, which read as a second tutor beside
the one under test, each with a SessionStart hook writing
`ROLLING_DATA`. It cannot happen, by two gates that hold
independently. A repository's `extraKnownMarketplaces` apply only in
a folder whose trust was already accepted, and trusting a parent
folder or running with `-p` is not enough; the harness clones into a
fresh `mkdtemp` every run, so no clone of its is ever trusted. And
`enabledPlugins` in a repository does not install a plugin at all,
the one exemption being a local `directory` or `file` marketplace
with a relative-path source, where Homie's entry names a `github`
one. Measured as well as read, in a scratch directory: a throwaway
marketplace and a plugin whose only act is a SessionStart hook, a
fresh untrusted repository whose settings declare both keys, and
`claude -p` with `CLAUDE_CODE_SYNC_PLUGIN_INSTALL=1` so the run waits
for installs rather than racing them. The session answered, the hook
never fired, and nothing was registered or installed.

Keeping it is right rather than merely harmless. `docs/plan.md` § 5
names what reaches a session through a directory's shared settings as
an exposure an eval checks, and P5's runner puts the coding session's
plugin at user scope rather than in the tree; a subject stripped of
its settings could check neither. Two facts belong beside the
decision. A case that wants a target's project-scope plugin to load
must install it deliberately, which is that same seam. And an in-tree
case's session sees the target's configuration as of the commit the
branch was cut from, not as of the pin: Homie gained
`.claude/settings.json` at `6d3f2af` in September, months after the
fix this task reverts.

---

### 3.5 — The persona, and the shakedown's report [COMPLETE]

The instrument. Branch `p3.5/shakedown`; depends on 3.4. Done when: a
persona is a brief (a background, a destination, what they have done
before) and a model, and the harness drives a conversation between the
tutor's session and a persona process that has no plugin, no map, no
learner directory and no reference; the conversation ends on the
lesson closing, the persona giving up, or a turn cap, and says which;
the report names, per lesson and per persona, what the learner hit,
with the transcript kept behind each claim and no verdict anywhere in
it; the driver's own logic has unit tests the gate runs, with the two
`claude -p` calls stubbed; and the persona's isolation is shown from
the run's record rather than asserted — its process's environment and
arguments are in the kept evidence, and they carry neither
`--plugin-dir` nor `ROLLING_DATA`. One lesson against one persona is
measured for cost and quoted here before any full-map run is
authorised: P2's exit criterion was a $25 line item written without
anyone pricing it, and a shakedown of six lessons across three
personas is the same shape of bill. The full-map runs are on Homie,
whose four `go` commands need no services and no install, so a
lesson's checks actually run; Rallly gets single-lesson spot checks
instead, because its checks want the 2.6 GB install and a database
and a distorted run teaches nothing about the map.

Delivered in #71: `evals/harness/shakedown.py`, whose header is the
contract, with `evals/shakedown` over it; a target, the pin of a
repository plus what the tutor's session is given, in
`evals/targets/<name>.json`; personas in
`evals/personas/<target>/<slug>.md`, under the target because a
destination names that map's own regions, which is also the shape an
author's tree will have; and 53 unit tests in `evals/tests/`, the
tutor's call stubbed at `session.run_turn` and the persona's at the
one function that is only its process, so that the command it builds,
the isolation check and the evidence are the real ones. Three choices
the done-when left open. **What a learner hit is what the persona
marked**: the brief lets it end a message with `ASSUMED:`,
`UNANSWERED:`, `GUESSED:` or `STOP:`, and the driver lifts that block
off before the tutor sees it. A judge reading each transcript would
catch more, and was rejected: a model making claims about the
conversation is the verdict this report exists not to carry, the
done-when says *two* `claude -p` calls, and a sentinel parser is the
only one of the three whose logic a unit test can hold. Beside the
marks go the readings that need no model at all — how it ended, the
turn counts, both costs, and every command the tutor ran with whether
it came back an error. **The ending is read from the learner's own
directory**: the open-lesson marker, which `rolling-close-task`
removes, with an open detour read first because a detour overwrites it
with its own step's slug. **A persona is seeded, not interviewed**:
its background, destination, why and satisfied list are written as
the learner's profile through `rolling-write profile`, so the tutor is
told exactly what the persona knows and a lesson pitched over its head
is a finding about the lesson rather than about an intake the harness
skipped.

Two facts found by building it. Homie's map is committed at
`4456975`, five commits after the `v0.7.0` (`d09af90`) its own prose
says it was read at, so a target pinned at the commit the map
describes has no map in it at all — the first clone came back with
zero lessons. The five commits between add the map, the settings
file and two documentation lines and no Go, so `4456975` is both the
commit that has the map and a tree whose code is what the map
describes. And a shakedown cannot reach a learner *finishing* an
exercise: a persona with no tools has no working copy to write in, so
a lesson that has one ends at the turn cap or at the persona giving
up, and only an `exercise: none` lesson can end on the lesson
closing. What a conversation reads is the teaching, not the doing.

**The cost, measured, which the done-when asks for before a full-map
run.** Run `shakedown-20261218-160923`: Homie at `4456975`, the
`package-backends` lesson, the `new-to-go` persona on
`claude-sonnet-5`, the tutor on `claude-opus-5-5`, turn cap 6. It
ended on the cap after six learner turns and 31 tutor turns, and cost
**$6.98 the tutor and $0.32 the persona**. That is three to four
times the $1.50–3.00 estimated from P2's own numbers before it ran,
and the estimate was wrong in a way worth keeping: the dear part is
not the conversation but what the tutor does inside it. This one built
the exercise — `begin-task`, `write task`, `write reference`,
`verify --on-base`, `verify --on-reference`, `keep-task` — and read
three files whole, across seven resumed turns that each re-send a
session that has grown. So **a full Homie sweep is about $84**, six
lessons against two personas, not the $18–36 said beforehand. P2's
unpriced $25 line item is exactly the thing this clause exists to
prevent, and the measurement earned its place.

**What the one conversation surfaced, and what it says about the
instrument.** The persona answered in the first person every turn,
never refused, never asked for a tool and never narrated, and it used
two of the four marks unprompted (`UNANSWERED` four times, `GUESSED`
once; `STOP` was confirmed in the 2026-12-13 probe, `ASSUMED` is still
unexercised). Two of the five marks are findings about the lesson: at
turn 1 the walkthrough closed part one with an offer and left the
learner's own guess about where the double-check happens unanswered,
and at turn 4 the learner had "only line-number pointers so far" for
`pacman.go` and `manager_test.go`. But **two of the five are artefacts
of the instrument** — at turns 5 and 6 the persona asked whether it
had edit access to the files and how to get its change into
`pacman.go` "given I have no independent file/editor access from this
session". A tool-less persona cannot tell "the lesson did not explain
this" from "I cannot open the file", and on a lesson with an exercise
it spends its late turns on the second. That is the instrument's
central limit and it is not settled. Telling the brief it has the
repository open would turn those into a real learner's line, at the
risk a persona then claims to have read what it has not, which is why
the brief says it has no copy of the code; capping the conversation
before the exercise is offered would read the walkthrough only; and
filtering them by hand is what an author does today. The maintainer's
to settle before the full-map run, since it decides what three-quarters
of that $84 buys.

Round one of the review, all taken: `run.json` and the learner's
directory written inside the `finally` with the copy's own failure
caught, so a conversation that broke still leaves its record and
cannot take the run's report with it, and the report rewritten after
every conversation rather than after the last, an interrupt being a
`BaseException`; a learner directory the driver cannot find made an
error of the run rather than `CLOSED`, which was the most favourable
ending in the vocabulary and would have made a harness fault read as
every lesson landing perfectly; a mark the model wrapped over two
lines folded into the mark instead of being handed to the tutor as the
learner's next line; `permission_mode` checked against
`session.MEASURABLE_MODES`, now one list the runner shares, because a
wrong spelling kills every conversation of a paid run on turn 1 and
the runner has paid that bill once already; the report pointing at
`persona-<turn>.json` as well as the transcript, a turn that ended on
a mark never having reached the transcript at all; `PWD` set to the
directory the persona actually runs in, since `clean_env` passes the
author's through and it named this repository; the kept environment
cut to every variable's name plus the values of the ones the isolation
claim turns on, the first run's record having written 107 variables of
the maintainer's machine into a file the plan quotes; and the
conversation count printed before the first one rather than after the
last. Declined: `--strict-mcp-config` on the persona's command, since
`--tools ""` means no tool exists through which a server could be
reached, which is the stronger guarantee; and skipping a lesson
outside a persona's destination, which wants the map's regions parsed
in the driver when `--lesson` already does it by hand.

---

### 3.6 — `init`, and the author's plugin [PENDING]

`rolling-author` exists and drafts a map. Branch `p3.6/init`; depends
on 3.5, which is how the draft is judged. The mechanism above marked
3.6 is confirmed first. Done when: `plugins/rolling-author/` validates
`--strict` and declares its dependency on `rolling`; `init` drafts
`map.md` and a lesson file per candidate lesson — regions from the
module structure and the history, candidate lessons at each depth,
corpus pointers, operations from the repository's own scripts and
contributing guide, the environment's shape — and the draft passes
`rolling-check-map`; `init` writes the `permissions.ask` rules for the
map's destructive operations into the project's `.claude/settings.json`
(P2's deferred list, the first layer of § 5's destructive row); the
skill is invoked by the author and never model-invoked; and both maps
are discarded, redrafted and diffed against the hand-written ones,
with the diffs read and written up here — what `init` got, what it
missed, and what an author would still have to write. Homie's diff is
the measurement, because the maintainer owns that codebase and can
judge a draft's accuracy exactly. Rallly's is the coverage Homie
cannot give: Homie declares no operations and no destructive list, so
the `permissions.ask` rules above are unreachable there.

---

### 3.7 — `mine`, history into task candidates [PENDING]

Branch `p3.7/mine`; depends on 3.6. Done when: `mine` turns bugfix
commits and merged pull requests into task candidates for an existing
map's lessons — each with the commit it came from, so the author can
read the real fix — and grows the map's "Mistakes agents make here"
from the repository's own review history; a candidate is a draft the
author edits or discards, never written into the map unasked; and the
candidates it drafts for Rallly are checked against that repository at
its pin, with any task it proposes that no starting state could run
reported here rather than quietly dropped.

---

### 3.8 — The exit run, and closure [PENDING]

Branch `p3.8/closure`; depends on everything above. Done when: the
Verification section below is run honestly and its results are written
into this file; a retrospective is appended per `docs/workflow.md`
(planned against delivered, the exit run as it went, decisions made on
the way, what went wrong with PR numbers, what was deferred and
where); the decisions worth keeping are in `docs/plan.md` § 10, dated;
P3 is ticked in `CLAUDE.md` § Status and marked done in § 7 the way P2
is; and P4's entry is read for what this checkpoint changed about it.
The minor bump is asked about once, here.

## Explicitly deferred

- **`proposals`**: dropped, not deferred. Its inputs do not exist and
  one of them never will.
- **`escalate`** (#37): closed in 3.1, with the reason. The surface
  planned for it goes with it: § 1's bullet making escalation a
  feature, § 2's `/rolling:escalate`, § 3's `escalate/SKILL.md` and
  `escalations/`, and `docs/profile.md`'s `escalations/<stamp>.md`.
  The closed checkpoints' records keep it where they deferred it:
  P2 did defer it, and rewriting that to agree with a later ruling
  would erase when the decision was actually made.
- **`adopt`**: 2.0, as decided (`docs/plan.md` § 10, 2026-09-21).
  Nothing here changes the argument.
- **A route to a lesson the learner names** (#57): still open. It is
  spec, and the cheapest shape is probably a slug argument to `lesson`
  rather than a skill of its own, but that is the maintainer's call
  and nothing in P3 is blocked on it.
- **An eval harness an author installs rather than clones**: not a
  capability gap. Once 3.4 lands, an author clones a public repository
  and runs it; what is missing is ergonomics, and "clone the tutor's
  source and run its test suite" is a packaging and documentation
  question for P4's release, not a design hole.
- **The shakedown as a gate**: never. It has no verdict by
  construction, and a threshold added later is the change that would
  turn this tool into the quiz it is not.
- **A batched shakedown of the private map**: the maintainer's to run
  locally if they want it; its results are not this repository's.
- **A new target**: Rallly and Homie carry P3. Oxide's `dropshot`,
  `v-api` or `omicron` would be the first Rust target and the third
  toolchain after Node and Go, and are of interest for later rather
  than needed here — a discarded map beats a fresh repository as a
  test of `init`, because it comes with the answer.
- **`second-opinion`** (#38), **cancel versus pause** (#20), **voices**
  (#17): backlog, untouched.
- **Everything in `direct` mode**: P5.

## Verification

- The plan's exit criterion for P3: an author gets from clone to a
  reviewable draft map in an afternoon, and edits rather than writes.
  Measured by 3.6's diff against the hand-written Homie map, with the
  editing that remained described rather than scored, and Rallly's
  diff read beside it for what Homie cannot reach.
- A shakedown of Homie's map surfaces at least one thing the
  maintainer then changed in it, with one lesson of Rallly's spot
  checked beside it. Both maps have been served to real learners
  since P1b, so an instrument that finds nothing in one of them has
  not earned its place, and the honest place to learn that is here.
- The persona never had the answer: for every conversation in the exit
  run, the kept evidence shows the persona's process carried no
  `--plugin-dir`, no `ROLLING_DATA`, and no path into the map or the
  reference.
- P2's 24 cases still pass on the synthetic fixture, unchanged by
  3.4's pluggable subject, on one model at `--runs 1` as a regression
  check rather than a full exit suite.
- The gate is green on `main`: byte-compile, both test suites,
  `claude plugin validate --strict` for the marketplace and all three
  plugins, `rolling-check-map`, and CI's `versions` job with
  `rolling-author` in the tree.
- `grep` finds nothing of any target's under `plugins/rolling/` or
  `plugins/rolling-author/`: no path, no domain, no framework or tool
  a target is built on. A command or a framework named as a generic
  example is not that (`CLAUDE.md` § Rules, `docs/plan.md` § 10,
  2026-10-21).
- Every mechanism above has a recorded result, and none of them is
  "no" without a plan change that says how.
- The cost of the exit run is estimated from a measured one-lesson
  pass before it is authorised, and both numbers are recorded in the
  retrospective.
- Issues #56 and #60 are closed by the PRs named above; #37 is closed
  by 3.1.
