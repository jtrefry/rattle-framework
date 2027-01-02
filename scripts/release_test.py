#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""release.py with small repos on this disk, and no network."""

import contextlib
import hashlib
import io
import json
import subprocess
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import release

BASE, HTTP = "rattle-framework-base", "rattle-framework-http"
PASSED = [{"status": "completed", "conclusion": "success"}]


def module(name, version, asks=""):
    return f'module(name = "{name.replace("-", "_")}", version = "{version}")\n{asks}'


class Release(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.out = self.home / "out"
        self.released = []
        self.checks = {}
        real = release.run

        def run(*command, folder=None):
            if command[0] == "gh":
                self.released.append(command)
                return "done"
            return real(*command, folder=folder)

        self.repo(BASE, module(BASE, "0.3.0"))
        self.repo(HTTP, module(HTTP, "0.3.0", 'bazel_dep(name = "rattle")\nbazel_dep(name = "rattle_framework_base", version = "0.3.0")\n'))
        for change in (mock.patch.multiple(release, GITHUB=f"{self.home}/", run=run), mock.patch.object(release.versions, "checks", lambda name, commit: self.checks.get(name, PASSED))):
            change.start()
            self.addCleanup(change.stop)

    def git(self, name, *args):
        subprocess.run(["git", "-C", str(self.home / "jtrefry" / name), "-c", "user.name=a", "-c", "user.email=a@example.com", *args], check=True, capture_output=True)

    def repo(self, name, text):
        folder = self.home / "jtrefry" / name
        if not folder.exists():
            folder.mkdir(parents=True)
            self.git(name, "init", "-q", "-b", "main")
        (folder / "MODULE.bazel").write_text(text)
        self.git(name, "add", ".")
        self.git(name, "commit", "-qm", "change")

    def commit(self, name):
        return subprocess.run(["git", "-C", str(self.home / "jtrefry" / name), "rev-parse", "main"], check=True, capture_output=True, text=True).stdout.strip()

    def quietly(self, what, *args):
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            what(*args)
        return said.getvalue()

    def refused(self, what, *args):
        with self.assertRaises(SystemExit) as stopped:
            self.quietly(what, *args)
        return stopped.exception.code

    def test_pack_makes_the_archives_and_a_registry_of_them(self):
        said = self.quietly(release.pack, self.out, [HTTP])
        self.assertIn("2 libraries are packed, 2 of them new, and nothing is released.", said)
        self.assertEqual(self.released, [])
        packed = json.loads((self.out / "release.json").read_text())
        self.assertEqual(list(packed), [BASE, HTTP], "what a library needs comes first")
        path = self.out / "rattle_framework_http-0.3.0.tar.gz"
        self.assertEqual(packed[HTTP]["sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
        with tarfile.open(path) as inside:
            self.assertEqual(inside.getnames(), ["rattle_framework_http-0.3.0", "rattle_framework_http-0.3.0/MODULE.bazel"])
        entry = self.out / "registry/modules/rattle_framework_http"
        self.assertEqual(json.loads((entry / "metadata.json").read_text())["versions"], ["0.3.0"])
        self.assertEqual((entry / "0.3.0/MODULE.bazel").read_text(), (self.home / "jtrefry" / HTTP / "MODULE.bazel").read_text())
        self.assertIn('"@rattle_framework_http//:http_test"', (self.out / "try/BUILD.bazel").read_text())

    def test_pack_refuses_what_should_not_be_released(self):
        self.repo(HTTP, module(HTTP, "0.3.0", 'bazel_dep(name = "rattle_framework_base", version = "0.2.0")\n'))
        self.checks[BASE] = []
        self.assertEqual(self.refused(release.pack, self.out, [HTTP]).split("\n"), [
            f"{HTTP} asks for {BASE} 0.2.0, and this release has 0.3.0",
            f"{BASE} {self.commit(BASE)[:7]} has not been checked",
        ])
        self.assertFalse((self.out / "release.json").exists())

    def test_a_dependency_needs_a_version(self):
        self.repo(HTTP, module(HTTP, "0.3.0", 'bazel_dep(name = "rattle_framework_base")\n'))
        self.assertIn("without a version", self.refused(release.pack, self.out, [HTTP]))

    def test_publish_releases_in_order_and_goes_on_after_a_stop(self):
        self.quietly(release.pack, self.out, [HTTP])
        self.git(BASE, "tag", "v0.3.0")
        said = self.quietly(release.publish, self.out)
        self.assertIn(f"{BASE} v0.3.0 is there already", said)
        made = [one for one in self.released if one[1:3] == ("release", "create")]
        self.assertEqual(len(made), 1)
        self.assertIn(f"jtrefry/{HTTP}", made[0])
        self.assertIn("- `rattle-framework-base` 0.3.0", made[0][-1])

    def test_a_repair_goes_with_what_is_released_already(self):
        self.git(BASE, "tag", "v0.3.0")
        self.git(HTTP, "tag", "v0.3.0")
        first = self.commit(BASE)
        self.assertIn("released already", self.refused(release.pack, self.home / "no", [HTTP]))
        self.repo(BASE, module(BASE, "0.3.0", "# newer\n"))
        self.repo(HTTP, module(HTTP, "0.3.1", 'bazel_dep(name = "rattle_framework_base", version = "0.3.0")\n'))
        said = self.quietly(release.pack, self.out, [HTTP])
        self.assertIn(f"note: {BASE} 0.3.0 is released already, and its main has newer commits", said)
        packed = json.loads((self.out / "release.json").read_text())
        self.assertEqual((packed[BASE]["commit"], packed[HTTP]["version"]), (first, "0.3.1"))
        with mock.patch.object(release, "HERE", self.home):
            self.assertIn("docs/releases has no page", self.refused(release.publish, self.out))

    def test_the_registry_has_an_older_version_that_a_library_asks_for(self):
        asks = 'bazel_dep(name = "rattle_framework_base", version = "0.3.0")\n'
        self.git(HTTP, "tag", "v0.3.0")
        self.repo(BASE, module(BASE, "0.3.1"))
        self.assertIn(f"asks for {BASE} 0.3.0, which was never released", self.refused(release.pack, self.home / "no", [HTTP]))
        self.git(BASE, "tag", "v0.3.0", "main~1")
        self.quietly(release.pack, self.out, [HTTP])
        entry = self.out / "registry/modules/rattle_framework_base"
        self.assertEqual(json.loads((entry / "metadata.json").read_text())["versions"], ["0.3.0", "0.3.1"])
        self.assertEqual((entry / "0.3.0/MODULE.bazel").read_text(), module(BASE, "0.3.0"))
        self.assertEqual((entry / "0.3.1/MODULE.bazel").read_text(), module(BASE, "0.3.1"))
        self.assertEqual(json.loads((self.out / "release.json").read_text())[BASE]["version"], "0.3.1", "only the new version is released")
        self.assertIn(asks, (self.out / "registry/modules/rattle_framework_http/0.3.0/MODULE.bazel").read_text())

    def test_a_repo_can_have_a_second_library(self):
        self.assertEqual(release.targets("rattle-framework-tls"), ["@rattle_framework_tls//:tls", "@rattle_framework_tls//core:tls_core"])
        self.assertEqual(release.targets(HTTP), ["@rattle_framework_http//:http"])

    def test_versions_that_fit(self):
        for asked, has, answer in [("0.3.0", "0.3.0", True), ("0.3.0", "0.3.1", True), ("0.3.1", "0.3.0", False), ("0.3.0", "0.4.0", False), ("", "0.3.0", False)]:
            self.assertEqual(release.fits(asked, has), answer, (asked, has))

    def framework(self, version, pins):
        (self.home / "docs/releases").mkdir(parents=True)
        (self.home / "docs/releases" / f"{version}.md").write_text("notes\n")
        (self.home / "versions.json").write_text(json.dumps({"libraries": pins}) + "\n")

    def test_ready_stops_unless_versions_notes_and_pins_match(self):
        graph = {BASE: set(), HTTP: {BASE}}
        pins = {BASE: self.commit(BASE), HTTP: self.commit(HTTP)}
        self.framework("0.3.0", pins)
        with mock.patch.object(release, "HERE", self.home), mock.patch.object(release, "repos", lambda: graph):
            said = self.quietly(release.ready)
            self.assertIn("every library main is 0.3.0", said)
            self.repo(HTTP, module(HTTP, "0.4.0", 'bazel_dep(name = "rattle_framework_base", version = "0.3.0")\n'))
            pins = {BASE: self.commit(BASE), HTTP: self.commit(HTTP)}
            (self.home / "versions.json").write_text(json.dumps({"libraries": pins}) + "\n")
            self.assertIn("every library main needs the same first two numbers", self.refused(release.ready))
            self.repo(HTTP, module(HTTP, "0.3.0", 'bazel_dep(name = "rattle_framework_base", version = "0.3.0")\n'))
            pins = {BASE: self.commit(BASE), HTTP: self.commit(HTTP)}
            (self.home / "versions.json").write_text(json.dumps({"libraries": pins}) + "\n")
            (self.home / "docs/releases/0.3.0.md").unlink()
            self.assertIn("docs/releases has no page", self.refused(release.ready))
            (self.home / "docs/releases/0.3.0.md").write_text("notes\n")
            (self.home / "versions.json").write_text(json.dumps({"libraries": {BASE: pins[BASE], HTTP: "0" * 40}}) + "\n")
            self.assertIn("versions.json has 0000000", self.refused(release.ready))

    def test_a_repair_of_one_library_can_be_packed_with_all_of_them(self):
        graph = {BASE: set(), HTTP: {BASE}}
        self.git(BASE, "tag", "v0.3.0")
        self.git(HTTP, "tag", "v0.3.0")
        self.repo(HTTP, module(HTTP, "0.3.1", 'bazel_dep(name = "rattle_framework_base", version = "0.3.0")\n'))
        self.framework("0.3.0", {BASE: self.commit(BASE), HTTP: self.commit(HTTP)})
        with mock.patch.object(release, "HERE", self.home), mock.patch.object(release, "repos", lambda: graph), mock.patch.object(release, "write_try"):
            self.assertEqual(self.refused(release.ready), "docs/releases has no page for 0.3.1. Every release links to it.")
            (self.home / "docs/releases/0.3.1.md").write_text("notes\n")
            self.assertIn("every library main is 0.3.0 or 0.3.1", self.quietly(release.ready))
            self.assertIn("2 libraries are packed, 1 of them new", self.quietly(release.pack, self.out, []))

    def test_pack_of_every_library_stops_before_the_archives(self):
        graph = {BASE: set(), HTTP: {BASE}}
        self.framework("0.3.0", {BASE: self.commit(BASE), HTTP: "0" * 40})
        with mock.patch.object(release, "HERE", self.home), mock.patch.object(release, "repos", lambda: graph):
            self.assertIn("versions.json has 0000000", self.refused(release.pack, self.out, []))
        self.assertFalse((self.out / "release.json").exists())

    def test_publish_refuses_when_main_or_a_file_has_changed(self):
        self.quietly(release.pack, self.out, [HTTP])
        path = self.out / "rattle_framework_http-0.3.0.tar.gz"
        kept = path.read_bytes()
        path.write_bytes(kept + b"\0")
        self.assertIn("is not what commit", self.refused(release.publish, self.out))
        path.write_bytes(kept)
        self.repo(HTTP, module(HTTP, "0.3.0", "# newer\n"))
        self.assertIn("has changed since it was packed", self.refused(release.publish, self.out))
        self.assertEqual(self.released, [])


if __name__ == "__main__":
    unittest.main()
