package main

import "core:fmt"

blend :: proc(a: []f32, b: []f32) {
	for i in 0 ..< len(a) {
		a[i] = a[i] * 0.9 + b[i] * 0.1
	}
}

main :: proc() {
	a, b: [dynamic]f32
	defer delete(a)
	defer delete(b)
	for i in 0 ..< 20000 {
		append(&a, f32(i % 100))
		append(&b, f32(i % 7 + 1))
	}
	for _ in 0 ..< 60000 {
		blend(a[:], b[:])
	}
	fmt.println(a[9])
}
