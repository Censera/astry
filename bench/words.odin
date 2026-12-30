package main

import "core:fmt"
import "core:strings"

SLOTS :: 65536

Words :: struct {
	slots:  []int,
	names:  [dynamic]string,
	counts: [dynamic]i32,
}

slot_of :: proc(words: ^Words, name: string) -> int {
	hash: u32 = 2166136261
	for i in 0 ..< len(name) {
		hash = (hash ~ u32(name[i])) * 16777619
	}
	slot := int(hash) % SLOTS
	for {
		at := words.slots[slot]
		if at == 0 || words.names[at - 1] == name {
			return slot
		}
		slot = (slot + 1) % SLOTS
	}
}

add :: proc(words: ^Words, name: string) {
	slot := slot_of(words, name)
	at := words.slots[slot]
	if at > 0 {
		words.counts[at - 1] += 1
		delete(name)
	} else {
		append(&words.names, name)
		append(&words.counts, 1)
		words.slots[slot] = len(words.names)
	}
}

main :: proc() {
	text: [dynamic]u8
	defer delete(text)
	state: u32 = 1
	for _ in 0 ..< 2000000 {
		state = state * 1664525 + 1013904223
		number := state / 65536 % 30000
		for {
			append(&text, u8(number % 26 + 97))
			number /= 26
			if number == 0 {
				break
			}
		}
		append(&text, ' ')
	}
	words := Words {
		slots = make([]int, SLOTS),
	}
	defer {
		for name in words.names {
			delete(name)
		}
		delete(words.names)
		delete(words.counts)
		delete(words.slots)
	}
	for _ in 0 ..< 5 {
		letters: [dynamic]u8
		defer delete(letters)
		for letter in text {
			if letter == ' ' {
				add(&words, strings.clone(string(letters[:])))
				clear(&letters)
			} else {
				append(&letters, letter)
			}
		}
	}
	best := 0
	for count, i in words.counts {
		if count > words.counts[best] {
			best = i
		}
	}
	fmt.println(len(words.names), words.names[best], words.counts[best])
}
