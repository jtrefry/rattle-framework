# The plan

## Where we are

Rattle is a research preview. The code has been split into small libraries, both frameworks use them, a script creates new apps, and [Rattle Trail](https://github.com/jtrefry/rattle-trail) uses the new libraries.

A framework version 1.0 waits until Anthropic releases a 1.0 version of Rattle. Future Rattle versions are not guaranteed.

[What you can use today](features.md) lists what works. [The design](design.md) explains the decisions behind it.

## Why we do it in this order

We started with the libraries at the bottom and worked up, because each library needs the ones below it. After every step, all repos still build and pass their tests. An update can still include breaking changes, because this is a research preview.

## The steps

| Step | What we do | Status |
|---|---|---|
| 1 | Write down the goals and the map of all libraries, and check automatically that the code matches the map | Done |
| 2 | Link every repo to those documents, instead of repeating them | Done |
| 3 | Create `rattle-framework-base` and `rattle-framework-html` from code that several libraries shared | Done |
| 4 | Split `axum-core` from the server, so that add-ons do not depend on the server | Done |
| 5 | Create the add-ons: sessions, passkeys, WebSockets, the TypeScript client and rate limits | Done |
| 6 | Create the data storage libraries and background jobs | Done |
| 7 | Reduce both frameworks to what only they need | Done |
| 8 | Write the script that creates an app and manages its libraries | Done |
| 9 | Move [Rattle Trail](https://github.com/jtrefry/rattle-trail) to the new libraries | Done |
| 10 | Add email and file uploads | Done |
| 11 | Let apps call `https://` addresses: [step 1 of the plan for TLS](plans/tls.md#step-1-calls-to-other-servers) | Built, experimental |
| 12 | Let apps serve `https://` without a proxy: [step 2](plans/tls.md#step-2-visitors) | Built, experimental |
| 13 | Get and renew certificates automatically: [step 3](plans/tls.md#step-3-certificates) | Built, experimental |

## What we check

- Every library on [the map](dependencies.md) is finished and proven. The planned libraries are not on it yet.
- An AI agent can build three apps using only our public documentation: an API with PostgreSQL, a website with sign-in, and an app that combines both. If the agent gets stuck, we fix the documentation or the error message, not the instructions we gave the agent.

## How we tested the design

Before we changed the real libraries, we built the whole design once as an experiment, on 2026-12-26. These were the questions, and what we found:

| Question | Result |
|---|---|
| Does splitting the code break anything? | No. All 179 existing tests passed. One of them tested a mistake that the compiler now finds |
| Can add-ons work without the server? | Yes. All of them build with `axum-core` alone |
| Does the compiler still find mistakes? | Yes. We made six on purpose, and each one got the right error |
| Can a crash damage data in files? | No. We simulated 320 crashes and power cuts, and killed a real program 320 times. No save was lost or half finished |
| Can a broken connection damage data in PostgreSQL? | No. We kept cutting the connections of programs that were saving. Every confirmed save was there, and none was half finished |
| Can a job's result be saved twice? | No. We ran 80 jobs with 6 workers, and made some of the workers crash. Each result was saved once |
| Do apps include only what they use? | Yes. The same app was 811 KB with files and 781 KB with PostgreSQL, and neither contained code from the other |
| Do git submodules work for this? | Yes |
| Do many small libraries slow down the build? | Not much. After a change in one library, it takes about 8 seconds to check that library and 9 more to rebuild the app. The first build takes several minutes |

File uploads and email were not part of the experiment. They, and TLS, were built and tested later.
