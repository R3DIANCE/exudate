# HttpArena's HTTP/1.1 benchmark, on GitHub's runners

**A local ranking, not an official result.** exudate is not submitted to [HttpArena](https://www.http-arena.com). Its scripts, load generators and scoring formula ran here on small machines, with 14 entries of its published ranking, exudate and Blood servers proposed to it. Not run: every other entry.

## exudate 0.3.0, 26 December 2026

exudate comes 8th of 17 with 5,038 of 7,000 points, 20 points behind the 7th. 0.2.0 was 8th with 4,853, 0.1.1 was 12th. In the eight profiles without TLS, which are all it can serve, it is 5th; 0.2.0 was 6th.

Median of three rounds. All of a row shared one runner:

| Profile | 0.2.0 | 0.3.0 | blood-http | Best |
| --- | --- | --- | --- | --- |
| baseline, requests/s | 246,877 | 247,709 | 278,611 | 279,012 |
| limited-conn, requests/s | 120,475 | 120,996 | 117,628 | 122,065 |
| async, requests/s | 96,793 | 96,992 | 96,945 | 98,676 |
| json, requests/s | 8,170 | 21,790 | 23,640 | 23,640 |
| json-comp at 128, requests/s | 25,294 | 48,717 | not served | 68,668 |
| latency-10k, us CPU/request | 26.1 | 26.5 | 20.4 | 20.0 |
| latency-1m, us CPU/request | 12.5 | 12.5 | 10.6 | 10.6 |
| connections-1m, us CPU/request | 20.3 | 20.3 | 16.7 | 16.4 |
| connections-1m, MiB | 138 | 138 | 123 | 121 |

0.3.0 is faster in `json` and `json-comp`, and the same within the spread in the others. Against blood-http it is ahead in limited-conn, equal in async, and behind in the rest.

What limits it now:

- `json-tls` and `8gbit` are not served. They need TLS, and Blood's `tls` refuses HttpArena's certificate. They hold 1,500 of the 7,000 points.
- `baseline` is 11% behind the fastest, and the latency profiles take 18 to 30% more processor time than blood-http. exudate does more work of its own per request, over half of it in Blood's `http` parser and dispatch.
- `connections-1m` takes 15 MiB more memory than blood-http, about half a kilobyte per connection.

### How it was measured

- [Run 51948172084](https://github.com/R3DIANCE/exudate/actions/runs/51948172084), exudate f46f30b, whose library code is that of 0.3.0. HttpArena, its published results (all as of 23 December 2026) and the two pull requests are pinned in [pins.env](pins.env).
- `json-tls` and `8gbit` were not repeated: the other entries' numbers come from [run 51850815406](https://github.com/R3DIANCE/exudate/actions/runs/51850815406).
- Each profile ran on one runner with 4 hardware threads: 2 for the server and 2 for the load, each pair one core. All entries of a profile shared the runner, the limits and the pinning. Different profiles had different processors, so compare only within a table.
- Three rounds, in an order that changed each time. Each round is the better of two measurements, or one for connections-1m. The tables show the median of the rounds.
- HttpArena uses 64 threads for the server, so connections and fixed rates are 1/32 of its own: 128 connections for 4,096, 31,250 for a million.
- No entry had an answer other than 2xx.
- In limited-conn the leaders used only 162 to 184% of 200% processor. There the load generator is part of the limit.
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

Each measured in one job with what it is compared to:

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

The order of the 14 entries that are also published agrees well. The place itself does not carry over well: left out and then predicted from the others, an entry lands 10 places off in the median and up to 37.

**Estimate, not an official result:** exudate would come between place 19 and 41 of 167, and with the largest error seen between 14 and 51.

### Points

| Place | Entry | Score | baseline | limited-conn | async | latency-10k | latency-1m | connections-1m | json | json-comp | json-tls | 8gbit | Published place |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | valk | 6739 | 935 | 994 | 992 | 874 | 955 | 913 | 831 | 1000 | 982 | 1000 | 2 |
| 2 | necronomicon | 6678 | 891 | 958 | 991 | 1000 | 966 | 991 | 634 | 959 | 979 | 894 | 1 |
| 3 | blood | 6483 | 899 | 967 | 987 | 989 | 1000 | 1000 | 935 | 851 | 969 | 725 | - |
| 4 | viltrum | 6378 | 885 | 980 | 1000 | 916 | 950 | 933 | 538 | 868 | 971 | 728 | 3 |
| 5 | blood-http | 6208 | 1000 | 964 | 982 | 980 | 990 | 998 | 1000 | - | 1000 | 778 | - |
| 6 | ntex | 5929 | 816 | 1000 | 917 | 866 | 886 | 795 | 407 | 457 | 941 | 826 | 12 |
| 7 | actix | 5058 | 599 | 713 | 822 | 829 | 855 | 729 | - | 264 | 848 | 798 | 28 |
| 8 | **exudate** | 5038 | 889 | 991 | 983 | 864 | 918 | 922 | 922 | 724 | - | - | - |
| 9 | bun | 4963 | 481 | 655 | 946 | 722 | 820 | 868 | - | 695 | 842 | 602 | 26 |
| 10 | fiber | 4061 | 525 | 710 | 647 | 628 | 758 | 620 | - | 245 | 471 | 507 | 37 |
| 11 | axum | 3968 | 495 | 627 | 816 | 806 | 805 | - | - | 182 | 737 | 765 | 84 |
| 12 | hono-bun | 3588 | 421 | 540 | 815 | 653 | 754 | - | - | 369 | 730 | 559 | 94 |
| 13 | gin | 2442 | 297 | 383 | 553 | 533 | 611 | - | 76 | 178 | 332 | 381 | 118 |
| 14 | go-stdlib | 2392 | 302 | 383 | 564 | 536 | 612 | - | - | 235 | 311 | 423 | 124 |
| 15 | fastify | 2040 | 175 | 157 | 491 | 488 | 644 | - | - | 50 | 468 | 393 | 111 |
| 16 | express | 1274 | 95 | 109 | 237 | 414 | 151 | - | 103 | 55 | 299 | 373 | 126 |
| 17 | fastapi | 754 | 48 | 64 | 71 | 331 | 18 | - | - | 67 | 63 | 333 | 143 |

Without the TLS profiles, with 0.2.0 and the tuned variant of blood-http. Points are relative to the best entry present, so they differ a little:

| Place | Entry | Score | baseline | limited-conn | async | latency-10k | latency-1m | connections-1m | json | json-comp | Published place |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | necronomicon | 5290 | 890 | 958 | 991 | 1000 | 966 | 989 | 634 | 959 | 1 |
| 2 | blood | 5269 | 898 | 967 | 987 | 989 | 1000 | 997 | 935 | 851 | - |
| 3 | valk | 5244 | 934 | 994 | 992 | 874 | 955 | 911 | 831 | 1000 | 2 |
| 4 | viltrum | 5161 | 883 | 980 | 1000 | 916 | 950 | 931 | 538 | 868 | 3 |
| 5 | **exudate 0.3.0** | 5034 | 888 | 991 | 983 | 864 | 918 | 919 | 922 | 724 | - |
| 6 | blood-http-tuned | 4928 | 1000 | 959 | 984 | 983 | 986 | 1000 | 986 | - | - |
| 7 | blood-http | 4925 | 999 | 964 | 982 | 980 | 990 | 996 | 1000 | - | - |
| 8 | exudate 0.2.0 | 4877 | 885 | 987 | 981 | 872 | 921 | 923 | 346 | 409 | - |
| 9 | ntex | 4629 | 815 | 1000 | 917 | 866 | 886 | 792 | 407 | 457 | 12 |
| 10 | bun | 3964 | 480 | 655 | 946 | 722 | 820 | 866 | - | 695 | 26 |
| 11 | actix | 3833 | 598 | 713 | 822 | 829 | 855 | 727 | - | 264 | 28 |
| 12 | fiber | 3316 | 525 | 710 | 647 | 628 | 758 | 619 | - | 245 | 37 |
| 13 | axum | 2834 | 494 | 627 | 816 | 806 | 805 | - | - | 182 | 84 |
| 14 | hono-bun | 2663 | 420 | 540 | 815 | 653 | 754 | - | - | 369 | 94 |
| 15 | gin | 1894 | 297 | 383 | 553 | 533 | 611 | - | 76 | 178 | 118 |
| 16 | go-stdlib | 1843 | 301 | 383 | 564 | 536 | 612 | - | - | 235 | 124 |
| 17 | fastify | 1413 | 174 | 157 | 491 | 488 | 644 | - | - | 50 | 111 |
| 18 | express | 752 | 95 | 109 | 237 | 414 | 151 | - | 103 | 55 | 126 |
| 19 | fastapi | 390 | 48 | 64 | 71 | 331 | 18 | - | - | 67 | 143 |

### Measured, median of the rounds (lowest to highest)

**baseline**, AMD EPYC 9V74 80-Core Processor, server on threads 0,1, load on 2,3

| Entry | Connections | Requests/s | CPU | us CPU/request | p99 | Memory MiB | Not 2xx | Rounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| blood-http-tuned | 128 | 279,012 (278,017 to 279,502) | 180% | - | 588 us (582 to 617) | 4 | 0 | 3 |
| blood-http | 128 | 278,611 (276,338 to 279,237) | 188% | - | 598 us (592 to 651) | 4 | 0 | 3 |
| valk | 128 | 260,564 (257,415 to 261,934) | 187% | - | 630 us (625 to 639) | 10 | 0 | 3 |
| blood | 128 | 250,468 (249,034 to 251,014) | 186% | - | 659 us (645 to 691) | 2 | 0 | 3 |
| necronomicon | 128 | 248,328 (247,388 to 261,423) | 189% | - | 1,090 us (1,050 to 1,130) | 5 | 0 | 3 |
| **exudate 0.3.0** | 128 | 247,709 (247,601 to 248,056) | 190% | - | 642 us (640 to 667) | 3 | 0 | 3 |
| exudate 0.2.0 | 128 | 246,877 (246,455 to 247,591) | 190% | - | 645 us (643 to 660) | 3 | 0 | 3 |
| viltrum | 128 | 246,439 (244,613 to 247,605) | 190% | - | 977 us (969 to 1,080) | 4 | 0 | 3 |
| ntex | 128 | 227,316 (226,078 to 227,619) | 189% | - | 693 us (693 to 698) | 19 | 0 | 3 |
| actix | 128 | 166,833 (165,548 to 168,046) | 195% | - | 1,310 us (1,300 to 1,310) | 17 | 0 | 3 |
| fiber | 128 | 146,409 (146,058 to 146,703) | 197% | - | 1,790 us (1,730 to 1,860) | 9 | 0 | 3 |
| axum | 128 | 137,861 (137,719 to 139,998) | 196% | - | 1,980 us (1,950 to 2,080) | 6 | 0 | 3 |
| bun | 128 | 133,956 (131,242 to 140,369) | 193% | - | 1,720 us (1,660 to 3,770) | 32 | 0 | 3 |
| hono-bun | 128 | 117,239 (112,498 to 118,011) | 196% | - | 1,850 us (1,710 to 1,890) | 33 | 0 | 3 |
| go-stdlib | 128 | 84,026 (82,050 to 84,900) | 197% | - | 4,600 us (4,580 to 4,760) | 9 | 0 | 3 |
| gin | 128 | 82,822 (80,726 to 86,902) | 194% | - | 4,970 us (4,680 to 5,040) | 11 | 0 | 3 |
| fastify | 128 | 48,672 (47,265 to 49,884) | 182% | - | 4,300 us (4,290 to 4,730) | 128 | 0 | 3 |
| express | 128 | 26,497 (25,933 to 27,757) | 193% | - | 24,500 us (20,400 to 25,500) | 286 | 0 | 3 |
| fastapi | 128 | 13,318 (12,774 to 13,360) | 189% | - | 19,200 us (17,100 to 19,300) | 359 | 0 | 3 |

**limited-conn**, AMD EPYC 7763 64-Core Processor, server on threads 0,1, load on 2,3

| Entry | Connections | Requests/s | CPU | us CPU/request | p99 | Memory MiB | Not 2xx | Rounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ntex | 128 | 122,065 (121,653 to 122,191) | 188% | - | 1,760 us (1,680 to 1,780) | 21 | 0 | 3 |
| valk | 128 | 121,321 (120,977 to 123,364) | 184% | - | 1,530 us (1,500 to 1,680) | 14 | 0 | 3 |
| **exudate 0.3.0** | 128 | 120,996 (120,342 to 121,312) | 181% | - | 1,440 us (1,400 to 2,030) | 4 | 0 | 3 |
| exudate 0.2.0 | 128 | 120,475 (120,128 to 120,511) | 183% | - | 1,400 us (1,380 to 1,450) | 4 | 0 | 3 |
| viltrum | 128 | 119,610 (119,489 to 119,843) | 178% | - | 1,450 us (1,430 to 1,510) | 5 | 0 | 3 |
| blood | 128 | 118,060 (117,844 to 121,529) | 170% | - | 1,420 us (1,410 to 1,620) | 3 | 0 | 3 |
| blood-http | 128 | 117,628 (117,566 to 118,418) | 162% | - | 1,470 us (1,460 to 1,660) | 5 | 0 | 3 |
| blood-http-tuned | 128 | 117,032 (116,232 to 117,533) | 160% | - | 1,550 us (1,500 to 1,700) | 5 | 0 | 3 |
| necronomicon | 128 | 116,915 (116,700 to 117,197) | 165% | - | 1,540 us (1,460 to 1,580) | 6 | 0 | 3 |
| actix | 128 | 87,012 (86,224 to 88,321) | 191% | - | 3,610 us (3,610 to 3,720) | 19 | 0 | 3 |
| fiber | 128 | 86,684 (86,502 to 86,885) | 192% | - | 4,650 us (4,580 to 4,660) | 21 | 0 | 3 |
| bun | 128 | 79,931 (78,951 to 79,998) | 192% | - | 4,720 us (4,570 to 4,850) | 30 | 0 | 3 |
| axum | 128 | 76,501 (76,016 to 76,749) | 194% | - | 3,800 us (3,790 to 3,820) | 7 | 0 | 3 |
| hono-bun | 128 | 65,885 (65,397 to 65,982) | 195% | - | 5,730 us (5,600 to 5,740) | 33 | 0 | 3 |
| gin | 128 | 46,788 (46,618 to 47,524) | 193% | - | 8,370 us (8,250 to 8,550) | 11 | 0 | 3 |
| go-stdlib | 128 | 46,710 (46,440 to 47,000) | 194% | - | 8,080 us (8,050 to 8,230) | 10 | 0 | 3 |
| fastify | 128 | 19,105 (18,751 to 19,207) | 194% | - | 64,300 us (63,400 to 68,300) | 224 | 0 | 3 |
| express | 128 | 13,292 (13,284 to 13,921) | 194% | - | 99,100 us (95,400 to 102,300) | 284 | 0 | 3 |
| fastapi | 128 | 7,772 (7,731 to 7,823) | 192% | - | 112,900 us (112,300 to 113,700) | 378 | 0 | 3 |

**async**, AMD EPYC 7763 64-Core Processor, server on threads 0,1, load on 2,3

| Entry | Connections | Requests/s | CPU | us CPU/request | p99 | Memory MiB | Not 2xx | Rounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| viltrum | 1000 | 98,676 (98,652 to 98,779) | 166% | - | 11,300 us (11,100 to 11,400) | 8 | 0 | 3 |
| valk | 1000 | 97,854 (97,836 to 97,909) | 112% | - | 11,100 us (10,900 to 11,400) | 14 | 0 | 3 |
| necronomicon | 1000 | 97,810 (97,805 to 97,911) | 111% | - | 11,200 us (11,100 to 11,300) | 9 | 0 | 3 |
| blood | 1000 | 97,409 (97,335 to 97,417) | 107% | - | 11,100 us (11,100 to 11,200) | 5 | 0 | 3 |
| blood-http-tuned | 1000 | 97,108 (96,985 to 97,161) | 99% | - | 11,900 us (11,800 to 12,000) | 8 | 0 | 3 |
| **exudate 0.3.0** | 1000 | 96,992 (96,803 to 97,076) | 143% | - | 11,900 us (11,800 to 12,000) | 9 | 0 | 3 |
| blood-http | 1000 | 96,945 (96,872 to 96,990) | 97% | - | 11,600 us (11,600 to 12,000) | 8 | 0 | 3 |
| exudate 0.2.0 | 1000 | 96,793 (96,425 to 97,071) | 141% | - | 12,200 us (11,600 to 13,000) | 9 | 0 | 3 |
| bun | 1000 | 93,328 (92,878 to 93,551) | 186% | - | 12,600 us (12,000 to 12,700) | 40 | 0 | 3 |
| ntex | 1000 | 90,483 (90,454 to 90,577) | 82% | - | 12,300 us (12,100 to 12,300) | 42 | 0 | 3 |
| actix | 1000 | 81,083 (81,051 to 81,090) | 115% | - | 14,000 us (13,900 to 14,200) | 53 | 0 | 3 |
| axum | 1000 | 80,547 (80,223 to 80,636) | 172% | - | 14,000 us (14,000 to 14,200) | 36 | 0 | 3 |
| hono-bun | 1000 | 80,449 (78,297 to 80,582) | 192% | - | 15,200 us (14,900 to 16,000) | 49 | 0 | 3 |
| fiber | 1000 | 63,855 (63,137 to 63,891) | 85% | - | 20,000 us (19,900 to 20,600) | 31 | 0 | 3 |
| go-stdlib | 1000 | 55,691 (55,428 to 56,048) | 203% | - | 37,000 us (36,800 to 37,200) | 52 | 0 | 3 |
| gin | 1000 | 54,617 (54,437 to 55,487) | 202% | - | 38,300 us (37,600 to 39,100) | 55 | 0 | 3 |
| fastify | 1000 | 48,451 (47,271 to 48,813) | 203% | - | 24,800 us (23,700 to 28,400) | 230 | 0 | 3 |
| express | 1000 | 23,425 (23,278 to 24,291) | 202% | - | 75,300 us (74,600 to 81,200) | 339 | 0 | 3 |
| fastapi | 1000 | 7,024 (6,985 to 7,025) | 197% | - | 390,400 us (226,100 to 397,000) | 385 | 0 | 3 |

**latency-10k**, AMD EPYC 9V74 80-Core Processor, server on threads 0,1, load on 2,3

| Entry | Connections | Requests/s | CPU | us CPU/request | p99 | Memory MiB | Not 2xx | Rounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| necronomicon | 32 | 312 (312 to 312) | 1% | 20.0 (19.6 to 20.6) | 100 us (100 to 110) | 5 | 0 | 3 |
| blood | 32 | 312 (312 to 312) | 1% | 20.2 (19.9 to 20.8) | 104 us (101 to 105) | 2 | 0 | 3 |
| blood-http-tuned | 32 | 312 (312 to 312) | 1% | 20.3 (19.7 to 20.9) | 110 us (103 to 111) | 4 | 0 | 3 |
| blood-http | 32 | 312 (312 to 312) | 1% | 20.4 (19.6 to 20.6) | 112 us (103 to 112) | 4 | 0 | 3 |
| viltrum | 32 | 312 (312 to 312) | 1% | 23.4 (22.0 to 24.7) | 111 us (104 to 125) | 4 | 0 | 3 |
| valk | 32 | 312 (312 to 312) | 1% | 26.0 (24.1 to 26.5) | 111 us (102 to 112) | 7 | 0 | 3 |
| exudate 0.2.0 | 32 | 312 (312 to 312) | 1% | 26.1 (24.1 to 26.2) | 111 us (104 to 111) | 3 | 0 | 3 |
| ntex | 32 | 312 (312 to 312) | 1% | 26.5 (25.7 to 27.6) | 112 us (111 to 127) | 18 | 0 | 3 |
| **exudate 0.3.0** | 32 | 312 (312 to 312) | 1% | 26.5 (25.2 to 26.6) | 113 us (106 to 113) | 3 | 0 | 3 |
| actix | 32 | 312 (312 to 312) | 1% | 28.7 (27.2 to 29.8) | 119 us (113 to 124) | 18 | 0 | 3 |
| axum | 32 | 312 (312 to 312) | 1% | 30.4 (28.2 to 31.7) | 123 us (115 to 123) | 2 | 0 | 3 |
| bun | 32 | 312 (312 to 312) | 1% | 40.0 (37.1 to 40.6) | 129 us (121 to 132) | 11 | 0 | 3 |
| hono-bun | 32 | 312 (312 to 312) | 2% | 50.9 (47.9 to 52.1) | 146 us (137 to 153) | 18 | 0 | 3 |
| fiber | 32 | 312 (312 to 312) | 2% | 60.2 (57.6 to 62.6) | 129 us (121 to 137) | 8 | 0 | 3 |
| go-stdlib | 32 | 312 (312 to 312) | 3% | 100.2 (99.1 to 104.5) | 148 us (145 to 152) | 8 | 0 | 3 |
| gin | 32 | 312 (312 to 312) | 3% | 101.7 (95.5 to 102.7) | 149 us (145 to 152) | 9 | 0 | 3 |
| fastify | 32 | 312 (312 to 312) | 4% | 123.0 (109.0 to 124.4) | 199 us (181 to 264) | 108 | 0 | 3 |
| express | 32 | 312 (312 to 312) | 6% | 188.0 (186.1 to 200.5) | 292 us (264 to 323) | 131 | 0 | 3 |
| fastapi | 32 | 312 (312 to 312) | 8% | 255.7 (248.8 to 256.0) | 475 us (462 to 482) | 357 | 0 | 3 |

**latency-1m**, Intel(R) Xeon(R) 6973P-C, server on threads 0,1, load on 2,3

| Entry | Connections | Requests/s | CPU | us CPU/request | p99 | Memory MiB | Not 2xx | Rounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| blood | 32 | 31,248 (31,248 to 31,248) | 34% | 10.6 (10.2 to 11.0) | 80 us (80 to 81) | 2 | 0 | 3 |
| blood-http | 32 | 31,248 (31,248 to 31,248) | 34% | 10.6 (10.3 to 11.4) | 88 us (88 to 91) | 3 | 0 | 3 |
| blood-http-tuned | 32 | 31,248 (31,248 to 31,248) | 34% | 10.6 (9.5 to 10.6) | 87 us (87 to 124) | 4 | 0 | 3 |
| necronomicon | 32 | 31,248 (31,248 to 31,249) | 36% | 11.2 (10.5 to 11.7) | 88 us (86 to 88) | 5 | 0 | 3 |
| valk | 32 | 31,248 (31,248 to 31,249) | 37% | 11.5 (11.1 to 11.7) | 86 us (86 to 91) | 7 | 0 | 3 |
| viltrum | 32 | 31,248 (31,248 to 31,248) | 36% | 11.4 (11.0 to 12.0) | 91 us (88 to 101) | 3 | 0 | 3 |
| exudate 0.2.0 | 32 | 31,248 (31,248 to 31,248) | 40% | 12.5 (12.1 to 12.9) | 84 us (81 to 84) | 3 | 0 | 3 |
| **exudate 0.3.0** | 32 | 31,248 (31,248 to 31,248) | 40% | 12.5 (12.4 to 13.7) | 84 us (81 to 85) | 3 | 0 | 3 |
| ntex | 32 | 31,248 (31,248 to 31,248) | 44% | 13.5 (12.9 to 13.5) | 86 us (83 to 88) | 18 | 0 | 3 |
| actix | 32 | 31,248 (31,248 to 31,249) | 45% | 14.3 (14.0 to 14.6) | 88 us (87 to 89) | 16 | 0 | 3 |
| bun | 32 | 31,248 (31,247 to 31,249) | 51% | 15.8 (14.8 to 15.8) | 99 us (97 to 101) | 18 | 0 | 3 |
| axum | 32 | 31,248 (31,248 to 31,249) | 53% | 16.5 (16.3 to 17.0) | 91 us (90 to 93) | 2 | 0 | 3 |
| fiber | 32 | 31,248 (31,248 to 31,248) | 68% | 19.9 (19.4 to 20.3) | 89 us (87 to 91) | 8 | 0 | 3 |
| hono-bun | 32 | 31,249 (31,248 to 31,249) | 58% | 18.0 (17.5 to 18.1) | 147 us (128 to 155) | 34 | 0 | 3 |
| fastify | 32 | 31,248 (31,248 to 31,248) | 85% | 25.4 (24.3 to 25.4) | 215 us (194 to 217) | 120 | 0 | 3 |
| go-stdlib | 32 | 31,248 (31,248 to 31,249) | 103% | 29.7 (29.0 to 30.3) | 286 us (222 to 290) | 8 | 0 | 3 |
| gin | 32 | 31,248 (31,248 to 31,248) | 103% | 30.1 (29.8 to 30.5) | 255 us (243 to 349) | 8 | 0 | 3 |
| express | 32 | 31,245 (31,230 to 31,248) | 149% | 45.8 (45.5 to 46.4) | 30,136 us (23,864 to 36,752) | 286 | 0 | 3 |
| fastapi | 32 | 14,065 (14,015 to 14,382) | 198% | 142.2 (139.0 to 142.7) | 13,455,360 us (12,996,608 to 13,938,688) | 357 | 0 | 3 |

**connections-1m**, AMD EPYC 9V74 80-Core Processor, server on threads 0,1, load on 2,3

| Entry | Connections | Requests/s | CPU | us CPU/request | p99 | Memory MiB | Not 2xx | Rounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| blood-http-tuned | 31250 of 31250 | 7,812 (7,812 to 7,812) | 9% | 16.4 (16.4 to 16.4) | 64 us (63 to 64) | 123 | 0 | 3 |
| blood | 31250 of 31250 | 7,812 (7,812 to 7,812) | 10% | 16.8 (16.2 to 17.0) | 63 us (63 to 64) | 121 | 0 | 3 |
| blood-http | 31250 of 31250 | 7,812 (7,812 to 7,812) | 10% | 16.7 (16.6 to 16.7) | 63 us (62 to 64) | 123 | 0 | 3 |
| necronomicon | 31250 of 31250 | 7,812 (7,812 to 7,812) | 10% | 17.0 (16.9 to 17.2) | 63 us (62 to 64) | 124 | 0 | 3 |
| viltrum | 31250 of 31250 | 7,812 (7,812 to 7,812) | 11% | 19.7 (19.0 to 19.7) | 68 us (67 to 78) | 135 | 0 | 3 |
| exudate 0.2.0 | 31250 of 31250 | 7,812 (7,812 to 7,812) | 12% | 20.3 (19.6 to 20.6) | 66 us (65 to 66) | 138 | 0 | 3 |
| **exudate 0.3.0** | 31250 of 31250 | 7,812 (7,812 to 7,812) | 12% | 20.3 (20.0 to 20.9) | 68 us (64 to 74) | 138 | 0 | 3 |
| valk | 31250 of 31250 | 7,812 (7,812 to 7,812) | 11% | 19.4 (18.5 to 20.5) | 69 us (66 to 70) | 151 | 0 | 3 |
| bun | 31250 of 31250 | 7,812 (7,812 to 7,812) | 14% | 25.2 (24.9 to 25.4) | 81 us (77 to 83) | 141 | 0 | 3 |
| ntex | 31250 of 31250 | 7,812 (7,812 to 7,812) | 12% | 21.0 (20.6 to 21.4) | 69 us (68 to 69) | 300 | 0 | 3 |
| actix | 31250 of 31250 | 7,812 (7,812 to 7,812) | 13% | 21.6 (21.5 to 22.2) | 69 us (68 to 76) | 730 | 0 | 3 |
| fiber | 31250 of 31250 | 7,812 (7,812 to 7,812) | 28% | 45.6 (45.0 to 46.4) | 80 us (79 to 91) | 646 | 0 | 3 |

**json**, AMD EPYC 7763 64-Core Processor, server on threads 0,1, load on 2,3

| Entry | Connections | Requests/s | CPU | us CPU/request | p99 | Memory MiB | Not 2xx | Rounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| blood-http | 128 | 23,640 (22,164 to 23,666) | 188% | - | 13,700 us (13,300 to 17,100) | 12 | 0 | 3 |
| blood-http-tuned | 128 | 23,301 (23,157 to 23,397) | 191% | - | 13,500 us (13,300 to 13,800) | 12 | 0 | 3 |
| blood | 128 | 22,098 (21,948 to 22,155) | 195% | - | 11,600 us (10,700 to 11,900) | 5 | 0 | 3 |
| **exudate 0.3.0** | 128 | 21,790 (21,598 to 21,848) | 187% | - | 13,100 us (12,800 to 13,500) | 11 | 0 | 3 |
| valk | 128 | 19,644 (19,539 to 19,747) | 191% | - | 29,200 us (28,000 to 29,400) | 40 | 0 | 3 |
| necronomicon | 128 | 14,997 (14,968 to 15,007) | 190% | - | 199,500 us (162,500 to 231,500) | 7 | 0 | 3 |
| viltrum | 128 | 12,713 (12,663 to 12,729) | 192% | - | 34,800 us (34,100 to 36,100) | 15 | 0 | 3 |
| ntex | 128 | 9,629 (9,579 to 9,699) | 188% | - | 35,200 us (33,900 to 36,100) | 41 | 0 | 3 |
| exudate 0.2.0 | 128 | 8,170 (8,163 to 8,238) | 187% | - | 33,500 us (30,500 to 35,000) | 12 | 0 | 3 |
| express | 128 | 2,439 (2,379 to 2,463) | 192% | - | 857,900 us (849,300 to 888,300) | 358 | 0 | 3 |
| gin | 128 | 1,806 (1,795 to 1,807) | 187% | - | 306,100 us (300,400 to 313,400) | 20 | 0 | 3 |

**json-comp**, AMD EPYC 9V74 80-Core Processor, server on threads 0,1, load on 2,3

| Entry | Connections | Requests/s | CPU | us CPU/request | p99 | Memory MiB | Not 2xx | Rounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| valk | 128 | 67,417 (66,738 to 67,628) | 193% | - | 6,160 us (6,040 to 6,960) | 15 | 0 | 3 |
| valk | 512 | 62,936 (62,908 to 63,641) | 191% | - | 31,200 us (23,400 to 31,400) | 23 | 0 | 3 |
| necronomicon | 128 | 68,668 (68,099 to 68,771) | 199% | - | 62,700 us (50,500 to 66,600) | 6 | 0 | 3 |
| necronomicon | 512 | 69,409 (69,275 to 70,435) | 197% | - | 209,000 us (176,700 to 220,000) | 6 | 0 | 3 |
| viltrum | 128 | 54,830 (54,312 to 54,977) | 191% | - | 6,380 us (6,360 to 7,620) | 4 | 0 | 3 |
| viltrum | 512 | 55,148 (55,028 to 55,236) | 187% | - | 22,900 us (22,700 to 23,700) | 8 | 0 | 3 |
| blood | 128 | 57,801 (57,474 to 57,807) | 196% | - | 4,460 us (4,320 to 4,470) | 3 | 0 | 3 |
| blood | 512 | 57,320 (57,124 to 57,581) | 195% | - | 20,100 us (18,900 to 23,100) | 6 | 0 | 3 |
| **exudate 0.3.0** | 128 | 48,717 (48,473 to 49,304) | 193% | - | 5,960 us (5,000 to 6,000) | 4 | 0 | 3 |
| **exudate 0.3.0** | 512 | 49,130 (48,846 to 49,148) | 190% | - | 16,000 us (15,900 to 18,100) | 8 | 0 | 3 |
| bun | 128 | 40,528 (39,919 to 40,816) | 194% | - | 6,820 us (6,790 to 7,250) | 35 | 0 | 3 |
| bun | 512 | 40,202 (39,035 to 40,463) | 189% | - | 26,300 us (23,900 to 26,400) | 37 | 0 | 3 |
| ntex | 128 | 51,568 (50,837 to 51,858) | 193% | - | 4,930 us (4,720 to 5,680) | 23 | 0 | 3 |
| ntex | 512 | 51,837 (50,911 to 52,339) | 190% | - | 18,200 us (17,500 to 18,900) | 39 | 0 | 3 |
| exudate 0.2.0 | 128 | 25,294 (25,195 to 25,533) | 192% | - | 11,700 us (9,440 to 11,700) | 5 | 0 | 3 |
| exudate 0.2.0 | 512 | 25,380 (25,271 to 25,431) | 190% | - | 30,000 us (27,200 to 30,500) | 9 | 0 | 3 |
| hono-bun | 128 | 22,921 (22,485 to 22,988) | 194% | - | 12,000 us (10,500 to 12,300) | 38 | 0 | 3 |
| hono-bun | 512 | 22,840 (22,597 to 22,925) | 190% | - | 41,400 us (38,400 to 41,700) | 41 | 0 | 3 |
| actix | 128 | 26,276 (26,196 to 26,360) | 194% | - | 6,680 us (6,130 to 9,110) | 29 | 0 | 3 |
| actix | 512 | 26,020 (25,898 to 26,194) | 193% | - | 27,800 us (27,000 to 28,600) | 56 | 0 | 3 |
| fiber | 128 | 14,620 (14,493 to 14,669) | 194% | - | 26,100 us (25,300 to 28,800) | 22 | 0 | 3 |
| fiber | 512 | 14,507 (14,391 to 14,539) | 192% | - | 65,400 us (62,100 to 71,900) | 47 | 0 | 3 |
| go-stdlib | 128 | 14,402 (14,273 to 14,434) | 191% | - | 25,500 us (25,500 to 25,900) | 15 | 0 | 3 |
| go-stdlib | 512 | 14,116 (13,806 to 14,273) | 192% | - | 64,900 us (64,800 to 69,700) | 32 | 0 | 3 |
| axum | 128 | 11,105 (10,637 to 11,803) | 191% | - | 22,200 us (20,100 to 22,800) | 8 | 0 | 3 |
| axum | 512 | 10,849 (10,112 to 12,840) | 190% | - | 108,100 us (95,500 to 109,400) | 22 | 0 | 3 |
| gin | 128 | 10,932 (10,912 to 10,998) | 190% | - | 27,800 us (27,400 to 27,900) | 18 | 0 | 3 |
| gin | 512 | 10,836 (10,759 to 10,949) | 193% | - | 80,600 us (76,300 to 86,400) | 36 | 0 | 3 |
| fastapi | 128 | 4,159 (4,112 to 4,204) | 192% | - | 181,400 us (178,000 to 186,500) | 365 | 0 | 3 |
| fastapi | 512 | 4,160 (4,118 to 4,179) | 189% | - | 2,440,000 us (1,970,000 to 2,500,000) | 365 | 0 | 3 |
| express | 128 | 3,538 (3,405 to 3,585) | 193% | - | 84,800 us (81,500 to 93,400) | 258 | 0 | 3 |
| express | 512 | 3,806 (3,732 to 3,848) | 189% | - | 2,300,000 us (2,180,000 to 2,360,000) | 321 | 0 | 3 |
| fastify | 128 | 3,300 (3,230 to 3,313) | 190% | - | 90,400 us (87,100 to 93,700) | 390 | 0 | 3 |
| fastify | 512 | 3,356 (3,328 to 3,389) | 190% | - | 2,520,000 us (2,460,000 to 2,640,000) | 407 | 0 | 3 |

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
| valk | 6611 | 6 | 6713 | 2 |
| necronomicon | 6514 | 8 | 6759 | 1 |
| viltrum | 6134 | 10 | 6665 | 3 |
| ntex | 5692 | 14 | 5914 | 12 |
| actix | 4750 | 27 | 4709 | 28 |
| bun | 4626 | 29 | 4782 | 26 |
| fiber | 3569 | 51 | 4373 | 37 |
| axum | 3606 | 51 | 2431 | 84 |
| hono-bun | 3178 | 57 | 2069 | 94 |
| gin | 1889 | 101 | 1211 | 118 |
| go-stdlib | 1838 | 103 | 1144 | 124 |
| fastify | 1344 | 112 | 1441 | 111 |
| express | 326 | 153 | 1132 | 126 |
| fastapi | -404 | 167 | 767 | 143 |

Error when left out: score median 604, largest 1175; places median 10, largest 37

- blood: 6345, place 9 of 167; median error 1 to 14, largest 1 to 21
- blood-http: 6036, place 12 of 167; median error 4 to 17, largest 1 to 25
- exudate: 4723, place 28 of 167; median error 19 to 41, largest 14 to 51

#### Estimate, one line per profile

| Left out | Predicted score | Predicted place | Published score | Published place |
| --- | --- | --- | --- | --- |
| valk | 6283 | 9 | 6713 | 2 |
| necronomicon | 6231 | 10 | 6759 | 1 |
| viltrum | 5910 | 14 | 6665 | 3 |
| ntex | 5555 | 15 | 5914 | 12 |
| actix | 4678 | 29 | 4709 | 28 |
| bun | 4502 | 33 | 4782 | 26 |
| fiber | 3610 | 51 | 4373 | 37 |
| axum | 3634 | 50 | 2431 | 84 |
| hono-bun | 3214 | 57 | 2069 | 94 |
| gin | 2010 | 97 | 1211 | 118 |
| go-stdlib | 1993 | 97 | 1144 | 124 |
| fastify | 1475 | 111 | 1441 | 111 |
| express | 693 | 145 | 1132 | 126 |
| fastapi | 519 | 151 | 767 | 143 |

Error when left out: score median 483, largest 1203; places median 10, largest 37

- blood: 6106, place 11 of 167; median error 6 to 15, largest 1 to 25
- blood-http: 5772, place 14 of 167; median error 9 to 20, largest 1 to 32
- exudate: 4696, place 29 of 167; median error 21 to 40, largest 14 to 51

### Not measured

- 8gbit, which these entries do not serve: exudate
- connections-1m, which these entries do not serve: axum, hono-bun, gin, go-stdlib, fastify, express, fastapi
- json-comp, which these entries do not serve: blood-http, blood-http-tuned
- json-tls, which these entries do not serve: exudate
- json, which these entries do not serve: actix, axum, bun, hono-bun, fiber, go-stdlib, fastify, fastapi
