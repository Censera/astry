#!/bin/sh
# usage: tests/origin.sh <compiler of the astry0 repository> <folder for the results>
# Starts at the compiler written in Rust, builds every later version with the one before it,
# and compares the result with what the released compilers lead to.
compiler=$(realpath "$1") || exit 1
mkdir -p "$2" || exit 1
out=$(realpath "$2")
cd "$(dirname "$0")/.." || exit 1
root=$PWD

step() {
    folder=$out/$1
    rm -rf "$folder" && mkdir "$folder" || exit 1
    git archive "$2" src runtime | tar x -C "$folder" || exit 1
    if test -n "$3"; then
        patch -s -p1 -d "$folder" <"$root/tests/origin/$3" || exit 1
    fi
    if ! (cd "$folder" && "$compiler" build src/main.ay -o "$folder/astry" >log 2>&1); then
        cat "$folder/log"
        echo "failed  $1"
        exit 1
    fi
    compiler=$folder/astry
    echo "ok      $1"
}

step astry0 15f8bef
step ownership 15f8bef ownership.patch
for commit in 6f0a28c e68bcc2 0f311ac 66d3a52; do step "$commit" "$commit"; done
step none 20d0c1f none.patch
for commit in 20d0c1f 8d795b4 15887c4 04e8119 6663f8d d9183cb a5cbe72 bc8463b 8e1991e; do
    step "$commit" "$commit"
done

bridge=$out/48d1b5f
mkdir -p "$bridge" || exit 1
git archive 48d1b5f src std tests astry.toml | tar x -C "$bridge" || exit 1
"$bridge/tests/bootstrap.sh" "$compiler" "$out/embedded" || exit 1
"$root/tests/bootstrap.sh" "$out/embedded/three" "$out/result"
