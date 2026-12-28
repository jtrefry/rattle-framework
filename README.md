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

## The design

There are two frameworks: [rattle-framework-web](https://github.com/jtrefry/rattle-framework-web) for websites and [rattle-framework-api](https://github.com/jtrefry/rattle-framework-api) for JSON APIs. Both are built from the same small libraries. Each library does one job, such as sessions, email or PostgreSQL, and you add only the ones your app needs.

Everything is written in [Rattle](https://github.com/anthropics/rattle), Anthropic's research language. It looks like Rust, and its compiler can prove things about your code.

## Why it is built this way

AI agents write code faster than people can review it, and they make the same small mistakes that people do: a route that never checks who is calling, text that is not escaped, an index that is out of range.

These frameworks let the compiler find those mistakes. If a route does not check who is calling, the app does not compile. If a handler could crash on unexpected input, the app does not compile either. The agent reads the error, fixes the code, and tries again before you ever see it.

The libraries are small for a similar reason. The less code your app contains, the less there is to review, to attack, and to go wrong.

This repo is the best place to start. It explains how everything fits together, and it has a script that creates a new app for you.

## Start here

The script creates a small app that already works, with tests. You need x86-64 Linux, `git`, `python3`, and [Bazelisk](https://github.com/bazelbuild/bazelisk) installed as `bazel`. Clone this repository, create the app, and run its tests.

```sh
git clone https://github.com/jtrefry/rattle-framework
python3 rattle-framework/scripts/app.py new my-app --web
cd my-app && bazel test //...
```

[Start an app](docs/start.md) explains what is in the app, how to add features such as sign-in and data storage, and how a hand-built app can clone a library or use an unofficial community registry. The registries are listed in [How do I add a library from a community registry?](https://github.com/jtrefry/rattle-framework/blob/main/docs/start.md#how-do-i-add-a-library-from-a-community-registry).

| You are building | Option | Framework |
|---|---|---|
| A website or a web app | `--web` | [rattle-framework-web](https://github.com/jtrefry/rattle-framework-web): pages, forms, images and scripts |
| A JSON API | `--api` | [rattle-framework-api](https://github.com/jtrefry/rattle-framework-api): API keys, documentation, settings |
| Both in one server | `--web --api` | Both together |

The two frameworks share the same libraries, but neither depends on the other. An API does not include code that only websites need.

## The map

Your app uses a framework and any extra libraries you choose. The libraries that those depend on are included automatically.

```mermaid
flowchart TB
    app["Your app"]
    frameworks["Frameworks<br/>web, api"]
    addons["Add-ons you pick<br/>sign-in, live updates, uploads"]
    records["Records and jobs you pick<br/>in files or PostgreSQL"]
    server["Server<br/>axum"]
    core["Core<br/>requests, responses, callers"]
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

Each library does one job, so your app includes only what it uses. For example, an app that sends email does not contain a PostgreSQL client. [The full map](docs/dependencies.md) lists every library, what it depends on, and which ones to choose for your app.

[What you can use today](docs/features.md) lists every feature, and marks the few that are still planned.

## The goals, in short

1. **Security first.** Apps are secure by default.
2. **Small libraries, each with one job.** Apps include only what they use, so they stay small and fast.
3. **Two frameworks that share the same libraries.** Build websites, APIs, or both.
4. **Everything a typical app needs,** from sign-in to background jobs.
5. **Built for AI agents, and easy for people to read.**
6. **Easy to test, and proven never to panic,** which is Rattle's word for a crash caused by a coding mistake.
7. **Features that need TLS wait** until Rattle supports it.

[The goals](docs/goals.md) explain each one. [The design](docs/design.md) explains the main decisions and the reasons for them, and [the plan](docs/plan.md) records the work that is done.

## See it in a real game

[![A hiker on a forest path at a coiled golden rattlesnake, with a red ring that shows how far it can bite.](https://raw.githubusercontent.com/jtrefry/rattle-trail/main/docs/images/trail.jpg)](https://rattletrail.com)

**[Play Rattle Trail now](https://rattletrail.com)**, free in your browser. It is a multiplayer 3D game, and [its code](https://github.com/jtrefry/rattle-trail) is open. Its pages are built with rattle-framework-web, and its data is stored through an API that is built with rattle-framework-api.

## Let an AI agent build it

Give this to Claude Code, Cursor, or another coding agent:

```
Build me [your idea] with Rattle, on this x86-64 Linux machine. Read
https://raw.githubusercontent.com/jtrefry/rattle-framework/main/llms.txt first, and start
the app with its script. Tell me if I ask for something that is only planned.
```

## Before you use it in production

- **Rattle is a research preview.** Anthropic says that it has not been security audited and should not be used in production. The same is true of everything here.
- **There is no TLS.** Put a proxy such as Caddy in front of your server to get HTTPS. Some features have to [wait for TLS](docs/plans/tls.md).
- **It runs on x86-64 Linux only.**

To work on any of the repos, start with [AGENTS.md](AGENTS.md).

The snake at the top is Dreamveil, one of the rare ones to be found in [Rattle Trail](https://github.com/jtrefry/rattle-trail).

MIT License. See [LICENSE](LICENSE). An independent project, not affiliated with Anthropic.
