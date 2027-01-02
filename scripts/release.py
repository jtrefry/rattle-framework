#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Release the libraries, for registries such as https://rattle.onle.gs.

    release.py ready                       stop unless every library is ready to pack
    release.py pack FOLDER [LIBRARY...]    make the archives from every library's main
    release.py publish FOLDER              release what is in FOLDER, on GitHub

`pack` changes nothing on GitHub. Beside the archives it makes `registry`, which
is a Bazel registry of them, and `try`, a project that gets every library from
there by its name. Test them before you publish:

    cd FOLDER/try && bazel test //...

That project expects Rattle and its compiler in FOLDER/rattle. `publish` makes
every archive again from the library's main, and stops if one is no longer the
same. So what is released is what was tested, and what main has.
"""

import base64
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import versions
from app import GITHUB, label, module_of, repos, with_needs

HERE = Path(__file__).resolve().parent.parent
GUIDE = f"{GITHUB}jtrefry/rattle-framework/blob/main/docs"


def run(*command, folder=None):
    done = subprocess.run(command, cwd=folder, capture_output=True, text=True)
    if done.returncode:
        sys.exit(f"{' '.join(command[:4])} failed:\n{done.stderr.strip()}")
    return done.stdout.strip()


def in_order(names):
    """The libraries, each one after those that it needs."""
    graph, done = repos(), []
    while len(done) < len(names):
        done += sorted(name for name in names if name not in done and graph[name] & set(names) <= set(done))
    return done


def declared(text):
    """The version in a MODULE.bazel, and the version of each library that it asks for."""
    own = re.search(r'^module\(name = "\w+", version = "(\d+\.\d+\.\d+)"\)', text, re.M)
    asked = re.findall(r'^bazel_dep\(name = "(rattle_framework_\w+)"(?:, version = "([^"]*)")?([^)]*)\)', text, re.M)
    return own and own[1], {name.replace("_", "-"): version for name, version, more in asked if "dev_dependency" not in more}


def fits(asked, has):
    """Whether a library that asks for one version works with another: 0.3.0 with 0.3.1, but not with 0.4.0."""
    numbers = lambda version: [int(one) for one in (version or "0.0.0").split(".")]
    return numbers(asked)[:2] == numbers(has)[:2] and numbers(asked) <= numbers(has)


def misfits(found):
    """What stops these libraries from being released together."""
    wrong = []
    for name, (own, asked) in found.items():
        if own is None:
            wrong.append(f"{name}: MODULE.bazel has no version such as 1.2.3")
        for other, version in asked.items():
            if other not in found:
                wrong.append(f"{name} needs {other}, which is not in this release")
            elif not fits(version, found[other][0]):
                wrong.append(f"{name} asks for {other} {version or 'without a version'}, and this release has {found[other][0]}")
    return wrong


def archive(name, commit, version, clone, folder):
    """The file that a release has. git makes the same bytes from a commit every time."""
    stem = f"{module_of(name)}-{version}"
    path = folder / f"{stem}.tar.gz"
    run("git", "-C", str(clone), "archive", f"--prefix={stem}/", "-o", str(path.resolve()), commit)
    return path


def tagged(clone, version):
    """The commit that was released as this version, or None."""
    tag = f"v{version}"
    return run("git", "-C", str(clone), "rev-parse", f"{tag}^{{commit}}") if version and run("git", "-C", str(clone), "tag", "--list", tag) else None


def clone(name, scratch):
    folder = Path(scratch) / name
    run("git", "clone", "-q", "--bare", "--single-branch", "--branch", "main", f"{GITHUB}jtrefry/{name}", str(folder))
    return folder


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def as_json(value):
    return json.dumps(value, indent=2) + "\n"


def targets(name):
    """What a library gives an app. The repo of axum has two libraries."""
    return [label(name)] + (["@rattle_framework_axum//core:axum_core"] if name == "rattle-framework-axum" else [])


def older(found, clones):
    """The older versions that a library still asks for, and the MODULE.bazel of each.

    email 0.4.1 asks for html 0.4.1. Bazel takes html 0.4.2 if that is there, but
    it also reads the MODULE.bazel of 0.4.1, so a registry needs both."""
    have, left = {}, [asked for _own, asked in found.values()]
    while left:
        for name, version in left.pop().items():
            if name not in found or version == found[name][0] or version in have.get(name, {}):
                continue
            commit = tagged(clones[name], version)
            if not commit:
                sys.exit(f"A library asks for {name} {version}, which was never released")
            text = run("git", "-C", str(clones[name]), "show", f"{commit}:MODULE.bazel") + "\n"
            have.setdefault(name, {})[version] = text
            left.append(declared(text)[1])
    return have


def write_registry(folder, name, version, module, path, before):
    """The entry that a registry has for this archive, but with the file on this disk. `before` has its older versions."""
    entry = folder / "registry/modules" / module_of(name)
    digest = base64.b64encode(hashlib.sha256(path.read_bytes()).digest()).decode()
    write(entry / "metadata.json", as_json({"homepage": f"{GITHUB}jtrefry/{name}", "versions": [*before, version], "yanked_versions": {}}))
    for old, text in before.items():
        write(entry / old / "MODULE.bazel", text)
    write(entry / version / "MODULE.bazel", module)
    write(entry / version / "source.json", as_json({"url": path.resolve().as_uri(), "integrity": f"sha256-{digest}", "strip_prefix": f"{module_of(name)}-{version}"}))


def write_try(folder, released):
    """An empty project that asks for every library by name, like somebody else's app."""
    asks = "".join(f'bazel_dep(name = "{module_of(name)}", version = "{one["version"]}")\n' for name, one in released.items())
    write(folder / "try/MODULE.bazel", 'module(name = "try")\n\nbazel_dep(name = "rattle")\nlocal_path_override(module_name = "rattle", path = "../rattle/rattle")\n\n' + asks)
    write(folder / "try/.bazelrc", f"common --registry={(folder / 'registry').resolve().as_uri()}\ncommon --registry=https://bcr.bazel.build\n")
    write(folder / "try/.bazelversion", (HERE / "templates/common/.bazelversion").read_text())
    names = [target for name in released for target in targets(name)]
    deps = "".join(f'        "{target}",\n' for target in ["@rattle//library/std", *names])
    tests = "".join(f'        "{target}_test",\n' for target in names)
    write(folder / "try/BUILD.bazel", f"""load("@rattle//bazel:rules.bzl", "rattle_binary")

rattle_binary(
    name = "try",
    root = "main.rt",
    srcs = ["main.rt"],
    deps = [
{deps}    ],
)

test_suite(
    name = "tests",
    tests = [
{tests}    ],
)
""")
    uses = "".join(f"use {target.split(':')[1]} as _;\n" for target in names)
    write(folder / "try/main.rt", f"#![dialect(Rust)]\n#![never_panics]\n\n{uses}\nfn main() {{}}\n")


def ready_problems(mains, found):
    """What stops a pack of every library: versions that do not go together, missing notes, or pins that moved."""
    wrong = []
    versions = sorted({own for own, _asked in found.values() if own})
    if any(own is None for own, _asked in found.values()):
        wrong.append("every library MODULE.bazel needs a version such as 1.2.3")
    # A small repair gives one library a version of its own, such as 0.4.1 beside 0.4.0.
    if len({version.rpartition(".")[0] for version in versions}) > 1:
        listed = ", ".join(f"{name} {found[name][0]}" for name in sorted(found))
        wrong.append(f"every library main needs the same first two numbers in its version: {listed}")
    wrong += [f"docs/releases has no page for {version}. Every release links to it." for version in versions if not (HERE / f"docs/releases/{version}.md").is_file()]
    pins = json.loads((HERE / "versions.json").read_text()).get("libraries") or {}
    for name in sorted(mains):
        pin = pins.get(name)
        if pin != mains[name]:
            have = pin[:7] if pin else "nothing"
            wrong.append(f"{name} main is {mains[name][:7]}, and versions.json has {have}")
    return wrong


def ready():
    """Stop unless every library main is ready for Pack a release."""
    names = in_order(list(repos()))
    with tempfile.TemporaryDirectory() as scratch, ThreadPoolExecutor(8) as pool:
        clones = dict(zip(names, pool.map(lambda name: clone(name, scratch), names)))
        mains = {name: run("git", "-C", str(clones[name]), "rev-parse", "main") for name in names}
        found = {name: declared(run("git", "-C", str(clones[name]), "show", "main:MODULE.bazel")) for name in names}
        wrong = ready_problems(mains, found)
        if wrong:
            sys.exit("\n".join(wrong))
        all_versions = " or ".join(sorted({own for own, _asked in found.values()}))
        print(f"every library main is {all_versions}, docs/releases has the pages, and versions.json matches those commits")


def pack(folder, names):
    if folder.exists() and any(one.name != "rattle" for one in folder.iterdir()):
        sys.exit(f"{folder} has files already. Name a new folder.")
    folder.mkdir(parents=True, exist_ok=True)
    names = in_order(with_needs(names) if names else list(repos()))
    with tempfile.TemporaryDirectory() as scratch, ThreadPoolExecutor(8) as pool:
        clones = dict(zip(names, pool.map(lambda name: clone(name, scratch), names)))
        mains = {name: run("git", "-C", str(clones[name]), "rev-parse", "main") for name in names}
        # A library that has this version on GitHub already goes along as it was released.
        old = {name: tagged(clones[name], declared(run("git", "-C", str(clones[name]), "show", "main:MODULE.bazel"))[0]) for name in names}
        commits = {name: old[name] or mains[name] for name in names}
        modules = {name: run("git", "-C", str(clones[name]), "show", f"{commits[name]}:MODULE.bazel") + "\n" for name in names}
        fresh = [name for name in names if not old[name]]
        checked = dict(zip(fresh, pool.map(lambda name: versions.problem(versions.checks(name, commits[name])), fresh)))
        found = {name: declared(modules[name]) for name in names}
        main_found = {name: declared(run("git", "-C", str(clones[name]), "show", "main:MODULE.bazel")) for name in names}
        wrong = misfits(found) + [f"{name} {commits[name][:7]} {why}" for name, why in checked.items() if why]
        if set(names) == set(repos()):
            wrong += ready_problems(mains, main_found)
        if not fresh:
            wrong.append("Every one of these is released already. To release a change, give the library a new version first.")
        if wrong:
            sys.exit("\n".join(wrong))
        for name in names:
            if old[name] and old[name] != mains[name]:
                print(f"note: {name} {found[name][0]} is released already, and its main has newer commits that are not in it")
        before = older(found, clones)
        released = {}
        for name in names:
            version = found[name][0]
            path = archive(name, commits[name], version, clones[name], folder)
            released[name] = {"version": version, "commit": commits[name], "file": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
            write_registry(folder, name, version, modules[name], path, before.get(name, {}))
    write_try(folder, released)
    write(folder / "release.json", as_json(released))
    for name, one in released.items():
        print(f"{one['sha256']}  {one['file']}")
    print(f"\n{len(released)} libraries are packed, {len(fresh)} of them new, and nothing is released. Put Rattle in {folder / 'rattle'}, and test them:\n\n    cd {folder / 'try'} && bazel test //...")


def notes(name, one, about, released):
    """What the page of a release says."""
    module, version = module_of(name), one["version"]
    needs = "".join(f"- `{other}` {released[other]['version']}\n" for other in with_needs([name]) if other != name)
    return f"""{about}

Start with the [README]({GITHUB}jtrefry/{name}/blob/v{version}/README.md). [What is new in {version}]({GUIDE}/releases/{version}.md) covers all the libraries.

In `BUILD.bazel`, the library is `{label(name)}`.

{'It needs these libraries, in versions that were tested together:' if needs else 'It needs no other library.'}

{needs}
Tested with Rattle `{rattle_commit()[:7]}`, on x86-64 Linux. Rattle is a research preview, and Anthropic says not to use it in production.

`{one["file"]}` is the source of commit {one["commit"]}, and its SHA-256 is `{one["sha256"]}`. GitHub adds the two "Source code" files by itself, and they can change. Use `{module}-{version}.tar.gz` in a registry.
"""


def rattle_commit():
    return json.loads((HERE / "versions.json").read_text())["rattle"]["commit"]


def publish(folder):
    released = json.loads((folder / "release.json").read_text())
    if not all((HERE / f"docs/releases/{one['version']}.md").is_file() for one in released.values()):
        sys.exit("docs/releases has no page for this version. Every release links to it.")
    with tempfile.TemporaryDirectory() as scratch, ThreadPoolExecutor(8) as pool:
        clones = dict(zip(released, pool.map(lambda name: clone(name, scratch), released)))
        done = {name: tagged(clones[name], one["version"]) for name, one in released.items()}
        # Look at all of them before the first one is released.
        for name, one in released.items():
            if (done[name] or run("git", "-C", str(clones[name]), "rev-parse", "main")) != one["commit"]:
                sys.exit(f"{name} has changed since it was packed. Pack and test again. Nothing was released.")
            again = archive(name, one["commit"], one["version"], clones[name], Path(scratch))
            if again.read_bytes() != (folder / one["file"]).read_bytes():
                sys.exit(f"{one['file']} is not what commit {one['commit'][:7]} of {name} makes. Nothing was released.")
        for name, one in released.items():
            tag, repo = f"v{one['version']}", f"jtrefry/{name}"
            if done[name]:
                print(f"{name} {tag} is there already")
                continue
            about = run("gh", "repo", "view", repo, "--json", "description", "--jq", ".description")
            print(run("gh", "release", "create", tag, str(folder / one["file"]), "--repo", repo, "--target", one["commit"],
                      "--title", f"{name} {one['version']}", "--notes", notes(name, one, about, released)))


if __name__ == "__main__":
    command, *rest = sys.argv[1:] or [""]
    if command == "ready" and not rest:
        ready()
    elif command == "pack" and rest:
        known = repos()
        for name in rest[1:]:
            if name not in known:
                sys.exit(f"There is no {name}. graph.json has the names.")
        pack(Path(rest[0]), rest[1:])
    elif command == "publish" and len(rest) == 1:
        publish(Path(rest[0]))
    else:
        sys.exit(__doc__)
