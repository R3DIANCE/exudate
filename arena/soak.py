#!/usr/bin/env python3
"""Mistreats the arena server. Needs Python only, and a server built with `blood build bench/arena`.

  soak.py fuzz SERVER DATASET CASES [WAY..]     same damaged input to every way of serving; replies must agree
  soak.py big SERVER DATASET COUNT [WAY..]      requests far too long; the refusal must reach the client
  soak.py late SERVER DATASET COUNT [WAY..]     the same, from clients that go on sending for seconds
  soak.py soak SERVER DATASET MINUTES WAY       good, slow, rude and broken clients at once; memory must not grow

A WAY is an argument of the server: std (the loop of Blood's http), poll or ring. SEED=n repeats a run."""
import os, random, re, socket, struct, subprocess, sys, threading, time, multiprocessing as mp

HOST = "127.0.0.1"


def free_port():
    with socket.socket() as s:
        s.bind((HOST, 0))
        return s.getsockname()[1]


class Server:
    def __init__(self, exe, data, way):
        self.way, self.port = way, free_port()
        self.p = subprocess.Popen([exe, str(self.port), data, way])
        for _ in range(100):
            try:
                socket.create_connection((HOST, self.port), 1).close()
                return
            except OSError:
                if self.p.poll() is not None: break
                time.sleep(0.05)
        self.stop()
        sys.exit(f"{way}: the server did not start")

    def stop(self):
        if self.p.poll() is None: self.p.kill()
        self.p.wait()

    def memory(self):
        """MiB in use, open files. 0 where /proc is missing."""
        try:
            kb = int(re.search(r"VmRSS:\s+(\d+)", open(f"/proc/{self.p.pid}/status").read())[1])
            return kb / 1024, len(os.listdir(f"/proc/{self.p.pid}/fd"))
        except OSError:
            return 0.0, 0


def dial(port, timeout=8.0):
    s = socket.create_connection((HOST, port), timeout)
    s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    return s


# --- requests ---

def good(r):
    """A right request, and the body its reply must have (None: any)."""
    a, b = r.randrange(-10**6, 10**6), r.randrange(10**6)
    k = r.randrange(7)
    if k == 0: return f"GET /baseline11?a={a}&b={b} HTTP/1.1\r\nHost: x\r\n\r\n".encode(), str(a + b)
    if k == 1:
        c = str(r.randrange(10**9))
        return f"POST /baseline11?a={a}&b={b} HTTP/1.1\r\nHost: x\r\nContent-Length: {len(c)}\r\n\r\n{c}".encode(), str(a + b + int(c))
    if k == 2:
        c, out = str(r.randrange(10**9)), ""
        at = 0
        while at < len(c):
            n = r.randrange(1, 5)
            part = c[at:at + n]
            out += f"{len(part):x}\r\n{part}\r\n"
            at += n
        return f"POST /baseline11?a={a}&b={b} HTTP/1.1\r\nHost: x\r\nTransfer-Encoding: chunked\r\n\r\n{out}0\r\n\r\n".encode(), str(a + b + int(c))
    if k == 3: return f"GET /json/{r.randrange(60)}?m=3 HTTP/1.1\r\nHost: x\r\nAccept-Encoding: {r.choice(['gzip', 'zstd', 'br', ''])}\r\n\r\n".encode(), None
    if k == 4:
        v = "[" + ",".join(str(r.randrange(100)) for _ in range(r.randrange(1, 400))) + "]"
        return f"POST /json?k=0 HTTP/1.1\r\nHost: x\r\nContent-Type: application/json\r\nContent-Length: {len(v)}\r\n\r\n{v}".encode(), "[" + ",".join(reversed(v[1:-1].split(","))) + "]"
    if k == 5: return b"GET /nothing/here HTTP/1.1\r\nHost: x\r\n\r\n", None
    return f"GET /baseline11?a={a}&b={b} HTTP/1.1\r\nHost: x\r\nX-Pad: {'p' * r.randrange(3000)}\r\n\r\n".encode(), str(a + b)


TOKENS = [b"\r\n", b"\r", b"\n", b"\r\n\r\n", b"\0", b" ", b"\t", b":", b"Content-Length: 5\r\n", b"Transfer-Encoding: chunked\r\n", b"Connection: close\r\n",
          b"Expect: 100-continue\r\n", b"0\r\n\r\n", b"ffffffffffffffff\r\n", b"-1", b"%00", b"%", b"\xff", b"HTTP/1.0", b"HTTP/2.0", b"Host: y\r\n", b"GET / HTTP/1.1\r\nHost: x\r\n\r\n",
          b"PRI * HTTP/2.0\r\n\r\nSM\r\n\r\n", b"Upgrade: h2c\r\nConnection: Upgrade\r\n", b";ext=\"a\"", b"x" * 9000, b"a: b\r\n" * 300, b"HEAD", b"OPTIONS", b"CONNECT"]


def damaged(r):
    """A few requests with a few things wrong, and the pieces to send them in."""
    text = bytearray(b"".join(good(r)[0] for _ in range(r.randrange(1, 5))))
    for _ in range(r.randrange(0, 5)):
        if not text: break
        at, k = r.randrange(len(text)), r.randrange(6)
        if k == 0: text[at] = r.randrange(256)
        elif k == 1: text[at] ^= 1 << r.randrange(8)
        elif k == 2: del text[at:at + r.randrange(1, 40)]
        elif k == 3: text[at:at] = r.choice(TOKENS)
        elif k == 4:
            here = r.randrange(len(text))
            text[at:at] = text[here:here + r.randrange(1, 200)]
        else: del text[at:]
    cuts = sorted(r.randrange(len(text) + 1) for _ in range(r.choice([0, 0, 1, 3])))
    return [bytes(text[a:b]) for a, b in zip([0] + cuts, cuts + [len(text)])]


def exchange(port, parts, pause):
    """What comes back when the client says all of it and then closes its side. The second is false when
    the connection was reset, which may cost the end of the reply."""
    got, whole = bytearray(), True
    try:
        s = dial(port)
    except OSError:
        return b"", False
    with s:
        try:
            for i, p in enumerate(parts):
                if i and pause: time.sleep(pause)
                s.sendall(p)
            s.shutdown(socket.SHUT_WR)
        except OSError: whole = False
        try:
            while True:
                b = s.recv(65536)
                if not b: break
                got += b
        except socket.timeout: return bytes(got) + b"<no end>", True
        except OSError: whole = False
    got = re.sub(rb"Date: [^\r]*", b"Date:", bytes(got))
    # Sent only when the body has not come yet.
    got = got.replace(b"HTTP/1.1 100 Continue\r\n\r\n", b"")
    # When several things are wrong, which one is told depends on how much had arrived when the server looked.
    return re.sub(rb"(?s)HTTP/1\.1 (4\d\d|501|505)[^\r]*\r\n(?:[^\r\n]+\r\n)*?Connection: close\r\n.*", b"HTTP/1.1 refused, closed", got), whole


def replies(data, limit=10**9):
    """The status and body of every reply in `data`, which must be whole replies one after the other."""
    out = []
    while data and len(out) < limit:
        head, sep, rest = data.partition(b"\r\n\r\n")
        m = re.match(rb"HTTP/1\.1 (\d{3})[^\r\n]*\r\n", head + b"\r\n")
        if not sep or not m: raise ValueError(f"no reply: {data[:80]!r}")
        n = re.search(rb"(?i)\r\ncontent-length: *(\d+)", head)
        n = int(n[1]) if n else 0
        if len(rest) < n: raise ValueError("a reply is cut off")
        out.append((int(m[1]), rest[:n]))
        data = rest[n:]
    return out


def fuzz_part(ports, seed, cases, out):
    r, bad, seen = random.Random(seed), [], {}
    for case in range(cases):
        parts = damaged(r)
        pause = 0.002 if len(parts) > 1 and case % 4 == 0 else 0
        all_ = [exchange(p, parts, pause) for p in ports.values()]
        first, sure = all_[0]
        for (way, _), (data, whole) in zip(ports.items(), all_):
            same = data == first if whole and sure else data.startswith(first) or first.startswith(data)
            if not same or data.endswith(b"<no end>"):
                bad.append(f"seed {seed} case {case} {way}\n  sent {parts!r:.700}\n  {list(ports)[0]}: {first!r:.300} .. {first[-200:]!r}\n  {way}: {data!r:.300} .. {data[-200:]!r}")
        for m in re.findall(rb"HTTP/1\.1 (\d{3})", first): seen[m.decode()] = seen.get(m.decode(), 0) + 1
        if case % 50 == 0:
            for way, p in ports.items():
                data, _ = exchange(p, [b"GET /baseline11?a=20&b=22 HTTP/1.1\r\nHost: x\r\n\r\n"], 0)
                if not data.endswith(b"\r\n\r\n42"): bad.append(f"seed {seed} case {case} {way}: no answer to a good request any more")
        if len(bad) > 5: break
    out.put((bad, seen))


def fuzz(exe, data, cases, ways):
    seed = int(os.environ.get("SEED") or random.randrange(10**9))
    servers = [Server(exe, data, w) for w in ways]
    try:
        ports, out, n = {s.way: s.port for s in servers}, mp.Queue(), 8
        began = time.time()
        ps = [mp.Process(target=fuzz_part, args=(ports, seed + i, cases // n, out)) for i in range(n)]
        for p in ps: p.start()
        done = [out.get() for _ in ps]
        for p in ps: p.join()
        bad = [b for d in done for b in d[0]]
        seen = {}
        for d in done:
            for k, v in d[1].items(): seen[k] = seen.get(k, 0) + v
        print(f"seed {seed}: {cases // n * n} inputs to {', '.join(ways)} in {time.time() - began:.0f} s, replies by status {dict(sorted(seen.items()))}, {len(bad)} differ")
        for b in bad[:8]: print(b)
        for s in servers:
            if s.p.poll() is not None: bad.append(s.way); print(f"{s.way}: the server is gone, exit {s.p.returncode}")
    finally:
        for s in servers: s.stop()
    return 1 if bad else 0


def big_part(port, seed, count, out):
    r, lost, how = random.Random(seed), 0, {}
    for i in range(count):
        ask = b"GET /" + b"x" * r.randrange(20_000, 300_000) + b" HTTP/1.1\r\nHost: x\r\n\r\nGET / HTTP/1.1\r\nHost: x\r\n\r\n"
        if i % 2: ask = good(r)[0] + ask
        got, step = b"", "connect"
        try:
            with dial(port) as s:
                step = "send"; s.sendall(ask)
                step = "receive"
                while b := s.recv(65536): got += b
                step = "end"
        except OSError as e: step += f" {type(e).__name__}"
        if b"HTTP/1.1 4" not in got or step != "end":
            lost += 1
            how[f"{step}, {len(got)} bytes"] = how.get(f"{step}, {len(got)} bytes", 0) + 1
    out.put((lost, how))


def big(exe, data, count, ways):
    failed = 0
    for way in ways:
        s, out = Server(exe, data, way), mp.Queue()
        ps = [mp.Process(target=big_part, args=(s.port, i, count // 16, out)) for i in range(16)]
        for p in ps: p.start()
        done = [out.get() for _ in ps]
        for p in ps: p.join()
        s.stop()
        lost, how = sum(d[0] for d in done), {}
        for d in done:
            for k, v in d[1].items(): how[k] = how.get(k, 0) + v
        print(f"{way}: {count // 16 * 16} refused, {lost} answers lost {how or ''}")
        failed += lost
    return 1 if failed else 0


def late_part(port, seed, count, out):
    """Goes on sending what was refused long ago, in pieces, and only then looks for the reply."""
    r, done = random.Random(seed), {}
    for i in range(count):
        kind = r.choice(["line", "body", "headers"])
        size, pause = r.randrange(30_000, 400_000), r.choice([0, 0.001, 0.01, 0.1, 0.4, 0.9])
        if kind == "line": ask = b"GET /" + b"x" * size + b" HTTP/1.1\r\nHost: x\r\n\r\n"
        elif kind == "body": ask = b"POST /baseline11 HTTP/1.1\r\nHost: x\r\nContent-Length: 90000000\r\n\r\n" + b"x" * size
        else: ask = b"GET / HTTP/1.1\r\nHost: x\r\n" + b"X-A: b\r\n" * (size // 8) + b"\r\n"
        piece = len(ask) // r.randrange(2, 10) + 1
        got, step, from_ = b"", "ok", time.monotonic()
        try:
            with dial(port, 40) as s:
                try:
                    for at in range(0, len(ask), piece):
                        s.sendall(ask[at:at + piece]); time.sleep(pause)
                except OSError as e: step = f"send {type(e).__name__}"
                while b := s.recv(65536): got += b
        except OSError as e: step = step if step != "ok" else f"receive {type(e).__name__}"
        if not got.startswith(b"HTTP/1.1 4"): step += ", no reply"
        long = "over 2 s" if time.monotonic() - from_ > 2 else "under 2 s"
        done[long, step] = done.get((long, step), 0) + 1
    out.put(done)


def late(exe, data, count, ways):
    failed = 0
    for way in ways:
        s, out = Server(exe, data, way), mp.Queue()
        ps = [mp.Process(target=late_part, args=(s.port, i, count // 64, out)) for i in range(64)]
        for p in ps: p.start()
        all_ = {}
        for _ in ps:
            for k, v in out.get().items(): all_[k] = all_.get(k, 0) + v
        for p in ps: p.join()
        s.stop()
        print(way, *(f"{k[0]}: {k[1]}: {v};" for k, v in sorted(all_.items())), flush=True)
        # Blood's own loop is there to compare with.
        if way != "std": failed += sum(v for k, v in all_.items() if k[1] != "ok")
    return 1 if failed else 0


# --- soak ---

def polite(port, r, count):
    """Keeps a connection, sends several requests at once and checks every reply."""
    with dial(port, 30) as s:
        for _ in range(r.randrange(1, 40)):
            asked = [good(r) for _ in range(r.choice([1, 1, 4, 16]))]
            if r.random() < 0.15:
                ms = r.randrange(1, 30)
                asked.insert(r.randrange(len(asked) + 1), (f"GET /delay/{ms} HTTP/1.1\r\nHost: x\r\n\r\n".encode(), str(ms)))
            s.sendall(b"".join(a for a, _ in asked))
            got, f = [], s.makefile("rb")
            for _ in asked:
                status = int(f.readline().split()[1])
                n = 0
                while (line := f.readline()) not in (b"\r\n", b""):
                    if line.lower().startswith(b"content-length:"): n = int(line[15:])
                got.append((status, f.read(n)))
            f.close()
            for (sent, want), (status, body) in zip(asked, got):
                count["replies"] += 1
                if want is not None and (status != 200 or body.decode() != want):
                    count["wrong"] += 1
                    print(f"wrong: {sent[:200]!r} gave {status} {body[:100]!r}, not {want[:100]!r}", flush=True)


def rude(port, r, count):
    """Asks for a lot and goes away in the middle."""
    with dial(port) as s:
        k = r.randrange(5)
        if k == 0: s.sendall(b"GET /json/50 HTTP/1.1\r\nHost: x\r\n\r\n" * r.randrange(1, 200))
        elif k == 1: s.sendall(b"GET /delay/%d HTTP/1.1\r\nHost: x\r\n\r\n" % r.randrange(1, 2000) * r.randrange(1, 20))
        elif k == 2: s.sendall(good(r)[0][:r.randrange(1, 60)])
        elif k == 3: s.sendall(b"POST /json?k=1 HTTP/1.1\r\nHost: x\r\nContent-Length: 900000\r\n\r\n" + b"[" * r.randrange(200000))
        else:
            s.sendall(b"GET /json/50 HTTP/1.1\r\nHost: x\r\n\r\n" * 50)
            s.recv(r.randrange(1, 5000))
        if r.random() < 0.5: s.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("hh" if os.name == "nt" else "ii", 1, 0))
        if r.random() < 0.5: time.sleep(r.random() / 50)
    count["left"] += 1


def slow(port, r, count):
    """Sends a request a few bytes at a time."""
    ask, want = good(r)
    with dial(port, 30) as s:
        for i in range(0, min(len(ask), 60), 6):
            s.sendall(ask[i:i + 6])
            time.sleep(0.01)
        s.sendall(ask[60:])
        s.shutdown(socket.SHUT_WR)
        data = b""
        while b := s.recv(65536): data += b
    got = replies(data)
    if len(got) != 1 or want is not None and got[0][1].decode() != want:
        count["wrong"] += 1
        print(f"wrong: {ask[:200]!r} in pieces gave {got!r:.300}", flush=True)
    count["slow"] += 1


def broken(port, r, count):
    exchange(port, damaged(r), 0)
    count["broken"] += 1


def soak_part(port, seed, until, out):
    count = {"replies": 0, "wrong": 0, "left": 0, "slow": 0, "broken": 0, "refused": 0}

    def go(k):
        r = random.Random(seed * 100 + k)
        what = [polite, polite, rude, slow, broken][k % 5]
        while time.time() < until:
            try: what(port, r, count)
            except (OSError, ValueError, IndexError) as e:
                if what in (polite, slow):
                    count["wrong"] += 1
                    print(f"{what.__name__}: {type(e).__name__} {e}", flush=True)
                    time.sleep(0.1)

    ts = [threading.Thread(target=go, args=(k,)) for k in range(10)]
    for t in ts: t.start()
    for t in ts: t.join()
    out.put(count)


def soak(exe, data, minutes, way):
    seed, s, out = int(os.environ.get("SEED") or random.randrange(10**6)), Server(exe, data, way), mp.Queue()
    print(f"{way}, seed {seed}, {minutes} minutes", flush=True)
    began = time.time()
    until = began + minutes * 60
    ps = [mp.Process(target=soak_part, args=(s.port, seed + i, until, out)) for i in range(3)]
    try:
        for p in ps: p.start()
        marks = []
        step = max(minutes * 60 / 24, 5)
        while time.time() < until - 1 and s.p.poll() is None:
            time.sleep(min(step, max(until - time.time(), 0.1)))
            marks.append(s.memory())
            print(f"{time.time() - began:6.0f} s  {marks[-1][0]:7.1f} MiB  {marks[-1][1]:5} files", flush=True)
        done = [out.get(timeout=120) for _ in ps]
        for p in ps: p.join()
        total = {k: sum(d[k] for d in done) for k in done[0]}
        time.sleep(3)
        rest = s.memory()
        print(f"afterwards {rest[0]:.1f} MiB, {rest[1]} files; {total}")
        ok = s.p.poll() is None and total["wrong"] == 0 and total["replies"] > 0
        # Growth of the second half over the first, once the pools are filled.
        early, late = marks[len(marks) // 4: len(marks) // 2], marks[len(marks) // 2:]
        if early and early[0][0] > 0:
            a, b = sum(m[0] for m in early) / len(early), sum(m[0] for m in late) / len(late)
            print(f"second quarter {a:.1f} MiB, second half {b:.1f} MiB")
            if b > a * 1.1 + 2: ok = False; print("memory grows")
        got, _ = exchange(s.port, [b"GET /baseline11?a=20&b=22 HTTP/1.1\r\nHost: x\r\n\r\n"], 0)
        if not got.endswith(b"\r\n\r\n42"): ok = False; print("no answer to a good request any more")
    finally: s.stop()
    print("ok" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    what, exe, data, n, *ways = sys.argv[1:]
    exe, data = os.path.abspath(exe), os.path.abspath(data)
    if what == "fuzz": sys.exit(fuzz(exe, data, int(n), ways or ["std", "poll", "ring"]))
    if what == "big": sys.exit(big(exe, data, int(n), ways or ["std", "poll", "ring"]))
    if what == "late": sys.exit(late(exe, data, int(n), ways or ["std", "poll", "ring"]))
    sys.exit(soak(exe, data, float(n), ways[0]))
