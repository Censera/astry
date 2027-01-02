+++
title = "Arrays"
description = "Arrays with a fixed length and arrays that grow."
weight = 8
aliases = ["language/arrays-and-vectors"]
+++

## Fixed arrays

A fixed array has a fixed length, which is part of its type.

```astry
let a i32[3] = [1, 2, 3]
let b = [1, 2, 3]
let zeros i32[8, 0]
b[0] = 9
let first = b[0]
```

- `i32[8, 0]` in a declaration creates 8 items that are all 0.
- `i32[3]` without a value has no items yet. The compiler makes sure that each one has a value before it is read.
- An index outside the array stops the program. A constant index outside is an error.

## Dynamic arrays

A dynamic array is an array on the heap that can grow. Its brackets are `<` and `>`.

```astry
fn main() {
    let numbers i32<> = <1, 2, 3>
    numbers.push(4)
    numbers.<0> = 10
    let last = numbers.pop()
    println("{} {last} {}", numbers.<0>, numbers.len())
}
```

```terminal
$ astry run main.ay
10 4 3
```

| Form | Description |
| --- | --- |
| `T<>` | The type of a dynamic array with items of type `T` |
| `<1, 2, 3>` | A dynamic array with three items |
| `let v i32<8, 0>` | A dynamic array with 8 items that are all 0 |
| `let v i32<100>` | An empty dynamic array with room for 100 items |
| `v.<i>` | The item at position `i` |
| `v.push(x)` | Adds an item at the end |
| `v.pop()` | Takes the last item. Stops when the dynamic array is empty |
| `v.insert(i, x)` | Inserts `x` at index `i`, shifting later items right |
| `v.remove(i)` | Returns the item at index `i`, shifting later items left |
| `v.extend(other)` | Appends copies of all items in `other` in order |
| `v.slice(start, end)` | Copies items from `start` up to but excluding `end` into a new array |
| `v.swap(i, j)` | Exchanges two items in place without calling `copy` or `drop` |
| `v.sort()` | Sorts the items in ascending order in place |
| `v.reverse()` | Reverses the current order in place |
| `v.sorted()` | Returns a new array in ascending order without changing `v` |
| `v.is_sorted()` | Returns whether the items are in ascending order, allowing ties |
| `v.clear()` | Removes all items and keeps the memory for new ones |
| `v.len()` | The number of items, as `usize` |
| `v.first()` | Borrows the first item, or returns `None` if empty |
| `v.last()` | Borrows the last item, or returns `None` if empty |
| `v.min()` | Borrows the smallest item, or returns `None` if empty |
| `v.max()` | Borrows the largest item, or returns `None` if empty |
| `v.any(predicate)` | Returns true if at least one item passes the test |
| `v.all(predicate)` | Returns true if every item passes the test |
| `v.fold(initial, combine)` | Combines items from left to right, starting with `initial` |
| `v.filter(keep)` | Returns a new array of the items that pass the test |
| `v.map(transform)` | Returns a new array of the results of applying the function to each item |
| `v.contains(x)` | Returns `true` if an item equals `x` |
| `v.index(x)` | Returns the first matching index as `usize`, or `v.len()` if missing |
| `v.is_utf8()` | For `u8<>` only, checks whether the bytes are [valid UTF-8](@/language/text.md#utf-8-and-byte-arrays) |
| `v.to_str()` | For `u8<>` only, converts a copy to text. Stops on invalid UTF-8 |
| `v.join(separator)` | For `str<>` only, [joins the items](@/language/text.md#text-methods) into one `str` |
| `v.copy()` | A second dynamic array with its own items |

An index outside the dynamic array stops the program, in debug and in release.

`>` ends an index. A comparison inside an index needs parentheses: `v.<(a > b)>`.

A dynamic array has one owner and is freed automatically, see [Ownership](@/language/ownership.md).

Both indices passed to `swap` must be integers within the array, even when they are equal. Swapping an item with itself leaves the array unchanged. The array must be writable.

```astry
fn main() {
    let items = <"last", "middle", "first">
    items.swap(0, items.len() - 1)
    println("{} {}", items.<0>, items.<2>)
}
```

```terminal
$ astry run main.ay
first last
```

These methods need no import. For descending order or a custom comparison, see [Sorting](@/language/sort.md).

For a queue that can grow and shrink at either end, see [`Deque[T]` in `std/collections`](@/language/collections.md).

## Borrowing individual items

`first()`, `last()`, `min()` and `max()` return a read-only pointer of type `?^const T`. All four return `None` for an empty array. Check the pointer before dereferencing it and finish using it before changing the array.

```astry
fn main() {
    let scores = <7, 3, 9, 5>
    let first = scores.first()
    let last = scores.last()
    if first != None and last != None {
        println("First {} Last {}", first^, last^)
    }
    let low = scores.min()
    let high = scores.max()
    if low != None and high != None {
        println("Lowest {} Highest {}", low^, high^)
    }
}
```

```terminal
$ astry run main.ay
First 7 Last 5
Lowest 3 Highest 9
```

`first()` and `last()` take constant time and work with any element type. `min()` and `max()` each scan the array once using `<` and keep the first item in a tie. All four preserve the array's order and borrow the selected item without copying it.

## Slicing

`slice` counts items from zero. It borrows the original array and [copies](@/language/ownership.md) the selected items. Equal bounds return an empty array. The program stops if `start > end` or `end > v.len()`.

```astry
fn main() {
    let rows = "header\r\none\ntwo\n".lines()
    let data = rows.slice(1, rows.len())
    rows.clear()
    println(data.join(", "))
}
```

```terminal
$ astry run main.ay
one, two
```

## Inserting, removing and extending

All three methods change a writable dynamic array and need no import. Both index arguments have type `usize`. Use `insert` with an index from zero through `len()`, including `len()` to append. Use `remove` with an index strictly below `len()`. An invalid index stops the program in both debug and release builds.

```astry
fn main() {
    let names = <"Ada", "Sam">
    names.insert(1, "Jo")
    let removed = names.remove(0)
    let guests = <"Lin", "Max">
    names.extend(guests)
    println("Removed {}", removed)
    for name in names {
        println("{}", name)
    }
    println("Guests {}", guests.len())
}
```

```terminal
$ astry run main.ay
Removed Ada
Jo
Sam
Lin
Max
Guests 2
```

`insert` takes ownership of the new item. `remove` transfers ownership of the removed item to the caller. Both preserve order and move the items after the index without copying them.

`extend` borrows another dynamic array of the same type. Its items must support [copying](@/language/ownership.md). An empty source adds nothing. To duplicate an array's contents, first make a separate copy with `let extra = items.copy()`, then call `items.extend(extra)`.

## Testing and folding items

`any` and `all` take a predicate of type `fn(T) bool`. Both visit items in order. `any` stops at the first `true` and `all` stops at the first `false`.

```astry
fn main() {
    let names = <"Ada", "Jo", "Lin">
    println("Short name found {}", names.any(name |-> name.len() < 3))
    println("All names fit {}", names.all(name |-> name.len() <= 3))
    let bytes = names.fold(0usize, (total, name) |-> total + name.len())
    println("Total bytes {}", bytes)
}
```

```terminal
$ astry run main.ay
Short name found true
All names fit true
Total bytes 8
```

`fold` takes ownership of the initial value. Its type `U` determines the result type. For each item, `combine` borrows the current result and the item and returns the next result. In the example, the callback has type `fn(usize, str) usize`.

On an empty array, `any` returns `false`, `all` returns `true` and `fold` returns the initial value. None calls its callback. All three methods borrow the array and need no import.

## Filtering and mapping

`filter` and `map` return new dynamic arrays. Both visit items in order, borrow each item for the callback and leave the source array usable. Neither needs an import.

```astry
fn main() {
    let numbers = <1, 2, 3, 4>
    let even = numbers.filter(n |-> n % 2 == 0)
    let labels = even.map(n |-> "item " .. n.to_str())
    for label in labels {
        println("{}", label)
    }
    println("Original length {}", numbers.len())
}
```

```terminal
$ astry run main.ay
item 2
item 4
Original length 4
```

- `filter` takes a function of type `fn(T) bool`. It copies each item for which the function returns `true`, including duplicates. The element type must support [copying](@/language/ownership.md).
- `map` takes a function of type `fn(T) U`. Astry infers `U` from the returned value. In the example, `numbers` and `even` have type `i32<>` and `labels` has type `str<>`.

You can chain calls or pass a named function. An empty input produces an empty result without calling the function. To keep a borrowed string in the result, return a copy.

```astry
fn short(name str) bool {
    name.len() <= 3
}

fn main() {
    let names = <"Ada", "Grace", "Jo">
    let selected = names.filter(short).map(name |-> name.copy())
    println("{} {}", selected.<0>, selected.<1>)
}
```

```terminal
$ astry run main.ay
Ada Jo
```

## Searching a dynamic array

Use `contains` to check whether a value is present and `index` to get its first position. Both methods borrow the array and the search value, compare items from left to right using `==` and stop at the first match. Neither needs an import.

If no item matches, `index` returns the array length. Check the result against `len()` before indexing, including when the array is empty.

```astry
fn main() {
    let names = <"Ada", "Jo", "Ada">
    println("Found Jo {}", names.contains("Jo"))
    let i = names.index("Ada")
    if i < names.len() {
        println("First Ada at {}", i)
    }
}
```

```terminal
$ astry run main.ay
Found Jo true
First Ada at 0
```

Use `v.len() == 0` to check whether an array is empty. `index` makes at most `len()` comparisons. For a custom element type, make [`operator ==`](@/language/operators.md#operators-for-a-type) visible to `std/collections`.

## Methods on dynamic arrays

Use `apply T<>` to add a method to dynamic arrays. The name before `<>` introduces the element type parameter. Astry gets its value from the array at each call, so the caller writes no type arguments.

```astry
apply T<> {
    fn has_pair(self T<>) bool {
        self.len() >= 2
    }

    fn swap_ends(self ^T<>) {
        if self^.has_pair() {
            self^.swap(0, self^.len() - 1)
        }
    }
}

fn main() {
    let names = <"Ada", "Jo">
    names.swap_ends()
    println("{} {}", names.<0>, names.<1>)
}
```

```terminal
$ astry run main.ay
Jo Ada
```

Use `self T<>` to read the array, `self ^T<>` to change it or `self ^const T<>` for a read-only pointer. Each method needs a receiver. The usual [ownership rules](@/language/ownership.md) apply to the array and its items.

An array method can declare one additional type parameter `U` in two forms. Both infer `T` from the array.

- `fn map[U](self T<>, transform fn(T) U) U<>` infers `U` from the callback result.
- `fn fold[U](self T<>, initial own U, combine fn(U, T) U) U` infers `U` from the initial value and checks the callback against that type.

Astry specializes each method separately when it is called. For example, arrays of strings can use `reverse()` even though strings do not support `<`. The methods `min()`, `max()`, `sort()`, `sorted()` and `is_sorted()` require an element type with `<`. The element type must also support copying for `sorted()`.

A method is private to its file unless you write `pub fn`. A public method becomes available throughout the program when its file is included. Method names must be unique across dynamic array blocks. You cannot redefine existing array methods or add `drop`.

## Byte buffers

Use `std/mem` to work with dynamic byte arrays (`u8<>`). These operations keep the length of each array unchanged.

```astry
use std/mem

fn main() {
    let data u8<4, 0>
    mem::fill(&data, 255)
    mem::copy(&data, <1, 2>)
    println("{}", mem::equal(data, <1, 2, 255, 255>))
    mem::zero(&data)
}
```

```terminal
$ astry run main.ay
true
```

`mem::copy(&dest, source)` copies every source byte into the start of `dest` and leaves any remaining bytes untouched. It stops before copying if `dest.len()` is smaller than `source.len()`. Use `u8<4, 0>` for four initialized bytes. A declaration with `u8<4>` reserves space but starts empty.

`mem::fill` sets every byte to the given value. `mem::zero` fills with zero. `mem::equal` checks that both lengths and all bytes match.
