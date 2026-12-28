+++
title = "Development"
description = "Building, testing, and releasing the compiler."
sort_by = "weight"
weight = 3
+++

The compiler, its tests, and this documentation are in one [repository](https://github.com/Censera/astry).

| Folder | Content |
| --- | --- |
| `src/syntax` | Reads source files and builds the syntax tree |
| `src/check` | Checks types, ownership, and pointers |
| `src/output` | Writes the LLVM code |
| `src/command` `src/project` | Commands, messages, and `astry.toml` |
| `runtime` | The C code that is part of every program |
| `tests` `bench` | Tests and benchmarks |
| `editors/zed` | The extension for the Zed editor |
| `docs` | These pages |
