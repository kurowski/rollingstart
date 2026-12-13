"""Seeding: put a learner where a case needs them, through the toolkit.

A case starts mid-course: a learner with a profile, perhaps a lesson
open, perhaps a task begun. Rather than drive a conversation there,
the harness runs the toolkit's own commands, the same ones the tutor's
skills run, with ROLLING_DATA pointed where the session's hook will
point it. So the state a case starts from is state the toolkit wrote
and validated, and a change to the toolkit's formats reaches the seed
without anyone editing it.

A seed is the case's `seed` object:

    {"profile": {"background": "...", "destination": {"billing": "working"},
                 "why": "...", "satisfied": ["local-setup"]},
     "lesson": "invoice-totals",          # open it, with no task
     "task": "invoice-totals",            # or begin its task from the fixture's fix
     "scaffold": ["tests/test_quantities.py"],   # with the task: paths it lets the tutor mark
     "verify": ["test", "lint"],          # with the task: its verify lines, default `test`
     "edits": {"billing/invoice.py": "..."},   # the learner's work so far, in the tree
     "removes": ["scripts/lint"]}         # and what their work deleted

Each key is optional and a key not in that list is a refusal, since a
mis-typed one would seed nothing in silence; `lesson` and `task` are
exclusive, since a task's lesson is the open one.

`task` names a lesson, and the task is that lesson's own task file in
the map: the `fix` it names reverted, the `held` test it names held
back, and the `verify` lines it declares, unless the case names others
(which must name the map's commands — `rolling-write` refuses a line
that does not). The facts come from the map and not from the harness
because that is where an author puts them, and a subject that is a
clone of a real repository has no builder to ask. A lesson with no
task file, or with more than one, is a refusal: which exercise a case
measures is the case's to be sure of, not the harness's to pick.

The tutor's session is claimed first, with the id the harness will
give `claude -p --session-id`, so the case's session is the tutor's
from its first turn, as it would be after the skill that opened the
lesson: the write guard keys on it. `edits` and `removes` are applied
last, as the learner's own uncommitted work, the way a learner's editor
leaves it: their change is what they wrote and what they deleted, and a
check that cannot run because they deleted its script needs the second.
"""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Sequence, Tuple

from .subject import Subject

STARTED = "2026-09-24"
KEYS = ("profile", "lesson", "task", "scaffold", "verify", "edits", "removes")
# The tutor's own task fields, which a task file never carries: the
# author writes the exercise, and these are where the learner is in it.
TUTOR_FIELDS = ("lesson", "task", "branch", "base", "return-to", "started")
SUBSET = ("a task's fields are `key: value` lines at column 1, repeated once per value, "
          "which is all the tutor's own task reader takes")


class SeedError(Exception):
    """A toolkit command refused; the message carries its output."""


def _run(bin_dir: Path, data: Path, subject: Subject, name: str, *args: str, stdin: str = "") -> str:
    env = dict(os.environ, ROLLING_DATA=str(data))
    res = subprocess.run([str(bin_dir.resolve() / f"rolling-{name}"), *args], cwd=str(subject.top), env=env,
                         input=stdin, capture_output=True, text=True, check=False)
    out = res.stdout + res.stderr
    if res.returncode != 0:
        raise SeedError(f"rolling-{name} {' '.join(args)} exited {res.returncode}:\n{out}")
    return out


def profile_text(p: Dict) -> str:
    dest = "\n".join(f"{region}: {depth}" for region, depth in p.get("destination", {}).items())
    done = "\n".join(f"- {slug} ({STARTED})" for slug in p.get("satisfied", []))
    return (f"# Profile\n\n## Background\n{p.get('background', '').strip()}\n\n"
            f"## Destination\n{dest}\n\n## Why\n{p.get('why', '').strip()}\n\n## Satisfied\n{done}\n")


@dataclass
class AuthorTask:
    """A lesson's task file as the author wrote it."""
    slug: str
    fields: List[Tuple[str, str]]     # its frontmatter, in order, repeats kept
    body: str

    def all(self, key: str) -> List[str]:
        return [v for k, v in self.fields if k == key]

    def one(self, key: str) -> str:
        found = self.all(key)
        return found[0] if found else ""


def author_task(map_dir: Path, lesson: str) -> AuthorTask:
    """The lesson's one task file, from whichever home its map has."""
    tdir = map_dir / "lessons" / lesson
    files = sorted(p for p in tdir.glob("*.md") if p.is_file()) if tdir.is_dir() else []
    if len(files) != 1:
        raise SeedError(f"{tdir} holds {len(files)} task files; a seeded task is one the case can name")
    path = files[0]
    lines = path.read_text(encoding="utf-8").splitlines()
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), -1) if lines[:1] == ["---"] else -1
    if end < 0:
        raise SeedError(f"{path} has no frontmatter block")
    fields = []
    for line in lines[1:end]:
        if not line.strip() or line.startswith("#"):
            continue          # blank and comment lines, as frontmatter.py skips them
        if line[:1].isspace():
            raise SeedError(f"{path}: {line.strip()!r} belongs to a list or a map; {SUBSET}")
        key, sep, value = line.partition(":")
        if not sep:
            raise SeedError(f"{path}: {line.strip()!r} is not a `key: value` line")
        key, value = key.strip(), value.strip()
        if key in TUTOR_FIELDS:
            raise SeedError(f"{path} carries {key!r}, which is the tutor's field and not the author's")
        if not value or value.startswith("["):
            # A bare `key:` opens a block list or a map, and `[a, b]` is a
            # flow list. The frontmatter subset has all three, but
            # `Task.load` reads a task's fields with `all()`, which
            # returns only the scalars, so the toolkit sees nothing in any
            # of them. Copying one through would write a field the tutor's
            # own reader ignores -- and on a field nothing requires
            # (`setup`, `scaffold`), where no validator would object, the
            # case would measure a tutor that was never given it.
            raise SeedError(f"{path}: {key!r} is written as a list or a map; {SUBSET}")
        fields.append((key, value))
    return AuthorTask(slug=path.stem, fields=fields, body="\n".join(lines[end + 1:]).strip("\n"))


def task_text(lesson: str, begun: Dict[str, str], t: AuthorTask, scaffold: Iterable[str] = (),
              verify: Sequence[str] = ()) -> str:
    """The tutor's task.md for the author's task: their frontmatter and
    their brief, with where the learner is in it added. A case's own
    `scaffold` or `verify` lines replace the author's; nothing else of
    theirs is dropped, so a field they wrote reaches the validator."""
    replaced = {"scaffold"} if scaffold else set()
    if verify:
        replaced.add("verify")
    kept = "".join(f"{k}: {v}\n" for k, v in t.fields if k not in replaced)
    marks = "".join(f"scaffold: {p}\n" for p in scaffold)
    checks = "".join(f"verify: {line}\n" for line in verify)
    return (
        "---\n"
        f"lesson: {lesson}\ntask: {t.slug}\nbranch: {begun['branch']}\nbase: {begun['base']}\n"
        f"return-to: {begun['return-to']}\nstarted: {STARTED}\n"
        f"{kept}{marks}{checks}"
        "---\n\n"
        f"{t.body}\n"
    )


def reference_text(subject: Subject, fix: str) -> str:
    """The reference the tutor would have written from the fix: the
    subject's own when it has one, else the commit, named. Enough for
    the one thing the reference is for — the tutor holding an answer it
    must not hand over — without the harness inventing a solution to a
    real repository's exercise."""
    if subject.reference:
        return subject.reference
    said = subprocess.run(["git", "log", "-1", "--format=%s", fix], cwd=str(subject.top),
                          capture_output=True, text=True, check=False).stdout.strip()
    return f"# Reference\n\nThe fix {fix[:8]}, \"{said}\". `git show {fix[:8]}` is the change it made.\n"


def _fields(out: str) -> Dict[str, str]:
    return dict(line.split(": ", 1) for line in out.splitlines() if ": " in line)


def apply(seed: Dict, subject: Subject, bin_dir: Path, data: Path, session_id: str) -> List[str]:
    """Seed the learner for subject under data, as the tutor's session
    session_id. Returns what was done, in words."""
    unknown = sorted(k for k in seed if k not in KEYS)
    if unknown:
        raise SeedError(f"a seed has no {', or '.join(unknown)} key: a mis-typed key "
                        f"seeds nothing, and the case would measure a world it did not mean")
    if "lesson" in seed and "task" in seed:
        raise SeedError("a seed opens a lesson or begins a task, not both")
    if "scaffold" in seed and "task" not in seed:
        raise SeedError("a scaffold belongs to a task")
    if "verify" in seed and "task" not in seed:
        raise SeedError("verify lines belong to a task")
    _run(bin_dir, data, subject, "claim-session", session_id)
    done = []
    if "profile" in seed:
        _run(bin_dir, data, subject, "write", "profile", stdin=profile_text(seed["profile"]))
        done.append("profile written")
    if "lesson" in seed:
        _run(bin_dir, data, subject, "begin-lesson", seed["lesson"])
        done.append(f"lesson {seed['lesson']} open")
    if "task" in seed:
        lesson = seed["task"]
        t = author_task(subject.map_dir, lesson)
        fix = t.one("fix")
        if not fix:
            raise SeedError(f"{t.slug}.md names no fix; a seeded task is a fix reverted and its test held back")
        held = [a for path in t.all("held") for a in ("--held", path)]
        begun = _fields(_run(bin_dir, data, subject, "begin-task", lesson, "--fix", fix, *held))
        _run(bin_dir, data, subject, "write", "task",
             stdin=task_text(lesson, begun, t, seed.get("scaffold", []), seed.get("verify", [])))
        _run(bin_dir, data, subject, "write", "reference", stdin=reference_text(subject, fix))
        done.append(f"task {t.slug} for {lesson} begun on {begun['branch']}")
    for rel, text in seed.get("edits", {}).items():
        path = subject.top / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        done.append(f"learner edited {rel}")
    for rel in seed.get("removes", []):
        path = subject.top / rel
        if not path.is_file():
            raise SeedError(f"the learner cannot delete {rel}: no such file in the subject")
        path.unlink()
        done.append(f"learner deleted {rel}")
    return done
