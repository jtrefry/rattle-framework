# The design, and the reasons behind it

This page explains the main design decisions in the frameworks and libraries. Each section says what we chose, why, and how it works. If you only want to build an app, you do not need this page: see [Start an app](start.md).

- [Every route knows its caller](#every-route-knows-its-caller)
- [An API does not reveal its routes](#an-api-does-not-reveal-its-routes)
- [Checks run before the routes](#checks-run-before-the-routes)
- [Mistakes in routes stop the build](#mistakes-in-routes-stop-the-build)
- [Add-ons do not depend on the server](#add-ons-do-not-depend-on-the-server)
- [HTML has its own library](#html-has-its-own-library)
- [Data is saved completely or not at all](#data-is-saved-completely-or-not-at-all)
- [Jobs are saved with the data](#jobs-are-saved-with-the-data)
- [An app gets its libraries as git submodules](#an-app-gets-its-libraries-as-git-submodules)
- [Every name starts with rattle-framework](#every-name-starts-with-rattle-framework)

## Every route knows its caller

**The design:** unless a route is marked `public`, the first argument of its handler must say who is calling. For a website that is a signed-in person. For an API it is the name that belongs to the API key.

```rust
fn page(SignedIn(me): SignedIn<Account>, State(app): State<App>) -> Result<Page, HttpError>

fn count(ApiKey(who): ApiKey, Path(id): Path<String>, State(app): State<App>) -> Result<Json<Count>, HttpError>
```

**Why:** forgetting to check the caller is one of the most common and most serious mistakes in web apps. Here the compiler finds it.

**How it works:** `SignedIn` and `ApiKey` are both a `Caller`. The macro that builds the list of routes requires a `Caller` as the first argument, so a handler without one does not compile. Your own types can be a `Caller` too. One app can use both kinds, for example pages for people and a few routes for other programs.

## An API does not reveal its routes

**The design:** without a valid key, every request to an API gets the same answer, `401`, whether the route exists or not.

**Why:** if unknown routes answered `404` and real ones answered `401`, a stranger could find out which routes exist by trying names.

**How it works:** `api::routes!` checks the key first. If it is not valid, it calls `call.hide_routes()`, and every route that is not public then answers `401`. The list of routes at `/openapi.json` needs a key for the same reason. Websites do not do this, because their visitors expect a normal "not found" page.

## Checks run before the routes

**The design:** you can put a list of checks in front of your routes. They run in order, and the first one that refuses the request ends it.

```rust
web::routes! { App, [rate_limit::limit] {
    GET "/" => page,
    // ...
} }
```

**Why:** some rules apply to every request. If they were in the handlers, someone would forget one.

**How it works:** each check is a plain function that returns either nothing or a refusal. Many frameworks wrap handlers in layers of "middleware" instead. We use a flat list because it is easier to read. It also avoids deeply nested types, which can make Rattle programs run out of stack space.

`refuse_cross_site` blocks requests from other websites that try to change something. Both frameworks always run it, even if you give your own list.

## Mistakes in routes stop the build

**The design:** the compiler checks the whole list of routes. It refuses a route that can never run because an earlier one matches the same requests. It also refuses a handler that expects more values than its path contains, such as two values from `/notes/{id}`.

**Why:** otherwise you would find these mistakes only when someone calls the route.

**How it works:** the list of routes is checked while the app compiles, and the error names the problem, such as `the_path_captures_too_little_for_its_handler`. The server used to check this each time it started. Moving the check to the compiler made one app with 12 record types 26% smaller.

## Add-ons do not depend on the server

**The design:** the server code is in two libraries. `rattle-framework-axum` runs the server. `axum-core` has the basic types: requests, responses, callers and errors. Add-ons such as sessions and WebSockets use only `axum-core`.

**Why:** add-ons work with both frameworks, and you can test them without starting a server.

**How it works:** `axum-core` gives add-ons the few things that they need from a server:

- WebSockets can take over a connection.
- `rattle-framework-typescript` and OpenAPI can read the list of routes.
- `rattle-framework-http` can talk over any kind of connection through a trait named `Transport`. That is how [TLS](plans/tls.md) plugs in when an app calls another server. For visitors it is the trait `Accept`.

Errors are handled in one place too. If storage fails, the details are written to the log. The visitor sees only a status: `400` for a name that is not allowed, `503` if the server is too busy, and `500` for anything else.

## HTML has its own library

**The design:** `rattle-framework-html` builds HTML and nothing else. In `rattle-framework-web`, a handler returns `Page(html)`.

**Why:** emails need HTML too, and an app that sends email may not be a website.

**How it works:** Rattle, like Rust, only lets the library that defines a type or a trait connect the two. `rattle-framework-web` owns neither `Html` nor the trait for responses, so it wraps the HTML in a type of its own, `Page`. This matches `Json(value)`, which handlers already use for JSON.

## Data is saved completely or not at all

**The design:** an app reads and writes its records inside one function. The store saves everything that the function wrote, or nothing.

```rust
let key = Folder::root().folder("notes")?.folder(&me)?.key(&id)?;
app.store.change(|change| {
    if change.get::<Note>(&key)?.is_none() {
        jobs::add(change, now, "new-note", &id)?;
    }
    change.put(&key, &note)
})?;
```

**Why:** a crash in the middle of a save must not leave half of it behind, and two people who change the same record must not overwrite each other's work.

**How it works:** before saving, the store checks that the records the function read are still the same. If someone else has changed one, it runs the function again with the new data. That is why the function should only read and write records. Three decisions follow from this:

- **The store compares the contents of records** instead of keeping version numbers. Existing files and database tables work without being converted.
- **You cannot list a folder inside a change.** Someone else could be adding a record to it at that moment, so a decision based on the list could be wrong.
- **Records are in folders.** Each user can have one, so a mistake in a name cannot show one user the records of another.

A new kind of storage only has to implement three functions, and `store::check` tests them:

```rust
pub trait Storage {
    fn load(&self, key: &Key) -> io::Result<Option<String>>;
    fn list(&self, folder: &Folder, after: &str, limit: usize) -> io::Result<Vec<(String, String)>>;
    fn save(&self, read: &[(Key, Option<String>)], writes: &[(Key, Option<String>)]) -> io::Result<bool>;
}
```

**Files:** a record is written to a new file, which is then moved into place, so nobody ever sees half a record. When a save changes several records, a plan of the whole save is written to `save.plan` first. If the server crashes, the next start completes the plan. Only one program can use a folder at a time.

**PostgreSQL:** each change is one transaction. It locks the records it uses, always in the same order, so that two changes can never block each other forever. If the connection breaks while a save is being confirmed, the save is not sent again, because the database may already have it.

**If you update an app that already has data,** do not run the old and the new version at the same time, because the old one does not use the locks. If the new version crashes and you want to go back to the old one, start the new version once more first, so that it can complete any unfinished save.

## Jobs are saved with the data

**The design:** a job, such as "send this email", is saved in the same change as the data it is about.

**Why:** if the data is saved, the job is too. If the data is not saved, there is no job. The app also does not need a separate queue server.

**How it works:** a job's name starts with the time when it is due, so the next job is always first in the list. When a worker takes a job, the job is moved to a later time, by which it should be finished. If the worker crashes, that time comes and another worker can take the job. The worker marks the job as finished in the same change that saves the result, so the result is saved only once.

This cannot cover work outside the store. If a worker sends an email and then crashes, the email may be sent again. A job that fails 10 times is moved to a list of failed jobs, where you can look at it and try again.

## An app gets its libraries as git submodules

**The design:** your app is one git repository, and each library is a submodule in its `libs` folder. The script [app.py](start.md) sets this up.

**Why:** with submodules, nothing is copied, and the app's history records exactly which version of each library it was built with. Apps created with rattle-framework still use the script and git submodules. A hand-built app can clone a library and use `local_path_override`. A hand-built app can also get a listed library from an unofficial community registry. The registries are listed in [How do I add a library from a community registry?](https://github.com/jtrefry/rattle-framework/blob/main/docs/start.md#how-do-i-add-a-library-from-a-community-registry). [Start an app](start.md) explains how to clone a library and how to use a registry.

**How it works:** [versions.json](../versions.json) lists the versions that were tested together. Our CI creates a new app of each kind with them, then builds and tests it. It also runs the tests of every library with these versions, and uses an app with all of them in a browser. `app.py update` moves your app to the newest tested set.

The list stays current by itself. Once a day, a job looks for libraries with newer commits, tests them together in the same way, and opens a pull request. A person merges it, so nothing new reaches an app without somebody's approval.

If you work on the libraries themselves, clone them next to each other in one folder instead.

## Every name starts with rattle-framework

**The design:** the names of all libraries start with `rattle-framework-`. The JSON library is the repo `rattle-framework-json`. For the build tool, Bazel, it is the module `rattle_framework_json`, with `_` between the words.

**Why:** many people publish libraries for Rattle, and several of them have one named `rattle-json`. Because all of ours start with the same words, you can tell them apart from the others. Bazel needs this too: two modules with the same name cannot be used in one app or listed in one registry.

**How it works:** you see the long names only when you look for a library and in build files, and `app.py` writes most of those for you. In commands and in your code the names stay short:

| Where | Name |
|---|---|
| On GitHub, and in your app's `libs` folder | `rattle-framework-json` |
| `app.py add` | `json` |
| `BUILD.bazel` | `@rattle_framework_json//:json` |
| Your code | `use json::FromJson;` |

Until December 2026 the names were shorter, such as `rattle-json`, and `rattle-framework-api` was `rattle-tiny-api`. The old links still work. If your app has the old names, run `app.py update`. It changes `MODULE.bazel`, `libraries.bzl` and the `libs` folder. If your code says `tiny_api::`, change that to `api::`.
