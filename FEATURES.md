# Features

What exudate offers for the common tasks of a web framework, and what is missing.

- **done**: part of exudate and covered by a test in this repository.
- **package**: Blood or one of its packages does it, and exudate works with it. A test here covers it only where the note says so.
- **not done**: missing, with the reason.

Of 120 features, 67 are done, 26 come from a package and 27 are not done.

## Routing

| Feature | Here | How, or why not |
| --- | --- | --- |
| Routes with path parameters, wildcards and typed values | package | Blood's `http`. A test compares its router with a plain one on random routes |
| Conflicting routes reported | package | `http`, when the server starts |
| Groups and route prefixes | package | `http`: `@http.mount` |
| API versions | package | A version in the path, by mounting a service twice. No choice by header |
| 404, 405 and `Allow` | package | `http` |
| HEAD and OPTIONS without own routes | package | `http` |
| Handlers as typed functions | package | `http`: `@derive(http.Api)` on a service |
| Handlers as plain functions | done | `exudate.get("/path") { c => .. }` in `Routes` |
| State shared by handlers | done | `@derive(exudate.State)` |
| Mounting apps of other frameworks | not done | There is no shared handler type to mount |
| Host names allowed | done | `Hosts` |
| Redirects, headers and status from handlers | package | `http.Response`, `http.With` |

## Structure

| Feature | Here | How, or why not |
| --- | --- | --- |
| Middleware | done | Layers. The compiler merges a stack, so a layer costs a direct call |
| Middleware for some paths only | done | `Paths` in every layer |
| Values per request (derive, decorate, context) | done | `Visit`, `Session`, and services of your own |
| Dependency injection | package | Blood itself: services and layers, checked by the compiler |
| Modules and plugins | done | Five packages, and layers you provide or leave out |
| Guards | done | `Require` |
| Interceptors and hooks before and after | done | A layer has both sides of the call |
| Exception filters | done | `Problems`, and `http.Status` on your errors |
| Request-scoped and lazy providers | not done | Layers live as long as the server; `Visit` holds what belongs to a request |
| Lifecycle events, clean shutdown | package | `http.serve_on_signals` and `defer` in layers. `Ready` tells load balancers |
| Usual parts in one line | done | `Usual` and `run` |
| Macros on routes | not done | Blood derives code from types instead |
| CQRS and sagas | not done | Only the parts: `Feed`, jobs and `exudate.data.step` |
| Discovery and reflection | not done | Blood has no runtime reflection |
| Apps without a server | done | Every package but `exudate` itself works without one |

## Input and output

| Feature | Here | How, or why not |
| --- | --- | --- |
| Validation from types | done | `exudate.kit.Valid` and `exudate.check` |
| All errors at once, with paths | done | `Problems` lists them under `errors` |
| Schema libraries (Zod, TypeBox, Valibot ..) | not done | JavaScript libraries. The rules above take their place |
| Problem details (RFC 9457) | done | `Problems` |
| Replies without private fields | package | The output type decides, through `std.Json` |
| JSON of any shape | done | `exudate.kit.Json`, to read and to change |
| Forms | package | `http`: `@http.form` |
| File uploads | done | `parse_upload`, `check_files` |
| Raw request bodies | package | `http`: `@http.raw_body` |
| Body size limits | package | `http.Config` |
| Cookies | package | `http.Cookie` |
| Signed cookies | done | `Signer`, `Sealer` |
| Streamed replies | package | `http.Exchange` with `Outcome.Pull` |
| HTML pages and templates | not done | Only `escape_html`. No template engine |
| MessagePack | not done | Blood's package for it is marked early |
| ETags and 304 | done | `Etags` |
| Compression | done | `Compress` with gzip and zstd, level by choice. No Brotli, because Blood can only read it |
| Static files | done | `Files`, on `http.serve_file` |

## Security

| Feature | Here | How, or why not |
| --- | --- | --- |
| Security headers | done | `Requests` |
| Content-Security-Policy with a nonce | done | `Requests`, `Visit.nonce` |
| CORS | done | `Cors` |
| CSRF | done | `Csrf` |
| Rate limits | done | `AtMost`, or `Limit` with your own `Rate` |
| Filter by address | done | `Addresses` |
| Address of the client behind a proxy | done | `ClientAddress` |
| Bearer tokens | package | `http`: `req.bearer()` |
| JWT | done | `Tokens`, `TokenKey`: HS256 and Ed25519 |
| JWT with RS256 and ES256, JWKS | not done | `std.crypto` has neither RSA nor P-256, and exudate writes no cryptography |
| Basic sign-in | done | `Basic` |
| API keys | done | `Keys`, `ApiKeys` |
| Password hashing | done | Argon2id from `std.crypto` |
| Encryption | done | `Sealer` |
| Roles and permissions | done | `Require`, `Access` |
| Sessions in memory, SQL or a cookie | done | `Sessions`, `CookieSessions`, `SqlSessions` |
| OAuth 2 sign-in | done | `OAuthLogin`, without the token request |
| HTTPS | package | `http` with `tls`. Unaudited and not tested here: use a proxy |
| Better Auth, Clerk, WorkOS, Arcjet, Supabase | not done | JavaScript services without a Blood client |

## Live connections

| Feature | Here | How, or why not |
| --- | --- | --- |
| WebSockets | done | `exudate.socket` |
| Rooms and topics | done | `Rooms` |
| Rooms across servers (Redis, NATS) | not done | Blood's `redis` is marked early, and there is none for NATS |
| Server-sent events | done | `Streams` |

## Data

| Feature | Here | How, or why not |
| --- | --- | --- |
| SQL databases, migrations, transactions | package | `sql` with `sql.sqlite` or `sql.pg` |
| ORMs (Drizzle, Prisma, TypeORM), MongoDB, Upstash | not done | JavaScript libraries; Blood has no MongoDB client |
| Redis | not done | Blood's package for it is marked early |
| Cache in memory | done | `exudate.kit.Cache`, `Cached` |
| Tagged cache, stale-while-revalidate | not done | Only `forget` by address |
| File storage | done | `Storage.Folder`, `Storage.Memory`, signed links |
| S3 | not done | Not written |
| Idempotency keys | done | `Once`, `SqlOnce` |
| Outbox | done | `exudate.data.add_job` in your transaction |
| Locks | done | `exudate.data.lock` |

## Work outside requests

| Feature | Here | How, or why not |
| --- | --- | --- |
| Job queues with retries | done | `JobQueue`, `exudate.data` |
| Cron | done | `Timetable` |
| Durable workflows | done | `exudate.data.step`. No service such as Inngest |
| Inngest | not done | No Blood client |
| Events | done | `Feed`, `Topics` |
| Mail | done | `Mailer` for Resend and Postmark. No SMTP |
| Push and chat notifications | not done | Not written |
| HTTP client with retries | package | `http.Client` |
| Circuit breaker and bulkhead | done | `Breaker`, `Bulkhead` |
| Incoming webhooks | done | `webhook_signed`, and Stripe, GitHub and Slack |
| Outgoing webhooks | done | `send_webhook` |
| Reverse proxy | package | `http.Outcome.Pipe` |
| Microservices (TCP, Kafka, MQTT, NATS, RabbitMQ) | not done | No Blood clients |
| gRPC | package | `grpc`. Not tested here |
| Billing (Stripe, Polar) | not done | Only their webhooks |

## Describing and calling an API

| Feature | Here | How, or why not |
| --- | --- | --- |
| OpenAPI 3.1 | done | `ApiDocs`. Without the fields of types; for functions also without their queries and bodies |
| Page with the docs | done | `ApiDocs` |
| `llms.txt` | done | `ApiDocs` |
| Typed client | package | `http`: `Notes.Http.Client`. A test runs it through a stack |
| GraphQL | not done | No Blood package |
| tRPC | not done | JavaScript only |
| MCP tools | not done | Blood's `mcp` is marked early |

## Running it

| Feature | Here | How, or why not |
| --- | --- | --- |
| Health checks | done | `Health` |
| Request ids | done | `Requests`, as UUIDv7 |
| Access log and structured logs | done | `AccessLog` on `std.Log` |
| Metrics | done | `Measured`, for Prometheus |
| Traces and OpenTelemetry | done | `Traced`. `log.otlp` sends them, which a test covers |
| Server-Timing | done | `Timed` |
| Metrics over OTLP | not done | Blood's `otel` is marked early |
| Sentry, PostHog | not done | No Blood clients |
| Settings from the environment and `.env` | package | `config`. Not tested here |
| Feature flags | done | `Flags` |
| Translations and languages | done | `Messages`, `Languages` |
| Tests without a socket | package | `http.call` |
| Test client with cookies | done | `Browser` |
| One server on every core | done | `on_cores`. Only Linux spreads the connections |
| Handlers that wait without holding up others | done | `sleep`, `work`, `readable`. The handler runs again after a wait |
| io_uring on Linux | done | The default where the system allows it, epoll elsewhere |
| Command line tool, generators | not done | The compiler and `blood pkg` do most of it |
| Hot reload, REPL, dev server | not done | Not written |
| Hosting presets | not done | A server is one file to copy |
| Single-file builds | package | `blood build --release` |
