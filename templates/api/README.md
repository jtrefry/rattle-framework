# APP_NAME

A JSON API in [Rattle](https://github.com/anthropics/rattle), built with [rattle-framework](https://github.com/jtrefry/rattle-framework).

## Run it

On x86-64 Linux, with `git`, `python3`, and [Bazelisk](https://github.com/bazelbuild/bazelisk) installed as `bazel`:

```sh
bazel test //...          # the first build takes 10 minutes or more
export KEY=$(openssl rand -hex 32)
API_KEYS=me:$KEY bazel run //:APP_TARGET
```

From another terminal, with the same `KEY`:

```sh
curl localhost:8080/hello -H "Authorization: Bearer $KEY"
curl localhost:8080/openapi.json -H "Authorization: Bearer $KEY"
```

[The settings](https://github.com/jtrefry/rattle-tiny-api/blob/main/docs/reference.md#settings) are environment variables. The server listens on this machine only. For others to reach it, put something in front of it that speaks HTTPS, such as Caddy.

## After a clone

```sh
git submodule update --init libs/rattle-framework
APP_SCRIPT setup
```

## Change it

`src/main.rt` is the whole API. To keep records, `APP_SCRIPT add store store-files`. For the rest, see `libs/rattle-framework/docs/features.md`. [AGENTS.md](AGENTS.md) has the rules for AI agents.
