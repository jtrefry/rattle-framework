# Put your app online

## What has to happen

While you build an app, only your own computer can reach it. To put it online, four things have to be in place:

1. **A server** that always runs: an x86-64 Linux computer with a public address, from any hosting provider.
2. **A name,** such as `example.com`, that leads to that server.
3. **A service** that starts the app with the computer, and starts it again if it ever stops. Linux has systemd for that.
4. **Encryption,** so that the address starts with `https://`. For that, the server needs a certificate for its name. Either a proxy takes care of it, or the app does it itself.

This page goes through them in order. It is written for AI agents as well as for people, and CI follows it step by step on an empty machine.

## What can only the owner do?

An AI agent can do nearly all of the work. **If you are an agent, ask the owner for these things before you start.** Don't guess them, and don't decide them yourself.

| The owner | Why |
|---|---|
| Rents the server and the name | They cost money, and belong to the owner |
| Makes the name lead to the server, with an `A` record in the settings of the domain | It needs the owner's account where the name was bought |
| Opens the ports 80 and 443 in the firewall of the hosting provider | It needs the owner's account there |
| Chooses between [the two ways to encrypt](#who-should-encrypt-the-connections) | It is the owner's risk |
| Accepts the [terms of Let's Encrypt](https://letsencrypt.org/repository/), if the app gets its own certificates | It is an agreement between the owner and Let's Encrypt. An agent shows the link and waits for a yes |

Nobody needs an account at Let's Encrypt.

**Check that the name leads to the server** before you go on. `getent ahosts example.com` shows where it leads. Compare that with the public address that the hosting provider shows, because many servers know only their private one.

- If the domain has an `AAAA` record, which is for IPv6, that one has to lead to the server too. Otherwise the owner deletes it.
- If the domain is at Cloudflare and the app gets its own certificates, the record has to be set to "DNS only". With Cloudflare's own proxy in between, Let's Encrypt can't reach the app.

## Who should encrypt the connections?

| | A proxy, such as [Caddy](https://caddyserver.com) | The app itself |
|---|---|---|
| For | **Any website that matters,** for example one with accounts, personal data or payments | Experiments |
| State | Used by many websites for years | **Experimental.** No outside expert has reviewed [our TLS](plans/tls.md) yet |
| Many connections | Copes with thousands that do nothing | Serves 256 at a time, and one address gets at most half of them |
| Programs on the server | Two | One |
| Certificates | Caddy gets and renews them | The app gets and renews them |

If the owner has no opinion, use the proxy. You can change to the other way later.

## 1. Build the program

In these steps, the app is in the folder `my-app`, its Bazel target is `my_app`, and its name on the internet is `example.com`. Use your own names instead.

If the app is going to encrypt the connections itself, do [that part](#the-app-encrypts-the-connections-itself) first, because it changes the code.

```sh
bazel test //...
bazel build //:my_app
sudo install -D -m 755 bazel-bin/my_app /opt/my-app/my-app
```

The program is a single file. If the server is too small for a build, build it on another x86-64 Linux computer with the same version of Linux, and copy the file over.

Some apps read other files while they run, such as pictures or scripts for the browser. Copy those to `/opt/my-app` as well. The app starts in that folder.

## 2. Write down the secrets

Keys and passwords are in a file that only the administrator can read. They are never in the code or in the repository. An app that was made with `--web` has none at first. If yours still has none, skip this step, and leave out the line with `EnvironmentFile` in the next one.

```sh
sudo install -m 600 /dev/null /etc/my-app.env
```

Put one `NAME=value` in each line. An app that was made with `--api` needs `API_KEYS`. This creates a key for a caller with the name `me`:

```sh
echo "API_KEYS=me:$(openssl rand -hex 32)" | sudo tee /etc/my-app.env > /dev/null
```

Your app may have more, such as the key for its sessions. Look for them in its code.

If you are an agent, tell the owner where the file is. Don't show what is in it.

## 3. Make it a service

Save this as `/etc/systemd/system/my-app.service`:

```ini
[Unit]
Description=my-app
Wants=network-online.target
After=network-online.target

[Service]
ExecStart=/opt/my-app/my-app
WorkingDirectory=/opt/my-app
Environment=PORT=8080
Environment=DATA_DIR=/var/lib/my-app/data
EnvironmentFile=/etc/my-app.env
# The app runs as a user of its own, who can write only in /var/lib/my-app.
DynamicUser=yes
StateDirectory=my-app
StateDirectoryMode=0700
Restart=always
RestartSec=1

[Install]
WantedBy=multi-user.target
```

systemd creates the folder `/var/lib/my-app`, and keeps it when you install a new version of the app. So everything that has to last belongs there. `DATA_DIR` is the setting for that in an app that was made with `--web --api`.

Start it, and look at its log:

```sh
sudo systemctl daemon-reload
sudo systemctl enable my-app
sudo systemctl restart my-app
sudo journalctl -u my-app -n 20 --no-pager
```

The log says `listening on http://127.0.0.1:8080`. That address works only on the server itself, which is right: nobody should get in without encryption.

## 4. Encrypt the connections

Do one of these two. If the app has sign-in with passkeys, also give `Passkeys::new` the address that people will use, `https://example.com`.

### A proxy encrypts the connections

[Install Caddy](https://caddyserver.com/docs/install) from the packages of the Caddy project, as that page shows. Ubuntu 24.04 has a package of its own, but that one is from 2022. Then save this as `/etc/caddy/Caddyfile`:

```
example.com {
	reverse_proxy localhost:8080
}
```

```sh
sudo systemctl reload caddy
```

Caddy gets a certificate for `example.com` by itself, renews it, and passes the requests on to the app.

From now on, every request reaches the app from the same address, that of the proxy. If the app uses [rattle-framework-rate-limit](https://github.com/jtrefry/rattle-framework-rate-limit), call `proxy` there, as its README explains. Otherwise all visitors share one limit.

### The app encrypts the connections itself

**Ask the owner first** whether they accept the [terms of Let's Encrypt](https://letsencrypt.org/repository/). The code below says that they do.

Add the library. It brings everything that it needs:

```sh
python3 libs/rattle-framework/scripts/app.py add certificates
```

Then change `src/main.rt`. This function is the same in every app. Put in the folder of your own app:

```rust
use std::env;
use std::path::PathBuf;

use certificates::{Authority, Certificates, Terms};

/// The app gets these itself, and renews them. With CERTIFICATES=test they come from
/// the test server of Let's Encrypt, and no browser trusts them.
fn own_certificates(website: &str) -> Certificates {
    let authority = match env::var("CERTIFICATES").as_deref() {
        Ok("test") => Authority::lets_encrypt_for_tests(Terms::Accepted),
        _ => Authority::lets_encrypt(Terms::Accepted),
    };
    let folder = PathBuf::from("/var/lib/my-app/certificates");
    Certificates { names: vec![website.to_string()], folder, authority }
}
```

The function `start` comes after it. With the setting `WEBSITE`, the app serves `https://` on port 443, and sends visitors of port 80 there. Without it, nothing changes, so you can still run the app on your own computer.

In an app that was made with `--web`, call it in `main` with `axum::exit(start())`:

```rust
use std::io;

use axum::{FromForm, Https, Query, ServeConfig, Stop};

fn start() -> io::Result<()> {
    // This comes first, because the certificates have a thread of their own.
    let stop = Stop::on_signals()?;
    let app = App {};
    let website = env::var("WEBSITE").unwrap_or_default();
    if website.is_empty() {
        let port = env::var("PORT").ok().and_then(|text| text.parse::<u16>().ok()).unwrap_or(3000);
        return axum::run_until(stop, app, ([127, 0, 0, 1], port).into(), ServeConfig::new());
    }
    let server = own_certificates(&website).start()?;
    axum::run_https_until(stop, app, Https::new(&website, server), ServeConfig::new())
}
```

In an app that was made with `--api`, it replaces the call of `api::run`:

```rust
use axum::{Https, Json, Stop};
use api::{routes, setting, Api, ApiKey, Config};

fn start() -> io::Result<()> {
    // This comes first, because the certificates have a thread of their own.
    let stop = Stop::on_signals()?;
    let config = Arc::new(Config::from_env()?);
    let (address, serve) = (config.address(), config.serve());
    let app = App { config };
    let website = setting("WEBSITE", "");
    if website.is_empty() {
        return axum::run_until(stop, app, address, serve);
    }
    let server = own_certificates(&website).start()?;
    axum::run_https_until(stop, app, Https::new(&website, server), serve)
}
```

An app with both is like the second one, with a store in its `App`. All three are complete programs in [tests/online](../tests/online): [web.rt](../tests/online/web.rt), [api.rt](../tests/online/api.rt) and [both.rt](../tests/online/both.rt).

Build and install the program as in step 1. Then add these lines to the service, below `[Service]`:

```ini
Environment=WEBSITE=example.com
# The ports 80 and 443 are only for programs with this permission.
AmbientCapabilities=CAP_NET_BIND_SERVICE
# Delete this line when everything works.
Environment=CERTIFICATES=test
```

**Start with the test server of Let's Encrypt,** as the last line says. The real one allows only five failed checks of a name in an hour. Start the app again, as in step 3, and wait for this line in the log. It usually takes a few seconds:

```
certificates: example.com has a new certificate for 89 days, from acme-staging-v02.api.letsencrypt.org
```

If there is another message, [the README of rattle-framework-certificates](https://github.com/jtrefry/rattle-framework-certificates#if-something-goes-wrong) explains it. Most often, the name doesn't lead to the server, or the firewall is closed.

When the line is there, delete `Environment=CERTIFICATES=test` from the service, and start the app once more with all commands of step 3. Without the first one, systemd would go on with the old settings. The same line appears again, now with `acme-v02` in place of `acme-staging-v02`, and this certificate is one that browsers trust.

## 5. Check that it works

Run these on another computer, because only from outside can you see whether the firewall is open. If you are an agent without one, run them on the server, and ask the owner to open the website on a phone.

| Command | The right answer |
|---|---|
| `curl -sI http://example.com/` | A status of `308`, and `Location: https://example.com/` |
| `curl -sS -o /dev/null -w '%{http_code}\n' https://example.com/` | `200` for a website. An API has no page there, so use `/health` |

The second command also checks the certificate. Never add `-k`, which would turn that check off.

## 6. Install a new version

```sh
bazel test //...
bazel build //:my_app
sudo install -D -m 755 bazel-bin/my_app /opt/my-app/my-app
sudo systemctl restart my-app
```

The data and the certificates stay in `/var/lib/my-app`. Don't delete that folder. Let's Encrypt gives out only five certificates for the same name in a week.

## What should an agent tell the owner at the end?

- The address of the website, and what you saw when you checked it.
- Which routes are `public`, and why.
- Who encrypts the connections. If it is the app itself, say that this is experimental, and that no outside expert has reviewed it.
- Rattle is a research preview. Anthropic says that it should not be used in production.
- Where the secrets are, without showing them.
- That `/var/lib/my-app` needs a backup if the app keeps data there, and that you have not set one up, if that is so.
- That nobody sends a message if a certificate can't be renewed. A service that checks the website from outside notices it.
