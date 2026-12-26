<p align="center">
  <img src="docs/brand/banner.jpg" width="100%" alt="Rattle Framework: Pages, APIs, and small libraries. How they all fit together. The picture is of Dreamveil, a violet rattlesnake in the morning mist.">
</p>

<h1 align="center">Rattle Framework</h1>

<p align="center">
  <b>Pages, APIs, and small libraries. How they all fit together.</b><br>
  The goals and the map of an open source web and API framework for <a href="https://github.com/anthropics/rattle">Rattle</a>, designed for building with AI coding agents.
</p>

<p align="center">
  <a href="https://github.com/jtrefry/rattle-framework/actions/workflows/test.yml"><img src="https://github.com/jtrefry/rattle-framework/actions/workflows/test.yml/badge.svg?branch=main" alt="Tests"></a>
  <img src="https://img.shields.io/badge/status-research_preview-orange" alt="Status: research preview">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="License: MIT"></a>
</p>

<p align="center">
  <a href="docs/start.md">Start an app</a> · <a href="docs/features.md">What you can use today</a> · <a href="docs/dependencies.md">The map</a> · <a href="docs/goals.md">The goals</a> · <a href="docs/plan.md">The plan</a> · <a href="llms.txt">For AI agents</a>
</p>

AI writes code quickly, and forgets things: a check on who is calling, an index that is out of range, a record saved by halves. This family of frameworks and libraries leaves less to memory. A route that nobody guards does not compile, and neither does a handler that could panic.

This repo explains the family, and has the script that starts an app.

## Start here

On x86-64 Linux, with `git`, `python3`, and [Bazelisk](https://github.com/bazelbuild/bazelisk) installed as `bazel`:

```sh
git clone https://github.com/jtrefry/rattle-framework
python3 rattle-framework/scripts/app.py new my-app --web
cd my-app && bazel test //...
```

[Start an app](docs/start.md) says what that makes, and how to add sign-in, records and the rest.

| You are building | Say | It is on |
|---|---|---|
| A website or a web app | `--web` | [rattle-web](https://github.com/jtrefry/rattle-web): pages, forms, assets, islands |
| A JSON API | `--api` | [rattle-tiny-api](https://github.com/jtrefry/rattle-tiny-api): API keys, OpenAPI, settings |
| Both in one server | `--web --api` | Both. They share the same libraries |

Neither framework sits under the other, so an API does not carry what only pages need.

## The map

An app starts from a framework and adds what it needs. Everything below comes along.

```mermaid
flowchart TB
    app["Your app"]
    frameworks["Frameworks<br/>rattle-web, rattle-tiny-api"]
    addons["Add-ons you pick<br/>sign-in, live updates, uploads"]
    records["Records and jobs you pick<br/>in files or PostgreSQL"]
    server["Server<br/>rattle-axum"]
    core["Core<br/>what every add-on builds on"]
    foundation["Foundation<br/>HTTP, JSON, HTML, crypto, gzip"]

    app --> frameworks
    app --> addons
    app --> records
    frameworks --> server
    server --> core
    addons --> core
    core --> foundation
    records --> foundation

    classDef box fill:none,stroke:#64748b,stroke-width:1.5px
    class app,frameworks,addons,records,server,core,foundation box
```

Each library has one job, so an app carries only what it uses: one that sends email has no PostgreSQL in it. [The whole map](docs/dependencies.md) has every library, what it is built on, and which ones to add for your app.

[What you can use today](docs/features.md) says which few are still planned.

## The goals, in short

1. **Secure first.** The safe way is the easy way.
2. **Small libraries, each with one job.** Apps stay secure, small and fast.
3. **Two frameworks, one set of libraries.** Pages, APIs, or both.
4. **Everything a typical app needs,** each part where it belongs.
5. **AI first, and plain for people.**
6. **All of it testable,** and proved never to panic.
7. **Nothing that needs TLS is built yet,** since Rattle has none.

[The goals](docs/goals.md) say why, and are what every change is held to.

## See it in a live game

[![A hiker on a forest path at a coiled golden rattlesnake, with a red ring that shows how far it can bite.](https://raw.githubusercontent.com/jtrefry/rattle-trail/main/docs/images/trail.jpg)](https://rattletrail.com)

**[Play Rattle Trail now](https://rattletrail.com)**, free in your browser. It is a multiplayer 3D game, and the showcase for the whole family. Its pages are built with rattle-web and its records are kept by an API built with rattle-tiny-api. The [game's code](https://github.com/jtrefry/rattle-trail) is open too.

## Give it to your AI

Paste this into Claude Code, Cursor, or any coding agent:

```
Build me [your idea] with Rattle, on this x86-64 Linux machine. Read
https://raw.githubusercontent.com/jtrefry/rattle-framework/main/llms.txt first, and start
the app with its script. Tell me if I ask for something that is only planned.
```

## Read this before you ship

- **Rattle is a research preview.** Anthropic says it is not security audited and should not be used in production. The same goes for everything here.
- **No TLS.** A server needs a proxy such as Caddy in front of it for HTTPS. [What waits for TLS](docs/plans/tls.md) lists what cannot be built yet.
- **Rattle builds on x86-64 Linux.**

To work on any of the repos, start with [AGENTS.md](AGENTS.md).

The snake at the top is Dreamveil, one of the rare ones to be found in [Rattle Trail](https://github.com/jtrefry/rattle-trail).

MIT License. See [LICENSE](LICENSE). An independent project, not affiliated with Anthropic.
