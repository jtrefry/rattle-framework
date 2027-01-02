# APP_NAME

A JSON API, written in [Rattle](https://github.com/anthropics/rattle) and built with [rattle-framework](https://github.com/jtrefry/rattle-framework).

## How it works

Each route is a function in `src/main.rt`, and one table lists them all. Every caller needs an API key. The documentation is generated from the code.

The compiler proves that the code cannot crash from a coding mistake, and that every route either checks its caller or is marked `public`.

## Run it

You need x86-64 Linux, `git`, `python3`, a C compiler, and [Bazelisk](https://github.com/bazelbuild/bazelisk) installed as `bazel`. [These commands](https://github.com/jtrefry/rattle-framework/blob/main/docs/start.md#what-does-my-computer-need) install them on Ubuntu or Debian.

```sh
bazel test //...          # the first build takes 10 minutes or more
export KEY=$(openssl rand -hex 32)
API_KEYS=me:$KEY bazel run //:APP_TARGET
```

In another terminal, set the same `KEY` and try it:

```sh
curl localhost:8080/hello -H "Authorization: Bearer $KEY"
curl localhost:8080/openapi.json -H "Authorization: Bearer $KEY"
```

You can change [the settings](https://github.com/jtrefry/rattle-framework-api/blob/main/docs/reference.md#settings) with environment variables.

The server accepts connections only from the same machine. To make it public, follow [Put your app online](https://github.com/jtrefry/rattle-framework/blob/main/docs/deploy.md).

## After you clone this repo

The libraries are git submodules, which git does not download by default. This downloads them:

```sh
git submodule update --init libs/rattle-framework
APP_SCRIPT setup
```

## Change it

Start with `src/main.rt`. To add a feature, look for it in `libs/rattle-framework/docs/features.md` first. If there is a library for it, add it like this:

```sh
APP_SCRIPT add NAME
```

[AGENTS.md](AGENTS.md) has the rules for AI agents.
