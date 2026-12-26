# HttpArena's HTTP/1.1 benchmark, on GitHub's runners

**A local ranking, not an official result.** exudate is not submitted to [HttpArena](https://www.http-arena.com). Its scripts, load generators and scoring formula ran here on small machines, with 14 entries of its published ranking, exudate and Blood servers proposed to it. Not run: every other entry.

## exudate 0.2.0, 26 December 2026

exudate comes 8th of 17 with 4,853 of 7,000 points. 0.1.1 was 12th. In the eight profiles without TLS, which are all it can serve, it is 6th.

Median of three rounds. 0.1.1, 0.2.0 and blood-http shared one runner per profile:

| Profile | 0.1.1 | 0.2.0 | blood-http | Best |
| --- | --- | --- | --- | --- |
| baseline, requests/s | 162,718 | 184,004 | 203,643 | 205,534 |
| limited-conn, requests/s | 117,894 | 123,641 | 119,372 | 124,045 |
| async, requests/s | 190 | 96,127 | 96,285 | 98,459 |
| latency-10k, us CPU/request | 48.2 | 37.7 | 31.2 | 30.0 |
| latency-1m, us CPU/request | 26.9 | 21.6 | 16.1 | 14.8 |
| connections-1m, us CPU/request | 37.7 | 20.1 | 16.1 | 16.1 |
| connections-1m, MiB | 260 | 137 | 122 | 121 |
| json, requests/s | 10,395 | 11,051 | 30,530 | 30,530 |
| json-comp at 128, requests/s | 20,680 | 22,264 | not served | 63,316 |

exudate is within the spread of blood-http in async, ahead of it in limited-conn, and behind it in the others.

What limits it now:

- `json-tls` and `8gbit` are not served. They need TLS, and Blood's `tls` refuses HttpArena's certificate. They hold 1,500 of the 7,000 points.
- `json` and `json-comp` take almost three times the processor time of the fastest.
- `baseline` and the latency profiles: exudate does more work of its own per request, over half of it in Blood's `http` parser and dispatch.

### How it was measured

- [Run 51873004306](https://github.com/R3DIANCE/exudate/actions/runs/51873004306), exudate 3913e88fc4696c4b3dd52b38cb32034169040437, whose library code is that of 0.2.0. HttpArena, its published results (all as of 23 December 2026) and the two pull requests are pinned in [pins.env](pins.env).
- `json-tls` and `8gbit` were not repeated: the other entries' numbers come from [run 51850815406](https://github.com/R3DIANCE/exudate/actions/runs/51850815406).
- Each profile ran on one runner with 4 hardware threads: 2 for the server and 2 for the load, each pair one core. All entries of a profile shared the runner, the limits and the pinning. Different profiles had different processors, so compare only within a table.
- Three rounds, in an order that changed each time. Each round is the better of two measurements, or one for connections-1m. The tables show the median of the rounds.
- HttpArena uses 64 threads for the server, so connections and fixed rates are 1/32 of its own: 128 connections for 4,096, 31,250 for a million.
- No entry had an answer other than 2xx.
- In limited-conn the leaders used only 161 to 188% of 200% processor. There the load generator is part of the limit.
- async cannot exceed 100,000 requests/s: 1,000 connections that each wait 10 ms.
- `json` weighs nothing in the score yet.

```sh
gh workflow run arena -f entries="exudate@COMMIT valk ntex" -f profiles='["baseline"]' -f rounds=3
gh run download RUN -D run && python arena/score.py local PATH_TO_HTTPARENA run
```

### What changed since 0.1.1

Each was compared in the same job.

| Change | Effect | Kept |
| --- | --- | --- |
| Handlers that wait free their thread | async 194 to 81,871 requests/s | yes |
| Waits end on time, not on the next millisecond | async 77,833 to 98,987 requests/s | yes |
| Waits that end within 50 us of each other end together | async: 126 to 73% processor, 2% fewer requests/s | yes |
| io_uring in place of epoll | baseline +6% in one job, about +17% in another | yes, the default on Linux |
| No timer per connection until one is needed | baseline +1%, within the noise | yes, less work |
| The benchmark app built with `--opt 3 --lto thin` | baseline +1.8%, latency-10k 26.0 to 24.2 us | yes |

### What 0.3.0 adds

The points and tables on this page are those of 0.2.0. Since then, each measured in one job with what it is compared to:

| Change | Before | After | blood-http |
| --- | --- | --- | --- |
| `json`: `exudate.kit.Json` writes replies straight into text | 11,740 requests/s | 28,780 requests/s | 34,300 requests/s |
| `json` again: strings are copied eight bytes at a time ([run 51946530959](https://github.com/R3DIANCE/exudate/actions/runs/51946530959)) | 19,763 | 21,458 | 10% faster than exudate |
| `json-comp` at 128: gzip at level 1 is preferred to zstd | 19,570 requests/s | 37,520 requests/s | not served |

Tried and dropped: sending and sleeping in one system call (no better latency, baseline 4% slower), and sending every reply during a turn (p99 of `json` 5 to 15 times as long). Only replies of 32 KB or more go out during a turn.

Size of the reply, median of five rounds, requests/s and p99, [run 51948168451](https://github.com/R3DIANCE/exudate/actions/runs/51948168451), 64 connections:

| Reply | Blood's loop | exudate, epoll | exudate 0.2.0, io_uring | exudate 0.3.0, io_uring |
| --- | --- | --- | --- | --- |
| 2 B | 151,053, 0.6 ms | 153,970, 0.7 ms | 155,363, 0.5 ms | 155,950, 0.4 ms |
| 8 KB | 43,468, 1.9 ms | 39,126, 3.5 ms | 44,380, 2.3 ms | 44,399, 2.5 ms |
| 68 KB | 6,161, 11.5 ms | 7,064, 18.7 ms | 6,156, 18.2 ms | 7,125, 10.2 ms |
| 341 KB | 1,244, 55.8 ms | 1,277, 83.3 ms | 1,239, 89.4 ms | 1,078, 65.9 ms |

At 341 KB 0.3.0 gives up 13% of the throughput for a quarter less p99: clients take turns, where one used to get its whole reply first. `ServeConfig { system: .Poll }` selects epoll.

### What it says about the published ranking

The order of the 14 entries that are also published agrees well. The place itself does not carry over well: left out and then predicted from the others, an entry lands 9 to 13 places off in the median and up to 36.

**Estimate, not an official result:** exudate would come between place 21 and 43 of 167, and with the largest error seen between 14 and 52.

### Points

| Place | Entry | Score | baseline | limited-conn | async | latency-10k | latency-1m | connections-1m | json | json-comp | json-tls | 8gbit | Published place |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | valk | 6705 | 926 | 997 | 991 | 899 | 872 | 915 | 827 | 1000 | 982 | 1000 | 2 |
| 2 | necronomicon | 6669 | 902 | 970 | 991 | 983 | 957 | 992 | 631 | 923 | 979 | 894 | 1 |
| 3 | blood | 6521 | 925 | 972 | 986 | 1000 | 1000 | 998 | 959 | 860 | 969 | 725 | - |
| 4 | viltrum | 6317 | 884 | 987 | 1000 | 905 | 827 | 938 | 546 | 854 | 971 | 728 | 3 |
| 5 | blood-http | 6174 | 1000 | 962 | 978 | 973 | 938 | 1000 | 1000 | - | 1000 | 778 | - |
| 6 | ntex | 5904 | 839 | 1000 | 915 | 882 | 803 | 789 | 417 | 443 | 941 | 826 | 12 |
| 7 | actix | 5027 | 597 | 717 | 814 | 852 | 768 | 727 | - | 281 | 848 | 798 | 28 |
| 8 | **exudate** | 4853 | 904 | 997 | 976 | 898 | 837 | 920 | 362 | 379 | - | - | - |
| 9 | bun | 4836 | 447 | 629 | 925 | 731 | 690 | 870 | - | 714 | 842 | 602 | 26 |
| 10 | fiber | 3969 | 539 | 712 | 601 | 659 | 629 | 619 | - | 223 | 471 | 507 | 37 |
| 11 | axum | 3854 | 460 | 614 | 801 | 802 | 702 | - | - | 188 | 737 | 765 | 84 |
| 12 | hono-bun | 3436 | 360 | 530 | 754 | 679 | 623 | - | - | 434 | 730 | 559 | 94 |
| 13 | gin | 2274 | 269 | 379 | 488 | 562 | 468 | - | 80 | 153 | 332 | 381 | 118 |
| 14 | go-stdlib | 2224 | 263 | 376 | 491 | 561 | 488 | - | - | 216 | 311 | 423 | 124 |
| 15 | fastify | 1774 | 138 | 150 | 449 | 572 | 200 | - | - | 49 | 468 | 393 | 111 |
| 16 | express | 1223 | 88 | 105 | 220 | 471 | 49 | - | 105 | 55 | 299 | 373 | 126 |
| 17 | fastapi | 753 | 41 | 62 | 68 | 371 | 9 | - | - | 53 | 63 | 333 | 143 |

Without the TLS profiles, with 0.1.1 and the tuned variant of blood-http. Points are relative to the best entry present, so they differ a little:

| Place | Entry | Score | baseline | limited-conn | async | latency-10k | latency-1m | connections-1m | json | json-comp | Published place |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | blood | 5303 | 916 | 972 | 986 | 1000 | 1000 | 998 | 959 | 860 | - |
| 2 | necronomicon | 5277 | 893 | 970 | 991 | 983 | 957 | 992 | 631 | 923 | 1 |
| 3 | valk | 5206 | 918 | 997 | 991 | 899 | 872 | 915 | 827 | 1000 | 2 |
| 4 | viltrum | 5095 | 876 | 987 | 1000 | 905 | 828 | 938 | 546 | 854 | 3 |
| 5 | blood-http-tuned | 4901 | 1000 | 959 | 980 | 940 | 983 | 1000 | 985 | - | - |
| 6 | blood-http | 4887 | 991 | 962 | 978 | 973 | 938 | 1000 | 1000 | - | - |
| 7 | **exudate 0.2.0** | 4845 | 895 | 997 | 976 | 898 | 838 | 919 | 362 | 379 | - |
| 8 | ntex | 4600 | 831 | 1000 | 915 | 882 | 804 | 789 | 417 | 443 | 12 |
| 9 | bun | 3836 | 442 | 629 | 925 | 731 | 692 | 870 | - | 714 | 26 |
| 10 | actix | 3800 | 592 | 717 | 814 | 852 | 769 | 727 | - | 281 | 28 |
| 11 | exudate 0.1.1 | 3408 | 792 | 950 | 2 | 790 | 750 | 717 | 340 | 353 | - |
| 12 | fiber | 3222 | 534 | 712 | 601 | 659 | 631 | 619 | - | 223 | 37 |
| 13 | axum | 2717 | 456 | 614 | 801 | 802 | 704 | - | - | 188 | 84 |
| 14 | hono-bun | 2510 | 357 | 530 | 754 | 679 | 624 | - | - | 434 | 94 |
| 15 | gin | 1725 | 266 | 379 | 488 | 562 | 469 | - | 80 | 153 | 118 |
| 16 | go-stdlib | 1673 | 261 | 376 | 491 | 561 | 490 | - | - | 216 | 124 |
| 17 | fastify | 1146 | 137 | 150 | 449 | 572 | 200 | - | - | 49 | 111 |
| 18 | express | 700 | 87 | 105 | 220 | 471 | 49 | - | 105 | 55 | 126 |
| 19 | fastapi | 388 | 41 | 62 | 68 | 371 | 9 | - | - | 53 | 143 |

### Measured, median of the rounds (lowest to highest)

**baseline**, AMD EPYC 7763 64-Core Processor, server on threads 0,1, load on 2,3

| Entry | Connections | Requests/s | CPU | us CPU/request | p99 | Memory MiB | Not 2xx | Rounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| blood-http-tuned | 128 | 205,534 (205,312 to 208,685) | 187% | - | 809 us (795 to 963) | 4 | 0 | 3 |
| blood-http | 128 | 203,643 (203,361 to 205,989) | 187% | - | 796 us (793 to 874) | 4 | 0 | 3 |
| valk | 128 | 188,610 (188,268 to 199,148) | 189% | - | 861 us (860 to 881) | 11 | 0 | 3 |
| blood | 128 | 188,371 (188,277 to 188,624) | 188% | - | 925 us (842 to 935) | 2 | 0 | 3 |
| **exudate 0.2.0** | 128 | 184,004 (182,326 to 184,111) | 189% | - | 888 us (876 to 895) | 3 | 0 | 3 |
| necronomicon | 128 | 183,589 (183,516 to 185,975) | 189% | - | 1,330 us (1,320 to 1,400) | 6 | 0 | 3 |
| viltrum | 128 | 180,121 (179,863 to 195,961) | 189% | - | 1,360 us (1,240 to 1,430) | 4 | 0 | 3 |
| ntex | 128 | 170,773 (170,399 to 173,585) | 190% | - | 1,040 us (935 to 1,050) | 18 | 0 | 3 |
| exudate 0.1.1 | 128 | 162,718 (155,158 to 170,027) | 190% | - | 1,210 us (1,160 to 1,290) | 3 | 0 | 3 |
| actix | 128 | 121,614 (121,104 to 122,406) | 194% | - | 1,800 us (1,780 to 1,810) | 18 | 0 | 3 |
| fiber | 128 | 109,709 (109,352 to 110,490) | 194% | - | 2,600 us (2,320 to 3,720) | 10 | 0 | 3 |
| axum | 128 | 93,647 (93,076 to 96,015) | 197% | - | 2,860 us (2,830 to 2,910) | 5 | 0 | 3 |
| bun | 128 | 90,935 (90,218 to 96,703) | 198% | - | 2,330 us (2,270 to 2,710) | 29 | 0 | 3 |
| hono-bun | 128 | 73,285 (73,231 to 74,715) | 200% | - | 3,100 us (3,010 to 3,740) | 32 | 0 | 3 |
| gin | 128 | 54,722 (54,535 to 56,144) | 198% | - | 7,220 us (7,120 to 7,270) | 11 | 0 | 3 |
| go-stdlib | 128 | 53,560 (53,225 to 53,562) | 198% | - | 7,200 us (7,150 to 7,290) | 10 | 0 | 3 |
| fastify | 128 | 28,108 (27,967 to 28,342) | 194% | - | 7,770 us (7,630 to 7,790) | 128 | 0 | 3 |
| express | 128 | 17,841 (17,712 to 18,159) | 194% | - | 27,200 us (26,000 to 29,700) | 288 | 0 | 3 |
| fastapi | 128 | 8,421 (8,409 to 8,525) | 192% | - | 28,700 us (28,700 to 29,800) | 360 | 0 | 3 |

**limited-conn**, AMD EPYC 7763 64-Core Processor, server on threads 0,1, load on 2,3

| Entry | Connections | Requests/s | CPU | us CPU/request | p99 | Memory MiB | Not 2xx | Rounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ntex | 128 | 124,045 (123,607 to 124,906) | 188% | - | 1,740 us (1,640 to 1,790) | 23 | 0 | 3 |
| valk | 128 | 123,714 (123,697 to 124,102) | 184% | - | 1,580 us (1,510 to 1,610) | 15 | 0 | 3 |
| **exudate 0.2.0** | 128 | 123,641 (122,498 to 123,656) | 183% | - | 1,380 us (1,320 to 1,470) | 4 | 0 | 3 |
| viltrum | 128 | 122,484 (121,244 to 125,188) | 178% | - | 1,380 us (1,370 to 1,450) | 5 | 0 | 3 |
| blood | 128 | 120,554 (119,588 to 124,272) | 169% | - | 1,390 us (1,350 to 1,460) | 3 | 0 | 3 |
| necronomicon | 128 | 120,264 (119,500 to 120,477) | 166% | - | 1,490 us (1,470 to 1,500) | 6 | 0 | 3 |
| blood-http | 128 | 119,372 (118,670 to 121,951) | 162% | - | 1,460 us (1,430 to 1,530) | 5 | 0 | 3 |
| blood-http-tuned | 128 | 118,961 (118,658 to 119,790) | 161% | - | 1,550 us (1,460 to 1,780) | 5 | 0 | 3 |
| exudate 0.1.1 | 128 | 117,894 (117,392 to 117,918) | 188% | - | 13,900 us (12,900 to 15,400) | 3 | 0 | 3 |
| actix | 128 | 88,991 (88,118 to 89,008) | 192% | - | 3,360 us (3,240 to 3,480) | 20 | 0 | 3 |
| fiber | 128 | 88,332 (87,604 to 88,707) | 192% | - | 4,550 us (4,320 to 4,690) | 20 | 0 | 3 |
| bun | 128 | 78,053 (77,979 to 78,689) | 192% | - | 4,880 us (4,530 to 5,270) | 30 | 0 | 3 |
| axum | 128 | 76,163 (75,029 to 76,431) | 193% | - | 3,830 us (3,820 to 3,880) | 7 | 0 | 3 |
| hono-bun | 128 | 65,745 (64,670 to 65,905) | 195% | - | 5,990 us (5,590 to 6,150) | 32 | 0 | 3 |
| gin | 128 | 46,994 (46,480 to 47,593) | 195% | - | 8,280 us (8,250 to 8,470) | 11 | 0 | 3 |
| go-stdlib | 128 | 46,608 (45,990 to 47,118) | 195% | - | 8,060 us (7,940 to 8,260) | 10 | 0 | 3 |
| fastify | 128 | 18,654 (18,594 to 18,757) | 194% | - | 64,600 us (64,600 to 65,200) | 225 | 0 | 3 |
| express | 128 | 13,062 (12,973 to 13,664) | 193% | - | 101,700 us (99,000 to 101,700) | 280 | 0 | 3 |
| fastapi | 128 | 7,699 (7,626 to 7,803) | 191% | - | 114,000 us (112,400 to 115,200) | 378 | 0 | 3 |

**async**, AMD EPYC 7763 64-Core Processor, server on threads 0,1, load on 2,3

| Entry | Connections | Requests/s | CPU | us CPU/request | p99 | Memory MiB | Not 2xx | Rounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| viltrum | 1000 | 98,459 (98,093 to 98,497) | 167% | - | 11,900 us (11,700 to 12,300) | 8 | 0 | 3 |
| necronomicon | 1000 | 97,583 (97,388 to 97,615) | 116% | - | 11,500 us (11,500 to 11,800) | 8 | 0 | 3 |
| valk | 1000 | 97,524 (97,388 to 97,669) | 121% | - | 11,400 us (11,400 to 11,700) | 15 | 0 | 3 |
| blood | 1000 | 97,097 (96,719 to 97,174) | 113% | - | 11,500 us (11,400 to 11,900) | 5 | 0 | 3 |
| blood-http-tuned | 1000 | 96,519 (96,034 to 96,904) | 108% | - | 12,200 us (11,900 to 12,600) | 8 | 0 | 3 |
| blood-http | 1000 | 96,285 (96,092 to 96,677) | 101% | - | 12,300 us (12,300 to 12,400) | 8 | 0 | 3 |
| **exudate 0.2.0** | 1000 | 96,127 (95,689 to 96,482) | 157% | - | 12,900 us (12,900 to 13,300) | 8 | 0 | 3 |
| bun | 1000 | 91,026 (88,638 to 92,340) | 191% | - | 13,100 us (12,900 to 14,000) | 40 | 0 | 3 |
| ntex | 1000 | 90,130 (89,895 to 90,361) | 118% | - | 12,800 us (12,400 to 13,100) | 43 | 0 | 3 |
| actix | 1000 | 80,105 (79,584 to 80,759) | 139% | - | 14,400 us (14,300 to 14,400) | 53 | 0 | 3 |
| axum | 1000 | 78,870 (77,199 to 79,341) | 191% | - | 14,800 us (14,700 to 15,300) | 33 | 0 | 3 |
| hono-bun | 1000 | 74,286 (72,272 to 76,020) | 194% | - | 16,700 us (16,100 to 17,800) | 49 | 0 | 3 |
| fiber | 1000 | 59,139 (58,876 to 60,578) | 97% | - | 22,300 us (22,200 to 23,200) | 31 | 0 | 3 |
| go-stdlib | 1000 | 48,355 (48,062 to 49,786) | 203% | - | 43,000 us (41,600 to 44,100) | 52 | 0 | 3 |
| gin | 1000 | 48,049 (47,927 to 48,746) | 203% | - | 44,200 us (43,800 to 45,400) | 55 | 0 | 3 |
| fastify | 1000 | 44,173 (44,080 to 45,311) | 203% | - | 26,300 us (25,400 to 26,800) | 228 | 0 | 3 |
| express | 1000 | 21,702 (20,776 to 21,819) | 201% | - | 82,000 us (77,700 to 83,400) | 334 | 0 | 3 |
| fastapi | 1000 | 6,728 (6,647 to 6,798) | 197% | - | 558,300 us (275,200 to 638,600) | 385 | 0 | 3 |
| exudate 0.1.1 | 1000 | 190 (187 to 195) | 1% | - | 5,000,000 us (3,020,000 to 5,000,000) | 2 | 0 | 3 |

**latency-10k**, AMD EPYC 7763 64-Core Processor, server on threads 0,1, load on 2,3

| Entry | Connections | Requests/s | CPU | us CPU/request | p99 | Memory MiB | Not 2xx | Rounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| blood | 32 | 312 (312 to 312) | 1% | 30.0 (27.1 to 31.2) | 150 us (123 to 168) | 2 | 0 | 3 |
| necronomicon | 32 | 312 (312 to 312) | 1% | 31.1 (29.2 to 31.7) | 147 us (140 to 162) | 5 | 0 | 3 |
| blood-http | 32 | 312 (312 to 312) | 1% | 31.2 (27.6 to 32.3) | 159 us (129 to 174) | 4 | 0 | 3 |
| blood-http-tuned | 32 | 312 (312 to 312) | 1% | 32.9 (26.8 to 34.4) | 168 us (119 to 205) | 4 | 0 | 3 |
| viltrum | 32 | 312 (312 to 312) | 1% | 35.7 (33.5 to 41.0) | 169 us (153 to 249) | 4 | 0 | 3 |
| valk | 32 | 312 (312 to 312) | 1% | 37.2 (34.9 to 38.9) | 150 us (140 to 179) | 8 | 0 | 3 |
| **exudate 0.2.0** | 32 | 312 (312 to 312) | 1% | 37.7 (36.6 to 41.8) | 146 us (136 to 172) | 3 | 0 | 3 |
| ntex | 32 | 312 (312 to 312) | 1% | 38.6 (37.3 to 42.9) | 149 us (136 to 172) | 18 | 0 | 3 |
| actix | 32 | 312 (312 to 312) | 1% | 41.4 (39.3 to 45.0) | 158 us (136 to 176) | 16 | 0 | 3 |
| axum | 32 | 312 (312 to 312) | 1% | 46.7 (44.1 to 46.8) | 167 us (154 to 185) | 3 | 0 | 3 |
| exudate 0.1.1 | 32 | 312 (312 to 312) | 2% | 48.2 (46.0 to 49.0) | 179 us (159 to 181) | 2 | 0 | 3 |
| bun | 32 | 312 (312 to 312) | 2% | 57.6 (52.6 to 57.8) | 191 us (163 to 242) | 10 | 0 | 3 |
| hono-bun | 32 | 312 (312 to 312) | 2% | 68.7 (62.4 to 97.6) | 198 us (154 to 299) | 17 | 0 | 3 |
| fiber | 32 | 312 (312 to 312) | 2% | 81.7 (79.8 to 85.1) | 168 us (152 to 198) | 8 | 0 | 3 |
| fastify | 32 | 312 (312 to 312) | 4% | 119.7 (117.4 to 129.3) | 206 us (190 to 283) | 107 | 0 | 3 |
| gin | 32 | 312 (312 to 312) | 4% | 134.6 (133.1 to 140.3) | 187 us (181 to 221) | 9 | 0 | 3 |
| go-stdlib | 32 | 312 (312 to 312) | 4% | 136.8 (134.2 to 142.4) | 182 us (181 to 222) | 8 | 0 | 3 |
| express | 32 | 312 (312 to 312) | 6% | 197.9 (183.3 to 201.3) | 383 us (292 to 498) | 130 | 0 | 3 |
| fastapi | 32 | 312 (312 to 312) | 9% | 290.3 (273.5 to 295.6) | 529 us (435 to 677) | 357 | 0 | 3 |

**latency-1m**, AMD EPYC 7763 64-Core Processor, server on threads 0,1, load on 2,3

| Entry | Connections | Requests/s | CPU | us CPU/request | p99 | Memory MiB | Not 2xx | Rounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| blood | 32 | 31,247 (31,247 to 31,247) | 51% | 15.0 (14.7 to 16.8) | 116 us (106 to 130) | 2 | 0 | 3 |
| blood-http-tuned | 32 | 31,247 (31,247 to 31,247) | 50% | 14.8 (14.7 to 16.1) | 208 us (175 to 211) | 4 | 0 | 3 |
| necronomicon | 32 | 31,247 (31,247 to 31,248) | 55% | 16.3 (15.7 to 17.0) | 128 us (126 to 130) | 5 | 0 | 3 |
| blood-http | 32 | 31,247 (31,247 to 31,247) | 55% | 16.1 (15.8 to 16.5) | 197 us (194 to 217) | 4 | 0 | 3 |
| valk | 32 | 31,247 (31,247 to 31,248) | 67% | 19.3 (18.3 to 20.3) | 143 us (131 to 148) | 7 | 0 | 3 |
| **exudate 0.2.0** | 32 | 31,247 (31,247 to 31,248) | 75% | 21.6 (20.7 to 21.8) | 137 us (135 to 152) | 3 | 0 | 3 |
| viltrum | 32 | 31,248 (31,247 to 31,248) | 66% | 19.3 (18.7 to 19.6) | 350 us (263 to 363) | 3 | 0 | 3 |
| ntex | 32 | 31,247 (31,247 to 31,248) | 77% | 22.4 (21.5 to 22.7) | 189 us (172 to 922) | 18 | 0 | 3 |
| actix | 32 | 31,247 (31,247 to 31,247) | 82% | 24.0 (23.8 to 24.5) | 198 us (169 to 562) | 18 | 0 | 3 |
| exudate 0.1.1 | 32 | 31,247 (31,247 to 31,248) | 93% | 26.9 (25.8 to 28.1) | 172 us (164 to 172) | 2 | 0 | 3 |
| axum | 32 | 31,247 (31,247 to 31,248) | 101% | 29.2 (28.9 to 30.0) | 225 us (192 to 520) | 2 | 0 | 3 |
| bun | 32 | 31,248 (31,247 to 31,248) | 98% | 28.5 (27.4 to 28.7) | 314 us (291 to 678) | 20 | 0 | 3 |
| fiber | 32 | 31,247 (31,246 to 31,248) | 131% | 36.6 (36.5 to 39.1) | 292 us (267 to 364) | 8 | 0 | 3 |
| hono-bun | 32 | 31,248 (31,247 to 31,248) | 111% | 32.5 (30.5 to 33.7) | 532 us (529 to 1,004) | 30 | 0 | 3 |
| go-stdlib | 32 | 31,247 (31,247 to 31,247) | 158% | 45.2 (44.7 to 46.1) | 1,137 us (1,001 to 5,662) | 8 | 0 | 3 |
| gin | 32 | 31,247 (31,247 to 31,248) | 156% | 44.5 (43.6 to 46.7) | 1,333 us (1,294 to 2,017) | 9 | 0 | 3 |
| fastify | 32 | 31,247 (31,247 to 31,247) | 190% | 56.3 (54.8 to 57.5) | 18,184 us (13,204 to 46,736) | 122 | 0 | 3 |
| express | 32 | 19,687 (19,400 to 19,930) | 206% | 101.4 (100.2 to 102.8) | 8,103,936 us (8,067,072 to 8,173,568) | 265 | 0 | 3 |
| fastapi | 32 | 8,520 (8,310 to 8,525) | 202% | 234.7 (234.5 to 240.7) | 15,757,312 us (15,577,088 to 15,806,464) | 357 | 0 | 3 |

**connections-1m**, AMD EPYC 9V74 80-Core Processor, server on threads 0,1, load on 2,3

| Entry | Connections | Requests/s | CPU | us CPU/request | p99 | Memory MiB | Not 2xx | Rounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| blood-http-tuned | 31250 of 31250 | 7,812 (7,812 to 7,812) | 9% | 16.1 (16.1 to 16.1) | 59 us (58 to 60) | 122 | 0 | 3 |
| blood-http | 31250 of 31250 | 7,812 (7,812 to 7,812) | 9% | 16.1 (15.4 to 16.2) | 59 us (59 to 59) | 122 | 0 | 3 |
| blood | 31250 of 31250 | 7,812 (7,812 to 7,812) | 9% | 16.5 (16.4 to 16.5) | 57 us (57 to 58) | 121 | 0 | 3 |
| necronomicon | 31250 of 31250 | 7,812 (7,812 to 7,812) | 9% | 16.5 (15.6 to 16.6) | 59 us (58 to 60) | 124 | 0 | 3 |
| viltrum | 31250 of 31250 | 7,812 (7,812 to 7,812) | 11% | 18.7 (18.5 to 18.8) | 63 us (63 to 65) | 135 | 0 | 3 |
| **exudate 0.2.0** | 31250 of 31250 | 7,812 (7,812 to 7,812) | 12% | 20.1 (19.7 to 20.4) | 62 us (61 to 64) | 137 | 0 | 3 |
| valk | 31250 of 31250 | 7,812 (7,812 to 7,812) | 11% | 18.9 (18.3 to 18.9) | 60 us (60 to 61) | 151 | 0 | 3 |
| bun | 31250 of 31250 | 7,812 (7,812 to 7,812) | 14% | 24.5 (24.3 to 24.6) | 71 us (70 to 75) | 141 | 0 | 3 |
| ntex | 31250 of 31250 | 7,812 (7,812 to 7,812) | 12% | 20.8 (20.7 to 21.0) | 65 us (65 to 65) | 300 | 0 | 3 |
| actix | 31250 of 31250 | 7,812 (7,812 to 7,812) | 12% | 21.1 (20.6 to 21.1) | 65 us (65 to 66) | 730 | 0 | 3 |
| exudate 0.1.1 | 31250 of 31250 | 7,812 (7,812 to 7,812) | 20% | 37.7 (36.1 to 38.3) | 65 us (64 to 66) | 260 | 0 | 3 |
| fiber | 31250 of 31250 | 7,812 (7,812 to 7,812) | 27% | 44.0 (43.7 to 44.2) | 75 us (74 to 76) | 646 | 0 | 3 |

**json**, AMD EPYC 9V74 80-Core Processor, server on threads 0,1, load on 2,3

| Entry | Connections | Requests/s | CPU | us CPU/request | p99 | Memory MiB | Not 2xx | Rounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| blood-http | 128 | 30,530 (30,499 to 30,723) | 193% | - | 10,000 us (9,570 to 10,500) | 12 | 0 | 3 |
| blood-http-tuned | 128 | 30,086 (30,083 to 30,164) | 189% | - | 11,200 us (10,500 to 11,400) | 12 | 0 | 3 |
| blood | 128 | 29,289 (29,276 to 29,347) | 198% | - | 8,730 us (8,710 to 9,120) | 5 | 0 | 3 |
| valk | 128 | 25,248 (25,103 to 25,259) | 189% | - | 20,900 us (19,400 to 21,500) | 40 | 0 | 3 |
| necronomicon | 128 | 19,264 (19,258 to 19,285) | 191% | - | 143,200 us (139,800 to 178,600) | 8 | 0 | 3 |
| viltrum | 128 | 16,676 (16,658 to 16,694) | 197% | - | 25,300 us (24,200 to 25,800) | 16 | 0 | 3 |
| ntex | 128 | 12,741 (12,663 to 12,760) | 188% | - | 28,200 us (27,600 to 28,500) | 42 | 0 | 3 |
| **exudate 0.2.0** | 128 | 11,051 (11,050 to 11,141) | 194% | - | 23,200 us (22,900 to 25,200) | 11 | 0 | 3 |
| exudate 0.1.1 | 128 | 10,395 (10,336 to 10,442) | 189% | - | 255,800 us (253,900 to 290,200) | 5 | 0 | 3 |
| express | 128 | 3,213 (3,192 to 3,232) | 193% | - | 653,000 us (651,100 to 662,100) | 351 | 0 | 3 |
| gin | 128 | 2,436 (2,431 to 2,445) | 188% | - | 233,300 us (231,700 to 243,100) | 21 | 0 | 3 |

**json-comp**, INTEL(R) XEON(R) PLATINUM 8573C, server on threads 0,1, load on 2,3

| Entry | Connections | Requests/s | CPU | us CPU/request | p99 | Memory MiB | Not 2xx | Rounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| valk | 128 | 63,316 (63,295 to 63,461) | 191% | - | 6,620 us (6,420 to 6,730) | 14 | 0 | 3 |
| valk | 512 | 60,125 (60,101 to 60,343) | 191% | - | 32,600 us (32,200 to 34,500) | 21 | 0 | 3 |
| necronomicon | 128 | 62,848 (62,730 to 63,092) | 194% | - | 43,600 us (42,000 to 50,000) | 6 | 0 | 3 |
| necronomicon | 512 | 62,957 (62,898 to 62,978) | 194% | - | 219,600 us (197,200 to 220,500) | 6 | 0 | 3 |
| blood | 128 | 55,221 (54,973 to 55,267) | 194% | - | 4,600 us (4,530 to 4,620) | 3 | 0 | 3 |
| blood | 512 | 54,927 (54,764 to 55,103) | 193% | - | 17,800 us (16,300 to 17,900) | 6 | 0 | 3 |
| viltrum | 128 | 51,175 (51,012 to 51,280) | 191% | - | 6,870 us (6,370 to 7,270) | 5 | 0 | 3 |
| viltrum | 512 | 51,215 (50,997 to 51,471) | 184% | - | 26,400 us (25,300 to 26,500) | 8 | 0 | 3 |
| bun | 128 | 39,404 (38,871 to 39,557) | 193% | - | 6,810 us (6,410 to 7,120) | 35 | 0 | 3 |
| bun | 512 | 39,043 (38,968 to 40,154) | 186% | - | 23,400 us (22,400 to 24,200) | 36 | 0 | 3 |
| ntex | 128 | 47,737 (47,520 to 47,856) | 191% | - | 5,210 us (5,170 to 5,860) | 23 | 0 | 3 |
| ntex | 512 | 47,316 (47,308 to 47,582) | 186% | - | 16,000 us (15,800 to 18,300) | 38 | 0 | 3 |
| hono-bun | 128 | 25,242 (24,985 to 25,720) | 191% | - | 11,000 us (10,800 to 11,500) | 39 | 0 | 3 |
| hono-bun | 512 | 25,691 (25,406 to 26,292) | 188% | - | 37,500 us (35,400 to 38,600) | 41 | 0 | 3 |
| **exudate 0.2.0** | 128 | 22,264 (22,263 to 22,352) | 187% | - | 10,900 us (10,900 to 12,300) | 5 | 0 | 3 |
| **exudate 0.2.0** | 512 | 22,127 (22,006 to 22,293) | 184% | - | 33,800 us (29,600 to 39,000) | 8 | 0 | 3 |
| exudate 0.1.1 | 128 | 20,680 (20,629 to 20,751) | 188% | - | 122,000 us (111,500 to 175,600) | 3 | 0 | 3 |
| exudate 0.1.1 | 512 | 20,741 (20,715 to 20,774) | 186% | - | 579,700 us (571,800 to 592,100) | 5 | 0 | 3 |
| actix | 128 | 26,336 (26,282 to 26,807) | 193% | - | 8,660 us (6,810 to 9,930) | 29 | 0 | 3 |
| actix | 512 | 26,277 (26,016 to 26,470) | 187% | - | 27,700 us (27,300 to 28,000) | 57 | 0 | 3 |
| fiber | 128 | 12,558 (12,500 to 12,698) | 187% | - | 28,600 us (27,100 to 32,800) | 22 | 0 | 3 |
| fiber | 512 | 12,526 (12,518 to 12,750) | 188% | - | 67,500 us (65,500 to 72,100) | 47 | 0 | 3 |
| go-stdlib | 128 | 12,439 (12,429 to 12,625) | 188% | - | 28,700 us (28,300 to 28,900) | 16 | 0 | 3 |
| go-stdlib | 512 | 12,368 (12,347 to 12,488) | 187% | - | 68,000 us (67,100 to 68,600) | 32 | 0 | 3 |
| axum | 128 | 11,086 (9,964 to 11,208) | 187% | - | 22,100 us (21,800 to 22,600) | 8 | 0 | 3 |
| axum | 512 | 10,405 (9,849 to 10,655) | 187% | - | 100,200 us (98,900 to 104,100) | 22 | 0 | 3 |
| gin | 128 | 8,898 (8,850 to 8,984) | 187% | - | 31,100 us (30,400 to 32,200) | 17 | 0 | 3 |
| gin | 512 | 8,850 (8,825 to 8,923) | 186% | - | 89,600 us (87,900 to 101,300) | 34 | 0 | 3 |
| express | 128 | 3,409 (3,401 to 3,424) | 187% | - | 88,500 us (88,000 to 95,400) | 294 | 0 | 3 |
| express | 512 | 3,520 (3,511 to 3,565) | 185% | - | 2,480,000 us (2,390,000 to 2,480,000) | 278 | 0 | 3 |
| fastapi | 128 | 3,137 (3,119 to 3,171) | 188% | - | 216,600 us (214,800 to 238,000) | 364 | 0 | 3 |
| fastapi | 512 | 3,160 (3,118 to 3,167) | 186% | - | 2,860,000 us (2,210,000 to 2,870,000) | 364 | 0 | 3 |
| fastify | 128 | 3,065 (3,034 to 3,128) | 188% | - | 107,700 us (96,600 to 108,400) | 388 | 0 | 3 |
| fastify | 512 | 3,147 (3,134 to 3,212) | 187% | - | 2,680,000 us (2,550,000 to 2,840,000) | 411 | 0 | 3 |

**json-tls**, AMD EPYC 9V45 96-Core Processor, server on threads 0,1, load on 2,3

| Entry | Connections | Requests/s | CPU | us CPU/request | p99 | Memory MiB | Not 2xx | Rounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| blood-http | 128 | 144,631 (144,567 to 147,385) | 176% | - | 1,270 us (1,180 to 1,300) | 7 | 0 | 3 |
| valk | 128 | 142,045 (138,034 to 147,705) | 148% | - | 1,280 us (990 to 1,490) | 27 | 0 | 3 |
| necronomicon | 128 | 141,661 (138,028 to 141,795) | 180% | - | 1,240 us (1,200 to 1,370) | 11 | 0 | 3 |
| viltrum | 128 | 140,509 (137,955 to 141,058) | 162% | - | 1,330 us (1,270 to 1,340) | 8 | 0 | 3 |
| blood | 128 | 140,107 (138,494 to 142,388) | 160% | - | 52,570 us (46,700 to 54,920) | 3 | 0 | 3 |
| ntex | 128 | 136,086 (134,785 to 139,563) | 190% | - | 1,630 us (1,510 to 1,860) | 23 | 0 | 3 |
| actix | 128 | 122,668 (121,061 to 123,568) | 194% | - | 1,830 us (1,810 to 2,040) | 23 | 0 | 3 |
| bun | 128 | 121,760 (117,123 to 127,991) | 192% | - | 2,430 us (2,110 to 2,660) | 28 | 0 | 3 |
| axum | 128 | 106,536 (104,714 to 108,739) | 193% | - | 2,110 us (2,020 to 2,680) | 7 | 0 | 3 |
| hono-bun | 128 | 105,618 (99,349 to 111,299) | 194% | - | 3,090 us (2,630 to 3,530) | 34 | 0 | 3 |
| fiber | 128 | 68,190 (66,340 to 69,378) | 197% | - | 4,580 us (4,560 to 5,500) | 20 | 0 | 3 |
| fastify | 128 | 67,678 (66,227 to 69,479) | 197% | - | 4,050 us (3,850 to 4,140) | 220 | 0 | 3 |
| gin | 128 | 48,055 (47,530 to 51,193) | 194% | - | 8,760 us (8,200 to 9,220) | 13 | 0 | 3 |
| go-stdlib | 128 | 45,031 (44,945 to 45,295) | 195% | - | 9,420 us (8,980 to 9,990) | 12 | 0 | 3 |
| express | 128 | 43,221 (41,978 to 44,612) | 199% | - | 6,050 us (5,580 to 6,460) | 316 | 0 | 3 |
| fastapi | 128 | 9,066 (8,198 to 9,067) | 193% | - | 30,730 us (30,270 to 49,970) | 367 | 0 | 3 |

**8gbit**, AMD EPYC 9V45 96-Core Processor, server on threads 0,1, load on 2,3

| Entry | Connections | Requests/s | CPU | us CPU/request | p99 | Memory MiB | Not 2xx | Rounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| valk | 16 | 1,560 (1,560 to 1,560) | 4% | 21.8 (21.3 to 24.1) | 96 us (86 to 430) | 11 | 0 | 3 |
| necronomicon | 16 | 1,560 (1,560 to 1,560) | 4% | 24.9 (24.4 to 25.0) | 245 us (216 to 291) | 6 | 0 | 3 |
| ntex | 16 | 1,560 (1,560 to 1,560) | 5% | 28.8 (28.5 to 30.3) | 290 us (231 to 294) | 18 | 0 | 3 |
| actix | 16 | 1,560 (1,560 to 1,560) | 5% | 29.8 (27.5 to 31.7) | 294 us (95 to 332) | 16 | 0 | 3 |
| blood-http | 16 | 1,559 (1,559 to 1,559) | 4% | 22.0 (21.9 to 23.2) | 705 us (492 to 761) | 4 | 0 | 3 |
| axum | 16 | 1,560 (1,560 to 1,560) | 6% | 37.7 (32.5 to 40.7) | 124 us (78 to 129) | 3 | 0 | 3 |
| viltrum | 16 | 1,559 (1,559 to 1,559) | 4% | 24.9 (23.0 to 26.1) | 503 us (268 to 1,776) | 4 | 0 | 3 |
| blood | 16 | 1,557 (1,557 to 1,557) | 5% | 25.0 (24.9 to 25.7) | 563 us (411 to 616) | 2 | 0 | 3 |
| bun | 16 | 1,560 (1,560 to 1,560) | 6% | 35.4 (29.4 to 37.1) | 433 us (324 to 448) | 13 | 0 | 3 |
| hono-bun | 16 | 1,560 (1,560 to 1,560) | 7% | 41.4 (37.5 to 46.5) | 408 us (402 to 502) | 20 | 0 | 3 |
| fiber | 16 | 1,559 (1,558 to 1,559) | 8% | 50.8 (50.7 to 55.1) | 440 us (186 to 465) | 10 | 0 | 3 |
| go-stdlib | 16 | 1,560 (1,560 to 1,560) | 14% | 89.1 (86.4 to 91.4) | 310 us (294 to 714) | 8 | 0 | 3 |
| fastify | 16 | 1,560 (1,559 to 1,560) | 19% | 125.4 (103.9 to 131.3) | 1,522 us (1,209 to 2,155) | 145 | 0 | 3 |
| gin | 16 | 1,559 (1,559 to 1,560) | 15% | 93.1 (89.6 to 93.7) | 740 us (641 to 806) | 8 | 0 | 3 |
| express | 16 | 1,560 (1,558 to 1,560) | 22% | 131.8 (123.6 to 156.5) | 1,876 us (1,120 to 2,039) | 171 | 0 | 3 |
| fastapi | 16 | 1,560 (1,560 to 1,560) | 30% | 196.2 (188.1 to 251.7) | 733 us (621 to 762) | 358 | 0 | 3 |

### Compared with the published ranking

Rank correlation (Spearman) over 14 published entries: 0.98

#### Estimate, one line for the whole score

| Left out | Predicted score | Predicted place | Published score | Published place |
| --- | --- | --- | --- | --- |
| valk | 6650 | 4 | 6713 | 2 |
| necronomicon | 6588 | 6 | 6759 | 1 |
| viltrum | 6140 | 10 | 6665 | 3 |
| ntex | 5751 | 14 | 5914 | 12 |
| actix | 4811 | 26 | 4709 | 28 |
| bun | 4571 | 32 | 4782 | 26 |
| fiber | 3569 | 51 | 4373 | 37 |
| axum | 3581 | 51 | 2431 | 84 |
| hono-bun | 3115 | 58 | 2069 | 94 |
| gin | 1820 | 103 | 1211 | 118 |
| go-stdlib | 1768 | 104 | 1144 | 124 |
| fastify | 1145 | 123 | 1441 | 111 |
| express | 437 | 151 | 1132 | 126 |
| fastapi | -186 | 167 | 767 | 143 |

Error when left out: score median 566, largest 1151; places median 13, largest 36

- blood: 6459, place 8 of 167; median error 1 to 14, largest 1 to 19
- blood-http: 6074, place 11 of 167; median error 4 to 15, largest 1 to 25
- exudate: 4608, place 29 of 167; median error 21 to 43, largest 14 to 51

#### Estimate, one line per profile

| Left out | Predicted score | Predicted place | Published score | Published place |
| --- | --- | --- | --- | --- |
| valk | 6352 | 9 | 6713 | 2 |
| necronomicon | 6337 | 9 | 6759 | 1 |
| viltrum | 5942 | 12 | 6665 | 3 |
| ntex | 5642 | 15 | 5914 | 12 |
| actix | 4761 | 27 | 4709 | 28 |
| bun | 4462 | 35 | 4782 | 26 |
| fiber | 3618 | 51 | 4373 | 37 |
| axum | 3621 | 51 | 2431 | 84 |
| hono-bun | 3146 | 58 | 2069 | 94 |
| gin | 1928 | 100 | 1211 | 118 |
| go-stdlib | 1905 | 100 | 1144 | 124 |
| fastify | 1261 | 116 | 1441 | 111 |
| express | 735 | 144 | 1132 | 126 |
| fastapi | 504 | 151 | 767 | 143 |

Error when left out: score median 409, largest 1191; places median 9, largest 36

- blood: 6242, place 10 of 167; median error 4 to 14, largest 1 to 22
- blood-http: 5835, place 14 of 167; median error 10 to 17, largest 1 to 29
- exudate: 4605, place 29 of 167; median error 23 to 41, largest 14 to 52

### Not measured

- 8gbit, which these entries do not serve: exudate
- connections-1m, which these entries do not serve: axum, hono-bun, gin, go-stdlib, fastify, express, fastapi
- json-comp, which these entries do not serve: blood-http, blood-http-tuned
- json-tls, which these entries do not serve: exudate
- json, which these entries do not serve: actix, axum, bun, hono-bun, fiber, go-stdlib, fastify, fastapi
