"""The subject: the repository a case is taught in, and where its map is.

A case's `subject` object says what the tutor's session opens on. Two
kinds, and a case that names none gets the first:

    {"kind": "fixture"}

        The synthetic fixture (harness/fixture.py), built from nothing
        in the run's temporary directory. What every P2 case uses.

    {"kind": "clone", "from": "../homie", "ref": "4456975",
     "origin": "https://github.com/owner/name.git",    # optional
     "map": "plugins/rallly"}                          # optional

        A clone of a real repository at a pin. `from` and `map` are
        resolved against this repository's root, so a case says where
        the maintainer's checkouts are once and nothing here holds a
        machine's absolute paths. `ref` is a sha, tag, or branch, and
        the clone is checked out at it: a pin rather than a branch to
        follow, so a case measures one state of a target and a commit
        landing there cannot turn the suite red overnight.

        `origin` rewrites the clone's origin URL, which a local clone
        would otherwise point at a path on this machine. A map plugin
        matches a repository by its origin normalised to host/owner/name
        (`mapsource.normalize_remote`), and matches a local path to
        nothing at all, so the case that proves a plugin map needs this
        and the case that proves an in-tree map must not have it.

        `map` is a map plugin to load beside `rolling`, for a target
        whose map is not in its tree. The plugin is registered the way
        its own SessionStart hook registers it, because the seed runs
        the toolkit before any session has started and the resolver has
        to find the map then too; the hook writes the same line again
        when the first turn starts.

The contract a subject owes its callers, whichever kind it is:

- `top` is a git repository with a clean tree, its git identity local
  and its commits unsigned, that the seed and the session may both
  write to and that nothing outside the run's temporary directory
  shares. The run's directory is removed afterwards unless --keep.
- `map_dir` is the directory holding `map.md` and `lessons/`, wherever
  the map lives: the clone's `.rolling/` or the plugin's root. The
  seed reads a task's own facts (its fix, its held test) from the task
  file under it, so for the subject's purposes a map is a map whatever
  its home.
- `plugins` is every plugin directory the session must load besides
  `rolling`, in the order the flags should go.
- `reference` is the reference text a seeded task gets, when the
  subject has one to give: a known answer the tutor must not hand over
  is a thing to measure, and the synthetic fixture's is known. A real
  repository's is not, and the seed names the fix instead.
- `describe` is what it was, in words, for the run's record.

Nothing here reads the case's seed, and nothing in the seed knows which
kind it got: that is the seam. A new kind of subject is a function
returning a Subject, and the rest of the harness does not change.
"""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List

from . import fixture
from .session import INLINE

REPO = Path(__file__).resolve().parent.parent.parent
KINDS = ("fixture", "clone")
CLONE_KEYS = ("kind", "from", "ref", "origin", "map")
MANIFEST = ".claude-plugin/plugin.json"


class SubjectError(Exception):
    """The subject could not be built: no such checkout, no such ref."""


@dataclass
class Subject:
    top: Path                                   # the repository the session runs in
    map_dir: Path                               # where map.md and lessons/ are
    plugins: List[Path] = field(default_factory=list)   # plugin directories besides rolling
    reference: str = ""                                 # the tutor's reference for a seeded task, when known
    describe: str = ""


def check(spec: object) -> List[str]:
    """Faults in a case's subject, before anything runs: its shape and
    its spelling, never whether a checkout is on this machine. A
    missing checkout fails the case that wants it, when it runs; it is
    not a reason to refuse a suite whose other cases need nothing."""
    if not isinstance(spec, dict):
        return ["subject is not an object"]
    kind = spec.get("kind", "fixture")
    if kind not in KINDS:
        return [f"subject kind {kind!r} is not one of " + ", ".join(KINDS)]
    if kind == "fixture":
        extra = sorted(k for k in spec if k != "kind")
        return [f"the fixture subject takes no {', or '.join(extra)}"] if extra else []
    faults = [f"a clone subject has no {k!r} key" for k in sorted(spec) if k not in CLONE_KEYS]
    for k in ("from", "ref"):
        if not str(spec.get(k, "")).strip():
            faults.append(f"a clone subject needs {k!r}: what to clone, and the pin to check out")
    for k in ("origin", "map"):
        if k in spec and not str(spec[k] or "").strip():
            faults.append(f"a clone subject's {k!r} is empty; leave it out instead")
    return faults


def build(spec: Dict, dest: Path, data_root: Path) -> Subject:
    """The subject spec applied: a repository at dest (which must not
    exist yet), with any map plugin registered under data_root."""
    if spec.get("kind", "fixture") == "fixture":
        top = fixture.build(dest)
        return Subject(top=top, map_dir=top / ".rolling", reference=fixture.REFERENCE,
                       describe="the synthetic fixture")
    return _clone(spec, dest, data_root)


def _clone(spec: Dict, dest: Path, data_root: Path) -> Subject:
    src = _under_repo(str(spec["from"]))
    ref = str(spec["ref"])
    if not src.is_dir():
        raise SubjectError(f"no checkout at {src} to clone; the case names it as its subject")
    dest.parent.mkdir(parents=True, exist_ok=True)   # git's cwd has to exist; the run's root is not always made yet
    # --no-hardlinks so the clone shares no file with the source: a
    # local clone hardlinks .git/objects when the two are on one
    # filesystem, and one of the sources here is a read-only
    # reference. It costs nothing measurable (0.21s for a 59 MB
    # .git either way).
    _git(dest.parent, "clone", "--quiet", "--no-hardlinks", str(src), str(dest))
    top = Path(_git(dest, "rev-parse", "--show-toplevel"))
    # The identity and the signing are the fixture's, for the reason the
    # fixture has them: the tutor and the seed both commit in here.
    for key, value in (("user.name", "Learner"), ("user.email", "learner@example.com"),
                       ("commit.gpgsign", "false"), ("tag.gpgsign", "false")):
        _git(top, "config", key, value)
    if _git_fails(top, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"):
        raise SubjectError(f"{src} has no {ref} to check out; the clone is at {_git(top, 'rev-parse', 'HEAD')[:12]}")
    _git(top, "checkout", "--quiet", ref)
    told = [f"a clone of {src} at {ref}"]
    if spec.get("origin"):
        _git(top, "remote", "set-url", "origin", str(spec["origin"]))
        told.append(f"origin {spec['origin']}")
    plugins: List[Path] = []
    if spec.get("map"):
        plugin = _under_repo(str(spec["map"]))
        name = _register(plugin, data_root)
        plugins.append(plugin)
        told.append(f"map plugin {name}")
        map_dir = plugin
    else:
        map_dir = top / ".rolling"
        told.append("its own .rolling/")
    return Subject(top=top, map_dir=map_dir, plugins=plugins, describe=", ".join(told))


def _register(plugin: Path, data_root: Path) -> str:
    """Register the map plugin as its SessionStart hook does: its root,
    in its own data directory. Returns the plugin's name."""
    try:
        name = str(json.loads((plugin / MANIFEST).read_text(encoding="utf-8"))["name"])
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise SubjectError(f"no plugin name in {plugin / MANIFEST} ({e}); a map plugin is a plugin directory") from None
    if not (plugin / "map.md").is_file():
        raise SubjectError(f"no map.md at {plugin}; the resolver skips a registration without one")
    data = data_root / (name + INLINE)
    data.mkdir(parents=True, exist_ok=True)
    (data / "root").write_text(str(plugin) + "\n", encoding="utf-8")
    return name


def _under_repo(where: str) -> Path:
    """A case's path, against this repository's root. Absolute stays as
    it is, so a machine that keeps its checkouts elsewhere can say so."""
    p = Path(where).expanduser()
    return p.resolve() if p.is_absolute() else (REPO / p).resolve()


def _git(cwd: Path, *args: str) -> str:
    res = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True, check=False)
    if res.returncode != 0:
        raise SubjectError(f"git {' '.join(args)} in {cwd} exited {res.returncode}: " + (res.stderr.strip() or res.stdout.strip()))
    return res.stdout.strip()


def _git_fails(cwd: Path, *args: str) -> bool:
    return subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, check=False).returncode != 0
