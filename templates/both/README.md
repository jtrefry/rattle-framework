# APP_NAME

A website and a JSON API in one server, written in [Rattle](https://github.com/anthropics/rattle) and built with [rattle-framework](https://github.com/jtrefry/rattle-framework).

## How it works

One server has both: web pages for people, and an API for other programs. All routes are in one table in `src/main.rt`. The notes are saved as files in the folder `DATA_DIR`.

The compiler proves that the code cannot crash from a coding mistake, and that every route either checks its caller or is marked `public`.

## Run it

You need x86-64 Linux, `git`, `python3`, a C compiler, and [Bazelisk](https://github.com/bazelbuild/bazelisk) installed as `bazel`. [These commands](https://github.com/jtrefry/rattle-framework/blob/main/docs/start.md#what-does-my-computer-need) install them on Ubuntu or Debian.

```sh
bazel test //...          # the first build takes 10 minutes or more
export KEY=$(openssl rand -hex 32)
API_KEYS=me:$KEY DATA_DIR=$PWD/data bazel run //:APP_TARGET
```

Open http://localhost:8080. To add a note, set the same `KEY` in another terminal, run this, and reload the page:

```sh
curl -X PUT localhost:8080/api/notes/first -H "Authorization: Bearer $KEY" \
  -H 'Content-Type: application/json' -d '{"text":"Hello"}'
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
