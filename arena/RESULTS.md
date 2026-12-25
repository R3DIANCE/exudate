# HttpArena's HTTP/1.1 benchmark, on GitHub's runners

**A local ranking, not an official result.** exudate is not submitted to [HttpArena](https://www.http-arena.com). Its scripts, load generators and scoring formula ran here on small machines, with 14 entries of its published ranking, exudate and two Blood servers proposed to it. Not run: every other entry.

## exudate 0.1.1, 26 December 2026

exudate comes 12th of 17 with 3,464 of 7,000 points. Where the points go:

| Profile | Lost | Why |
| --- | --- | --- |
| 8gbit | 1000 | Not served: it needs TLS, and Blood's `tls` refuses HttpArena's certificate |
| async | 998 | A handler that waits holds up its whole thread |
| json-tls | 500 | Not served, as 8gbit |
| json-comp | 307 | 28,235 requests/s against 81,627 |
| baseline | 267 | 204,654 requests/s against 279,264 |
| connections-1m | 254 | Twice the processor time and memory of the leader |
| latency-1m, latency-10k | 156 | 40% more processor time per request than the leader |
| limited-conn | 54 | 243,630 requests/s against 257,430 |

`json` weighs nothing in the score yet: 7,586 requests/s against 23,618.

### How it was measured

- [Run 51850815406](https://github.com/R3DIANCE/exudate/actions/runs/51850815406), exudate 42b6cfd47c7bd9711442ba841702775e71e8674e. HttpArena, its published results (all as of 23 December 2026) and the two pull requests are pinned in [pins.env](pins.env).
- Each profile ran on one runner with 4 hardware threads: 2 for the server and 2 for the load, each pair one core. All entries of a profile shared the runner, the limits and the pinning. Different profiles had different processors, so compare only within a table.
- Three rounds, in an order that changed each time. Each round is the better of two measurements, or one for connections-1m. The tables show the median of the rounds.
- HttpArena uses 64 threads for the server, so connections and fixed rates are 1/32 of its own: 128 connections for 4,096, 31,250 for a million.
- No entry had an answer other than 2xx. exudate passed HttpArena's validation before.
- In limited-conn the fastest five used only 168 to 189% of 200% processor. There the load generator is part of the limit.
- async cannot exceed 100,000 requests/s: 1,000 connections that each wait 10 ms.

```sh
gh workflow run arena -f entries="exudate@COMMIT valk ntex" -f profiles='["baseline"]' -f rounds=3
gh run download RUN -D run && python arena/score.py local PATH_TO_HTTPARENA run
```

### What it says about the published ranking

The order of the 14 entries that are also published agrees well. The place itself does not carry over well: left out and then predicted from the others, an entry lands 10 places off in the median and up to 40.

**Estimate, not an official result:** exudate would come between place 48 and 89 of 167, and with the largest error seen between 33 and 112. No other entry has a profile as weak as exudate's async, so even this is rough.

### Points

| Place | Entry | Score | baseline | limited-conn | async | latency-10k | latency-1m | connections-1m | json | json-comp | json-tls | 8gbit | Published place |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | valk | 6735 | 938 | 977 | 994 | 880 | 944 | 924 | 782 | 1000 | 982 | 1000 | 2 |
| 2 | necronomicon | 6658 | 884 | 961 | 990 | 981 | 966 | 992 | 619 | 948 | 979 | 894 | 1 |
| 3 | blood | 6498 | 894 | 979 | 986 | 1000 | 986 | 984 | 970 | 903 | 969 | 725 | - |
| 4 | viltrum | 6455 | 879 | 1000 | 1000 | 921 | 974 | 957 | 521 | 916 | 971 | 728 | 3 |
| 5 | blood-http | 6238 | 1000 | 985 | 983 | 984 | 1000 | 1000 | 1000 | - | 1000 | 778 | - |
| 6 | ntex | 5906 | 814 | 960 | 914 | 908 | 906 | 785 | 405 | 458 | 941 | 826 | 12 |
| 7 | actix | 5195 | 609 | 783 | 825 | 878 | 896 | 730 | - | 279 | 848 | 798 | 28 |
| 8 | bun | 5110 | 484 | 729 | 979 | 719 | 826 | 904 | - | 701 | 842 | 602 | 26 |
| 9 | fiber | 4145 | 527 | 745 | 675 | 635 | 727 | 658 | - | 231 | 471 | 507 | 37 |
| 10 | axum | 4006 | 507 | 598 | 826 | 832 | 843 | - | - | 208 | 737 | 765 | 84 |
| 11 | hono-bun | 3769 | 430 | 595 | 882 | 652 | 798 | - | - | 426 | 730 | 559 | 94 |
| 12 | **exudate** | 3464 | 733 | 946 | 2 | 843 | 845 | 746 | 321 | 386 | - | - | - |
| 13 | gin | 2579 | 300 | 362 | 697 | 572 | 615 | - | 79 | 158 | 332 | 381 | 118 |
| 14 | go-stdlib | 2526 | 299 | 373 | 715 | 525 | 627 | - | - | 235 | 311 | 423 | 124 |
| 15 | fastify | 2349 | 177 | 160 | 752 | 523 | 702 | - | - | 43 | 468 | 393 | 111 |
| 16 | express | 1434 | 95 | 98 | 380 | 440 | 186 | - | 101 | 53 | 299 | 373 | 126 |
| 17 | fastapi | 745 | 48 | 50 | 83 | 320 | 20 | - | - | 61 | 63 | 333 | 143 |

### Measured, median of the rounds (lowest to highest)

**baseline**, AMD EPYC 9V74 80-Core Processor, server on threads 0,1, load on 2,3

| Entry | Connections | Requests/s | CPU | us CPU/request | p99 | Memory MiB | Not 2xx | Rounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| blood-http | 128 | 279,264 (279,250 to 279,295) | 186% | - | 583 us (577 to 616) | 4 | 0 | 3 |
| valk | 128 | 261,919 (261,596 to 267,917) | 188% | - | 611 us (609 to 614) | 10 | 0 | 3 |
| blood | 128 | 249,722 (247,757 to 257,111) | 178% | - | 597 us (595 to 616) | 3 | 0 | 3 |
| necronomicon | 128 | 246,828 (246,734 to 248,177) | 190% | - | 1,070 us (1,020 to 1,120) | 6 | 0 | 3 |
| viltrum | 128 | 245,353 (244,985 to 247,103) | 188% | - | 990 us (976 to 994) | 4 | 0 | 3 |
| ntex | 128 | 227,442 (227,154 to 228,531) | 191% | - | 742 us (730 to 770) | 19 | 0 | 3 |
| **exudate** | 128 | 204,654 (204,208 to 205,814) | 189% | - | 958 us (935 to 1,000) | 3 | 0 | 3 |
| actix | 128 | 169,994 (167,068 to 169,997) | 190% | - | 1,320 us (1,290 to 3,010) | 18 | 0 | 3 |
| fiber | 128 | 147,311 (147,105 to 147,530) | 198% | - | 1,850 us (1,840 to 1,930) | 10 | 0 | 3 |
| axum | 128 | 141,450 (137,935 to 143,332) | 193% | - | 1,930 us (1,910 to 1,930) | 5 | 0 | 3 |
| bun | 128 | 135,028 (134,268 to 136,874) | 191% | - | 1,650 us (1,620 to 3,510) | 32 | 0 | 3 |
| hono-bun | 128 | 120,007 (119,580 to 120,363) | 195% | - | 1,690 us (1,690 to 1,720) | 32 | 0 | 3 |
| gin | 128 | 83,855 (82,927 to 85,079) | 194% | - | 4,880 us (4,770 to 4,900) | 11 | 0 | 3 |
| go-stdlib | 128 | 83,558 (82,551 to 83,678) | 194% | - | 4,650 us (4,630 to 4,730) | 9 | 0 | 3 |
| fastify | 128 | 49,493 (48,783 to 50,302) | 195% | - | 4,700 us (4,200 to 4,700) | 129 | 0 | 3 |
| express | 128 | 26,537 (25,864 to 26,782) | 189% | - | 25,000 us (24,000 to 25,200) | 288 | 0 | 3 |
| fastapi | 128 | 13,313 (13,291 to 13,370) | 188% | - | 17,700 us (17,500 to 18,100) | 359 | 0 | 3 |

**limited-conn**, Intel(R) Xeon(R) 6973P-C, server on threads 0,1, load on 2,3

| Entry | Connections | Requests/s | CPU | us CPU/request | p99 | Memory MiB | Not 2xx | Rounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| viltrum | 128 | 257,430 (243,006 to 261,844) | 179% | - | 678 us (645 to 716) | 5 | 0 | 3 |
| blood-http | 128 | 253,476 (241,730 to 256,747) | 168% | - | 676 us (645 to 741) | 5 | 0 | 3 |
| blood | 128 | 252,101 (229,913 to 252,309) | 171% | - | 654 us (632 to 826) | 3 | 0 | 3 |
| valk | 128 | 251,430 (249,920 to 261,162) | 189% | - | 1,310 us (1,260 to 1,350) | 16 | 0 | 3 |
| necronomicon | 128 | 247,364 (239,385 to 249,568) | 169% | - | 699 us (688 to 734) | 6 | 0 | 3 |
| ntex | 128 | 247,209 (241,725 to 253,904) | 189% | - | 1,070 us (1,040 to 1,100) | 23 | 0 | 3 |
| **exudate** | 128 | 243,630 (235,360 to 246,608) | 190% | - | 6,730 us (6,450 to 7,110) | 3 | 0 | 3 |
| actix | 128 | 201,505 (197,443 to 203,987) | 190% | - | 1,660 us (1,590 to 1,760) | 19 | 0 | 3 |
| fiber | 128 | 191,849 (183,016 to 193,769) | 191% | - | 2,160 us (2,150 to 2,290) | 22 | 0 | 3 |
| bun | 128 | 187,633 (183,116 to 192,432) | 190% | - | 2,160 us (1,910 to 2,170) | 30 | 0 | 3 |
| axum | 128 | 153,966 (150,653 to 155,976) | 193% | - | 1,940 us (1,900 to 1,960) | 7 | 0 | 3 |
| hono-bun | 128 | 153,218 (149,638 to 155,314) | 193% | - | 2,850 us (2,670 to 2,900) | 39 | 0 | 3 |
| go-stdlib | 128 | 96,024 (90,963 to 96,926) | 193% | - | 4,160 us (4,140 to 4,410) | 10 | 0 | 3 |
| gin | 128 | 93,145 (87,640 to 93,928) | 191% | - | 4,530 us (4,450 to 4,800) | 11 | 0 | 3 |
| fastify | 128 | 41,127 (41,027 to 41,713) | 195% | - | 30,200 us (29,700 to 30,200) | 240 | 0 | 3 |
| express | 128 | 25,114 (24,877 to 25,457) | 193% | - | 57,000 us (55,800 to 58,200) | 286 | 0 | 3 |
| fastapi | 128 | 12,986 (12,543 to 13,218) | 192% | - | 71,200 us (70,100 to 75,200) | 394 | 0 | 3 |

**async**, INTEL(R) XEON(R) PLATINUM 8573C, server on threads 0,1, load on 2,3

| Entry | Connections | Requests/s | CPU | us CPU/request | p99 | Memory MiB | Not 2xx | Rounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| viltrum | 1000 | 99,284 (99,250 to 99,316) | 118% | - | 10,500 us (10,400 to 10,500) | 8 | 0 | 3 |
| valk | 1000 | 98,683 (98,651 to 98,719) | 82% | - | 10,300 us (10,300 to 10,400) | 18 | 0 | 3 |
| necronomicon | 1000 | 98,247 (98,244 to 98,334) | 79% | - | 10,500 us (10,400 to 10,500) | 8 | 0 | 3 |
| blood | 1000 | 97,906 (97,795 to 97,935) | 79% | - | 10,600 us (10,500 to 10,600) | 6 | 0 | 3 |
| blood-http | 1000 | 97,591 (97,473 to 97,637) | 75% | - | 11,000 us (10,800 to 11,100) | 8 | 0 | 3 |
| bun | 1000 | 97,198 (97,107 to 97,299) | 127% | - | 11,500 us (11,400 to 11,700) | 39 | 0 | 3 |
| ntex | 1000 | 90,698 (90,556 to 90,743) | 99% | - | 11,900 us (11,800 to 12,100) | 39 | 0 | 3 |
| hono-bun | 1000 | 87,597 (87,532 to 88,503) | 150% | - | 15,000 us (14,200 to 15,100) | 55 | 0 | 3 |
| axum | 1000 | 81,984 (81,972 to 82,390) | 129% | - | 14,100 us (13,900 to 14,300) | 35 | 0 | 3 |
| actix | 1000 | 81,860 (81,521 to 81,875) | 90% | - | 13,800 us (13,700 to 13,800) | 44 | 0 | 3 |
| fastify | 1000 | 74,643 (72,705 to 75,977) | 178% | - | 17,000 us (16,400 to 17,900) | 230 | 0 | 3 |
| go-stdlib | 1000 | 71,012 (70,414 to 71,457) | 181% | - | 26,600 us (25,700 to 26,600) | 52 | 0 | 3 |
| gin | 1000 | 69,224 (69,135 to 70,711) | 183% | - | 28,000 us (27,600 to 28,800) | 55 | 0 | 3 |
| fiber | 1000 | 67,056 (66,542 to 67,722) | 79% | - | 19,900 us (19,700 to 20,200) | 31 | 0 | 3 |
| express | 1000 | 37,720 (37,607 to 52,718) | 195% | - | 52,500 us (23,800 to 54,400) | 326 | 0 | 3 |
| fastapi | 1000 | 8,254 (8,189 to 8,305) | 193% | - | 237,400 us (231,500 to 238,000) | 385 | 0 | 3 |
| **exudate** | 1000 | 192 (189 to 195) | 1% | - | 5,000,000 us (5,000,000 to 5,000,000) | 2 | 0 | 3 |

**latency-10k**, AMD EPYC 9V45 96-Core Processor, server on threads 0,1, load on 2,3

| Entry | Connections | Requests/s | CPU | us CPU/request | p99 | Memory MiB | Not 2xx | Rounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| blood | 32 | 312 (312 to 312) | 0% | 13.9 (13.9 to 14.3) | 81 us (72 to 102) | 2 | 0 | 3 |
| blood-http | 32 | 312 (312 to 312) | 0% | 13.8 (13.4 to 14.2) | 133 us (87 to 156) | 4 | 0 | 3 |
| necronomicon | 32 | 312 (312 to 312) | 0% | 14.4 (14.0 to 18.0) | 83 us (79 to 164) | 5 | 0 | 3 |
| viltrum | 32 | 312 (312 to 312) | 0% | 16.0 (15.3 to 20.1) | 94 us (80 to 140) | 4 | 0 | 3 |
| ntex | 32 | 312 (312 to 312) | 0% | 17.0 (16.5 to 24.3) | 86 us (79 to 142) | 18 | 0 | 3 |
| valk | 32 | 312 (312 to 312) | 0% | 17.8 (16.9 to 22.8) | 94 us (88 to 129) | 7 | 0 | 3 |
| actix | 32 | 312 (312 to 312) | 0% | 17.9 (16.8 to 24.7) | 90 us (89 to 156) | 18 | 0 | 3 |
| **exudate** | 32 | 312 (312 to 312) | 1% | 19.8 (19.3 to 25.7) | 96 us (86 to 186) | 2 | 0 | 3 |
| axum | 32 | 312 (312 to 312) | 1% | 19.6 (17.7 to 25.1) | 105 us (84 to 150) | 2 | 0 | 3 |
| bun | 32 | 312 (312 to 312) | 1% | 27.5 (23.2 to 28.1) | 128 us (113 to 143) | 11 | 0 | 3 |
| hono-bun | 32 | 312 (312 to 312) | 1% | 36.0 (33.3 to 37.0) | 130 us (127 to 142) | 17 | 0 | 3 |
| fiber | 32 | 312 (312 to 312) | 1% | 41.2 (40.7 to 44.5) | 111 us (95 to 135) | 8 | 0 | 3 |
| gin | 32 | 312 (312 to 312) | 2% | 57.1 (56.8 to 68.8) | 124 us (114 to 207) | 9 | 0 | 3 |
| go-stdlib | 32 | 312 (312 to 312) | 2% | 66.0 (56.2 to 68.7) | 193 us (184 to 232) | 8 | 0 | 3 |
| fastify | 32 | 312 (312 to 312) | 2% | 65.2 (58.2 to 70.5) | 222 us (189 to 325) | 99 | 0 | 3 |
| express | 32 | 312 (312 to 312) | 3% | 110.3 (108.8 to 132.5) | 280 us (199 to 379) | 122 | 0 | 3 |
| fastapi | 32 | 312 (312 to 312) | 6% | 204.0 (120.3 to 205.5) | 405 us (224 to 436) | 357 | 0 | 3 |

**latency-1m**, Intel(R) Xeon(R) 6975P-C, server on threads 0,2, load on 1,3

| Entry | Connections | Requests/s | CPU | us CPU/request | p99 | Memory MiB | Not 2xx | Rounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| blood-http | 32 | 31,249 (31,248 to 31,249) | 33% | 9.4 (9.3 to 9.5) | 80 us (75 to 80) | 4 | 0 | 3 |
| blood | 32 | 31,249 (31,249 to 31,249) | 34% | 9.8 (9.5 to 10.2) | 78 us (76 to 79) | 2 | 0 | 3 |
| viltrum | 32 | 31,249 (31,248 to 31,249) | 35% | 9.9 (9.8 to 11.3) | 83 us (74 to 85) | 3 | 0 | 3 |
| necronomicon | 32 | 31,249 (31,249 to 31,249) | 36% | 10.3 (9.9 to 10.8) | 77 us (75 to 78) | 5 | 0 | 3 |
| valk | 32 | 31,249 (31,249 to 31,249) | 38% | 10.9 (10.3 to 10.9) | 78 us (75 to 80) | 8 | 0 | 3 |
| ntex | 32 | 31,249 (31,249 to 31,249) | 41% | 11.8 (11.4 to 12.1) | 81 us (79 to 81) | 18 | 0 | 3 |
| actix | 32 | 31,249 (31,249 to 31,249) | 41% | 11.7 (10.6 to 12.3) | 84 us (81 to 85) | 18 | 0 | 3 |
| **exudate** | 32 | 31,249 (31,249 to 31,249) | 46% | 13.2 (12.4 to 13.3) | 83 us (82 to 83) | 2 | 0 | 3 |
| axum | 32 | 31,249 (31,249 to 31,249) | 47% | 13.5 (13.0 to 13.9) | 85 us (84 to 87) | 2 | 0 | 3 |
| bun | 32 | 31,249 (31,249 to 31,249) | 49% | 14.0 (12.2 to 14.0) | 84 us (83 to 88) | 17 | 0 | 3 |
| hono-bun | 32 | 31,249 (31,249 to 31,249) | 52% | 14.8 (14.7 to 15.4) | 95 us (95 to 99) | 34 | 0 | 3 |
| fiber | 32 | 31,248 (31,248 to 31,249) | 73% | 20.1 (19.8 to 20.5) | 87 us (87 to 88) | 8 | 0 | 3 |
| fastify | 32 | 31,249 (31,248 to 31,249) | 71% | 20.1 (19.0 to 20.3) | 105 us (105 to 112) | 123 | 0 | 3 |
| go-stdlib | 32 | 31,249 (31,248 to 31,249) | 96% | 26.5 (26.1 to 27.4) | 160 us (154 to 220) | 8 | 0 | 3 |
| gin | 32 | 31,249 (31,249 to 31,249) | 97% | 26.5 (26.4 to 26.7) | 197 us (188 to 237) | 9 | 0 | 3 |
| express | 32 | 31,249 (31,248 to 31,249) | 131% | 37.9 (34.4 to 39.1) | 15,108 us (10,884 to 16,856) | 282 | 0 | 3 |
| fastapi | 32 | 15,622 (15,481 to 15,648) | 202% | 128.0 (127.8 to 129.0) | 12,578,816 us (12,021,760 to 12,709,888) | 357 | 0 | 3 |

**connections-1m**, Intel(R) Xeon(R) 6975P-C, server on threads 0,2, load on 1,3

| Entry | Connections | Requests/s | CPU | us CPU/request | p99 | Memory MiB | Not 2xx | Rounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| blood-http | 31250 of 31250 | 7,812 (7,812 to 7,812) | 9% | 15.5 (15.1 to 15.8) | 73 us (71 to 76) | 123 | 0 | 3 |
| necronomicon | 31250 of 31250 | 7,812 (7,812 to 7,812) | 9% | 15.9 (15.9 to 16.3) | 71 us (71 to 75) | 124 | 0 | 3 |
| blood | 31250 of 31250 | 7,812 (7,812 to 7,812) | 10% | 16.7 (16.1 to 16.7) | 75 us (72 to 76) | 121 | 0 | 3 |
| viltrum | 31250 of 31250 | 7,812 (7,812 to 7,812) | 10% | 16.8 (16.5 to 16.8) | 73 us (71 to 73) | 135 | 0 | 3 |
| valk | 31250 of 31250 | 7,812 (7,812 to 7,812) | 10% | 17.6 (17.4 to 17.7) | 72 us (70 to 73) | 151 | 0 | 3 |
| bun | 31250 of 31250 | 7,812 (7,812 to 7,812) | 12% | 20.5 (20.0 to 21.1) | 79 us (75 to 84) | 141 | 0 | 3 |
| ntex | 31250 of 31250 | 7,812 (7,812 to 7,812) | 12% | 20.9 (20.9 to 21.6) | 76 us (75 to 83) | 297 | 0 | 3 |
| **exudate** | 31250 of 31250 | 7,812 (7,812 to 7,812) | 18% | 30.4 (30.1 to 34.2) | 73 us (72 to 74) | 260 | 0 | 3 |
| actix | 31250 of 31250 | 7,812 (7,812 to 7,812) | 12% | 20.3 (20.1 to 20.5) | 77 us (77 to 77) | 730 | 0 | 3 |
| fiber | 31250 of 31250 | 7,812 (7,812 to 7,812) | 20% | 34.0 (33.3 to 34.2) | 77 us (76 to 77) | 647 | 0 | 3 |

**json**, INTEL(R) XEON(R) PLATINUM 8573C, server on threads 0,1, load on 2,3

| Entry | Connections | Requests/s | CPU | us CPU/request | p99 | Memory MiB | Not 2xx | Rounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| blood-http | 128 | 23,618 (23,610 to 23,687) | 194% | - | 13,900 us (13,200 to 14,200) | 12 | 0 | 3 |
| blood | 128 | 22,901 (22,878 to 22,910) | 191% | - | 11,200 us (11,200 to 11,600) | 5 | 0 | 3 |
| valk | 128 | 18,460 (18,350 to 18,479) | 194% | - | 28,800 us (25,400 to 31,300) | 41 | 0 | 3 |
| necronomicon | 128 | 14,616 (14,609 to 14,675) | 195% | - | 173,200 us (167,600 to 200,700) | 7 | 0 | 3 |
| viltrum | 128 | 12,316 (12,303 to 12,366) | 192% | - | 33,900 us (30,500 to 35,300) | 15 | 0 | 3 |
| ntex | 128 | 9,573 (9,567 to 9,584) | 185% | - | 38,900 us (34,100 to 41,400) | 40 | 0 | 3 |
| **exudate** | 128 | 7,586 (7,561 to 7,587) | 191% | - | 442,200 us (323,500 to 528,700) | 5 | 0 | 3 |
| express | 128 | 2,396 (2,357 to 2,416) | 194% | - | 880,400 us (874,900 to 891,500) | 356 | 0 | 3 |
| gin | 128 | 1,864 (1,864 to 1,884) | 190% | - | 275,200 us (271,200 to 276,700) | 20 | 0 | 3 |

**json-comp**, Intel(R) Xeon(R) 6973P-C, server on threads 0,1, load on 2,3

| Entry | Connections | Requests/s | CPU | us CPU/request | p99 | Memory MiB | Not 2xx | Rounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| valk | 128 | 81,627 (78,858 to 81,658) | 192% | - | 5,300 us (4,930 to 5,570) | 15 | 0 | 3 |
| valk | 512 | 72,975 (72,868 to 74,127) | 188% | - | 27,600 us (26,300 to 28,100) | 22 | 0 | 3 |
| necronomicon | 128 | 80,504 (80,067 to 80,920) | 197% | - | 37,500 us (36,300 to 44,900) | 6 | 0 | 3 |
| necronomicon | 512 | 81,337 (81,303 to 81,768) | 193% | - | 149,100 us (149,000 to 175,000) | 6 | 0 | 3 |
| viltrum | 128 | 69,136 (68,041 to 70,114) | 192% | - | 5,050 us (4,830 to 5,270) | 5 | 0 | 3 |
| viltrum | 512 | 68,391 (67,890 to 69,673) | 182% | - | 25,500 us (19,200 to 27,600) | 7 | 0 | 3 |
| blood | 128 | 72,997 (71,501 to 74,328) | 195% | - | 3,510 us (3,430 to 3,550) | 3 | 0 | 3 |
| blood | 512 | 71,764 (71,246 to 72,862) | 194% | - | 12,900 us (11,300 to 15,500) | 6 | 0 | 3 |
| bun | 128 | 48,255 (46,732 to 49,364) | 196% | - | 5,700 us (5,250 to 5,740) | 36 | 0 | 3 |
| bun | 512 | 48,183 (47,383 to 49,909) | 192% | - | 20,000 us (18,800 to 22,000) | 36 | 0 | 3 |
| ntex | 128 | 62,118 (60,121 to 63,165) | 192% | - | 4,580 us (4,000 to 4,830) | 23 | 0 | 3 |
| ntex | 512 | 60,772 (60,396 to 63,052) | 185% | - | 13,200 us (11,000 to 18,300) | 41 | 0 | 3 |
| hono-bun | 128 | 31,495 (30,923 to 31,629) | 191% | - | 8,420 us (8,380 to 10,400) | 39 | 0 | 3 |
| hono-bun | 512 | 31,129 (30,369 to 32,239) | 188% | - | 31,300 us (28,400 to 31,800) | 41 | 0 | 3 |
| **exudate** | 128 | 28,235 (27,936 to 28,387) | 188% | - | 80,800 us (80,100 to 86,000) | 3 | 0 | 3 |
| **exudate** | 512 | 28,418 (27,861 to 28,428) | 183% | - | 433,800 us (428,400 to 458,000) | 3 | 0 | 3 |
| actix | 128 | 32,835 (32,248 to 33,008) | 193% | - | 7,480 us (6,870 to 7,820) | 27 | 0 | 3 |
| actix | 512 | 32,780 (31,483 to 33,460) | 189% | - | 21,500 us (21,300 to 22,500) | 54 | 0 | 3 |
| go-stdlib | 128 | 17,142 (16,989 to 17,185) | 187% | - | 20,900 us (20,800 to 21,300) | 16 | 0 | 3 |
| go-stdlib | 512 | 16,679 (16,382 to 16,881) | 182% | - | 55,400 us (54,700 to 58,600) | 32 | 0 | 3 |
| fiber | 128 | 16,433 (16,331 to 16,586) | 185% | - | 23,700 us (23,400 to 28,800) | 23 | 0 | 3 |
| fiber | 512 | 16,076 (16,062 to 16,198) | 183% | - | 57,500 us (55,200 to 60,600) | 48 | 0 | 3 |
| axum | 128 | 14,479 (11,888 to 15,452) | 181% | - | 16,000 us (15,900 to 19,100) | 8 | 0 | 3 |
| axum | 512 | 15,338 (14,936 to 16,046) | 182% | - | 69,500 us (66,700 to 72,900) | 23 | 0 | 3 |
| gin | 128 | 11,607 (11,285 to 11,627) | 182% | - | 28,600 us (28,600 to 28,700) | 18 | 0 | 3 |
| gin | 512 | 11,289 (11,171 to 11,319) | 182% | - | 74,300 us (73,900 to 75,300) | 33 | 0 | 3 |
| fastapi | 128 | 4,503 (4,481 to 4,581) | 190% | - | 172,900 us (164,800 to 174,500) | 369 | 0 | 3 |
| fastapi | 512 | 4,570 (4,554 to 4,664) | 189% | - | 2,240,000 us (2,200,000 to 2,270,000) | 366 | 0 | 3 |
| express | 128 | 4,106 (3,819 to 4,472) | 186% | - | 73,500 us (65,500 to 81,000) | 305 | 0 | 3 |
| express | 512 | 4,171 (4,122 to 4,600) | 185% | - | 2,220,000 us (1,810,000 to 2,240,000) | 312 | 0 | 3 |
| fastify | 128 | 3,381 (3,335 to 3,564) | 185% | - | 93,800 us (91,600 to 116,600) | 394 | 0 | 3 |
| fastify | 512 | 3,489 (3,489 to 3,587) | 185% | - | 2,460,000 us (2,280,000 to 2,490,000) | 416 | 0 | 3 |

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
| valk | 6537 | 8 | 6713 | 2 |
| necronomicon | 6417 | 8 | 6759 | 1 |
| viltrum | 6163 | 10 | 6665 | 3 |
| ntex | 5580 | 15 | 5914 | 12 |
| actix | 4824 | 26 | 4709 | 28 |
| bun | 4709 | 28 | 4782 | 26 |
| fiber | 3555 | 51 | 4373 | 37 |
| axum | 3533 | 51 | 2431 | 84 |
| hono-bun | 3273 | 56 | 2069 | 94 |
| gin | 1906 | 100 | 1211 | 118 |
| go-stdlib | 1849 | 103 | 1144 | 124 |
| fastify | 1580 | 110 | 1441 | 111 |
| express | 348 | 153 | 1132 | 126 |
| fastapi | -705 | 167 | 767 | 143 |

Error when left out: score median 598, largest 1472; places median 10, largest 38

- blood: 6302, place 9 of 167; median error 1 to 14, largest 1 to 26
- blood-http: 6005, place 12 of 167; median error 6 to 18, largest 1 to 33
- exudate: 2835, place 68 of 167; median error 52 to 89, largest 38 to 112

#### Estimate, one line per profile

| Left out | Predicted score | Predicted place | Published score | Published place |
| --- | --- | --- | --- | --- |
| valk | 6145 | 10 | 6713 | 2 |
| necronomicon | 6077 | 11 | 6759 | 1 |
| viltrum | 5872 | 14 | 6665 | 3 |
| ntex | 5411 | 18 | 5914 | 12 |
| actix | 4724 | 28 | 4709 | 28 |
| bun | 4549 | 33 | 4782 | 26 |
| fiber | 3596 | 51 | 4373 | 37 |
| axum | 3578 | 51 | 2431 | 84 |
| hono-bun | 3324 | 54 | 2069 | 94 |
| gin | 2060 | 96 | 1211 | 118 |
| go-stdlib | 2043 | 96 | 1144 | 124 |
| fastify | 1717 | 105 | 1441 | 111 |
| express | 798 | 141 | 1132 | 126 |
| fastapi | 501 | 151 | 767 | 143 |

Error when left out: score median 625, largest 1255; places median 10, largest 40

- blood: 6014, place 12 of 167; median error 4 to 18, largest 1 to 27
- blood-http: 5705, place 14 of 167; median error 9 to 22, largest 1 to 36
- exudate: 3288, place 55 of 167; median error 48 to 75, largest 33 to 96

### Not measured

- 8gbit, which these entries do not serve: exudate
- connections-1m, which these entries do not serve: axum, hono-bun, gin, go-stdlib, fastify, express, fastapi
- json, which these entries do not serve: actix, axum, bun, hono-bun, fiber, go-stdlib, fastify, fastapi
- json-comp, which these entries do not serve: blood-http
- json-tls, which these entries do not serve: exudate
