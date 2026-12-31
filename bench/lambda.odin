package main

import "core:fmt"

Function :: struct {
	code:   proc(values: rawptr, x: u32) -> u32,
	values: rawptr,
}

change :: proc(items: []u32, step: Function) {
	for i in 0 ..< len(items) {
		items[i] = step.code(step.values, items[i])
	}
}

function :: proc(code: proc(values: rawptr, x: u32) -> u32, amount: u32) -> Function {
	return Function{code, new_clone(amount)}
}

add :: proc(amount: rawptr, x: u32) -> u32 {
	return x + (^u32)(amount)^
}

mix :: proc(amount: rawptr, x: u32) -> u32 {
	return x ~ (^u32)(amount)^
}

halve :: proc(calls: rawptr, x: u32) -> u32 {
	(^u64)(calls)^ += 1
	return x >> 1
}

main :: proc() {
	steps := [?]Function {
		function(add, 7),
		function(mix, 1234567),
		function(add, 99),
		function(mix, 7654321),
	}
	defer for step in steps {
		free(step.values)
	}
	items: [dynamic]u32
	defer delete(items)
	for i in 0 ..< 1000 {
		append(&items, u32(i))
	}
	calls: u64 = 0
	for round in 0 ..< 200000 {
		change(items[:], steps[round % 4])
		if round % 2 == 0 {
			change(items[:], Function{halve, &calls})
		}
	}
	fmt.println(calls, items[7])
}
