+++
title = "Development"
description = "How the compiler works, and how it is built, tested, and released."
sort_by = "weight"
weight = 3
+++

The compiler, its tests, and this documentation are in one [repository](https://github.com/Censera/astry).

| Folder | Content |
| --- | --- |
| `src/main.ay` | The entry point, which only starts the command |
| `src/syntax` | Reads source files and builds the syntax tree |
| `src/check` | Checks types, ownership, and pointers |
| `src/output` | Writes the LLVM code |
| `src/command` `src/project` | Commands and `astry.toml` |
| `src/common` | Error messages, and helpers for text and numbers |
| `std` | The standard library and runtime written in Astry |
| `tests` `bench` | Tests and benchmarks |
| `examples` | Example programs |
| `editors/zed` | The extension for the Zed editor |
| `editors/neovim` `editors/helix` | Files for the Neovim and Helix editors |
| `docs` | These pages |
| `.github/workflows` | The checks on GitHub, the release, and publishing these pages |
