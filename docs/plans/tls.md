# The plan for TLS

TLS is the encryption behind `https://`. This page says how we add it. **All three steps are built, and they are an experiment.** An app can call and serve `https://` addresses with [rattle-framework-tls](https://github.com/jtrefry/rattle-framework-tls), and get its certificates from Let's Encrypt with [rattle-framework-certificates](https://github.com/jtrefry/rattle-framework-certificates). But no outside expert has reviewed them, so do not rely on them to protect anything. Put a proxy such as Caddy in front of any website that matters, and keep a PostgreSQL database on the same machine or a private network.

## The design

We write our own TLS library, `rattle-framework-tls`. An app that adds it can call `https://` addresses, and serve `https://` to its visitors without a proxy.

It is a port of [rustls](https://github.com/rustls/rustls), the best known TLS library in Rust. We translate the parts that we need to Rattle and keep them in our own repos.

## Why it is built this way

**Most apps need it.** You can't take card payments, sign people in with Google or ask an AI service a question without calling an `https://` address. A proxy helps with visitors, but it is one more program to install, set up and update.

**Rattle has no TLS,** and its authors have not said whether it will get it.

**We don't use libraries from other projects.** That is part of [our second goal](../goals.md#2-small-libraries-each-with-one-job). Rattle can call a library that is written in C, but then the proof no longer covers the whole program.

**We don't invent our own TLS.** rustls has been used in production for years, and [a security firm has audited it](https://cure53.de/pentest-report_rustls.pdf). Following its design is much safer than starting from an empty file. The audit does not cover our translation. [Who checks it](#who-checks-it) says what we do about that.

## The steps

Each step is useful without the next one.

| Step | What your app can do then | Status |
|---|---|---|
| 1 | Call `https://` addresses | Built, experimental |
| 2 | Serve `https://` itself, with a certificate that you have | Built, experimental |
| 3 | Get a free certificate from Let's Encrypt, and renew it | Built, experimental, and not tried with Let's Encrypt itself yet |

### Step 1: calls to other servers

This comes first because most of the planned features need it, and because it is the safest place to start. The keys are new for every connection, so there is little to gain from attacking one.

- Add the missing cryptography to `rattle-framework-crypto`. The table below lists it.
- Create `rattle-framework-tls` with the client side of TLS 1.3, including the quantum-safe key exchange.
- Check the server's certificate against the list of trusted authorities that comes with Linux. The call fails if the certificate is for another name, has expired, or was not issued by one of them. A function that skips this check has a name that makes the risk obvious.

**It is done when** it passes its tests, it can call a list of well-known services, and a small app in `tests/together` uses it. It is marked as experimental until an expert from outside the project has reviewed it.

### Step 2: visitors

The server has a private key that stays the same for months. Somebody who finds it out can pretend to be your website, so this step needs the most care.

- Add the server side to `rattle-framework-tls`, and signing with a P-256 key to `rattle-framework-crypto`.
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

## Which version of TLS

We support only TLS 1.3. TLS 1.2 has options that attackers have broken, and the group that maintains TLS [only accepts urgent security fixes for it](https://www.rfc-editor.org/rfc/rfc9851.html). So it will never get a quantum-safe key exchange. Leaving it out also means that there is less code to port and to check.

An app can't call a service that offers only TLS 1.2. We expect few of those to be left by the time Rattle is ready for production. The error says that the other server does not support TLS 1.3.

## The quantum-safe key exchange

Somebody can record encrypted traffic today, and decrypt it in the future with a quantum computer. TLS 1.3 has a key exchange that protects against this, [X25519MLKEM768](https://www.rfc-editor.org/rfc/rfc10024.html). It does two exchanges at once. X25519 has been used for many years, and ML-KEM-768 is made to withstand quantum computers. An attacker has to break both.

Our client offers it first, and our server chooses it whenever the visitor supports it. For other programs there are X25519 and P-256. An app can also be set to refuse every connection that is not quantum-safe.

**Ordinary tests don't show whether it is right.** In 2026, [wolfSSL compared only a part of each message](https://nvd.nist.gov/vuln/detail/CVE-2026-10097) in its ML-KEM-1024, and an attacker could work out the private key. Everything still seemed to work. So each of these has to be checked:

| What has to be true | How we check it |
|---|---|
| It follows the standard, [FIPS 203](https://csrc.nist.gov/pubs/fips/203/final) | The official test values from NIST, and the ML-KEM cases of Wycheproof |
| A message that was changed never gives the real key, and nothing shows that it was refused | We change every byte of a message, one at a time. Each time, the result has to be the other key that the standard asks for. A contract says that the comparison covers the whole message |
| A public key that breaks the rules of the standard is refused | Keys with numbers that are too large, and keys of the wrong length |
| The two parts are in the right order. In this exchange ML-KEM comes first, and in the similar ones it comes second | Connections to OpenSSL and to rustls, as the client and as the server |
| A result of X25519 that is all zeros is refused | The Wycheproof cases that lead to it |
| Every connection has new keys, from the random numbers of Linux | A test that compares the keys of many connections |
| No division, branch or memory address depends on a secret. [A division has given away ML-KEM keys](https://kyberslash.cr.yp.to/) in other libraries | We look at the machine code, and repeat that when the compiler changes |

The checks of the server's part belong to step 2.

## Where the code comes from

Every license here allows us to port the code if we keep the notice. `rattle-framework-crypto` has done this before: its SHA-2, HMAC and PBKDF2 come from RustCrypto.

| Part | We port it from | License | Step |
|---|---|---|---|
| The TLS protocol | [rustls](https://github.com/rustls/rustls) | Apache 2.0, MIT or ISC | 1 and 2 |
| Reading and checking certificates | [webpki](https://github.com/rustls/webpki) | ISC | 1 |
| Deriving keys (HKDF) | [RustCrypto](https://github.com/RustCrypto/KDFs) | Apache 2.0 or MIT | 1 |
| Encryption with ChaCha20-Poly1305 and AES-GCM | [RustCrypto](https://github.com/RustCrypto/AEADs) | Apache 2.0 or MIT | 1 |
| Quantum-safe key exchange with ML-KEM-768 | [libcrux](https://github.com/celabshq/libcrux), whose version is formally verified | Apache 2.0 | 1 |
| SHA-3, which ML-KEM needs | [RustCrypto](https://github.com/RustCrypto/hashes). We have its core already, for Keccak-256 | Apache 2.0 or MIT | 1 |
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
| Does it work with other software? | Connections to OpenSSL and to rustls |
| Does it refuse older versions of TLS? | Connections to an OpenSSL that offers only TLS 1.2. They have to fail |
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

`rattle-framework-http` has a trait named `Transport`, which stands for any kind of connection. `rattle-framework-tls` makes a connection that implements it, and `Client::send_over` accepts an `https://` address only if the connection says that it is secure.

For visitors, `rattle-framework-http` has a trait named `Accept`. `rattle-framework-axum` gives each new connection to it, and gets one back that it can read and write at the same time, which WebSockets need.

`rattle-framework-certificates` proves to Let's Encrypt on port 443 that a name leads to the app ([RFC 8737](https://www.rfc-editor.org/rfc/rfc8737)). The server in `rattle-framework-tls` answers that question before it takes a visitor, so neither the web server nor the app's routes have to know about it.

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

- **Certificates with quantum-safe signatures.** A signature only has to hold while the connection is made, so recorded traffic is not at risk. We add them when public certificate authorities issue them.
- **Checking whether a certificate was revoked.**
- **Certificates that identify the caller.**
- **Sending data before the handshake is finished.** An attacker could send that data a second time.

## If Rattle gets its own TLS

We compare the two. If Rattle's is as good, we use it and retire ours. Because TLS plugs in at `Transport`, an app should have to change very little.
