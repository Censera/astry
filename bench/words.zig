const std = @import("std");

const slot_count = 65536;

const Words = struct {
    slots: []usize,
    names: std.ArrayList([]u8),
    counts: std.ArrayList(i32),
};

fn slotOf(words: *const Words, name: []const u8) usize {
    var hash: u32 = 2166136261;
    for (name) |letter| hash = (hash ^ letter) *% 16777619;
    var slot: usize = hash % slot_count;
    while (true) {
        const at = words.slots[slot];
        if (at == 0 or std.mem.eql(u8, words.names.items[at - 1], name)) return slot;
        slot = (slot + 1) % slot_count;
    }
}

fn add(gpa: std.mem.Allocator, words: *Words, name: []u8) !void {
    const slot = slotOf(words, name);
    const at = words.slots[slot];
    if (at > 0) {
        words.counts.items[at - 1] += 1;
        gpa.free(name);
    } else {
        try words.names.append(gpa, name);
        try words.counts.append(gpa, 1);
        words.slots[slot] = words.names.items.len;
    }
}

pub fn main(init: std.process.Init) !void {
    const gpa = std.heap.smp_allocator;
    var text: std.ArrayList(u8) = .empty;
    defer text.deinit(gpa);
    var state: u32 = 1;
    for (0..2000000) |_| {
        state = state *% 1664525 +% 1013904223;
        var number = state / 65536 % 30000;
        while (true) {
            try text.append(gpa, @intCast(number % 26 + 97));
            number /= 26;
            if (number == 0) break;
        }
        try text.append(gpa, ' ');
    }
    const slots = try gpa.alloc(usize, slot_count);
    @memset(slots, 0);
    var words: Words = .{ .slots = slots, .names = .empty, .counts = .empty };
    defer {
        for (words.names.items) |name| gpa.free(name);
        words.names.deinit(gpa);
        words.counts.deinit(gpa);
        gpa.free(slots);
    }
    for (0..5) |_| {
        var letters: std.ArrayList(u8) = .empty;
        defer letters.deinit(gpa);
        for (text.items) |letter| {
            if (letter == ' ') {
                try add(gpa, &words, try gpa.dupe(u8, letters.items));
                letters.clearRetainingCapacity();
            } else {
                try letters.append(gpa, letter);
            }
        }
    }
    var best: usize = 0;
    for (words.counts.items, 0..) |count, i| {
        if (count > words.counts.items[best]) best = i;
    }
    var output = std.Io.File.stdout().writerStreaming(init.io, &.{});
    try output.interface.print("{d} {s} {d}\n", .{
        words.names.items.len, words.names.items[best], words.counts.items[best],
    });
}
