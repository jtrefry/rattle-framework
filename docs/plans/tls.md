# Waiting for TLS

TLS is the encryption behind `https://`. Rattle does not support it yet, so an app cannot connect to any address that starts with `https://`. Most online services require that.

This page lists the features that need TLS, and which library each one will be in. We decided on this now so that they will fit in later without changing existing apps. We will not build them until Rattle supports TLS, because we could not test them.

| Feature | Library | Depends on |
|---|---|---|
| Call `https://` addresses | `rattle-framework-http`, through its `Transport` trait | |
| Sign in with another service | `rattle-oauth` | `axum-core`, `rattle-framework-crypto` |
| Send email through a provider | `rattle-framework-email-NAME`, one for each | `rattle-framework-http`, `rattle-framework-json` |
| Keep files in cloud storage | `rattle-files-NAME`, one for each | `rattle-framework-http`, `rattle-framework-json` |
| Take payments | `rattle-payments-NAME`, one for each | `rattle-framework-http`, `rattle-framework-json` |
| A database over a network you do not trust | `rattle-framework-postgres` | |

**Until then:** an app gets HTTPS from a proxy in front of it, such as Caddy or Cloud Run. Keep the database on the same machine or a private network.

**How it will fit:** all of these use the client in `rattle-framework-http`. TLS plugs in at one place, a trait named `Transport`, which stands for any kind of connection. A trial with a stand-in that changes every byte worked for the client. It does not show that a real TLS library will fit, and the server side has not been tried.
