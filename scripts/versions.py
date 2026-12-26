#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Move versions.json to the newest commit on the main of every library.

    versions.py update

CI then makes the three starting apps with that set, and builds and tests them.
Only a set that passed there reaches this repo's main, and so the apps that run
`app.py update`.
"""

import json
import subprocess
import sys
from pathlib import Path

PATH = Path(__file__).resolve().parent.parent / "versions.json"


def newest(name):
    done = subprocess.run(["git", "ls-remote", f"https://github.com/jtrefry/{name}", "refs/heads/main"], capture_output=True, text=True)
    if done.returncode or not done.stdout:
        sys.exit(f"could not read {name}: {done.stderr.strip()}")
    return done.stdout.split()[0]


def main():
    if sys.argv[1:] != ["update"]:
        sys.exit(__doc__)
    known = json.loads(PATH.read_text())
    for name, commit in known["libraries"].items():
        known["libraries"][name] = newest(name)
        if known["libraries"][name] != commit:
            print(f"moved {name} {commit[:7]} to {known['libraries'][name][:7]}")
    PATH.write_text(json.dumps(known, indent=2) + "\n")


if __name__ == "__main__":
    main()
