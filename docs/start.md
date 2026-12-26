# Start an app

You need x86-64 Linux, `git`, `python3`, and [Bazelisk](https://github.com/bazelbuild/bazelisk) installed as `bazel`.

```sh
git clone https://github.com/jtrefry/rattle-framework
python3 rattle-framework/scripts/app.py new my-app --web
cd my-app
bazel test //...
```

| For | Use |
|---|---|
| Pages | `--web` |
| A JSON API | `--api` |
| Both in one server, with records in files | `--web --api` |

That makes a folder with a small app that works, its tests, rules for AI agents, and a CI workflow. It also fetches the compiler, already built, and checks that it is the one that was tested. The first build checks the proofs of Rattle's own library too, which takes 10 minutes or more. Later builds reuse them.

You can delete the first clone. The app has its own.

## Libraries

Run these in the app's folder:

```sh
python3 libs/rattle-framework/scripts/app.py add session store-postgres
python3 libs/rattle-framework/scripts/app.py remove session
python3 libs/rattle-framework/scripts/app.py update
python3 libs/rattle-framework/scripts/app.py check
```

- **`add`** brings a library with all that it needs. [What you can use](features.md) lists them.
- **`remove`** takes one out, with what only it needed.
- **`update`** moves everything to the newest set that was tested together. Read the pull requests of a library that moved, since anything can change before 1.0.
- **`check`** says what is missing or does not fit, and what fixes it.

After a clone of the app:

```sh
git submodule update --init libs/rattle-framework
python3 libs/rattle-framework/scripts/app.py setup
```

## What it makes

```
my-app/
  src/main.rt         the app
  src/tests.rt        its tests
  AGENTS.md           rules for AI agents
  BUILD.bazel         yours to change
  libraries.bzl       the libraries that you chose
  MODULE.bazel        every library, also those that the chosen ones need
  proofs/Lib.antt     what the compiler may use to prove that nothing panics
  libs/               git submodules: the compiler, this repo, and the libraries
```

The libraries are git submodules, so nothing is copied, and the app's own history says which commit of each it was built with. Bazel reads library paths only from the app's own `MODULE.bazel`, so that file must name every one. That is why the script writes it.
