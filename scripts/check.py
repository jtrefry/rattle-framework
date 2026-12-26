#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Check that docs/dependencies.md says what graph.json says, and that the graph keeps its own rules."""

import json
import re
import sys
from pathlib import Path


BOX = "classDef box fill:none,stroke:#64748b,stroke-width:1.5px"


def style(diagram):
    """What in a Mermaid diagram does not follow the style in AGENTS.md."""
    found = []
    if not diagram.startswith("flowchart TB\n"):
        found.append("a diagram does not run from top to bottom: use flowchart TB")
    if BOX not in diagram:
        found.append(f"a diagram needs this line: {BOX}")
    boxes = set(re.findall(r"^\s*(\w+)\[", diagram, re.M))
    classed = re.search(r"^\s*class ([\w,]+) box$", diagram, re.M)
    if boxes != set(classed[1].split(",") if classed else []):
        found.append("a diagram's class line must name every box")
    if re.search(r"theme|[^-]color:", diagram):
        found.append("a diagram sets a theme or a label color")
    return found


def problems(groups, page):
    """Everything wrong with the graph or the page, in words."""
    graph = {name: needs for group in groups.values() for name, needs in group.items()}
    found = []

    for name, needs in graph.items():
        found += [f"{name} needs {other}, which is not in graph.json" for other in needs if other not in graph]
        if "rattle-framework-axum" in needs and name not in groups["frameworks"]:
            found.append(f"{name} needs rattle-framework-axum: use axum-core")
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

    arrows = 0
    for diagram in re.findall(r"```mermaid\n(.*?)```", page, re.S):
        found += style(diagram)
        # The boxes have the short names, such as `json`.
        boxes = dict(re.findall(r'^\s*(\w+)\["([\w-]+)', diagram, re.M))
        names = {box: name if name in graph else f"rattle-framework-{name}" for box, name in boxes.items()}
        for start, end in re.findall(r"^\s*(\w+) --> (\w+)$", diagram, re.M):
            name, other = names.get(start), names.get(end)
            if name in graph and other not in graph[name]:
                found.append(f"a diagram has {name} --> {other}, which is not in graph.json")
            arrows += name in graph
    if not arrows:
        found.append("found no libraries in the diagrams")
    return found


def main():
    root = Path(__file__).resolve().parent.parent
    found = problems(json.loads((root / "graph.json").read_text()), (root / "docs/dependencies.md").read_text())
    for diagram in re.findall(r"```mermaid\n(.*?)```", (root / "README.md").read_text(), re.S):
        found += style(diagram)
    if found:
        sys.exit("\n".join(found))
    print("docs/dependencies.md and graph.json agree")


if __name__ == "__main__":
    main()
