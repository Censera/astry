const std = @import("std");

fn steps(start: u64) i32 {
    var n = start;
    var count: i32 = 0;
    while (n != 1) {
        n = if (n % 2 == 0) n / 2 else n * 3 + 1;
        count += 1;
    }
    return count;
}

pub fn main(init: std.process.Init) !void {
    var longest: i32 = 0;
    var best: u64 = 0;
    for (1..3000000) |start| {
        const count = steps(start);
        if (count > longest) {
            longest = count;
            best = start;
        }
    }
    var output = std.Io.File.stdout().writerStreaming(init.io, &.{});
    try output.interface.print("{d} {d}\n", .{ best, longest });
}
