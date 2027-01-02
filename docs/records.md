# Pages that keep records

Many websites are a list that grows: a guest book, orders, appointments, or birds that somebody saw. Visitors fill in a form, the server saves it, and a page shows what is there. This page explains how to build that, with a guest book as the example. CI builds and tests [the whole program](../tests/records/main.rt) on every change, and [its tests](../tests/records/tests.rt) show how to check yours.

## Which libraries does it need?

Create a website as in [Start an app](start.md), and add these libraries to it:

```sh
python3 libs/rattle-framework/scripts/app.py add store store-files json rate-limit
```

`store` saves records, and `store-files` keeps them in files. `json` turns your types into the text of those files. Name all three, because your own code uses each of them. `rate-limit` is there so that nobody can fill your disk.

If you need PostgreSQL, add `store-postgres` in place of `store-files`. Only the line that opens the store changes.

## How do I save something?

A record is one of your own types. Derive `FromJson` and `ToJson` for it:

```rust
#[derive(FromJson, ToJson)]
struct Entry {
    name: String,
    text: String,
}
```

Open the store once, when the program starts. `DATA_DIR` says which folder it uses, and [Put your app online](deploy.md) sets it on the server:

```rust
let folder = env::var("DATA_DIR").unwrap_or_else(|_| "data".to_string());
let app = app(Store::new(Files::open(FilePath::new(&folder))?));
```

Every record needs a name, and the store lists records by name, from A to Z. That decides the order on your page. Here the newest entry has to come first, so each new one gets a smaller number than the one before:

```rust
fn save(store: &Store<Files>, entry: &Entry) -> io::Result<()> {
    let count = Folder::root().key("count")?;
    let entries = Folder::root().folder("entries")?;
    store.change(|change| {
        let number = change.get::<u64>(&count)?.unwrap_or(0).saturating_add(1);
        let name = format!("{:020}", u64::MAX.saturating_sub(number));
        change.put(&count, &number)?;
        change.put(&entries.key(&name)?, entry)
    })
}
```

`change` saves both records together. If two visitors write at the same moment, it runs one of them again, so no two entries get the same number. For a list with the oldest entry first, use `format!("{number:020}")`. The zeros in front matter, because `10` comes before `9` in the alphabet.

## How do I show them, page by page?

`list` takes the folder, the name after which to start, and how many records you want. An empty name means the first page:

```rust
let entries = app.store.list::<Entry>(&Folder::root().folder("entries")?, after, ON_A_PAGE)?;
```

The link to the next page carries the name of the last record on this one:

```rust
if let (Some((last, _)), true) = (entries.last(), entries.len() >= ON_A_PAGE) {
    let older = format!("/?after={last}");
    body.element_text("a", &[("href", older.as_str())], "Older entries");
}
```

`Html` escapes everything that a visitor wrote, so a name such as `<script>` is only text.

## What does a visitor see after a mistake?

An `HttpError` is JSON, which is right for a program and wrong for a person. So show the form again, with a sentence about what is missing and with everything that the visitor has typed:

```rust
if name.is_empty() || text.is_empty() || name.chars().count() > LONGEST || text.chars().count() > LONGEST {
    let page = book(&app, "", "Please fill in both, with at most 200 characters each.", &typed)?;
    return Ok((StatusCode::BAD_REQUEST, page).into_response());
}
```

`chars().count()` counts characters. `len()` counts bytes, and a letter such as `é` has two.

After a success, answer with `redirect("/")`. The browser then loads the list, and reloading that page doesn't send the form a second time.

## How do I stop someone who sends thousands?

Anyone can write into a public form. This check lets each address write ten times in a minute, and read as often as it likes:

```rust
fn limit_writing(app: &App, call: &mut Call) -> Option<Response> {
    if !call.asks("POST") {
        return None;
    }
    app.limiter.check(call)
}
```

It stands in front of the routes:

```rust
web::routes! { App, [limit_writing] {
```

`web::routes!` also refuses forms that come from other websites. It always does, so a list of your own doesn't have to name that check. If a proxy is in front of your app, [tell the limiter about it](https://github.com/jtrefry/rattle-framework-rate-limit#how-it-counts).

## Where does the style go?

It can be a part of the program. Then there is one file to install, and nothing else to copy to the server:

```rust
let mut assets = Assets::new("/assets");
assets.add("style.css", STYLE.as_bytes().to_vec());
```

`app.assets.path("style.css")` is the address for the `<link>` in the page. It changes with the content, so a browser never uses an old version.

## How do I test it?

`Store::memory()` has the same type as a store with files, and leaves nothing behind. Give it to your app in a test, and send requests with `axum::call`, without a network. Test what a stranger could send, such as an empty field, a text that is too long, and HTML.
