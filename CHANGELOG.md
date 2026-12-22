# Changelog

## 0.1.2 (Unreleased)

- Add `stop_at_newline` to `serial_read` so a single line can return before the timeout.

- Add `glama.json` and `Dockerfile` (with `arduino-cli` in `/usr/local/bin`) for Glama and containerized stdio builds.
- Add `server.json` for the official MCP Registry (`io.github.omercankaplan-bit/board-mcp`).
- Add `.github/workflows/release.yml` for tag-triggered PyPI releases using trusted publishing.
- Add `examples/` with `esp32-blink`, `uno-serial-echo`, and `rp2040-blink` sketches and an agent prompt guide.

## 0.1.0

Initial release.

- Discover connected boards and search or install Arduino cores and libraries.
- Create sketches in a configured workspace, report compiler diagnostics and memory
  usage, and rebuild before uploading firmware.
- Read and write UTF-8 serial data with byte limits and timeouts.
- Serve ten tools over MCP stdio, with setup examples for Claude Code, Codex and Cursor.
