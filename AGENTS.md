# Agent notes

These are the rules for every framework and library repo. Each repo's own `AGENTS.md` adds what is special to it.

- **Read [docs/goals.md](docs/goals.md) and [docs/dependencies.md](docs/dependencies.md) before you change anything,** in any of the repos. If a change works against a goal or does not fit the graph, stop and raise it. The graph changes here first, and then the code.
- Look in [docs/features.md](docs/features.md) before you write something new. It may exist.
- Put a change in the library whose job it is. Never add something that only one app needs.
- Keep each library small. Do not add a dependency that is not in `graph.json`.
- Every change needs tests. Libraries that only tests use go in `test_deps`.
- Keep the libraries proved. Never remove `#![never_panics]`, and never use `proved = False` outside tests.
- Do not put a copyright notice on our own files. Start a file with `SPDX-License-Identifier: MIT`. Keep every notice of an outside project whose work is used, and add one when you use more.
- Do not build what needs TLS. Write it down in [docs/plans/tls.md](docs/plans/tls.md).
- Work on a branch, and open a pull request. Publish only what is merged, from `main`.
- Mermaid diagrams, in every repo: leave the theme unset. Use `fill:none`, stroke only, and no label `color`, so that they are readable in light and dark. End each one with `classDef box fill:none,stroke:#64748b,stroke-width:1.5px` and a `class` line that names every box.
- **Write documentation that a person understands at first reading.** Start with the design, then say why it is built that way, then explain it as simply as you can. Details and reference tables come last. Use the words that developers already use, say who does what, and give a real example. Do not write "An unsafe choice needs a call with its own name, so that a search finds every one." Write "If you turn a protection off, you call a function whose name says so, such as `Html::trusted`. You can search the code for those names when you review it."
- Say only what is true of `main`. If something is planned, say that it is planned.

## This repo

- It holds the goals, the graph, the features, the plan, and these rules. Other repos link here and do not repeat them.
- Change `graph.json` and `docs/dependencies.md` together. `python3 scripts/check.py` says if they differ, and if a diagram does not follow the style.
- `python3 scripts/pins.py update FOLDER` moves the libraries that a repo's CI is pinned to, all together. Every repo runs `pins.py check` first in its CI, through `.github/actions/pins`. Go from the bottom of the graph up, and open a pull request only when the ones below it are merged.
- Diagrams here run from top to bottom: `flowchart TB`. Keep each one small enough to read on a phone.
- When a library is ready, or something moves, update `docs/features.md` and the plan in the same pull request.
- `scripts/app.py` makes apps and keeps their libraries together. `scripts/app_test.py` tests it on pretend repos, and CI makes, builds and tests an app of each kind.
- After merges in the libraries, move the tested set here: `python3 scripts/versions.py update`. Apps get it with `app.py update`, so merge it only when CI has built all three apps.
- `scripts/fits.py FOLDER...` checks that a library's build files ask for what the graph says, and no more. Run it before a pull request in a library.
