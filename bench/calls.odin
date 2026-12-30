package main

import "core:fmt"

fibonacci :: proc(n: i32) -> i32 {
	return n < 2 ? n : fibonacci(n - 1) + fibonacci(n - 2)
}

main :: proc() {
	fmt.println(fibonacci(41))
}
