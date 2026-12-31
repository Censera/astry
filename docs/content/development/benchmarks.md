+++
title = "Benchmarks"
description = "Comparing speed and memory with other languages."
weight = 4
+++

`bench/` holds eleven programs, each written with the same steps in Astry, C, Rust, Zig, Odin, and C#. This command builds and compares them:

```sh
python3 bench/run.py <compiler>
```

It needs `clang`. It leaves out the languages whose compiler is not installed. All programs must give the same answers.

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

## Time

Time of the Astry program divided by the time of the other program, for the source after `v0.1.3`. Lower is better for Astry. Values up to 1.00, where Astry is as fast or faster, are green. Each program runs five times, and the fastest run counts.

| Program | C | Rust | Zig safe | Zig fast | Odin | C# |
| --- | --- | --- | --- | --- | --- | --- |
| `blend` | 1.01 | 1.01 | <span class="faster">0.32</span> | <span class="faster">0.33</span> | <span class="faster">0.92</span> | <span class="faster">0.29</span> |
| `calls` | 1.20 | 1.40 | <span class="faster">1.00</span> | 1.16 | 1.20 | 1.11 |
| `count` | 1.74 | 1.73 | <span class="faster">0.83</span> | 1.74 | 1.75 | 1.19 |
| `lambda` | 1.19 | 1.19 | <span class="faster">1.00</span> | <span class="faster">0.95</span> | <span class="faster">0.94</span> | <span class="faster">0.41</span> |
| `matrix` | 1.04 | 1.30 | <span class="faster">0.69</span> | <span class="faster">0.84</span> | 1.15 | <span class="faster">0.39</span> |
| `move` | <span class="faster">0.99</span> | <span class="faster">0.99</span> | 1.02 | 1.01 | 1.06 | <span class="faster">0.83</span> |
| `sieve` | <span class="faster">0.99</span> | 1.02 | <span class="faster">0.90</span> | <span class="faster">0.96</span> | <span class="faster">0.96</span> | <span class="faster">0.91</span> |
| `sort` | 1.22 | 1.11 | <span class="faster">0.95</span> | 1.07 | 1.09 | <span class="faster">0.80</span> |
| `text` | <span class="faster">0.62</span> | <span class="faster">0.62</span> | <span class="faster">0.23</span> | <span class="faster">0.36</span> | <span class="faster">0.19</span> | <span class="faster">0.45</span> |
| `tree` | 1.08 | <span class="faster">0.97</span> | <span class="faster">0.74</span> | 1.01 | <span class="faster">0.48</span> | <span class="faster">0.39</span> |
| `words` | <span class="faster">0.96</span> | <span class="faster">0.84</span> | <span class="faster">0.99</span> | 1.31 | <span class="faster">0.79</span> | <span class="faster">0.88</span> |
| Average | 1.06 | 1.07 | <span class="faster">0.72</span> | <span class="faster">0.88</span> | <span class="faster">0.85</span> | <span class="faster">0.62</span> |

The overflow check is the main cost in `count` and `calls`. With `wrap { }` around the calculation `n * 3 + 1`, `count` takes about as long as in C. See [Overflow](@/language/operators.md#overflow).

The time of C# includes the start of its runtime.

## Memory

The most memory that each program used, in MB.

| Program | Astry | C | Rust | Zig safe | Zig fast | Odin | C# |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `blend` | 2.5 | 2.1 | 2.3 | 0.5 | 0.5 | 2.1 | 28.3 |
| `calls` | 2.0 | 1.8 | 2.0 | 0.5 | 0.5 | 1.8 | 25.8 |
| `count` | 2.1 | 1.8 | 1.9 | 0.5 | 0.5 | 1.8 | 24.4 |
| `lambda` | 2.1 | 1.8 | 2.0 | 0.5 | 0.5 | 2.0 | 24.9 |
| `matrix` | 13.5 | 13.0 | 13.2 | 11.4 | 11.5 | 13.2 | 39.3 |
| `move` | 2.7 | 2.4 | 2.4 | 0.8 | 0.9 | 2.4 | 28.6 |
| `sieve` | 7.0 | 6.6 | 6.9 | 5.4 | 5.4 | 6.8 | 35.5 |
| `sort` | 17.4 | 17.1 | 17.5 | 16.0 | 15.9 | 17.2 | 40.0 |
| `text` | 2.2 | 1.9 | 2.1 | 0.9 | 0.7 | 2.1 | 27.4 |
| `tree` | 6.0 | 5.5 | 6.3 | 7.9 | 6.6 | 11.9 | 41.6 |
| `words` | 12.4 | 12.0 | 14.4 | 11.1 | 10.3 | 12.2 | 60.0 |

The Zig programs do not use the C library, which lowers their memory by about 1.5 MB. The runtime of C# takes about 25 MB in every program.

## Limits

The average is the geometric mean. Results depend on the processor and on the versions of the compilers. Small programs show the speed of single operations, not of large programs.
