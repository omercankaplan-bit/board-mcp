import asyncio
import os
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


def test_stdio_session(workspace):
    async def exercise():
        params = StdioServerParameters(
            command=sys.executable,
            args=["-I", "-c", "from board_mcp.server import main; main()"],
            env={
                "BOARD_MCP_ROOT": str(workspace),
                "BOARD_MCP_ARDUINO_CLI": os.fspath(workspace / "missing-cli"),
            },
        )
        async with (
            asyncio.timeout(30),
            stdio_client(params) as (reader, writer),
            ClientSession(reader, writer) as session,
        ):
            await session.initialize()
            tools = await session.list_tools()
            assert {tool.name for tool in tools.tools} == {
                "list_boards",
                "install_core",
                "search_cores",
                "install_library",
                "search_libraries",
                "compile_sketch",
                "upload_sketch",
                "serial_read",
                "serial_write",
                "create_sketch",
            }
            result = await session.call_tool("create_sketch", {"name": "Demo", "code": "// hello"})
            assert not result.isError
            assert (workspace / "Demo" / "Demo.ino").read_bytes() == b"// hello"
            failure = await session.call_tool("list_boards", {})
            assert failure.isError
            assert "BOARD_MCP_ARDUINO_CLI" in failure.content[0].text
            invalid = await session.call_tool("serial_read", {"port": "COM1", "duration": 60})
            assert invalid.isError

    asyncio.run(exercise())
