# exudate

A web framework for [Blood](https://github.com/anomalyco/blood), made of parts you stack. Blood's own `http` package turns a service into routes, a typed client and a contract. exudate adds what surrounds them: sign-in, sessions, input checks, limits, caching, compression, API docs, WebSockets, jobs, logs and metrics.

You pay only for the parts you name. The program below is 765 KB, 36 KB more than the same without exudate, and the server runs in 6.5 MB of memory.

> [!WARNING]
> This is a first version for an early language. Sign-in, sessions and tokens rest on Blood's `std.crypto` and `tls`, which are pre-alpha and **have not been audited**. Do not protect anything valuable with it yet.

```blood
@derive(http.Api)
service Greeter {
    @http.get(path: "/hello/{name}")
    fn hello(name: str) -> str
}

layer GreeterLive: Greeter {
    fn hello(name: str) -> str { "Hello, $name!" }
}

fn main() fails { std.sys.IoError, std.os.Errno, http.RouteConflict } {
    provide { std.sys.Host, exudate.Visit.Live, GreeterLive, Greeter.Http.App, exudate.Requests(exudate.RequestsConfig {}) } {
        http.serve(8080)?
    }
}
```

```sh
curl http://127.0.0.1:8080/hello/Ada
```

It answers `Hello, Ada!`, with a request id and safe headers. A second layer such as `exudate.Compress(exudate.CompressConfig {})` is one more line in `provide`.

## A small API

Notes with API keys, checked input, a rate limit, compression, readable errors and a description at `/docs`:

```blood
@derive(std.Json, exudate.kit.Valid)
struct NewNote {
    @exudate.kit.Valid(format: .NotBlank, max: 500)
    text: str,
}

@derive(std.Json)
struct Note { id: u64, author: str, text: str }

/// Notes of a team.
@derive(http.Api)
service Notes {
    /// All notes.
    @http.get(path: "/notes")
    fn list() -> Vec<Note>
    @http.post(path: "/notes", status: 201)
    @http.body(note)
    fn add(note: NewNote) -> Note fails { exudate.Invalid }
}

layer NotesLive: Notes needs { exudate.Visit } {
    let kept: std.sync.Mutex<Vec<Note>> = std.sync.Mutex.new<Vec<Note>>([])

    fn list() -> Vec<Note> { kept.with { k => k.clone() } }

    fn add(note: NewNote) -> Note fails { exudate.Invalid } {
        exudate.check(note)?
        let author = match exudate.Visit.caller() { .Some(c) => c.id.clone(), .None => "" }
        kept.with { mut k =>
            let made = Note { id: k.len() + 1, author, text: note.text.clone() }
            k.push(made.clone())
            made
        }
    }
}

fn main() fails { std.sys.IoError, std.os.Errno, http.RouteConflict, exudate.kit.BadRate } {
    let keys = exudate.kit.ApiKeys.new()
    keys.add(exudate.kit.ApiKeys.hash("key-of-ada"), exudate.kit.KeyInfo { owner: "ada" })
    let docs = exudate.ApiDocsConfig { title: "Notes", contracts: [Notes.Http.contract()] }
    provide {
        std.sys.Host, exudate.Visit.Live, NotesLive, Notes.Http.App,
        // Each layer wraps those above it, so a request passes them from the bottom up.
        exudate.Require(exudate.RequireConfig { paths: exudate.Paths { only: ["/notes"] } }),
        exudate.Keys(move keys, exudate.KeysConfig {}),
        exudate.Limit(exudate.LimitConfig { rate: exudate.kit.Rate.per_minute(60), burst: 20, by: .Header("X-Api-Key") }),
        exudate.ApiDocs(move docs),
        exudate.Compress(exudate.CompressConfig {}),
        exudate.Problems,
        exudate.Requests(exudate.RequestsConfig {}),
    } {
        http.serve(8080)?
    }
}
```

```sh
curl -X POST http://127.0.0.1:8080/notes -H "X-Api-Key: key-of-ada" -H "Content-Type: application/json" -d '{"text":" "}'
```

```json
{"title":"Unprocessable Content","status":422,"instance":"urn:uuid:01a2aee3-87e9-7001-9b4b-de6192271b67","errors":[{"path":"text","message":"must not be blank"}]}
```

The compiler checks the stack: a layer that needs a session store does not compile without one. Tests call the same stack with `http.call(.Get, "/notes")`, without a socket.

## Set up

Blood asks you to approve what a package may do, and prints what is missing. With this `package.blood` both programs above compile:

```blood
Package {
    name: "app"
    version: "0.1.0"
    toolchain: "0.0.23"
    caps: [.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio]
    deps: [
        Dep { name: "http", source: .Blood, caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler] }
        Dep { name: "exudate", source: .Git { url: "https://github.com/R3DIANCE/exudate.git", tag: "v0.1.0", path: "exudate" }, caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler] }
        Dep { name: "exudate.kit", source: .Git { url: "https://github.com/R3DIANCE/exudate.git", tag: "v0.1.0", path: "kit" } }
    ]
    grants: [
        Grant { via: ["exudate", "schedule"], caps: [.Clock] }
        Grant { via: ["http", "tls"], caps: [.Fs] }
        Grant { via: ["http", "tls.io"], caps: [.Fs, .Net] }
    ]
}
```

Then run `blood pkg lock` and `blood run main`. The same from the command line:

```sh
blood pkg add github:R3DIANCE/exudate@v0.1.0 --path exudate --caps Clock,Fs,Net,Process,Random,Scheduler
```

It lists the `grants` to add before it changes anything.

## Packages

| Package | For | May use |
| --- | --- | --- |
| [`exudate`](https://github.com/R3DIANCE/exudate/tree/main/exudate) | The layers around an app | clock, files, network, process, random, threads: what `http` asks for |
| [`exudate.kit`](https://github.com/R3DIANCE/exudate/tree/main/kit) | Parts without a server: checks, tokens, passwords, webhooks, uploads, caches, jobs, translations | nothing |
| [`exudate.observe`](https://github.com/R3DIANCE/exudate/tree/main/observe) | Access log, Prometheus metrics, traces | as `exudate` |
| [`exudate.data`](https://github.com/R3DIANCE/exudate/tree/main/data) | Sessions, idempotency keys, jobs, locks and workflows in SQL | clock |
| [`exudate.socket`](https://github.com/R3DIANCE/exudate/tree/main/socket) | WebSockets with rooms, server-sent events with topics | as `http` |

## Layers of exudate

Each layer wraps those above it in `provide`.

| Layer | What it does |
| --- | --- |
| `Requests`, `Problems`, `Timed` | Request ids, security headers with a Content-Security-Policy nonce; errors as problem details (RFC 9457); `Server-Timing` |
| `Cors`, `Csrf`, `Hosts`, `Addresses` | Which pages, sites, host names and networks may call |
| `Basic`, `Keys`, `Tokens`, `Require` | Finding out who calls, by password, API key or JWT, and which roles and scopes a path needs |
| `Sessions`, `CookieSessions` | Sessions in memory, in SQL, or encrypted in the cookie |
| `Limit`, `Once` | Rate limits with `Retry-After`, and `Idempotency-Key` |
| `Compress`, `Etags`, `Cached` | zstd and gzip, 304 answers, replies from memory |
| `Files`, `Storage`, `Mailer` | Static files, uploads in a folder with signed links, mail through Resend or Postmark |
| `Health`, `ApiDocs`, `Languages` | `/livez` and `/readyz`; OpenAPI 3.1, a page and `llms.txt`; the language of a request |
| `Timetable`, `send_webhook`, `Browser` | Cron times, signed webhooks, a client with cookies for tests |

`exudate.check(input)?` checks input by the rules on its type.

[FEATURES.md](https://github.com/R3DIANCE/exudate/blob/main/FEATURES.md) lists every feature, and what is missing.

## How fast it is

Requests per second over loopback, one server process on one core, 64 connections, Intel Core i7-14700KF on Windows 11.

| Request | Requests/s |
| --- | --- |
| Text | 111,000 |
| Path and query, JSON out | 107,000 |
| JSON in, checked, JSON out | 110,000 |
| CORS | 104,000 |

It uses 6.5 MB of memory after this load. The machine did other work too, and the load generator is near its own limit at 110,000. [BENCHMARKS.md](https://github.com/R3DIANCE/exudate/blob/main/BENCHMARKS.md) has the spread, the commands, and how each part was chosen: common ways to do the same thing were built in Blood and measured against each other.

## Blood packages it builds on

| Package | For |
| --- | --- |
| `http` | Server, routing, client, cookies, static files, server-sent events, WebSocket frames |
| `schedule` | Cron expressions for `Timetable` |
| `sql` | `exudate.data`. Tests use `sql.sqlite` |
| `log`, `log.otlp` | Tests of `exudate.observe` only. You choose where logs go |

None of the packages Blood marks as early is a direct dependency. One comes in through `http`: `html`. `http` also brings `tls` and `tls.io`, which are unaudited.

## Limits

- One thread answers the requests, one after the other. A slow handler holds up the others, so give slow work to a job. On Linux, `exudate.on_cores` runs a copy of the app on every core.
- `http.serve` listens on this computer only, without TLS. End HTTPS at a proxy in front.
- Schemas in the OpenAPI document name your types but do not list their fields, because Blood's contract does not carry them.
- Sign-in with keys of big identity providers (RS256, JWKS) is not possible.
- Tested on Windows and Linux with Blood 0.0.23. Not tested on macOS.

MIT licence.
