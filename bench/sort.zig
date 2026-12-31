const std = @import("std");

fn sort(items: []i32, start: usize, end: usize) void {
    if (end - start < 2) return;
    const pivot = items[start + (end - start) / 2];
    var low = start;
    var high = end - 1;
    while (true) {
        while (items[low] < pivot) low += 1;
        while (items[high] > pivot) high -= 1;
        if (low >= high) break;
        std.mem.swap(i32, &items[low], &items[high]);
        low += 1;
        high -= 1;
    }
    sort(items, start, low);
    sort(items, low, end);
}

pub fn main(init: std.process.Init) !void {
    const gpa = std.heap.smp_allocator;
    const items = try gpa.alloc(i32, 4000000);
    defer gpa.free(items);
    var state: u32 = 1;
    for (items) |*item| {
        state = state *% 1664525 +% 1013904223;
        item.* = @intCast(state / 256);
    }
    sort(items, 0, items.len);
    var output = std.Io.File.stdout().writerStreaming(init.io, &.{});
    try output.interface.print("{d} {d}\n", .{ items[0], items[2000000] });
}
