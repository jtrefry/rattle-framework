#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""app.py on libraries that are pretended with small git repos, with no network and no compiler."""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import app as script  # noqa: E402

COMPILER = b"a pretend compiler"


def run(*command, folder):
    done = subprocess.run(command, cwd=folder, capture_output=True, text=True)
    return done.returncode, done.stdout + done.stderr


class Plain(unittest.TestCase):
    def test_a_library_brings_all_that_it_needs_and_no_more(self):
        self.assertEqual(script.with_needs(["rattle-framework-store-files"]), ["rattle-framework-base", "rattle-framework-json", "rattle-framework-store", "rattle-framework-store-files"])
        session = script.with_needs(["rattle-framework-session"])
        self.assertIn("rattle-framework-axum", session)
        self.assertNotIn("axum-core", session)
        self.assertNotIn("rattle-framework-postgres", session)

    def test_what_is_written_is_read_back(self):
        names = ["rattle-framework-api", "rattle-framework-store-files", "rattle-framework-web"]
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "libraries.bzl").write_text(script.libraries_file(names))
            self.assertEqual(script.chosen(Path(folder)), names)
            # An app from before the libraries were renamed. `setup` gives it the new names.
            old = '"@rattle_store_files//:store_files", "@rattle_tiny_api//:tiny_api", "@rattle_web//:web"'
            (Path(folder) / "libraries.bzl").write_text(old)
            self.assertEqual(script.chosen(Path(folder)), names)

    def test_an_apps_own_part_of_the_module_stays(self):
        once = script.module_file('module(name = "a")\n\nbazel_dep(name = "mine", version = "1")\n', ["rattle-framework-store"])
        self.assertIn('bazel_dep(name = "mine", version = "1")', once)
        twice = script.module_file(once, ["rattle-framework-base"])
        self.assertIn('"mine"', twice)
        self.assertNotIn("rattle_framework_store", twice)
        self.assertEqual(once, script.module_file(twice, ["rattle-framework-store"]))

    def test_it_says_which_programs_a_computer_lacks(self):
        with tempfile.TemporaryDirectory() as empty, mock.patch.dict(os.environ, {"PATH": empty}):
            os.environ.pop("CC", None)
            said = "\n".join(script.missing_here())
            self.assertIn("There is no bazel", said)
            self.assertIn("There is no C compiler", said)
            for name in ("bazel", "gcc", "my-cc"):
                (Path(empty) / name).write_text("#!/bin/sh\n")
                (Path(empty) / name).chmod(0o755)
            self.assertNotIn("There is no", "\n".join(script.missing_here()))
            # Bazel takes the compiler that CC names, and no other.
            (Path(empty) / "gcc").unlink()
            self.assertIn("There is no C compiler", "\n".join(script.missing_here()))
            os.environ["CC"] = "my-cc"
            self.assertNotIn("There is no C compiler", "\n".join(script.missing_here()))

    def test_every_starting_app_has_versions_and_templates(self):
        for kinds, names in script.START.items():
            for name in script.with_needs(names):
                self.assertRegex(script.versions()["libraries"][name], r"^[0-9a-f]{40}$")
            self.assertTrue((ROOT / "templates" / ("both" if len(kinds) == 2 else kinds[0]) / "src/main.rt").is_file())


class WholeApp(unittest.TestCase):
    """The script as a person runs it. Git is told to find GitHub in a local folder."""

    @classmethod
    def setUpClass(cls):
        cls.space = Path(tempfile.mkdtemp())
        cls.hub = cls.space / "hub"
        home = cls.space / "home"
        home.mkdir()
        (home / ".gitconfig").write_text(
            f'[user]\n\tname = t\n\temail = t@example.test\n[protocol "file"]\n\tallow = always\n'
            f'[uploadpack]\n\tallowAnySHA1InWant = true\n[url "file://{cls.hub}/"]\n\tinsteadOf = https://github.com/\n')
        cls.before = dict(os.environ)
        os.environ.update(HOME=str(home), GIT_CONFIG_NOSYSTEM="1")
        os.environ.pop("XDG_CONFIG_HOME", None)
        versions = json.loads((ROOT / "versions.json").read_text())
        # For the test of a library that has no code yet.
        versions["libraries"].pop("rattle-framework-email", None)
        for name in versions["libraries"]:
            versions["libraries"][name] = cls.repo(f"jtrefry/{name}", {"README.md": name})
        versions["rattle"]["commit"] = cls.repo("anthropics/rattle", {"rattle/.gitignore": "/build\n"})
        versions["rattle"]["sha256"] = hashlib.sha256(COMPILER).hexdigest()
        (cls.space / "compiler").write_bytes(COMPILER)
        versions["rattle"]["compiler"] = f"file://{cls.space}/compiler"
        cls.framework = cls.hub / "jtrefry/rattle-framework"
        shutil.copytree(ROOT, cls.framework, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        (cls.framework / ".gitignore").write_text("__pycache__\n")
        (cls.framework / "versions.json").write_text(json.dumps(versions))
        cls.commit(cls.framework, "first")

    @classmethod
    def tearDownClass(cls):
        os.environ.clear()
        os.environ.update(cls.before)
        shutil.rmtree(cls.space)

    @classmethod
    def repo(cls, name, files):
        folder = cls.hub / name
        for path, text in files.items():
            (folder / path).parent.mkdir(parents=True, exist_ok=True)
            (folder / path).write_text(text)
        return cls.commit(folder, "first")

    @staticmethod
    def commit(folder, message):
        if not (folder / ".git").exists():
            subprocess.run(["git", "init", "-q", "-b", "main", str(folder)], check=True)
        subprocess.run(["git", "-C", str(folder), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(folder), "commit", "-q", "-m", message], check=True)
        return subprocess.run(["git", "-C", str(folder), "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()

    def new(self, name, *kinds):
        code, said = run(sys.executable, str(self.framework / "scripts/app.py"), "new", name, *kinds, folder=self.space)
        self.assertEqual(code, 0, said)
        return self.space / name

    def tell(self, app, *words):
        return run(sys.executable, "libs/rattle-framework/scripts/app.py", *words, folder=app)

    def wrong(self, app):
        """What `check` finds, but for the machine that this test runs on."""
        _, said = self.tell(app, "check")
        return [line for line in said.splitlines() if not re.match("There is no bazel|There is no C compiler|Rattle builds on|Everything that", line)]

    def test_new_add_remove_and_check(self):
        app = self.new("notes", "--api")
        self.assertEqual(self.wrong(app), [])
        self.assertIn('const TITLE: &\'static str = "notes";', (app / "src/main.rt").read_text())
        for path in app.rglob("*"):
            if path.is_file() and "libs" not in path.parts and ".git" not in path.parts:
                self.assertNotRegex(path.read_text(), r"APP_[A-Z]+", str(path))
        self.assertFalse((app / "libs/rattle-framework-html").exists())

        code, said = self.tell(app, "add", "session", "store-postgres")
        self.assertEqual(code, 0, said)
        # An app can't use what it didn't name.
        came_along = re.search("add it too: (.*)", said)[1].split(", ")
        # It has named json already.
        self.assertEqual(came_along, ["base", "crypto", "http", "postgres", "store"])
        self.assertTrue((app / "libs/rattle-framework-postgres/README.md").is_file())
        self.assertIn('"@rattle_framework_store_postgres//:store_postgres"', (app / "libraries.bzl").read_text())
        self.assertEqual(self.wrong(app), [])

        code, said = self.tell(app, "remove", "store-postgres")
        self.assertEqual(code, 0, said)
        self.assertFalse((app / "libs/rattle-framework-postgres").exists())
        self.assertNotIn("postgres", (app / "MODULE.bazel").read_text() + (app / ".gitmodules").read_text())
        self.assertTrue((app / "libs/rattle-framework-session").exists())
        self.assertEqual(self.wrong(app), [])
        # What was taken out can come back.
        self.assertEqual(self.tell(app, "add", "store-postgres")[0], 0)
        self.assertEqual(self.wrong(app), [])

    def test_a_new_app_keeps_private_keys_out_of_git(self):
        app = self.new("quiet", "--web")
        for path in ("certificates/acme-v02.api.letsencrypt.org/account.pem", "privkey.pem", "deep/down/server.key"):
            (app / path).parent.mkdir(parents=True, exist_ok=True)
            (app / path).write_text("a private key")
        (app / "src/certificates.rt").write_text("// Code may have any name.\n")
        subprocess.run(["git", "-C", str(app), "add", "--all"], check=True)
        added = subprocess.run(["git", "-C", str(app), "ls-files"], check=True, capture_output=True, text=True).stdout.splitlines()
        self.assertIn("src/certificates.rt", added)
        self.assertEqual([path for path in added if path.endswith((".pem", ".key"))], [])

    def test_an_agent_finds_the_page_about_going_online(self):
        for kind in ("--web", "--api"):
            app = self.new(f"online{kind}", kind)
            rules = (app / "AGENTS.md").read_text()
            page = re.search(r"follow `(libs/rattle-framework/docs/\S+\.md)`", rules)[1]
            self.assertIn("## What can only the owner do?", (app / page).read_text())
            self.assertIn("docs/deploy.md", (app / "README.md").read_text())

    def test_wrong_names_and_folders_are_refused(self):
        app = self.new("names", "--web")
        self.assertIn("planned, and has no code yet", self.tell(app, "add", "email")[1])
        self.assertIn("There is no rattle-framework-nothing", self.tell(app, "add", "nothing")[1])
        self.assertIn("does not name rattle-framework-jobs", self.tell(app, "remove", "jobs")[1])
        make = [sys.executable, str(self.framework / "scripts/app.py"), "new"]
        self.assertIn("is there already", run(*make, "names", "--web", folder=self.space)[1])
        self.assertIn("is there already", run(*make, "compiler", "--web", folder=self.space)[1])
        self.assertIn("lowercase", run(*make, "Bad_Name", "--web", folder=self.space)[1])
        self.assertIn("Say what it is", run(*make, "other", folder=self.space)[1])

    def test_each_kind_of_damage_is_found_and_setup_mends_it(self):
        app = self.new("damage", "--web", "--api")
        for harm, words in [
            (lambda: shutil.rmtree(app / "libs/rattle-framework-html"), "libs/rattle-framework-html is missing"),
            (lambda: (app / "libs/rattle/rattle/build/rattle").write_bytes(b"other"), "The compiler is missing, or is not the one"),
            (lambda: (app / "MODULE.bazel").write_text('module(name = "damage")\n'), "MODULE.bazel does not fit"),
        ]:
            harm()
            self.assertIn(words, "\n".join(self.wrong(app)))
            code, said = self.tell(app, "setup")
            self.assertEqual(code, 0, said)
            self.assertEqual(self.wrong(app), [])
        for path, change, words in [
            ("src/main.rt", lambda text: text.replace("#![never_panics]", ""), "has lost #![never_panics]"),
            ("BUILD.bazel", lambda text: text.replace('name = "damage",', 'name = "damage",\n    proved = False,'), "rattle_binary with proved = False"),
        ]:
            text = (app / path).read_text()
            (app / path).write_text(change(text))
            self.assertIn(words, "\n".join(self.wrong(app)))
            (app / path).write_text(text)
        (app / "libs/rattle-framework-json/README.md").write_text("mine")
        self.assertIn("libs/rattle-framework-json was edited here", "\n".join(self.wrong(app)))

    def test_a_compiler_that_is_not_the_tested_one_is_not_kept(self):
        app = self.new("tampered", "--web")
        (app / script.COMPILER).unlink()
        (self.space / "compiler").write_bytes(b"something else")
        try:
            code, said = self.tell(app, "setup")
        finally:
            (self.space / "compiler").write_bytes(COMPILER)
        self.assertIn("not the one that was tested", said)
        self.assertNotEqual(code, 0)
        self.assertFalse((app / script.COMPILER).exists())

    def test_a_clone_is_set_up_and_updated(self):
        app = self.new("cloned", "--api")
        self.commit(app, "the app")
        clone = self.space / "clone"
        self.assertEqual(run("git", "clone", "-q", str(app), str(clone), folder=self.space)[0], 0)
        self.assertEqual(run("git", "submodule", "update", "--init", "libs/rattle-framework", folder=clone)[0], 0)
        code, said = self.tell(clone, "setup")
        self.assertEqual(code, 0, said)
        self.assertEqual(self.wrong(clone), [])
        self.assertEqual(run("git", "status", "--porcelain", folder=clone), (0, ""))

        # A library moves, and the framework with it.
        newer = self.repo("jtrefry/rattle-framework-json", {"README.md": "newer"})
        versions = json.loads((self.framework / "versions.json").read_text())
        versions["libraries"]["rattle-framework-json"] = newer
        (self.framework / "versions.json").write_text(json.dumps(versions))
        self.commit(self.framework, "a newer set")
        self.assertEqual((clone / "libs/rattle-framework-json/README.md").read_text(), "rattle-framework-json")
        code, said = self.tell(clone, "update")
        self.assertEqual(code, 0, said)
        self.assertEqual((clone / "libs/rattle-framework-json/README.md").read_text(), "newer")
        self.assertEqual(self.wrong(clone), [])
        changed = run("git", "status", "--porcelain", folder=clone)[1].split()
        self.assertEqual(sorted(changed), ["M", "M", "libs/rattle-framework", "libs/rattle-framework-json"])


if __name__ == "__main__":
    unittest.main()
