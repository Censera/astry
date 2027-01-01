package main

import "core:fmt"

sort :: proc(items: []i32, start: int, end: int) {
	if end - start < 2 {
		return
	}
	pivot := items[start + (end - start) / 2]
	low := start
	high := end - 1
	for {
		for items[low] < pivot {
			low += 1
		}
		for items[high] > pivot {
			high -= 1
		}
		if low >= high {
			break
		}
		items[low], items[high] = items[high], items[low]
		low += 1
		high -= 1
	}
	sort(items, start, low)
	sort(items, low, end)
}

main :: proc() {
	items := make([]i32, 4000000)
	defer delete(items)
	state: u32 = 1
	for &item in items {
		state = state * 1664525 + 1013904223
		item = i32(state / 256)
	}
	sort(items, 0, len(items))
	fmt.println(items[0], items[2000000])
}
