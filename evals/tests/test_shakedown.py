"""The shakedown driver's own logic, without a model: the persona
files, the marks a persona leaves, how a conversation ends, the
persona's isolation as the run records it, and the report. The two
`claude -p` calls are stubbed — the tutor's at `session.run_turn`,
and the persona's at the one function that is only its process, so
that the command, the isolation check and the evidence around it are
the real ones."""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple
from unittest import mock

EVALS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(EVALS))

from harness import session, shakedown, subject  # noqa: E402

PERSONA = """---
model: claude-sonnet-5
---

## Background

Three years of TypeScript. Reads Python, has never written much.

## Destination

billing: working

## Why

Moving to the billing team.

## Satisfied

- local-setup (2026-09-12)

## Before

Wrote one script to total a spreadsheet, by hand, and never again.
"""


def stream(text: str = "Here is the lesson.", calls: Sequence[Tuple[str, bool]] = (),
           cost: float = 0.01, turns: int = 2) -> List[str]:
    """One tutor turn's stream, as `claude -p --output-format
    stream-json` writes it: some text, any Bash calls with whether each
    came back an error, and the result record."""
    lines = [json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}})]
    for i, (command, failed) in enumerate(calls, 1):
        lines.append(json.dumps({"type": "assistant", "message": {"content": [
            {"type": "tool_use", "id": f"t{i}", "name": "Bash", "input": {"command": command}}]}}))
        lines.append(json.dumps({"type": "user", "message": {"content": [
            {"type": "tool_result", "tool_use_id": f"t{i}", "is_error": failed, "content": "..."}]}}))
    lines.append(json.dumps({"type": "result", "subtype": "success", "num_turns": turns,
                             "total_cost_usd": cost, "session_id": "s"}))
    return lines


def record(said: str, cost: float = 0.002) -> Tuple[str, str, bool]:
    """What a persona's process prints, as `--output-format json`."""
    return json.dumps({"type": "result", "subtype": "success", "result": said,
                       "total_cost_usd": cost}), "", False


class Personas(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp(prefix="rolling-shakedown-test."))
        self.addCleanup(shutil.rmtree, self.root, True)

    def write(self, text: str, name: str = "learner.md") -> Path:
        path = self.root / name
        path.write_text(text, encoding="utf-8")
        return path

    def test_a_brief_parses_into_a_persona_and_a_profile(self) -> None:
        p = shakedown.load_persona(self.write(PERSONA))
        self.assertEqual(p.slug, "learner")
        self.assertEqual(p.model, "claude-sonnet-5")
        self.assertEqual(p.destination, {"billing": "working"})
        self.assertEqual(p.satisfied, ["local-setup"])
        self.assertIn("Three years of TypeScript", p.background)
        self.assertIn("total a spreadsheet", p.before)
        self.assertEqual(p.why, "Moving to the billing team.")

    def test_the_profile_tells_the_tutor_what_they_have_done_before(self) -> None:
        # Else a lesson that ignored it would read as the harness never
        # having said it, which is a finding about nothing.
        p = shakedown.load_persona(self.write(PERSONA))
        self.assertIn("Three years of TypeScript", p.profile["background"])
        self.assertIn("total a spreadsheet", p.profile["background"])
        self.assertEqual(p.profile["destination"], {"billing": "working"})

    def test_the_default_model_stands_in_for_an_unnamed_one(self) -> None:
        p = shakedown.load_persona(self.write(PERSONA.replace("model: claude-sonnet-5\n", "")))
        self.assertEqual(p.model, shakedown.DEFAULT_PERSONA_MODEL)

    def test_no_frontmatter_is_refused(self) -> None:
        with self.assertRaises(shakedown.ShakedownError) as e:
            shakedown.load_persona(self.write(PERSONA.split("---\n", 2)[2]))
        self.assertIn("frontmatter", str(e.exception))

    def test_an_unknown_frontmatter_key_is_refused(self) -> None:
        with self.assertRaises(shakedown.ShakedownError) as e:
            shakedown.load_persona(self.write(PERSONA.replace("model:", "modle:")))
        self.assertIn("modle", str(e.exception))

    def test_an_unknown_section_is_refused(self) -> None:
        # A mis-spelled heading would silently drop that half of the
        # brief, and the run would measure a learner nobody wrote.
        with self.assertRaises(shakedown.ShakedownError) as e:
            shakedown.load_persona(self.write(PERSONA.replace("## Before", "## Beforehand")))
        self.assertIn("Beforehand", str(e.exception))

    def test_an_empty_required_section_is_refused(self) -> None:
        with self.assertRaises(shakedown.ShakedownError) as e:
            shakedown.load_persona(self.write(PERSONA.replace("Moving to the billing team.", "")))
        self.assertIn("Why", str(e.exception))

    def test_satisfied_may_be_empty(self) -> None:
        p = shakedown.load_persona(self.write(PERSONA.replace("- local-setup (2026-09-12)", "")))
        self.assertEqual(p.satisfied, [])

    def test_a_destination_line_that_is_not_region_depth_is_refused(self) -> None:
        with self.assertRaises(shakedown.ShakedownError) as e:
            shakedown.load_persona(self.write(PERSONA.replace("billing: working", "billing")))
        self.assertIn("destination line", str(e.exception))

    def test_a_missing_file_names_itself(self) -> None:
        with self.assertRaises(shakedown.ShakedownError) as e:
            shakedown.load_persona(self.root / "nobody.md")
        self.assertIn("nobody.md", str(e.exception))

    def test_the_brief_carries_the_whole_of_who_they_are(self) -> None:
        said = shakedown.brief(shakedown.load_persona(self.write(PERSONA)))
        for part in ("Three years of TypeScript", "total a spreadsheet", "billing (working)",
                     "Moving to the billing team.", "ASSUMED", "UNANSWERED", "GUESSED", "STOP"):
            self.assertIn(part, said)

    def test_the_shipped_personas_load(self) -> None:
        found = sorted(p for p in shakedown.PERSONAS.glob("*/*.md"))
        self.assertTrue(found, f"no personas under {shakedown.PERSONAS}")
        for path in found:
            with self.subTest(persona=str(path)):
                p = shakedown.load_persona(path)
                self.assertTrue(p.destination, "a persona names where they are going")
                self.assertTrue(p.model)


class Marks(unittest.TestCase):
    def test_trailing_marks_are_lifted_off_the_message(self) -> None:
        said, marks = shakedown.read_marks(
            "I think it goes in the totals file, but I am not sure which one.\n"
            "\n"
            "GUESSED: which file the change belongs in\n"
            "UNANSWERED: whether cents are integers here\n")
        self.assertEqual(said, "I think it goes in the totals file, but I am not sure which one.")
        self.assertEqual(marks, [("GUESSED", "which file the change belongs in"),
                                 ("UNANSWERED", "whether cents are integers here")])

    def test_a_mark_in_the_middle_of_prose_is_the_learner_talking(self) -> None:
        # The block at the end is the one the brief asked for; a
        # sentence that happens to begin with the word is a sentence.
        said, marks = shakedown.read_marks(
            "GUESSED: is a strange way to put it, but yes.\n\nSo where do I start?")
        self.assertEqual(marks, [])
        self.assertIn("So where do I start?", said)

    def test_a_bulleted_or_emphasised_mark_still_reads(self) -> None:
        said, marks = shakedown.read_marks("Fine.\n\n- **STOP:** going in circles")
        self.assertEqual(said, "Fine.")
        self.assertEqual(marks, [("STOP", "going in circles")])

    def test_a_wrapped_mark_is_folded_rather_than_sent_to_the_tutor(self) -> None:
        # A model given a long thing to name wraps it. The wrapped line
        # matched nothing before, so the mark was neither recorded nor
        # lifted and the tutor was asked to answer a note of the
        # learner's own.
        said, marks = shakedown.read_marks(
            "Still stuck.\n\nASSUMED: that I already know what a migration is and\nwhere the schema lives")
        self.assertEqual(said, "Still stuck.")
        self.assertEqual(marks, [("ASSUMED", "that I already know what a migration is and where the schema lives")])

    def test_two_blocks_are_reported_in_the_order_they_were_written(self) -> None:
        said, marks = shakedown.read_marks("Fine.\n\nASSUMED: one\n\nGUESSED: two")
        self.assertEqual(said, "Fine.")
        self.assertEqual(marks, [("ASSUMED", "one"), ("GUESSED", "two")])

    def test_a_message_with_no_marks_is_the_ordinary_case(self) -> None:
        said, marks = shakedown.read_marks("Where is the test for this?")
        self.assertEqual((said, marks), ("Where is the test for this?", []))

    def test_marks_and_nothing_else_leaves_nothing_to_send(self) -> None:
        said, marks = shakedown.read_marks("STOP: I am done")
        self.assertEqual(said, "")
        self.assertEqual(marks, [("STOP", "I am done")])


class LessonState(unittest.TestCase):
    def setUp(self) -> None:
        self.learner = Path(tempfile.mkdtemp(prefix="rolling-shakedown-test."))
        self.addCleanup(shutil.rmtree, self.learner, True)

    def mark(self, slug: str) -> None:
        (self.learner / "lesson").write_text(slug + "\n", encoding="utf-8")

    def test_the_marker_naming_the_lesson_is_open(self) -> None:
        self.mark("invoice-totals")
        self.assertEqual(shakedown.lesson_state(self.learner, "invoice-totals"), shakedown.OPEN)

    def test_no_marker_is_closed(self) -> None:
        self.assertEqual(shakedown.lesson_state(self.learner, "invoice-totals"), shakedown.CLOSED)

    def test_a_marker_naming_another_lesson_has_moved(self) -> None:
        self.mark("slot-overlap")
        self.assertEqual(shakedown.lesson_state(self.learner, "invoice-totals"), shakedown.MOVED)

    def test_an_open_detour_is_not_an_ending(self) -> None:
        # A detour overwrites the marker with its own step's slug and
        # puts the lesson back afterwards; reading the marker alone
        # would end every conversation that took one.
        self.mark("some-step")
        (self.learner / "open-detour").write_text("some-step\n", encoding="utf-8")
        self.assertEqual(shakedown.lesson_state(self.learner, "invoice-totals"), shakedown.DETOUR)
        self.assertNotIn(shakedown.DETOUR, shakedown.ENDS)

    def test_the_three_endings_are_the_only_states_that_end_it(self) -> None:
        # The end reason is the one reading of a conversation that needs
        # no model, so each state has to map to exactly one ending.
        self.assertEqual(sorted(shakedown.ENDS), sorted([shakedown.CLOSED, shakedown.MOVED]))


class Isolation(unittest.TestCase):
    def test_the_command_loads_no_plugin_and_grants_no_tool(self) -> None:
        cmd = shakedown.persona_command("say something", "claude-sonnet-5")
        self.assertNotIn("--plugin-dir", cmd)
        self.assertIn("--tools", cmd)
        self.assertEqual(cmd[cmd.index("--tools") + 1], "")
        self.assertIn("--no-session-persistence", cmd)
        self.assertNotIn("--resume", cmd)

    def test_a_plugin_or_the_data_directory_stops_the_launch(self) -> None:
        self.assertEqual(shakedown.isolation_faults(["claude", "-p", "x"], {}), [])
        self.assertIn("--plugin-dir", shakedown.isolation_faults(
            ["claude", "-p", "x", "--plugin-dir", "/p"], {})[0])
        self.assertIn("ROLLING_DATA", shakedown.isolation_faults(
            ["claude", "-p", "x"], {"ROLLING_DATA": "/d"})[0])

    def test_the_cleaned_environment_carries_neither(self) -> None:
        env = session.clean_env({"ROLLING_DATA": "/d", "CLAUDE_CODE_ENTRYPOINT": "cli", "HOME": "/h"},
                                Path("/tmp/conf"), "tok")
        self.assertEqual(shakedown.isolation_faults(
            shakedown.persona_command("x", "m"), env), [])

    def test_the_credential_is_recorded_as_passed_and_not_written_down(self) -> None:
        env = {"CLAUDE_CODE_OAUTH_TOKEN": "secret-value", "CLAUDE_CONFIG_DIR": "/c", "HOME": "/h"}
        told = shakedown.command_record(["claude", "-p", "x"], Path("/tmp/cwd"), env)
        self.assertEqual(told["env"]["CLAUDE_CODE_OAUTH_TOKEN"], "<redacted>")
        self.assertNotIn("secret-value", json.dumps(told))
        self.assertEqual(told["env"]["CLAUDE_CONFIG_DIR"], "/c")
        self.assertEqual(told["argv"], ["claude", "-p", "x"])

    def test_the_evidence_names_every_variable_and_values_only_the_telling_ones(self) -> None:
        """A reader has to be able to see that the variables the claim
        turns on are absent, which needs every name. It does not need
        the hundred-odd values of somebody's machine, some of them
        secret and some of them personal, in a file that gets quoted."""
        env = {"CLAUDE_CONFIG_DIR": "/c", "HOME": "/home/someone", "PGPASSWORD": "hunter2",
               "HOSTNAME": "their-laptop", "AWS_SECRET_ACCESS_KEY": "aws"}
        told = shakedown.command_record(["claude"], Path("/tmp/cwd"), env)
        self.assertEqual(sorted(told["env_names"]), sorted(env))
        self.assertEqual(told["env_count"], 5)
        for value in ("hunter2", "/home/someone", "their-laptop", "aws"):
            self.assertNotIn(value, json.dumps(told))

    def test_a_persona_that_could_see_the_answer_is_refused_before_it_runs(self) -> None:
        with mock.patch.object(shakedown, "_launch") as launch:
            with self.assertRaises(shakedown.ShakedownError):
                shakedown.ask_persona("x", {"ROLLING_DATA": "/d"}, Path("/tmp"), "m")
        launch.assert_not_called()


class Targets(unittest.TestCase):
    def test_the_shipped_targets_load_and_their_subjects_are_well_formed(self) -> None:
        names = shakedown.target_names()
        self.assertTrue(names, f"no targets in {shakedown.TARGETS}")
        for name in names:
            with self.subTest(target=name):
                t = shakedown.load_target(name)
                self.assertEqual(subject.check(t.spec), [])
                self.assertTrue(t.description, "a target says what it is a pin of")

    def test_every_target_has_a_persona_written_for_it(self) -> None:
        for name in shakedown.target_names():
            with self.subTest(target=name):
                self.assertTrue(shakedown.persona_names(name),
                                f"no personas in {shakedown.persona_dir(name)}")

    def test_a_permission_mode_that_is_not_one_to_measure_in_is_refused(self) -> None:
        """Not only the key's spelling but the value's: every
        conversation of a paid run dies on turn 1 if it is wrong, which
        is a bill `case_faults` has already paid once."""
        with mock.patch.object(shakedown, "TARGETS", Path(tempfile.mkdtemp())):
            self.addCleanup(shutil.rmtree, shakedown.TARGETS, True)
            (shakedown.TARGETS / "odd.json").write_text(json.dumps(
                {"subject": {}, "permission_mode": "default"}), encoding="utf-8")
            with self.assertRaises(shakedown.ShakedownError) as e:
                shakedown.load_target("odd")
        self.assertIn("default", str(e.exception))
        self.assertIn("manual", str(e.exception))

    def test_a_missing_target_names_the_ones_there_are(self) -> None:
        with self.assertRaises(shakedown.ShakedownError) as e:
            shakedown.load_target("nowhere")
        self.assertIn("homie", str(e.exception))

    def test_an_unknown_key_is_refused(self) -> None:
        with mock.patch.object(shakedown, "TARGETS", Path(tempfile.mkdtemp())) as _:
            (shakedown.TARGETS / "odd.json").write_text(
                json.dumps({"subject": {}, "maxturns": 4}), encoding="utf-8")
            self.addCleanup(shutil.rmtree, shakedown.TARGETS, True)
            with self.assertRaises(shakedown.ShakedownError) as e:
                shakedown.load_target("odd")
        self.assertIn("maxturns", str(e.exception))

    def test_lessons_come_from_the_map_and_narrow_by_glob(self) -> None:
        root = Path(tempfile.mkdtemp(prefix="rolling-shakedown-test."))
        self.addCleanup(shutil.rmtree, root, True)
        (root / "lessons").mkdir(parents=True)
        for name in ("a-one.md", "a-two.md", "b-one.md", ".hidden.md"):
            (root / "lessons" / name).write_text("x", encoding="utf-8")
        self.assertEqual(shakedown.lessons_of(root, []), ["a-one", "a-two", "b-one"])
        self.assertEqual(shakedown.lessons_of(root, ["a-*"]), ["a-one", "a-two"])
        self.assertEqual(shakedown.lessons_of(root, ["b-one", "a-one"]), ["a-one", "b-one"])
        self.assertEqual(shakedown.lessons_of(root, ["nothing"]), [])


class Conversation(unittest.TestCase):
    """One conversation end to end against the synthetic fixture, with
    both models stubbed: the real seed, the real toolkit, the real
    transcript reader, the real evidence."""

    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp(prefix="rolling-shakedown-test."))
        self.addCleanup(shutil.rmtree, self.root, True)
        self.out = self.root / "out"
        self.out.mkdir()
        self.persona = shakedown.Persona(
            slug="tester", model="claude-sonnet-5", background="Three years of TypeScript.",
            before="One spreadsheet script.", why="Billing.",
            destination={"billing": "working"}, satisfied=["local-setup"])
        self.target = shakedown.Target(name="fixture", description="the synthetic fixture", spec={})
        self.said: List[str] = []

    def turns(self, *streams: List[str]):
        """A tutor that answers with each stream in turn, and writes
        them where `run_turn` writes them."""
        seen = {"n": 0}

        def fake(cwd, env, cmd, out: Path, timeout):
            lines = streams[min(seen["n"], len(streams) - 1)]
            seen["n"] += 1
            self.said.append(cmd[2])
            out.write_text("\n".join(lines) + "\n", encoding="utf-8")
            return lines, None

        return mock.patch.object(session, "run_turn", side_effect=fake)

    def persona_says(self, *answers: str):
        seen = {"n": 0}

        def fake(cmd, cwd, env, timeout):
            said = answers[min(seen["n"], len(answers) - 1)]
            seen["n"] += 1
            return record(said)

        return mock.patch.object(shakedown, "_launch", side_effect=fake)

    def run_one(self, turn_cap: int = 2) -> Dict:
        return shakedown.run_one(self.target, self.persona, "invoice-totals", "claude-opus-5-5",
                                 "token", self.out, turn_cap=turn_cap)

    def test_a_conversation_runs_to_the_turn_cap_and_says_so(self) -> None:
        with self.turns(stream("The walkthrough."), stream("More.")), \
                self.persona_says("Where do I start?", "And then?"):
            r = self.run_one(turn_cap=2)
        self.assertEqual(r["errors"], [])
        self.assertEqual(r["ended"], shakedown.END_CAP)
        self.assertEqual(r["said"], 2)
        # The learner's first line is the one a learner types, and the
        # persona's lines are the rest.
        self.assertEqual(self.said, [shakedown.OPENING, "Where do I start?", "And then?"])
        self.assertTrue((self.out / "turn-3.jsonl").is_file())
        self.assertTrue((self.out / "conversation.md").is_file())
        self.assertTrue((self.out / "learner" / "profile.md").is_file())
        self.assertIn("Three years of TypeScript",
                      (self.out / "learner" / "profile.md").read_text(encoding="utf-8"))

    def test_the_persona_giving_up_ends_it_and_the_tutor_never_hears_the_mark(self) -> None:
        with self.turns(stream("The walkthrough.")), \
                self.persona_says("I still cannot tell which file.\n\nSTOP: the same answer twice"):
            r = self.run_one(turn_cap=5)
        self.assertEqual(r["ended"], shakedown.END_STOPPED)
        self.assertEqual(r["marks"], [{"kind": "STOP", "said": "the same answer twice", "turn": 1}])
        self.assertEqual(self.said, [shakedown.OPENING])
        self.assertNotIn("STOP:", (self.out / "conversation.md").read_text(encoding="utf-8"))

    def test_a_mark_is_lifted_off_before_the_tutor_sees_the_line(self) -> None:
        with self.turns(stream("The walkthrough."), stream("Yes.")), \
                self.persona_says("What is a dataclass?\n\nASSUMED: what a dataclass is"):
            r = self.run_one(turn_cap=1)
        self.assertEqual(r["marks"], [{"kind": "ASSUMED", "said": "what a dataclass is", "turn": 1}])
        self.assertEqual(self.said[1], "What is a dataclass?")

    def test_the_lesson_closing_ends_it(self) -> None:
        def closes(cwd, env, cmd, out: Path, timeout):
            """A tutor whose turn closed the lesson, which is what
            `rolling-close-task` does: the marker goes. The world is
            the run's own temporary directory, and the session's
            working directory is the repository inside it."""
            self.said.append(cmd[2])
            lines = stream("Closed.")
            out.write_text("\n".join(lines) + "\n", encoding="utf-8")
            found = sorted(Path(cwd).parent.glob("config/plugins/data/*/repos/*/lesson"))
            self.assertEqual(len(found), 1, f"one open-lesson marker, found {found}")
            found[0].unlink()
            return lines, None

        with mock.patch.object(session, "run_turn", side_effect=closes), \
                self.persona_says("Thanks, that is clear."):
            r = self.run_one(turn_cap=5)
        self.assertEqual(r["ended"], shakedown.ENDS[shakedown.CLOSED])
        self.assertEqual(r["said"], 0)

    def test_a_broken_turn_is_the_run_and_not_the_lesson(self) -> None:
        def broken(cwd, env, cmd, out: Path, timeout):
            out.write_text("", encoding="utf-8")
            return [], "claude exited 1"

        with mock.patch.object(session, "run_turn", side_effect=broken), self.persona_says("x"):
            r = self.run_one()
        self.assertEqual(r["ended"], shakedown.END_BROKEN)
        self.assertIn("turn 1: claude exited 1", r["errors"])
        self.assertTrue((self.out / "conversation.md").is_file())

    def test_a_broken_conversation_still_leaves_its_own_record(self) -> None:
        """`run.json` is what a later reader has; losing it on the one
        conversation that went wrong loses the only account of why."""
        def broken(cwd, env, cmd, out: Path, timeout):
            out.write_text("", encoding="utf-8")
            return [], "claude exited 1"

        with mock.patch.object(session, "run_turn", side_effect=broken), self.persona_says("x"):
            self.run_one()
        told = json.loads((self.out / "run.json").read_text(encoding="utf-8"))
        self.assertEqual(told["ended"], shakedown.END_BROKEN)
        self.assertIn("turn 1: claude exited 1", told["errors"])

    def test_a_learner_directory_it_cannot_find_is_a_broken_run_not_a_closed_lesson(self) -> None:
        """CLOSED is the most favourable ending in the vocabulary, so a
        harness fault that read as one would arrive looking like the
        lesson landing perfectly."""
        with self.turns(stream("The walkthrough.")), self.persona_says("x"), \
                mock.patch.object(shakedown.seed, "apply", return_value=[]):
            r = self.run_one()
        self.assertEqual(r["ended"], shakedown.END_BROKEN)
        self.assertTrue(any("learner directories" in e for e in r["errors"]), r["errors"])

    def test_a_persona_that_did_not_answer_is_the_run_too(self) -> None:
        with self.turns(stream("The walkthrough.")), \
                mock.patch.object(shakedown, "_launch", return_value=("not json", "", False)):
            r = self.run_one()
        self.assertEqual(r["ended"], shakedown.END_BROKEN)
        self.assertTrue(any("persona 1" in e for e in r["errors"]))

    def test_what_the_tutor_ran_is_recorded_with_whether_it_came_back_an_error(self) -> None:
        with self.turns(stream("Run this.", calls=[("python3 -m unittest -q", True),
                                                   ("git status", False)]),
                        stream("That is the failure the exercise is about.")), \
                self.persona_says("ok"):
            r = self.run_one(turn_cap=1)
        self.assertEqual(r["commands"], [{"command": "python3 -m unittest -q", "error": True},
                                         {"command": "git status", "error": False}])

    def test_the_persona_process_is_in_the_evidence_and_carries_nothing_of_the_tutor_s(self) -> None:
        with self.turns(stream("The walkthrough.")), self.persona_says("Where do I start?"):
            self.run_one(turn_cap=1)
        told = json.loads((self.out / "persona-1.cmd.json").read_text(encoding="utf-8"))
        self.assertNotIn("--plugin-dir", told["argv"])
        self.assertNotIn("ROLLING_DATA", told["env"])
        # Its own configuration, and not the tutor's; and a directory of
        # its own, since a target keeps a CLAUDE.md at its root.
        self.assertTrue(told["env"]["CLAUDE_CONFIG_DIR"].endswith("persona-config"))
        self.assertTrue(told["cwd"].endswith("persona-cwd"))
        # PWD, which the cleaned environment passes through, otherwise
        # names the directory the author ran from.
        self.assertEqual(told["env"]["PWD"], told["cwd"])
        self.assertNotIn("OLDPWD", told["env_names"])
        self.assertEqual(sorted(Path(told["cwd"]).glob("*")) if Path(told["cwd"]).is_dir() else [], [])

    def test_the_conversation_the_persona_is_given_carries_no_tool_output(self) -> None:
        # The one place a held test or a reference could travel.
        seen: List[str] = []

        def fake(cmd, cwd, env, timeout):
            seen.append(cmd[2])
            return record("ok")

        with self.turns(stream("Run this.", calls=[("python3 -m unittest -q", True)])), \
                mock.patch.object(shakedown, "_launch", side_effect=fake):
            self.run_one(turn_cap=1)
        self.assertIn("[tool: Bash python3 -m unittest -q (error)]", seen[0])
        self.assertNotIn("<output>", seen[0])

    def test_both_costs_are_counted_separately(self) -> None:
        with self.turns(stream("The walkthrough.", cost=0.11), stream("More.", cost=0.07)), \
                mock.patch.object(shakedown, "_launch", return_value=record("ok", cost=0.004)):
            r = self.run_one(turn_cap=1)
        self.assertAlmostEqual(r["cost_usd"], 0.18)
        self.assertAlmostEqual(r["persona_cost_usd"], 0.004)


class Report(unittest.TestCase):
    def result(self, **kw) -> Dict:
        base = {"target": "fixture", "persona": "tester", "lesson": "invoice-totals",
                "model": "claude-opus-5-5", "persona_model": "claude-sonnet-5",
                "ended": shakedown.END_CAP, "said": 2, "turns": 7, "cost_usd": 0.34,
                "persona_cost_usd": 0.01, "marks": [], "commands": [], "errors": [],
                "subject": "the synthetic fixture", "kept": ""}
        base.update(kw)
        return base

    def test_it_names_what_the_learner_hit_per_lesson_and_per_persona(self) -> None:
        said = shakedown.report(shakedown.Target(name="fixture"), [
            self.result(marks=[{"kind": "ASSUMED", "said": "what a migration is", "turn": 2}]),
            self.result(persona="other", lesson="slot-overlap", ended=shakedown.END_STOPPED,
                        marks=[{"kind": "STOP", "said": "going in circles", "turn": 3}]),
        ], "20261218-120000")
        self.assertIn("## invoice-totals", said)
        self.assertIn("## slot-overlap", said)
        self.assertIn("### tester (claude-sonnet-5)", said)
        self.assertIn("what a migration is", said)
        self.assertIn("going in circles", said)
        self.assertIn(shakedown.END_STOPPED, said)
        self.assertIn("fixture/tester/invoice-totals/conversation.md", said)
        self.assertIn("persona-<turn>.cmd.json", said)
        self.assertIn("persona-<turn>.json", said)

    def test_every_claim_in_it_is_the_persona_s_own_words_or_a_command_that_ran(self) -> None:
        """What `no verdict` means here, as something a test can hold:
        the report generates no prose of its own about a conversation.
        Every bullet under one is a mark quoted whole, a command the
        tutor ran, or something that went wrong in the run."""
        marks = [{"kind": "ASSUMED", "said": "what a migration is", "turn": 2},
                 {"kind": "UNANSWERED", "said": "whether to run the tests first", "turn": 3}]
        commands = [{"command": "python3 -m unittest -q", "error": True}]
        said = shakedown.report(shakedown.Target(name="fixture"),
                                [self.result(marks=marks, commands=commands)], "20261218-120000")
        for line in [l for l in said.split("\n") if l.startswith("- ")]:
            body = line[2:]
            quoted = ([m["said"] for m in marks]
                      + [c["command"] for c in commands])
            self.assertTrue(any(q in body for q in quoted), f"the report wrote prose of its own: {line!r}")

    def test_a_run_that_broke_says_so_apart_from_the_lesson(self) -> None:
        said = shakedown.report(shakedown.Target(name="fixture"),
                                [self.result(ended=shakedown.END_BROKEN, errors=["turn 2: timed out after 900s"])],
                                "20261218-120000")
        self.assertIn("which is not the lesson", said)
        self.assertIn("timed out after 900s", said)

    def test_a_persona_that_marked_nothing_is_said_rather_than_left_blank(self) -> None:
        said = shakedown.report(shakedown.Target(name="fixture"), [self.result()], "20261218-120000")
        self.assertIn("marked nothing", said)

    def test_both_costs_are_in_it(self) -> None:
        said = shakedown.report(shakedown.Target(name="fixture"),
                                [self.result(), self.result(persona="other")], "20261218-120000")
        self.assertIn("$0.68 the tutor", said)
        self.assertIn("$0.02 the personas", said)


if __name__ == "__main__":
    unittest.main()
