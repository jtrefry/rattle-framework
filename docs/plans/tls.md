# The plan for TLS

TLS is the encryption behind `https://`. This page says how we will add it. **None of it works yet.** Until it does, put a proxy such as Caddy in front of your app to serve `https://`, and keep a PostgreSQL database on the same machine or a private network.

## The design

We will write our own TLS library, `rattle-framework-tls`. An app that adds it can call `https://` addresses, and can serve `https://` to its visitors without a proxy.

It will be a port of [rustls](https://github.com/rustls/rustls), the best known TLS library in Rust. We translate the parts that we need to Rattle and keep them in our own repos.

## Why it is built this way

**Most apps need it.** You can't take card payments, sign people in with Google or ask an AI service a question without calling an `https://` address. A proxy helps with visitors, but it is one more program to install, set up and update.

**Rattle has no TLS,** and its authors have not said whether it will get it.

**We don't use libraries from other projects.** That is part of [our second goal](../goals.md#2-small-libraries-each-with-one-job). Rattle can call a library that is written in C, but then the proof no longer covers the whole program.

**We don't invent our own TLS.** rustls has been used in production for years, and [a security firm has audited it](https://cure53.de/pentest-report_rustls.pdf). Following its design is much safer than starting from an empty file. The audit does not cover our translation. [Who checks it](#who-checks-it) says what we do about that.

## The steps

Each step is useful without the next one.

| Step | What your app can do then | Status |
|---|---|---|
| 1 | Call `https://` addresses | Planned |
| 2 | Serve `https://` itself, with a certificate that you have | Planned |
| 3 | Get a free certificate from Let's Encrypt, and renew it | Planned |

### Step 1: calls to other servers

This comes first because most of the planned features need it, and because it is the safest place to start. The keys are new for every connection, so there is little to gain from attacking one.

- Add the missing cryptography to `rattle-framework-crypto`. The table below lists it.
- Create `rattle-framework-tls` with the client side of TLS 1.2 and 1.3.
- Check the server's certificate against the list of trusted authorities that comes with Linux. The call fails if the certificate is for another name, has expired, or was not issued by one of them. A function that skips this check has a name that makes the risk obvious.

**It is done when** it passes its tests, it can call a list of well-known services, and a small app in `tests/together` uses it. It is marked as experimental until an expert from outside the project has reviewed it.

### Step 2: visitors

The server has a private key that stays the same for months. Somebody who finds it out can pretend to be your website, so this step needs the most care.

- Add the server side of both versions to `rattle-framework-tls`, and signing with a P-256 key to `rattle-framework-crypto`.
- Let `rattle-framework-axum` accept encrypted connections. It must not depend on `rattle-framework-tls`, because an app behind a proxy should not contain it.
- Send visitors who use `http://` to the `https://` address.
- Look at the machine code that handles the private key, and check that neither a branch nor a memory address depends on the key.

**It is done when** current browsers and the OpenSSL client can connect, and WebSockets work. Until an expert from outside the project has reviewed it, it is marked as experimental, and we recommend a proxy for any website that matters.

### Step 3: certificates

Without this step, many people would still choose Caddy, because it gets certificates by itself.

- Create `rattle-framework-certificates`, which asks Let's Encrypt for a certificate and renews it before it expires. It calls an `https://` address, so it needs step 1.
- Use the new certificate without restarting the server.
- Keep the old certificate and write to the log if a renewal fails.

**It is done when** it works with the test server of Let's Encrypt, and a renewal in a running app does not interrupt its visitors.

## Which versions of TLS

We support TLS 1.2 and TLS 1.3, as rustls does. Many services still use 1.2, and an app has to be able to call them. If both sides support 1.3, they use it.

TLS 1.2 has some old options that attackers have broken, such as encryption in CBC mode, key exchange with RSA, compression and renegotiation. rustls leaves them out, and so do we. A server that offers only those options can't be called. We also leave out TLS 1.0 and 1.1, for the same reason.

## Where the code comes from

Every license here allows us to port the code if we keep the notice. `rattle-framework-crypto` has done this before: its SHA-2, HMAC and PBKDF2 come from RustCrypto.

| Part | We port it from | License | Step |
|---|---|---|---|
| The TLS protocol | [rustls](https://github.com/rustls/rustls) | Apache 2.0, MIT or ISC | 1 and 2 |
| Reading and checking certificates | [webpki](https://github.com/rustls/webpki) | ISC | 1 |
| Deriving keys (HKDF) | [RustCrypto](https://github.com/RustCrypto/KDFs) | Apache 2.0 or MIT | 1 |
| Encryption with ChaCha20-Poly1305 and AES-GCM | [RustCrypto](https://github.com/RustCrypto/AEADs) | Apache 2.0 or MIT | 1 |
| Key exchange with X25519 and P-256 | [fiat-crypto](https://github.com/mit-plv/fiat-crypto), for the arithmetic | MIT, Apache 2.0 or BSD | 1 |
| Checking RSA signatures | [RustCrypto](https://github.com/RustCrypto/RSA) | Apache 2.0 or MIT | 1 |
| Checking P-384 signatures | [RustCrypto](https://github.com/RustCrypto/elliptic-curves) | Apache 2.0 or MIT | 1 |
| Signing with P-256 | [fiat-crypto](https://github.com/mit-plv/fiat-crypto), for the arithmetic | MIT, Apache 2.0 or BSD | 2 |

rustls does not contain any cryptography itself. It uses other libraries for that, and they are mostly C and assembly, which we can't port. That is why this table has more than one source. We check P-256 signatures already, for passkeys.

**AES will be slow at first.** Processors have instructions for AES, but [Rattle does not let a program use them](https://github.com/anthropics/rattle/blob/main/rattle/logic/assembly/README.md) yet. We still need it: TLS 1.3 requires it, and some servers offer nothing else. Our client asks for ChaCha20 first.

**We have to follow the originals.** When rustls or one of the others fixes a security problem, our port may have the same one. Each library's `NOTICE` says which version the code came from. Before step 1 is published, a job will look for new security advisories every day and open an issue.

## What is proven, and what is tested

| Question | How we answer it |
|---|---|
| Can a server or a visitor crash the app with bad data? | The compiler proves that this can't cause a panic, as in all of our libraries |
| Does the cryptography give the right answers? | Official test values, Google's [Wycheproof](https://github.com/C2SP/wycheproof) cases, and comparisons with OpenSSL |
| Does it work with other software? | Connections to OpenSSL and to rustls, with both versions of TLS |
| Can an attacker make both sides use the older version? | Tests that change the messages on the way. The connection has to fail |
| Does it refuse a bad certificate? | One test for each rule, with a certificate that breaks only that rule |
| Would the tests notice a mistake? | We put mistakes in on purpose, and a test has to fail each time |
| Can somebody learn a key by measuring how long things take? | **We can't prove this.** Rattle [makes no promises about timing](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL.md). We write the code to avoid it, and look at the machine code of the parts that use a key |

The tests use OpenSSL and rustls, but an app never contains them.

## Who checks it

Companies pay security firms to review code like this. This is a free, open source project, and its plan does not depend on a paid review.

- **We say what has not been reviewed.** The README of `rattle-framework-tls` says so at the top, and the library is marked as experimental. Rattle itself is a research preview that should not be used in production, so this is true of everything here.
- **We prove more than usual.** Where we can, a contract says what the right answer is, and not only that the code can't panic. The checks of a certificate come first, because a mistake there lets somebody pretend to be another website.
- **We try to break it.** Before we publish a step, AI agents that did not write the code look for mistakes in it. Each mistake they find gets a test. This finds real problems, but it does not replace an expert.
- **We make it easy for an expert to help.** The README says which files matter most, and how to report a problem in private. A review by a volunteer counts as much as a paid one.

## How it fits together

`rattle-framework-http` is ready for step 1. It has a trait named `Transport`, which stands for any kind of connection, and `Client::send_over` already accepts an `https://` address if the connection says that it is secure. The trait is tested with a stand-in, not with real TLS.

The server is not ready for step 2. It accepts only plain connections today, and WebSockets have to read and write at the same time. We will try that out before we write the server side.

| New library | Depends on |
|---|---|
| `rattle-framework-tls` | `rattle-framework-http`, `rattle-framework-crypto`, `rattle-framework-base` |
| `rattle-framework-certificates` | `rattle-framework-tls`, `rattle-framework-http`, `rattle-framework-json`, `rattle-framework-crypto`, `rattle-framework-base` |

Each one is added to [the map](../dependencies.md) when we create it.

## Which features need it

We decided where each of these goes now, so that they fit in later without changing existing apps. All of them need step 1, and none of them is built yet.

| Feature | Library | Depends on |
|---|---|---|
| Sign in with another service | `rattle-framework-oauth` | `axum-core`, `rattle-framework-crypto` |
| Send email through a provider | `rattle-framework-email-NAME`, one for each | `rattle-framework-http`, `rattle-framework-json` |
| Keep files in cloud storage | `rattle-framework-files-NAME`, one for each | `rattle-framework-http`, `rattle-framework-json` |
| Take payments | `rattle-framework-payments-NAME`, one for each | `rattle-framework-http`, `rattle-framework-json` |
| Use a database over a network that you do not trust | `rattle-framework-postgres` | |

## What we leave out at first

- **Checking whether a certificate was revoked.**
- **Certificates that identify the caller.**
- **Sending data before the handshake is finished.** An attacker could send that data a second time.

## If Rattle gets its own TLS

We compare the two. If Rattle's is as good, we use it and retire ours. Because TLS plugs in at `Transport`, an app should have to change very little.
