"""Measures one profile for several entries on this machine, with HttpArena's own scripts.

    python run.py HTTPARENA_DIR PROFILE ROUNDS OUT.json ENTRY..

Every round measures every entry once, in an order that shifts from round to round and turns around
every second time, so that a machine that gets slower or faster hits all entries alike.
An entry like `exudate@COMMIT` is that commit of exudate, and `exudate@COMMIT:bare` its server started as `server bare`.
"""
import json, os, pathlib, platform, re, shutil, subprocess, sys, time

arena, profile, rounds, out, *entries = sys.argv[1:]
arena, rounds, here = pathlib.Path(arena).resolve(), int(rounds), pathlib.Path(__file__).resolve().parent


def run(*cmd, **kw): return subprocess.run(cmd, cwd=arena, text=True, **kw)


def folder(entry):
    """The folder in frameworks/ of an entry; made from arena/entry for one of ours."""
    if not entry.startswith("exudate@"): return entry
    commit = entry.split("@")[1].split(":")[0]
    name = "exudate-" + commit[:10]
    to = arena / "frameworks" / name
    if not to.exists():
        shutil.copytree(here / "entry", to)
        d = to / "Dockerfile"
        d.write_text(re.sub("ARG EXUDATE=.*", f"ARG EXUDATE={commit}", d.read_text()))
    return name


def entry_args(entry): return entry.split(":")[1] if ":" in entry else ""


def cores():
    """Two whole cores as CPU lists: one for the server, one for the load."""
    pairs = {}
    for line in subprocess.check_output(["lscpu", "-p=cpu,core"], text=True).splitlines():
        if line[0] != "#":
            cpu, core = line.split(",")
            pairs.setdefault(core, []).append(cpu)
    full = list(pairs.values())
    if len(full) >= 2 and len(full[0]) >= 2: return ",".join(full[0][:2]), ",".join(full[1][:2]), True
    flat = [c for p in full for c in p]
    return ",".join(flat[:2]), ",".join(flat[2:4]), False


server, load, smt = cores()
env = dict(os.environ, HOST_PROFILE="exudate", ARENA_SERVER_CPUS=server, ARENA_LOAD_CPUS=load, SKIP_TUNE="true",
           RUNS=os.environ.get("RUNS", "2"), COOLDOWN_TEST="0", COOLDOWN_RUN="1", DURATION=os.environ.get("DURATION", "5s"))
shutil.copy(here / "host.sh", arena / "scripts/lib/hosts/exudate.sh")
names = {e: folder(e) for e in entries}

built, why = {}, {}
for e, n in names.items():
    t = time.time()
    r = run("docker", "build", "-q", "-t", f"httparena-{n}", f"frameworks/{n}", capture_output=True)
    built[e] = r.returncode == 0
    print(f"{'built' if built[e] else 'NOT built'} {e} in {time.time() - t:.0f} s", flush=True)
    if not built[e]:
        why[e] = "does not build: " + "\n".join(r.stderr.splitlines()[-15:])
        print(why[e])
    else:
        # The image exists: benchmark.sh need not ask Docker to build it again.
        b = arena / "frameworks" / n / "build.sh"
        b.write_text("#!/bin/sh\nexit 0\n"); b.chmod(0o755)
    run("docker", "builder", "prune", "-af", capture_output=True)

rows = {e: [] for e in entries}
ready = [e for e in entries if built[e]]
for r in range(rounds):
    order = ready[r % len(ready):] + ready[:r % len(ready)]
    if r % 2: order.reverse()
    for e in order:
        shutil.rmtree(arena / "results-hosts/exudate", ignore_errors=True)
        t = time.time()
        p = run("./scripts/benchmark.sh", names[e], profile, "--save", env=dict(env, FRAMEWORK_CMD_ARGS=entry_args(e)), stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        got = {f"{profile}-{f.parent.name}": json.loads(f.read_text()) for f in (arena / "results-hosts/exudate").glob(f"{profile}/*/*.json")}
        if got: rows[e].append(got)
        else:
            why[e] = "\n".join(p.stdout.splitlines()[-25:])
        shown = {k: (v["rps"], v["cpu"], v["memory"], v["p99_latency"], v.get("cpu_per_req_us")) for k, v in got.items()}
        print(f"round {r + 1} {e}: {shown or why[e]} ({time.time() - t:.0f} s)", flush=True)

cpu = re.search(r"Model name:\s*(.+)", subprocess.check_output(["lscpu"], text=True))[1]
json.dump({"profile": profile, "cpu": cpu, "threads": os.cpu_count(), "server": server, "load": load, "whole_cores": smt,
           "kernel": platform.release(), "when": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()), "rows": rows, "missing": why},
          open(out, "w"), indent=1)
