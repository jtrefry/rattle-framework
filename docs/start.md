# Start an app

## The design

A script creates your app. It makes a folder with a small app that already works, and adds the compiler and the libraries to it. Your app is one git repository, and each library is a git submodule inside it.

## Why there is a script

Rattle does not have a package registry yet, so there is no command like `npm install`. An app has to list every library it uses, including the ones that those libraries need, in versions that work together. The script does this for you, and it uses versions that we have tested together.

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

Before version 1.0, an update can include breaking changes. The pull requests of each library describe them.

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
