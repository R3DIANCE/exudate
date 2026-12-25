# exudate.data

Keeps what a server must not forget in a SQL database, through Blood's `sql` service: sessions and idempotency keys for [exudate](https://github.com/R3DIANCE/exudate), a job queue, locks, and workflows that go on after a crash.

```blood
fn main() fails { sql.Error, std.sys.IoError } {
    provide { std.sys.Host, sql.sqlite.Memory } {
        let _ = sql.migrate([exudate.data.migration(1)])?
        let now: u64 = 1_000

        let _ = exudate.data.add_job("mail-7", "mails", "{\"to\":\"ada\"}", now)?
        if exudate.data.claim_job("mails", "worker-1", now)? is .Some(job) {
            std.sys.Stdio.write_out("sending ${job.body}\n")?
            let _ = exudate.data.finish_job(job)?
        }

        if exudate.data.lock("nightly", "worker-1", 60, now)? {
            let _ = exudate.data.unlock("nightly", "worker-1")?
        }
    }
}
```

| Part | What it does |
| --- | --- |
| `migration(version)` | The tables, as a step among your own `sql.migrate` steps. Their names start with `exudate_` |
| `SqlSessions`, `SqlOnce` | The stores behind `exudate.Sessions` and `exudate.Once`. `clean_up` removes what has expired |
| `add_job`, `claim_job`, `finish_job`, `fail_job`, `failed_jobs`, `retry_job` | A queue. A job added in a transaction exists only when it commits (an outbox), and one whose worker vanished comes back |
| `lock`, `unlock` | One owner at a time, until it runs out |
| `step`, `step_wait`, `forget_run` | A workflow: finished steps are not run again after a restart |

A job can run twice when a worker dies between the work and `finish_job`. Make jobs so that this does no harm.

## Set up

In your `package.blood`, with SQLite:

```blood
    caps: [.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio]
    deps: [
        Dep { name: "sql", source: .Blood, caps: [.Clock] }
        Dep { name: "sql.sqlite", source: .Blood, caps: [.Clock, .Fs, .Stdio] }
        Dep { name: "exudate.data", source: .Git { url: "https://github.com/R3DIANCE/exudate.git", tag: "v0.1.0", path: "data" }, caps: [.Clock] }
    ]
    grants: [
        Grant { via: ["sql.sqlite", "bsqlite"], caps: [.Clock, .Fs, .Stdio] }
    ]
```

Then run `blood pkg lock`.

It is tested with SQLite. The statements are plain SQL and should work with `sql.pg`, but **PostgreSQL is not tested**.

MIT licence.
