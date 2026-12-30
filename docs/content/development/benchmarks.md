+++
title = "Benchmarks"
description = "Comparing the speed with C and Rust."
weight = 4
+++

`bench/` holds eleven programs, each written the same way in Astry, C, and Rust. This command builds and compares them:

```sh
python3 bench/run.py <compiler>
```

It needs `clang` and `rustc`. C is built with `-O3`, Rust with `opt-level=3`, and Astry with `--release`. Each program runs five times, and the fastest run counts.

## Results

Time of the Astry program divided by the time of the other program, for `v0.1.3`. Lower is faster. Values below 1, where Astry is faster, are green.

| Program | Measures | To C | To Rust |
| --- | --- | --- | --- |
| `blend` | Calculating with two dynamic arrays | <span class="faster">0.98</span> | 1.03 |
| `calls` | Function calls | 1.23 | 1.43 |
| `count` | Integer calculations in a loop | 2.13 | 2.06 |
| `lambda` | Calling lambdas for each item | 1.19 | 1.19 |
| `matrix` | Multiplying matrices | 1.01 | 1.00 |
| `move` | Changing fields of structs in a dynamic array | <span class="faster">0.96</span> | <span class="faster">0.95</span> |
| `sieve` | Single items of a large dynamic array | 1.12 | 1.13 |
| `sort` | Comparing and swapping items | 1.22 | 1.09 |
| `text` | Creating short texts | <span class="faster">0.59</span> | <span class="faster">0.55</span> |
| `tree` | Building and reading a tree | 1.14 | <span class="faster">0.98</span> |
| `words` | Splitting a text and counting its words | 1.25 | 1.00 |
| Average | | 1.12 | 1.08 |

Astry stops a release program when an integer result [does not fit](@/language/operators.md#overflow). The C and Rust programs are built without this check. It is the main cost in `count`, which mostly multiplies and adds. With `wrap { }` around its calculation, `count` takes about as long as in C.

The average is the geometric mean. Results depend on the processor and on the versions of the compilers. Small programs show the speed of single operations, not of large programs.
