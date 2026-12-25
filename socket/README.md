# exudate.socket

WebSockets with rooms, and server-sent events with topics, for [exudate](https://github.com/R3DIANCE/exudate) and any other app on Blood's `http`.

Your app first answers the route like any GET. So sign-in, limits and sessions work for connections too, and the answer says who it is.

```blood
layer Chat: exudate.socket.Sockets needs { exudate.socket.Rooms } {
    fn opened(id: u64, who: str) { exudate.socket.Rooms.join("all", id) }
    fn message(id: u64, m: exudate.socket.Message) { exudate.socket.Rooms.publish("all", m) }
    fn closed(id: u64, code: u16) {}
}

@derive(http.Api)
service Door {
    @http.get(path: "/ws")
    fn enter(name: str) -> str
}

layer DoorLive: Door {
    fn enter(name: str) -> str { name.clone() }
}

fn main() fails { std.sys.IoError, http.RouteConflict } {
    provide {
        std.sys.Host, std.tasks.PoolTasks, exudate.socket.Rooms.Live(exudate.socket.RoomsConfig {}), Chat,
        DoorLive, Door.Http.App, http.Exchange.FromApp, exudate.socket.Gate(exudate.socket.GateConfig {}),
        http.Ticker.None, http.SseHub.None, http.WorkerLane.None, http.PipeLane.None,
    } {
        scope {
            let sockets = fork { exudate.socket.serve_sockets(exudate.socket.RoomsConfig {})? }
            let served: Option<()> = try http.serve_exchange(8080)
            exudate.socket.Rooms.stop()
            sockets.join()?
            if served is .None { std.sys.Stdio.eprintln("The server could not run.") }
        }
    }
}
```

Open a few pages on `http://127.0.0.1:8080` and connect them with `new WebSocket("ws://127.0.0.1:8080/ws?name=ada")`.

| Part | What it does |
| --- | --- |
| `Gate` | Turns a route into a WebSocket. Refuses pages of other sites |
| `Sockets` | What your app does when a connection opens, says something or closes |
| `Rooms` | Send to one, publish to a room, join, leave, hang up. From any thread. A frame is encoded once per room |
| `serve_sockets` | Serves all connections on one thread. Asks quiet clients whether they are there, and drops those that read too slowly |
| `Streams` | Turns a route into server-sent events. The body of its answer lists the topics the client may hear, one per line. Send with `http.SseHub.publish` |

## Set up

In your `package.blood`:

```blood
    caps: [.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio]
    deps: [
        Dep { name: "http", source: .Blood, caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler] }
        Dep { name: "exudate.socket", source: .Git { url: "https://github.com/R3DIANCE/exudate.git", tag: "v0.2.0", path: "socket" }, caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler] }
    ]
    grants: [
        Grant { via: ["http", "schedule"], caps: [.Clock] }
        Grant { via: ["http", "tls"], caps: [.Fs] }
        Grant { via: ["http", "tls.io"], caps: [.Fs, .Net] }
    ]
```

Then run `blood pkg lock`.

## Limits

- Connections are plain. For `wss://`, end TLS at a proxy in front.
- No compression of messages (`permessage-deflate`).
- Rooms live in one process.

MIT licence.
