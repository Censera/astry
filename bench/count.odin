package main

import "core:fmt"

steps :: proc(start: u64) -> i32 {
	n := start
	count: i32 = 0
	for n != 1 {
		n = n % 2 == 0 ? n / 2 : n * 3 + 1
		count += 1
	}
	return count
}

main :: proc() {
	longest: i32 = 0
	best: u64 = 0
	for start in u64(1) ..< 3000000 {
		count := steps(start)
		if count > longest {
			longest = count
			best = start
		}
	}
	fmt.println(best, longest)
}
