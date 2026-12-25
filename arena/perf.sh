#!/bin/bash
# Where the processor time of an entry goes: samples and system calls while the baseline load runs.
#   perf.sh HTTPARENA_DIR SECONDS ENTRY..      after run.py has built the images
set -u
ha=$(realpath "$1") sec=$2; shift 2
sudo apt-get install -y -qq strace linux-tools-common "linux-tools-$(uname -r)" >/dev/null 2>&1
perf=$(ls /usr/lib/linux-tools*/*/perf 2>/dev/null | tail -1); echo "perf: ${perf:-none}"
raw="/r/get.raw,/r/post_cl.raw,/r/post_chunked.raw"
for e in "$@"; do
  img=$e args=
  case $e in exudate@*) c=${e#exudate@}; [ "$c" = "${c%:*}" ] || args=${c#*:}; c=${c%:*}; img=exudate-${c:0:10} ;; esac
  sudo docker rm -f perf-server >/dev/null 2>&1
  sudo docker run -d --name perf-server --network host --cpuset-cpus 0,1 --security-opt seccomp=unconfined --ulimit memlock=-1:-1 --ulimit nofile=1048576:1048576 \
    -v "$ha/data/dataset.json:/data/dataset.json:ro" -v "$ha/certs:/certs:ro" "httparena-$img" $args >/dev/null
  sleep 2
  pids=$(sudo docker top perf-server -eo pid | tail -n +2 | tr '\n' ',' | tr -d ' '); pids=${pids%,}
  echo; echo "=== $e (pids $pids)"
  load() { sudo docker run --rm --network host --cpuset-cpus 2,3 --security-opt seccomp=unconfined --ulimit memlock=-1:-1 --ulimit nofile=1048576:1048576 \
    -v "$ha/requests:/r:ro" gcannon:latest http://localhost:8080 --raw "$raw" -c 128 -t 2 -d "${sec}s" -p 1; }
  if [ -n "$perf" ]; then
    load > load.txt & sleep 1
    sudo "$perf" stat -e task-clock,context-switches,cycles,instructions -p "$pids" -- sleep $((sec - 2)) 2>&1 | grep -E "task-clock|context|cycles|instr"
    wait
    load > /dev/null & sleep 1
    sudo "$perf" record -q -F 1999 -g -o perf.data -p "$pids" -- sleep $((sec - 2)) >/dev/null 2>&1
    wait
    grep -iE "req/s|requests" load.txt | head -3
    echo "-- by object"; sudo "$perf" report -i perf.data --no-children -g none --sort dso --stdio 2>/dev/null | grep -v '^#' | grep . | head -5
    echo "-- its own functions"; sudo "$perf" report -i perf.data --no-children -g none --sort dso,symbol --stdio 2>/dev/null | grep -v '^#' | grep -vE 'kernel|^ *$' | head -45 | cut -c1-150
    echo "-- by function"; sudo "$perf" report -i perf.data --no-children -g none --sort dso,symbol --stdio 2>/dev/null | grep -v '^#' | grep . | head -25
  fi
  load > load.txt & sleep 1
  sudo timeout -s INT 3 strace -c -f $(echo "$pids" | tr ',' '\n' | sed 's/^/-p /') 2>&1 | head -20
  wait
  sudo docker rm -f perf-server >/dev/null 2>&1
done
