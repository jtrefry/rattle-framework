#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""samples.py on small pretend libraries."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "samples.py"

PROGRAM = """\
#![never_panics]

use axum::{routes, Json, http::{HeaderMap, Response}};

/// Adds one.
fn add(value: i64) -> i64 {
    // The sum fits.
    let sum = value.saturating_add(1); // or stays

    sum
}

fn main() {}
"""


class Samples(unittest.TestCase):
    def check(self, sample, program=PROGRAM, at="examples/add.rt", build='srcs = ["examples/add.rt"]', more=()):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work, "lib")
            for name, text in {at: program, "BUILD.bazel": build, "docs/a.md": f"# Title\n\n```rust\n{sample}\n```\n", **dict(more)}.items():
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_text(text)
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            others = [str(root / name) for name in ("other",) if (root / name).is_dir()]
            for other in others:
                subprocess.run(["git", "init", "-q", other], check=True)
            done = subprocess.run([sys.executable, str(SCRIPT), str(root), *others], capture_output=True, text=True)
        return done.returncode, done.stdout + done.stderr

    def test_a_sample_from_a_program_is_fine(self):
        for sample in (
            PROGRAM,
            "fn add(value: i64) -> i64 {\n    let sum = value.saturating_add(1);\n    // ...\n}",
            # Only the head, indented differently, with another comment.
            "    fn add(value: i64) -> i64",
            "/// Something else.\nfn add(value: i64) -> i64 {",
            "use axum::Json;\nuse axum::http::Response;\n\nfn main() {}",
        ):
            code, said = self.check(sample)
            self.assertEqual(code, 0, said)

    def test_a_sample_that_no_program_has_is_not(self):
        for sample, lacks in (
            ("fn add(value: i64) -> i64 {\n    let sum = value + 1;", "let sum = value + 1;"),
            # The lines are there, but not one after the other.
            ("fn add(value: i64) -> i64 {\n    sum", "sum"),
            ("use axum::Form;\n\nfn main() {}", "use axum::Form"),
        ):
            code, said = self.check(sample)
            self.assertEqual(code, 1, said)
            self.assertIn("docs/a.md:3: no program has this sample.", said)
            self.assertIn(lacks, said)

    def test_one_program_has_the_whole_sample(self):
        more = {"examples/other.rt": "fn other() {}\n"}.items()
        code, said = self.check("fn main() {}\n\nfn other() {}", build="add.rt other.rt", more=more)
        self.assertEqual(code, 1, said)

    def test_a_program_that_nothing_builds_does_not_count(self):
        code, said = self.check("fn main() {}", build="")
        self.assertEqual(code, 1, said)
        self.assertIn("examples/add.rt is in no BUILD.bazel", said)
        # The rules find the files of a library by themselves.
        self.assertEqual(self.check("fn main() {}", at="src/lib.rt", build="")[0], 0)

    def test_a_repo_that_bazel_does_not_build_can_have_programs(self):
        with tempfile.TemporaryDirectory() as root:
            (Path(root) / "tests").mkdir()
            (Path(root) / "tests/app.rt").write_text(PROGRAM)
            (Path(root) / "README.md").write_text("```rust\nfn main() {}\n```\n")
            subprocess.run(["git", "init", "-q", root], check=True)
            self.assertEqual(subprocess.run([sys.executable, str(SCRIPT), root], capture_output=True).returncode, 0)

    def test_programs_of_another_folder_can_count(self):
        more = {"other/src/lib.rt": "pub trait Storage {\n    /// One.\n    fn load(&self);\n}\n"}.items()
        code, said = self.check("pub trait Storage {\n    fn load(&self);\n}", more=more)
        self.assertEqual(code, 0, said)


if __name__ == "__main__":
    unittest.main()
