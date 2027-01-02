# Agent notes

APP_NAME is built with [rattle-framework](https://github.com/jtrefry/rattle-framework), in Rattle, Anthropic's verified Rust-like language. The libraries are git submodules in `libs/`.

- **Read APP_GUIDES first.** They have the rules and the names to use. Each library's `README.md` in `libs/` has a program that works.
- After cloning, or if something in `libs/` is missing: `git submodule update --init libs/rattle-framework`, then `APP_SCRIPT setup`.
- If a build stops before it compiles anything, run `APP_SCRIPT check`. It says what is wrong, and what fixes it.
- To add a feature, look in `libs/rattle-framework/docs/features.md` first. If there is a library for it, run `APP_SCRIPT add NAME`. Do not write your own version of something that a library already does. Features marked **Planned** do not exist yet. If the user needs one, tell them.
- Never edit a file in `libs/`. A change to a library belongs in its own repo. `APP_SCRIPT update` updates all of them to the newest versions that were tested together.
- Never remove `#![never_panics]`, and never use `proved = False` outside a `rattle_test`. If the build fails, fix the code instead.
- List every route that you mark `public`, and say why, when you tell the user what you did.
- Never write a key or a password into the code. They come from the environment. Never commit a private key or a certificate.
- Commit `.gitmodules`, `MODULE.bazel`, `libraries.bzl` and `libs/` together.
- A change is done when `bazel test //...` passes, on x86-64 Linux.
- **To put the app online, follow `libs/rattle-framework/docs/deploy.md`.** It has each step, and says what only the user can do or decide. Ask about those things first.
- Visitors need `https://`. The page shows two ways: a proxy such as Caddy, which is right for any website that matters, or the app itself with `APP_SCRIPT add certificates`, which is experimental. Let the user choose.
- Never accept the terms of a certificate authority for the user. Show them the link and ask, before you write `Terms::Accepted`.
- Tell the user before they deploy anything: Rattle is a research preview, and Anthropic says that it should not be used in production.
