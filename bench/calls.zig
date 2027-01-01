const std = @import("std");

fn fibonacci(n: i32) i32 {
    return if (n < 2) n else fibonacci(n - 1) + fibonacci(n - 2);
}

pub fn main(init: std.process.Init) !void {
    var output = std.Io.File.stdout().writerStreaming(init.io, &.{});
    try output.interface.print("{d}\n", .{fibonacci(41)});
}
