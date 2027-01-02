+++
title = "Assembly"
description = "Processor instructions in Astry, with asm { } and asm fn."
weight = 16
+++

`asm { }` contains instructions of the processor. It works only inside `unsafe`, because Astry does not understand instructions and cannot check what they do. The instructions are for x86-64, in the style of Intel with the target first.

```astry
fn swapped(n u32) u32 {
    unsafe {
        asm {
            mov {result}, {n}
            bswap {result}
        }
    }
}

fn main() { println("{}", swapped(1)) }
```

```terminal
$ astry run main.ay
16777216
```

- `{n}` is a variable, a parameter, or a constant. The compiler puts it into a register and writes the name of the register there.
- `{result}` is the value of the block. Its type comes from the place that uses it, as in `let x u64 = unsafe { asm { .. } }`.
- Each line contains one instruction, or several with `;` between them. Comments are written as in Astry.
- A label is a number from 2, such as `2:`. `2b` jumps back to it, and `2f` jumps forward.

## Changing variables

`out` names the variables that the assembly changes:

```astry
fn main() {
    let n u32 = 5
    unsafe { asm out { n } { add {n}, 1 } }
    println("{n}")
}
```

```terminal
$ astry run main.ay
6
```

For the rest of Astry, this is a change like any other: the variable must not be a `const`, it needs a value before, and no pointer to it can be in use.

## Certain registers

Some instructions always use the same registers. Three lists stand before the assembly, in this order. A name in `"` is a register:

| List | Meaning |
| --- | --- |
| `in { "eax" = leaf }` | `leaf` is in `eax` at the start |
| `out { a = "eax" }` | `a` gets the value of `eax` at the end |
| `out { "rax" }` | `rax` is the result of the block |
| `changes { "rdx" }` | The assembly overwrites `rdx` |

```astry
fn main() {
    let a u32 = 0
    let b u32 = 0
    let c u32 = 0
    let d u32 = 0
    unsafe {
        asm in { "eax" = 0, "ecx" = 0 } out { a = "eax", b = "ebx", c = "ecx", d = "edx" } {
            cpuid
        }
    }
    println("{}", b != 0)
}
```

```terminal
$ astry run main.ay
true
```

- A register has the size of its value: `"al"` for 8 bits, `"ax"` for 16, `"eax"` for 32, and `"rax"` for 64. `f32` and `f64` stand in `"xmm0"` to `"xmm15"`.
- `rsp` and `rbp` cannot be named, because they belong to the stack.

## Functions

An `asm fn` has assembly as its body. Its name begins with `_`, so each call shows that assembly runs there, and it is called only inside `unsafe`:

```astry
asm fn _ticks() u64 out { "rax" } changes { "rdx" } {
    rdtsc
    shl rdx, 32
    or rax, rdx
}

fn main() {
    let first = unsafe { _ticks() }
    println("{}", unsafe { _ticks() } > first)
}
```

```terminal
$ astry run main.ay
true
```

When the result is a struct, `out` names its fields, as in `out { a = "eax", b = "ebx" }`.

## What is checked

| Check | When |
| --- | --- |
| Registers exist, and each value has the size of its register | While compiling |
| Registers that are written in the assembly stand in one of the lists | While compiling |
| The registers that common instructions overwrite stand in a list, such as `rdx` for `rdtsc` | While compiling |
| Parameters are used, and the result is set | While compiling |
| The instructions exist | While building, not in `astry check` |
| A `bool` is 0 or 1, and a `char` is a valid character | After the block, in debug and in release |

Astry does not see these mistakes:

- a wrong but valid value
- reading or writing memory that does not belong to the program
- a changed register that is only in `in`, and not in `changes`
- registers that a less common instruction overwrites

The compiler assumes that the assembly can read and change all memory that a pointer can reach.

`astry check` names a program that contains such places [muddy](@/compiler/messages.md#advice).
