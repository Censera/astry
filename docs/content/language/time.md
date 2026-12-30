+++
title = "Time"
description = "Measure elapsed time, sleep and read Unix timestamps."
weight = 17
+++

Write `use std/time` to import the time module. Durations are `u64` nanoseconds. Use `seconds(n)`, `millis(n)` and `micros(n)` to convert whole units to nanoseconds. You can add the results or pass a raw nanosecond count. Integer overflow stops the program.

```astry
use std/time

fn main() {
    let delay = time::millis(2) + time::micros(500)
    let start = time::now()
    if time::sleep(delay) {
        println("{}", time::elapsed(start) >= delay)
    }
}
```

```terminal
$ astry run main.ay
true
```

## Measuring time

`now()` reads the monotonic clock and returns a `u64` nanosecond count with an unspecified origin. Pass an earlier reading to `elapsed(start)` to get the difference in nanoseconds. Divide by `time::millis(1)` for whole milliseconds. Clock resolution depends on the system.

`sleep(duration)` blocks the calling thread. It returns true when the requested interval completes and false if interrupted or if the operating system rejects the request. It does not retry. The thread may resume later than requested.

## Unix timestamps

`unix()` returns whole seconds since 1970-01-01 00:00:00 UTC. `unix_ms()` returns milliseconds since that instant. Both return `i64`. System clock adjustments can move these timestamps backward, so use the monotonic clock to measure elapsed time.

A failed clock read stops the program. The module uses the Linux clock identifiers and a native timespec with two 64-bit fields.
