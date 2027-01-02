+++
title = "Optimization"
description = "What the compiler does to make release programs faster."
weight = 2
+++

These techniques apply to release programs, in addition to the optimization by LLVM. They do not change the result of a program, or where it stops.

| Group | Techniques |
| --- | --- |
| Arithmetic | [Code without a branch](#code-without-a-branch), [Results that always fit](#results-that-always-fit) |
| Loops | [Checks before a loop](#checks-before-a-loop), [Checks after a loop](#checks-after-a-loop), [Sums](#sums), [Rounds in groups](#rounds-in-groups) |
| Functions | [Small functions in loops](#small-functions-in-loops), [Lambdas in loops](#lambdas-in-loops), [Functions that call themselves](#functions-that-call-themselves) |
| Memory | [Facts about arrays](#facts-about-arrays) |

## When checks run

Without a check in each round, LLVM can often process several items at a time. Each dot is a check or a proof:

![When each check runs: an ordinary check in every round, a check before a loop once before the first round, a check after a loop once after the last round, and a result that always fits only while compiling.](/images/checks.svg)

When the check before a loop cannot confirm all rounds, the program runs a version of the loop with ordinary checks. It then stops at the same place, with the same message.

## Arithmetic

### Code without a branch

An `if` with two short integer calculations becomes code without a branch. The program calculates both sides, selects one, and stops only when the selected side does not fit.

A calculation with one variable and constants, such as `n * 3 + 1`, then needs a single check of `n`. `src/output/branchless.ay` decides when this applies, and `src/output/reach.ay` finds the limits of the variable.

### Results that always fit

Calculations with converted values often need no check. In `a as i64 * b as i64`, the result of two `i32` values always fits. `src/output/room.ay` finds these calculations.

The limits that an `if` sets also count:

- In `if x < most { x + 1 }`, the calculation cannot overflow.
- In `if x > n { x - n }`, it cannot overflow when `n` is not negative. The program confirms this once before the loop.

## Loops

### Checks before a loop

Before the first round of a `for` loop, the program calculates whether a sum could overflow or an index could be outside an array. When neither is possible, it runs a version of the loop without these checks. Otherwise it runs the version with all checks.

This applies to loops that contain only:

- calculations, assignments, and `if`
- calls of [small functions](#small-functions-in-loops)
- calls of larger functions that take and return only numbers, `bool`, `char`, or structs of these

A loop that contains another loop is excluded. Programs with `optimize = "size"` contain only the version with checks. `src/output/ahead.ay` contains this step.

### Checks after a loop

Some checks depend on the items themselves, such as the overflow check in `a^.<i> = a^.<i> + b.<i>`. When nothing else in the loop can stop the program, the loop only remembers whether a result did not fit. The program stops directly after the loop, at the same place and with the same message.

| Operation | Integer types | Setting `cpu` |
| --- | --- | --- |
| `+`, `-`, and `-` before a value | All | Any |
| `*` | 8 and 16 bits | `"x86-64-v3"`, `"x86-64-v4"`, or `"x86-64-dynamic"` |

With 2 to 8 such checks, the loop also remembers the round of the first one that failed. `src/output/late.ay` decides when this applies.

### Sums

For a sum such as `sum += x`, the loop adds without a check and remembers how large the items can be. This size and the number of rounds then prove that no step was outside the type. Without this proof, the loop runs again from its start with all checks.

This applies only to loops that write nothing except local variables. `src/output/late.ay` contains this step.

### Rounds in groups

In this loop, each round needs the result of the round before:

```astry
fn last(start i64) i64 {
    let n = start
    while n != 1 { n = if n % 2 == 0 { n / 2 } else { n * 3 + 1 } }
    n
}
```

The compiler calculates how far the variables can grow in 4 rounds. The program checks once whether they are small enough, and then runs 4 rounds without overflow checks. Otherwise it runs one round with all checks. `src/output/rounds.ay` finds the limits.

## Functions

### Small functions in loops

The version of a loop without checks contains the body of each small function in place of its call. This also confirms the checks inside that function.

A small function contains only calculations, assignments, `if`, and `return`. It can have:

- a `require`, which is also confirmed before the loop when its values are known there
- parameters and results that are structs of numbers, `bool`, `char`, and other such structs, which includes operators such as `+` on these structs

`src/output/inline.ay` puts the functions into the loop.

### Lambdas in loops

A loop that calls a lambda, such as `items^.<i> = step(items^.<i>)`, gets one version for each small lambda that `step` can hold. Before the first round, the program compares `step` with these lambdas once and runs the version that contains the body. The variables that the lambda uses become variables of that version. Any other lambda runs the version with the calls.

When more than 4 small lambdas are possible, a function that receives a lambda written directly in the call gets a copy for that lambda instead. `src/output/inline.ay` contains both.

### Functions that call themselves

A function that ends with a sum of calls to itself, such as `fibonacci(n - 1) + fibonacci(n - 2)`, runs its last call as a loop. This requires two proofs while compiling:

1. When the signed parameters start at 0 or more, they stay there, and every result is 0 or more. A parameter without this proof can have any value.
2. One integer parameter gets smaller with each round.

At the call, the program checks that the signed parameters with the first proof are 0 or more. Otherwise it runs the usual version.

The loop adds the parts in a larger integer type and checks once at its end that the sum fits in the result type. No part is negative, so this check stops for the same sums, at the same place and with the same message.

The function can contain only calculations, new variables, `if`, `return`, and calls to itself. `src/output/gathered.ay` contains the proofs.

## Memory

### Facts about arrays

The compiler passes two facts about dynamic arrays to LLVM:

- Writing an item never changes the address or the length of an array, so LLVM can keep both in registers.
- Two arrays never share their items, so writing to one array does not force the program to read the other one again.

The second fact applies only to parameters and new local arrays that the function does not move, replace, or lend to code that can change them. `src/output/owners.ay` finds these arrays.
