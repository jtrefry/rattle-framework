# Agent notes

APP_NAME is built with [rattle-framework](https://github.com/jtrefry/rattle-framework), in Rattle, Anthropic's verified Rust-like language. The libraries are git submodules in `libs/`.

- **Read APP_GUIDES first.** They have the rules and the names to use. Each library's `README.md` in `libs/` has a program that works.
- After cloning, or if something in `libs/` is missing: `git submodule update --init libs/rattle-framework`, then `APP_SCRIPT setup`.
- If a build stops before it compiles anything, run `APP_SCRIPT check`. It says what is wrong, and what fixes it.
- To add a feature, look in `libs/rattle-framework/docs/features.md` first. If there is a library for it, run `APP_SCRIPT add NAME`. Do not write your own version of something that a library already does. Features marked **Planned** do not exist yet. If the user needs one, tell them.
- Never edit a file in `libs/`. A change to a library belongs in its own repo. `APP_SCRIPT update` updates all of them to the newest versions that were tested together.
- Never remove `#![never_panics]`, and never use `proved = False` outside a `rattle_test`. If the build fails, fix the code instead.
- List every route that you mark `public`, and say why, when you tell the user what you did.
- Never write a key or a password into the code. They come from the environment.
- Commit `.gitmodules`, `MODULE.bazel`, `libraries.bzl` and `libs/` together.
- A change is done when `bazel test //...` passes, on x86-64 Linux.
- Tell the user before they deploy anything: Rattle is a research preview, and the server needs a proxy in front of it that provides HTTPS.
