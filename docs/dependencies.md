# How the libraries fit together

You need this page if you choose libraries for an app, or if you change one of them.

> This is the design that every repo is moving to. [The plan](plan.md) says how far it is.

## The short version

An app starts from a framework, adds what it needs, and everything below comes along.

```mermaid
flowchart TD
  app(["Your app"])
  fw["Frameworks<br/>rattle-web, rattle-tiny-api"]
  add["Add-ons you pick<br/>sign-in, live updates, uploads"]
  rec["Records and jobs you pick<br/>in files or PostgreSQL"]
  server["Server<br/>rattle-axum"]
  core["Core<br/>what every add-on builds on"]
  base["Foundation<br/>HTTP, JSON, HTML, crypto, gzip"]
  app --> fw & add & rec
  fw --> server
  server --> core
  add --> core
  core --> base
  rec --> base
```

An arrow means "is built on". Every arrow points down. That is the whole idea: a library never knows about what is above it, so you can take one without the rest.

## What do I add for my app?

| You are building | Take |
|---|---|
| An API that keeps records in files | `rattle-tiny-api`, `rattle-store`, `rattle-store-files` |
| An API with PostgreSQL | `rattle-tiny-api`, `rattle-store`, `rattle-store-postgres` |
| Pages | `rattle-web` |
| Pages with passkey sign-in | `rattle-web`, `rattle-session`, `rattle-passkey`, and a store |
| Pages and an API in one server | `rattle-web`, `rattle-tiny-api` |
| Live updates in any of these | `rattle-websocket` as well |
| Email from any of these | `rattle-email` as well, and `rattle-jobs` to send it later |

## The parts, one at a time

### From a framework down to the foundation

```mermaid
flowchart TD
  rattle-web["rattle-web<br/>pages"] --> rattle-axum
  rattle-tiny-api["rattle-tiny-api<br/>APIs"] --> rattle-axum
  rattle-axum["rattle-axum<br/>routes and server"] --> axum-core
  axum-core["axum-core<br/>requests, answers, callers"] --> rattle-http
  axum-core --> rattle-json
  rattle-http --> rattle-base["rattle-base<br/>locks, time, random bytes"]
```

`axum-core` is a second, smaller library inside the `rattle-axum` repo. It holds what an add-on needs, and nothing about running a server.

### Add-ons for requests

```mermaid
flowchart TD
  rattle-session["rattle-session<br/>who is signed in"] --> axum-core
  rattle-websocket["rattle-websocket<br/>live updates"] --> axum-core
  rattle-typescript["rattle-typescript<br/>a typed browser client"] --> axum-core
  rattle-rate-limit --> axum-core
  rattle-upload --> axum-core
  rattle-session --> rattle-crypto
  rattle-websocket --> rattle-gzip
```

They need the core and never the server, so they work the same with either framework.

### Records and jobs

```mermaid
flowchart TD
  rattle-jobs["rattle-jobs<br/>work to do later"] --> rattle-store
  rattle-store-files --> rattle-store
  rattle-store-postgres --> rattle-store
  rattle-store-postgres --> rattle-postgres["rattle-postgres<br/>any SQL"]
  rattle-store["rattle-store<br/>what storage must do"] --> rattle-json
  rattle-store --> rattle-base
  rattle-postgres --> rattle-crypto
```

`rattle-store` says what storage must do. Each kind of storage is a library of its own, so an app that keeps records in files has no PostgreSQL in it. Another database would be one more library beside these two.

### Sign-in and email

```mermaid
flowchart TD
  rattle-passkey["rattle-passkey<br/>sign in without a password"] --> rattle-crypto
  rattle-passkey --> rattle-json
  rattle-email --> rattle-html
```

Neither knows anything about requests, so they work in a program that is not a server too.

## The complete list

| Library | Its one job | Is built on |
|---|---|---|
| **Frameworks** | | |
| [rattle-web](https://github.com/jtrefry/rattle-web) | Pages, assets, security headers, the browser runtime | `rattle-axum`, `rattle-html`, `rattle-gzip`, `rattle-crypto` |
| [rattle-tiny-api](https://github.com/jtrefry/rattle-tiny-api) | API keys, OpenAPI, health checks, settings | `rattle-axum`, `rattle-crypto` |
| **Server** | | |
| [rattle-axum](https://github.com/jtrefry/rattle-axum) | The route table and the server | `axum-core` |
| **Add-ons** | | |
| [rattle-session](https://github.com/jtrefry/rattle-session) | Signed session cookies, and who is signed in | `axum-core`, `rattle-crypto` |
| [rattle-websocket](https://github.com/jtrefry/rattle-websocket) | WebSockets | `axum-core`, `rattle-gzip` |
| [rattle-typescript](https://github.com/jtrefry/rattle-typescript) | A typed browser client, made from the routes | `axum-core` |
| [rattle-rate-limit](https://github.com/jtrefry/rattle-rate-limit) | Refuse callers that ask too often | `axum-core` |
| [rattle-upload](https://github.com/jtrefry/rattle-upload) | Files sent by a form | `axum-core` |
| **Core** | | |
| [axum-core](https://github.com/jtrefry/rattle-axum) | Requests, answers, extractors, callers | `rattle-http`, `rattle-json`, `rattle-base` |
| **Standalone** | | |
| [rattle-jobs](https://github.com/jtrefry/rattle-jobs) | Work to do later, kept in the app's store | `rattle-store`, `rattle-json`, `rattle-base` |
| [rattle-store-files](https://github.com/jtrefry/rattle-store-files) | Records in files | `rattle-store`, `rattle-json`, `rattle-base` |
| [rattle-store-postgres](https://github.com/jtrefry/rattle-store-postgres) | Records in PostgreSQL | `rattle-store`, `rattle-postgres`, `rattle-base` |
| [rattle-store](https://github.com/jtrefry/rattle-store) | What storage must do, and records in memory for tests | `rattle-json`, `rattle-base` |
| [rattle-postgres](https://github.com/jtrefry/rattle-postgres) | A PostgreSQL client, for any SQL | `rattle-crypto`, `rattle-base` |
| [rattle-passkey](https://github.com/jtrefry/rattle-passkey) | Passkey sign-in | `rattle-json`, `rattle-crypto`, `rattle-base` |
| [rattle-email](https://github.com/jtrefry/rattle-email) | Build a message and hand it over | `rattle-html`, `rattle-base` |
| **Foundation** | | |
| [rattle-http](https://github.com/jtrefry/rattle-http) | HTTP/1.1 messages, connections and a client | `rattle-base` |
| [rattle-base](https://github.com/jtrefry/rattle-base) | Locks, threads, time, random bytes, base64 | |
| [rattle-json](https://github.com/jtrefry/rattle-json) | JSON values, typed records, schemas | |
| [rattle-crypto](https://github.com/jtrefry/rattle-crypto) | Hashes, HMAC, signatures | |
| [rattle-gzip](https://github.com/jtrefry/rattle-gzip) | Compress and decompress | |
| [rattle-html](https://github.com/jtrefry/rattle-html) | HTML that is escaped as it is built | |

Whoever is built on `axum-core` may also use `rattle-http`, `rattle-json` and `rattle-base` directly, since the core offers them.

## The rules that keep it this way

1. **An add-on may need `axum-core`, never `rattle-axum`.** If it seems to need the server, the core lacks an opening. Fix the core.
2. **A framework never depends on storage, a provider or an add-on.** The app picks those.
3. **A library that only tests use goes in `test_deps`,** never in `deps`. Otherwise it ends up in apps that do not use it.
4. **Before you put a type in a library, ask who must implement what for it.** Rattle, like Rust, joins a type and a trait only in the library that owns one of them.
5. **A library is split off for a reason:** it has two users, or it needs something that the rest does not.
6. **Changing the graph comes first.** Change `graph.json` and this page in a pull request here, and only then the code. `scripts/check.py` checks that the two agree and that no rule above is broken.
