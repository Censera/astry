const std = @import("std");

const Body = extern struct { x: f32, y: f32, z: f32, vx: f32, vy: f32, vz: f32 };

fn step(bodies: []Body, time: f32) void {
    for (bodies) |*body| {
        body.x += body.vx * time;
        body.y += body.vy * time;
        body.z += body.vz * time;
        if (body.x > 100) body.vx = -body.vx;
    }
}

pub fn main(init: std.process.Init) !void {
    const gpa = std.heap.smp_allocator;
    const bodies = try gpa.alloc(Body, 20000);
    defer gpa.free(bodies);
    for (bodies, 0..) |*body, i| {
        const at: f32 = @floatFromInt(i % 100);
        body.* = .{ .x = at, .y = at, .z = at, .vx = 1, .vy = 2, .vz = 3 };
    }
    for (0..12000) |_| step(bodies, 0.01);
    var output = std.Io.File.stdout().writerStreaming(init.io, &.{});
    try output.interface.print("{d}\n", .{bodies[7].y});
}
