+++
title = "Benchmarks"
description = "Comparing the speed with C and Rust."
weight = 3
+++

`bench/` holds seven programs, each written the same way in Astry, C, and Rust. This command builds and compares them:

```sh
python3 bench/run.py <compiler>
```

It needs `clang` and `rustc`. C is built with `-O3`, Rust with `opt-level=3`, and Astry with `--release`. Each program runs five times, and the fastest run counts.

## Results

Time of the Astry program divided by the time of the other program, for `v0.1.1`. Lower is faster.

| Program | Measures | To C | To Rust |
| --- | --- | --- | --- |
| `blend` | Calculating with two vectors | 0.98 | 1.00 |
| `calls` | Function calls | 0.85 | 0.99 |
| `matrix` | Multiplying matrices | 0.93 | 0.93 |
| `move` | Changing fields of structs in a vector | 0.97 | 0.95 |
| `sieve` | Single items of a large vector | 1.13 | 1.18 |
| `sort` | Comparing and swapping items | 1.21 | 1.10 |
| `text` | Creating short texts | 0.64 | 0.63 |
| Average | | 0.94 | 0.95 |

The average is the geometric mean. Results depend on the processor and on the versions of the compilers. Small programs show the speed of single operations, not of large programs.
