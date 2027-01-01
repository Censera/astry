package main

import "core:fmt"

Node :: struct {
	value:    u32,
	children: [dynamic]Node,
}

grow :: proc(depth: int, state: ^u32) -> Node {
	state^ = state^ * 1664525 + 1013904223
	node := Node {
		value = state^ / 65536,
	}
	if depth > 0 {
		for _ in 0 ..< node.value % 5 + 1 {
			append(&node.children, grow(depth - 1, state))
		}
	}
	return node
}

sum :: proc(node: ^Node) -> u64 {
	total := u64(node.value)
	for &child in node.children {
		total += sum(&child)
	}
	return total
}

drop :: proc(node: ^Node) {
	for &child in node.children {
		drop(&child)
	}
	delete(node.children)
}

main :: proc() {
	state: u32 = 1
	total: u64 = 0
	for _ in 0 ..< 200 {
		tree := grow(9, &state)
		total += sum(&tree)
		drop(&tree)
	}
	fmt.println(total)
}
