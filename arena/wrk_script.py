#!/usr/bin/env python3
"""Writes a script for wrk that sends what an HttpArena profile does. wrk_script.py path|json|json-comp PATH BODIES"""
import pathlib, re, sys

kind, path, bodies = sys.argv[1:]
if kind == "json":
    # Some of the bodies with fixed numbers in place of the random ones.
    asks = []
    for f in sorted(pathlib.Path(bodies).glob("*.raw"))[::20]:
        body = re.sub(rb"\{RAND:\d+:\d+\}", b"482913077", f.read_bytes()).split(b"\r\n\r\n", 1)[1]
        asks.append((b"POST /json?k=7 HTTP/1.1\r\nHost: x\r\nContent-Type: application/json\r\nContent-Length: %d\r\n\r\n" % len(body)) + body)
elif kind == "json-comp":
    asks = [f"GET /json/{n}?m={m} HTTP/1.1\r\nHost: x\r\nAccept-Encoding: gzip, br\r\n\r\n".encode() for n, m in ((25, 4), (40, 8), (50, 6))]
else:
    asks = [f"GET {path} HTTP/1.1\r\nHost: x\r\n\r\n".encode()]
print("local asks = {")
for a in asks: print('"' + "".join(f"\\{b:03d}" for b in a) + '",')
print("}\nlocal i = 0\nfunction request() i = i % #asks + 1; return asks[i] end")
