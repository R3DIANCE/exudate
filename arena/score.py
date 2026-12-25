"""HttpArena's HTTP/1.1 composite, for its published results and for local ones.

The formulas are those of site/content/docs/scoring/composite-score.md and scripts/latency_score.py
in github.com/http-arena/HttpArena, at the commit in `pins.env`.

    python score.py published PATH_TO_HTTPARENA [HOW_MANY]
    python score.py local PATH_TO_HTTPARENA FOLDER_WITH_THE_RUN   # tables in Markdown
"""
import json, math, pathlib, re, sys

# json has weight 0 in its first week. With both of a pair, each weighs a half.
WEIGHTS = {"baseline": 1, "limited-conn": 1, "async": 1, "latency-10k": .5, "latency-1m": .5,
           "connections-1m": 1, "json": 0, "json-comp": .5, "json-tls": .5, "8gbit": 1}
FULL_RATE = {"latency-1m": 950_000, "latency-10k": 9_500, "8gbit": 47_500, "connections-1m": 237_500}
FRAMEWORKS = ("flagship", "emerging", "experimental")
AXES = ("routing", "middleware", "request", "response")


def micros(v):
    m = re.match(r"\s*([\d.]+)\s*(us|ms|s)?", str(v or ""))
    return float(m[1]) * {"us": 1, "ms": 1e3, "s": 1e6, None: 1}[m[2]] if m else None


def bytes_of(v, unit_free=1):
    m = re.search(r"([\d.]+)\s*([KMG]?)i?B?", str(v or ""), re.I)
    return float(m[1]) * {"": unit_free, "K": 2**10, "M": 2**20, "G": 2**30}[m[2].upper()] if m else None


def clamp(x): return max(0., min(1., x))


def decade(v, best, decades):
    return clamp(1 - math.log10(max(v, best) / best) / decades) if v and best else 0.


def ratio(v, best): return clamp(best / v) if v and best else 0.


def raw(profile, rows, scale):
    """Points of each entry in one profile before the leader is set to 1000. `rows` has, per entry,
    the results for each number of connections. `scale` is the share of the official rate."""
    out = {}
    if profile in FULL_RATE:
        r = {k: v[0] for k, v in rows.items()}
        def col(name, f=lambda x: x): return {k: f(v.get(name)) for k, v in r.items()}
        cpu, p99, mean = col("cpu_per_req_us"), col("p99_latency", micros), col("avg_latency", micros)
        full = FULL_RATE[profile] * scale
        if profile == "connections-1m":
            ceiling = 1_000_000 * scale
            held = {k: v.get("connections_reached") or v.get("connections_open") or 0 for k, v in r.items()}
            mem = {k: (bytes_of(v.get("memory")) or 0) / held[k] if held[k] else None for k, v in r.items()}
            p50 = col("p50_latency", micros)
            whole = [k for k in r if held[k] >= .999 * ceiling] or list(r)
            best = lambda c: min((c[k] for k in whole if c[k]), default=None)
            for k in r:
                reach = clamp(held[k] / ceiling)
                rate = clamp(r[k]["rps"] / (full * reach)) if reach else 0
                out[k] = reach * rate * .25 * (ratio(cpu[k], best(cpu)) + ratio(mem[k], best(mem)) + decade(p50[k], best(p50), 3) + decade(p99[k], best(p99), 3))
            return out
        best = lambda c: min((x for x in c.values() if x), default=None)
        for k in r:
            out[k] = clamp(r[k]["rps"] / full) * (.5 * ratio(cpu[k], best(cpu)) + .25 * decade(p99[k], best(p99), 3) + .25 * decade(mean[k], best(mean), 1))
        return out
    mean = lambda xs: sum(xs) / len(xs)
    out = {k: mean([x["rps"] for x in v]) for k, v in rows.items()}
    if profile == "json-comp":
        size = {k: mean([bytes_of(x["bandwidth"]) or 0 for x in v]) / out[k] if out[k] else 0 for k, v in rows.items()}
        least = min((s for s in size.values() if s), default=0)
        out = {k: x * (least / size[k]) ** 2 if size[k] else 0 for k, x in out.items()}
    return out


def board(results, completeness, scale=1., profiles=WEIGHTS):
    """{entry: {"score", "points": {profile: 0..1000}}}, best first. `results` is
    {entry: {"PROFILE-CONNECTIONS": row}}."""
    points = {k: {} for k in results}
    for p in profiles:
        rows = {}
        for k, res in results.items():
            mine = [res[x] for x in sorted(res) if re.fullmatch(re.escape(p) + r"-\d+", x)]
            if mine: rows[k] = mine
        if not rows: continue
        got = raw(p, rows, scale)
        top = max(got.values()) or 1
        for k, x in got.items(): points[k][p] = 1000 * x / top
    out = {}
    for k in results:
        c = completeness.get(k)
        factor = 1 - .025 * sum(not c.get(a) for a in AXES) if c else 1
        out[k] = {"score": factor * sum(WEIGHTS[p] * x for p, x in points[k].items()), "points": points[k]}
    return dict(sorted(out.items(), key=lambda kv: -kv[1]["score"]))


def published(arena):
    arena = pathlib.Path(arena)
    results, done, kind = {}, {}, {}
    for f in (arena / "site/data/results").glob("*.json"):
        meta = arena / "frameworks" / f.stem / "meta.json"
        if not meta.exists(): continue
        m = json.loads(meta.read_text("utf8"))
        if m.get("type") not in FRAMEWORKS or m.get("enabled") is False: continue
        results[f.stem] = json.loads(f.read_text("utf8"))["results"]
        done[f.stem], kind[f.stem] = m.get("completeness"), m.get("mode")
    return results, done, kind


LOCAL_SCALE = 1 / 32
MERGED = ("rps", "cpu_per_req_us", "connections_reached", "connections_open", "avg_latency", "p50_latency", "p99_latency", "memory", "bandwidth")


def middle(values):
    s = sorted(values)
    return s[len(s) // 2] if len(s) % 2 else (s[len(s) // 2 - 1] + s[len(s) // 2]) / 2


def number(name, v):
    return micros(v) if "latency" in name else bytes_of(v) if isinstance(v, str) else v


def median_row(rows):
    """The median of every field over the rounds."""
    out = dict(rows[0])
    for f in MERGED:
        got = [number(f, r[f]) for r in rows if r.get(f) not in (None, "")]
        if got: out[f] = middle(got) if f not in ("memory", "bandwidth") else f"{middle(got):.0f}"
    return out


def predict(x, known):
    """The published score for a local score `x`: a straight line through the (local, published) pairs."""
    n = len(known); mx = sum(a for a, _ in known) / n; my = sum(b for _, b in known) / n
    slope = sum((a - mx) * (b - my) for a, b in known) / sum((a - mx) ** 2 for a, _ in known)
    return my + slope * (x - mx)


def ranks_of(values):
    order = sorted(values, key=lambda k: -values[k])
    return {k: i for i, k in enumerate(order, 1)}


def local(arena, folder):
    files = [json.loads(f.read_text("utf8")) for f in sorted(pathlib.Path(folder).rglob("*.json"))]
    runs = {f["profile"]: f for f in files}
    official, done, _ = published(arena)
    table = board(official, done)
    place = {k: i for i, k in enumerate(table, 1)}
    names = list(files[0]["rows"])
    results = {n: {} for n in names}
    for r in runs.values():
        for n, rounds in r["rows"].items():
            for key in {k for x in rounds for k in x}:
                results[n][key] = median_row([x[key] for x in rounds if key in x])
    arena = pathlib.Path(arena)
    for n in names:
        meta = (pathlib.Path(__file__).parent / "entry" if n.startswith("exudate@") else arena / "frameworks" / n) / "meta.json"
        if meta.exists(): done[n] = json.loads(meta.read_text("utf8")).get("completeness")
    ranks = board(results, done, LOCAL_SCALE)
    profiles = [p for p in WEIGHTS if p in runs]
    ours = [n for n in names if n.startswith("exudate@")]
    def short(n):
        if not n.startswith("exudate@"): return n
        commit, _, way = n[8:].partition(":")
        return "**exudate**" if len(ours) < 2 else f"**exudate** {commit[:8]} {way}".rstrip()
    say = lambda *c: print("| " + " | ".join(str(x) for x in c) + " |")
    print("### Ranking\n")
    say("Place", "Entry", "Score", *profiles, "Published place"); say(*["---"] * (len(profiles) + 4))
    for i, (n, v) in enumerate(ranks.items(), 1):
        say(i, short(n), f"{v['score']:.0f}", *(f"{v['points'][p]:.0f}" if p in v["points"] else "-" for p in profiles), place.get(n, "-"))
    print("\n### Measured, median of the rounds (lowest to highest)\n")
    for p in profiles:
        r = runs[p]; fixed = p in FULL_RATE
        print(f"**{p}**, {r['cpu']}, server on threads {r['server']}, load on {r['load']}{'' if r['whole_cores'] else ' (not whole cores)'}\n")
        say("Entry", "Connections", "Requests/s", "CPU", "us CPU/request", "p99", "Memory MiB", "Not 2xx", "Rounds"); say(*["---"] * 9)
        order = sorted(names, key=lambda n: -ranks[n]["points"].get(p, -1))
        for n in order:
            for key in sorted({k for x in r["rows"][n] for k in x}, key=lambda k: int(k.rsplit("-", 1)[1])):
                rows = [x[key] for x in r["rows"][n] if key in x]
                low, high = min(x["rps"] for x in rows), max(x["rps"] for x in rows)
                m = results[n][key]
                per = [x["cpu_per_req_us"] for x in rows if x.get("cpu_per_req_us")]
                cost = f"{middle(per):.1f} ({min(per):.1f} to {max(per):.1f})" if per else "-"
                p99 = [micros(x["p99_latency"]) for x in rows if x.get("p99_latency")]
                bad = sum(x.get(s, 0) for x in rows for s in ("status_3xx", "status_4xx", "status_5xx"))
                load = middle([float(str(x["cpu"]).rstrip("%")) for x in rows])
                conns = key.rsplit("-", 1)[1]
                if p == "connections-1m": conns = f"{m.get('connections_reached') or m.get('connections_open') or 0:.0f} of {conns}"
                say(short(n), conns, f"{m['rps']:,.0f} ({low:,} to {high:,})", f"{load:.0f}%", cost,
                    f"{middle(p99):,.0f} us ({min(p99):,.0f} to {max(p99):,.0f})" if p99 else "-", f"{(bytes_of(m['memory']) if isinstance(m['memory'], str) else m['memory']) / 2**20:.0f}", bad, len(rows))
        print()
    known = [n for n in ranks if n in place]
    here = ranks_of({n: ranks[n]["score"] for n in known}); there = ranks_of({n: table[n]["score"] for n in known})
    n = len(known)
    if n < 3: return
    print("### Compared with the published ranking\n")
    print(f"Rank correlation (Spearman) over {n} published entries: {1 - 6 * sum((here[k] - there[k]) ** 2 for k in known) / (n * (n * n - 1)):.2f}")
    at = lambda score: 1 + sum(v["score"] > score for v in table.values())
    whole = lambda k, others: predict(ranks[k]["score"], [(ranks[o]["score"], table[o]["score"]) for o in others])

    def by_profile(k, others):
        """A line per profile, then the published formula. A profile an entry does not serve gives 0."""
        total = 0
        for p, x in ranks[k]["points"].items():
            pairs = [(ranks[o]["points"][p], table[o]["points"][p]) for o in others if p in ranks[o]["points"] and p in table[o]["points"]]
            if len(pairs) > 2: total += WEIGHTS[p] * max(0, min(1000, predict(x, pairs)))
        c = done.get(k)
        return total * (1 - .025 * sum(not c.get(a) for a in AXES) if c else 1)

    for title, way in (("one line for the whole score", whole), ("one line per profile", by_profile)):
        print(f"\n#### Estimate, {title}\n")
        errors, places = [], []
        say("Left out", "Predicted score", "Predicted place", "Published score", "Published place"); say(*["---"] * 5)
        for k in known:
            guess = way(k, [o for o in known if o != k])
            errors.append(abs(guess - table[k]["score"])); places.append(abs(at(guess) - place[k]))
            say(k, f"{guess:.0f}", at(guess), f"{table[k]['score']:.0f}", place[k])
        usual, worst = middle(errors), max(errors)
        print(f"\nError when left out: score median {usual:.0f}, largest {worst:.0f}; places median {middle(places):.0f}, largest {max(places)}\n")
        for k in ranks:
            if k in place: continue
            guess = way(k, known)
            print(f"- {k.split('@')[0]}: {guess:.0f}, place {at(guess)} of {len(table) + 1}; median error {at(guess + usual)} to {at(guess - usual)}, largest {at(guess + worst)} to {at(guess - worst)}")
    print()
    print("### Not measured\n")
    for r in runs.values():
        off = [k for k, why in r["missing"].items() if "does not subscribe" in why]
        if off: print(f"- {r['profile']}, which these entries do not serve: {', '.join(k.split('@')[0] for k in off)}")
        for k, why in r["missing"].items():
            if k not in off: print(f"- {r['profile']}, {k} failed: {why[-300:]!r}")


if __name__ == "__main__" and sys.argv[1:2] == ["published"]:
    results, done, kind = published(sys.argv[2])
    ranks = board(results, done)
    for i, (k, v) in enumerate(ranks.items(), 1):
        if i <= int(sys.argv[3] if len(sys.argv) > 3 else 40):
            print(f"{i:3} {k:28} {kind[k] or '':9} {v['score']:6.0f}  " + " ".join(f"{p}={x:.0f}" for p, x in v["points"].items()))
    print(len(ranks), "entries")
if __name__ == "__main__" and sys.argv[1:2] == ["local"]: local(*sys.argv[2:4])
