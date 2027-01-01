package main

import "core:fmt"

LIMIT :: 5000000

primes :: proc() -> int {
	crossed := make([]bool, LIMIT)
	defer delete(crossed)
	count := 0
	for number in 2 ..< LIMIT {
		if crossed[number] {
			continue
		}
		count += 1
		for multiple := number * number; multiple < LIMIT; multiple += number {
			crossed[multiple] = true
		}
	}
	return count
}

main :: proc() {
	total := 0
	for _ in 0 ..< 15 {
		total += primes()
	}
	fmt.println(total)
}
