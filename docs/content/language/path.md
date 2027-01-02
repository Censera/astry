+++
title = "Paths"
description = "Join, inspect and normalize paths with std/path."
weight = 23
+++

Use `std/path` to work with paths as text. The functions use `/` as the separator and treat backslashes as ordinary characters. They never access the filesystem, so the paths do not need to exist. Use [std/fs](@/language/fs.md) to work with actual files and directories.

```astry
use std/path { extension, join, name, parent, stem }

fn main() {
    let file = join("build/", "reports/results.tar.gz")
    println(parent(file))
    println(name(file))
    println(stem(file))
    println(extension(file))
}
```

```terminal
$ astry run main.ay
build/reports
results.tar.gz
results.tar
gz
```

All arguments are `str`. Each function returns a `str` except `is_absolute`, which returns a `bool`.

| Call | Result |
| --- | --- |
| `join(base, child)` | Joins the two paths with one slash at the boundary. An absolute child replaces the base. An empty argument leaves the other unchanged. |
| `parent(path)` | The path before the final component. Returns `"."` for a single relative name or empty input, and `"/"` for the root. |
| `name(path)` | The final component, or `""` for the root or empty input. |
| `stem(path)` | The name without its final extension and separating dot. |
| `extension(path)` | The part after the last dot in the name, or `""` if absent. |
| `normalize(path)` | Removes redundant separators, `.` components and matching pairs such as `a/..`. |
| `is_absolute(path)` | Whether the path begins with `/`. |

Trailing slashes are ignored when inspecting a name or its parent. Leading dots in a name do not start an extension. For example, `.env` has no extension, `.env.local` has the extension `local`, and `file.` has the stem `file` and an empty extension.

## Normalizing paths

Only `normalize` resolves `.` and `..`. It keeps unresolved parent components in relative paths and stops at the root in absolute paths. An empty relative result becomes `"."`.

```astry
use std/path { join, normalize }

fn main() {
    let file = join("src", "../tests/path.ay")
    println(file)
    println(normalize(file))
    println(normalize("../../src//./main.ay"))
    println(normalize("/../tmp/"))
}
```

```terminal
$ astry run main.ay
src/../tests/path.ay
tests/path.ay
../../src/main.ay
/tmp
```

Normalization does not follow symbolic links. If `a` is a symbolic link, removing `a/..` can change which file a path reaches.
