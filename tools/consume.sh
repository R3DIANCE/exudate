#!/bin/sh
# Adds every published package of a commit to an empty project, checks it there, and builds the
# programs of its README. Those of the main README also run and are asked something.
# consume.sh REPO SHA EMPTY_DIR, where REPO is like https://github.com/you/fork.git
set -eu
repo=$1 sha=$2 dir=$3
blood=${BLOOD:-blood}
case $blood in [0-9]*) blood=blood ;; esac
here=$(cd "$(dirname "$0")/.." && pwd)

# Program number $2 in the README $1: the code blocks with a main function.
program() {
  awk -v want="$2" '
    /^```blood$/ { on = 1; text = ""; main = 0; next }
    /^```$/ && on { on = 0; if (main && ++n == want) printf "%s", text; next }
    on { text = text $0 "\n"; if ($0 ~ /^fn main\(/) main = 1 }' "$1"
}

# The package.blood of the main README, with this commit in place of the released tag.
pasted() { awk '/^```/ { on = 0 } /^Package \{/ { on = 1 } on' "$here/README.md" | sed 's/tag: "[^"]*"/rev: "@SHA@"/'; }

# ask WANTED CURL_ARGS..: runs ./app, and looks for WANTED in what it answers.
ask() {
  wanted=$1; shift
  ./app* & pid=$!
  got=
  for _ in 1 2 3 4 5 6 7 8 9 10; do
    sleep 0.3
    got=$(curl -s "$@" | tr -d '\0') || true
    [ -z "$got" ] || break
  done
  kill $pid
  wait $pid 2>/dev/null || true
  case $got in *"$wanted"*) echo "  answered" ;; *) echo "got: $got"; exit 1 ;; esac
}

for p in kit data exudate observe socket; do
  mkdir -p "$dir/$p" && cd "$dir/$p"
  # That of the main package is the one its README tells people to paste.
  if [ $p = exudate ]; then pasted > package.txt; else cat "$here/tools/$p.package.blood" > package.txt; fi
  sed "s|@SHA@|$sha|; s|https://github.com/R3DIANCE/exudate.git|$repo|" package.txt > package.blood
  grep -q "$sha" package.blood
  echo 'fn main() {}' > main.blood
  "$blood" pkg lock
  "$blood" check
  echo "ok $p"
  n=1
  while program "$here/$p/README.md" $n > main.blood && [ -s main.blood ]; do
    "$blood" check
    "$blood" build main -o app.exe
    echo "ok $p, program $n of its README"
    case $p$n in
      exudate1) ask "Hello, Ada!" http://127.0.0.1:8080/hello/Ada ;;
      exudate2 | exudate3) ask '"errors":[{"path":"text","message":"must not be blank"}]' -X POST http://127.0.0.1:8080/notes -H "X-Api-Key: key-of-ada" -H "Content-Type: application/json" -d '{"text":" "}' ;;
      exudate4) ask "sales has 5 rows" http://127.0.0.1:8080/reports/sales ;;
      observe1) ask 'shop_http_requests_total{method="GET",route="/orders/{id}",status="200"} 1' http://127.0.0.1:8080/orders/7 http://127.0.0.1:8080/metrics -H "Authorization: Bearer for-prometheus" ;;
      # What a browser sends to open a WebSocket, and the answer to it.
      socket1) ask 's3pPLMBiTxaQ9kYGzzhZRbK+xOo=' -i --max-time 2 "http://127.0.0.1:8080/ws?name=ada" -H "Connection: Upgrade" -H "Upgrade: websocket" -H "Sec-WebSocket-Version: 13" -H "Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==" ;;
      kit1 | data1) ./app.exe ;;
    esac
    n=$((n + 1))
  done
  [ $n -gt 1 ]
done
