#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Check that every Rattle sample in the Markdown files is in a real program.

    samples.py [FOLDER [MORE...]]

A sample that nobody builds can go wrong without anybody noticing. So each
paragraph of a ```rust block has to stand, line by line, in a program that
Bazel builds: in `examples/`, `refused/`, `src/` or `tests/` of FOLDER, or in
the folders after it. One program has to have the whole block, and has to
import what the block imports.

Indentation, empty lines and comments do not count. A comment on a line of its
own ends a paragraph, so `// ...` can stand for what the sample leaves out. The
`{` at the end of a line does not count either, so a sample can show only the
head of a function.
"""

import re
import subprocess
import sys
from pathlib import Path

BLOCK = re.compile(r"^( *)```rust *\n(.*?)^ *```", re.S | re.M)
USE = re.compile(r"^ *(?:pub )?use ([^;]+);", re.M)


def names(tree, before=""):
    """The full names in `a::{b, c::D}`: a::b and a::c::D."""
    tree = tree.strip()
    if not tree.endswith("}"):
        return {before + tree} if tree else set()
    path, inside = tree[:-1].split("{", 1)
    parts, depth = [""], 0
    for letter in inside:
        depth += {"{": 1, "}": -1}.get(letter, 0)
        if letter == "," and depth == 0:
            parts.append("")
        else:
            parts[-1] += letter
    return set().union(*(names(part, before + path) for part in parts))


def read(text):
    """What the text imports, and its other lines in paragraphs."""
    uses = set().union(*(names(re.sub(r"\s+", " ", tree)) for tree in USE.findall(text)))
    paragraphs = [[]]
    for line in USE.sub("", text).splitlines():
        line = re.sub(r"\s+//.*$", "", line).strip()
        if line.startswith("//") and not line.startswith(("///", "//!")) or not line:
            paragraphs.append([])
        elif not line.startswith("//"):
            paragraphs[-1].append(line.removesuffix("{").strip())
    return uses, [part for part in paragraphs if part]


def lacks(program, sample):
    """The first thing in the sample that the program does not have."""
    uses, lines = program[0], [line for part in program[1] for line in part]
    if sample[0] - uses:
        return ["use " + name for name in sorted(sample[0] - uses)]
    for part in sample[1]:
        if not any(lines[at : at + len(part)] == part for at in range(len(lines))):
            return part
    return []


def tracked(root):
    # Files that are not committed yet count as well.
    git = ["git", "ls-files", "-co", "--exclude-standard"]
    listed = subprocess.run(git, cwd=root, check=True, capture_output=True, text=True).stdout.splitlines()
    return [name for name in sorted(set(listed)) if (root / name).is_file()]


def programs(root):
    files = tracked(root)
    build = "\n".join((root / name).read_text() for name in files if Path(name).name == "BUILD.bazel")
    # rattle-framework itself has no BUILD.bazel. Its CI copies `tests` into an app.
    builds = (root / "BUILD.bazel").is_file()
    for name in files:
        if re.search(r"(^|/)(examples|refused|src|tests)/.*\.rt$", name):
            path = Path(name)
            # Bazel finds what is in `src/` by itself.
            if builds and "src" not in path.parts and not re.search(rf"\b({re.escape(path.stem)}|{re.escape(path.parent.name)}/)", build):
                sys.exit(f"{name} is in no BUILD.bazel, so nothing builds it")
            yield read((root / name).read_text())


def main(folders):
    root = Path(folders[0] if folders else ".")
    known = [program for folder in folders or ["."] for program in programs(Path(folder))]
    count, bad = 0, 0
    for name in tracked(root):
        if not name.endswith(".md"):
            continue
        text = (root / name).read_text()
        for block in BLOCK.finditer(text):
            count += 1
            sample = read(block.group(2))
            missing = [lacks(program, sample) for program in known]
            if [] in missing:
                continue
            bad += 1
            print(f"{name}:{text[: block.start()].count(chr(10)) + 1}: no program has this sample.")
            # A program that has the imports is the likeliest one.
            for line in max(missing, key=lambda part: not part[0].startswith("use "), default=[])[:5]:
                print(f"    {line}")
    if bad:
        sys.exit(f"{bad} of {count} samples are in no program that is built")
    print(f"all {count} samples are in programs that are built")


if __name__ == "__main__":
    main(sys.argv[1:])
