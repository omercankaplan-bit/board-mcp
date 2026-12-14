import sys
from pathlib import Path

import pytest

from board_mcp import server, sketches
from board_mcp.cli import BoardError


def test_cwd_default_and_no_overwrite(workspace, monkeypatch):
    monkeypatch.delenv("BOARD_MCP_ROOT")
    monkeypatch.chdir(workspace)
    result = server.create_sketch("Blink", "// Ömer\n")
    assert Path(result["file"]) == workspace.resolve() / "Blink" / "Blink.ino"
    with pytest.raises(BoardError, match="exists"):
        server.create_sketch("Blink", "replacement")
    assert Path(result["file"]).read_text(encoding="utf-8") == "// Ömer\n"


@pytest.mark.parametrize("name", ["", "..", "../Bad", "a/b", r"a\b", "CON", "LPT1", "-f", "a" * 64])
def test_bad_name(name):
    with pytest.raises(BoardError):
        server.create_sketch(name, "hello")


def test_path_guard(workspace, monkeypatch):
    allowed = workspace / "allowed"
    allowed.mkdir()
    outside = server.create_sketch("Other", "outside")["sketch_path"]
    monkeypatch.setenv("BOARD_MCP_ROOT", str(allowed))
    for name in ("../Other", outside, "Missing", ""):
        with pytest.raises(BoardError):
            sketches.sketch_dir(name)
    server.create_sketch("Safe", "inside")
    for link in (allowed / "Safe" / "lib", allowed / "escape"):
        if sys.platform == "win32":
            # Junctions exercise reparse-point handling without elevated privileges.
            import _winapi

            _winapi.CreateJunction(outside, str(link))
        else:
            link.symlink_to(outside, target_is_directory=True)
    for name in ("Safe", "escape"):
        with pytest.raises(BoardError):
            sketches.sketch_dir(name)
