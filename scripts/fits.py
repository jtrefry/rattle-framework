#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Check that the build files of a repo ask for what graph.json says, and no more.

    fits.py FOLDER...    each a clone of rattle-something
    fits.py --tested     every library, at its commit in versions.json

A library in MODULE.bazel that nothing needs is not harmless: every app that
uses the repo would have to fetch it too. Libraries that only tests or examples
use are marked dev_dependency there, and are not looked at here.
"""

import re
import sys
import tempfile
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from app import CORES, repos, versions, with_needs


def problems(name, folder):
    """Where the build files of the repo `name` and the graph differ."""
    module = (folder / "MODULE.bazel").read_text()
    entries = re.findall(r'^bazel_dep\(name = "(rattle_framework_\w+)"([^)]*)\)', module, re.M)
    listed = {entry.replace("_", "-") for entry, more in entries if "dev_dependency" not in more}
    only_tests = {entry.replace("_", "-") for entry, more in entries if "dev_dependency" in more}
    needed = set(with_needs([name])) - {name}
    found = [f"{name}: MODULE.bazel has {extra}, which graph.json does not" for extra in sorted(listed - needed)]
    found += [f"{name}: graph.json has {missing}, and MODULE.bazel does not" for missing in sorted(needed - listed)]
    # What the library itself is built on: the deps of its rattle_library, not test_deps.
    built = set()
    for build in (folder / "BUILD.bazel", folder / "core/BUILD.bazel"):
        text = build.read_text() if build.is_file() else ""
        shared = dict(re.findall(r"^(\w+) = \[(.*?)^\]", text, re.M | re.S))
        for rule in re.findall(r"^rattle_library\((.*?)^\)", text, re.M | re.S):
            deps = re.search(r"^    deps = (?:(\w+)|\[(.*?)\])", rule, re.M | re.S)
            built |= set(re.findall(r'"@(rattle_framework_\w+)//', (shared.get(deps[1], "") if deps[1] else deps[2]) if deps else ""))
    uses = {one.replace("_", "-") for one in built} - {name}
    found += [f"{name}: BUILD.bazel uses {extra}, which graph.json does not have" for extra in sorted(uses - needed)]
    found += [f"{name}: graph.json has {extra}, which BUILD.bazel does not use" for extra in sorted(repos()[name] - uses)]
    core = folder / "core/BUILD.bazel"
    second = re.findall(r'^rattle_library\(\s+name = "(\w+)"', core.read_text(), re.M) if core.is_file() else []
    if second != ([CORES[name]] if name in CORES else []):
        found.append(f"{name}: core/ has {second or 'no library'}, and CORES in scripts/app.py says {CORES.get(name, 'that there is none')}")
    return found


def fetch(place):
    """The build files of a library at its tested commit, in a folder."""
    name, commit, folder = place
    for path in ("MODULE.bazel", "BUILD.bazel", "core/BUILD.bazel"):
        try:
            with urllib.request.urlopen(f"https://raw.githubusercontent.com/jtrefry/{name}/{commit}/{path}", timeout=30) as answer:
                data = answer.read()
        except urllib.error.HTTPError as error:
            if error.code == 404 and path.startswith("core/"):
                continue
            sys.exit(f"could not read {path} of {name}: {error}")
        (folder / path).parent.mkdir(parents=True, exist_ok=True)
        (folder / path).write_bytes(data)
    return folder


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    if sys.argv[1:] == ["--tested"]:
        with tempfile.TemporaryDirectory() as scratch, ThreadPoolExecutor() as pool:
            places = [(name, commit, Path(scratch) / name) for name, commit in versions()["libraries"].items()]
            return report(list(pool.map(fetch, places)))
    report(map(Path, sys.argv[1:]))


def report(folders):
    found = []
    for folder in folders:
        named = re.search(r'^module\(name = "(rattle_framework_\w+)"', (folder / "MODULE.bazel").read_text(), re.M)
        found += problems(named[1].replace("_", "-"), folder) if named else [f"{folder.name}: the module's name must start with rattle_framework_"]
    if found:
        sys.exit("\n".join(found))
    print("the build files ask for what graph.json says")


if __name__ == "__main__":
    main()
