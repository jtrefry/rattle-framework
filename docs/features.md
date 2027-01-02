# What you can use today

This page lists every feature and the library that provides it. Look here before you write something yourself.

To add a library, run `app.py add` with its name in your app's folder, for example `app.py add session`. [Start an app](start.md) explains the script.

Features marked **Planned** do not exist yet.

| You need | Use |
|---|---|
| **Pages** | |
| HTML that is escaped automatically | `Html` in [rattle-framework-html](https://github.com/jtrefry/rattle-framework-html). It is already part of `rattle-framework-web` |
| Sending a page in parts, so that the first part shows sooner | `HtmlStream` in [rattle-framework-web](https://github.com/jtrefry/rattle-framework-web) |
| CSS, images and scripts, cached by the browser | `Assets` in rattle-framework-web |
| Links and forms that update part of the page, without reloading it | `rattle.js` in rattle-framework-web |
| Interactive parts that need JavaScript | `page.island` in rattle-framework-web |
| Security headers | On by default in rattle-framework-web |
| A TypeScript client for your own routes | [rattle-framework-typescript](https://github.com/jtrefry/rattle-framework-typescript), generated from your routes |
| **APIs** | |
| Reading and writing JSON, checked against your types | `Json<T>` in [rattle-framework-axum](https://github.com/jtrefry/rattle-framework-axum), which uses [rattle-framework-json](https://github.com/jtrefry/rattle-framework-json) |
| API keys, each with a name, so your code knows who is calling | `ApiKey` in [rattle-framework-api](https://github.com/jtrefry/rattle-framework-api). A website can use it too, for routes that other programs call |
| OpenAPI documentation, generated from your types | rattle-framework-api, at `/openapi.json`. It requires a key |
| Health and readiness checks | rattle-framework-api, at `/health` and `/ready` |
| Settings from the environment | `Config` and `setting` in rattle-framework-api |
| Calling another JSON API, over `http://` only | `Remote` in rattle-framework-axum |
| **People** | |
| Knowing who is signed in | `Sessions` and `SignedIn` in [rattle-framework-session](https://github.com/jtrefry/rattle-framework-session) |
| Sign-in with a passkey | [rattle-framework-passkey](https://github.com/jtrefry/rattle-framework-passkey) |
| Sign-in with another service | **Planned.** [Needs TLS](plans/tls.md) |
| **Requests** | |
| Paths, queries, forms, cookies | `Path`, `Query`, `Form`, `Cookies` in rattle-framework-axum |
| Blocking requests from other websites (CSRF protection) | On by default in both frameworks |
| Running a check before every request | Put it in the list in front of your routes: `routes! { App, [limit] { ... } }` |
| Calling `https://` addresses | **Experimental.** `Client` in [rattle-framework-tls](https://github.com/jtrefry/rattle-framework-tls). No outside expert has reviewed it yet, so do not rely on it to protect anything |
| Serving `https://` without a proxy | **Experimental.** [`run_https`](https://github.com/jtrefry/rattle-framework-axum#serve-https-without-a-proxy) in rattle-framework-axum, with a certificate that you have or that the next one gets. No outside expert has reviewed it yet, so put a proxy in front of any website that matters |
| Getting and renewing certificates | **Experimental.** `Certificates` in [rattle-framework-certificates](https://github.com/jtrefry/rattle-framework-certificates) gets them from Let's Encrypt while the app runs |
| Putting an app online | [A page with every step](deploy.md), with a proxy or without one |
| A limit on how often somebody may call | [rattle-framework-rate-limit](https://github.com/jtrefry/rattle-framework-rate-limit) |
| Live messages | [rattle-framework-websocket](https://github.com/jtrefry/rattle-framework-websocket) |
| File uploads | `Upload` in [rattle-framework-upload](https://github.com/jtrefry/rattle-framework-upload) |
| **Records and jobs** | |
| Saving data, with several changes saved together or not at all | [rattle-framework-store](https://github.com/jtrefry/rattle-framework-store), together with one of the next two |
| Keeping the data in files | [rattle-framework-store-files](https://github.com/jtrefry/rattle-framework-store-files) |
| Keeping the data in PostgreSQL | [rattle-framework-store-postgres](https://github.com/jtrefry/rattle-framework-store-postgres) |
| Your own SQL queries in PostgreSQL | [rattle-framework-postgres](https://github.com/jtrefry/rattle-framework-postgres) |
| Background jobs | [rattle-framework-jobs](https://github.com/jtrefry/rattle-framework-jobs) |
| **Email, files and payments** | |
| Email, through a mail program such as Postfix | `Mail` and `Message` in [rattle-framework-email](https://github.com/jtrefry/rattle-framework-email). Connecting to an online email service directly is **planned,** and [needs TLS](plans/tls.md) |
| Files in cloud storage, and payments | **Planned.** [Needs TLS](plans/tls.md) |
| **Building blocks** | |
| Hashes, signatures, encryption and key exchanges | [rattle-framework-crypto](https://github.com/jtrefry/rattle-framework-crypto) |
| gzip compression | [rattle-framework-gzip](https://github.com/jtrefry/rattle-framework-gzip) |
| Locks, threads, clocks and random bytes, in versions that cannot panic | [rattle-framework-base](https://github.com/jtrefry/rattle-framework-base). They are also part of rattle-framework-axum |
