# What you can use today

This page lists every feature and the library that provides it. Look here before you write something yourself.

To add a library, run `app.py add` with its name in your app's folder, for example `app.py add session`. [Start an app](start.md) explains the script.

Features marked **Planned** do not exist yet.

| You need | Use |
|---|---|
| **Pages** | |
| HTML that is escaped automatically | `Html` in [rattle-html](https://github.com/jtrefry/rattle-html). It is already part of `rattle-web` |
| Sending a page in parts, so that the first part shows sooner | `HtmlStream` in [rattle-web](https://github.com/jtrefry/rattle-web) |
| CSS, images and scripts, cached by the browser | `Assets` in rattle-web |
| Links and forms that update part of the page, without reloading it | `rattle.js` in rattle-web |
| Interactive parts that need JavaScript | `page.island` in rattle-web |
| Security headers | On by default in rattle-web |
| A TypeScript client for your own routes | [rattle-typescript](https://github.com/jtrefry/rattle-typescript), generated from your routes |
| **APIs** | |
| Reading and writing JSON, checked against your types | `Json<T>` in [rattle-axum](https://github.com/jtrefry/rattle-axum), which uses [rattle-json](https://github.com/jtrefry/rattle-json) |
| API keys, each with a name, so your code knows who is calling | `ApiKey` in [rattle-tiny-api](https://github.com/jtrefry/rattle-tiny-api). A website can use it too, for routes that other programs call |
| OpenAPI documentation, generated from your types | rattle-tiny-api, at `/openapi.json`. It requires a key |
| Health and readiness checks | rattle-tiny-api, at `/health` and `/ready` |
| Settings from the environment | `Config` and `setting` in rattle-tiny-api |
| Calling another JSON API, over `http://` only | `Remote` in rattle-axum |
| **People** | |
| Knowing who is signed in | `Sessions` and `SignedIn` in [rattle-session](https://github.com/jtrefry/rattle-session) |
| Sign-in with a passkey | [rattle-passkey](https://github.com/jtrefry/rattle-passkey) |
| Sign-in with another service | **Planned.** [Waits for TLS](plans/tls.md) |
| **Requests** | |
| Paths, queries, forms, cookies | `Path`, `Query`, `Form`, `Cookies` in rattle-axum |
| Blocking requests from other websites (CSRF protection) | On by default in both frameworks |
| Running a check before every request | Put it in the list in front of your routes: `routes! { App, [limit] { ... } }` |
| A limit on how often somebody may call | [rattle-rate-limit](https://github.com/jtrefry/rattle-rate-limit) |
| Live messages | [rattle-websocket](https://github.com/jtrefry/rattle-websocket) |
| File uploads | `Upload` in [rattle-upload](https://github.com/jtrefry/rattle-upload) |
| **Records and jobs** | |
| Saving data, with several changes saved together or not at all | [rattle-store](https://github.com/jtrefry/rattle-store), together with one of the next two |
| Keeping the data in files | [rattle-store-files](https://github.com/jtrefry/rattle-store-files) |
| Keeping the data in PostgreSQL | [rattle-store-postgres](https://github.com/jtrefry/rattle-store-postgres) |
| Your own SQL queries in PostgreSQL | [rattle-postgres](https://github.com/jtrefry/rattle-postgres) |
| Background jobs | [rattle-jobs](https://github.com/jtrefry/rattle-jobs) |
| **Email, files and payments** | |
| Email, through a mail program such as Postfix | `Mail` and `Message` in [rattle-email](https://github.com/jtrefry/rattle-email). Connecting to an online email service directly has to [wait for TLS](plans/tls.md) |
| Files in cloud storage, and payments | **Planned.** [Waits for TLS](plans/tls.md) |
| **Building blocks** | |
| Hashes, HMAC and signatures | [rattle-crypto](https://github.com/jtrefry/rattle-crypto) |
| gzip compression | [rattle-gzip](https://github.com/jtrefry/rattle-gzip) |
| Locks, threads, clocks and random bytes, in versions that cannot panic | [rattle-base](https://github.com/jtrefry/rattle-base). They are also part of rattle-axum |
