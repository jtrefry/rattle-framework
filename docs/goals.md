# The goals

`rattle-web`, `rattle-tiny-api` and every library under them are built toward these goals. Read them before you change anything in any of the repos. If a change works against one, stop and raise it first.

## 1. Secure first

The safe way is the easy way. An unsafe choice needs a call with its own name, so that a search finds every one. What the compiler can check, it checks: a route that nobody guards does not build.

## 2. Small libraries, each with one job

This keeps apps secure, small and efficient. An app that sends email must not carry a PostgreSQL client. So each database, each provider and each kind of storage is a library of its own, and an app takes only what it uses.

Fast comes from the same place. Do work once, when the app is built or when it starts, and not on every request. Copy little.

The same goes for a new feature: put it in the library whose job it is. If there is none, ask whether it needs a new one.

## 3. Two frameworks, one set of libraries

`rattle-web` is for pages. `rattle-tiny-api` is for APIs. An app uses either, or both in one server. Neither sits under the other, so an API does not carry what only pages need.

## 4. Everything a typical app needs

Sign-in, sessions, records, jobs, email, uploads, live updates: each in the library where it belongs. [Rattle Trail](https://github.com/jtrefry/rattle-trail) is the showcase, not the yardstick. A feature is not left out, or taken out, because the game does not use it.

## 5. AI first, and plain for people

One way to do each thing. Types wherever data comes in or goes out. Errors that say what to fix. Standard [SOLID](https://en.wikipedia.org/wiki/SOLID) design, which helps an AI agent as much as a person.

## 6. All of it testable, and proved never to panic

Every library can be tested without a network, a database or a clock that somebody must wait for. The compiler proves that no library can panic, with no exceptions outside tests.

## 7. Nothing that needs TLS is built yet

Rattle has no TLS. What needs it is [designed and written down](plans/tls.md), so that it fits when TLS arrives, and is not built before.

---

How the libraries fit together is in [dependencies.md](dependencies.md). What happens next is in [plan.md](plan.md).
