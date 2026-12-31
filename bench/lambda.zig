const std = @import("std");

const Function = struct {
    code: *const fn (values: *anyopaque, x: u32) u32,
    values: *anyopaque,
};

fn change(items: []u32, step: Function) void {
    for (items) |*item| item.* = step.code(step.values, item.*);
}

fn add(values: *anyopaque, x: u32) u32 {
    const amount: *u32 = @ptrCast(@alignCast(values));
    return x +% amount.*;
}

fn mix(values: *anyopaque, x: u32) u32 {
    const amount: *u32 = @ptrCast(@alignCast(values));
    return x ^ amount.*;
}

fn halve(values: *anyopaque, x: u32) u32 {
    const calls: *u64 = @ptrCast(@alignCast(values));
    calls.* += 1;
    return x >> 1;
}

pub fn main(init: std.process.Init) !void {
    const gpa = std.heap.smp_allocator;
    const amounts = [_]u32{ 7, 1234567, 99, 7654321 };
    var kept: [4]*u32 = undefined;
    for (&kept, amounts) |*next, amount| {
        next.* = try gpa.create(u32);
        next.*.* = amount;
    }
    defer for (kept) |next| gpa.destroy(next);
    const steps = [_]Function{
        .{ .code = add, .values = kept[0] },
        .{ .code = mix, .values = kept[1] },
        .{ .code = add, .values = kept[2] },
        .{ .code = mix, .values = kept[3] },
    };
    const items = try gpa.alloc(u32, 1000);
    defer gpa.free(items);
    for (items, 0..) |*item, i| item.* = @intCast(i);
    var calls: u64 = 0;
    for (0..200000) |round| {
        change(items, steps[round % 4]);
        if (round % 2 == 0) change(items, .{ .code = halve, .values = &calls });
    }
    var output = std.Io.File.stdout().writerStreaming(init.io, &.{});
    try output.interface.print("{d} {d}\n", .{ calls, items[7] });
}
