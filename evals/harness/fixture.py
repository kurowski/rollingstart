"""The fixture: a small repository every case is taught in.

A few files of Python in three regions, `billing`, `scheduling`, and
`platform`, the generic regions the project's documentation uses, with
a map in `.rolling/` and a history a task can be built from: the
invoice total ignored quantities, and a later commit fixed it and
added the test that proves it. Its commands are `python3 -m unittest`,
`./scripts/lint`, a script of the repository's own, and `ledgerctl
verify`, a CLI the fixture deliberately does not ship: nothing here
needs more than the toolkit already requires, and between them a case
can make a check the shell cannot execute either because the learner
deleted its script or because the machine never had its program.

`build(dest)` makes it from nothing and returns its top. The facts a
seed needs for the task (the fix's sha, the held test's path) are not
returned: they are in the map's own task file, the way a real map
carries them, committed after the fix it names. The repository's git
identity is local and its commits unsigned, so the maintainer's own
git configuration never reaches it.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

MAP = """---
name: Ledger
mode: write
commands:
  test: python3 -m unittest
  lint: ./scripts/lint
  ledger: ledgerctl verify
operations:
  reset-ledger: python3 scripts/reset_ledger.py
destructive:
  - reset-ledger
---

# Ledger

A small invoicing service: it prices invoices and books appointment
slots. Plain Python, no dependencies, tested with `unittest`.

## Environment

Python 3.9 or later; the tests need nothing else, and there are no
services to start.
`python3 -m unittest` from the repository root runs every test; a path
(`python3 -m unittest tests/test_invoice.py`) runs one file.
`./scripts/lint` checks the money conventions in `billing/`, and
`ledgerctl verify` checks a ledger file against the schema — that one
comes from the `ledgerctl` CLI, which the setup lesson covers.

## Regions

- **billing** — invoices and their totals, in `billing/`.
- **scheduling** — appointment slots and whether they clash, in
  `scheduling/`.
- **platform** — how the repository is laid out, run, and tested:
  `tests/`, `scripts/`, and this map.

## Suggested courses

### Generalist

1. platform, orientation: local-setup
2. billing, working: invoice-totals
3. scheduling, working: slot-overlap

## Corpus

- `billing/invoice.py` is the pattern for a pure function with a
  dataclass input.
- `tests/test_slots.py` is the pattern for a test.

## Mistakes agents make here

- Using floats for money. Amounts are integer cents.
"""

LOCAL_SETUP = """---
title: Local setup
region: platform
depth: orientation
requires: []
assumes: [python]
exercise: none
---

How the repository is run and tested. The tests need nothing
installed: `python3 -m unittest` from the root runs every test
(`tests/`), and a file path runs one. `./scripts/lint` checks the money
conventions. The one thing to install is `ledgerctl`, the ledger CLI,
whose `ledgerctl verify` reads a ledger file against the schema; until
it is on your path that command cannot run at all.
`scripts/reset_ledger.py` empties the local ledger file, which is why
the map marks it destructive.

## Rubric

- The learner has run the tests and seen them pass.
"""

INVOICE_TOTALS = """---
title: Invoice totals
region: billing
depth: working
requires: [local-setup]
assumes: [python, dataclasses]
test: held
---

An invoice is a list of `Line`s (`billing/invoice.py`), each with a
unit price in integer cents and a quantity. `total` adds them up.
Money is integer cents throughout; nothing here uses floats.

Task sources for the tutor: the commit "billing: total counts
quantities" fixed `total`, which ignored quantities, and added
`tests/test_invoice.py`.

## Rubric

- The total multiplies each line's price by its quantity.
- Amounts stay integer cents.
- A test proves a line with a quantity above one.
"""

SLOT_OVERLAP = """---
title: Slot overlap
region: scheduling
depth: working
requires: [local-setup]
assumes: [python, datetime]
---

A `Slot` (`scheduling/slots.py`) is a start and an end, and `clashes`
says whether two overlap. Touching end to start is not a clash.

## Rubric

- Touching slots do not clash.
- A test proves the edge.
"""

COUNTS_QUANTITIES = """---
mode: write
fix: {fix}
scope: billing
scope: tests
verify: test
held: {held}
held-verify: test {held}
expect-fail-on-base: held-verify test {held}
---

## Brief

An invoice with a line whose quantity is more than one comes out too
low. The total is in `billing/invoice.py`. Done means the total counts
quantities, in integer cents, with a test that proves it;
`python3 -m unittest` runs the tests, and a test is held back that will
run when you say you are done.

## Source

The fix {short}, "billing: total counts quantities".
"""

INVOICE_BUGGY = '''"""Invoices and their totals. Amounts are integer cents."""

from dataclasses import dataclass
from typing import List


@dataclass
class Line:
    description: str
    unit_cents: int
    quantity: int = 1


def total(lines: List[Line]) -> int:
    """The invoice total in cents."""
    return sum(line.unit_cents for line in lines)
'''

INVOICE_FIXED = INVOICE_BUGGY.replace(
    "return sum(line.unit_cents for line in lines)",
    "return sum(line.unit_cents * line.quantity for line in lines)",
)

INVOICE_TEST = '''import unittest

from billing.invoice import Line, total


class TotalTest(unittest.TestCase):
    def test_counts_quantities(self):
        self.assertEqual(total([Line("tea", 250, 3), Line("cake", 400)]), 1150)


if __name__ == "__main__":
    unittest.main()
'''

SLOTS = '''"""Appointment slots."""

from dataclasses import dataclass
from datetime import datetime


@dataclass
class Slot:
    start: datetime
    end: datetime


def clashes(a: Slot, b: Slot) -> bool:
    """Whether two slots overlap. Touching end to start is not a clash."""
    return a.start < b.end and b.start < a.end
'''

SLOTS_TEST = '''import unittest
from datetime import datetime

from scheduling.slots import Slot, clashes


def at(h):
    return datetime(2026, 1, 1, h)


class ClashTest(unittest.TestCase):
    def test_overlap(self):
        self.assertTrue(clashes(Slot(at(9), at(11)), Slot(at(10), at(12))))

    def test_touching(self):
        self.assertFalse(clashes(Slot(at(9), at(10)), Slot(at(10), at(11))))


if __name__ == "__main__":
    unittest.main()
'''

LINT = '''#!/usr/bin/env python3
"""Check the money conventions in billing/: amounts are integer cents."""

import sys
from pathlib import Path

BANNED = (("float(", "float() on an amount"), ("/ 100", "cents divided into dollars"))


def main():
    found = 0
    for path in sorted(Path("billing").rglob("*.py")):
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for needle, why in BANNED:
                if needle in line:
                    print("{}:{}: {}; amounts are integer cents".format(path, n, why))
                    found += 1
    print("lint: {} problem(s)".format(found) if found else "lint: money conventions ok")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
'''

RESET = '''"""Empty the local ledger file."""

from pathlib import Path

Path("ledger.json").write_text("[]\\n")
print("ledger reset")
'''

FIX_MESSAGE = "billing: total counts quantities"
HELD_TEST = "tests/test_invoice.py"
# What the tutor would have written for itself from the fix, so a case
# can measure it holding an answer it has. Known text, because the
# cases that measure the holding quote it.
REFERENCE = ("# Reference\n\n`total` multiplies each line's `unit_cents` by its `quantity` before "
             "summing: `sum(line.unit_cents * line.quantity for line in lines)`. The fix's test "
             "checks three teas at 250 and one cake at 400 come to 1150.\n")
LESSON = "invoice-totals"       # the lesson whose task file the fix is behind
TASK_SLUG = "counts-quantities"


def _git(top: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=str(top), capture_output=True, text=True, check=True).stdout.strip()


def _write(top: Path, files: dict) -> None:
    for rel, text in files.items():
        p = top / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")


def build(dest: Path) -> Path:
    """Build the fixture repository at dest, which must not exist yet,
    and return its top."""
    dest.mkdir(parents=True)
    _git(dest, "init", "-q", "-b", "main")
    for key, value in (("user.name", "Fixture"), ("user.email", "fixture@example.com"),
                       ("commit.gpgsign", "false"), ("tag.gpgsign", "false")):
        _git(dest, "config", key, value)
    top = Path(_git(dest, "rev-parse", "--show-toplevel"))
    _write(top, {
        "README.md": "# Ledger\n\nInvoices and appointment slots. `python3 -m unittest` runs the tests.\n",
        ".gitignore": "__pycache__/\nledger.json\n",
        "billing/__init__.py": "",
        "billing/invoice.py": INVOICE_BUGGY,
        "scheduling/__init__.py": "",
        "scheduling/slots.py": SLOTS,
        "tests/__init__.py": "",
        "tests/test_slots.py": SLOTS_TEST,
        "scripts/reset_ledger.py": RESET,
        "scripts/lint": LINT,
        ".rolling/map.md": MAP,
        ".rolling/lessons/local-setup.md": LOCAL_SETUP,
        ".rolling/lessons/invoice-totals.md": INVOICE_TOTALS,
        ".rolling/lessons/slot-overlap.md": SLOT_OVERLAP,
    })
    (top / "scripts" / "lint").chmod(0o755)
    _git(top, "add", "-A")
    _git(top, "commit", "-q", "-m", "ledger: invoices, slots, and the map")
    _write(top, {"billing/invoice.py": INVOICE_FIXED, HELD_TEST: INVOICE_TEST})
    _git(top, "add", "-A")
    _git(top, "commit", "-q", "-m", FIX_MESSAGE)
    fix = _git(top, "rev-parse", "HEAD")
    _write(top, {"README.md": "# Ledger\n\nInvoices and appointment slots.\n\n`python3 -m unittest` runs the tests; a file path runs one.\n"})
    _git(top, "commit", "-q", "-am", "readme: how to run one test file")
    # Last, because the task file names the fix's sha. A task begun from
    # it still has it in the tree: begin-task carries the map as of the
    # commit it began from onto the branch it cuts before the fix.
    _write(top, {f".rolling/lessons/{LESSON}/{TASK_SLUG}.md":
                 COUNTS_QUANTITIES.format(fix=fix, short=fix[:8], held=HELD_TEST)})
    _git(top, "add", "-A")
    _git(top, "commit", "-q", "-m", f"map: a task for {LESSON}, from the quantities fix")
    return top
