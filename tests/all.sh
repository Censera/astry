#!/bin/sh
# usage: tests/all.sh <compiler>
compiler=$(realpath "$1") || exit 1
cd "$(dirname "$0")/.." || exit 1
mkdir -p target
answers=$(mktemp -d) || exit 1
trap 'rm -rf "$answers"' EXIT

try() {
    name=$1
    shift
    if "$@" >"$answers/out-$name" 2>&1; then
        echo "ok      $name"
    else
        touch "$answers/failed"
        echo "failed  $name"
        cat "$answers/out-$name"
    fi
}

both() {
    name=$1
    shift
    try "$name" "$compiler" test "$@"
    try "$name-release" "$compiler" test "$@" --release
}

both compiler &
both programs src/tests.ay --jobs 4 &
try runtime tests/runtime.sh "$compiler" &
try command python3 -I tests/test_command.py "$compiler" &
for file in $(grep -l '^!\[test\]' tests/*.ay); do
    both "$(basename "$file" .ay)" "$file"
done
wait
test ! -e "$answers/failed"
