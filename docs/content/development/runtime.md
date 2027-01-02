+++
title = "Runtime"
description = "What a program does before and after its main function, and when it stops with an error."
weight = 3
+++

Every program includes `std/runtime.ay`, which reports errors and missing memory. The compiler generates the entry point `main` for programs and tests.

| Step | Action |
| --- | --- |
| Startup | Initializes the output and the stack protection, and passes the arguments to `std/env` when the program includes it |
| `astry_main` | Runs the `main` function of the program, or the chosen test |
| Flush | Writes the remaining output of `std/io` |
| Leak check | Reports memory from `alloc` that was not released. Only in programs with memory checks |
| Exit | Returns the exit code of the program |

With the setting `cpu`, the program also confirms before Startup that the processor is new enough.

## Errors

`std/runtime::stop` ends the program after an error. It flushes the output, writes the message to stderr, and exits with status 101.

The compiler leaves out stack and memory checks inside `std/runtime`. A failure can therefore be reported while the tracker is locked or little stack is left. The message is built in buffers of a fixed size, without requesting memory.

## Arguments

For `main(args str<>)`, the compiler includes `std/env` and calls `env::args()` before it enters `main`. This adds no names to the program.

At startup, `std/env` stores the number of arguments and a read-only pointer to them. The private function `word` returns a pointer to one argument, or null after the last one. Only requested arguments are copied and checked for UTF-8.

Test programs call `std/env::chosen` to read the number of the test from the first argument. A missing or too large number gives `u64::max`, which stands for an unknown test.

## Stack protection

This part is specific to Linux on x86-64 with glibc.

The compiler embeds `std/stack.ay` in every program. It calls `thread::bounds` to read the limits of the stack of the current thread and reserves up to 256 KiB for handling failures. The compiler generates the limit as a thread-local variable, and a signal stack of 64 KiB.

Startup installs the handler for stack overflow only when the stack has a limit and the process still has the default handler for segmentation faults. For a fault near the end of the stack, the handler writes the message and exits with status 101. Other faults restore the default handler.

The compiler leaves out stack and memory checks inside `std/stack` and `std/thread`, so that the setup and the handler cannot call the checks that they support. Checked callbacks from C initialize the limit of the current thread before they enter Astry code.
