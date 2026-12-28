+++
title = "Benchmarks"
description = "Comparing the speed with C and Rust."
weight = 4
+++

`bench/` holds seven programs, each written the same way in Astry, C, and Rust. This command builds and compares them:

```sh
python3 bench/run.py <compiler>
```

It needs `clang` and `rustc`. C is built with `-O3`, Rust with `opt-level=3`, and Astry with `--release`. Each program runs five times, and the fastest run counts.

## Results

Time of the Astry program divided by the time of the other program, for `v0.1.2`. Lower is faster.

| Program | Measures | To C | To Rust |
| --- | --- | --- | --- |
| `blend` | Calculating with two dynamic arrays | 1.01 | 1.01 |
| `calls` | Function calls | 0.86 | 1.00 |
| `matrix` | Multiplying matrices | 0.99 | 1.00 |
| `move` | Changing fields of structs in a dynamic array | 0.98 | 0.97 |
| `sieve` | Single items of a large dynamic array | 1.09 | 1.10 |
| `sort` | Comparing and swapping items | 1.21 | 1.08 |
| `text` | Creating short texts | 0.60 | 0.61 |
| Average | | 0.94 | 0.95 |

The average is the geometric mean. Results depend on the processor and on the versions of the compilers. Small programs show the speed of single operations, not of large programs.
