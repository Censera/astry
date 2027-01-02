+++
title = "Memory checks"
description = "How debug programs find mistakes in memory that is managed by hand."
weight = 4
+++

In programs with memory checks, `std/debug` tracks memory that is managed by hand with `alloc`. Debug programs have these checks by default. Without them, `alloc` uses the ordinary allocator directly.

The compiler calls the tracker for each operation. The program reaches the memory only when the tracker allows it:

![The program asks the tracker for each operation. The tracker uses the allocation records and the bitmaps, and only allowed operations reach the virtual memory.](/images/memory.svg)

## What the tracker checks

The tracker checks pointer movement, reads, writes, fills, searches in C text, and pointer distances. It checks the available space before it multiplies an index or a number of items by their size. It also checks sizes, aligns blocks, keeps the data when a block is resized, and refuses operations that would lose an owned value.

On failure, `std/debug` builds the message and an optional related place in a buffer of a fixed size on the stack. It requests no memory for this, so the message cannot call the tracker again while the lock is held. `std/runtime::stop` then writes the message.

## Allocation records

Each record holds the address, the size, and the place of an `alloc`, and whether the memory was released. The tracker stores the records in the order of their addresses, remembers the last one it found, and removes old records. After a resize, it looks up the block again, because a growing list of records can move. The most recent 16,384 released and moved blocks are kept for messages.

## Bitmaps

One bitmap has a bit for each byte that has a value, and the other one for each byte that owns a value. The bitmap for ownership is created with the first write of an owned value. A resize copies only the bits of the bytes that remain, so the new bytes of a larger block have no value yet.

## Virtual memory

This part is specific to Linux on x86-64.

The tracked memory is in one region of addresses. The records and bitmaps are outside it, in memory from the ordinary allocator. Pointers outside the region also belong to the ordinary allocator.

Three private functions in `std/mem` manage the region. Only the embedded tracker can call them from another module.

| Function | System call | Action |
| --- | --- | --- |
| `reserve` | `mmap` | Reserves addresses that cannot be accessed yet. It requests 16 TiB and halves the request until it succeeds, down to 1 GiB |
| `enable` | `mprotect` | Makes memory readable and writable, in steps of 1 MiB |
| `pages` | `madvise` | Returns unused memory to the system, only in complete ranges of 16 KiB |

Allocations start at one quarter of the region. The system calls take addresses as integers, so the tracker can use them without pointer checks while it holds its lock.

## Lock

This part is specific to Linux on x86-64 with glibc.

Each operation takes the lock of the tracker before it reads shared records. `std/debug` stores the lock in five `u64` words that are 0 at the start. This matches the size of 40 bytes, the alignment of 8 bytes, and the initial state of `PTHREAD_MUTEX_INITIALIZER` in glibc. Only locking and unlocking call pthreads.

## Checks inside the tracker

The compiler leaves out the calls of the tracker inside the embedded `std/debug`. Checks of the stack, of arithmetic, and of ordinary arrays remain. Two calls of the allocator inside `std/mem` are also excluded, so that the tracker can request and release its own memory.

This applies only to the code of that module. Functions that the tracker calls while it holds the lock keep their checks, so they must not call the tracker. A local file named `debug.ay` gets all checks.
