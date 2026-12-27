#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Name the tests of every library, to run them in an app that has them all:

    bazel test $(python3 libs/rattle-framework/scripts/suites.py)

CI of a library tests it with the commits that it pins, and those can be older
than what an app gets. This tests the set in versions.json together.
"""

import json
from pathlib import Path

from release import targets

VERSIONS = Path(__file__).resolve().parent.parent / "versions.json"

if __name__ == "__main__":
    for name in json.loads(VERSIONS.read_text())["libraries"]:
        print("\n".join(f"{target}_test" for target in targets(name)))
