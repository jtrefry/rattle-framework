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
    frameworks["Frameworks<br/>web, api"]
    addons["Add-ons you pick<br/>sign-in, live updates, uploads"]
    records["Records and jobs you pick<br/>in files or PostgreSQL"]
    server["Server<br/>axum"]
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

These are the short names that [`app.py add`](start.md#add-remove-and-update-libraries) takes. On GitHub, each one has `rattle-framework-` in front.

| You are building | Libraries |
|---|---|
| An API that keeps records in files | `api`, `store`, `store-files` |
| An API with PostgreSQL | `api`, `store`, `store-postgres` |
| Pages | `web` |
| [Pages that keep records](records.md) in files | `web`, `store`, `store-files`, `json`, `rate-limit` |
| Pages with passkey sign-in | `web`, `session`, `passkey`, and a store |
| Pages and an API in one server | `web`, `api` |
| Live updates, in any of these | Add `websocket` |
| File uploads, in any of these | Add `upload` |
| Email, from any of these | Add `email`, and `jobs` to send it in the background |
| Calls to `https://` addresses, from any of these | Add `tls`. It is experimental |
| Serving `https://` without a proxy, in any of these | Add `tls`. It is experimental |
| Certificates from Let's Encrypt for that | Add `certificates`, which brings `tls`. It is experimental |

## The parts, one at a time

### From a framework down to the foundation

```mermaid
flowchart TB
    web["web<br/>pages"]
    api["api<br/>APIs"]
    axum["axum<br/>routes and server"]
    core["axum-core<br/>requests, answers, callers"]
    http["http<br/>messages and connections"]
    json["json<br/>typed records"]
    base["base<br/>locks, time, random bytes"]

    web --> axum
    api --> axum
    axum --> core
    core --> http
    core --> json
    http --> base

    classDef box fill:none,stroke:#64748b,stroke-width:1.5px
    class web,api,axum,core,http,json,base box
```

The `rattle-framework-axum` repo contains two libraries. `rattle-framework-axum` runs the server. `axum-core` is smaller and has only the parts that add-ons need, such as requests, responses and errors.

### Add-ons for requests

```mermaid
flowchart TB
    session["session<br/>who is signed in"]
    websocket["websocket<br/>live updates"]
    typescript["typescript<br/>a typed browser client"]
    limit["rate-limit"]
    upload["upload"]
    core["axum-core"]
    crypto["crypto"]
    gzip["gzip"]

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
    jobs["jobs<br/>background jobs"]
    files["store-files"]
    storepg["store-postgres"]
    store["store<br/>saves records"]
    postgres["postgres<br/>runs SQL"]
    json["json"]
    base["base"]
    crypto["crypto"]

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

Your app reads and writes its data through `rattle-framework-store`. A second library decides where the data is kept: in files, or in PostgreSQL. An app that uses files does not include any PostgreSQL code, and support for another database can be added later as a new library.

### Sign-in and email

```mermaid
flowchart TB
    passkey["passkey<br/>sign in without a password"]
    email["email<br/>build a message"]
    crypto["crypto"]
    json["json"]
    html["html"]

    passkey --> crypto
    passkey --> json
    email --> html

    classDef box fill:none,stroke:#64748b,stroke-width:1.5px
    class passkey,email,crypto,json,html box
```

These two do not need a web server, so you can also use them in other programs, such as a command-line tool.

### Encrypted connections

```mermaid
flowchart TB
    certificates["certificates<br/>from Let's Encrypt"]
    tls["tls<br/>encrypted connections"]
    http["http<br/>messages and connections"]
    crypto["crypto<br/>keys, ciphers and signatures"]
    json["json"]
    base["base<br/>locks, time, random bytes"]

    certificates --> tls
    certificates --> json
    certificates --> http
    certificates --> crypto
    certificates --> base
    tls --> http
    tls --> crypto
    tls --> base
    http --> base

    classDef box fill:none,stroke:#64748b,stroke-width:1.5px
    class certificates,tls,http,crypto,json,base box
```

Only `certificates` depends on `tls`, and the web server does not. `axum` accepts encrypted connections through a trait named `Accept` in `http`, and your app gives it the `Server` from `tls`. So an app contains `tls` only if it calls or serves `https://` addresses itself. An app behind a proxy does not.

`certificates` keeps a handle to that same `Server`, and gives it a new certificate when the old one gets old. The web server doesn't know about it.

## The complete list

| Library | What it does | Depends on |
|---|---|---|
| **Frameworks** | | |
| [rattle-framework-web](https://github.com/jtrefry/rattle-framework-web) | Pages, security headers, images and scripts | `rattle-framework-axum`, `rattle-framework-html`, `rattle-framework-gzip`, `rattle-framework-crypto` |
| [rattle-framework-api](https://github.com/jtrefry/rattle-framework-api) | API keys, documentation, health checks, settings | `rattle-framework-axum`, `rattle-framework-crypto` |
| **Server** | | |
| [rattle-framework-axum](https://github.com/jtrefry/rattle-framework-axum) | Routes and the web server | `axum-core` |
| **Add-ons** | | |
| [rattle-framework-session](https://github.com/jtrefry/rattle-framework-session) | Remembers who is signed in, with a signed cookie | `axum-core`, `rattle-framework-crypto` |
| [rattle-framework-websocket](https://github.com/jtrefry/rattle-framework-websocket) | Live messages over WebSockets | `axum-core`, `rattle-framework-gzip` |
| [rattle-framework-typescript](https://github.com/jtrefry/rattle-framework-typescript) | Generates a TypeScript client from your routes | `axum-core` |
| [rattle-framework-rate-limit](https://github.com/jtrefry/rattle-framework-rate-limit) | Limits how many requests each address can make | `axum-core` |
| [rattle-framework-upload](https://github.com/jtrefry/rattle-framework-upload) | File uploads | `axum-core` |
| **Core** | | |
| [axum-core](https://github.com/jtrefry/rattle-framework-axum) | Requests, responses, errors, and who is calling | `rattle-framework-http`, `rattle-framework-json`, `rattle-framework-base` |
| **Standalone** | | |
| [rattle-framework-jobs](https://github.com/jtrefry/rattle-framework-jobs) | Background jobs, saved with your app's data | `rattle-framework-store`, `rattle-framework-json`, `rattle-framework-base` |
| [rattle-framework-store-files](https://github.com/jtrefry/rattle-framework-store-files) | Keeps records in files | `rattle-framework-store`, `rattle-framework-json`, `rattle-framework-base` |
| [rattle-framework-store-postgres](https://github.com/jtrefry/rattle-framework-store-postgres) | Keeps records in PostgreSQL | `rattle-framework-store`, `rattle-framework-postgres`, `rattle-framework-base` |
| [rattle-framework-store](https://github.com/jtrefry/rattle-framework-store) | Saves records, with several changes together or not at all | `rattle-framework-json`, `rattle-framework-base` |
| [rattle-framework-postgres](https://github.com/jtrefry/rattle-framework-postgres) | Runs your own SQL in PostgreSQL | `rattle-framework-crypto`, `rattle-framework-base` |
| [rattle-framework-passkey](https://github.com/jtrefry/rattle-framework-passkey) | Sign-in with a fingerprint, a face scan or a security key | `rattle-framework-json`, `rattle-framework-crypto`, `rattle-framework-base` |
| [rattle-framework-email](https://github.com/jtrefry/rattle-framework-email) | Sends email through a mail program | `rattle-framework-html`, `rattle-framework-base` |
| [rattle-framework-tls](https://github.com/jtrefry/rattle-framework-tls) | Calls and serves `https://` addresses with TLS 1.3. Experimental | `rattle-framework-http`, `rattle-framework-crypto`, `rattle-framework-base` |
| [rattle-framework-certificates](https://github.com/jtrefry/rattle-framework-certificates) | Gets certificates from Let's Encrypt, and renews them while the app runs. Experimental | `rattle-framework-tls`, `rattle-framework-http`, `rattle-framework-json`, `rattle-framework-crypto`, `rattle-framework-base` |
| **Foundation** | | |
| [rattle-framework-http](https://github.com/jtrefry/rattle-framework-http) | Reads and writes HTTP, and calls other servers | `rattle-framework-base` |
| [rattle-framework-base](https://github.com/jtrefry/rattle-framework-base) | Locks, threads, clocks, random bytes and base64, in versions that cannot panic | |
| [rattle-framework-json](https://github.com/jtrefry/rattle-framework-json) | Turns JSON into your types and back | |
| [rattle-framework-crypto](https://github.com/jtrefry/rattle-framework-crypto) | Hashes, signatures, encryption and key exchanges | |
| [rattle-framework-gzip](https://github.com/jtrefry/rattle-framework-gzip) | Makes data smaller with gzip | |
| [rattle-framework-html](https://github.com/jtrefry/rattle-framework-html) | Builds HTML that is always escaped | |

A library that depends on `axum-core` may also use `rattle-framework-http`, `rattle-framework-json` and `rattle-framework-base` directly, because `axum-core` already includes them.

## Rules for changing the libraries

1. **An add-on may depend on `axum-core`, but never on `rattle-framework-axum`.** If an add-on needs something that only the server has, extend `axum-core` so that the add-on can use it from there.
2. **A framework never depends on a storage library, an outside service or an add-on.** The app chooses those.
3. **List a library that only your tests use in `test_deps`,** not in `deps`. Otherwise it becomes part of every app that uses your library.
4. **Before you add a type to a library, think about which traits it will need.** Rattle has the same rule as Rust: only the library that defines the type or the library that defines the trait can implement one for the other.
5. **Only split a library in two for a good reason.** Either two other libraries need the part you are splitting off, or that part has a dependency that the rest does not need.
6. **Update this page before you change a dependency.** First open a pull request here that changes `graph.json` and this page. Change the library's code after that is merged. `scripts/check.py` checks that `graph.json` and this page match, and that the dependencies follow these rules.
