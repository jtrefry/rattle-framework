# What you can use, and where it is

Look here before you write something yourself. "Today" is what works on `main` now. "Moving to" is the library it is going to, as [the plan](plan.md) describes. A row with nothing under "Today" is planned.

| You need | Today | Moving to |
|---|---|---|
| **Pages** | | |
| Server-rendered HTML, escaped as it is built | `Html` in [rattle-web](https://github.com/jtrefry/rattle-web) | [rattle-html](https://github.com/jtrefry/rattle-html) |
| Pages sent in parts | `HtmlStream` in rattle-web | |
| CSS, images and scripts, with long caching | `Assets` in rattle-web | |
| Links and forms without a full page load | `rattle.js` in rattle-web | |
| Interactive parts in a page | `page.island` in rattle-web | |
| Security headers | On by default in rattle-web | |
| A typed client for the browser | `typescript` in rattle-web | [rattle-typescript](https://github.com/jtrefry/rattle-typescript) |
| **APIs** | | |
| JSON in and out, checked against your types | `Json<T>` in [rattle-axum](https://github.com/jtrefry/rattle-axum), over [rattle-json](https://github.com/jtrefry/rattle-json) | |
| API keys on every route that is not public | [rattle-tiny-api](https://github.com/jtrefry/rattle-tiny-api) | |
| OpenAPI from your types | rattle-tiny-api, at `/openapi.json` | |
| Health and readiness checks | rattle-tiny-api, at `/health` and `/ready` | |
| Calls to another JSON API, over plain HTTP | `Remote` in rattle-axum | |
| **People** | | |
| Who is signed in | `Sessions` and `SignedIn` in rattle-web | [rattle-session](https://github.com/jtrefry/rattle-session) |
| Sign-in with a passkey | `Passkeys` in rattle-web | [rattle-passkey](https://github.com/jtrefry/rattle-passkey) |
| Sign-in with another service | | [Waits for TLS](plans/tls.md) |
| **Requests** | | |
| Paths, queries, forms, cookies | `Path`, `Query`, `Form`, `Cookies` in rattle-axum | |
| Requests from other sites refused | On by default in rattle-web. An API with keys does not need it, since a browser never sends the key by itself | |
| Live messages | `WebSocketUpgrade` in rattle-axum | [rattle-websocket](https://github.com/jtrefry/rattle-websocket) |
| A limit on how often somebody may call | | [rattle-rate-limit](https://github.com/jtrefry/rattle-rate-limit) |
| Files sent by a form | | [rattle-upload](https://github.com/jtrefry/rattle-upload) |
| **Records and jobs** | | |
| Records in files | `Store` in rattle-tiny-api | [rattle-store](https://github.com/jtrefry/rattle-store), [rattle-store-files](https://github.com/jtrefry/rattle-store-files) |
| Records in PostgreSQL | `Store` in rattle-tiny-api, with `PGHOST` set | [rattle-store](https://github.com/jtrefry/rattle-store), [rattle-store-postgres](https://github.com/jtrefry/rattle-store-postgres) |
| Any SQL | [rattle-postgres](https://github.com/jtrefry/rattle-postgres) | |
| Work to do later | | [rattle-jobs](https://github.com/jtrefry/rattle-jobs) |
| **Messages and money** | | |
| Email | | [rattle-email](https://github.com/jtrefry/rattle-email). Sending through a provider [waits for TLS](plans/tls.md) |
| Files in cloud storage, payments | | [Waits for TLS](plans/tls.md) |
| **Parts** | | |
| Hashes, HMAC, signatures | [rattle-crypto](https://github.com/jtrefry/rattle-crypto) | |
| gzip | [rattle-gzip](https://github.com/jtrefry/rattle-gzip) | |
| Locks, threads, time, random bytes that cannot panic | rattle-axum and [rattle-http](https://github.com/jtrefry/rattle-http) | [rattle-base](https://github.com/jtrefry/rattle-base) |
