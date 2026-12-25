#!/bin/sh
# Adds every published package of a commit to an empty project and checks it.
# consume.sh REPO SHA EMPTY_DIR
set -eu
repo=$1 sha=$2 dir=$3
blood=${BLOOD:-blood}
case $blood in [0-9]*) blood=blood ;; esac
here=$(cd "$(dirname "$0")/.." && pwd)
for p in $(cd "$here" && ls -d */ | tr -d /); do
  [ -f "$here/$p/package.blood" ] || continue
  case $p in bench|examples) continue ;; esac
  name=$(sed -n 's/^ *name: "\(exudate[^"]*\)".*/\1/p' "$here/$p/package.blood" | head -1)
  mkdir -p "$dir/$p" && cd "$dir/$p"
  printf 'Package {\n    name: "app"\n    version: "0.1.0"\n    toolchain: "0.0.23"\n}\n' > package.blood
  printf 'fn main() {}\n' > main.blood
  [ -f "$here/tools/$p.package.blood" ] && sed "s/@SHA@/$sha/" "$here/tools/$p.package.blood" > package.blood
  [ -f "$here/tools/$p.package.blood" ] || "$blood" pkg add "$repo" --rev="$sha" --path "$p" --name "$name"
  "$blood" pkg lock
  grep -q "$sha" package.blood
  "$blood" check
  echo "ok $name"
done
