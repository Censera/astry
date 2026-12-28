#!/bin/sh
# usage: tests/runtime.sh
cd "$(dirname "$0")/.." || exit 1
folder=$(mktemp -d) || exit 1
trap 'rm -rf "$folder"' EXIT
clang -w -O1 -pthread tests/runtime.c -o "$folder/runtime" -lm && "$folder/runtime"
