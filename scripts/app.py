#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Make an app, and give it the libraries that it needs.

    app.py new FOLDER --web          an app with pages
    app.py new FOLDER --api          a JSON API
    app.py new FOLDER --web --api    both in one server

Then, in the app's folder:

    app.py add session store-files   add libraries, with all that they need
    app.py remove session            take one out, with what only it needed
    app.py update                    move to the newest set that was tested together
    app.py setup                     after a clone: fetch the libraries and the compiler
    app.py check                     say what is missing or does not fit, and what fixes it

The libraries are git submodules in the app's `libs` folder, so the app's own
history says which commit of each it was built with. versions.json has the set
that was tested together, and graph.json what each library needs.
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
GITHUB = "https://github.com/"
FRAMEWORK = "rattle-framework"
GUIDE = f"{GITHUB}jtrefry/{FRAMEWORK}/blob/main/docs/start.md#what-does-my-computer-need"
# The repos with a second library, in the folder core/.
CORES = {"rattle-framework-axum": "axum_core", "rattle-framework-tls": "tls_core"}
SCRIPT = f"python3 libs/{FRAMEWORK}/scripts/app.py"
COMPILER = "libs/rattle/rattle/build/rattle"
MARK = f"# Everything below is written by {SCRIPT}. Do not edit it."
START = {
    ("web",): ["rattle-framework-web", "rattle-framework-axum"],
    ("api",): ["rattle-framework-api", "rattle-framework-axum", "rattle-framework-json"],
    ("web", "api"): ["rattle-framework-web", "rattle-framework-api", "rattle-framework-axum", "rattle-framework-json", "rattle-framework-store", "rattle-framework-store-files"],
}


def git(*args, folder=".", may_fail=False):
    done = subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True)
    if done.returncode and not may_fail:
        sys.exit(f"git {' '.join(args)} failed in {folder}:\n{done.stderr.strip()}")
    return done.stdout.strip() if not done.returncode else None


def versions():
    return json.loads((HERE / "versions.json").read_text())


def repos():
    """What each repo needs. axum-core lives in the repo of rattle-framework-axum."""
    groups = json.loads((HERE / "graph.json").read_text())
    needs = {}
    for group in groups.values():
        for name, others in group.items():
            repo = "rattle-framework-axum" if name == "axum-core" else name
            needs.setdefault(repo, set()).update("rattle-framework-axum" if other == "axum-core" else other for other in others)
    return {repo: others - {repo} for repo, others in needs.items()}


def with_needs(names):
    """The libraries in `names` and everything below them, in order."""
    graph, found, left = repos(), set(), list(names)
    while left:
        name = left.pop()
        if name not in found:
            found.add(name)
            left += graph[name]
    return sorted(found)


def long_name(name):
    """`session` or `rattle-session` as `rattle-framework-session`."""
    if name in ("rattle-tiny-api", "tiny-api"):
        return "rattle-framework-api"
    return "rattle-framework-" + name.removeprefix("rattle-").removeprefix("framework-")


def full_name(name):
    """The library that somebody means, if it can be used today."""
    name = long_name(name)
    if name not in repos():
        sys.exit(f"There is no {name}. libs/{FRAMEWORK}/docs/features.md lists what there is.")
    if name not in versions()["libraries"]:
        sys.exit(f"{name} is planned, and has no code yet. See libs/{FRAMEWORK}/docs/features.md.")
    return name


def module_of(name):
    """Bazel's name for a library or an app."""
    return name.replace("-", "_")


def label(name):
    return f"@{module_of(name)}//:{module_of(name).removeprefix('rattle_framework_')}"


def libraries_file(names):
    lines = "".join(f'    "{label(name)}",\n' for name in sorted(names))
    return f"# The libraries that this app uses itself. Change them with {SCRIPT} add or remove.\n\nLIBRARIES = [\n{lines}]\n"


def chosen(app):
    """The libraries that libraries.bzl names."""
    path = app / "libraries.bzl"
    if not path.is_file():
        sys.exit("There is no libraries.bzl here. Run this in the folder of an app that app.py made.")
    # An older app has names such as `@rattle_json` here. `setup` writes the new ones.
    found = re.findall(r'"@(rattle_\w+)//:', path.read_text())
    return sorted(long_name(module.replace("_", "-")) for module in found)


def module_file(text, names):
    """MODULE.bazel with an entry for every library. What is above the mark stays."""
    own = text.split(MARK)[0].rstrip("\n")
    entries = "".join(
        f'\nbazel_dep(name = "{module}")\nlocal_path_override(\n    module_name = "{module}",\n    path = "libs/{path}",\n)\n'
        for module, path in [("rattle", "rattle/rattle")] + [(module_of(name), name) for name in with_needs(names)])
    return f"{own}\n\n{MARK}\n{entries}"


def sources(names):
    """Each submodule that an app with these libraries has: its URL and commit."""
    known = versions()
    found = {"rattle": (known["rattle"]["repo"], known["rattle"]["commit"])}
    for name in with_needs(names):
        found[name] = (f"jtrefry/{name}", known["libraries"][name])
    return {name: (GITHUB + repo, commit) for name, (repo, commit) in found.items()}


def changed(folder):
    return bool(git("status", "--porcelain", folder=folder))


def place(app, name, url, commit):
    """Have the submodule `name` at `commit`."""
    folder = app / "libs" / name
    if not (folder / ".git").exists():
        known = git("config", "-f", ".gitmodules", f"submodule.{name}.url", folder=app, may_fail=True) if (app / ".gitmodules").exists() else None
        print(f"fetching {name}")
        if known:
            git("submodule", "update", "--init", "--depth", "1", "--", f"libs/{name}", folder=app)
        else:
            git("submodule", "add", "--quiet", "--depth", "1", "--name", name, url, f"libs/{name}", folder=app)
    if git("rev-parse", "HEAD", folder=folder) != commit:
        if changed(folder):
            sys.exit(f"libs/{name} was edited here. Make the change in {url}, or undo it with: git -C libs/{name} checkout .")
        if git("cat-file", "-e", f"{commit}^{{commit}}", folder=folder, may_fail=True) is None:
            git("fetch", "--quiet", "--depth", "1", "origin", commit, folder=folder)
        git("checkout", "--quiet", "--detach", commit, folder=folder)
        print(f"moved {name} to {commit[:7]}")
    git("add", f"libs/{name}", folder=app)


def take_out(app, name):
    if changed(app / "libs" / name):
        sys.exit(f"libs/{name} was edited here, so it stays. Undo that with: git -C libs/{name} checkout .")
    git("rm", "--quiet", "-f", f"libs/{name}", folder=app)
    shutil.rmtree(app / ".git/modules" / name, ignore_errors=True)
    git("config", "--remove-section", f"submodule.{name}", folder=app, may_fail=True)
    print(f"removed {name}")


def has_compiler(app):
    path = app / COMPILER
    return path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == versions()["rattle"]["sha256"]


def fetch_compiler(app):
    """A prebuilt compiler, so that nobody has to build it from its proofs."""
    if has_compiler(app):
        return
    print("fetching the compiler")
    wanted = versions()["rattle"]
    with urllib.request.urlopen(wanted["compiler"], timeout=60) as answer:
        data = answer.read()
    if hashlib.sha256(data).hexdigest() != wanted["sha256"]:
        sys.exit("The compiler that came is not the one that was tested. Nothing was kept.")
    path = app / COMPILER
    path.parent.mkdir(parents=True, exist_ok=True)
    new = path.with_name("rattle.new")
    new.write_bytes(data)
    new.chmod(0o755)
    new.replace(path)


def setup(app, names):
    """Make the app's submodules, MODULE.bazel and compiler fit `names`."""
    wanted = sources(names)
    for name, (url, commit) in wanted.items():
        place(app, name, url, commit)
    for folder in sorted((app / "libs").iterdir()):
        if folder.name not in wanted and folder.name != FRAMEWORK:
            take_out(app, folder.name)
    (app / "libraries.bzl").write_text(libraries_file(names))
    path = app / "MODULE.bazel"
    path.write_text(module_file(path.read_text(), names))
    git("add", "libraries.bzl", "MODULE.bazel", folder=app)
    fetch_compiler(app)


def new(folder, kinds):
    app = Path(folder).resolve()
    name = app.name
    if not re.fullmatch(r"[a-z][a-z0-9-]{0,39}", name):
        sys.exit("An app's name has lowercase letters, digits and -, and starts with a letter.")
    if app.exists() and (not app.is_dir() or any(app.iterdir())):
        sys.exit(f"{app} is there already, and is not an empty folder.")
    commit = git("rev-parse", "HEAD", folder=HERE)
    template = "both" if len(kinds) == 2 else kinds[0]
    for part in ("common", template):
        shutil.copytree(HERE / "templates" / part, app, dirs_exist_ok=True)
    guides = {"web": "`libs/rattle-framework-web/llms.txt`", "api": "`libs/rattle-framework-api/llms.txt`"}
    fill = {"APP_NAME": name, "APP_TARGET": module_of(name), "APP_GUIDES": " and ".join(guides[kind] for kind in kinds), "APP_SCRIPT": SCRIPT}
    for path in app.rglob("*"):
        if path.is_file():
            text = path.read_text()
            for word, value in fill.items():
                text = text.replace(word, value)
            path.write_text(text)
    (app / "MODULE.bazel").write_text(f'module(name = "{module_of(name)}")\n')
    git("init", "--quiet", "--initial-branch", "main", folder=app)
    place(app, FRAMEWORK, GITHUB + "jtrefry/" + FRAMEWORK, commit)
    setup(app, START[tuple(kinds)])
    git("add", "--all", folder=app)
    print(f"\n{name} is ready. Next:\n\n    cd {folder}\n    bazel test //...\n\nREADME.md there says how to run it. Nothing is committed yet.")
    missing = missing_here()
    if missing:
        print("\nBefore you build it:\n\n" + "\n".join(missing))


def update(app):
    """Move to the newest rattle-framework, and then to the set that it names."""
    folder = app / "libs" / FRAMEWORK
    if changed(folder):
        sys.exit(f"libs/{FRAMEWORK} was edited here. Undo that with: git -C libs/{FRAMEWORK} checkout .")
    git("fetch", "--quiet", "--depth", "1", "origin", "main", folder=folder)
    git("checkout", "--quiet", "--detach", "FETCH_HEAD", folder=folder)
    git("add", f"libs/{FRAMEWORK}", folder=app)
    # The newest script knows its own set best.
    os.chdir(app)
    os.execv(sys.executable, [sys.executable, str(folder / "scripts/app.py"), "setup"])


def missing_here():
    """What this computer needs before it can build an app."""
    found = []
    if shutil.which("bazel") is None:
        found.append(f"There is no bazel. Install Bazelisk under that name: {GUIDE}")
    # Bazel asks for one before it builds anything, and its own message is easy to miss.
    if shutil.which(os.environ.get("CC") or "gcc") is None:
        found.append("There is no C compiler, and Bazel stops without one. On Ubuntu or Debian, run: sudo apt-get install -y build-essential")
    if sys.platform != "linux" or os.uname().machine != "x86_64":
        found.append("Rattle builds on x86-64 Linux, and this is not one")
    return found


def problems(app):
    """What is wrong with the app, each with what fixes it."""
    found = []
    fix = f"Run: {SCRIPT} setup"
    names = chosen(app)
    unknown = [name for name in names if name not in versions()["libraries"]]
    if unknown:
        return [f"libraries.bzl names {', '.join(unknown)}, which cannot be used. See libs/{FRAMEWORK}/docs/features.md"]
    for name, (url, commit) in sources(names).items():
        folder = app / "libs" / name
        if not (folder / ".git").exists():
            found.append(f"libs/{name} is missing. {fix}")
        elif changed(folder):
            found.append(f"libs/{name} was edited here. Make the change in {url}, or undo it with: git -C libs/{name} checkout .")
        elif git("rev-parse", "HEAD", folder=folder) != commit:
            found.append(f"libs/{name} is not at the commit that was tested with the rest. {fix}")
    text = (app / "MODULE.bazel").read_text()
    if text != module_file(text, names):
        found.append(f"MODULE.bazel does not fit libraries.bzl. {fix}")
    if not has_compiler(app):
        found.append(f"The compiler is missing, or is not the one that was tested. {fix}")
    main = app / "src/main.rt"
    if main.is_file() and "#![never_panics]" not in main.read_text():
        found.append("src/main.rt has lost #![never_panics], so nothing is proved any more. Put it back below #![dialect(Rust)]")
    build = (app / "BUILD.bazel").read_text()
    for kind, rule in re.findall(r"^(rattle_binary|rattle_library)\((.*?)^\)", build, re.M | re.S):
        if re.search(r"proved *= *False", rule):
            found.append(f"BUILD.bazel has a {kind} with proved = False. Only a rattle_test may have that")
    return found + missing_here()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("new")
    make.add_argument("folder")
    make.add_argument("--web", action="store_true")
    make.add_argument("--api", action="store_true")
    for name in ("add", "remove"):
        commands.add_parser(name).add_argument("library", nargs="+")
    for name in ("update", "setup", "check"):
        commands.add_parser(name)
    asked = parser.parse_args()
    if asked.command == "new":
        kinds = [kind for kind in ("web", "api") if getattr(asked, kind)]
        if not kinds:
            sys.exit("Say what it is: --web for pages, --api for a JSON API, or both.")
        return new(asked.folder, kinds)
    app = Path.cwd()
    names = chosen(app)
    if asked.command == "add":
        more = [full_name(name) for name in asked.library]
        setup(app, sorted({*names, *more}))
        print("In BUILD.bazel, LIBRARIES has them already. Read: " + ", ".join(f"libs/{name}/README.md" for name in more))
        others = sorted(set(with_needs(more)) - set(chosen(app)))
        if others:
            print(f"These came along. Before your own code uses one, add it too: {', '.join(name.removeprefix('rattle-framework-') for name in others)}")
    elif asked.command == "remove":
        gone = {long_name(name) for name in asked.library}
        if gone - set(names):
            sys.exit(f"libraries.bzl does not name {', '.join(sorted(gone - set(names)))}.")
        setup(app, sorted(set(names) - gone))
    elif asked.command == "update":
        update(app)
    elif asked.command == "setup":
        setup(app, names)
        print("The libraries and the compiler are here. Build with: bazel test //...")
    else:
        found = problems(app)
        if found:
            sys.exit("\n".join(found))
        print("Everything that this app needs is here, and fits together.")


if __name__ == "__main__":
    main()
