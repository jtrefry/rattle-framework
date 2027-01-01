#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""maraca.py with a pretended GitHub and maraca.dev, and no network."""

import contextlib
import io
import json
import os
import unittest
from unittest import mock

import maraca

BASE, AXUM = "rattle-framework-base", "rattle-framework-axum"
OLD, NEW = "2027-01-01T00:00:00Z", "2027-02-01T00:00:00Z"


class Maraca(unittest.TestCase):
    def setUp(self):
        self.clock = 0
        self.main = {BASE: "a" * 40, AXUM: "b" * 40}
        self.tags = dict(self.main)
        self.version = "0.5.0"
        self.released = NEW
        self.live = {"rattle_framework_base": "0.4.0", "rattle_framework_axum": "0.4.0", "rattle_framework_axum_core": "0.4.0"}
        self.runs = {BASE: [], AXUM: []}
        self.started, self.cancelled, self.broken = [], [], []
        # How each new run ends. After the last one, they succeed.
        self.ends = []
        # Runs at once when a run is started, before GitHub reads main.
        self.meanwhile = lambda name: None
        for change in (
            mock.patch.object(maraca, "send", self.send),
            mock.patch.object(maraca, "repos", lambda: {BASE: set(), AXUM: {BASE}}),
            mock.patch.object(maraca.time, "sleep", self.sleep),
            mock.patch.object(maraca.time, "monotonic", lambda: self.clock),
            mock.patch.dict(os.environ, {"LIBRARY_ACTIONS_TOKEN": "secret"}),
            mock.patch("release.repos", lambda: {BASE: set(), AXUM: {BASE}}),
        ):
            change.start()
            self.addCleanup(change.stop)

    def sleep(self, seconds):
        self.clock += seconds

    def run_of(self, name, commit, end):
        run = {"id": 100 + sum(map(len, self.runs.values())), "head_sha": commit, "status": "in_progress", "conclusion": None, "end": end, "polls": 0}
        run["html_url"] = f"https://github.com/run/{run['id']}"
        self.runs[name].insert(0, run)
        return run

    def finish(self, name, run):
        run.update(status="completed", conclusion=run["end"])
        if run["end"] == "success":
            self.live.update({seed: self.version for seed in maraca.seeds(name)})

    def send(self, method, url, body, headers):
        self.assertEqual("Authorization" in headers, url.startswith("https://api.github.com/"), "only GitHub gets the token")
        if self.broken and self.broken[0] in url:
            self.broken.pop(0)
            return 502, "Bad Gateway"
        status, answer = self.answer(method, url)
        return status, answer if isinstance(answer, str) else json.dumps(answer)

    def answer(self, method, url):
        if "maraca.dev" in url:
            has = self.live.get(url.rsplit("/", 1)[1])
            return (200, {"latest_version": has, "versions": [{"version": has, "published_at": OLD}]}) if has else (404, "")
        name = BASE if BASE in url else AXUM
        if "raw.githubusercontent.com" in url:
            self.assertIn(self.main[name], url, "the version has to be from the commit that was looked at")
            return 200, f'module(name = "{name.replace("-", "_")}", version = "{self.version}")\n'
        if url.endswith("/commits/heads/main"):
            return 200, {"sha": self.main[name]}
        if "/commits/tags/" in url:
            return 200, {"sha": self.tags[name]}
        if "/releases/tags/" in url:
            tag = url.rsplit("/", 1)[1]
            return (200, {"tag_name": tag, "draft": False, "published_at": self.released}) if self.released and tag == f"v{self.version}" else (404, "")
        if url.endswith("/dispatches"):
            self.meanwhile(name)
            self.started.append(name)
            self.run_of(name, self.main[name], self.ends.pop(0) if self.ends else "success")
            return 204, ""
        if url.endswith("/cancel"):
            self.cancelled.append(name)
            return 202, "{}"
        if "/runs?" in url:
            return 200, {"workflow_runs": self.runs[name]}
        run = next(run for run in self.runs[name] if str(run["id"]) == url.rsplit("/", 1)[1])
        run["polls"] += 1
        if run["polls"] == 2:
            self.finish(name, run)
        return 200, run

    def publish(self):
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            maraca.publish()
        return said.getvalue()

    def refused(self):
        with self.assertRaises(SystemExit) as stopped:
            self.publish()
        return stopped.exception.code

    def test_each_library_goes_after_those_that_it_needs(self):
        self.assertIn("maraca.dev has the version on main of every library", self.publish())
        self.assertEqual(self.started, [BASE, AXUM])

    def test_a_listed_version_is_skipped_even_if_main_has_newer_commits(self):
        self.live = dict.fromkeys(self.live, "0.5.0")
        self.tags[BASE] = "c" * 40
        self.publish()
        self.assertEqual(self.started, [])

    def test_one_of_the_two_axum_libraries_is_enough_to_publish(self):
        self.live.update(rattle_framework_base="0.5.0", rattle_framework_axum_core="0.5.0")
        self.publish()
        self.assertEqual(self.started, [AXUM])

    def test_a_new_library_needs_no_earlier_version(self):
        del self.live["rattle_framework_base"]
        self.publish()
        self.assertEqual(self.started, [BASE, AXUM])

    def test_main_has_to_be_what_was_released(self):
        self.tags[AXUM] = "c" * 40
        said = self.refused()
        self.assertIn(f"{AXUM} v0.5.0 is commit ccccccc, but its main is bbbbbbb", said)
        self.assertIn("Nothing was published.", said)
        self.assertEqual(self.started, [], "no library starts, not even the one that is right")

    def test_a_version_has_to_be_released_and_higher_and_newer(self):
        self.released = None
        self.assertIn(f"{BASE} 0.5.0 is not released on GitHub", self.refused())
        self.released = OLD
        self.assertIn("v0.5.0 was not released after rattle_framework_base 0.4.0", self.refused())
        self.released, self.version = NEW, "0.3.9"
        self.assertIn("0.3.9 is not higher than rattle_framework_base 0.4.0", self.refused())
        self.assertEqual(self.started, [])

    def test_a_library_that_fails_is_tried_again(self):
        self.ends = ["failure", "failure"]
        self.publish()
        self.assertEqual(self.started, [BASE, BASE, BASE, AXUM])

    def test_it_stops_after_three_failures(self):
        self.ends = ["failure"] * 3
        self.assertIn(f"{BASE} 0.5.0 was not published", self.refused())
        self.assertEqual(self.started, [BASE] * 3)

    def test_a_cancelled_run_is_not_tried_again(self):
        self.ends = ["cancelled"]
        self.assertIn("was not published", self.refused())
        self.assertEqual(self.started, [BASE])

    def test_a_short_problem_at_github_does_not_stop_it(self):
        self.broken = ["/actions/runs/100", "/actions/runs/100", "maraca.dev", "/commits/heads/main"]
        self.publish()
        self.assertEqual(self.broken, [])
        self.assertEqual(self.started, [BASE, AXUM])

    def test_a_start_is_never_sent_twice(self):
        self.broken = ["/dispatches"]
        self.assertIn("failed: 502", self.refused())
        self.assertEqual(self.started, [])

    def test_it_waits_for_a_run_that_is_still_going(self):
        self.run_of(BASE, self.main[BASE], "success")
        self.publish()
        self.assertEqual(self.started, [AXUM])

    def test_a_run_of_another_commit_is_left_alone(self):
        self.run_of(BASE, "c" * 40, "success")
        self.assertIn("is being published from another commit", self.refused())
        self.assertEqual((self.started, self.cancelled), ([], []))

    def test_main_may_not_change_while_others_are_published(self):
        def change(name):
            self.main[AXUM] = "c" * 40

        self.meanwhile = change
        self.assertIn(f"The main of {AXUM} has changed", self.refused())
        self.assertEqual(self.started, [BASE])

    def test_a_run_that_got_a_newer_main_is_cancelled(self):
        def change(name):
            self.main[name] = "c" * 40

        self.meanwhile = change
        self.assertIn("so its run was cancelled", self.refused())
        self.assertEqual(self.cancelled, [BASE])

    def test_it_starts_nothing_that_github_would_cut_off(self):
        def slow(name):
            self.clock = maraca.LAST_START

        self.meanwhile = slow
        self.assertIn(f"not enough time left for {AXUM}", self.refused())
        self.assertEqual(self.started, [BASE])


if __name__ == "__main__":
    unittest.main()
