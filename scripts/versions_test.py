#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""versions.py with pretend answers from GitHub, and no network."""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import versions

OLD, NEW = "a" * 40, "b" * 40


def run(status="completed", conclusion="success"):
    return {"status": status, "conclusion": conclusion}


class Versions(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "versions.json"
        self.path.write_text(json.dumps({"rattle": {"commit": OLD}, "libraries": {"rattle-framework-http": OLD, "rattle-framework-json": OLD}}))

    def update(self, newest, checks):
        """Run it. What it prints, and the libraries that versions.json has then."""
        said = io.StringIO()
        with mock.patch.multiple(versions, PATH=self.path, newest=newest.get, checks=lambda name, commit: checks[name]), contextlib.redirect_stdout(said):
            versions.update()
        return said.getvalue(), json.loads(self.path.read_text())

    def test_a_library_that_passed_moves_and_the_others_stay(self):
        said, known = self.update({"rattle-framework-http": OLD, "rattle-framework-json": NEW}, {"rattle-framework-json": [run(), run(conclusion="skipped")]})
        self.assertEqual(said, "moved rattle-framework-json aaaaaaa to bbbbbbb\n")
        self.assertEqual(known, {"rattle": {"commit": OLD}, "libraries": {"rattle-framework-http": OLD, "rattle-framework-json": NEW}})

    def test_one_library_that_is_not_ready_stops_all(self):
        newest = {"rattle-framework-http": NEW, "rattle-framework-json": NEW}
        for runs, why in [
            ([], "has not been checked"),
            ([run(), run("in_progress", None)], "is still being checked"),
            ([run(), run(conclusion="failure"), run("queued", None)], "did not pass its checks"),
            ([run(conclusion="cancelled")], "did not pass its checks"),
        ]:
            before = self.path.read_text()
            with self.assertRaises(SystemExit) as stopped:
                self.update(newest, {"rattle-framework-http": [run()], "rattle-framework-json": runs})
            self.assertEqual(stopped.exception.code, f"rattle-framework-json bbbbbbb {why}\nNothing was changed.")
            self.assertEqual(self.path.read_text(), before)

    def test_nothing_new_changes_nothing(self):
        said, known = self.update({"rattle-framework-http": OLD, "rattle-framework-json": OLD}, {})
        self.assertEqual((said, set(known["libraries"].values())), ("", {OLD}))


if __name__ == "__main__":
    unittest.main()
