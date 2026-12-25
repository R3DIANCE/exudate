"""Compares servers over loopback HTTP: http_bench.py CONFIG.json OHA ROUNDS SECONDS

CONFIG.json maps a name to the command that starts a server; the port and the mode ("" or "cors") are
appended. Servers take turns, in a new order every round, one at a time. Nothing else should run.
"""
import json, os, random, socket, subprocess, sys, time, urllib.request

config, oha, rounds, seconds = json.load(open(sys.argv[1])), sys.argv[2], int(sys.argv[3]), sys.argv[4]
BODY = '{"title":"Buy milk","tags":["home","food"]}'
USER = {"id": 42, "verbose": True, "name": "user 42"}
NOTE = {"id": 1, "title": "Buy milk", "tags": ["home", "food"]}
CASES = {
    "text": ("", "/plain", [], "Hello, World!"),
    "path and query, JSON out": ("", "/users/42?verbose=true", [], USER),
    "JSON in, checked, JSON out": ("", "/notes", ["-m", "POST", "-T", "application/json", "-d", BODY], NOTE),
    "CORS": ("cors", "/users/42?verbose=true", ["-H", "Origin: https://app.example"], USER),
}


def usage(pid):
    """Processor seconds and resident bytes of a process."""
    if os.name == "nt":
        q = f"$p=Get-Process -Id {pid}; \"$($p.CPU) $($p.WorkingSet64) $($p.PrivateMemorySize64)\""
        cpu, rss, private = subprocess.check_output(["pwsh", "-NoProfile", "-Command", q], text=True).split()
        return float(cpu.replace(",", ".")), int(rss), int(private)
    f = open(f"/proc/{pid}/stat").read().rsplit(")", 1)[1].split()
    rss = int(f[21]) * os.sysconf("SC_PAGE_SIZE")
    return (int(f[11]) + int(f[12])) / os.sysconf("SC_CLK_TCK"), rss, rss


def request(port, path, extra):
    r = urllib.request.Request(f"http://127.0.0.1:{port}{path}")
    if "-d" in extra:
        r.data, r.method = BODY.encode(), "POST"
        r.add_header("Content-Type", "application/json")
    if "-H" in extra:
        r.add_header("Origin", "https://app.example")
    return urllib.request.urlopen(r, timeout=2)


running, port = {}, 47310
try:
    for name, command in config.items():
        for mode in ("", "cors"):
            port += 1
            began = time.perf_counter()
            p = subprocess.Popen(command + [str(port)] + ([mode] if mode else []), stdout=subprocess.DEVNULL, env={**os.environ, "NODE_ENV": "production"})
            while True:
                try:
                    # Windows needs half a second to refuse a connection, so do not wait for that.
                    socket.create_connection(("127.0.0.1", port), timeout=0.01).close()
                    request(port, "/plain", []).read()
                    break
                except OSError:
                    if p.poll() is not None or time.perf_counter() - began > 20:
                        sys.exit(f"{name} does not start")
                    time.sleep(0.002)
            running[name, mode] = p, port, (time.perf_counter() - began) * 1000

    # The same answer from everyone, or the numbers mean nothing.
    for (name, mode), (p, port, _) in running.items():
        for case, (m, path, extra, want) in CASES.items():
            if m != mode:
                continue
            with request(port, path, extra) as r:
                got = r.read().decode()
                got = got if isinstance(want, str) else json.loads(got)
                if got != want or r.status != 200 or m == "cors" and r.headers["Access-Control-Allow-Origin"] != "https://app.example":
                    sys.exit(f"{name}, {case}: {r.status} {got} {r.headers}")
        if not mode:
            for path, extra in (("/users/x?verbose=true", []), ("/users/1", [])):
                try:
                    sys.exit(f"{name} took {path}: {request(port, path, extra).status}")
                except urllib.error.HTTPError as e:
                    print(f"{name} {path} {e.code}", file=sys.stderr)

    idle = {n: usage(running[n, ""][0].pid) for n in config}
    results = {}
    for round_no in range(rounds):
        for case, (mode, path, extra, _) in CASES.items():
            names = list(config)
            random.shuffle(names)
            for name in names:
                p, port, _ = running[name, mode]
                before = usage(p.pid)[0]
                out = json.loads(subprocess.check_output(
                    [oha, "-c", "64", "-z", seconds + "s", "--no-tui", "--output-format", "json"] + extra + [f"http://127.0.0.1:{port}{path}"]))
                cpu = usage(p.pid)[0] - before
                codes = out["statusCodeDistribution"]
                assert set(codes) == {"200"}, (name, case, codes)
                n = codes["200"]
                results.setdefault((case, name), []).append(
                    (out["summary"]["requestsPerSec"], out["latencyPercentiles"]["p50"] * 1e6, out["latencyPercentiles"]["p99"] * 1e6, cpu / n * 1e6))
    print("| request | server | requests/s, median | lowest to highest | p50 us | p99 us | processor us per request |\n|---|---|---|---|---|---|---|")
    for case in CASES:
        for name in config:
            r = sorted(results[case, name])
            mid = lambda i: sorted(x[i] for x in r)[len(r) // 2]
            print(f"| {case} | {name} | {mid(0):,.0f} | {r[0][0]:,.0f} to {r[-1][0]:,.0f} | {mid(1):.0f} | {mid(2):.0f} | {mid(3):.1f} |")
    print("\n| server | first answer after | memory at start | memory after the load |\n|---|---|---|---|")
    for name in config:
        p, _, ms = running[name, ""]
        after = usage(p.pid)
        print(f"| {name} | {ms:.0f} ms | {idle[name][1] / 1e6:.1f} MB ({idle[name][2] / 1e6:.1f} private) | {after[1] / 1e6:.1f} MB ({after[2] / 1e6:.1f} private) |")
finally:
    for p, _, _ in running.values():
        p.kill()
        p.wait()
