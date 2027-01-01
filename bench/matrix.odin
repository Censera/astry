package main

import "core:fmt"

SIZE :: 700

multiply :: proc(a: []f64, b: []f64, result: []f64) {
	for row in 0 ..< SIZE {
		for middle in 0 ..< SIZE {
			factor := a[row * SIZE + middle]
			for column in 0 ..< SIZE {
				result[row * SIZE + column] += factor * b[middle * SIZE + column]
			}
		}
	}
}

main :: proc() {
	a, b, result: [dynamic]f64
	defer delete(a)
	defer delete(b)
	defer delete(result)
	for i in 0 ..< SIZE * SIZE {
		append(&a, f64(i % 10))
		append(&b, f64(i % 7))
		append(&result, 0)
	}
	multiply(a[:], b[:], result[:])
	fmt.println(result[SIZE + 5])
}
