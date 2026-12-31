+++
title = "Benchmarks"
description = "Comparing speed and memory with other languages."
weight = 4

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
| `blend` | 132 | 138 | 133 | 518 | 506 | 163 | 533 |
| `calls` | 763 | 516 | 549 | 749 | 526 | 547 | 624 |
| `count` | 684 | 399 | 403 | 666 | 400 | 421 | 747 |
| `lambda` | 490 | 399 | 397 | 475 | 436 | 434 | 754 |
| `matrix` | 80 | 81 | 80 | 225 | 142 | 107 | 465 |
| `move` | 220 | 220 | 211 | 211 | 214 | 245 | 318 |
| `sieve` | 266 | 193 | 177 | 273 | 220 | 238 | 256 |
| `sort` | 363 | 320 | 339 | 372 | 332 | 357 | 455 |
| `text` | 53 | 177 | 178 | 308 | 204 | 484 | 233 |
| `tree` | 223 | 206 | 226 | 247 | 250 | 531 | 600 |
| `words` | 829 | 1033 | 1206 | 720 | 515 | 1138 | 1096 |

</div>

The overflow check is the main cost in `count` and `calls`. With `wrap { }` around the calculation `n * 3 + 1`, `count` takes about as long as in C. See [Overflow](@/language/operators.md#overflow).

### Memory

<div class="values" data-unit="MB">

| Program | Astry | C | Rust | Zig safe | Zig fast | Odin | C# |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `blend` | 2.47 | 1.95 | 2.45 | 0.85 | 0.66 | 2.69 | 26.57 |
| `calls` | 2.18 | 1.68 | 2.19 | 0.70 | 0.66 | 2.41 | 25.84 |
| `count` | 2.22 | 1.70 | 1.97 | 0.71 | 0.66 | 2.30 | 24.60 |
| `lambda` | 2.31 | 1.49 | 2.19 | 0.66 | 0.66 | 2.28 | 25.05 |
| `matrix` | 13.35 | 13.14 | 13.39 | 11.82 | 11.79 | 13.26 | 37.44 |
| `move` | 2.80 | 2.26 | 2.63 | 1.23 | 1.09 | 2.62 | 26.56 |
| `sieve` | 7.00 | 6.54 | 7.07 | 5.48 | 5.32 | 6.93 | 35.47 |
| `sort` | 17.37 | 16.87 | 17.40 | 15.93 | 15.77 | 17.38 | 40.18 |
| `text` | 2.33 | 1.77 | 2.29 | 0.86 | 0.66 | 2.40 | 30.07 |
| `tree` | 6.29 | 5.34 | 6.19 | 7.93 | 6.64 | 12.04 | 43.20 |
| `words` | 12.59 | 11.99 | 12.62 | 10.55 | 10.30 | 12.32 | 60.71 |

</div>

The Zig programs do not use the C library, which lowers their memory by about 1 MB. The runtime of C# takes about 25 MB in every program.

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

Each program runs five times, and the fastest run counts. The time of C# includes the start of its runtime. Memory is the most that a program uses at once. The average is the geometric mean of all programs, compared with the best average.

Results depend on the processor and on the versions of the compilers. Small programs show the speed of single operations, not of large programs.
