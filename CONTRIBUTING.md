# Contributing to board-mcp

Use Python 3.11 or later, Git and [uv](https://docs.astral.sh/uv/).
From the repository root, run these commands.

```sh
uv sync --locked
uv run ruff format .
uv run ruff check .
uv run pytest
uv run board-mcp --help
uv build
```

Tests use temporary roots and fake Arduino CLI responses. The protocol test starts
a real MCP stdio session with an intentionally missing CLI. No test should require
a connected board, network access after setup, or a global Arduino installation.

## Making a change

1. Describe the hardware workflow and scope in an issue or pull request. Use the
   [private reporting process](SECURITY.md) for security problems.
2. Keep tool names, descriptions, JSON results and limits consistent with the README.
   Reserve stdout for MCP. Put logs on stderr.
3. Include regression tests. For CLI changes, capture a small, sanitized example
   of the JSON and cover both success and failure. Exercise Windows paths when relevant.
4. Run the checks above and update the changelog. Commit changes to `uv.lock` when
   dependencies change. CI runs the suite on Linux, Windows and macOS.

For an optional hardware check, configure a disposable sketch root and follow
the README demo. Report the CLI version, FQBN, OS and exactly which steps you tested.
Only flash a device you control with firmware you have reviewed.
