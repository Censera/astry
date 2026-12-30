const std = @import("std");

const limit = 5000000;

fn primes(gpa: std.mem.Allocator) !usize {
    const crossed = try gpa.alloc(bool, limit);
    defer gpa.free(crossed);
    @memset(crossed, false);
    var count: usize = 0;
    for (2..limit) |number| {
        if (crossed[number]) continue;
        count += 1;
        var multiple = number * number;
        while (multiple < limit) : (multiple += number) crossed[multiple] = true;
    }
    return count;
}

pub fn main(init: std.process.Init) !void {
    var total: usize = 0;
    for (0..15) |_| total += try primes(std.heap.smp_allocator);
    var output = std.Io.File.stdout().writerStreaming(init.io, &.{});
    try output.interface.print("{d}\n", .{total});
}
