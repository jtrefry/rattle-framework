#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Look for security problems that were found in the projects we port code from.

    advisories.py           print those that nobody here has answered
    advisories.py issues    open an issue for each of them, unless there is one

When somebody finds a problem in one of those projects, our port may have the
same one. advisories.json says which projects these are, and what we found out
about each problem so far. To answer a new one, look at our code. If it has the
problem too, fix it first, with a test. Then add the number of the advisory to
"answered", with the reason why we do not have it, or no longer.

The advisories come from https://rustsec.org and from GitHub. They were written
by other people, so this shows their text and never runs any of it. It needs git
and gh. .github/workflows/advisories.yml runs it once a day.
"""

import json
import re
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

PATH = Path(__file__).resolve().parent.parent / "advisories.json"
RUSTSEC = "https://github.com/rustsec/advisory-db"
NUMBER = r"(?:RUSTSEC-\d{4}-\d{4}|GHSA(?:-[0-9a-z]{4}){3}|CVE-\d{4}-\d{4,})"


def run(*command):
    done = subprocess.run(command, capture_output=True, text=True)
    if done.returncode:
        sys.exit(f"{' '.join(command[:3])} failed: {done.stderr.strip()}")
    return done.stdout


def from_rustsec(folder, projects):
    """The advisories of these projects, in a clone of RustSec's database."""
    found = []
    for project in projects:
        for path in sorted((folder / "crates" / project).glob("*.md")):
            head, text = re.fullmatch(r"```toml\n(.*?)\n```\s*(.*)", path.read_text(), re.S).groups()
            about = tomllib.loads(head)["advisory"]
            title = re.search(r"^# (.*)", text, re.M)
            found.append({
                "numbers": [about["id"], *about.get("aliases", [])],
                "project": project,
                "title": title[1] if title else about["id"],
                "url": f"https://rustsec.org/advisories/{about['id']}.html",
            })
    return found


def from_github(answer):
    """The same, in an answer of GitHub."""
    found = []
    for one in answer:
        # Many of them link to RustSec, and that is how we know that it is the same problem.
        also = re.findall(NUMBER, " ".join(one["references"] or []))
        found.append({
            "numbers": list(dict.fromkeys([one["ghsa_id"], *([one["cve_id"]] if one["cve_id"] else []), *also])),
            "project": ", ".join(sorted({it["package"]["name"] for it in one["vulnerabilities"]})),
            "title": one["summary"],
            "url": one["html_url"],
        })
    return found


def together(found):
    """One entry for each problem. Two entries are the same one if they share a number."""
    problems = []
    for one in found:
        same = [it for it in problems if set(it["numbers"]) & set(one["numbers"])]
        first = same[0] if same else {**one, "numbers": []}
        for it in [*same, one]:
            first["numbers"] = list(dict.fromkeys([*first["numbers"], *it["numbers"]]))
        problems = [it for it in problems if it not in same] + [first]
    return problems


def open_ones(sources, answered):
    """The problems that nobody has answered, from every source."""
    problems = together([one for found in sources.values() for one in found])
    known = {number for one in problems if set(one["numbers"]) & set(answered) for number in one["numbers"]}
    for name, found in sources.items():
        # If a source moves or changes its format, silence must not look like good news.
        if not any(set(one["numbers"]) & known for one in found):
            sys.exit(f"{name} has none of the advisories that we know, so something is wrong with how this reads it")
    return [one for one in problems if not set(one["numbers"]) & known]


def issue(problem, ported):
    """The title and the text of an issue. What others wrote is shown as code, so that it can't notify anybody."""
    names = problem["project"].split(", ")
    ours = [library for library, projects in ported.items() if set(projects) & set(names)]
    title = problem["title"].replace("`", "'").replace("\n", " ")[:200]
    return f"Check {problem['numbers'][0]}, a security problem in {names[0]}", f"""Somebody found a security problem in a project that we port code from. Our code may have it too.

| | |
|---|---|
| What was found | `{title}` |
| In | {problem['project']} |
| Our library | {', '.join(f'[{one}](https://github.com/jtrefry/{one})' for one in ours)} |
| Details | {problem['url']} |
| Numbers | {', '.join(problem['numbers'])} |

What to do:

1. Read the details, and look for the same mistake in our code.
2. If we have it, fix it first, with a test that fails without the fix. Talk about it in private until the fix is out: use "Report a vulnerability" on the library's Security page.
3. Add the number to `answered` in `advisories.json`, with the reason why we do not have the problem, or no longer. Then close this issue.
"""


def main(wanted):
    if wanted not in ([], ["issues"]):
        sys.exit(__doc__)
    known = json.loads(PATH.read_text())
    projects = sorted({one for group in known["ported"].values() for one in group})
    with tempfile.TemporaryDirectory() as folder:
        run("git", "clone", "--quiet", "--depth", "1", RUSTSEC, folder)
        rustsec = from_rustsec(Path(folder), projects)
    answer = run("gh", "api", "--paginate", "--slurp", f"/advisories?ecosystem=rust&per_page=100&affects={','.join(projects)}")
    github = from_github([one for page in json.loads(answer) for one in page])
    problems = open_ones({"RustSec": rustsec, "GitHub": github}, known["answered"])
    print(f"{len(together(rustsec + github))} security problems in {len(projects)} projects, {len(problems)} without an answer")
    if wanted:
        said = " ".join(one["title"] for one in json.loads(run("gh", "issue", "list", "--state", "all", "--limit", "1000", "--json", "title")))
    for problem in problems:
        print(f"{problem['numbers'][0]}  {problem['project']}: {problem['title']}\n    {problem['url']}")
        if wanted and not any(number in said for number in problem["numbers"]):
            title, text = issue(problem, known["ported"])
            print("    " + run("gh", "issue", "create", "--title", title, "--body", text).strip())


if __name__ == "__main__":
    main(sys.argv[1:])
