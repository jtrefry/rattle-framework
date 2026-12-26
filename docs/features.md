# What you can use, and where it is

Look here before you write something yourself. In an app that [app.py](start.md) made, `app.py add NAME` brings a library in, with all that it needs.

A row with **Planned** has no code yet. Do not tell anybody that it can be used.

| You need | Use |
|---|---|
| **Pages** | |
| Server-rendered HTML, escaped as it is built | `Html` in [rattle-html](https://github.com/jtrefry/rattle-html). `rattle-web` has it too, and `Page` sends it |
| Pages sent in parts | `HtmlStream` in [rattle-web](https://github.com/jtrefry/rattle-web) |
| CSS, images and scripts, with long caching | `Assets` in rattle-web |
| Links and forms without a full page load | `rattle.js` in rattle-web |
| Interactive parts in a page | `page.island` in rattle-web |
| Security headers | On by default in rattle-web |
| A typed client for the browser | [rattle-typescript](https://github.com/jtrefry/rattle-typescript), from your routes and types |
| **APIs** | |
| JSON in and out, checked against your types | `Json<T>` in [rattle-axum](https://github.com/jtrefry/rattle-axum), over [rattle-json](https://github.com/jtrefry/rattle-json) |
| API keys, and whose key it is | `ApiKey` in [rattle-tiny-api](https://github.com/jtrefry/rattle-tiny-api). A site on rattle-web can use it for a few routes too |
| OpenAPI from your types | rattle-tiny-api, at `/openapi.json` for whoever has a key |
| Health and readiness checks | rattle-tiny-api, at `/health` and `/ready` |
| Settings from the environment | `Config` and `setting` in rattle-tiny-api |
| Calls to another JSON API, over plain HTTP | `Remote` in rattle-axum |
| **People** | |
| Who is signed in | `Sessions` and `SignedIn` in [rattle-session](https://github.com/jtrefry/rattle-session) |
| Sign-in with a passkey | [rattle-passkey](https://github.com/jtrefry/rattle-passkey) |
| Sign-in with another service | **Planned.** [Waits for TLS](plans/tls.md) |
| **Requests** | |
| Paths, queries, forms, cookies | `Path`, `Query`, `Form`, `Cookies` in rattle-axum |
| Requests from other sites refused | On by default in both frameworks |
| A check before every request | A list in front of the routes: `routes! { App, [limit] { ... } }` |
| A limit on how often somebody may call | [rattle-rate-limit](https://github.com/jtrefry/rattle-rate-limit) |
| Live messages | [rattle-websocket](https://github.com/jtrefry/rattle-websocket) |
| Files sent by a form | **Planned:** [rattle-upload](https://github.com/jtrefry/rattle-upload) |
| **Records and jobs** | |
| Records, and changes to several at once or none | [rattle-store](https://github.com/jtrefry/rattle-store), with one of the next two |
| Records in files | [rattle-store-files](https://github.com/jtrefry/rattle-store-files) |
| Records in PostgreSQL | [rattle-store-postgres](https://github.com/jtrefry/rattle-store-postgres) |
| Any SQL | [rattle-postgres](https://github.com/jtrefry/rattle-postgres) |
| Work to do later | [rattle-jobs](https://github.com/jtrefry/rattle-jobs) |
| **Messages and money** | |
| Email | **Planned:** [rattle-email](https://github.com/jtrefry/rattle-email). Sending through a provider [waits for TLS](plans/tls.md) |
| Files in cloud storage, payments | **Planned.** [Waits for TLS](plans/tls.md) |
| **Parts** | |
| Hashes, HMAC, signatures | [rattle-crypto](https://github.com/jtrefry/rattle-crypto) |
| gzip | [rattle-gzip](https://github.com/jtrefry/rattle-gzip) |
| Locks, threads, time, random bytes that cannot panic | [rattle-base](https://github.com/jtrefry/rattle-base). rattle-axum has them too |
