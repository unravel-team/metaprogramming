const std = @import("std");
const version = @import("build_options").version;

const help =
    \\Usage: ziglang [--help | --version]
    \\
    \\A dependency-free Zig CLI starting point.
    \\
    \\Options:
    \\  -h, --help     Show this help and exit.
    \\  --version      Print the embedded version and exit.
    \\
;

const Command = enum { help, version };

fn parse(args: []const []const u8) error{InvalidArguments}!Command {
    if (args.len == 0) return .help;
    if (args.len != 1) return error.InvalidArguments;
    if (std.mem.eql(u8, args[0], "--version")) return .version;
    if (std.mem.eql(u8, args[0], "--help") or std.mem.eql(u8, args[0], "-h")) return .help;
    return error.InvalidArguments;
}

pub fn main(init: std.process.Init) !void {
    const args = try init.minimal.args.toSlice(init.arena.allocator());
    const command = parse(args[1..]) catch {
        var buffer: [1024]u8 = undefined;
        var stderr = std.Io.File.Writer.initStreaming(.stderr(), init.io, &buffer);
        try stderr.interface.writeAll("Invalid arguments.\n" ++ help);
        try stderr.interface.flush();
        std.process.exit(2);
    };
    var buffer: [1024]u8 = undefined;
    var stdout = std.Io.File.Writer.initStreaming(.stdout(), init.io, &buffer);
    try stdout.interface.writeAll(switch (command) {
        .help => help,
        .version => version ++ "\n",
    });
    try stdout.interface.flush();
}

test "CLI selects help by default and accepts only documented options" {
    try std.testing.expectEqual(Command.help, try parse(&.{}));
    for ([_][]const u8{ "--help", "-h" }) |arg| {
        try std.testing.expectEqual(Command.help, try parse(&.{arg}));
    }
    try std.testing.expectEqual(Command.version, try parse(&.{"--version"}));
    for ([_][]const u8{ "--unknown", "version", "" }) |arg| {
        try std.testing.expectError(error.InvalidArguments, parse(&.{arg}));
    }
    try std.testing.expectError(error.InvalidArguments, parse(&.{ "--version", "extra" }));
    try std.testing.expectError(error.InvalidArguments, parse(&.{ "--help", "--version" }));
}
