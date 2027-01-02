# The goals

## The design

There are two frameworks: [rattle-framework-web](https://github.com/jtrefry/rattle-framework-web) for websites and [rattle-framework-api](https://github.com/jtrefry/rattle-framework-api) for JSON APIs. Both are built from the same set of small libraries. Each library does one job, such as sessions, email or PostgreSQL, and you add only the ones your app needs.

## Why it is built this way

An AI agent can write an application faster than a person can read it, and the most serious mistakes are often omissions. You can read every line of a handler and still not notice that it never asks who is calling.

So these frameworks let the compiler look for those mistakes. [Rattle](https://github.com/anthropics/rattle) can prove that a program never crashes from a coding mistake, and the frameworks use its type system to make sure that every route identifies its caller, unless the route is marked `public`.

Building with AI also costs money, first for the tokens that write an app and then for hosting it. The libraries here are already built and tested, so an agent doesn't have to write sign-in or data storage again for every app. Rattle compiles to machine code, which can lower the cost of hosting.

An app includes only the libraries it uses. That keeps it small, and leaves less code to review and less to attack.

The seven goals below follow from this. Please read them before you change any of these repos. If your change conflicts with a goal, stop and ask first.

## 1. Security first

**Why:** a protection that you have to remember will be forgotten sooner or later.

**What it means:** apps are secure by default.

- Every route requires the caller to sign in or send an API key, unless you mark the route `public`. If you forget, the app does not compile.
- Text is escaped when it is added to a page, so a visitor cannot inject HTML or scripts.
- If a page on another website tries to change something in your app, the request is refused.

Sometimes there is a good reason to turn a protection off. The function or setting that does it has a name that makes the risk obvious. For example, `Html::trusted` adds HTML without escaping it, and `allow_cleartext` lets a database password be sent unencrypted. When you review an app, search the code for those names to find the places that need a closer look.

## 2. Small libraries, each with one job

**Why:** an app that sends email should not also contain a PostgreSQL client. Unused code makes a program bigger, slower to build, and easier to attack.

**What it means:** every database, every outside service and every kind of storage has its own library. When you add a feature, put it in the library that already does that job. If there isn't one, consider creating a new library.

**No external dependencies.** The libraries depend only on Rattle and on each other, so adding one never makes your app depend on somebody else's project. If another project has already solved a problem well, we can port its code to Rattle. Then we keep its notice, and the code is ours to test and to look after.

Apps should also run fast. Do expensive work once, when the app is built or when it starts, instead of on every request.

## 3. Two frameworks that share the same libraries

**Why:** an API does not need the code that builds web pages, and a website does not need OpenAPI. But both need the same server, the same JSON code and the same security.

**What it means:** neither framework depends on the other. Use either one, or both in the same server. Anything they both need goes into a shared library.

## 4. Everything a typical app needs

**Why:** if a common feature is missing, every app has to write its own version, and each version can have its own bugs.

**What it means:** sign-in, sessions, data storage, background jobs, email, file uploads and live updates each have a library here, or will have one. [Rattle Trail](https://github.com/jtrefry/rattle-trail), a multiplayer game, shows what the frameworks can do, but it does not decide what belongs in them. A feature that many apps need belongs here even if the game never uses it.

## 5. Built for AI agents, and easy for people to read

**Why:** agents will write most of the code that uses these libraries, but people still have to read it and trust it.

**What it means:** the same things help both.

- There is one clear way to do each thing.
- Data has a type wherever it enters or leaves the app.
- Error messages explain how to fix the problem.
- The code follows standard [SOLID](https://en.wikipedia.org/wiki/SOLID) design principles.
- The documentation explains the design first, then the reasons, then the details, in plain language.

## 6. Easy to test, and proven never to panic

**Why:** a panic is what Rattle calls a crash caused by a mistake in the code, such as reading past the end of a list. In a server, one panic can take the whole app down.

**What it means:** the compiler proves that no library here can panic. Only test code is exempt. You can also test every library without a network, without a real database, and without waiting for a timer.

The proof does not cover everything. A program can still run out of memory, and a proof that code cannot panic does not show that it does the right thing. That is what the tests are for.

## 7. An app can use `https://` by itself

**Why:** most online services can only be called over `https://`. Without it, an app can't take card payments or send email through an online provider. Visitors need it too, and otherwise that takes a second program, such as Caddy, in front of the app.

**What it means:** we build TLS, the encryption behind `https://`, as a library of our own, because Rattle does not have it. Calling other servers, serving visitors and getting certificates work already, as an experiment. [The plan](plans/tls.md) lists the steps, and says how each one is tested. A proxy will still be a good choice for some apps, but no app should need one.

---

Next: [how the libraries fit together](dependencies.md), and [the plan](plan.md) for what comes next.
