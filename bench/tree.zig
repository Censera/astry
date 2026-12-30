const std = @import("std");

const Node = struct {
    value: u32,
    children: std.ArrayList(Node),
};

fn grow(gpa: std.mem.Allocator, depth: u32, state: *u32) !Node {
    state.* = state.* *% 1664525 +% 1013904223;
    var node: Node = .{ .value = state.* / 65536, .children = .empty };
    if (depth > 0) {
        for (0..node.value % 5 + 1) |_| {
            try node.children.append(gpa, try grow(gpa, depth - 1, state));
        }
    }
    return node;
}

fn sum(node: *const Node) u64 {
    var total: u64 = node.value;
    for (node.children.items) |*child| total += sum(child);
    return total;
}

fn drop(gpa: std.mem.Allocator, node: *Node) void {
    for (node.children.items) |*child| drop(gpa, child);
    node.children.deinit(gpa);
}

pub fn main(init: std.process.Init) !void {
    const gpa = std.heap.smp_allocator;
    var state: u32 = 1;
    var total: u64 = 0;
    for (0..200) |_| {
        var tree = try grow(gpa, 9, &state);
        defer drop(gpa, &tree);
        total += sum(&tree);
    }
    var output = std.Io.File.stdout().writerStreaming(init.io, &.{});
    try output.interface.print("{d}\n", .{total});
}
