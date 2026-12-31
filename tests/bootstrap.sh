#!/bin/sh
# usage: tests/bootstrap.sh <compiler> <folder for the results>
# Builds the compiler with itself and checks each condition of a successful bootstrap.
first=$(realpath "$1") || exit 1
mkdir -p "$2" || exit 1
out=$(realpath "$2")
cd "$(dirname "$0")/.." || exit 1

same() {
    if cmp -s "$2" "$3"; then
        echo "ok      $1"
    else
        echo "failed  $1"
        diff "$2" "$3" | head -n 10 | cut -c 1-300
        exit 1
    fi
}

rm -f "$out/one" "$out/two" "$out/three" "$out/again" "$out/debug" "$out/from-debug" "$out/elsewhere" "$out"/*.ll

build() {
    compiler=$1
    output=$2
    shift 2
    "$compiler" build src/main.ay --emit-llvm -o "$output" "$@" || exit 1
}

printf '%s\n' 'const TEXT = embed("probe.ay")' 'fn main() { print(TEXT) }' >"$out/probe.ay"
if "$first" check "$out/probe.ay" >/dev/null 2>&1; then
    build "$first" "$out/one" --release
else
    seed=$(mktemp -d "$out/seed.XXXXXX") || exit 1
    cp -r src std "$seed/" || exit 1
    LC_ALL=C awk -f tests/seed.awk src/std.ay >"$seed/src/std.ay" || exit 1
    "$first" build "$seed/src/main.ay" --emit-llvm --release -o "$out/one" || exit 1
fi
build "$out/one" "$out/two" --release
build "$out/two" "$out/three" --release &
build "$out/two" "$out/again" --release &
build "$out/two" "$out/debug" &
wait
same "compilers 2 and 3 are the same file" "$out/two" "$out/three"
same "compilers 2 and 3 write the same LLVM code" "$out/two.ll" "$out/three.ll"
same "a second build gives the same LLVM code" "$out/three.ll" "$out/again.ll"

rm -rf "$out/other" && mkdir "$out/other" && cp -r src std astry.toml "$out/other" || exit 1
build "$out/debug" "$out/from-debug" --release &
(cd "$out/other" && build "$out/two" "$out/elsewhere" --release) &
wait
same "a debug compiler writes the same LLVM code" "$out/three.ll" "$out/from-debug.ll"
same "another folder gives the same LLVM code" "$out/three.ll" "$out/elsewhere.ll"
sha256sum "$out/three" "$out/three.ll"
