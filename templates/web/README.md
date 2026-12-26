# APP_NAME

A website in [Rattle](https://github.com/anthropics/rattle), built with [rattle-framework](https://github.com/jtrefry/rattle-framework).

## Run it

On x86-64 Linux, with `git`, `python3`, and [Bazelisk](https://github.com/bazelbuild/bazelisk) installed as `bazel`:

```sh
bazel test //...          # the first build takes 10 minutes or more
bazel run //:APP_TARGET     # then open http://localhost:3000
```

`PORT` changes the port. The server listens on this machine only. For others to reach it, put something in front of it that speaks HTTPS, such as Caddy.

## After a clone

```sh
git submodule update --init libs/rattle-framework
APP_SCRIPT setup
```

## Change it

`src/main.rt` is the whole site. To add sign-in, records or live updates, see `libs/rattle-framework/docs/features.md`, and `APP_SCRIPT add NAME`. [AGENTS.md](AGENTS.md) has the rules for AI agents.
