# APP_NAME

Pages for people and an API for programs, in one server. In [Rattle](https://github.com/anthropics/rattle), built with [rattle-framework](https://github.com/jtrefry/rattle-framework).

## Run it

On x86-64 Linux, with `git`, `python3`, and [Bazelisk](https://github.com/bazelbuild/bazelisk) installed as `bazel`:

```sh
bazel test //...          # the first build takes 10 minutes or more
export KEY=$(openssl rand -hex 32)
API_KEYS=me:$KEY DATA_DIR=$PWD/data bazel run //:APP_TARGET
```

Open http://localhost:8080. Then write a note from another terminal, with the same `KEY`, and look again:

```sh
curl -X PUT localhost:8080/api/notes/first -H "Authorization: Bearer $KEY" \
  -H 'Content-Type: application/json' -d '{"text":"Hello"}'
```

[The settings](https://github.com/jtrefry/rattle-tiny-api/blob/main/docs/reference.md#settings) are environment variables. `DATA_DIR` is the folder with the notes. The server listens on this machine only. For others to reach it, put something in front of it that speaks HTTPS, such as Caddy.

## After a clone

```sh
git submodule update --init libs/rattle-framework
APP_SCRIPT setup
```

## Change it

`src/main.rt` is the whole app. For sign-in, PostgreSQL and more, see `libs/rattle-framework/docs/features.md`, and `APP_SCRIPT add NAME`. [AGENTS.md](AGENTS.md) has the rules for AI agents.
