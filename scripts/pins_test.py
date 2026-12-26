#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""pins.py on pretend libraries in small git repos, with no network."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "pins.py"


def workflow(pins):
    pins = {"anthropics/rattle": "1" * 40, **pins}
    return "".join(f"          repository: {repo}\n          ref: {commit}\n" for repo, commit in pins.items())


class Pins(unittest.TestCase):
    """`http` is built on `base`. Git is told to find GitHub in a local folder."""

    def setUp(self):
        self.space = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.space)
        (self.space / ".gitconfig").write_text(
            f'[user]\n\tname = t\n\temail = t@example.test\n'
            f'[url "file://{self.space}/hub/"]\n\tinsteadOf = https://github.com/\n[uploadpack]\n\tallowFilter = true\n')
        self.env = {**os.environ, "HOME": str(self.space), "GIT_CONFIG_NOSYSTEM": "1"}
        self.env.pop("XDG_CONFIG_HOME", None)
        self.base = [self.save("jtrefry/rattle-framework-base", {}, text) for text in "ab"]
        self.http = self.save("jtrefry/rattle-framework-http", {"jtrefry/rattle-framework-base": self.base[1]}, "a")

    def git(self, folder, *words):
        done = subprocess.run(["git", "-C", str(folder), *words], env=self.env, capture_output=True, text=True, check=True)
        return done.stdout.strip()

    def save(self, repo, pins, text):
        folder = self.space / "hub" / repo
        if not folder.exists():
            folder.mkdir(parents=True)
            self.git(folder, "init", "-q", "-b", "main")
        (folder / ".github/workflows").mkdir(parents=True, exist_ok=True)
        (folder / ".github/workflows/test.yml").write_text(workflow(pins))
        (folder / "text").write_text(text)
        self.git(folder, "add", "-A")
        self.git(folder, "commit", "-q", "-m", text)
        return self.git(folder, "rev-parse", "HEAD")

    def run_pins(self, command, pins, readme=None, module=None):
        app = self.space / "app"
        (app / ".github/workflows").mkdir(parents=True, exist_ok=True)
        path = app / ".github/workflows/test.yml"
        path.write_text(workflow(pins))
        if readme:
            (app / "README.md").write_text(readme)
            (app / "MODULE.bazel").write_text(module)
        done = subprocess.run([sys.executable, str(SCRIPT), command, str(app)], env=self.env, capture_output=True, text=True)
        return done.returncode, done.stdout + done.stderr, path.read_text()

    def test_pins_that_fit(self):
        code, said, _ = self.run_pins("check", {"jtrefry/rattle-framework-base": self.base[1], "jtrefry/rattle-framework-http": self.http})
        self.assertEqual((code, said), (0, "the pinned libraries fit together\n"))

    def test_an_older_one_than_a_library_was_tested_with(self):
        code, said, _ = self.run_pins("check", {"jtrefry/rattle-framework-base": self.base[0], "jtrefry/rattle-framework-http": self.http})
        self.assertEqual(code, 1)
        self.assertIn("here is older", said)

    def test_one_that_is_missing_or_not_on_main(self):
        self.assertIn("which is not pinned here", self.run_pins("check", {"jtrefry/rattle-framework-http": self.http})[1])
        code, said, _ = self.run_pins("check", {"jtrefry/rattle-framework-base": "3" * 40, "jtrefry/rattle-framework-http": self.http})
        self.assertEqual(code, 1)
        self.assertIn("is not on its main", said)

    def test_update_moves_all_but_the_compiler(self):
        code, said, text = self.run_pins("update", {"jtrefry/rattle-framework-base": "0" * 40, "jtrefry/rattle-framework-http": "0" * 40})
        self.assertEqual(code, 0, said)
        self.assertEqual(text, workflow({"jtrefry/rattle-framework-base": self.base[1], "jtrefry/rattle-framework-http": self.http}))

    def test_a_library_that_was_tested_before_the_repos_were_renamed(self):
        older = self.save("jtrefry/rattle-framework-http", {"jtrefry/rattle-base": self.base[1]}, "b")
        pins = {"jtrefry/rattle-framework-base": self.base[1], "jtrefry/rattle-framework-http": older}
        self.assertEqual(self.run_pins("check", pins)[:2], (0, "the pinned libraries fit together\n"))
        pins["jtrefry/rattle-framework-base"] = self.base[0]
        self.assertIn("here is older", self.run_pins("check", pins)[1])

    def test_a_readme_that_forgets_a_clone(self):
        module = 'path = "../rattle-framework-base",\npath = "../rattle-framework-http",\n'
        pins = {"jtrefry/rattle-framework-base": self.base[1], "jtrefry/rattle-framework-http": self.http}
        code, said, _ = self.run_pins("check", pins, "for name in base; do git clone it; done", module)
        self.assertEqual(code, 1)
        self.assertIn("does not say to clone rattle-framework-http", said)
        self.assertEqual(self.run_pins("check", pins, "for name in base http; do git clone it; done", module)[0], 0)


if __name__ == "__main__":
    unittest.main()
