+++
title = "Sorting"
description = "Sort, check and reverse dynamic arrays with std/sort."
weight = 24
+++

Dynamic arrays have four sorting methods available without an import. Use `sort()` to sort in place or `sorted()` to get a new array in ascending order. Use `is_sorted()` to check that order and `reverse()` to reverse the current order.

```astry
fn main() {
    let scores = <7, 3, 9, 7>
    let ordered = scores.sorted()
    println("Original first {} Sorted first {}", scores.<0>, ordered.<0>)
    scores.sort()
    println("Lowest {} Highest {}", scores.<0>, scores.<3>)
    println("Ascending {}", scores.is_sorted())
    scores.reverse()
    println("First {}", scores.<0>)
}
```

```terminal
$ astry run main.ay
Original first 7 Sorted first 3
Lowest 3 Highest 9
Ascending true
First 9
```

## Module functions

Import `std/sort` for descending order or a custom comparison. All six functions take the element type in brackets. Pass `&items` to change the array or `items` to get a sorted copy or check its order.

| Call | Effect |
| --- | --- |
| `sort::asc[T](&items)` | Put smaller values first |
| `sort::desc[T](&items)` | Put larger values first |
| `sort::by[T](&items, before)` | Order items with a comparison function |
| `sort::sorted[T](items)` | Return a new array in ascending order |
| `sort::is_sorted[T](items)` | Return whether the array is in ascending order |
| `sort::reverse[T](&items)` | Reverse the current order without comparing values |

Equal neighbors are allowed. Empty arrays and arrays with one item are already sorted. Reversing an unsorted array simply exchanges the first and last items, the second and next-to-last items, and so on.

## Custom order

`asc`, `desc`, `sorted` and `is_sorted` use `<`. A custom type can provide [`operator <`](@/language/operators.md#operators-for-a-type) visible to `std/sort`. To choose a different order or sort a type without that operator, pass a function of type `fn(T, T) bool` to `by`.

```astry
use std/sort

struct Player {
    name str,
    score i32
}

fn higher(a Player, b Player) bool {
    a.score > b.score
}

fn main() {
    let players = <Player { "Sam", 12 }, Player { "Jo", 25 }>
    sort::by[Player](&players, higher)
    println("Winner {}", players.<0>.name)
}
```

```terminal
$ astry run main.ay
Winner Jo
```

Return `true` only when the first item belongs strictly before the second. For ties, return `false` in both directions. Use a consistent, transitive comparison and handle NaN explicitly when sorting floats that may contain it.

## Performance

Sorting uses introsort. It partitions around a median-of-three pivot, groups ties together, switches to insertion sort for ranges of 16 items or fewer and falls back to heapsort when partitioning reaches its depth limit. It uses O(n log n) comparisons in the worst case and O(log n) stack space.

The in-place functions rearrange items with [`swap`](@/language/arrays.md#dynamic-arrays). Sorting is unstable, so tied items may change their relative order. Use a second comparison field to break ties when the order matters.

`sorted` first [copies](@/language/ownership.md) the array, then sorts the copy in place. The element type must support copying. The result needs space for all n items and any owned data they copy.

`is_sorted` stops at the first out-of-order pair and takes O(n) time at most. Reversal takes O(n) time. Both use constant extra space.
