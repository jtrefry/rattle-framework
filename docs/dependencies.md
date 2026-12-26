# How the libraries fit together

## The design

The code is split into small libraries, arranged in layers. Your app is at the top. The frameworks and add-ons are in the middle. The libraries at the bottom do basic work such as HTTP and JSON. Each library may only use the ones below it.

## Why it is built this way

- **Your app includes only what it uses.** You can take one library without bringing in the rest.
- **Changes are safer.** A change in a library can only affect what is above it, so it is easy to see what to test.
- **New features fit in without changing old ones.** Support for another database, for example, is one new library beside the ones for files and PostgreSQL.

## The map

Your app uses a framework and any extra libraries you choose. The libraries that those depend on are included automatically.

```mermaid
flowchart TB
    app["Your app"]
    frameworks["Frameworks<br/>rattle-web, rattle-tiny-api"]
    addons["Add-ons you pick<br/>sign-in, live updates, uploads"]
    records["Records and jobs you pick<br/>in files or PostgreSQL"]
    server["Server<br/>rattle-axum"]
    core["Core<br/>what every add-on builds on"]
    foundation["Foundation<br/>HTTP, JSON, HTML, crypto, gzip"]

    app --> frameworks
    app --> addons
    app --> records
    frameworks --> server
    server --> core
    addons --> core
    core --> foundation
    records --> foundation

    classDef box fill:none,stroke:#64748b,stroke-width:1.5px
    class app,frameworks,addons,records,server,core,foundation box
```

An arrow means "depends on". All arrows point down: a library never depends on anything above it. That is why you can use one library without bringing in the others.

## What do I add for my app?

| You are building | Libraries |
|---|---|
| An API that keeps records in files | `rattle-tiny-api`, `rattle-store`, `rattle-store-files` |
| An API with PostgreSQL | `rattle-tiny-api`, `rattle-store`, `rattle-store-postgres` |
| Pages | `rattle-web` |
| Pages with passkey sign-in | `rattle-web`, `rattle-session`, `rattle-passkey`, and a store |
| Pages and an API in one server | `rattle-web`, `rattle-tiny-api` |
| Live updates, in any of these | Add `rattle-websocket` |
| File uploads, in any of these | Add `rattle-upload` |
| Email, from any of these | Add `rattle-email`, and `rattle-jobs` to send it in the background |

## The parts, one at a time

### From a framework down to the foundation

```mermaid
flowchart TB
    web["rattle-web<br/>pages"]
    tiny["rattle-tiny-api<br/>APIs"]
    axum["rattle-axum<br/>routes and server"]
    core["axum-core<br/>requests, answers, callers"]
    http["rattle-http<br/>messages and connections"]
    json["rattle-json<br/>typed records"]
    base["rattle-base<br/>locks, time, random bytes"]

    web --> axum
    tiny --> axum
    axum --> core
    core --> http
    core --> json
    http --> base

    classDef box fill:none,stroke:#64748b,stroke-width:1.5px
    class web,tiny,axum,core,http,json,base box
```

The `rattle-axum` repo contains two libraries. `rattle-axum` runs the server. `axum-core` is smaller and has only the parts that add-ons need, such as requests, responses and errors.

### Add-ons for requests

```mermaid
flowchart TB
    session["rattle-session<br/>who is signed in"]
    websocket["rattle-websocket<br/>live updates"]
    typescript["rattle-typescript<br/>a typed browser client"]
    limit["rattle-rate-limit"]
    upload["rattle-upload"]
    core["axum-core"]
    crypto["rattle-crypto"]
    gzip["rattle-gzip"]

    session --> core
    websocket --> core
    typescript --> core
    limit --> core
    upload --> core
    session --> crypto
    websocket --> gzip

    classDef box fill:none,stroke:#64748b,stroke-width:1.5px
    class session,websocket,typescript,limit,upload,core,crypto,gzip box
```

Add-ons depend on `axum-core` and not on the server or a framework. That is why they work with both frameworks.

### Records and jobs

```mermaid
flowchart TB
    jobs["rattle-jobs<br/>background jobs"]
    files["rattle-store-files"]
    storepg["rattle-store-postgres"]
    store["rattle-store<br/>saves records"]
    postgres["rattle-postgres<br/>runs SQL"]
    json["rattle-json"]
    base["rattle-base"]
    crypto["rattle-crypto"]

    jobs --> store
    files --> store
    storepg --> store
    storepg --> postgres
    store --> json
    store --> base
    postgres --> crypto

    classDef box fill:none,stroke:#64748b,stroke-width:1.5px
    class jobs,files,storepg,store,postgres,json,base,crypto box
```

Your app reads and writes its data through `rattle-store`. A second library decides where the data is kept: in files, or in PostgreSQL. An app that uses files does not include any PostgreSQL code, and support for another database can be added later as a new library.

### Sign-in and email

```mermaid
flowchart TB
    passkey["rattle-passkey<br/>sign in without a password"]
    email["rattle-email<br/>build a message"]
    crypto["rattle-crypto"]
    json["rattle-json"]
    html["rattle-html"]

    passkey --> crypto
    passkey --> json
    email --> html

    classDef box fill:none,stroke:#64748b,stroke-width:1.5px
    class passkey,email,crypto,json,html box
```

These two do not need a web server, so you can also use them in other programs, such as a command-line tool.

## The complete list

| Library | What it does | Depends on |
|---|---|---|
| **Frameworks** | | |
| [rattle-web](https://github.com/jtrefry/rattle-web) | Pages, security headers, images and scripts | `rattle-axum`, `rattle-html`, `rattle-gzip`, `rattle-crypto` |
| [rattle-tiny-api](https://github.com/jtrefry/rattle-tiny-api) | API keys, documentation, health checks, settings | `rattle-axum`, `rattle-crypto` |
| **Server** | | |
| [rattle-axum](https://github.com/jtrefry/rattle-axum) | Routes and the web server | `axum-core` |
| **Add-ons** | | |
| [rattle-session](https://github.com/jtrefry/rattle-session) | Remembers who is signed in, with a signed cookie | `axum-core`, `rattle-crypto` |
| [rattle-websocket](https://github.com/jtrefry/rattle-websocket) | Live messages over WebSockets | `axum-core`, `rattle-gzip` |
| [rattle-typescript](https://github.com/jtrefry/rattle-typescript) | Generates a TypeScript client from your routes | `axum-core` |
| [rattle-rate-limit](https://github.com/jtrefry/rattle-rate-limit) | Limits how many requests each address can make | `axum-core` |
| [rattle-upload](https://github.com/jtrefry/rattle-upload) | File uploads | `axum-core` |
| **Core** | | |
| [axum-core](https://github.com/jtrefry/rattle-axum) | Requests, responses, errors, and who is calling | `rattle-http`, `rattle-json`, `rattle-base` |
| **Standalone** | | |
| [rattle-jobs](https://github.com/jtrefry/rattle-jobs) | Background jobs, saved with your app's data | `rattle-store`, `rattle-json`, `rattle-base` |
| [rattle-store-files](https://github.com/jtrefry/rattle-store-files) | Keeps records in files | `rattle-store`, `rattle-json`, `rattle-base` |
| [rattle-store-postgres](https://github.com/jtrefry/rattle-store-postgres) | Keeps records in PostgreSQL | `rattle-store`, `rattle-postgres`, `rattle-base` |
| [rattle-store](https://github.com/jtrefry/rattle-store) | Saves records, with several changes together or not at all | `rattle-json`, `rattle-base` |
| [rattle-postgres](https://github.com/jtrefry/rattle-postgres) | Runs your own SQL in PostgreSQL | `rattle-crypto`, `rattle-base` |
| [rattle-passkey](https://github.com/jtrefry/rattle-passkey) | Sign-in with a fingerprint, a face scan or a security key | `rattle-json`, `rattle-crypto`, `rattle-base` |
| [rattle-email](https://github.com/jtrefry/rattle-email) | Sends email through a mail program | `rattle-html`, `rattle-base` |
| **Foundation** | | |
| [rattle-http](https://github.com/jtrefry/rattle-http) | Reads and writes HTTP, and calls other servers | `rattle-base` |
| [rattle-base](https://github.com/jtrefry/rattle-base) | Locks, threads, clocks, random bytes and base64, in versions that cannot panic | |
| [rattle-json](https://github.com/jtrefry/rattle-json) | Turns JSON into your types and back | |
| [rattle-crypto](https://github.com/jtrefry/rattle-crypto) | Hashes, HMAC and signatures | |
| [rattle-gzip](https://github.com/jtrefry/rattle-gzip) | Makes data smaller with gzip | |
| [rattle-html](https://github.com/jtrefry/rattle-html) | Builds HTML that is always escaped | |

A library that depends on `axum-core` may also use `rattle-http`, `rattle-json` and `rattle-base` directly, because `axum-core` already includes them.

## Rules for changing the libraries

1. **An add-on may depend on `axum-core`, but never on `rattle-axum`.** If an add-on needs something that only the server has, extend `axum-core` so that the add-on can use it from there.
2. **A framework never depends on a storage library, an outside service or an add-on.** The app chooses those.
3. **List a library that only your tests use in `test_deps`,** not in `deps`. Otherwise it becomes part of every app that uses your library.
4. **Before you add a type to a library, think about which traits it will need.** Rattle has the same rule as Rust: only the library that defines the type or the library that defines the trait can implement one for the other.
5. **Only split a library in two for a good reason.** Either two other libraries need the part you are splitting off, or that part has a dependency that the rest does not need.
6. **Update this page before you change a dependency.** First open a pull request here that changes `graph.json` and this page. Change the library's code after that is merged. `scripts/check.py` checks that `graph.json` and this page match, and that the dependencies follow these rules.
