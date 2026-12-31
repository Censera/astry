const std = @import("std");

const size = 700;

fn multiply(a: []const f64, b: []const f64, result: []f64) void {
    for (0..size) |row| {
        for (0..size) |middle| {
            const factor = a[row * size + middle];
            for (0..size) |column| {
                result[row * size + column] += factor * b[middle * size + column];
            }
        }
    }
}

pub fn main(init: std.process.Init) !void {
    const gpa = std.heap.smp_allocator;
    const a = try gpa.alloc(f64, size * size);
    defer gpa.free(a);
    const b = try gpa.alloc(f64, size * size);
    defer gpa.free(b);
    const result = try gpa.alloc(f64, size * size);
    defer gpa.free(result);
    for (a, b, result, 0..) |*x, *y, *z, i| {
        x.* = @floatFromInt(i % 10);
        y.* = @floatFromInt(i % 7);
        z.* = 0;
    }
    multiply(a, b, result);
    var output = std.Io.File.stdout().writerStreaming(init.io, &.{});
    try output.interface.print("{d}\n", .{result[size + 5]});
}
