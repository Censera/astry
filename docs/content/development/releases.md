+++
title = "Releases"
description = "How a release is made and checked."
weight = 4
+++

A release is a Git tag, such as `v0.1.1`, with one file: `astry-linux-x86_64`.

1. The version in the source changes, and the change is pushed.
2. A tag is pushed for that version.
3. GitHub Actions builds the compiler with the last release, and runs all checks.
4. The release file is built on Ubuntu 22.04, so that it also works on older systems.
5. When every check passes, GitHub Actions creates a draft with the file and its SHA-256 checksum.
6. A person adds the release note and publishes the draft.

The documentation is published together with a release, so it describes the last released version.

## Versions

Before `v1.0.0`, any version can change the language. The source of the compiler uses only features of the last release, so that the last release can build it.
