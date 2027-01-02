#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""advisories.py with pretend advisories, and no network."""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import advisories

ONE = """```toml
[advisory]
id = "RUSTSEC-2024-0001"
package = "rustls"
aliases = ["CVE-2024-11111", "GHSA-aaaa-bbbb-cccc"]
```

# An endless loop

More about it, and `code`.
"""
TWO = ONE.replace("0001", "0002").replace('aliases = ["CVE-2024-11111", "GHSA-aaaa-bbbb-cccc"]\n', "").replace("An endless loop", "A `panic` for @everyone")


def github(number, title="A title", cve=None, references=(), project="rustls"):
    return {"ghsa_id": number, "cve_id": cve, "summary": title, "references": list(references), "html_url": f"https://example.com/{number}",
            "vulnerabilities": [{"package": {"name": project}}]}


class Advisories(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        (self.folder / "crates/rustls").mkdir(parents=True)
        (self.folder / "crates/other").mkdir()
        (self.folder / "crates/rustls/RUSTSEC-2024-0001.md").write_text(ONE)
        (self.folder / "crates/rustls/RUSTSEC-2024-0002.md").write_text(TWO)
        (self.folder / "crates/other/RUSTSEC-2024-0003.md").write_text(ONE)
        self.rustsec = advisories.from_rustsec(self.folder, ["rustls", "webpki"])

    def test_reads_the_advisories_of_our_projects_and_no_others(self):
        self.assertEqual([one["numbers"] for one in self.rustsec], [["RUSTSEC-2024-0001", "CVE-2024-11111", "GHSA-aaaa-bbbb-cccc"], ["RUSTSEC-2024-0002"]])
        self.assertEqual(self.rustsec[0]["title"], "An endless loop")
        self.assertEqual(self.rustsec[0]["url"], "https://rustsec.org/advisories/RUSTSEC-2024-0001.html")

    def test_the_same_problem_from_both_sources_counts_once(self):
        found = advisories.from_github([
            github("GHSA-aaaa-bbbb-cccc"),
            github("GHSA-dddd-dddd-dddd", references=["https://rustsec.org/advisories/RUSTSEC-2024-0002.html"]),
            github("GHSA-eeee-eeee-eeee", cve="CVE-2024-22222"),
        ])
        numbers = [one["numbers"] for one in advisories.together([*self.rustsec, *found])]
        self.assertEqual(numbers, [
            ["RUSTSEC-2024-0001", "CVE-2024-11111", "GHSA-aaaa-bbbb-cccc"],
            ["RUSTSEC-2024-0002", "GHSA-dddd-dddd-dddd"],
            ["GHSA-eeee-eeee-eeee", "CVE-2024-22222"],
        ])
        # One that links two others makes them the same.
        link = {**found[2], "numbers": ["RUSTSEC-2024-0001", "RUSTSEC-2024-0002"]}
        self.assertEqual(len(advisories.together([*self.rustsec, link])), 1)

    def test_an_answer_to_any_of_its_numbers_is_enough(self):
        ask = lambda *answered: [one["numbers"][0] for one in advisories.open_ones({"RustSec": self.rustsec}, answered)]
        self.assertEqual(ask("RUSTSEC-2024-0001"), ["RUSTSEC-2024-0002"])
        self.assertEqual(ask("CVE-2024-11111"), ["RUSTSEC-2024-0002"])
        self.assertEqual(ask("RUSTSEC-2024-0001", "RUSTSEC-2024-0002"), [])

    def test_stops_if_a_source_has_nothing_that_we_know(self):
        for found in ([], advisories.from_github([github("GHSA-eeee-eeee-eeee")])):
            with self.assertRaises(SystemExit) as stopped:
                advisories.open_ones({"RustSec": self.rustsec, "GitHub": found}, ["RUSTSEC-2024-0001"])
            self.assertIn("GitHub has none of the advisories that we know", stopped.exception.code)

    def test_an_issue_says_which_library_and_notifies_nobody(self):
        title, text = advisories.issue(self.rustsec[1], {"rattle-framework-tls": ["rustls"], "rattle-framework-crypto": ["sha2"]})
        self.assertEqual(title, "Check RUSTSEC-2024-0002, a security problem in rustls")
        self.assertIn("| `A 'panic' for @everyone` |", text)
        self.assertIn("rattle-framework-tls", text)
        self.assertNotIn("rattle-framework-crypto", text)

    def whole(self, wanted, issues):
        """Run all of it. What it prints, and the issues that it opens."""
        path = self.folder / "advisories.json"
        path.write_text(json.dumps({"ported": {"rattle-framework-tls": ["rustls"]}, "answered": {"RUSTSEC-2024-0001": "No."}}))
        opened = []

        def run(*command):
            if command[0] == "git":
                target = Path(command[-1]) / "crates/rustls"
                target.mkdir(parents=True)
                (target / "1.md").write_text(ONE)
                (target / "2.md").write_text(TWO)
                return ""
            if command[:2] == ("gh", "api"):
                return json.dumps([[github("GHSA-aaaa-bbbb-cccc")], [github("GHSA-eeee-eeee-eeee")]])
            if command[:3] == ("gh", "issue", "list"):
                return json.dumps([{"title": title} for title in issues])
            self.assertEqual(command[:3], ("gh", "issue", "create"))
            opened.append(command[4])
            return "https://example.com/issue\n"

        said = io.StringIO()
        with mock.patch.multiple(advisories, PATH=path, run=run), contextlib.redirect_stdout(said):
            advisories.main(wanted)
        return said.getvalue(), opened

    def test_opens_one_issue_for_each_new_problem(self):
        new = ["Check RUSTSEC-2024-0002, a security problem in rustls", "Check GHSA-eeee-eeee-eeee, a security problem in rustls"]
        said, opened = self.whole(["issues"], [])
        self.assertIn("3 security problems in 1 projects, 2 without an answer", said)
        self.assertEqual(opened, new)
        self.assertEqual(self.whole(["issues"], new[:1])[1], new[1:])
        self.assertEqual(self.whole(["issues"], new)[1], [])
        self.assertEqual(self.whole([], [])[1], [])

    def test_our_own_list_makes_sense(self):
        known = json.loads(advisories.PATH.read_text())
        graph = json.loads((advisories.PATH.parent / "graph.json").read_text())
        libraries = {name for group in graph.values() for name in group}
        # This list may come before the library is on the map.
        self.assertLessEqual(set(known["ported"]) - {"rattle-framework-tls"}, libraries)
        for number, why in known["answered"].items():
            self.assertRegex(number, f"^{advisories.NUMBER}$")
            self.assertTrue(why.endswith("."), number)


if __name__ == "__main__":
    unittest.main()
