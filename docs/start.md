# Start an app

## How does an app start?

A script creates your app. It makes a folder with a small app that already works, and it adds the compiler and the libraries to that folder. Your app is one git repository. Each library is a git submodule inside it.

Apps created with rattle-framework use this script and those submodules. If you set up an app by hand, you can clone a library, or you can get a listed library from an unofficial community registry. Those two ways are later on this page. The registries are listed in [How do I add a library from a community registry?](#how-do-i-add-a-library-from-a-community-registry).

## Why is there a script?

An app has to list every library it uses, including the libraries that those libraries need, in versions that work together. The script does that listing for you. It uses versions that we have tested together.

## What does my computer need?

It has to run x86-64 Linux, and it needs `git`, `python3`, a C compiler, and [Bazelisk](https://github.com/bazelbuild/bazelisk) installed as `bazel`. None of our code is written in C, but Bazel stops without a C compiler.

On an empty Ubuntu or Debian, these commands install all of them:

```sh
sudo apt-get update
sudo apt-get install -y git python3 curl build-essential
curl -fsSL -o bazel https://github.com/bazelbuild/bazelisk/releases/download/v1.25.0/bazelisk-linux-amd64
echo "fd8fdff418a1758887520fa42da7e6ae39aefc788cf5e7f7bb8db6934d279fc4  bazel" | sha256sum -c
sudo install -m 755 bazel /usr/local/bin/bazel
rm bazel
```

The line with `sha256sum` checks that you got the right file. It has to say `bazel: OK`.

## How do I create an app?

Your computer needs [a few programs](#what-does-my-computer-need) first. Then clone this repository and run the script. The `--web` option creates a website.

```sh
git clone https://github.com/jtrefry/rattle-framework
python3 rattle-framework/scripts/app.py new my-app --web
cd my-app
bazel test //...
```

| What you are building | Option |
|---|---|
| A website | `--web` |
| A JSON API | `--api` |
| Both in one server. The example keeps its data in files | `--web --api` |

The first build takes 10 minutes or more, because it also checks the proofs of Rattle's own library. Let it finish before you change a file. A mistake in your code would stop the build, and the longest proof would start again from the beginning. Later builds are much faster.

A build that fails can still end with a line such as `//:test PASSED`. So look for lines that start with `error:`, or check the exit code.

The folder takes about 1.1 GB on your disk. Almost all of that is Rattle itself, with its compiler and proofs. Our libraries add less than 10 MB.

You can delete the first clone of `rattle-framework` afterwards. Your app has its own copy.

## How do I add, remove, and update libraries?

[What you can use](features.md) lists all the libraries. Run these commands in your app's folder. The script also fetches any other libraries that the one you named needs, and it writes `MODULE.bazel` for you.

Your own code can use only the libraries that you named yourself. If it says `use json::ToJson;`, add `json`, even if another library has brought it along.

| Command | What it does |
|---|---|
| `python3 libs/rattle-framework/scripts/app.py add session` | Adds a library, and any others that it needs |
| `python3 libs/rattle-framework/scripts/app.py remove session` | Removes a library, and any others that only it needed |
| `python3 libs/rattle-framework/scripts/app.py update` | Updates all libraries to the newest versions that were tested together |
| `python3 libs/rattle-framework/scripts/app.py check` | Checks that everything is in place, and tells you how to fix what is not |

An update can include breaking changes. The pull requests of each library describe them.

## How do I build pages that save something?

[Pages that keep records](records.md) explains it with a complete program: a form, records in files, a list with pages, and a limit for how often someone can write.

## How do I put my app online?

[Put your app online](deploy.md) goes through it step by step: the server, the service that keeps the app running, and `https://`. It also says what an AI agent can do for you, and what only you can do.

## How do I clone an app that already exists?

Git does not download submodules by default. After you clone the app, initialize the framework submodule, then run setup so the other libraries are present.

```sh
git submodule update --init libs/rattle-framework
python3 libs/rattle-framework/scripts/app.py setup
```

## What do I commit?

Everything in the folder, including `MODULE.bazel.lock`, which Bazel writes at the first build. Git keeps only the commit of each library, and not its files. `.gitignore` leaves out what Bazel builds.

## What is in the folder?

The script writes the build files and puts the compiler and the libraries in `libs/`. You can change `BUILD.bazel`. The script writes `libraries.bzl` and `MODULE.bazel`.

```
my-app/
  src/main.rt         your app
  src/tests.rt        its tests
  AGENTS.md           instructions for AI agents
  BUILD.bazel         how the app is built. You can change it
  libraries.bzl       the libraries you chose. The script writes this file
  MODULE.bazel        every library, including those that your libraries need. The script writes this file too
  proofs/Lib.antt     helps the compiler prove that your code cannot panic
  libs/               the compiler and the libraries, as git submodules
```

## How do I add a library by cloning it?

A hand-built app can clone the library and point Bazel at that folder. Put the compiler and the libraries next to each other. For the JSON library, add the module to `MODULE.bazel`, override it to the clone, and add `@rattle_framework_json//:json` to the `deps` in `BUILD.bazel`.

```
bazel_dep(name = "rattle_framework_json")
local_path_override(
    module_name = "rattle_framework_json",
    path = "../rattle-framework-json",
)
```

## How do I add a library from a community registry?

A hand-built app can also use an unofficial community registry. You can get a listed library from any of the following registries.

- [Rattle on Legs](https://rattle.onle.gs)
- [maraca.dev](https://maraca.dev), at the Bazel registry URL `https://maraca.dev/bcr`

Use one of these registries. Bazel reads registries in the order you list them. Put the unofficial registry first, then the Bazel Central Registry, because Bazel looks in the second registry for modules that the first registry does not have, such as `rules_cc`. For Rattle on Legs, put these lines in `.bazelrc`.

```
common --registry=https://rattle.onle.gs
common --registry=https://bcr.bazel.build
```

For maraca.dev, put these lines in `.bazelrc`.

```
common --registry=https://maraca.dev/bcr
common --registry=https://bcr.bazel.build
```

Then add the library by name in `MODULE.bazel`. Use the module name from that library's registry page, and use the version listed on that page. For the JSON library, the line uses the module name `rattle_framework_json` and the version from that library's registry page. Add `@rattle_framework_json//:json` to the `deps` in `BUILD.bazel`.

```
bazel_dep(name = "rattle_framework_json", version = "VERSION")
```

Rattle itself is in no registry. Your app still needs a checkout of Rattle, and a root `local_path_override` for `rattle` in `MODULE.bazel`.

```
bazel_dep(name = "rattle")
local_path_override(
    module_name = "rattle",
    path = "../rattle/rattle",
)
```

These registries are unofficial, and not every library may be listed yet. [The map](dependencies.md) lists every library.
