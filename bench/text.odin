package main

import "core:fmt"

main :: proc() {
	names: [1000]string
	defer for name in names {
		delete(name)
	}
	length := 0
	for i in 0 ..< 4000000 {
		name := fmt.aprintf("item %d", i)
		length += len(name)
		delete(names[i % 1000])
		names[i % 1000] = name
	}
	fmt.println(length, names[7])
}
