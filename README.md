# board-mcp

[![CI](https://github.com/omercankaplan-bit/board-mcp/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/omercankaplan-bit/board-mcp/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Let Claude Code, Codex and Cursor build Arduino sketches, flash boards and read serial output through a local MCP server.

Works with Arduino, ESP32 and RP2040 boards supported by your installed
[Arduino CLI](https://docs.arduino.cc/arduino-cli/) platforms. Uses Python 3.11+,
the official [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)
and pySerial. Communication with your client runs over stdio.

## Try it

After [setup](#setup), ask your agent to do a first build without touching a device.

> Create a sketch called HelloBoard that prints "ready" once per second at 9600 baud.
> Compile it for arduino:avr:uno. Show me the memory use and report any errors with
> file and line numbers. Stop before uploading.

The equivalent MCP tool calls use these arguments.

```json
[
  {
    "name": "create_sketch",
    "arguments": {
      "name": "HelloBoard",
      "code": "void setup() { Serial.begin(9600); }\nvoid loop() { Serial.println(\"ready\"); delay(1000); }\n"
    }
  },
  {
    "name": "compile_sketch",
    "arguments": { "fqbn": "arduino:avr:uno", "sketch_path": "HelloBoard" }
  }
]
```

Check `success` before proceeding. A successful AVR build typically reports
program storage under `memory.text` and RAM under `memory.data`, both in bytes.
On failure, inspect `errors`, `error` and the tail of the compiler `log`.

To try the hardware step, run `list_boards` and verify the port and board model.
Review the sketch, then explicitly authorize `upload_sketch` with the same FQBN
and sketch path plus the selected port. Call `serial_read` at 9600 baud for
five seconds to look for `ready`. Opening a serial port can reset some boards.

See [`examples/`](examples/README.md) for ready-to-compile ESP32, Arduino Uno,
and RP2040 sketches with sample agent prompts.

## Setup

1. Install [Arduino CLI](https://docs.arduino.cc/arduino-cli/installation/)
   and [uv](https://docs.astral.sh/uv/getting-started/installation/). Check that
   `arduino-cli version` works from the account running the MCP client.
2. Prepare the package indexes and install the platform for your target. For an Uno,
   run the commands below. No USB connection is needed to compile.
3. Create a dedicated sketch directory and set `BOARD_MCP_ROOT` in the client
   environment. Use an absolute path. Configure one of the clients below.

```sh
arduino-cli core update-index
arduino-cli lib update-index
arduino-cli core install arduino:avr
```

For ESP32 and RP2040, add any required board manager URL using your board vendor's
instructions, update the core index, then use `search_cores` and `install_core`.
Use `arduino-cli board listall` to find the exact fully qualified board name (FQBN).
Different cores can support the same chip with different FQBNs.

### Run from GitHub

With Git installed, run:

```sh
uvx --from git+https://github.com/omercankaplan-bit/board-mcp board-mcp
```

PyPI release coming. The client examples below use GitHub directly.

### Run from a checkout

For local development, run these commands in the repository:

```sh
uv sync --locked
uv run board-mcp --help
uv run board-mcp
```

The last command waits for MCP messages. For a client, use the absolute path to
`.venv/bin/board-mcp` (Windows: `.venv\Scripts\board-mcp.exe`) as the executable
and pass no arguments. Alternatively use `uv --directory /absolute/path/to/board-mcp run board-mcp`
with an explicit `BOARD_MCP_ROOT`.

### Registry metadata

This repository includes [`server.json`](server.json) for the official
[MCP Registry](https://registry.modelcontextprotocol.io/) (`io.github.omercankaplan-bit/board-mcp`,
PyPI package `board-mcp`), as well as [`glama.json`](glama.json) and a
[`Dockerfile`](Dockerfile) for containerized stdio inspection.

### Claude Code

Run from your project directory. The second example sets an explicit sketch root.
Choose one registration.

```sh
claude mcp add board-mcp -- uvx --from git+https://github.com/omercankaplan-bit/board-mcp board-mcp
claude mcp add --env BOARD_MCP_ROOT=/absolute/path/to/sketches board-mcp -- uvx --from git+https://github.com/omercankaplan-bit/board-mcp board-mcp
```

See [Claude Code MCP configuration](https://code.claude.com/docs/en/mcp).

### Codex

Add to `~/.codex/config.toml` for the [Codex CLI](https://developers.openai.com/codex/mcp/).

```toml
[mcp_servers.board-mcp]
command = "uvx"
args = ["--from", "git+https://github.com/omercankaplan-bit/board-mcp", "board-mcp"]
tool_timeout_sec = 660

[mcp_servers.board-mcp.env]
BOARD_MCP_ROOT = "/absolute/path/to/sketches"
```

### Cursor

Add to [Cursor's MCP configuration](https://cursor.com/docs/context/mcp)
in `.cursor/mcp.json` for this project or `~/.cursor/mcp.json` globally.

```json
{
  "mcpServers": {
    "board-mcp": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/omercankaplan-bit/board-mcp", "board-mcp"],
      "env": { "BOARD_MCP_ROOT": "/absolute/path/to/sketches" }
    }
  }
}
```

Use forward slashes in Windows config paths, e.g. `C:/Users/you/Sketches`.
Restart the client after changing its environment.

## Tools

| Tool | Arguments | Result or effect |
| --- | --- | --- |
| `list_boards` | none | Detected ports with matching boards, including unknown devices |
| `search_cores` | `query`, `limit=20` | Board packages with latest and installed versions when available |
| `install_core` | `core` | Installs a platform such as `arduino:avr` or `arduino:avr@1.8.6` |
| `search_libraries` | `query`, `limit=20` | Library matches, e.g. `name=Servo` |
| `install_library` | `library` | Installs an indexed library by name, optionally with `@version` |
| `create_sketch` | `name`, `code` | Creates `name/name.ino` in the root and refuses overwrites |
| `compile_sketch` | `fqbn`, `sketch_path` | Success, errors, warnings, memory usage and compiler log |
| `upload_sketch` | `port`, `fqbn`, `sketch_path` | Rebuilds in a temporary directory and flashes only on success |
| `serial_read` | `port`, `baud=9600`, `duration=2`, `max_bytes=4096`, `stop_at_newline=false` | UTF-8 text, byte count and whether the byte limit was reached |
| `serial_write` | `port`, `data`, `baud=9600` | Writes exact UTF-8 text, returns byte count. Include any newline yourself |

Searches return at most 100 matches. Each serial call opens and closes its own
local port (e.g. `COM3`, `/dev/ttyACM0`, `/dev/cu.usbmodem101`). Reads stop
at the first limit, up to 30 seconds or 65,536 bytes. Writes accept up to
65,536 bytes. A worker timeout allows five extra seconds for setup and cleanup.
Invalid incoming UTF-8 is replaced. Use baud rates from 1 to 4,000,000 supported
by your device.

For a single `Serial.println()` response, set `stop_at_newline=true`. The read
returns as soon as it receives LF and keeps the line ending (LF or CRLF).
If the time or byte limit comes first, you get the partial line.

## Configuration and safety

| Environment variable | Default | Purpose |
| --- | --- | --- |
| `BOARD_MCP_ROOT` | Server working directory | Existing directory for sketch creation, compilation and uploads |
| `BOARD_MCP_ARDUINO_CLI` | `arduino-cli` on PATH | Executable path without arguments |

A sketch path may be a folder or its same-named main `.ino`, relative to the root
or absolute within it. Parent traversal and linked entries inside sketches are
rejected. Use a dedicated directory with trusted source files. The compiler can
still use external headers, recipes and libraries. Install tools change your
Arduino environment. Uploading overwrites firmware. Keep client approval prompts
enabled and review every device action. See [SECURITY.md](SECURITY.md).

## Troubleshooting

- **CLI missing** — Set `BOARD_MCP_ARDUINO_CLI` to the full executable path.
  Desktop clients can inherit a different PATH from your terminal.
- **No boards or ambiguous matches** — Try a data-capable USB cable, check the
  USB driver and compare with `arduino-cli board list --format json`. Confirm
  the FQBN manually if multiple models match.
- **Platform or library missing** — Refresh the indexes, verify vendor URLs and
  check that the client uses the same CLI configuration as your shell.
- **Port busy or access denied** — Close other serial monitors. Check the local
  device permissions and reconnect the board. Match the baud rate in the sketch.
- **Timeout** — The CLI budget is 45 seconds for discovery/search, 300 for
  compilation or library installation, 600 for core installation and 180 for
  flashing after a fresh build. Allow enough time in the client for the full call.
- **No package found** — Check that Git is on your PATH and the command includes the full `--from git+...` argument.

## Contributing

Run `uv sync --locked`, `uv run ruff check .` and `uv run pytest`.
The test suite requires no hardware. See [CONTRIBUTING.md](CONTRIBUTING.md)
and the [changelog](CHANGELOG.md).

## License

[MIT](LICENSE) © Ömer Can Kaplan
