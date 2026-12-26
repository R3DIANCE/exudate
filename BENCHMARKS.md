# Benchmarks

How the parts of exudate were chosen: common ways to do each job were written in Blood and measured under the same conditions. Correctness and security come first, then time and memory, then the simpler design. Equal within the noise counts as a tie.

## Over HTTP

One server with three routes: text; a path and a query parameter that are checked, with a JSON reply; and a JSON body that is checked. A second run adds CORS. The answers are checked first. Security headers and logs are off.

| request | server | requests/s, median | lowest to highest | p50 us | p99 us | processor us per request |
|---|---|---|---|---|---|---|
| text | exudate | 96,462 | 81,106 to 105,108 | 605 | 1226 | 10.2 |
| text | Blood's loop | 95,832 | 80,147 to 112,952 | 579 | 1343 | 10.1 |
| path and query, JSON out | exudate | 90,165 | 66,964 to 103,270 | 628 | 1530 | 11.1 |
| path and query, JSON out | Blood's loop | 96,308 | 72,451 to 108,628 | 602 | 1314 | 10.2 |
| JSON in, checked, JSON out | exudate | 93,760 | 64,487 to 104,139 | 622 | 1421 | 10.7 |
| JSON in, checked, JSON out | Blood's loop | 97,221 | 65,903 to 108,000 | 596 | 1296 | 9.7 |
| CORS | exudate | 94,870 | 65,626 to 101,096 | 637 | 1232 | 10.4 |
| CORS | Blood's loop | 100,030 | 50,087 to 106,053 | 607 | 1202 | 10.0 |

"Blood's loop" is the same app under `http.serve`, where a handler that waits holds up the others. On Windows both are equal within the spread. On Linux, where exudate uses io_uring, see [arena/RESULTS.md](arena/RESULTS.md).

exudate answers 71 ms after the start and then uses 6.8 MB of memory (3.9 private), and 7.0 MB (4.0 private) after the load. "Private" is memory that belongs to the process alone.

- exudate 0.2.0, Blood 0.0.23, `--release`.
- Intel Core i7-14700KF, 28 threads, 64 GB, Windows 11. One process, 64 connections from oha 1.17.0 for 1 second, 7 rounds.
- The computer was not idle: other programs took about a fifth of its processor. That widens the spread.
- oha itself reaches about 110,000 requests a second here, so exudate may be held back by it. Processor time per request does not have this problem.
- This says little about real apps, which mostly wait for a database.

```sh
blood build bench.server.main --release -o build/server
python tools/http_bench.py servers.json path/to/oha 7 1
```

`servers.json` maps names to commands: `{"exudate": ["/full/path/build/server"], "Blood's loop": ["/full/path/build/server", "std"]}`.

## Functions or a service

The same app twice, [bench/forms.blood](bench/forms.blood): with functions, `Usual` and `run`, and with a typed service, every layer by its name and `serve`. Linux with io_uring, 64 connections, one job of nine rounds in changing order ([run 51964427887](https://github.com/R3DIANCE/exudate/actions/runs/51964427887)), Intel Xeon 6975P-C:

| Request | Service, requests/s | Functions, requests/s | Difference | us per request, both |
| --- | --- | --- | --- | --- |
| Text | 213,639 (210,831 to 219,087) | 207,457 (204,155 to 210,525) | -2.9% | 4.67, 4.89 |
| Path and query, JSON out | 207,737 (205,048 to 211,628) | 201,156 (199,074 to 205,489) | -3.2% | 4.83, 4.99 |
| JSON in, checked, JSON out | 208,204 (205,033 to 212,374) | 201,330 (200,120 to 206,249) | -3.3% | 4.82, 4.97 |

On an AMD EPYC 7763 it was 3 to 6% ([run 51963351167](https://github.com/R3DIANCE/exudate/actions/runs/51963351167)). That is 0.2 to 0.5 us per request. A function gets the request, the caller and the session handed over, because a stored function in Blood cannot use services: this costs about half of it, in copies and two short locks around the shared state. The other half comes from `run`, which puts its layers together inside a function, where the compiler merges less. A typed service with `run` has only that part.

Memory is the same: 3.3 MiB under this load. The program is 947,144 bytes instead of 934,264, 1.4% more. On Windows the README's `hello` is 854,528 bytes with functions and 795,648 with a service, and its Notes 1,370,112 and 1,329,152.

```sh
gh workflow run forms -f rounds=9
```

## Which way won

Times are the median per operation.

| Part | Ways | Winner | Measured |
| --- | --- | --- | --- |
| Routing | A compiled table, a map for fixed paths with a radix tree for the rest, a segment tree, or a list | `http.Router` | 300 routes, all asked once: http.Router 7.5 us, static map + radix tree 8.1 us, segment tree 9.7 us, linear 294.7 us. No allocations. It takes 76 us to start, three times as long as the radix tree, once |
| Middleware | A `next()` chain, hook lists, or layers the compiler joins | Layers | middleware, 5 deep: layers 3.6 ns, next() 10.8 ns, hook lists 12.0 ns |
| Values per request | Typed fields, a map or a list by name | Typed fields | context, 5 values set and read: typed fields 1.3 ns, hash map by name 86 ns, list by name 60 ns |
| Input checks | Code made from the type, or a schema walked at run time | Code made from the type | validation, 8173 bytes: derived, one pass 5,359 ns, schema over parsed value 36,710 ns |
| Replies without private fields | Filtering at run time, or a type for the reply | Type of the reply | reply without private fields, 100 rows: output type 6,186 ns, filter by schema at run time 25,253 ns |
| Query | Reading all pairs into a map or a list, or finding the wanted names | Finding the names | query, 12 fields: scan for the name 40 ns, list of all pairs 199 ns, hash map of all pairs 338 ns |
| Cookies | Reading all of them into a map, or one when asked | Read when asked | cookies, 10 sent, 1 read: scan for the name 56 ns, hash map of all cookies 374 ns |
| Signed values | HMAC-SHA256 or keyed BLAKE3 | HMAC with a prepared key | sign and check a 36 byte cookie: HMAC-SHA256, key set up each time 284 ns, HMAC-SHA256, key prepared once 200 ns, http.Cookie.sign, BLAKE3 keyed 389 ns |
| Sessions | JSON in a store behind a signed id, typed values in memory, or a sealed cookie | Typed values in memory; sealed cookie as an option | session, read and write: typed values in memory 12.3 ns, JSON text in a store 135 ns, sealed in the cookie 237 ns |
| Rate limits | Fixed window, sliding window or GCRA | GCRA. A tie in time | rate limit, 10000 clients: fixed window 20 ns, sliding window 21 ns, GCRA, exudate.kit 20 ns, GCRA, ratelimit package (early) 14.6 ns. The fixed window lets 200 requests through around its edge where 100 are allowed; the others 101 |
| Cache | Dropping the oldest write, LRU, or SIEVE | SIEVE | cache, 1000 entries, skewed keys: oldest write goes 64 ns, LRU 69 ns, SIEVE, exudate.kit 61 ns, LRU, cache package (early) 41 ns, TinyLFU, cache package (early) 56 ns. Hits of 1000 requests: oldest write goes 433, LRU 475, SIEVE, exudate.kit 562, TinyLFU, cache package (early) 568 |
| Circuit breaker | Failures in a window, failure rate over time, or rate of the last calls | Rate of the last 20 calls. A tie in time | circuit breaker, record and ask: failures since the window began 1.5 ns, failure rate of the last 20 calls 1.6 ns, failure rate over ten time slots 4.3 ns. A count of failures alone opens on a busy service that is mostly fine |
| API keys | Comparing with every hash, or looking the hash up | Looking up the hash | API key among 1000: compare with every hash, constant time 16,275 ns, look the hash up 64 ns |
| CORS origins | List or set | `http.Cors` as it is, a list | CORS origin among 5: walk the list 18.0 ns, hash set 8.9 ns. A set wins from 5 origins on. The 9 ns were not worth an own implementation of CORS |
| Cross-site requests | Comparing the origin, or a token made with HMAC from the session id | Origin and `Sec-Fetch-Site` | refuse requests from other sites: compare the origin 121 ns, HMAC of the session id 189 ns. It also needs no change to forms |
| ETags | xxHash64, wyhash, CRC-32C, BLAKE3 or SHA-256 | xxHash64 | ETag of 77572 bytes: xxh64 3,636 ns, wyhash 8,903 ns, crc32c 8,989 ns, blake3 16,488 ns, sha256 29,402 ns |
| Compression | gzip at three levels, or zstd | gzip 1 with kept buffers. `CompressConfig { level }` raises it | compress 77572 bytes: gzip 1, buffers kept 81,145 ns, gzip 4, buffers kept 187,123 ns, gzip 6 409,040 ns, zstd 235,521 ns. Result in bytes: gzip 1 13770, gzip 4 12583, gzip 6 12160, zstd 11855. The server's processor is mostly what is scarce: under load level 1 answers almost twice as many requests as level 4, see [arena/RESULTS.md](arena/RESULTS.md) |
| JSON of any shape | A tree of values, or one copy of the text with a list of places | Places, `exudate.kit.Json` | JSON of any shape, 13980 bytes, reversed: exudate.kit.Json 12,743 ns, std.json.Value 51,051 ns. 10 allocations instead of 811, and 81 KB instead of 204 KB |
| Request ids | UUIDv4, or UUIDv7 made in three ways | UUIDv7 from the clock and a mixed counter | request id: UUID v4 54 ns, UUID v7 76 ns, UUID v7, std.uuid.Sequence 73 ns, UUID v7, clock and mixed counter 28 ns. Such ids can be guessed, so they are only names, never secrets |
| Security headers | Added one after the other, or a prepared block | One prepared block | eight security headers: one added after the other 164 ns, one prepared block 12.8 ns |
| HTML escaping | Replacing five times, or one pass | One pass | escape HTML, one in 72 bytes: replace, five passes 176 ns, exudate.kit, one pass 113 ns, html package, one pass (early) 155 ns. With much to escape, replacing five times is faster (837.7 ns against 1198.4 ns). Usual text has little |
| OpenAPI document | Written for each request, or once | At the start | OpenAPI document, 40 routes: written for each request 23,108 ns, written once, copied 125 ns |
| Messages to a room | Asking every socket, or an index by topic | Index by topic, one frame for all | publish to 10 of 5000 sockets: ask every socket 13,182 ns, index by topic, one frame 22 ns, index by topic, a frame each 109 ns |
| Cron | Trying minute after minute, or jumping | Jumping from field to field, `schedule` | next run, first of January: jump by field, schedule package 13.4 ns, try minute after minute 395,184 ns |

### Packages marked early

Blood marks its packages `cache`, `ratelimit` and `html` as early, so exudate does not use them, and they could not win. As a comparison: the `ratelimit` package is about a quarter faster than our limiter, and the LRU of `cache` about a third faster than our cache. Both use a map whose hash is not keyed, so clients who choose the names can slow it down; ours uses `std.SecureMap`. TinyLFU of `cache` hits as often as SIEVE. Our HTML escaping is faster than that of `html`.

### Compared by design, not by speed

For these there is one usual way, or time does not decide between the ways: JWT (HS256 and Ed25519 here), health checks, static files, server-sent events, `Idempotency-Key`, webhooks, access logs, traces.

## All numbers

`blood build bench.main --release -o build/bench && ./build/bench 15`, on the computer above. Lowest and highest are of 15 rounds in which the candidates take turns. The last column is the result: equal within a group, or the figure itself where no time is given. Compression of 77,572 bytes and JSON of any shape were measured later, while the computer had more other work.

| Group | Candidate | Median ns | Lowest | Highest | Allocations | Bytes | Result |
| --- | --- | --- | --- | --- | --- | --- | --- |
| routing, 10 routes, all paths once | http.Router | 162.9 | 160.9 | 170.3 | 0.0 | 0.0 | 45 |
| routing, 10 routes, all paths once | static map + radix tree | 180.8 | 176.0 | 213.8 | 0.0 | 0.0 | 45 |
| routing, 10 routes, all paths once | segment tree | 269.9 | 265.8 | 485.4 | 0.0 | 0.0 | 45 |
| routing, 10 routes, all paths once | linear | 431.9 | 427.5 | 569.3 | 0.0 | 0.0 | 45 |
| routing, start-up, 10 routes | http.Router | 2478.1 | 2434.1 | 4508.5 | 74.0 | 21120.0 | 10 |
| routing, start-up, 10 routes | static map + radix tree | 570.1 | 559.5 | 622.7 | 26.0 | 7112.0 | 10 |
| routing, start-up, 10 routes | segment tree | 1505.9 | 1477.4 | 1994.6 | 76.0 | 18272.0 | 10 |
| routing, 300 routes, all paths once | http.Router | 7530.2 | 7445.3 | 11488.1 | 0.0 | 0.0 | 44850 |
| routing, 300 routes, all paths once | static map + radix tree | 8093.5 | 7801.6 | 9048.5 | 0.0 | 0.0 | 44850 |
| routing, 300 routes, all paths once | segment tree | 9708.7 | 9320.1 | 15553.2 | 0.0 | 0.0 | 44850 |
| routing, 300 routes, all paths once | linear | 294729.0 | 292739.4 | 448114.3 | 0.0 | 0.0 | 44850 |
| routing, start-up, 300 routes | http.Router | 73300.8 | 68916.1 | 142439.7 | 818.0 | 621892.0 | 300 |
| routing, start-up, 300 routes | static map + radix tree | 23704.1 | 22813.4 | 62177.5 | 566.0 | 194272.0 | 300 |
| routing, start-up, 300 routes | segment tree | 69913.8 | 63884.4 | 137889.7 | 1864.0 | 517208.0 | 300 |
| middleware, 5 deep | layers | 3.6 | 3.5 | 5.6 | 0.0 | 0.0 | 7955 |
| middleware, 5 deep | next() | 10.8 | 10.6 | 16.4 | 0.0 | 0.0 | 7955 |
| middleware, 5 deep | hook lists | 12.0 | 11.6 | 18.1 | 0.0 | 0.0 | 7955 |
| context, 5 values set and read | typed fields | 1.3 | 1.3 | 1.4 | 0.0 | 0.0 | 55 |
| context, 5 values set and read | hash map by name | 85.7 | 82.6 | 114.9 | 5.0 | 688.0 | 55 |
| context, 5 values set and read | list by name | 59.9 | 57.8 | 85.7 | 2.0 | 400.0 | 55 |
| validation, 144 bytes | derived, one pass | 84.1 | 82.2 | 117.0 | 1.0 | 200.0 | 76 |
| validation, 144 bytes | schema over parsed value | 485.8 | 479.8 | 578.6 | 8.0 | 1504.0 | 76 |
| validation, 8173 bytes | derived, one pass | 5359.4 | 5282.3 | 5577.3 | 7.0 | 21368.0 | 2650 |
| validation, 8173 bytes | schema over parsed value | 36710.2 | 35520.8 | 49733.5 | 416.0 | 112096.0 | 2650 |
| reply without private fields, 100 rows | output type | 6185.5 | 6098.9 | 9891.4 | 2.0 | 12787.0 | 6371 |
| reply without private fields, 100 rows | filter by schema at run time | 25252.8 | 24954.1 | 56512.6 | 224.0 | 92637.0 | 6371 |
| query, 2 fields | scan for the name | 25.7 | 25.1 | 43.1 | 2.0 | 64.0 | 109 |
| query, 2 fields | list of all pairs | 58.4 | 57.6 | 73.6 | 1.0 | 264.0 | 109 |
| query, 2 fields | hash map of all pairs | 112.0 | 110.8 | 248.2 | 6.0 | 1208.0 | 109 |
| query, 12 fields | scan for the name | 40.4 | 40.2 | 68.8 | 2.0 | 64.0 | 109 |
| query, 12 fields | list of all pairs | 199.0 | 193.0 | 318.8 | 1.0 | 776.0 | 109 |
| query, 12 fields | hash map of all pairs | 338.0 | 331.7 | 484.3 | 6.0 | 1720.0 | 109 |
| cookies, 2 sent, 1 read | scan for the name | 10.6 | 9.9 | 20.3 | 0.0 | 0.0 | 20 |
| cookies, 2 sent, 1 read | hash map of all cookies | 118.3 | 114.1 | 125.8 | 7.0 | 1176.0 | 20 |
| cookies, 10 sent, 1 read | scan for the name | 55.8 | 51.2 | 75.6 | 0.0 | 0.0 | 20 |
| cookies, 10 sent, 1 read | hash map of all cookies | 374.3 | 363.6 | 573.0 | 11.0 | 1696.0 | 20 |
| sign and check a 36 byte cookie | HMAC-SHA256, key set up each time | 283.8 | 278.5 | 469.1 | 3.0 | 232.0 | 1 |
| sign and check a 36 byte cookie | HMAC-SHA256, key prepared once | 199.7 | 195.9 | 221.2 | 3.0 | 232.0 | 1 |
| sign and check a 36 byte cookie | http.Cookie.sign, BLAKE3 keyed | 388.6 | 373.9 | 430.4 | 3.0 | 328.0 | 1 |
| session, read and write | typed values in memory | 12.3 | 11.5 | 16.6 | 0.0 | 0.0 | 7 |
| session, read and write | JSON text in a store | 134.8 | 126.5 | 160.1 | 4.0 | 272.0 | 7 |
| session, read and write | sealed in the cookie | 236.6 | 232.0 | 281.7 | 6.0 | 552.0 | 7 |
| rate limit, 10000 clients | fixed window | 20.0 | 19.5 | 25.9 | 0.0 | 0.0 | 1 |
| rate limit, 10000 clients | sliding window | 20.9 | 20.2 | 25.8 | 0.0 | 0.0 | 1 |
| rate limit, 10000 clients | GCRA, exudate.kit | 20.3 | 19.7 | 23.4 | 0.0 | 0.0 | 1 |
| rate limit, 10000 clients | GCRA, ratelimit package (early) | 14.6 | 14.3 | 17.8 | 0.0 | 0.0 | 1 |
| let through in the second around a window edge, limit 100 | fixed window |  |  |  |  |  | 200 |
| let through in the second around a window edge, limit 100 | sliding window |  |  |  |  |  | 101 |
| let through in the second around a window edge, limit 100 | GCRA, exudate.kit |  |  |  |  |  | 101 |
| let through in the second around a window edge, limit 100 | GCRA, ratelimit package (early) |  |  |  |  |  | 101 |
| cache hits per 1000 requests | oldest write goes |  |  |  |  |  | 433 |
| cache hits per 1000 requests | LRU |  |  |  |  |  | 475 |
| cache hits per 1000 requests | SIEVE, exudate.kit |  |  |  |  |  | 562 |
| cache hits per 1000 requests | LRU, cache package (early) |  |  |  |  |  | 475 |
| cache hits per 1000 requests | TinyLFU, cache package (early) |  |  |  |  |  | 568 |
| cache, 1000 entries, skewed keys | oldest write goes | 64.4 | 62.8 | 88.5 | 1.1 | 72.0 | 0 |
| cache, 1000 entries, skewed keys | LRU | 69.1 | 66.5 | 92.5 | 1.0 | 66.6 | 0 |
| cache, 1000 entries, skewed keys | SIEVE, exudate.kit | 60.8 | 59.1 | 87.6 | 0.8 | 53.3 | 0 |
| cache, 1000 entries, skewed keys | LRU, cache package (early) | 41.1 | 40.6 | 54.6 | 0.5 | 33.4 | 0 |
| cache, 1000 entries, skewed keys | TinyLFU, cache package (early) | 55.6 | 53.6 | 69.3 | 0.4 | 26.8 | 0 |
| circuit breaker, record and ask | failures since the window began | 1.5 | 1.5 | 1.7 | 0.0 | 0.0 | 0 |
| circuit breaker, record and ask | failure rate of the last 20 calls | 1.6 | 1.6 | 1.7 | 0.0 | 0.0 | 0 |
| circuit breaker, record and ask | failure rate over ten time slots | 4.3 | 4.2 | 5.2 | 0.0 | 0.0 | 0 |
| API key among 1 | compare with every hash, constant time | 54.2 | 53.8 | 122.9 | 0.0 | 0.0 | 1 |
| API key among 1 | look the hash up | 64.5 | 63.2 | 74.2 | 1.0 | 72.0 | 1 |
| API key among 20 | compare with every hash, constant time | 365.6 | 362.3 | 588.0 | 0.0 | 0.0 | 20 |
| API key among 20 | look the hash up | 64.4 | 62.9 | 72.9 | 1.0 | 72.0 | 20 |
| API key among 1000 | compare with every hash, constant time | 16275.0 | 16078.4 | 55266.9 | 0.0 | 0.0 | 1000 |
| API key among 1000 | look the hash up | 64.5 | 63.2 | 68.1 | 1.0 | 72.0 | 1000 |
| CORS origin among 1 | walk the list | 5.6 | 5.3 | 6.5 | 0.0 | 0.0 | 1 |
| CORS origin among 1 | hash set | 9.0 | 8.3 | 14.9 | 0.0 | 0.0 | 1 |
| CORS origin among 5 | walk the list | 18.0 | 16.8 | 37.8 | 0.0 | 0.0 | 5 |
| CORS origin among 5 | hash set | 8.9 | 8.4 | 17.1 | 0.0 | 0.0 | 5 |
| CORS origin among 50 | walk the list | 118.2 | 114.7 | 190.3 | 0.0 | 0.0 | 50 |
| CORS origin among 50 | hash set | 9.0 | 8.2 | 16.8 | 0.0 | 0.0 | 50 |
| ETag of 1019 bytes | xxh64 | 54.6 | 54.0 | 93.9 | 0.0 | 0.0 | 0 |
| ETag of 1019 bytes | wyhash | 97.0 | 96.2 | 140.8 | 0.0 | 0.0 | 0 |
| ETag of 1019 bytes | crc32c | 166.1 | 164.3 | 226.8 | 0.0 | 0.0 | 0 |
| ETag of 1019 bytes | blake3 | 687.7 | 685.0 | 908.7 | 0.0 | 0.0 | 0 |
| ETag of 1019 bytes | sha256 | 421.5 | 413.5 | 561.5 | 0.0 | 0.0 | 0 |
| ETag of 77572 bytes | xxh64 | 3635.5 | 3542.5 | 5245.9 | 0.0 | 0.0 | 0 |
| ETag of 77572 bytes | wyhash | 8902.9 | 8812.0 | 10324.2 | 0.0 | 0.0 | 0 |
| ETag of 77572 bytes | crc32c | 8989.2 | 8879.4 | 15943.3 | 0.0 | 0.0 | 0 |
| ETag of 77572 bytes | blake3 | 16488.0 | 16167.4 | 28780.1 | 0.0 | 0.0 | 0 |
| ETag of 77572 bytes | sha256 | 29402.3 | 28536.3 | 44335.8 | 0.0 | 0.0 | 0 |
| compress 1019 bytes | gzip 1 | 4327.2 | 4108.8 | 8921.2 | 1.0 | 1544.0 | 281 |
| compress 1019 bytes | gzip 4 | 4160.8 | 4114.9 | 7828.8 | 1.0 | 1544.0 | 281 |
| compress 1019 bytes | gzip 6 | 4242.0 | 4130.8 | 7269.2 | 1.0 | 1544.0 | 281 |
| compress 1019 bytes | zstd | 3785.7 | 3723.5 | 17611.4 | 9.0 | 25824.0 | 246 |
| compress 1019 bytes | gzip 4, buffers kept | 4145.3 | 4058.9 | 5924.7 | 0.0 | 0.0 | 281 |
| compress 77572 bytes | gzip 1 | 112174.2 | 91025.0 | 204404.0 | 2.0 | 586980.0 | 13770 |
| compress 77572 bytes | gzip 4 | 244231.7 | 191710.6 | 455057.7 | 3.0 | 883692.0 | 12583 |
| compress 77572 bytes | gzip 6 | 409040.0 | 296036.4 | 510470.0 | 5.0 | 841012.0 | 12160 |
| compress 77572 bytes | zstd | 235520.9 | 135581.1 | 306606.7 | 10.0 | 961838.0 | 11855 |
| compress 77572 bytes | gzip 4, buffers kept | 187122.6 | 180634.0 | 210598.1 | 0.0 | 0.0 | 12583 |
| compress 77572 bytes | gzip 1, buffers kept | 81145.1 | 78731.7 | 108063.7 | 0.0 | 0.0 | 13770 |
| JSON of any shape, 13980 bytes, reversed | exudate.kit.Json | 12743.3 | 12380.5 | 33778.5 | 10.0 | 81432.0 | 13980 |
| JSON of any shape, 13980 bytes, reversed | std.json.Value | 51050.7 | 48781.8 | 122692.3 | 811.0 | 204300.0 | 13980 |
| request id | UUID v4 | 54.5 | 54.1 | 108.7 | 2.0 | 96.0 | 36 |
| request id | UUID v7 | 75.8 | 74.9 | 109.3 | 2.0 | 96.0 | 36 |
| request id | UUID v7, std.uuid.Sequence | 72.7 | 72.4 | 187.5 | 2.0 | 96.0 | 36 |
| request id | UUID v7, clock and mixed counter | 27.9 | 27.6 | 43.4 | 1.0 | 64.0 | 36 |
| eight security headers | one added after the other | 164.3 | 160.0 | 210.2 | 6.0 | 1160.0 | 266 |
| eight security headers | one prepared block | 12.8 | 12.4 | 31.1 | 1.0 | 392.0 | 266 |
| escape HTML, one in 72 bytes | replace, five passes | 176.0 | 169.8 | 467.7 | 5.0 | 5160.0 | 912 |
| escape HTML, one in 72 bytes | exudate.kit, one pass | 113.4 | 109.4 | 163.3 | 1.0 | 1032.0 | 912 |
| escape HTML, one in 72 bytes | html package, one pass (early) | 155.2 | 151.3 | 520.5 | 2.0 | 3088.0 | 912 |
| escape HTML, nothing to escape | replace, five passes | 115.4 | 112.2 | 126.7 | 5.0 | 5160.0 | 900 |
| escape HTML, nothing to escape | exudate.kit, one pass | 20.5 | 18.9 | 56.4 | 1.0 | 1032.0 | 900 |
| escape HTML, nothing to escape | html package, one pass (early) | 29.2 | 27.8 | 47.0 | 1.0 | 1032.0 | 900 |
| escape HTML, much to escape | replace, five passes | 837.7 | 821.4 | 1402.6 | 5.0 | 6696.0 | 1480 |
| escape HTML, much to escape | exudate.kit, one pass | 1198.4 | 1165.3 | 1636.8 | 2.0 | 2576.0 | 1480 |
| escape HTML, much to escape | html package, one pass (early) | 1387.1 | 1357.4 | 1506.7 | 2.0 | 3088.0 | 1480 |
| OpenAPI document, 40 routes | written for each request | 23108.5 | 22774.9 | 43862.8 | 384.0 | 72408.0 | 10090 |
| OpenAPI document, 40 routes | written once, copied | 125.0 | 112.9 | 286.7 | 1.0 | 16392.0 | 10090 |
| refuse requests from other sites | compare the origin | 120.8 | 117.7 | 212.7 | 0.0 | 0.0 | 1 |
| refuse requests from other sites | HMAC of the session id | 189.2 | 185.5 | 264.2 | 1.0 | 64.0 | 1 |
| publish to 10 of 100 sockets | ask every socket | 506.8 | 446.3 | 674.8 | 1.0 | 64.0 | 10 |
| publish to 10 of 100 sockets | index by topic, one frame | 21.5 | 21.3 | 24.5 | 1.0 | 64.0 | 10 |
| publish to 10 of 100 sockets | index by topic, a frame each | 107.1 | 105.2 | 134.4 | 10.0 | 640.0 | 10 |
| publish to 10 of 5000 sockets | ask every socket | 13181.7 | 11665.1 | 14722.7 | 1.0 | 64.0 | 10 |
| publish to 10 of 5000 sockets | index by topic, one frame | 21.8 | 21.0 | 22.2 | 1.0 | 64.0 | 10 |
| publish to 10 of 5000 sockets | index by topic, a frame each | 108.7 | 102.7 | 124.9 | 10.0 | 640.0 | 10 |
| next run, every 15 minutes | jump by field, schedule package | 4.1 | 4.1 | 5.9 | 0.0 | 0.0 | 1750000500 |
| next run, every 15 minutes | try minute after minute | 14.8 | 14.8 | 15.7 | 0.0 | 0.0 | 1750000500 |
| next run, first of January | jump by field, schedule package | 13.4 | 13.3 | 14.2 | 0.0 | 0.0 | 1767225600 |
| next run, first of January | try minute after minute | 395184.0 | 390148.0 | 423675.0 | 0.0 | 0.0 | 1767225600 |
