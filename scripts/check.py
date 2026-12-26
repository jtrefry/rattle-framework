#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Check that docs/dependencies.md says what graph.json says, and that the graph keeps its own rules."""

import json
import re
import sys
from pathlib import Path


def problems(groups, page):
    """Everything wrong with the graph or the page, in words."""
    graph = {name: needs for group in groups.values() for name, needs in group.items()}
    found = []

    for name, needs in graph.items():
        found += [f"{name} needs {other}, which is not in graph.json" for other in needs if other not in graph]
        if "rattle-axum" in needs and name not in groups["frameworks"]:
            found.append(f"{name} needs rattle-axum: use axum-core")
        if name in groups["frameworks"]:
            allowed = {**groups["server"], **groups["foundation"]}
            found += [f"{name} is a framework, and must not need {other}" for other in needs if other not in allowed]

    def below(name, path):
        if name in path:
            found.append("goes in a circle: " + " -> ".join([*path, name]))
            return
        for other in graph.get(name, []):
            below(other, [*path, name])

    for name in graph:
        below(name, [])

    listed = {}
    for name, needs in re.findall(r"^\| \[([\w-]+)\]\([^)]*\) \|[^|]*\|([^|]*)\|$", page, re.M):
        listed[name] = re.findall(r"`([\w-]+)`", needs)
    for name in sorted(graph.keys() | listed.keys()):
        if sorted(graph.get(name, ["(missing)"])) != sorted(listed.get(name, ["(missing)"])):
            found.append(f"{name}: graph.json has {graph.get(name)}, and the complete list has {listed.get(name)}")

    drawn = re.findall(r"^\s*([\w-]+)(?:\[[^\]]*\])? --> ([\w-]+)", page, re.M)
    for name, other in drawn:
        if name in graph and other not in graph[name]:
            found.append(f"a diagram has {name} --> {other}, which is not in graph.json")
    if not any(name in graph for name, _ in drawn):
        found.append("found no arrows in the diagrams")
    if re.search(r"(flowchart|graph) (LR|RL)", page):
        found.append("a diagram runs sideways: use flowchart TD")
    return found


def main():
    root = Path(__file__).resolve().parent.parent
    found = problems(json.loads((root / "graph.json").read_text()), (root / "docs/dependencies.md").read_text())
    if found:
        sys.exit("\n".join(found))
    print("docs/dependencies.md and graph.json agree")


if __name__ == "__main__":
    main()
