#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Each kind of mistake that check.py looks for is found."""

import copy
import json
import unittest
from pathlib import Path

from check import problems

ROOT = Path(__file__).resolve().parent.parent
GRAPH = json.loads((ROOT / "graph.json").read_text())
PAGE = (ROOT / "docs/dependencies.md").read_text()


class Check(unittest.TestCase):
    def found(self, words, group=None, name=None, needs=None, page=PAGE):
        graph = copy.deepcopy(GRAPH)
        if group:
            graph[group][name] = needs
        self.assertIn(words, "\n".join(problems(graph, page)))

    def test_the_repo_is_right(self):
        self.assertEqual(problems(GRAPH, PAGE), [])

    def test_an_add_on_may_not_need_the_server(self):
        self.found("use axum-core", "add-ons", "rattle-framework-upload", ["rattle-framework-axum"])

    def test_a_framework_may_not_need_storage(self):
        self.found("must not need rattle-framework-store", "frameworks", "rattle-framework-web", ["rattle-framework-axum", "rattle-framework-store"])

    def test_no_circles(self):
        self.found("goes in a circle", "foundation", "rattle-framework-base", ["rattle-framework-http"])

    def test_no_unknown_names(self):
        self.found("rattle-nothing, which is not", "foundation", "rattle-framework-base", ["rattle-nothing"])

    def test_the_list_must_agree(self):
        self.found("rattle-framework-gzip: graph.json has", page=PAGE.replace("[rattle-framework-gzip](", "[rattle-zip]("))

    def test_the_diagrams_must_agree(self):
        self.found("a diagram has rattle-framework-email --> rattle-framework-json", page=PAGE.replace("email --> html", "email --> json"))

    def test_no_sideways_diagrams(self):
        self.found("does not run from top to bottom", page=PAGE.replace("flowchart TB", "flowchart LR", 1))

    def test_boxes_are_outlines(self):
        self.found("needs this line", page=PAGE.replace("fill:none", "fill:#fff", 1))

    def test_every_box_has_the_style(self):
        self.found("must name every box", page=PAGE.replace("class app,", "class ", 1))

    def test_no_label_colors(self):
        self.found("a label color", page=PAGE.replace("stroke-width:1.5px", "stroke-width:1.5px,color:#fff", 1))


if __name__ == "__main__":
    unittest.main()
