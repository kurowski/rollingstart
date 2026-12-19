# Workflow

How work happens here. One page, because the project is small: a
handful of shell scripts, two or three hook handlers, and a set of
skills, specs, and maps that are prose. The process the predecessor
carried, milestones with project boards, tracking issues with native
sub-issues, an ADR directory, and four skills to drive them, was built
for a team on a large system and is recorded in this file's first
version in git history; what follows is what survived contact with a
plugin.

Rolling Start is built primarily by AI agents with a human maintainer,
in public, on purpose: the process is part of what this project is
demonstrating.

## Where things live

| Path | What |
|---|---|
| [`docs/plan.md`](plan.md) | Design and decision record. Decisions made after it go in § 10, dated. |
| [`docs/map.md`](map.md), [`docs/profile.md`](profile.md) | The formats: what the author writes, what the tutor writes (P1a.2) |
| [`docs/plans/`](plans/) | One plan per checkpoint (P1a, P1b, …, P5): its sub-scopes, a paragraph each, are the tracker; each PR flips its own to `[COMPLETE]`, and the plan ends with a retrospective. Detail lives in the artifact a sub-scope describes, not in the plan. |
| [`evals/`](../evals/) | The eval harness and its cases: the tests of the tutor's behaviour (P2) |
| [`spike/NOTES.md`](../spike/NOTES.md) | What P0 found, as it happened; the register a retrospective is written in |

GitHub carries the PRs. Issues are a backlog, not a tracker: file one
for something found mid-run that outlives the session, or a deferral
worth remembering, and close it with `Closes #N` when a PR does.

## How a slice ships

A sub-scope of the checkpoint plan, on its own branch off `main`,
named for it (`p1a.3/toolkit`). Before branching, read `CLAUDE.md`,
`REVIEW.md`, the sub-scope, and, for anything the spike prototyped,
the spike's version and what `spike/NOTES.md` says went wrong with it.

1. **Confirm the mechanism**, if the sub-scope rests on a Claude Code
   behaviour the docs do not spell out. In a scratch setup under the
   session's scratchpad, never a real checkout; record the result in
   the plan's table. Stop and ask when the answer is no.
2. **Spec.** A format change lands in `docs/map.md` or
   `docs/profile.md` first. A script's contract is its header comment.
   A skill's is its own `SKILL.md` and the loop in `docs/plan.md` § 5.
3. **Test**, for the toolkit: `unittest` under `plugins/rolling/tests/`,
   against the scratch world in `support.py`, failing first.
4. **Implement.** Python 3.9, standard library only, in
   `plugins/rolling/lib/rolling/`; the executables in `bin/` stay a
   few lines. Logical commits with real bodies.
5. **The gate**, each by its own exit status: byte-compile with
   warnings as errors, the test suite, `claude plugin validate
   --strict` for each plugin and the marketplace. CI runs the same on
   every PR and on `main`, on a current Python and on the 3.9 a Mac's
   command line tools ship; the commands live in
   `.github/workflows/ci.yml`.
6. **Review.** Scripts and hooks: a code-review sub-agent on Opus over
   the outgoing diff, per `CLAUDE.md` § Rules, real findings fixed
   before the push. A finding that names no harm is declined in a
   sentence rather than built around: `REVIEW.md` § Scope is the test,
   and a guard against what costs nobody anything is code we do not
   want. Prose: a run on the Rallly clone, transcript read, written up
   in the plan.
7. **PR.** Summary of what and why, a test plan, `Closes #N` if an
   issue exists. Then check that the automatic review posted, on every
   push: its findings, not only its job's status. A green review job
   has twice meant a review that said nothing (nine PRs of P1a ran the
   installer's no-op template; the second pass on #35 finished green
   with its comment stuck at "in progress"). On a docs-only pull
   request, read it if it has posted and let it go if it has not: a
   spec bug it names is still worth fixing, waiting on it is not.
   Acting on a review comment, a person's or the job's, is answered on
   its own thread: what was taken, the commit that took it, any test;
   for a declined one, why. The maintainer merges, with a merge
   commit, never a squash; the branch's own commits are the history.
   The PR flips its own sub-scope to `[COMPLETE]` and records its
   number there: the merge is what makes that true, and the number is
   known before the push — the latest issue or pull request plus one —
   so the flip rides in the branch's last commit.

A change that would be too large for one review (it crosses layers, or
runs past a few hundred lines) is a base-chained stack: each slice
branched off the one beneath it, opened with `--base <branch-below>`,
reviewed to settlement before the next is written. Never GitHub's
native stacked PRs.

Something the sub-scope did not anticipate goes into the same PR only
if it is small, clearly part of the sub-scope, and noted in the PR
body. Otherwise it is a backlog issue or a line in the plan's deferred
list.

## The eval suite

The tests of the tutor's behaviour, as distinct from its scripts:
`evals/run`, a harness around `claude -p` (its contract is the header
of `evals/harness/runner.py`). Each case seeds a learner in the
repository it names as its subject — a small synthetic fixture, or a
clone of a real one at a pin, with its map in that tree or in a
plugin — gives the tutor one learner line or a few, and grades what
came back; an LLM judge reads what only a reader can tell.

Run it by hand, never in CI: on a change to a skill that could move
the tutor's behaviour, on a new model, and at a checkpoint's exit.
It costs real money and a few minutes a case, so a run is the
maintainer's to authorise: say how many sessions and what they are
likely to cost, then wait for the word; the checkpoint plan records
what earlier runs actually cost. `evals/run --model <id>` for each
model the audience uses, `--case <glob>` to run a few; a summary
lands in `evals/results/<stamp>/summary.md`, which is ignored by git,
and the PR or the retrospective quotes it. It needs a credential for
the throwaway configuration each run uses: `claude setup-token`, saved
to `~/.config/rolling-evals/token`, mode 600. The harness's own logic
has unit tests in `evals/tests/`, and those are part of the gate.

A failing case is a finding about a skill, or about the case. Read
the run's `conversation.md` before deciding which.

## The shakedown

The author's instrument, where the eval suite is the tutor's:
`evals/shakedown`, which runs a map's lessons with a learner persona
and reports what a learner hit (its contract is the header of
[`evals/harness/shakedown.py`](../evals/harness/shakedown.py)). A
persona is a brief and a model, and its process is a second `claude -p`
with no plugin, no map, no learner directory and no reference, so it
cannot have seen the answer by construction rather than by
instruction. Nothing in the report is a verdict: what a lesson should
have said is the author's call, and the report's job is to put the
learner's own words in front of them with the transcript behind each
one.

Run it by hand, on the eval suite's terms: it costs real money per
conversation, and a run is the maintainer's to authorise, with the
conversation count and the likely cost said first. `--target` picks
the map, `--persona` and `--lesson` narrow the sweep, `--turn-cap`
bounds a conversation. A report lands in
`evals/results/shakedown-<stamp>/report.md`, which is ignored by git,
with every transcript and every persona process's own arguments and
environment beside it.

A shakedown cannot reach a learner finishing an exercise: a persona
with no tools has no working copy to write in, so a lesson that has
one ends at the turn cap or at the persona giving up, and what the
conversation reads is the teaching rather than the doing. A lesson's
checks still run, the tutor running them to show the learner the
failure the exercise is about. The driver's own logic has unit tests
in `evals/tests/`, part of the gate, with both model calls stubbed.

## When a checkpoint ends

Run its exit criterion honestly, on the target, and append a
`## Retrospective` to the plan: planned against delivered, the exit
run as it went, decisions made on the way (the ones worth keeping go
to `docs/plan.md` § 10, dated), what went wrong and how it was fixed
with PR numbers, what was deferred and where, what to carry forward,
what to change. Specific and unflattering; a retrospective that reads
as a success report is not doing its job. Then tick the checkpoint in
`CLAUDE.md` § Status and mark it done in `docs/plan.md` § 7 the way P0
is, and read the next checkpoint's entry for what this one changed
about it.

This is also where a plugin's minor bump is asked about, once, with
what the checkpoint gives a learner said in a sentence: the slices
took patches, and whether the whole adds up to a version is the
maintainer's call. A no is an ordinary answer; the number is the
update channel, and nothing is waiting on it.

## Commit messages

Write commit bodies you'd want a new hire to learn from: explain why,
not just what. Rolling Start builds tasks from git history, and this
repository is meant to become its own instance once it has something
to teach. A `wip` commit is a lesson we can't teach.
