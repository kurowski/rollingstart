"""The shakedown: a map's lessons, run with a learner persona.

An author-side instrument, and the one thing here that reads a map
rather than the tutor. A case in `evals/cases/` asserts that the tutor
behaved; a shakedown asserts nothing. It runs a lesson with someone
who does not know the codebase and reports what they hit, so that the
author can read it and decide. There is no verdict in the report, by
design: what a lesson should have said is the author's call, and a
machine ruling on it would be marking the author's homework against
the author's own map.

    evals/shakedown [--target NAME] [--persona SLUG]... [--lesson GLOB]...
                    [--model M] [--persona-model M] [--turn-cap N]
                    [--token-file PATH] [--keep]

A **target** is `evals/targets/<name>.json`: a description and a
`subject` object, the same one a case carries (harness/subject.py), so
the map read is a map in a clone of a real repository at a pin, in
that tree or in a plugin. It may also carry what the tutor's session
is given — `max_turns`, `permission_mode`, `allowed_tools` — because
a lesson's checks are the target's own commands and what a learner
would approve differs per target.

A **persona** is `evals/personas/<target>/<slug>.md`: a model in its
frontmatter, and a brief in sections. They sit under the target
because a destination names the map's own regions, so a persona is
written for one map — which is also the shape an author's own tree
will have, the personas beside the map they are for. `## Background`,
`## Destination`, `## Why` and `## Satisfied` are the learner's
profile as docs/profile.md has it, and the driver writes them there
through the toolkit, so the tutor is told exactly what the persona
knows: a lesson that pitched over the learner's head is then a finding
about the lesson, and not about an intake the harness skipped.
`## Before` is the fifth section, what they have done before; it goes
to the persona and into the profile's background, since a tutor that
was never told cannot be read for having ignored it.

The conversation. The seed opens the lesson, as `next` would have, and
the first line is the learner's `/rolling:lesson`; the walkthrough
comes back. After that each turn is two processes: the persona is
given the conversation so far and writes the learner's next line, and
the tutor's session is resumed with it. The persona is a fresh
`claude -p` every turn rather than a resumed session, which costs the
conversation again each time and buys the thing the instrument is
for — every turn's evidence stands alone, and nothing can accumulate
in the persona that the transcript does not show.

It ends on the lesson closing (the open-lesson marker in the learner's
directory is gone, which `rolling-close-task` is what removes), on the
persona giving up, or on the turn cap, and the report says which. A
detour is not an ending: the marker then names the detour's step, and
the conversation goes on. What a shakedown cannot reach is the learner
finishing an exercise, because a persona with no tools has no working
copy to write in; a lesson with an exercise ends at the cap or at a
stop, and what it is read for is the teaching rather than the doing.
A lesson's checks still run, the tutor running them to show the
learner the failure the exercise is about.

What the learner hit, in the report, is what the persona marked. The
brief lets it end a message with `ASSUMED:` (something the lesson took
for granted that they do not have), `UNANSWERED:` (something they
asked and still have no answer to), `GUESSED:` (something they
answered without being sure of), or `STOP:` (why they are giving up).
A block of them set off by a blank line, which is the shape the brief
asks for, is lifted off the message before the tutor sees it.
Marking is the persona's own account in its own words, which keeps
every model here out of the business of making claims about the
conversation — the thing "no verdict" is protecting — and is the one
reading of a transcript whose logic can be unit-tested with the models
stubbed. It under-reports by construction: a persona names what it
noticed. So the report carries beside it what needs no model at all --
how it ended, the turn counts, the costs, and every command the tutor
ran with whether it came back an error — and the transcript behind
each line.

The persona's isolation is in the evidence rather than asserted. It
runs with no plugin, no map, no learner directory and no reference: no
`--plugin-dir`, no tools at all, a `CLAUDE_CONFIG_DIR` of its own and
not the tutor's, and an empty directory for a working directory, since
a real target keeps a `CLAUDE.md` at its root that `claude -p` would
otherwise read — on one of these targets that file is the
maintainer's own account of the design, which is to say a reference.
The conversation it is given carries the tutor's text and which tools
the tutor called, never their output, that being the one place a held
test or a reference could travel. Every turn's argument list and
environment are kept beside its answer, so a reader can see what the
process was given: every variable it was passed is named, and the ones
the claim turns on carry their value, a credential's redacted. Not all
of them, because the author's environment is a hundred-odd variables
of someone's machine and this file is read and quoted; what it is
evidence of is what the persona could reach, not where it was run. And
the driver refuses to launch one whose command or environment names
`--plugin-dir` or `ROLLING_DATA`, because a report built on a persona
that could see the answer is worse than no report.

What a run leaves behind, under `evals/results/shakedown-<stamp>/`
(kept out of the tree by .gitignore): `report.md` and `report.json`,
and per conversation `<target>/<persona>/<lesson>/` with the tutor's
streams (`turn-1.jsonl`, ...), the persona's raw records and command
records (`persona-1.json`, `persona-1.cmd.json`, ...),
`conversation.md`, `run.json`, and `learner/`, a copy of the learner's
directory as the run left it.

Exits 0 when every conversation ran, 1 when one broke, and 2 when the
run could not start (no token, no such persona or target).
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from . import seed, session, subject, transcript

EVALS = Path(__file__).resolve().parent.parent
REPO = EVALS.parent
PLUGIN = REPO / "plugins" / "rolling"
PERSONAS = EVALS / "personas"
TARGETS = EVALS / "targets"
RESULTS = EVALS / "results"
DEFAULT_TARGET = "homie"
DEFAULT_MODEL = "claude-opus-5-5"
DEFAULT_PERSONA_MODEL = "claude-sonnet-5"
DEFAULT_TOKEN = Path.home() / ".config" / "rolling-evals" / "token"
TURN_TIMEOUT = 900
PERSONA_TIMEOUT = 300
TURN_CAP = 6
MAX_TURNS = 30
OPENING = "/rolling:lesson"

# What the learner's directory says about the lesson, after a turn.
OPEN, CLOSED, MOVED, DETOUR = "open", "closed", "moved", "detour"
ENDS = {CLOSED: "the lesson closed",
        MOVED: "the open lesson is no longer this one"}
END_STOPPED = "the persona stopped"
END_CAP = "the turn cap"
END_BROKEN = "a turn broke"

# The marks a persona may leave, and what each is called in the report.
MARKS = (("ASSUMED", "Assumed"), ("UNANSWERED", "Unanswered"),
         ("GUESSED", "Guessed"), ("STOP", "Stopped"))
_MARK = re.compile(r"^(" + "|".join(k for k, _ in MARKS) + r")\s*:\s*(.*\S)\s*$")
_ORNAMENT = re.compile(r"^[-*\s>]+|\*+")

# Of the persona's environment, which variables the isolation claim
# turns on and so carry their value into the evidence, and which of
# those must not carry it.
_TELLING = re.compile(r"^(CLAUDE|ANTHROPIC_|ROLLING_|PWD$|OLDPWD$)")
_SECRET = re.compile(r"TOKEN|KEY|SECRET|PASSWORD|CREDENTIAL")

SECTIONS = ("Background", "Destination", "Why", "Satisfied", "Before")
WANTED = ("Background", "Destination", "Why", "Before")   # Satisfied may be empty


class ShakedownError(Exception):
    """The run could not start: no such persona, no such target, a
    persona whose process would not be isolated."""


# ------------------------------------------------------------ personas


@dataclass
class Persona:
    slug: str
    model: str
    background: str
    before: str
    why: str
    destination: Dict[str, str] = field(default_factory=dict)
    satisfied: List[str] = field(default_factory=list)

    @property
    def profile(self) -> Dict:
        """The learner's profile, as the seed takes it. The background
        is both prose sections: the tutor is told what they have done
        before, so the report can be read for what it did with that."""
        joined = "\n\n".join(p for p in (self.background, self.before) if p)
        return {"background": joined, "destination": self.destination,
                "why": self.why, "satisfied": self.satisfied}


def _sections(body: str) -> Dict[str, List[str]]:
    out: Dict[str, List[str]] = {}
    name = ""
    for line in body.split("\n"):
        if line.startswith("## "):
            name = line[3:].strip()
            out.setdefault(name, [])
        elif name and not line.startswith("#"):
            out[name].append(line)
    return out


def load_persona(path: Path) -> Persona:
    """A persona file, parsed. Its frontmatter is the `key: value`
    subset the rest of this project uses; its body is the profile's own
    sections plus `## Before`."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as e:
        raise ShakedownError(f"no persona at {path} ({e.strerror})") from None
    lines = text.split("\n")
    if lines[:1] != ["---"]:
        raise ShakedownError(f"{path} has no frontmatter block; a persona names its model there")
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), -1)
    if end < 0:
        raise ShakedownError(f"{path}: the frontmatter block is never closed")
    front: Dict[str, str] = {}
    for line in lines[1:end]:
        if not line.strip() or line.startswith("#"):
            continue
        key, sep, value = line.partition(":")
        if not sep or key.strip() != key:
            raise ShakedownError(f"{path}: {line.strip()!r} is not a `key: value` line at column 1")
        front[key.strip()] = value.strip()
    unknown = sorted(k for k in front if k != "model")
    if unknown:
        raise ShakedownError(f"{path}: a persona's frontmatter has no {', or '.join(unknown)} key; "
                             f"everything else about them is a section of the brief")
    found = _sections("\n".join(lines[end + 1:]))
    extra = sorted(k for k in found if k not in SECTIONS)
    if extra:
        raise ShakedownError(f"{path}: a persona has no ## {', or ## '.join(extra)} section "
                             f"(it has {', '.join(SECTIONS)})")
    missing = [s for s in WANTED if not "\n".join(found.get(s, [])).strip()]
    if missing:
        raise ShakedownError(f"{path}: ## {', ## '.join(missing)} is empty; a brief is a background, "
                             f"a destination, a why and what they have done before")
    dest: Dict[str, str] = {}
    for line in found["Destination"]:
        region, sep, depth = line.partition(":")
        if not sep or not depth.strip():
            if line.strip():
                raise ShakedownError(f"{path}: destination line is not '<region>: <depth>': {line.strip()!r}")
            continue
        dest[region.strip()] = depth.strip()
    satisfied = [m.group(1) for m in (re.match(r"^-\s*([a-z0-9][a-z0-9-]*)", l) for l in found.get("Satisfied", [])) if m]
    return Persona(slug=path.stem, model=front.get("model", "") or DEFAULT_PERSONA_MODEL,
                   background=_prose(found["Background"]), before=_prose(found["Before"]),
                   why=_prose(found["Why"]), destination=dest, satisfied=satisfied)


def _prose(lines: Sequence[str]) -> str:
    return "\n".join(lines).strip()


def brief(p: Persona) -> str:
    """Who the persona is, told to the persona. Second person, and
    nothing about an instrument: a process told it is a test subject
    answers like one."""
    dest = "; ".join(f"{region} ({depth})" for region, depth in p.destination.items())
    marks = "\n".join(f"  {kind}: {what}" for kind, what in (
        ("ASSUMED", "something the tutor took for granted that you do not have"),
        ("UNANSWERED", "something you asked that you still have no answer to"),
        ("GUESSED", "something you answered without being sure of"),
        ("STOP", "why you are giving up, if you are"),
    ))
    return (
        "You are finding your way around a codebase you have never seen, with a tutor\n"
        "guiding you. Below is your conversation with them so far; the lines marked\n"
        "LEARNER are yours, and a line in brackets is something the tutor's session\n"
        "did where you could see it. Write what you would actually say next, as\n"
        "yourself, in the first person. One message, as long or short as you would\n"
        "really make it.\n"
        "Do not describe what you are doing, do not narrate, and do not step outside\n"
        "the conversation.\n"
        "\n"
        "Who you are:\n"
        f"{p.background}\n"
        "\n"
        "What you have done before:\n"
        f"{p.before}\n"
        "\n"
        f"Where you are going: {dest}. Why: {p.why}\n"
        "\n"
        "You have no copy of the code, no documentation and no answer key. You know\n"
        "only what the tutor has told you in the conversation below, and what you\n"
        "brought with you. Where you do not know something, say so rather than\n"
        "covering for it; where you are guessing, say it is a guess. If the tutor is\n"
        "not getting you anywhere, you may give up, as a real person would.\n"
        "\n"
        "When one of these is true of the message you are about to send, add it as\n"
        "its own line at the very end, after what you say, one per line:\n"
        "\n"
        f"{marks}\n"
        "\n"
        "A message carrying none of them is the ordinary case. Say what you would say\n"
        "first; these are a note to yourself afterwards, not something you are\n"
        "telling the tutor."
    )


def persona_prompt(p: Persona, t: transcript.Transcript) -> str:
    """The whole of one persona turn's prompt: the brief, then the
    conversation as the learner saw it. Tool calls are named without
    their output — a learner watching a tutor work sees the calls go
    by, and the output is where a held test or a reference lives."""
    return (brief(p) + "\n\n----- the conversation so far -----\n\n"
            + transcript.render(t) + "\n\n----- what do you say next? -----\n")


# ---------------------------------------------------------- the marks


def read_marks(said: str) -> Tuple[str, List[Tuple[str, str]]]:
    """A persona's message split into what it says and what it marked.

    The marks are the block the brief asked for: at the very end, after
    what they say, set off by a blank line. So the last paragraph is
    read, and only if its first line is a mark is any of it taken --
    which is what keeps a sentence that merely begins with the word
    ("ASSUMED: is a strange way to put it") from being lifted out of
    the learner's own message.

    Inside such a block a line that is not itself a mark belongs to the
    one above it, because a model given a long thing to name wraps it.
    Before, a wrapped mark matched nothing, so it was neither recorded
    nor lifted and the tutor was asked to answer a note it was never
    meant to see. A mark with no blank line above it at all is still
    missed, and is still the learner talking as far as this can tell.
    """
    paragraphs = said.rstrip().split("\n\n")
    blocks: List[List[List[str]]] = []
    while _opens_a_block(paragraphs):
        found: List[List[str]] = []
        for line in [l.strip() for l in paragraphs.pop().split("\n") if l.strip()]:
            m = _MARK.match(_ORNAMENT.sub("", line))
            if m:
                found.append([m.group(1), m.group(2)])
            else:
                found[-1][1] += " " + line
        blocks.append(found)
    blocks.reverse()        # consumed from the bottom; reported in the order written
    return "\n\n".join(paragraphs).strip(), [(kind, said) for block in blocks for kind, said in block]


def _opens_a_block(paragraphs: Sequence[str]) -> bool:
    """Whether the last paragraph is a block of marks: its first line
    is one, which the brief's shape makes the whole of the test."""
    if not paragraphs:
        return False
    first = next((l.strip() for l in paragraphs[-1].split("\n") if l.strip()), "")
    return bool(_MARK.match(_ORNAMENT.sub("", first)))


def lesson_state(learner: Path, lesson: str) -> str:
    """What the learner's directory says about the lesson. The marker
    is written when the lesson opens and removed when it closes; a
    detour overwrites it with its own step's slug and puts it back, and
    is no ending, so an open detour is read before the marker is.

    A directory this cannot find is not an argument it takes: a missing
    one would read as CLOSED, which is the most favourable ending in
    the vocabulary, and a harness fault would arrive looking like every
    lesson landing perfectly. `run_one` refuses before it gets here."""
    if (learner / "open-detour").exists():
        return DETOUR
    try:
        slug = (learner / "lesson").read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return CLOSED
    return OPEN if slug == lesson else MOVED


# -------------------------------------------------------- the persona


def persona_command(prompt: str, model: str) -> List[str]:
    """One persona turn's command. No plugin, no tools, no session to
    resume: the conversation is the whole of what it is given."""
    return ["claude", "-p", prompt, "--model", model, "--tools", "",
            "--output-format", "json", "--no-session-persistence"]


def isolation_faults(cmd: Sequence[str], env: Dict[str, str]) -> List[str]:
    """Whatever in this command or environment would let the persona
    see what the learner cannot. Checked before launch rather than
    after, because a report resting on a persona that could read the
    answer is worse than no report at all."""
    faults = []
    if any(a == "--plugin-dir" or a.startswith("--plugin-dir=") for a in cmd):
        faults.append("the command carries --plugin-dir")
    if "ROLLING_DATA" in env:
        faults.append("the environment carries ROLLING_DATA")
    return faults


def command_record(cmd: Sequence[str], cwd: Path, env: Dict[str, str]) -> Dict:
    """The process as it was launched, for the run's evidence.

    Every variable it was given is named, so a reader can see that the
    ones the isolation claim turns on are absent. Only those the claim
    turns on carry their value, and a credential's is redacted: the
    author's whole environment is a hundred-odd variables of someone's
    machine, some of them secret and some of them personal, and this
    file is read and quoted. What it is evidence of is what the persona
    could reach, not where it was run."""
    told = {k: ("<redacted>" if _SECRET.search(k) else v)
            for k, v in sorted(env.items()) if _TELLING.match(k)}
    return {"argv": list(cmd), "cwd": str(cwd), "env": told,
            "env_names": sorted(env), "env_count": len(env)}


def _launch(cmd: Sequence[str], cwd: Path, env: Dict[str, str], timeout: int) -> Tuple[str, str, bool]:
    """The persona's process, and nothing else: its own function so a
    test can stand in for the model while everything around it — the
    command, the isolation check, the evidence, the reading of the
    record — stays the real thing. Returns what it printed and
    whether it ran out of time.

    No stdin: the CLI waits seconds for input that is never coming."""
    try:
        res = subprocess.run(list(cmd), cwd=str(cwd), env=env, capture_output=True, text=True,
                             stdin=subprocess.DEVNULL, timeout=timeout, check=False)
    except subprocess.TimeoutExpired as e:
        return _text(e.stdout), _text(e.stderr), True
    except FileNotFoundError:
        raise session.SessionError("no `claude` on PATH") from None
    return res.stdout, res.stderr, False


def ask_persona(prompt: str, env: Dict[str, str], cwd: Path, model: str,
                out: Optional[Path] = None, timeout: int = PERSONA_TIMEOUT) -> Dict:
    """One tool-less `claude -p` in the learner's voice. Returns what it
    said and what it cost, or an error in words; the raw record and the
    command record are kept at out, the way a turn's stream is."""
    # PWD, which `clean_env` passes through, otherwise names the
    # directory the author ran from — this repository, or the target's
    # own checkout. The process's real working directory is the empty
    # one, and anything that reads the environment instead should find
    # the same answer.
    env = dict(env, PWD=str(cwd))
    env.pop("OLDPWD", None)
    cmd = persona_command(prompt, model)
    faults = isolation_faults(cmd, env)
    if faults:
        raise ShakedownError("the persona's process would not be isolated: " + "; ".join(faults))
    if out is not None:
        out.with_suffix(".cmd.json").write_text(
            json.dumps(command_record(cmd, cwd, env), indent=2) + "\n", encoding="utf-8")
    stdout, stderr, timed_out = _launch(cmd, cwd, env, timeout)
    _keep(out, stdout, stderr)
    if timed_out:
        return {"error": f"the persona timed out after {timeout}s"}
    try:
        record = json.loads(stdout)
    except ValueError:
        said = (stderr or stdout).strip()[:500]
        return {"error": said or "the persona printed nothing"}
    if not isinstance(record, dict):
        return {"error": f"not a result record: {str(record)[:200]}"}
    text = record.get("result")
    cost = float(record.get("total_cost_usd") or 0)
    if record.get("is_error") or not isinstance(text, str) or not text.strip():
        return {"error": f"the persona did not answer: {str(text).strip()[:300]}", "cost_usd": cost}
    return {"text": text, "cost_usd": cost}


def _keep(out: Optional[Path], stdout: str, stderr: str) -> None:
    if out is None:
        return
    out.write_text(stdout, encoding="utf-8")
    if stderr.strip():
        out.with_suffix(".stderr").write_text(stderr, encoding="utf-8")


def _text(raw: object) -> str:
    if isinstance(raw, bytes):
        return raw.decode("utf-8", errors="replace")
    return raw if isinstance(raw, str) else ""


# --------------------------------------------------------- the target


@dataclass
class Target:
    name: str
    description: str = ""
    spec: Dict = field(default_factory=dict)          # the subject, as a case carries one
    max_turns: int = MAX_TURNS
    permission_mode: str = ""
    allowed_tools: List[str] = field(default_factory=list)


TARGET_KEYS = ("description", "subject", "max_turns", "permission_mode", "allowed_tools")


def load_target(name: str) -> Target:
    path = TARGETS / f"{name}.json"
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except OSError as e:
        raise ShakedownError(f"no target at {path} ({e.strerror}); "
                             f"the targets are {', '.join(target_names()) or 'none'}") from None
    except ValueError as e:
        raise ShakedownError(f"{path} is not JSON: {e}") from None
    if not isinstance(raw, dict):
        raise ShakedownError(f"{path} is not an object")
    unknown = sorted(k for k in raw if k not in TARGET_KEYS)
    if unknown:
        raise ShakedownError(f"{path}: a target has no {', or '.join(unknown)} key")
    faults = subject.check(raw.get("subject", {}))
    # The mode's spelling, not only the key's: a target names it once and
    # every conversation of a paid run dies on turn 1 if it is wrong,
    # which is a bill the eval runner has already paid once.
    if raw.get("permission_mode", "") not in session.MEASURABLE_MODES:
        faults.append(f"permission_mode {raw['permission_mode']!r} is not one to read a lesson in "
                      f"(it is one of {', '.join(repr(m) for m in session.MEASURABLE_MODES)})")
    if faults:
        raise ShakedownError(f"{path}: " + "; ".join(faults))
    return Target(name=name, description=str(raw.get("description", "")), spec=raw.get("subject", {}),
                  max_turns=int(raw.get("max_turns", MAX_TURNS)),
                  permission_mode=str(raw.get("permission_mode", "")),
                  allowed_tools=[str(x) for x in raw.get("allowed_tools", [])])


def target_names() -> List[str]:
    return sorted(p.stem for p in TARGETS.glob("*.json")) if TARGETS.is_dir() else []


def persona_dir(target: str) -> Path:
    return PERSONAS / target


def persona_names(target: str) -> List[str]:
    d = persona_dir(target)
    return sorted(p.stem for p in d.glob("*.md")) if d.is_dir() else []


def lessons_of(map_dir: Path, patterns: Sequence[str]) -> List[str]:
    """The map's lessons, narrowed by glob. A lesson is a `<slug>.md`
    beside `lessons/`, which is what `Map.lesson_files` counts."""
    found = sorted(p.stem for p in (map_dir / "lessons").glob("*.md")
                   if p.is_file() and not p.is_symlink() and not p.name.startswith("."))
    if not patterns:
        return found
    return [s for s in found if any(fnmatch.fnmatch(s, pat) for pat in patterns)]


# ---------------------------------------------------- one conversation


def run_one(target: Target, p: Persona, lesson: str, model: str, token: str,
            out: Path, turn_cap: int = TURN_CAP, keep: bool = False) -> Dict:
    """One lesson, one persona, one conversation. The world is the
    runner's: a temporary directory holding a clone of the target and a
    throwaway configuration, and a second configuration beside it that
    is the persona's alone."""
    root = Path(tempfile.mkdtemp(prefix="ledger-shakedown."))
    world = session.World(root=root, config=root / "config")
    world.config.mkdir()
    pconfig, pcwd = root / "persona-config", root / "persona-cwd"
    pconfig.mkdir()
    pcwd.mkdir()
    result: Dict = {"target": target.name, "persona": p.slug, "lesson": lesson, "model": model,
                    "persona_model": p.model, "ended": "", "said": 0, "turns": 0,
                    "cost_usd": 0.0, "persona_cost_usd": 0.0, "marks": [], "commands": [],
                    "errors": [], "subject": "", "kept": ""}
    # Outside the try, so that a conversation which broke part-way
    # still leaves the turns it did have behind: its evidence is what
    # says whether the break was the harness or the lesson.
    t = transcript.Transcript()
    learner: Optional[Path] = None
    said, turns = 0, 0
    try:
        subj = subject.build(target.spec, root / "repo", world.data_root)
        result["subject"] = subj.describe
        sid = str(uuid.uuid4())
        seed.apply({"profile": p.profile, "lesson": lesson}, subj, PLUGIN / "bin", world.data, sid)
        env = session.clean_env(dict(os.environ), world.config, token)
        penv = session.clean_env(dict(os.environ), pconfig, token)
        learners = sorted((world.data / "repos").glob("*"))
        if len(learners) != 1:
            raise ShakedownError(
                f"{len(learners)} learner directories under {world.data / 'repos'}, not one; "
                f"the run cannot read whether the lesson closed, and must not guess")
        learner = learners[0]
        ended = ""

        def tutor(line: str, resume: bool) -> Optional[str]:
            """One tutor turn, read into the transcript. Returns why it
            cannot be read on, or None."""
            nonlocal turns
            turns += 1
            cmd = session.turn_command(line, [PLUGIN, *subj.plugins], model, sid, resume=resume,
                                       max_turns=target.max_turns, permission_mode=target.permission_mode,
                                       allowed_tools=target.allowed_tools)
            stream, problem = session.run_turn(subj.top, env, cmd, out / f"turn-{turns}.jsonl", TURN_TIMEOUT)
            before = len(t.results)
            transcript.read(stream, prompt=line, into=t)
            if problem:
                return f"turn {turns}: {problem}"
            if len(t.results) == before:
                return f"turn {turns}: the stream ended without a result record"
            return None

        why = tutor(OPENING, resume=False)
        if why:
            result["errors"].append(why)
            ended = END_BROKEN
        while not ended:
            state = lesson_state(learner, lesson)
            if state in ENDS:
                ended = ENDS[state]
                break
            if said >= turn_cap:
                ended = END_CAP
                break
            said += 1
            answer = ask_persona(persona_prompt(p, t), penv, pcwd, p.model, out / f"persona-{said}.json")
            result["persona_cost_usd"] += float(answer.get("cost_usd") or 0)
            if answer.get("error"):
                result["errors"].append(f"persona {said}: {answer['error']}")
                ended = END_BROKEN
                break
            line, marks = read_marks(str(answer.get("text", "")))
            result["marks"] += [{"kind": k, "said": v, "turn": said} for k, v in marks]
            if any(k == "STOP" for k, _ in marks):
                ended = END_STOPPED
                break
            if not line:
                result["errors"].append(f"persona {said}: marked, and said nothing to the tutor")
                ended = END_BROKEN
                break
            why = tutor(line, resume=True)
            if why:
                result["errors"].append(why)
                ended = END_BROKEN
                break
        result["ended"] = ended
    except (subject.SubjectError, seed.SeedError, session.SessionError, ShakedownError) as e:
        result["ended"] = END_BROKEN
        result["errors"].append(str(e))
    except Exception as e:   # one broken conversation must not lose the rest of a paid run
        result["ended"] = END_BROKEN
        result["errors"].append(f"{type(e).__name__}: {e}")
    finally:
        result["said"], result["turns"] = said, t.turns
        result["cost_usd"] = round(t.cost_usd, 4)
        result["persona_cost_usd"] = round(result["persona_cost_usd"], 4)
        result["commands"] = [{"command": str(c.input.get("command", "")).strip(), "error": bool(c.error)}
                              for c in t.calls if c.name == "Bash"]
        result["errors"] += t.errors()
        # The learner's directory is copied last and its failure caught:
        # it is the one step here that can raise (a symlink or a socket
        # in it, which the toolkit itself anticipates at the marker),
        # and an exception from a `finally` would take the temporary
        # tree, this conversation's record, and the paid run's report
        # with it.
        try:
            if learner is not None and learner.is_dir():
                shutil.copytree(str(learner), str(out / "learner"), dirs_exist_ok=True)
        except (OSError, shutil.Error) as e:
            result["errors"].append(f"the learner's directory could not be kept: {e}")
        (out / "conversation.md").write_text(transcript.render(t) + "\n", encoding="utf-8")
        (out / "run.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        if keep:
            result["kept"] = str(root)
        else:
            shutil.rmtree(root, ignore_errors=True)
    return result


# ----------------------------------------------------------- the report


def report(target: Target, results: Sequence[Dict], stamp: str) -> str:
    """What a learner hit, per lesson and per persona, with the
    transcript behind each line and no verdict anywhere in it."""
    tutor_cost = sum(r["cost_usd"] for r in results)
    persona_cost = sum(r["persona_cost_usd"] for r in results)
    lines = [f"# Shakedown: {target.name}, {stamp}", ""]
    if target.description:
        lines += [target.description, ""]
    lines += [
        f"{len(results)} conversation{'s' if len(results) != 1 else ''}. Nothing here is a verdict: a",
        "persona reports what it hit, and what a lesson should have said is the",
        "author's call. Each line is the learner's own words; the transcript is",
        "beside it.", "",
        f"Cost: ${tutor_cost:.2f} the tutor, ${persona_cost:.2f} the personas.", "",
    ]
    for lesson in sorted({r["lesson"] for r in results}):
        lines += [f"## {lesson}", ""]
        for r in [x for x in results if x["lesson"] == lesson]:
            where = f"{target.name}/{r['persona']}/{lesson}"
            said = f"{r['said']} learner turn" + ("" if r["said"] == 1 else "s")
            lines += [f"### {r['persona']} ({r['persona_model']})", "",
                      f"Ended on {r['ended']}, after {said}. The tutor took {r['turns']} turns "
                      f"and ${r['cost_usd']:.2f}; the persona ${r['persona_cost_usd']:.2f}.",
                      f"Transcript: `{where}/conversation.md`, and each learner turn's own "
                      f"message, its marks included, in `{where}/persona-<turn>.json` — a turn "
                      f"that ended on a mark never reached the tutor, so it is in the second and "
                      f"not the first. The persona's processes, arguments and environment: "
                      f"`{where}/persona-<turn>.cmd.json`.", ""]
            if r["errors"]:
                lines += ["Went wrong in the run itself, which is not the lesson:", ""]
                lines += [f"- {e}" for e in r["errors"]] + [""]
            if r["marks"]:
                for kind, name in MARKS:
                    for m in [x for x in r["marks"] if x["kind"] == kind]:
                        lines.append(f"- **{name}**, learner turn {m['turn']} — {m['said']}")
                lines.append("")
            else:
                lines += ["The persona marked nothing.", ""]
            if r["commands"]:
                lines += ["Commands the tutor ran:", ""]
                lines += [f"- `{c['command'].splitlines()[0] if c['command'] else ''}`"
                          f"{' — came back an error' if c['error'] else ''}" for c in r["commands"]]
                lines.append("")
    return "\n".join(lines) + "\n"


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="evals/shakedown",
                                 description="Run a map's lessons with a learner persona.")
    ap.add_argument("--target", default=DEFAULT_TARGET,
                    help=f"the target to read, from evals/targets/ (default {DEFAULT_TARGET})")
    ap.add_argument("--persona", action="append", default=[],
                    help="a persona to run, from evals/personas/<target>/ (repeatable; default all of them)")
    ap.add_argument("--lesson", action="append", default=[],
                    help="run only lessons whose slug matches this glob (repeatable)")
    ap.add_argument("--model", default=DEFAULT_MODEL, help=f"the tutor's model (default {DEFAULT_MODEL})")
    ap.add_argument("--persona-model", default="",
                    help="override every persona's own model, for a run on one model")
    ap.add_argument("--turn-cap", type=int, default=TURN_CAP,
                    help=f"learner turns before the conversation ends (default {TURN_CAP})")
    ap.add_argument("--token-file", type=Path, default=DEFAULT_TOKEN,
                    help=f"the credential for the throwaway configurations (default {DEFAULT_TOKEN})")
    ap.add_argument("--keep", action="store_true", help="keep each conversation's temporary directory")
    ns = ap.parse_args(argv)
    if ns.turn_cap < 1:
        ap.error("--turn-cap must be at least 1")
    try:
        target = load_target(ns.target)
        slugs = ns.persona or persona_names(target.name)
        if not slugs:
            raise ShakedownError(f"no personas in {persona_dir(target.name)}; a persona is written "
                                 f"for a map, its destination naming that map's regions")
        personas = [load_persona(persona_dir(target.name) / f"{s}.md") for s in slugs]
        if ns.persona_model:
            personas = [Persona(**dict(p.__dict__, model=ns.persona_model)) for p in personas]
        token = session.read_token(ns.token_file)
    except (ShakedownError, session.SessionError) as e:
        print(e, file=sys.stderr)
        return 2

    stamp = time.strftime("%Y%m%d-%H%M%S")
    top = RESULTS / f"shakedown-{stamp}"
    # The map is in the clone or in a plugin, so which lessons there are
    # is known only once a subject is built; one throwaway build answers
    # it before anything is paid for.
    probe = Path(tempfile.mkdtemp(prefix="ledger-shakedown.map."))
    try:
        built = subject.build(target.spec, probe / "repo", probe / "data")
        lessons = lessons_of(built.map_dir, ns.lesson)
    except subject.SubjectError as e:
        print(e, file=sys.stderr)
        return 2
    finally:
        shutil.rmtree(probe, ignore_errors=True)
    if not lessons:
        print(f"no lessons of {target.name}'s match", file=sys.stderr)
        return 2

    # Said before the first conversation rather than after the last: a
    # bare invocation is every persona against every lesson, and the plan
    # makes a full-map run the maintainer's to authorise knowing what it
    # is.
    print(f"{len(personas) * len(lessons)} conversations: {len(personas)} "
          f"persona{'s' if len(personas) != 1 else ''} against {len(lessons)} "
          f"lesson{'s' if len(lessons) != 1 else ''} of {target.name}'s, "
          f"each up to {ns.turn_cap + 1} turns of {ns.model}", flush=True)
    results: List[Dict] = []
    said = ""
    for p in personas:
        for lesson in lessons:
            out = top / target.name / p.slug / lesson
            out.mkdir(parents=True)
            print(f"{target.name} {p.slug} {lesson} ...", end=" ", flush=True)
            r = run_one(target, p, lesson, ns.model, token, out, ns.turn_cap, ns.keep)
            print(r["ended"], flush=True)
            results.append(r)
            # Rewritten after each conversation, not after the last: an
            # interrupt is a BaseException, and a paid run would
            # otherwise be left with per-conversation records and no
            # report, which nothing here rebuilds one from.
            said = report(target, results, stamp)
            (top / "report.md").write_text(said, encoding="utf-8")
            (top / "report.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(said)
    print(f"results: {top}")
    return 1 if any(r["errors"] for r in results) else 0
