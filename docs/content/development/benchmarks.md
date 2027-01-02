+++
title = "Benchmarks"
description = "Comparing speed and memory with other languages."
weight = 8

[extra]
charts = true
+++

Eleven programs, each written with the same steps in Astry, C, Rust, Zig, Odin, and C#. The values are for the source after `v0.1.4`.

## Results

The best language is 1.00×. A language at 1.50× needs 50% more time or memory. For a single program, point at a bar to see the measured value.

<div id="results-of"></div>

### Time

<div class="values" data-unit="ms">

| Program | Astry | C | Rust | Zig safe | Zig fast | Odin | C# |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `blend` | 280 | 278 | 282 | 894 | 889 | 317 | 1017 |
| `calls` | 942 | 829 | 703 | 992 | 854 | 838 | 921 |
| `count` | 933 | 696 | 701 | 1464 | 700 | 693 | 1029 |
| `lambda` | 34 | 389 | 390 | 462 | 487 | 488 | 1049 |
| `matrix` | 225 | 224 | 217 | 411 | 332 | 229 | 629 |
| `move` | 454 | 467 | 468 | 469 | 465 | 446 | 565 |
| `sieve` | 511 | 491 | 506 | 542 | 540 | 502 | 549 |
| `sort` | 450 | 390 | 434 | 502 | 442 | 437 | 594 |
| `text` | 96 | 269 | 276 | 723 | 478 | 872 | 403 |
| `tree` | 312 | 299 | 332 | 443 | 315 | 668 | 854 |
| `words` | 936 | 974 | 1064 | 1035 | 787 | 1251 | 1170 |

</div>

The overflow check is the main cost in `count` and `calls`. With `wrap { }` around `n * 3 + 1` in `count`, and around the sum in `calls`, both take about as long as in C. See [Overflow](@/language/operators.md#overflow).

In `lambda`, the compiler puts the bodies of the lambdas into the loop. See [Lambdas in loops](@/development/optimization.md#lambdas-in-loops).

### Memory

<div class="values" data-unit="MB">

| Program | Astry | C | Rust | Zig safe | Zig fast | Odin | C# |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `blend` | 2.45 | 1.96 | 2.28 | 0.50 | 0.50 | 2.30 | 28.11 |
| `calls` | 2.07 | 1.67 | 1.88 | 0.50 | 0.50 | 2.01 | 25.62 |
| `count` | 1.91 | 1.84 | 2.01 | 0.50 | 0.50 | 1.96 | 24.44 |
| `lambda` | 1.91 | 1.78 | 2.12 | 0.50 | 0.50 | 1.81 | 24.95 |
| `matrix` | 13.45 | 13.20 | 13.27 | 11.42 | 11.57 | 13.20 | 39.12 |
| `move` | 2.55 | 2.21 | 2.38 | 0.75 | 0.75 | 2.33 | 28.60 |
| `sieve` | 6.92 | 6.49 | 6.76 | 5.05 | 5.11 | 6.68 | 35.46 |
| `sort` | 17.43 | 17.07 | 17.26 | 15.52 | 15.61 | 17.08 | 40.15 |
| `text` | 2.21 | 1.97 | 2.00 | 0.70 | 0.52 | 2.02 | 27.35 |
| `tree` | 6.17 | 5.52 | 6.14 | 8.05 | 6.63 | 11.77 | 41.56 |
| `words` | 12.30 | 12.08 | 12.80 | 11.26 | 10.82 | 13.85 | 60.31 |

</div>

The Zig programs do not use the C library, which lowers their memory by more than 1 MB in most programs. The runtime of C# takes about 25 MB in every program.

## Programs

| Program | Measures |
| --- | --- |
| `blend` | Calculating with two dynamic arrays |
| `calls` | Function calls |
| `count` | Integer calculations in a loop |
| `lambda` | Calling lambdas for each item |
| `matrix` | Multiplying matrices |
| `move` | Changing fields of structs in a dynamic array |
| `sieve` | Single items of a large dynamic array |
| `sort` | Comparing and swapping items |
| `text` | Creating short texts |
| `tree` | Building and reading a tree |
| `words` | Splitting a text and counting its words |

## Builds

| Name | Options | Stops on integer overflow | Checks positions in arrays |
| --- | --- | --- | --- |
| Astry | `--release` | Yes | Yes |
| C | `-O3` | No | No |
| Rust | `opt-level=3` | No | Yes |
| Zig safe | `ReleaseSafe` | Yes | Yes |
| Zig fast | `ReleaseFast` | No | No |
| Odin | `-o:speed` | No | Yes |
| C# | `Release` | No | Yes |

All programs except C# are built for any 64-bit x86 processor. The runtime of C# compiles the program while it runs, for the processor in use.

## Method

This command builds and compares the programs:

```sh
python3 bench/run.py <compiler>
```

It needs `clang`. It leaves out the languages whose compiler is not installed. All programs must give the same answers.

Each program runs 15 times, and the fastest run counts, because other programs on the computer can slow down a run. The time of C# includes the start of its runtime. Memory is the most that a program uses at once. The average is the geometric mean of all programs, compared with the best average.

Results depend on the processor and on the versions of the compilers. Small programs show the speed of single operations, not of large programs.
