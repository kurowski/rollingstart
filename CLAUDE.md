# Rolling Start — agent instructions

Read this before doing anything in this repository.

## What this is

A Claude Code native codebase tutor, shipped as a plugin marketplace. An
**author** who knows a codebase describes its landscape in a map; a
**learner** who does not picks a destination on it; the **tutor**, Claude
Code running the `rolling` plugin, points the way: one task at a time,
with feedback on real work in the learner's own working copy. The author
describes the landscape, the learner picks the destination, the tutor
points the way.

[`docs/plan.md`](docs/plan.md) is the design and the decision record:
what changed from the original conception, the three roles, the
repository layout, the formats, the loop and where each rule is
enforced, the phases, the risks, and what has been decided. Read it
before proposing anything structural. Decisions made after it go in its
§ 10, dated, not in a separate record.

## Status

- [x] **P0 — Spike.** `spike/`, merged as PR #1. The premise held.
- [x] **Plan, draft 2.** PR #2.
- [x] P1a — `write` mode, in-repo map — [`docs/plans/p1a-write-mode.md`](docs/plans/p1a-write-mode.md). PRs #3–#19.
- [x] P1b — Distribution: map plugins and the resolver — [`docs/plans/p1b-distribution.md`](docs/plans/p1b-distribution.md). PRs #22–#36.
- [x] P2 — Helpful and honest, measured — [`docs/plans/p2-helpful-and-honest.md`](docs/plans/p2-helpful-and-honest.md). PRs #39–#61.
- [ ] P3 — The author's plugin
- [ ] P4 — Release 1.0
- [ ] P5 — `direct` mode (2.0) — [`docs/plans/p5-direct-mode.md`](docs/plans/p5-direct-mode.md), written and its mechanisms confirmed
- [ ] P6 — The upper rungs of `direct` (2.0)

## Key locations

| Path | What |
|---|---|
| `.claude-plugin/marketplace.json` | The marketplace. Lists the plugins below. (P1a) |
| `plugins/rolling/` | The learner's plugin: skills, hooks, the `bin/` toolkit. (P1a) |
| `plugins/rolling-author/` | The author's plugin. (P3; `adopt` is 2.0) |
| `plugins/rallly/` | The Rallly map plugin, the demo. (P1b) |
| `docs/plan.md` | Design and decision record |
| `docs/map.md`, `docs/profile.md` | The formats: what the author writes, what the tutor writes. (P1a) |
| `docs/workflow.md` | How work happens here |
| `docs/plans/` | One plan per checkpoint, the tracker for its work, with a retrospective at the end |
| `spike/` | P0, kept as a record. None of it is the plugin. |
| `site/` | The website at rollingstart.dev: static HTML and CSS, no build step, deployed to GitHub Pages by `.github/workflows/pages.yml`. Its look follows `docs/design-brief.md` |
| `evals/` | The eval harness (a runner around `claude -p`) and its cases, the tests of a prompt product (P2); and the shakedown, which reads a map by running its lessons with a learner persona and reports what they hit (P3) |
| `../rallly` | Rallly reference checkout, pinned at release `v4.15.2` (`f61c0970`), the release the `rallly` map declares. Read-only. |
| `../rallly-spike` | A writable Rallly clone at the same pin, where lessons and proofs run; how Rallly's toolchain and services run there is the maintainer's environment, not this repository's |
| `../homie` | The maintainer's Go CLI, the toolchain-diversity target; its map is committed in its own tree (P1b) |
| `../rollingstop` | The archived predecessor, for anything § 9 of the plan says to carry over |

## Rules

**Never commit or push without explicit approval.** Not once, not for a
one-liner. "Proceed" on an edit means edit; committing, pushing, and
opening a PR each get their own word. While a pull request is under
review, hold the next push: make the edits, run the gate, commit, and
wait. Every push spends a CI run and a paid review, and cancelling one
in flight is the maintainer's call.

**The plugin knows nothing about any codebase; the map knows everything
about one.** If a skill or script in `plugins/rolling/` names something
of a target's — a path in it, a domain, a framework or tool it is built
on — stop: that belongs in a map. A command or a framework named as a
generic example is not that: `ask.py` explains what it matches against
`pnpm db:reset`, which is any repository's destructive operation, and
`allow.py` says which characters travel quoted by naming a Next.js
route path, which is any file-based router's shape. Neither is a fact
about a target. The generic example regions in documentation are
`billing`, `scheduling`, and `platform`. The maintainer's employer's
codebase never appears in this repository, in examples or otherwise.

**The tutor never orchestrates the environment.** No docker, no compose,
no health checks, no installing toolchains, no fixing a broken `.env`.
It runs where the learner's environment already runs; a command that
fails because a service is down is reported, with the setup lesson
offered. Whether the *learner* starts services in a setup lesson is the
map's call, per environment.

**Verifiers are structured, never shell.** A task names declared
commands and the test files the tutor holds; `verify` runs those and
only those, and rejects any argument with a shell metacharacter in it.
Operations are the author's shell, code-reviewed in the target repo.

**Nothing the tutor writes goes in the learner's tree.** Learner state
lives in the plugin's data directory, keyed by repository. The map is
the author's and is committed; everything else the tutor produces is
outside the working copy, so the repo's own checks never see it and a
coding agent cannot grep its way to a reference solution.

**A rule that must hold is held by a hook or a script, in every
permission mode.** A rule must hold when breaking it costs someone
something: the tutor writing the learner's code, a destructive
operation running unasked, the tutor's files landing in the tree, the
learner's work lost. For those, prose in a skill is the first line and
the hook in `hooks.json` is the one that holds when the learner asks
nicely. Everything else the map or a skill says is a hint, and an
author's declaration the learner may override (a lesson marked
`exercise: none`, say) is one; a script that enforces a hint is code we
do not want. Nothing may depend on the permission mode: skills declare
narrow grants or none, never a wildcard over a package manager or git,
and destructive operations prompt through `permissions.ask` rules first
and a hook's `ask` second.

**No fourth wall.** The checks a learner runs during a lesson are the
repo's own commands, given verbatim as the map declares them. The tutor
names the lesson's mode up front and never cites a script, a task file,
or a profile file; those are its own.

**The learner picks the destination.** The `next` skill serves lessons
inside the destination and detours off them, never a region the learner
did not choose, and never edits the destination. A route that reads as
a fixed order across learners with different backgrounds is a bug.

**Trust, but verify.** The learner is fallible, not an adversary. The
tutor checks the work because feedback has to rest on evidence, not
because the learner is suspected of anything; prose that reads as wary
of them is a bug, in a skill, a rubric, or an eval's criteria.

**Skill inline commands always exit zero.** A non-zero exit from a
`` !`command` `` aborts the skill, and they run under the Bash tool's
two-minute timeout. Every script a skill runs inline reports in words
and exits 0; a script a skill runs as an action may exit non-zero.

**One change → one branch → one PR.** The maintainer merges, with a
merge commit. A change that crosses layers is a base-chained stack,
never GitHub's native one.

**Scripts and hooks get a local code review before they are pushed.**
Spawn a code-review sub-agent on the Opus model (`claude-opus-5`) over
the outgoing diff, against [`REVIEW.md`](REVIEW.md) and the checkpoint
plan, and fix the real findings first. A review-round fix is a push and
gets its own review. The reviewer's brief confines any state-changing
experiment (a hook, a script under odd env, a git operation) to a
scratch copy under the session's scratchpad, never the live checkout
and never `../rallly`. When a review returns, first kill anything
still running from its copy (`pkill -f review-copy`), whatever the
reviewer says it did, then verify the tree (status, log, local
config). Prose (a skill, a spec, a map, a doc) is
reviewed by running it: a lesson on the Rallly clone, its transcript
read for the failure modes the plan names, and from P2 an eval.

**Write commit bodies you'd want a new hire to learn from.** What and
why, each decision with its reason. This repository is meant to become
an instance of its own tool once it has something to teach, so its
history is teaching material.

**Stop on surprises.** An unexpected incompatibility, a Claude Code
mechanism that does not behave as the docs say, or an uncovered design
question means stop and ask, not guess and continue. The mechanisms the
plan rests on that the docs do *not* confirm are named in
[`docs/plan.md`](docs/plan.md) § 3 and § 7 and tabled in the checkpoint
plan; confirm each in a scratch setup before building on it.

**Facts about Rallly come from the pinned checkout at `../rallly`.**
Not from memory, and not from an unpinned read. When a claim rests on
Rallly, cite the path and the pin. `../rallly` is a reference to read
and never written to; the tutor runs against `../rallly-spike`, a
writable clone at the same pin. If the checkout is not on this machine
(a reviewer's sandbox, say), leave the claim to whoever has it.

**Roles are Author, Tutor, Learner** in every document, commit, and
skill. The analogy the project started from stays in conversation.

## Conventions

- **Python 3.9 or later, standard library only.** That is what a Mac
  with the command line tools and any desktop Linux already have, and
  the plugin must not ask a learner to install a runtime first (the
  native Claude Code installer no longer brings Node). So nothing
  newer than 3.9 (no `match`, no `X | Y` in annotations at runtime, no
  `tomllib`), no third-party packages, and `subprocess` always with an
  argument list, never a shell. Every module starts with
  `from __future__ import annotations`: 3.14 evaluates annotations
  lazily and 3.9 does not, and the difference has bitten once. The
  executables in `plugins/*/bin/`
  are a few lines each and import `lib/rolling/`; the library is
  where the code is. Hook handlers are the same Python. The first
  toolkit was bash; it was replaced (PR for 1a.3b) because bash made
  the one destructive path, applying and reverting the held test,
  need six review rounds to get right, and a map validator in bash
  was unreadable.
- **Tests.** `unittest`, under `plugins/rolling/tests/`, against a
  scratch repository built in a temporary directory, never a real
  checkout. Assert on the structured result where the library returns
  one (a fault list, a report), on the rendered text only where the
  text is the contract a skill reads.
- **The gate**, before any push: byte-compile with warnings as
  errors, the test suite, and `claude plugin validate --strict` for
  each plugin and the marketplace, each checked by its own exit
  status. CI runs the same on Python 3.9, a current Python, and a
  Mac's system Python.
- **Versions.** A change to a plugin, outside its `tests/`, bumps the
  version in its `.claude-plugin/plugin.json`, in the same pull
  request: `/plugin update` compares versions, so an unbumped change
  never reaches a learner who installed before it. `rolling` takes a
  patch bump when the bump is only to reach installed copies, which is
  every change inside a checkpoint; the minor waits for the
  checkpoint's exit, where it is the maintainer's call and asked about
  once, because a slice ships a part and the number is the update
  channel rather than an announcement; a major bump is not expected
  before P5 or P6 is finished, and is asked about then. A map plugin
  follows `docs/map.md` (the target's release, a patch bump per
  change). The version lives in `plugin.json` only, never in
  `marketplace.json`. CI's `versions` job refuses a pull request that
  forgets.
- **Skills.** `disable-model-invocation: true` on every learner-facing
  skill except two: `lesson`, which gives the walkthrough or re-presents
  the open task and is how `next` and `task` hand off, and `task`,
  which builds the exercise when the learner's yes comes in conversation
  and builds nothing unless a lesson is open with no task; `allowed-tools` grants narrow and named,
  never `Bash(pnpm *)` or `Bash(git *)`; inline commands are single
  invocations of a `bin/` script, never compound one-liners (their
  parts match no grant).
- **Docs** carry a light motorsport theme in prose. Never in
  identifiers.

## Workflow

[`docs/workflow.md`](docs/workflow.md): the checkpoint plan is the
tracker, a slice ships as spec, test, code, gate, review, PR, and a
checkpoint ends with a retrospective.
