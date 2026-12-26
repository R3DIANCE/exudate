# exudate

A web framework for [Blood](https://github.com/anomalyco/blood), made of parts you stack. Blood's own `http` package turns a service into routes, a typed client and a contract. exudate adds what surrounds them: sign-in, sessions, input checks, limits, caching, compression, API docs, WebSockets, jobs, logs and metrics.

You pay only for the parts you name. The program below is 855 KB, 125 KB more than the same on Blood's `http` alone, and the server runs in 7 MB of memory.

> [!WARNING]
> This is a first version for an early language. Sign-in, sessions and tokens rest on Blood's `std.crypto` and `tls`, which are pre-alpha and **have not been audited**. Do not protect anything valuable with it yet.

```blood
fn main() fails { exudate.ServeError } {
    provide { exudate.Routes(exudate.get("/hello/{name}") { c => c.text("Hello, ${c.path("name")}!") }), exudate.Usual } {
        exudate.run()?
    }
}
```

```sh
curl http://127.0.0.1:8080/hello/Ada
```

It answers `Hello, Ada!`, with a request id and safe headers. Each further feature is one more line in `provide`, such as `exudate.Compress(.{})`.

## Install

Put this into `package.blood`. The `grants` are part of it: Blood asks you to approve what a package may do, and stops with "authority approval required" without them.

```blood
Package {
    name: "app"
    version: "0.1.0"
    toolchain: "0.0.23"
    deps: [
        Dep { name: "http", source: .Blood, caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler] }
        Dep { name: "exudate", source: .Git { url: "https://github.com/R3DIANCE/exudate.git", tag: "v0.4.0", path: "exudate" }, caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler] }
    ]
    grants: [
        Grant { via: ["exudate", "schedule"], caps: [.Clock] }
        Grant { via: ["http", "tls"], caps: [.Fs] }
        Grant { via: ["http", "tls.io"], caps: [.Fs, .Net] }
    ]
}
```

Then run `blood pkg lock` and `blood run main`. Without a line `caps`, your own code may use everything; add one to restrict it. Or let Blood write the lines; it lists the `grants` to add before it changes anything:

```sh
blood pkg add github:R3DIANCE/exudate@v0.4.0 --path exudate --caps Clock,Fs,Net,Process,Random,Scheduler
```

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

/// What the functions share.
@derive(exudate.State)
struct Notes { kept: Vec<Note> = [] }

fn main() fails { exudate.ServeError } {
    let routes = Notes
        .get("/notes") { n, c => c.json(n.kept) }
        .post("/notes") { n, c =>
            let new = c.input<NewNote>()?
            n.kept.push(Note { id: n.kept.len() + 1, author: c.user(), text: new.text })
            c.created(n.kept[n.kept.len() - 1])
        }
    provide {
        // Each layer wraps those above it, so a request passes them from the bottom up.
        Notes.Routes(exudate.shared(Notes {}), move routes),
        exudate.Require(paths: .{ only: ["/notes"] }),
        exudate.Keys(exudate.keys([("ada", "key-of-ada")]), .{}),
        exudate.AtMost(per_minute: 60, burst: 20, by: .Header("X-Api-Key")),
        exudate.ApiDocs(title: "Notes"),
        exudate.Compress(.{}),
        exudate.Usual,
    } {
        exudate.run()?
    }
}
```

```sh
curl -X POST http://127.0.0.1:8080/notes -H "X-Api-Key: key-of-ada" -H "Content-Type: application/json" -d '{"text":" "}'
```

```json
{"title":"Unprocessable Content","status":422,"instance":"urn:uuid:01a2aee3-87e9-7001-9b4b-de6192271b67","errors":[{"path":"text","message":"must not be blank"}]}
```

`c` is the request. It reads with `path`, `number`, `query`, `form`, `header`, `cookie`, `input`, `body`, `user` and `session`, and answers with `text`, `html`, `json`, `created`, `done`, `go`, `no` or `send`. What a client got wrong ends the function at the `?` with the right status. One request at a time has the shared value, so change it as you like.

`exudate.run(port: 9000)?` takes another port. It listens on this computer only, until you say `everywhere: true`. Tests call the same stack with `http.call(.Get, "/notes")`, without a socket.

## One line each

| Line in `provide` | What you get |
| --- | --- |
| `exudate.Compress(.{})` | gzip and zstd |
| `exudate.Etags` | 304 for what the client has already |
| `exudate.Cors(allow_origins: ["https://app.example"])` | Pages of that site may call |
| `exudate.Csrf(.{})` | Pages of other sites may not change anything |
| `exudate.AtMost(per_minute: 60)` | A rate limit for everyone together; `by:` counts by address, header or caller |
| `exudate.Keys(exudate.keys([("ada", secret)]), .{})` | Sign-in with API keys: `c.user()` |
| `exudate.Require(.{})` | Only callers who signed in |
| `exudate.SessionsInMemory` | `c.session("cart")`, `c.put_session("cart", "7")` |
| `exudate.ApiDocs(title: "Shop")` | `/docs`, `/openapi.json`, `/llms.txt` |
| `exudate.Files(folder: "public")` | Static files |
| `exudate.Ready.Live`, `exudate.Health(.{})` | `/livez` and `/readyz` |
| `exudate.ReplyCache.Memory(1_000_000)`, `exudate.Cached(ttl: 60)` | Replies from memory |
| `exudate.MemoryOnce(10_000)`, `exudate.Once(.{})` | `Idempotency-Key` |
| `exudate.Languages(["en", "de"], "lang")` | `c.language()` |
| `exudate.Timed("app")` | `Server-Timing` |
| `log.Stderr(.{})` after `exudate.Usual` | A log on the screen, with Blood's `log` package |

`.{}` means the defaults: Blood has none for the arguments of a layer.

## Typed services

A service instead of functions gives you a typed client, argument types in the docs, and errors the compiler knows. All layers are the same. This is the API from above with a service, and with everything `Usual` and `run` stand for written out:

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

fn main() fails { std.os.Errno, exudate.ServeError, exudate.kit.BadRate } {
    let keys = exudate.kit.ApiKeys.new()
    keys.add(exudate.kit.ApiKeys.hash("key-of-ada"), exudate.kit.KeyInfo { owner: "ada" })
    let docs = exudate.ApiDocsConfig { title: "Notes", contracts: [Notes.Http.contract()] }
    provide {
        std.sys.Host, std.Log.Null, exudate.Visit.Live, NotesLive, Notes.Http.App,
        // Each layer wraps those above it, so a request passes them from the bottom up.
        exudate.Require(exudate.RequireConfig { paths: exudate.Paths { only: ["/notes"] } }),
        exudate.Keys(move keys, exudate.KeysConfig {}),
        exudate.Limit(exudate.LimitConfig { rate: exudate.kit.Rate.per_minute(60), burst: 20, by: .Header("X-Api-Key") }),
        exudate.ApiDocs(move docs),
        exudate.Compress(exudate.CompressConfig {}),
        exudate.Problems,
        exudate.Requests(exudate.RequestsConfig {}),
    } {
        exudate.serve(8080)?
    }
}
```

A service is also a little faster: functions and `run` take 0.2 to 0.5 us longer per request, which is 3 to 6% for a route that does nothing else. [BENCHMARKS.md](https://github.com/R3DIANCE/exudate/blob/main/BENCHMARKS.md) says why. `exudate.AlsoRoutes(exudate.get(..) { .. })` adds functions to an app with services.

The compiler checks the stack: a layer that needs a session store does not compile without one. It cannot see what a function uses, so `c.session` without a sessions layer is found when it runs: the answer is 500, and `std.Log` says why.

## Handlers that wait

A function that waits gives its thread back, so one thread can have thousands of requests waiting. `c.work` hands slow work, such as a query of a blocking database client, to other threads:

```blood
/// Runs on other threads, where it may block.
layer Database: exudate.Worker needs { std.sys.Clock } {
    fn run(job: exudate.Job) -> Result<str, str> {
        std.sys.Clock.sleep(std.time.millis(50))
        .Ok("${job.input.len()}")
    }
}

fn main() fails { exudate.ServeError } {
    let routes = exudate.get("/reports/{name}") { c =>
        let rows = c.work("count", c.path("name"))?
        c.text("${c.path("name")} has $rows rows")
    }
    provide { exudate.Routes(move routes), Database, std.tasks.PoolTasks, exudate.Usual } {
        exudate.run_and_work()?
    }
}
```

`curl http://127.0.0.1:8080/reports/sales` answers `sales has 5 rows`.

| In a function | In a service | Waits for |
| --- | --- | --- |
| `c.work(name, input)?` | `exudate.work(name, input)?`, `exudate.work_all(jobs)?` | Jobs on other threads |
| `c.sleep(duration)?` | `exudate.sleep(duration)?` | Time |
| | `exudate.readable(socket, within)?` | Bytes on a socket of yours |

Blood cannot pause a function. So after a wait the handler **runs again from the start**, and the waits it has finished return their results at once. Do nothing before a wait that must not happen twice, and put it into a job instead: jobs run once. Database clients such as `sql` block, so call them in a job.

At most 10,000 requests wait at once, each for 30 seconds; beyond that the client gets 503 or 504. When a client leaves, its wait ends. `ServeConfig` changes the limits.

On Linux the server uses io_uring where the system allows it, and epoll elsewhere. It tells `std.Log` which: write `exudate.Usual, log.Stderr(.{})`, with Blood's `log` package, to see it. Docker's default rules forbid io_uring: run with `--security-opt seccomp=unconfined`, or with a profile that allows `io_uring_setup`, `io_uring_enter` and `io_uring_register`, and with `--ulimit memlock=-1` if memory for it is refused. `ServeConfig { system: .Poll }` turns it off.

## Packages

| Package | For | May use |
| --- | --- | --- |
| [`exudate`](https://github.com/R3DIANCE/exudate/tree/main/exudate) | The layers around an app | clock, files, network, process, random, threads: what `http` asks for |
| [`exudate.kit`](https://github.com/R3DIANCE/exudate/tree/main/kit) | Parts without a server: checks, tokens, passwords, webhooks, uploads, caches, jobs, translations | nothing |
| [`exudate.observe`](https://github.com/R3DIANCE/exudate/tree/main/observe) | Access log, Prometheus metrics, traces | as `exudate` |
| [`exudate.data`](https://github.com/R3DIANCE/exudate/tree/main/data) | Sessions, idempotency keys, jobs, locks and workflows in SQL | clock |
| [`exudate.socket`](https://github.com/R3DIANCE/exudate/tree/main/socket) | WebSockets with rooms, server-sent events with topics | as `http` |

## Layers of exudate

| Layer | What it does |
| --- | --- |
| `Routes`, `AlsoRoutes`, `Usual` | Functions as routes; the host, no log, and what layers know about a request |
| `Requests`, `Problems`, `Timed` | Request ids, security headers with a Content-Security-Policy nonce; errors as problem details (RFC 9457); `Server-Timing` |
| `Cors`, `Csrf`, `Hosts`, `Addresses` | Which pages, sites, host names and networks may call |
| `Basic`, `Keys`, `Tokens`, `Require` | Finding out who calls, by password, API key or JWT, and which roles and scopes a path needs |
| `Sessions`, `SessionsInMemory`, `CookieSessions` | Sessions in memory, in SQL, or encrypted in the cookie |
| `AtMost`, `Limit`, `Once` | Rate limits with `Retry-After`, and `Idempotency-Key` |
| `Compress`, `Etags`, `Cached` | gzip and zstd, 304 answers, replies from memory |
| `Files`, `Storage`, `Mailer` | Static files, uploads in a folder with signed links, mail through Resend or Postmark |
| `Health`, `ApiDocs`, `Languages` | `/livez` and `/readyz`; OpenAPI 3.1, a page and `llms.txt`; the language of a request |
| `Timetable`, `send_webhook`, `Browser` | Cron times, signed webhooks, a client with cookies for tests |

`exudate.check(input)?` checks input by the rules on its type.

[FEATURES.md](https://github.com/R3DIANCE/exudate/blob/main/FEATURES.md) lists every feature, and what is missing.

## How fast it is

Requests per second over loopback, one server process on one core, 64 connections, Intel Core i7-14700KF on Windows 11.

| Request | Requests/s |
| --- | --- |
| Text | 96,000 |
| Path and query, JSON out | 90,000 |
| JSON in, checked, JSON out | 94,000 |
| CORS | 95,000 |

It uses 7 MB of memory after this load. The machine did other work too, and the load generator is near its own limit at 110,000. [BENCHMARKS.md](https://github.com/R3DIANCE/exudate/blob/main/BENCHMARKS.md) has the spread, the commands, and how each part was chosen: common ways to do the same thing were built in Blood and measured against each other.

## Blood packages it builds on

| Package | For |
| --- | --- |
| `http` | Server, routing, client, cookies, static files, server-sent events, WebSocket frames |
| `schedule` | Cron expressions for `Timetable` |
| `sql` | `exudate.data`. Tests use `sql.sqlite` |
| `log`, `log.otlp` | Tests of `exudate.observe` only. You choose where logs go |

None of the packages Blood marks as early is a direct dependency. One comes in through `http`: `html`. `http` also brings `tls` and `tls.io`, which are unaudited.

## Limits

- One thread answers the requests. A handler that computes for long or blocks holds up the others: give such work to `exudate.work`. On Linux, `exudate.on_cores` runs a copy of the app on every core.
- A client that closes its sending side while its request waits counts as gone.
- The wait for a socket is for reading only. Blood runs about 250 blocked threads per process, so that many jobs can block at once.
- `run` puts `Requests` and `Problems` around the app; `serve` does not. Both listen on this computer only, without TLS. End HTTPS at a proxy in front.
- Schemas in the OpenAPI document name your types but do not list their fields, because Blood's contract does not carry them.
- Sign-in with keys of big identity providers (RS256, JWKS) is not possible.
- Tested on Windows and Linux with Blood 0.0.23. Not tested on macOS.

MIT licence.
