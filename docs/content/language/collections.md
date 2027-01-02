+++
title = "Collections"
description = "Use Deque, Heap, Map and Set from std/collections."
weight = 22
+++

Use `Deque[T]` from `std/collections` to add or remove items at either end. For a first-in, first-out queue, add items with `push()` and remove them with `shift()`. Use `prepend()` to put an urgent item first.

```astry
use std/collections { Deque }

fn main() {
    let jobs = Deque[str]::new()
    jobs.push("send report")
    jobs.prepend("fix build")

    while jobs.len() > 0 {
        println("{}", jobs.shift())
    }
}
```

```terminal
$ astry run main.ay
fix build
send report
```

## Iteration

Use `for` to read a collection without removing items. Each loop starts at the beginning and keeps its own position. An empty collection skips the body.

| Loop | What it visits |
| --- | --- |
| `for item in queue` | Each deque item from front to back |
| `for entry in scores` | Each map entry once, with `entry.key` and `entry.value` |
| `for item in seen` | Each distinct set item once |
| `for item in heap` | Every heap item, including duplicates, in storage order |

Maps and sets make no ordering guarantee. Heap iteration starts at the root, but the rest of the items can appear out of priority order. Use repeated `pop()` calls for priority order.

```astry
use std/collections { Deque, Map }

fn main() {
    let jobs = Deque[str]::new()
    jobs.push("send report")
    jobs.prepend("fix build")
    for job in jobs {
        println("{}", job)
    }
    println("{} still queued", jobs.len())

    let scores = Map[str, i32]::new()
    _ = scores.set("Ada", 12)
    _ = scores.set("Jo", 9)
    let total = 0
    for entry in scores {
        if entry.key == "Jo" {
            continue
        }
        total += entry.value
    }
    println("Total without Jo {}", total)
}
```

```terminal
$ astry run main.ay
fix build
send report
2 still queued
Total without Jo 12
```

As with arrays, the loop borrows the collection. The loop variable is read-only. Use `.copy()` to keep an owned value and wait until the loop ends to change the collection. Use `break` to stop early or `continue` to skip to the next item.

Iteration uses constant extra space. A full pass takes time proportional to the number of items for a deque or heap. Maps and sets also scan their allocated buckets.

## Deque[T]

Create an empty deque with `Deque[T]::new()`. Both `push()` and `prepend()` take ownership of the item. Both `shift()` and `pop()` return the removed item as `T`. They require a nonempty deque. Check `len() > 0` before removing an item.

| Operation | Result |
| --- | --- |
| `q.len()` | Number of items as `usize` |
| `q.prepend(value)` | Add an item at the front |
| `q.push(value)` | Add an item at the back |
| `q.shift()` | Remove and return the front item |
| `q.pop()` | Remove and return the back item |
| `q.front()`, `q.back()` | Borrow an item as `?^const T`, or get `None` if empty |
| `q.clear()` | Remove all items and keep the allocated space for reuse |

To read an item without removing it, check the optional pointer before dereferencing it. Finish using the pointer before changing the deque.

```astry
use std/collections { Deque }

fn main() {
    let numbers = Deque[i32]::new()
    numbers.push(42)
    let first = numbers.front()
    if first != None {
        println("{}", first^)
    }
    numbers.clear()
}
```

Reading either end and checking the length take constant time. Adding or removing an item takes amortized constant time. When one side runs out, `shift()` or `pop()` can move about half the items from the other side. This takes linear time and uses only the two arrays that store the deque. Clearing takes at most linear time in the number of items.

## Heap[T]

A heap keeps the next item to process at the top. Use `Heap[T]::min()` for the smallest item or `Heap[T]::max()` for the largest. Both accept duplicates.

```astry
use std/collections { Heap }

pub struct Job {
    priority i32,
    title str
}

apply Job {
    operator <(a Job, b Job) bool {
        a.priority < b.priority
    }
}

fn main() {
    let jobs = Heap[Job]::max()
    jobs.push(Job { 1, "send report" })
    jobs.push(Job { 5, "fix build" })
    jobs.push(Job { 3, "run tests" })

    while jobs.len() > 0 {
        let job = jobs.pop()
        println("{}", job.title)
    }
}
```

```terminal
$ astry run main.ay
fix build
run tests
send report
```

The heap needs only `<`. For a custom type, make [`operator <`](@/language/operators.md#operators-for-a-type) visible to `std/collections`. Use a consistent ordering. An item must never compare less than itself, and if `a < b` and `b < c`, then `a < c` must hold. Avoid floating-point NaN values. Items with equal priority can come out in any order.

| Operation | Result | Cost |
| --- | --- | --- |
| `h.push(value)` | Takes ownership of the item | O(log n) amortized |
| `h.peek()` | Borrows the top item as `?^const T`, or returns `None` if empty | O(1) |
| `h.pop()` | Returns the top item as `T` and removes it. Requires a nonempty heap | O(log n) |
| `h.len()` | Number of items as `usize` | O(1) |
| `h.clear()` | Removes all items and keeps the allocated space for reuse | O(n) |

Finish using the pointer from `peek()` before changing the heap. The costs assume constant-time comparisons and item moves.

## Map[K, V]

A map stores one value for each distinct key. Setting an equal key replaces the entry. Use `get` to borrow the current value. To keep it after replacing or removing an entry, copy it first.

```astry
use std/collections { Map }

fn main() {
    let scores = Map[str, i32]::new()
    _ = scores.set("Ada", 12)
    let previous = scores.get("Ada")
    if previous != None {
        println("Previous score {}", previous^)
    }
    _ = scores.set("Ada", 15)
    let score = scores.get("Ada")
    if score != None {
        println("Current score {}", score^)
    }
}
```

```terminal
$ astry run main.ay
Previous score 12
Current score 15
```

| Operation | Result |
| --- | --- |
| `m.set(key, value)` | Takes ownership of both arguments. Returns `true` for a new key and `false` for a replacement |
| `m.contains(key)` | Returns `true` if the key exists |
| `m.get(key)` | A read-only pointer of type `?^const V`, or `None` for a missing key |
| `m.keys()` | Copies the keys into a new `K<>` array |
| `m.values()` | Copies the values into a new `V<>` array, including duplicates |
| `m.entries()` | Copies the key-value pairs into a new `Entry[K, V]<>` array |
| `m.remove(key)` | Removes the entry and returns `true` if the key was present, `false` otherwise |
| `m.len()` | Number of entries as `usize` |
| `m.clear()` | Remove all entries and keep the allocated space for reuse |

Only `set` takes ownership of the key. Finish using a pointer from `get` before changing the map.

### Copying map items into arrays

All three methods follow [map iteration order](#iteration). The order is unspecified, but keys, values and entries at the same index correspond as long as the map stays unchanged between calls. Use `entries()` to keep pairs together when rearranging the result.

```astry
use std/collections { Map }

fn main() {
    let scores = Map[str, i32]::new()
    _ = scores.set("Ada", 12)
    _ = scores.set("Jo", 9)
    let names = scores.keys()
    let points = scores.values()
    let entries = scores.entries()
    scores.clear()

    let i = names.index("Ada")
    if i < names.len() {
        println("{} scored {}", names.<i>, points.<i>)
    }
    println("Saved {} entries", entries.len())
}
```

```terminal
$ astry run main.ay
Ada scored 12
Saved 2 entries
```

Each array owns its copies and stays usable after the map changes. An empty map returns empty arrays. Use `for entry in scores` to read the map without allocating an array.

## Set[T]

A set stores one item from each group of equal values. Use the result of `add` to tell whether an item is new.

```astry
use std/collections { Set }

fn main() {
    let seen = Set[str]::new()
    for word in <"blue", "red", "blue"> {
        if seen.add(word.copy()) {
            println("{}", word)
        }
    }
}
```

```terminal
$ astry run main.ay
blue
red
```

`add(value)` takes ownership even for a duplicate and returns `true` for a new item. `contains(value)` checks membership. `remove(value)` returns `true` if it removed an item. Sets also provide `len()` and `clear()`.

### Set operations

Each operation borrows both sets and returns a new `Set[T]` with its own copies of the items. Changing the result leaves both inputs unchanged.

| Operation | Items in the result |
| --- | --- |
| `a.union(b)` | Items in either set, including those in both |
| `a.intersection(b)` | Items in both sets |
| `a.difference(b)` | Items in `a` that are absent from `b` |

The order of the arguments matters for `difference`. If two items compare equal but carry different data, `union` and `intersection` keep the item from `a`.

Bind each result to a variable before calling methods such as `len()` or `contains()`.

```astry
use std/collections { Set }

fn main() {
    let morning = Set[str]::new()
    let evening = Set[str]::new()
    _ = morning.add("Ada")
    _ = morning.add("Jo")
    _ = evening.add("Jo")
    _ = evening.add("Sam")

    let everyone = morning.union(evening)
    let both = morning.intersection(evening)
    let early = morning.difference(evening)
    println("{} people", everyone.len())
    println("Jo works both shifts {}", both.contains("Jo"))
    println("Ada works only mornings {}", early.contains("Ada"))
}
```

```terminal
$ astry run main.ay
3 people
Jo works both shifts true
Ada works only mornings true
```

## Hashing and equality

Map keys and set items need a `hash()` method that returns `u64` and an equality operator that returns `bool`. Astry checks these operations when it specializes the collection. Map values need neither operation.

Integers, `bool`, `char`, `str` and `String` support both operations directly. Text hashes depend on the UTF-8 bytes. Floating-point values have no built-in hash.

For a custom key, make both operations visible to `std/collections`. Equal keys must have equal hashes, and both operations must stay consistent while a key is stored. Here the label can change between lookups because only the ID identifies an account.

```astry
use std/collections { Set }

pub struct Account {
    id u64,
    label str
}

apply Account {
    fn hash(self Account) u64 {
        self.id.hash()
    }
    operator ==(a Account, b Account) bool {
        a.id == b.id
    }
}

fn main() {
    let accounts = Set[Account]::new()
    _ = accounts.add(Account { 17, "old" })
    println("{}", accounts.contains(Account { 17, "new" }))
}
```

```terminal
$ astry run main.ay
true
```

Different keys can share a hash. The collection compares keys in the same bucket to distinguish them. With well-distributed hashes, lookup, insertion and removal take constant time on average, apart from the cost of hashing and comparing keys. Growing the table or searching a bucket with many collisions can take linear time.

The built-in hashes are deterministic and unkeyed. Avoid relying on their numeric values across releases or using them for security.
