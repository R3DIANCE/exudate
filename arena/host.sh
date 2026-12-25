# Host profile for HttpArena's own scripts (HOST_PROFILE=exudate): a machine with one core for the
# server and one for the load generator, both with their SMT sibling, instead of 32 and 32.
# Connections, and the fixed rates, are 1/32 of the official ones, so that each thread has as many.
LOADGEN_DOCKER=true
SKIP_H3_LOADGEN=true
SERVER_CPUS="${ARENA_SERVER_CPUS:-0-1}"
GCANNON_CPUS="${ARENA_LOAD_CPUS:-2-3}"
export GCANNON_CPUS
THREADS=2
ASYNC_THREADS=2
H2THREADS=2
H3THREADS=2
ZRK_RATE_LATENCY_1M=31250
ZRK_RATE_LATENCY_10K=312
ZRK_RATE_8GBIT=1562
GCANNON_RATE_CONNECTIONS_1M=7812
CONN_RAMP_STEP=10000
CONN1M_MEM_LIMIT=6g
PROFILES[baseline]="1|0|$SERVER_CPUS|128|"
PROFILES[limited-conn]="1|10|$SERVER_CPUS|128|"
PROFILES[async]="1|0|$SERVER_CPUS|1000|async"
PROFILES[latency-1m]="1|0|$SERVER_CPUS|32|latency-1m"
PROFILES[latency-10k]="1|0|$SERVER_CPUS|32|latency-10k"
PROFILES[connections-1m]="1|0|$SERVER_CPUS|31250|connections-1m"
PROFILES[json]="1|25|$SERVER_CPUS|128|json"
PROFILES[json-comp]="1|0|$SERVER_CPUS|128,512|json-compressed"
PROFILES[json-tls]="1|0|$SERVER_CPUS|128|json-tls"
PROFILES[8gbit]="1|0|$SERVER_CPUS|16|8gbit"
PROFILE_ORDER=(baseline limited-conn json json-comp json-tls 8gbit latency-1m latency-10k async connections-1m)
