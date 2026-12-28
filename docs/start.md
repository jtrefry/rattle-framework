# Start an app

## The design

A script creates your app. It makes a folder with a small app that already works, and adds the compiler and the libraries to it. Your app is one git repository, and each library is a git submodule inside it.

## Why there is a script

An app has to list every library it uses, including the ones that those libraries need, in versions that work together. The script does this for you, and it uses versions that we have tested together.

Apps created with rattle-framework still use the script and git submodules. A hand-built app can clone a library, or get a listed library from the unofficial community registry. Those two ways are later on this page.

## Create your app

You need x86-64 Linux, `git`, `python3`, and [Bazelisk](https://github.com/bazelbuild/bazelisk) installed as `bazel`.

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

The first build takes 10 minutes or more, because it also checks the proofs of Rattle's own library. Later builds are much faster.

The folder takes about 1.1 GB on your disk. Almost all of that is Rattle itself, with its compiler and proofs. Our libraries add less than 10 MB.

You can delete the first clone of `rattle-framework` afterwards. Your app has its own copy.

## Add, remove and update libraries

[What you can use](features.md) lists all the libraries. Run these commands in your app's folder:

| Command | What it does |
|---|---|
| `python3 libs/rattle-framework/scripts/app.py add session` | Adds a library, and any others that it needs |
| `python3 libs/rattle-framework/scripts/app.py remove session` | Removes a library, and any others that only it needed |
| `python3 libs/rattle-framework/scripts/app.py update` | Updates all libraries to the newest versions that were tested together |
| `python3 libs/rattle-framework/scripts/app.py check` | Checks that everything is in place, and tells you how to fix what is not |

An update can include breaking changes. The pull requests of each library describe them.

## Clone an app that already exists

Git does not download submodules by default. After you clone the app, run:

```sh
git submodule update --init libs/rattle-framework
python3 libs/rattle-framework/scripts/app.py setup
```

## What is in the folder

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

## Add a library to an app you set up by hand

A hand-built app can clone the library and point Bazel at that folder. Put the compiler and the libraries next to each other. For the JSON library, add this to `MODULE.bazel`, and add `@rattle_framework_json//:json` to the `deps` in `BUILD.bazel`:

```
bazel_dep(name = "rattle_framework_json")
local_path_override(
    module_name = "rattle_framework_json",
    path = "../rattle-framework-json",
)
```

A hand-built app can also use the unofficial community registry [Rattle on Legs](https://rattle.onle.gs). Put these lines in `.bazelrc`. Keep the registry first, then the Bazel Central Registry, because Bazel looks there for modules that the first registry does not have, such as `rules_cc`:

```
common --registry=https://rattle.onle.gs
common --registry=https://bcr.bazel.build
```

Then add the library by name in `MODULE.bazel`. Use `bazel_dep(name = "rattle_framework_<library>")`, and use the version listed on that library's registry page. For the JSON library, that looks like this, with the version from its registry page:

```
bazel_dep(name = "rattle_framework_json", version = "VERSION")
```

Add `@rattle_framework_json//:json` to the `deps` in `BUILD.bazel`.

Rattle itself is in no registry. Your app still needs a checkout of Rattle, and this in `MODULE.bazel`:

```
bazel_dep(name = "rattle")
local_path_override(
    module_name = "rattle",
    path = "../rattle/rattle",
)
```

The registry is unofficial, and not every library may be listed yet. [The map](dependencies.md) lists every library.
