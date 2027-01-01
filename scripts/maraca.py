#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Publish the libraries to https://maraca.dev, one at a time.

    maraca.py publish

It starts the workflow "Publish to maraca" of every library that has a new
version on its main, each one after the libraries that it needs. A version that
maraca.dev lists already is skipped, so you can start this again at any time.

Before the first library, it looks at all of them. It stops if a version is not
released on GitHub, if the main of a library has other commits than its release,
or if maraca.dev has a version that is as high or as new. So what maraca.dev
gets is what was released.

maraca.dev often needs too long to answer. A library that fails is tried again,
up to three times in all. .github/workflows/maraca-publish.yml runs this, with a
token that may start the workflows of the libraries.
"""

import http.client
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime

from app import module_of, repos
from release import declared, in_order

API = "https://api.github.com/repos/jtrefry"
TRIES = 3
# GitHub stops the job after six hours, and one library takes up to 17 minutes.
LAST_START = 330 * 60


def send(method, url, body, headers):
    """One request: the status, and the text of the answer."""
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=60) as answer:
            return answer.status, answer.read().decode()
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode(errors="replace")


def ask(method, url, body=None, headers=None):
    """The text of an answer, or None for a 404. Only a GET is sent again, because a POST may have worked."""
    tries = 6 if method == "GET" else 1
    for again in reversed(range(tries)):
        try:
            # maraca.dev refuses the name that Python gives itself.
            status, text = send(method, url, body, {"User-Agent": "publish-check", **(headers or {})})
        except (OSError, http.client.HTTPException) as error:
            status, text = str(error) or type(error).__name__, ""
        if status == 404:
            return None
        if status in (200, 202, 204):
            return text
        if not again or (isinstance(status, int) and status < 500 and status != 429):
            sys.exit(f"{method} {url} failed: {status}")
        time.sleep(10)


def github(method, path, body=None):
    headers = {"Authorization": f"Bearer {os.environ['LIBRARY_ACTIONS_TOKEN']}", "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    text = ask(method, f"{API}/{path}", body, headers)
    return json.loads(text) if text else None


def commit_of(name, ref):
    found = github("GET", f"{name}/commits/{ref}")
    return found["sha"] if found else sys.exit(f"{name} has no {ref}")


def release_of(name, version):
    """The GitHub release of this version, or None."""
    for tag in (f"v{version}", version):
        found = github("GET", f"{name}/releases/tags/{tag}")
        if found and not found.get("draft"):
            return found
    return None


def seeds(name):
    """What maraca.dev calls the library. The repo of axum has two."""
    return [module_of(name)] + (["rattle_framework_axum_core"] if name == "rattle-framework-axum" else [])


def listed(seed):
    """The version that maraca.dev lists, and when it was published. Both are empty for a new library."""
    text = ask("GET", f"https://maraca.dev/api/v1/seeds/{seed}")
    found = json.loads(text) if text else {}
    version = found.get("latest_version") or ""
    dates = [one.get("published_at") for one in found.get("versions") or [] if one.get("version") == version]
    return version, (dates and dates[0]) or found.get("updated_at") or ""


def numbers(version):
    return [int(one) for one in version.split(".")]


def date(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def problems(name, commit, version, live):
    """Why this version must not go to maraca.dev."""
    release = release_of(name, version)
    if not release:
        return [f"{name} {version} is not released on GitHub"]
    wrong = []
    tag = release["tag_name"]
    tagged = commit_of(name, f"tags/{tag}")
    if tagged != commit:
        wrong.append(f"{name} {tag} is commit {tagged[:7]}, but its main is {commit[:7]}. Release main with a new version first")
    for seed, (has, since) in live.items():
        if not has or has == version:
            continue
        if numbers(version) <= numbers(has):
            wrong.append(f"{name} {version} is not higher than {seed} {has} on maraca.dev")
        if not since or date(release["published_at"]) <= date(since):
            wrong.append(f"{name} {tag} was not released after {seed} {has} was published on maraca.dev")
    return wrong


def plan():
    """The libraries to publish, with the commit and the version of each."""
    wanted, wrong = [], []
    for name in in_order(list(repos())):
        commit = commit_of(name, "heads/main")
        version = declared(ask("GET", f"https://raw.githubusercontent.com/jtrefry/{name}/{commit}/MODULE.bazel") or "")[0]
        if not version:
            sys.exit(f"{name}: MODULE.bazel has no version such as 1.2.3")
        live = {seed: listed(seed) for seed in seeds(name)}
        for seed, (has, _since) in live.items():
            print(f"{seed}: main has {version}, maraca.dev has {has or 'nothing'}")
        if any(has != version for has, _since in live.values()):
            wanted.append((name, commit, version))
            wrong += problems(name, commit, version, live)
    if wrong:
        sys.exit("\n".join(wrong) + "\nNothing was published.")
    return wanted


def runs(name):
    return github("GET", f"{name}/actions/workflows/maraca-publish.yml/runs?event=workflow_dispatch&per_page=20")["workflow_runs"]


def start(name, commit):
    """Start the library's workflow on main, and find the run. It has to publish this commit."""
    if commit_of(name, "heads/main") != commit:
        sys.exit(f"The main of {name} has changed since its release was checked. It was not published.")
    before = {run["id"] for run in runs(name)}
    github("POST", f"{name}/actions/workflows/maraca-publish.yml/dispatches", {"ref": "main"})
    for _ in range(30):
        time.sleep(2)
        new = [run for run in runs(name) if run["id"] not in before]
        if new:
            break
    else:
        sys.exit(f"{name}: GitHub does not show the run that was started")
    if new[0]["head_sha"] != commit:
        github("POST", f"{name}/actions/runs/{new[0]['id']}/cancel")
        sys.exit(f"The main of {name} changed just now, so its run was cancelled: {new[0]['html_url']}")
    return new[0]


def wait(name, run):
    while run["status"] != "completed":
        time.sleep(20)
        run = github("GET", f"{name}/actions/runs/{run['id']}")
    return run["conclusion"]


def is_listed(name, version):
    """Whether maraca.dev has this version now. Its answers can be some seconds old."""
    for _ in range(5):
        if all(listed(seed)[0] == version for seed in seeds(name)):
            return True
        time.sleep(10)
    return False


def publish_one(name, commit, version, began):
    for attempt in range(1, TRIES + 1):
        if time.monotonic() - began > LAST_START:
            sys.exit(f"There is not enough time left for {name}. Start this workflow again, and it goes on from there.")
        # An earlier start of this workflow may have stopped while the library's own run went on.
        run = next((run for run in runs(name) if run["status"] != "completed"), None)
        if run and run["head_sha"] != commit:
            sys.exit(f"{name} is being published from another commit: {run['html_url']}")
        run = run or start(name, commit)
        print(f"{name} {version}, try {attempt} of {TRIES}: {run['html_url']}")
        conclusion = wait(name, run)
        if is_listed(name, version):
            print(f"{name} {version} is on maraca.dev")
            return
        print(f"{name} {version} is not on maraca.dev. The run ended with: {conclusion}")
        if conclusion == "cancelled":
            break
    sys.exit(f"{name} {version} was not published: {run['html_url']}")


def publish():
    began = time.monotonic()
    for name, commit, version in plan():
        publish_one(name, commit, version, began)
    print("maraca.dev has the version on main of every library")


if __name__ == "__main__":
    if sys.argv[1:] != ["publish"]:
        sys.exit(__doc__)
    if not os.environ.get("LIBRARY_ACTIONS_TOKEN"):
        sys.exit("LIBRARY_ACTIONS_TOKEN is missing")
    publish()
