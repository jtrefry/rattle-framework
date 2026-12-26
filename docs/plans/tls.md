# Waiting for TLS

Rattle has no TLS, so nothing here can open an `https://` connection. These features are designed so that they fit later. They are not built yet, and should not be until TLS arrives.

| Feature | The library it would be | What it is built on |
|---|---|---|
| Call `https://` addresses | `rattle-http`, through its `Transport` trait | |
| Sign in with another service | `rattle-oauth` | `axum-core`, `rattle-crypto` |
| Send email through a provider | `rattle-email-NAME`, one for each | `rattle-http`, `rattle-json` |
| Keep files in cloud storage | `rattle-files-NAME`, one for each | `rattle-http`, `rattle-json` |
| Take payments | `rattle-payments-NAME`, one for each | `rattle-http`, `rattle-json` |
| A database over a network you do not trust | `rattle-postgres` | |

**Until then:** an app gets HTTPS from a proxy in front of it, such as Caddy or Cloud Run. Keep the database on the same machine or a private network.

**How it will fit:** all of these use the client in `rattle-http`. TLS plugs in at one place, a trait named `Transport`, which stands for any kind of connection. A trial with a stand-in that changes every byte worked for the client. It does not show that a real TLS library will fit, and the server side has not been tried.
