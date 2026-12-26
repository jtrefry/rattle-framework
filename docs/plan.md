# The plan, up to 1.0

What each library is for, and what it is built on, is in [dependencies.md](dependencies.md). What works today is in [features.md](features.md). This page has the designs behind them, the order of work, and what a trial showed.

- [The designs](#the-designs)
- [How an app will get its libraries](#how-an-app-will-get-its-libraries)
- [Order of work](#order-of-work)
- [What the trial showed](#what-the-trial-showed)
- [Waiting for TLS](plans/tls.md)

## The designs

These must be right before 1.0, because apps and libraries will be built on them. Each was built and tested in a [trial](#what-the-trial-showed), unless it says otherwise.

### Who is calling

A route that is not `public` needs a handler whose first argument is a `Caller`. API keys become one, just like a signed-in person:

```rust
fn page(SignedIn(me): SignedIn<Account>) -> Page
fn count(ApiKey(who): ApiKey, Path(id): Path<String>) -> Result<Json<Count>, HttpError>
```

The special `keyed` rule goes away, so one route table can hold both. A `Caller` also says how it signs in, for OpenAPI. A handler with no `Caller` does not compile.

**An API must not tell strangers which routes it has.** Today, a caller with no key gets `401` for everything. Checked only in the handler, a wrong method or an unknown path would answer `405` or `404` instead. So `tiny_api::routes!` calls `call.hide_routes()` when there is no valid key, and then those answer `401` too, with the same text as today. An app with pages does not hide its routes.

### Checks before every request

A flat list, run in order. The first refusal is the answer:

```rust
routes! { App, [axum::refuse_cross_site, rate_limit::limit] { ... } }
```

The short form without a list keeps `refuse_cross_site`. `web::routes!` keeps its security headers. The checks are not nested: Rattle limits how deep generic types may go, and code that is nested too deeply can stop at run time even when it is proved.

### Openings in the core

- **Take over a connection:** `Line` and `Counted` become public, which is all that WebSockets needed.
- **Another kind of connection:** the `Transport` trait in `rattle-http`, with `Client::send_over`. TLS goes here.
- **The list of routes:** `rattle-typescript` and OpenAPI take `&Api`, not a server.
- **Errors:** `HttpError: From<io::Error>`. A name that cannot be used answers `400`. Anything else answers `500` and goes to the log, and the caller sees no details. Still to add: `503` when `change` gives up.

### Pages

`Html` lives in `rattle-html`, so email can use it without a server. Because a type and a trait can only be joined where one of them lives, `rattle-web` cannot turn `Html` itself into a response. Handlers return `Page(html)`, as they already return `Json(value)`. `page.island(...)` comes from the trait `web::Islands`.

### A route that captures too little

Today every server builds a description of its whole API at start, only to catch a `Path` that wants more than its route captures. The compiler can catch it, with an error that names the problem (`the_path_captures_too_little_for_its_handler`). Apps that publish no API description then stop carrying one: 26% less code in an app with 12 record types.

### The store

```rust
pub trait Storage {
    fn load(&self, key: &Key) -> io::Result<Option<String>>;
    fn list(&self, folder: &Folder, after: &str, limit: usize) -> io::Result<Vec<(String, String)>>;
    fn save(&self, read: &[(Key, Option<String>)], writes: &[(Key, Option<String>)]) -> io::Result<bool>;
}
```

A new kind of storage implements these three and runs `store::check` in a test. The app uses `Store<Files>` or `Store<Postgres>`, chosen when it is built. That is why it carries only one.

```rust
let key = Folder::root().folder("notes")?.folder(&me)?.key(&id)?;
app.store.change(|change| {
    if change.get::<Note>(&key)?.is_none() {
        jobs::add(change, now, "new-note", &id)?;
    }
    change.put(&key, &note)
})?;
```

- **All or nothing.** `save` writes only if every record that was read still has the same content. If one has changed, the code runs again after a short random wait, up to 50 times. So the code inside may only read and write records.
- **No version numbers.** The content is compared, so today's files and today's PostgreSQL table work as they are.
- **An error is checked too.** Before `change` returns an error, it makes sure the records it was based on were all there at one moment.
- **Writes only inside `change`,** and there is no `list` there. Nobody can decide from a list that somebody else is adding to.
- **Folders** separate owners and kinds. `ana` never sees records of `ana-b`, which today's `list("ana-", ...)` does.
- **Tests use `Store::memory()`,** which works for any storage type. An app cannot swap the type itself in a test, because Rattle allows only `cfg(test)` and not `cfg(not(test))`.
- **`list` returns the records,** not only their names. Today 100 notes take 101 reads.
- **Files:** one record is saved by moving a finished file into place. Several are first written to `save.plan`, and whoever opens the folder next finishes it. On opening, every folder is made safe from a power cut before anybody reads it. One program per folder.
- **PostgreSQL:** a lock for each key, in sorted order, inside one transaction. Never send a save again after its commit was sent: it may have happened. Listing uses an index on `id COLLATE "C"`.
- **To add:** several connections in `rattle-store-postgres`. The trial used one for each store.

Two limits to document. An old program and a new one must not write to the same records at once, because the old one takes no locks. And before going back to an old program after a crash, start the new one once, so that no `save.plan` is left.

### Jobs

A job is added in the same `change` as its records, so there is never one without the other. Its name starts with the time it is due, so the next job is always first. Taking a job moves it to the time when its worker is late. If the worker dies, the job comes back by itself. `finish` goes in the same `change` as the job's result, so the result is saved once.

Work outside the store, such as sending an email, can happen twice. The docs must say so. To add: stop after a number of tries, and keep the failed jobs where they can be seen.

## How an app will get its libraries

As git submodules, with **the app as the parent**. The app's own repo then records the exact commit of each library.

```
my-app/
  MODULE.bazel        one entry for each library, with path = "libs/..."
  .bazelignore        libs
  AGENTS.md           made by the script, with the rules below
  src/ proofs/
  libs/rattle         the compiler, at its pinned commit
  libs/rattle-base  libs/rattle-http  libs/rattle-axum ...
```

Bazel reads library paths only from the app's own `MODULE.bazel`. So the app must list every library, those it uses indirectly too. That is dull and easy to get wrong, so scripts in this repo will do it:

- `new-app NAME --web --api --files`: makes a working app with a test, the compiler (checked by its hash) and the libraries.
- `add session`: adds a library with all that it needs, from the graph.
- `update`: moves every library to the newest set that was tested together.
- `check`: says what is missing or does not fit, with the command that fixes it.

What every app's `AGENTS.md` will tell an agent:

1. After cloning, or if the build says "No MODULE.bazel ... found", run `git submodule update --init`.
2. To add a feature, look in [features.md](features.md) first. Use `add NAME`. Do not write your own version of what is there.
3. Never edit a file in `libs/`. Change the library in its own repo, then `update`.
4. Never remove `#![never_panics]` or use `proved = False` outside tests.
5. Commit `.gitmodules`, `MODULE.bazel` and `libs/` together.

Work on the libraries themselves stays as it is now: clones side by side in one folder.

## Order of work

Steps 1 and 2 are under way.

From the bottom of the graph up. In each step, all repos keep passing their tests. Each repo gets its own branch and pull request, and nothing is published before its merge.

| Step | What | Done when |
|---|---|---|
| 1 | **`rattle-framework`:** the goals, the graph for people (Mermaid, top to bottom), the feature table, `docs/plans` with what waits for TLS, the agent rules, the graph as a list with its check. Create the other 13 repos with a README. Still to do: compare each repo's `BUILD.bazel` with the graph, and move `pins.py` here from tiny-api | A wrong dependency fails CI |
| 2 | **Every existing repo:** one sentence and a link to the goals and the graph, first in `AGENTS.md` and near the top of the README. `libraries.md` in tiny-api, and "Build a feature only when an app needs it" in `rattle-web`, give way to the link. Copyright notices of our own go, and those of outside projects stay | No repo repeats the goals or the graph, and CI finds no notice of our own |
| 3 | **`rattle-base`, `rattle-html`.** `http`, `axum` and `postgres` use base. `http` still offers the same names, so nothing breaks | All old tests pass unchanged |
| 4 | **`axum-core`** with the openings described above, `Transport`, and the compiler check for paths | An add-on in another repo builds with full proofs |
| 5 | **Add-ons:** `websocket`, `session`, `passkey`, `typescript`, then `rate-limit` | The tests that moved with the code pass, and the six planted mistakes are refused |
| 6 | **Store:** `store`, `store-files`, `store-postgres`, then `jobs` | `store::check`, the crash tests and the cut connections pass on each |
| 7 | **Frameworks:** `rattle-web` with `Page`, `rattle-tiny-api` with `ApiKey` and no store. One example with pages and an API together | Both guides and examples build in CI |
| 8 | **Submodules for apps:** the scripts above, tested on an empty machine | `new-app`, then build, then test works with no other step |
| 9 | **`rattle-trail`** moves to the new set | Its tests pass and a copy of its records loads |
| 10 | **`rattle-upload`, `rattle-email`** | Same rules as every library |
| 11 | **1.0** | The gate below |

Steps 5 and 6 do not depend on each other. Step 10 can come any time after 7. Step 4 is the first that breaks existing code.

**The gate for 1.0.** Everything in the graph that does not wait for TLS is merged and proved. An AI agent that has only the public docs builds three apps with no help: an API with PostgreSQL, a site with sign-in, and one app with both. Where it goes wrong, the docs or the error text are fixed, not the agent's prompt. After that the graph and the traits above only grow, and do not change.

## What the trial showed

On 2026-12-26, on copies of the repos, with the compiler at `3237c14`. All libraries in the trial have full proofs that they cannot panic.

| Question | Result |
|---|---|
| Does the split break anything? | All existing tests pass: 119 of http and axum, 41 of web, 19 of tiny-api. With the path check, one of them becomes a mistake that does not compile |
| Do outside libraries need the server? | No. WebSockets, OpenAPI, API keys, rate limit, sessions and TypeScript build on the core alone |
| Are mistakes still refused? | Six planted ones, each with the right error: four possible panics, a route with no caller, and a check whose state is missing |
| Can a crash leave half a save in files? | No, in 320 pretend ones: 241 at every step with what was not yet safe lost in different mixes, and 79 power cuts after a restart. No in 320 real kills. Four of five planted faults were caught. The fifth was harmless |
| Do old and new programs read the same files? | Yes, both ways |
| Is anything lost in PostgreSQL? | No. Four connections counted while another kept cutting them: every confirmed save was there, and never half of one, in ten passing runs. An earlier design, with version numbers, also kept exact sums with eight connections |
| Do jobs run once? | 80 jobs, 6 workers, some dying: each result saved once, in memory, files and PostgreSQL |
| Do apps carry only what they use? | Yes. The same app is 811 KB with files and 781 KB with PostgreSQL, and neither has any text of the other |
| Do submodules work? | Yes, for an app with three libraries. The compiler was linked in, not a submodule |
| What do small libraries cost? | A change in one takes about 8 seconds to prove, and about 9 more for the app. A first build, with Rattle's own library, took about 6 minutes on 16 processors |

What the tests changed in the design: `Page`, the wait between tries, making folders safe on opening, `test_deps`, `Store::memory()` and `hide_routes`.

**Not tested:** real TLS, `rattle-upload`, `rattle-email`, the scripts in `rattle-framework`, and several PostgreSQL connections in one store.
