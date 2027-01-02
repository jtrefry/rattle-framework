# Agent notes

These are the rules for every framework and library repo. Each repo also has its own `AGENTS.md`, with rules that apply only there.

- **Read [docs/goals.md](docs/goals.md) and [docs/dependencies.md](docs/dependencies.md) before you change anything,** in any of the repos. If your change conflicts with a goal or with the map of dependencies, stop and ask first. A change to the map is made in this repo before the code changes. [docs/design.md](docs/design.md) explains the reasons for the main decisions.
- Look in [docs/features.md](docs/features.md) before you write something new. It may already exist.
- Put each change in the library that is responsible for it. Never add something that only one app needs.
- Keep each library small. Do not add a dependency that is not in `graph.json`.
- Never add a dependency on another project. Our libraries depend only on Rattle and on each other. You may port code from another project if its license allows that. Say in the library's `NOTICE` which version it came from.
- Every change needs tests. If only the tests need a library, list it in `test_deps`.
- Every library is proven never to panic. Never remove `#![never_panics]`, and never use `proved = False` outside tests.
- **Say in a contract what a public function returns.** Never panicking is only half of the promise. `ensures` says what comes back, and when an error comes back instead. `hex::decode` in `rattle-framework-base` is a short model. The words that a contract uses are in `specs/`, and the proofs are in `proofs/`.
- **Finish every proof.** Never leave out a case or weaken a contract so that it builds. If the proof can't follow the code, write the code more simply. For example, a proof knows nothing about `==` on text, but it can follow `match` and `strip_prefix`.
- Do not write a contract that is true whatever the function does. If a function only reads, writes or waits, test it instead.
- **Check that a new test can fail.** Take the fix out, and the test has to fail. Do the same for a contract: put a mistake into the function, and the build has to refuse it.
- When you fix a mistake, look for the same one in the other libraries. Two libraries that open connections both tried only the first address of a host.
- When a contract is new or changes, say so in the library's `README.md`, under "Know what the proof covers".
- If `proofs/` or `specs/` is about the library itself, its examples get the files that an app has, from `examples/common`.
- Do not put a copyright notice on our own files. Start a file with `SPDX-License-Identifier: MIT`. If we use code from another project, keep its notice, and add one if it is missing.
- We build TLS ourselves, in the order of [the plan](docs/plans/tls.md). Do not build a feature that needs a step before that step is done. Until an expert from outside the project has reviewed it, call it experimental, and never say that it is safe for production.
- Work on a branch, and open a pull request. Publish only from `main`, after the pull request is merged.
- Name a new library `rattle-framework-` and then what it is for, such as `rattle-framework-json`. Its Bazel module has the same name with `_`, and its target and crate have only the short name, `json`. [The design](docs/design.md#every-name-starts-with-rattle-framework) says why, and `scripts/fits.py` checks it.
- Mermaid diagrams, in every repo: leave the theme unset. Use `fill:none`, stroke only, and no label `color`, so that they are readable in light and dark. End each one with `classDef box fill:none,stroke:#64748b,stroke-width:1.5px` and a `class` line that names every box.
- **Write documentation that a person understands at first reading.** Start with the design, then say why it is built that way, then explain it as simply as you can. Details and reference tables come last. Use the words that developers already use, say who does what, and give a real example. Do not write "An unsafe choice needs a call with its own name, so that a search finds every one." Write "If you turn a protection off, you call a function whose name says so, such as `Html::trusted`. You can search the code for those names when you review it."
- Say only what is true of `main`. If something is planned, say that it is planned.

## This repo

- It has the goals, the design, the map of dependencies, the list of features, the plan, and these rules. Other repos link here instead of repeating them.
- Change `graph.json` and `docs/dependencies.md` together. `python3 scripts/check.py` checks that they agree, and that every diagram follows the style.
- Each repo's CI uses one fixed commit of every library. `python3 scripts/pins.py update FOLDER` moves all of them to the newest commits. When a change affects several repos, start with the lowest library in the map, and wait until its pull request is merged before you open the next one.
- Diagrams here run from top to bottom: `flowchart TB`. Keep each one small enough to read on a phone.
- When a library is ready, or something moves, update `docs/features.md` and the plan in the same pull request.
- `scripts/app.py` creates apps and manages their libraries. `scripts/app_test.py` tests it with small test repos. CI also creates, builds and tests a real app of each kind.
- `tests/together` is an app that uses every library at once. CI proves it, and then `check.mjs` uses it in Chrome: it signs up with a passkey, writes notes, uploads a picture and restarts the server. If you add a library, use it there too. The samples in `docs/design.md` are parts of this app.
- `scripts/suites.py` names the tests of all libraries, so that CI can run them with the versions in `versions.json`.
- `versions.json` lists the versions of the libraries that apps get. Nobody has to remember to update it: once a day, `.github/workflows/newest.yml` looks for newer commits, tests them together, and opens a pull request for a person to merge. To have it sooner, start that workflow by hand, or run `python3 scripts/versions.py update`.
- `scripts/release.py` releases the libraries. `pack` makes the archives and a project to test them with, and changes nothing on GitHub. `publish` releases them, and only a person decides when. It stops if the main of a library is no longer what was packed. All libraries share the first two numbers of their version. Write the page in `docs/releases` first, because every release links to it.
- `scripts/maraca.py publish` publishes the released libraries to maraca.dev, and only a person decides when: start the workflow `.github/workflows/maraca-publish.yml` by hand. It stops before the first library if the main of one is no longer the commit that was released on GitHub.
- `scripts/samples.py FOLDER` checks that every Rattle sample in a repo's Markdown files is in a program that Bazel builds, so that no sample goes out of date. CI of a library runs it with `.github/actions/samples`. If a new sample is in no program yet, add one to the library's `examples` folder.
- `scripts/advisories.py` looks for security problems that were found in the projects we port code from. Once a day, `.github/workflows/advisories.yml` runs it and opens an issue for each new one. The issue says what to do. If you port code from another project, add it to `ported` in `advisories.json`, and answer the advisories that it has already.
- `scripts/fits.py FOLDER...` checks that a library depends on exactly what the map says. Run it before a pull request in a library.
