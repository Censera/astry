const std = @import("std");

fn blend(a: []f32, b: []const f32) void {
    for (a, b) |*x, y| x.* = x.* * 0.9 + y * 0.1;
}

pub fn main(init: std.process.Init) !void {
    const gpa = std.heap.smp_allocator;
    const a = try gpa.alloc(f32, 20000);
    defer gpa.free(a);
    const b = try gpa.alloc(f32, 20000);
    defer gpa.free(b);
    for (a, b, 0..) |*x, *y, i| {
        x.* = @floatFromInt(i % 100);
        y.* = @floatFromInt(i % 7 + 1);
    }
    for (0..60000) |_| blend(a, b);
    var output = std.Io.File.stdout().writerStreaming(init.io, &.{});
    try output.interface.print("{d}\n", .{a[9]});
}
