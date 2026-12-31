package main

import "core:fmt"

Body :: struct {
	x, y, z, vx, vy, vz: f32,
}

step :: proc(bodies: []Body, time: f32) {
	for &body in bodies {
		body.x += body.vx * time
		body.y += body.vy * time
		body.z += body.vz * time
		if body.x > 100 {
			body.vx = -body.vx
		}
	}
}

main :: proc() {
	bodies: [dynamic]Body
	defer delete(bodies)
	for i in 0 ..< 20000 {
		at := f32(i % 100)
		append(&bodies, Body{at, at, at, 1, 2, 3})
	}
	for _ in 0 ..< 12000 {
		step(bodies[:], 0.01)
	}
	fmt.println(bodies[7].y)
}
