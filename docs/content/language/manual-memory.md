+++
title = "Manual memory"
description = "unsafe, raw pointers, and drop."
weight = 13
+++

Most programs do not need this page. Dynamic arrays and text manage their memory automatically. Manual memory is for data structures that they cannot express, and for memory that comes from C.

## unsafe

Memory is managed by hand only inside `unsafe { }`. The programmer is responsible for the correct use. The compiler still checks types, and a debug program finds the mistakes listed in [Debug checks](#debug-checks).

```astry
fn main() {
    unsafe {
        let p = alloc i32<4>
        p.<0..4> = 0
        p.<2> = 7
        println("{} {}", p.<0>, p.<2>)
        free p
    }
}
```

```terminal
$ astry run main.ay
0 7
```

| Form | Description |
| --- | --- |
| `alloc T<n>` | Memory for `n` items. All places are empty |
| `resize p<n>` | Changes the room to `n` items. The memory can move |
| `free p` | Gives the memory back |
| `let p.<i> = x` | Puts a value into an empty place |
| `p.<i> = x` | Replaces a value and frees the old one |
| `own p.<i>` | Takes the value out. The place is empty afterwards |
| `p.<a..b> = x` | Sets the places from `a` up to, not including, `b`. Only for types that own no memory |

`free` does not end the values in the memory. Values that own memory must be taken out first.

## Raw pointers

`alloc` gives a `raw ^T`, a pointer that the compiler does not track. It can be stored in a struct and can be `None`, which points to nothing.

| Form | Description |
| --- | --- |
| `p == None` | Whether `p` points to nothing |
| `&p.<n>` | A pointer `n` items further, or `-n` items back when `n` is negative |
| `q.distance(p)` | The number of items from `p` to `q` |
| `p as raw ^u8` | The same memory as another type |
| `(&x) as raw ^i32` | A raw pointer to a variable |
| `p as ^i32` | A tracked pointer, only inside `unsafe` |
| `T::size` `T::align` | The size and the alignment of a type in bytes |

With `p as ^T`, the programmer states that nothing else uses that place while the new pointer is in use. When this is false, a release program can give wrong results.

## drop

A type can define what happens at the end of its value. The compiler calls `drop`, and the program cannot call it.

```astry
struct Pool { memory raw ^i32, size usize }

apply Pool {
    fn new(size usize) Pool {
        Pool { memory = unsafe { alloc i32<size> }, size = size }
    }

    fn drop(self ^Pool) {
        unsafe { free self^.memory }
        println("freed")
    }
}

fn main() {
    let pool = Pool::new(100)
    println("{} items", pool.size)
}
```

```terminal
$ astry run main.ay
100 items
freed
```

- A type with `drop` has one owner, like a dynamic array.
- `copy()` works only when the type defines its own `copy`.
- `drop` does not run when the program stops with an error, nor for values outside functions.

A type can use `unsafe` inside and be safe to use from outside.

## Debug checks

A debug program stops with the place in the source in these cases:

- Memory is used, resized, or freed after `free`.
- A place is outside the memory, or the pointer is `None`.
- `&p.<n>` would point outside the memory. One place after the last item is allowed.
- An empty place is read, replaced, or taken out.
- `let` fills a place whose value owns memory and was not taken out.
- `free` runs while a value in the memory still owns other memory.
- `free` or `resize` gets a pointer that is not the start of the memory.
- `distance` measures between different memory.
- Memory was never freed when the program ends.
- Two tracked pointers in one call share a place, and one of them can change it.

```astry
fn main() {
    unsafe {
        let p = alloc i32<2>
        p.<0..2> = 1
        free p
        println("{}", p.<0>)
    }
}
```

```terminal
$ astry run main.ay
error: this memory was already freed at main.ay:5:9
  main.ay:6:23
```

These mistakes are not found, also not in a debug program:

- A tracked pointer from `p as ^T` is used after `free` or `resize`.
- A raw pointer to a variable, or to an item of a dynamic array, is used after that value ended or moved.
- Memory from C is used in a wrong way.

A release program has none of these checks, unless `astry.toml` turns them on, see [Projects](@/compiler/projects.md#settings).
