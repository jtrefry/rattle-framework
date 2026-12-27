#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Move versions.json to the newest commit on the main of every library.

    versions.py update

It changes nothing if the checks of one of those commits failed or are still
running. CI then makes the three starting apps with that set, and builds and
tests them. Only a set that passed there reaches this repo's main, and so the
apps that run `app.py update`.

.github/workflows/newest.yml does all of this once a day, and opens a pull
request.
"""

import json
import os
import subprocess
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

PATH = Path(__file__).resolve().parent.parent / "versions.json"


def newest(name):
    done = subprocess.run(["git", "ls-remote", f"https://github.com/jtrefry/{name}", "refs/heads/main"], capture_output=True, text=True)
    if done.returncode or not done.stdout:
        sys.exit(f"could not read {name}: {done.stderr.strip()}")
    return done.stdout.split()[0]


def checks(name, commit):
    """What GitHub says about each check of a commit. A token only allows more requests in an hour."""
    ask = urllib.request.Request(f"https://api.github.com/repos/jtrefry/{name}/commits/{commit}/check-runs?per_page=100")
    token = os.environ.get("GH_TOKEN")
    if token:
        ask.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(ask, timeout=30) as answer:
        return json.load(answer)["check_runs"]


def problem(runs):
    """Why a commit with these checks cannot be used, or None if it can."""
    if not runs:
        return "has not been checked"
    if any(run["status"] == "completed" and run["conclusion"] not in ("success", "skipped", "neutral") for run in runs):
        return "did not pass its checks"
    if any(run["status"] != "completed" for run in runs):
        return "is still being checked"
    return None


def update():
    known = json.loads(PATH.read_text())
    names = list(known["libraries"])
    with ThreadPoolExecutor(8) as pool:
        found = dict(zip(names, pool.map(newest, names)))
        moved = [name for name in names if found[name] != known["libraries"][name]]
        why = dict(zip(moved, pool.map(lambda name: problem(checks(name, found[name])), moved)))
    bad = [f"{name} {found[name][:7]} {why[name]}" for name in moved if why[name]]
    if bad:
        sys.exit("\n".join(bad) + "\nNothing was changed.")
    for name in moved:
        print(f"moved {name} {known['libraries'][name][:7]} to {found[name][:7]}")
    known["libraries"] = found
    PATH.write_text(json.dumps(known, indent=2) + "\n")


if __name__ == "__main__":
    if sys.argv[1:] != ["update"]:
        sys.exit(__doc__)
    update()
