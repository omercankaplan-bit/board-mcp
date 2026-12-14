# Examples

Ready-to-compile Arduino sketches for testing `board-mcp` with an AI agent.

| Sketch | Typical FQBN | Baud | What it does |
| --- | --- | --- | --- |
| [`esp32-blink`](esp32-blink/esp32-blink.ino) | `esp32:esp32:esp32` | `115200` | Blinks `LED_BUILTIN` (GPIO 2 fallback) and logs ON/OFF |
| [`uno-serial-echo`](uno-serial-echo/uno-serial-echo.ino) | `arduino:avr:uno` | `9600` | Prints a ready banner and echoes each newline-terminated line |
| [`rp2040-blink`](rp2040-blink/rp2040-blink.ino) | `rp2040:rp2040:rpipico` or `arduino:mbed_rp2040:pico` | `115200` | Blinks `LED_BUILTIN` (GPIO 25 fallback) and logs ON/OFF |

Set `BOARD_MCP_ROOT` to the absolute path of this `examples/` folder (or copy a sketch folder into your own `BOARD_MCP_ROOT` workspace) before trying the prompts below.

## Example agent prompts

### 1. Compile an Arduino Uno sketch without hardware

> Compile `uno-serial-echo` for `arduino:avr:uno`. Report flash and RAM usage in bytes and any compiler warnings or errors. Do not upload.

Expected tools: `compile_sketch`.

### 2. Flash and test serial echo on an Arduino Uno

> List my connected boards and show me the detected port for the Arduino Uno. After I confirm the port, compile and upload `uno-serial-echo` to it. Then send `"ping\n"` at 9600 baud and read the serial response for 3 seconds.

Expected tools: `list_boards`, `upload_sketch`, `serial_write`, `serial_read`.

### 3. Build and verify ESP32 blink

> Check whether an ESP32 core is installed with `search_cores`. Compile `esp32-blink` for `esp32:esp32:esp32`. If it succeeds, ask me to confirm the port from `list_boards`, flash the board, and read 4 seconds of serial output at 115200 baud to confirm `esp32-blink: ON` and `OFF` messages.

Expected tools: `search_cores`, `compile_sketch`, `list_boards`, `upload_sketch`, `serial_read`.

### 4. Build and flash RP2040 blink

> Search installed RP2040 cores, confirm the exact FQBN for my Raspberry Pi Pico, and compile `rp2040-blink`. Stop and ask for confirmation before calling `upload_sketch`, then read serial output at 115200 baud for 3 seconds.

Expected tools: `search_cores`, `compile_sketch`, `list_boards`, `upload_sketch`, `serial_read`.

> Always verify the detected port and FQBN before approving `upload_sketch` or `serial_write`. Uploading replaces the firmware on the selected device.
