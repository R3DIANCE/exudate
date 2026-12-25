"""HttpArena's HTTP/1.1 composite, for its published results and for local ones.

The formulas are those of site/content/docs/scoring/composite-score.md and scripts/latency_score.py
in github.com/http-arena/HttpArena, at the commit in `pins.env`.

    python score.py published PATH_TO_HTTPARENA [HOW_MANY]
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


if __name__ == "__main__" and sys.argv[1:2] == ["published"]:
    results, done, kind = published(sys.argv[2])
    ranks = board(results, done)
    for i, (k, v) in enumerate(ranks.items(), 1):
        if i <= int(sys.argv[3] if len(sys.argv) > 3 else 40):
            print(f"{i:3} {k:28} {kind[k] or '':9} {v['score']:6.0f}  " + " ".join(f"{p}={x:.0f}" for p, x in v["points"].items()))
    print(len(ranks), "entries")
