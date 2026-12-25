# exudate.observe

Layers for [exudate](https://github.com/R3DIANCE/exudate) that show what a server does: one log line per request, metrics for Prometheus, and traces.

```blood
@derive(http.Api)
service Shop {
    @http.get(path: "/orders/{id}")
    fn order(id: u64) -> str
}

layer ShopLive: Shop {
    fn order(id: u64) -> str { "order $id" }
}

fn main() fails { std.sys.IoError, std.os.Errno, http.RouteConflict } {
    provide {
        std.sys.Host, exudate.Visit.Live, ShopLive, Shop.Http.App,
        exudate.observe.Meters.Live("shop"), exudate.observe.Trace.Live, std.Log.Null, log.Stderr(log.Stderr.Config {}),
        exudate.observe.Traced(exudate.observe.TracedConfig {}),
        exudate.observe.AccessLog(exudate.observe.AccessLogConfig {}),
        exudate.observe.Measured(exudate.observe.MeasuredConfig { token: "for-prometheus" }),
        exudate.Requests(exudate.RequestsConfig {}),
    } {
        http.serve(8080)?
    }
}
```

| Layer | What it does |
| --- | --- |
| `AccessLog` | Writes method, path, route, status, time, size, request id and caller to `std.Log`. Never the query |
| `Measured`, `Meters.Live` | Counts and times requests by route, and serves `/metrics` in the OpenMetrics format. `Meters.count`, `gauge` and `time` add your own numbers |
| `Traced`, `Trace.Live` | A span per request, as a child of the caller's W3C `traceparent`. `traceparent()` is the header for your own calls |

Where logs and spans go is up to the `std.Log` you provide. To send them to an OpenTelemetry collector, provide `log.otlp.Exporter` from Blood's `log.otlp` package, inside `log.otlp.with_worker`; a test of this package does that. Metrics are for Prometheus only and are not sent over OTLP.

## Set up

Blood asks you to approve what a package may do. In your `package.blood`:

```blood
    caps: [.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio]
    deps: [
        Dep { name: "http", source: .Blood, caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler] }
        Dep { name: "log", source: .Blood, caps: [.Clock, .Env, .Fs, .Stdio] }
        Dep { name: "exudate", source: .Git { url: "https://github.com/R3DIANCE/exudate.git", tag: "v0.1.1", path: "exudate" }, caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler] }
        Dep { name: "exudate.observe", source: .Git { url: "https://github.com/R3DIANCE/exudate.git", tag: "v0.1.1", path: "observe" }, caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler] }
    ]
    grants: [
        Grant { via: ["exudate", "schedule"], caps: [.Clock] }
        Grant { via: ["http", "tls"], caps: [.Fs] }
        Grant { via: ["http", "tls.io"], caps: [.Fs, .Net] }
    ]
```

Then run `blood pkg lock`.

MIT licence.
