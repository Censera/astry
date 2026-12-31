+++
title = "Releases"
description = "How a release is made and checked."
weight = 5
+++

A release is a Git tag, such as `v0.1.4`, with one file: `astry-linux-x86_64`. The version is `VERSION` in `src/command/help.ay`.

A new tag that begins with `v` starts `.github/workflows/build.yml`:

| Job | Work |
| --- | --- |
| `build` | Builds the compiler with the last release, compares the [bootstrap](@/compiler/bootstrap.md) results, and runs the tests |
| `verify` | Runs the independent checks and the examples of the documentation |
| `memory` | Looks for memory mistakes in compiled programs and in the compiler |
| `release-file` | Builds the file on Ubuntu 22.04, so that it also works on older systems, and tests it |
| `draft-release` | Checks that the version of the file is the version of the tag, and creates a draft with the file and its SHA-256 checksum |

The first four jobs also run for each push to the main branch and for each pull request. The draft becomes public when its release note is complete.

## Documentation

`.github/workflows/docs.yml` publishes these pages together with a release. It tests their examples with the released compiler first, so the pages describe the last released version.

## Versions

Before `v1.0.0`, any version can change the language. The source of the compiler uses only features of the last release, so that the last release can build it. Version 0.1.4 is an exception: version 0.1.3 builds it with the [bootstrap script](@/development/building.md#building-with-version-0-1-3).
