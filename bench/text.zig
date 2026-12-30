const std = @import("std");

pub fn main(init: std.process.Init) !void {
    const gpa = std.heap.smp_allocator;
    var names: [1000][]u8 = @splat(&.{});
    defer for (names) |name| gpa.free(name);
    var length: usize = 0;
    for (0..4000000) |i| {
        const name = try std.fmt.allocPrint(gpa, "item {d}", .{i});
        length += name.len;
        gpa.free(names[i % 1000]);
        names[i % 1000] = name;
    }
    var output = std.Io.File.stdout().writerStreaming(init.io, &.{});
    try output.interface.print("{d} {s}\n", .{ length, names[7] });
}
