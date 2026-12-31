#!/bin/sh
# usage: tests/runtime.sh [compiler]
cd "$(dirname "$0")/.." || exit 1
folder=$(mktemp -d) || exit 1
trap 'rm -rf "$folder"' EXIT
set -e
compiler=$(realpath "${1:-target/release/astry}")
cp tests/runtime.ay "$folder/main.ay"
clang -O1 -pthread -c tests/runtime.c -o "$folder/runtime.o"
cd "$folder"
ar rcs lib.a runtime.o
cat > astry.toml <<'EOF_PROJECT'
name = "checks"
main = "main.ay"
[libraries]
lib = "lib.a"
EOF_PROJECT
"$compiler" run
