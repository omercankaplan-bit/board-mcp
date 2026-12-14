import subprocess
from pathlib import Path

import pytest

from board_mcp import server
from board_mcp.cli import BoardError

UNO = "arduino:avr:uno"


def test_json_flag_compatibility(monkeypatch):
    def run(args, **kwargs):
        if "--format" in args:
            return subprocess.CompletedProcess(args, 1, "", "Error: unknown flag: --format\n")
        assert args[-1] == "--json"
        return subprocess.CompletedProcess(args, 0, '{"detected_ports":[]}', "")

    monkeypatch.setattr(subprocess, "run", run)
    assert not server.list_boards()["boards"]


@pytest.mark.parametrize("result", [{"success": "false"}, {"builder_result": {}}])
def test_upload_requires_explicit_build_success(cli, monkeypatch, result):
    monkeypatch.setattr(server.serial_io, "local_port", lambda p: p)
    server.create_sketch("Test", "void setup(){}")
    calls = cli(result)
    with pytest.raises(BoardError, match="success flag"):
        server.upload_sketch("COM3", UNO, "Test")
    assert len(calls) == 1


def test_boards(cli, monkeypatch):
    monkeypatch.setenv("BOARD_MCP_ARDUINO_CLI", "Program Files/arduino-cli.exe")
    boards = [{"port": {"address": "COM3"}, "matching_boards": [{"fqbn": UNO}]}, {"port": {}}]
    calls = cli({"detected_ports": boards})
    assert server.list_boards() == {"boards": boards}
    assert calls == [["Program Files/arduino-cli.exe", "board", "list", "--format", "json"]]
    cli([])
    assert server.list_boards() == {"boards": []}


@pytest.mark.parametrize(
    ("body", "status", "stderr", "message"),
    [
        (FileNotFoundError(), 0, "", "BOARD_MCP_ARDUINO_CLI"),
        (PermissionError(), 0, "", "Cannot run"),
        (subprocess.TimeoutExpired("arduino-cli", 45), 0, "", "timed out"),
        ("broken", 0, "", "Invalid JSON"),
        ("null", 0, "", "Unexpected JSON"),
        ("", 0, "", "Empty JSON"),
        ("", 1, "device busy", "device busy"),
        ({"error": "index not found"}, 1, "", "index not found"),
    ],
)
def test_failures(cli, body, status, stderr, message):
    cli(body, status, stderr)
    with pytest.raises(BoardError, match=message):
        server.list_boards()


def test_cores(cli):
    calls = cli(
        {
            "platforms": [
                {
                    "id": "arduino:avr",
                    "latest_version": "1.8.7",
                    "installed_version": "1.8.6",
                    "releases": {"1.8.7": {"name": "Arduino AVR Boards"}},
                },
                {"id": "misc:avr"},
            ]
        }
    )
    data = server.search_cores("avr", limit=1)
    assert data["total"] == 2
    assert [row["name"] for row in data["matches"]] == ["Arduino AVR Boards"]
    assert data["matches"][0]["installed_version"] == "1.8.6"
    cli()
    assert server.install_core("arduino:avr@1.8.7")["installed"] == "arduino:avr@1.8.7"
    assert calls[1][1:4] == ["core", "install", "arduino:avr@1.8.7"]


def test_libraries(cli):
    calls = cli(
        {
            "libraries": [
                {
                    "name": "Adafruit GFX Library",
                    "latest": {"version": "1.2.3", "sentence": "Graphics"},
                }
            ]
        }
    )
    match = server.search_libraries("GFX")["matches"][0]
    assert match["version"] == "1.2.3"
    assert match["description"] == "Graphics"
    cli({"success": True})
    server.install_library("Adafruit GFX Library@1.2.3")
    assert calls[1][1:4] == ["lib", "install", "Adafruit GFX Library@1.2.3"]


@pytest.mark.parametrize(
    ("tool", "value"),
    [
        (server.install_core, "--additional-urls=evil"),
        (server.search_libraries, "--help"),
        (server.install_library, "--git-url"),
        (server.install_library, "https://example.com/lib.zip"),
        (server.search_cores, " "),
    ],
)
def test_reject_options(cli, tool, value):
    with pytest.raises(BoardError):
        tool(value)


def test_memory(cli):
    path = server.create_sketch("Hello", "void setup(){} void loop(){}")
    calls = cli(
        {
            "success": True,
            "builder_result": {
                "executable_sections_size": [
                    {"name": "text", "size": 444, "max_size": 32256},
                    {"name": "data", "size": 9, "max_size": 2048},
                ]
            },
        }
    )
    report = server.compile_sketch(UNO, path["file"])
    assert report["success"]
    assert report["memory"] == {
        "text": {"used": 444, "max": 32256},
        "data": {"used": 9, "max": 2048},
    }
    assert calls[0][1:-2] == ["compile", "--fqbn", UNO, path["sketch_path"]]


def test_structured_diagnostics(cli):
    server.create_sketch("Bad", "broken")
    cli(
        {
            "error": "build failed",
            "builder_result": {
                "diagnostics": [
                    {
                        "file": "Bad.ino",
                        "line": 1,
                        "column": 15,
                        "severity": "ERROR",
                        "message": "undeclared",
                    }
                ]
            },
        },
        1,
    )
    result = server.compile_sketch(UNO, "Bad")
    assert not result["success"]
    assert result["errors"] == [
        {"file": "Bad.ino", "line": 1, "column": 15, "severity": "error", "message": "undeclared"}
    ]


def test_fallback_diagnostics(cli):
    server.create_sketch("Bad", "broken")
    cli(
        {
            "success": False,
            "error": "exit status 1",
            "compiler_err": "C:\\Sketch\\Bad.ino:15:4: fatal error: missing header\n"
            "/tmp/Bad.ino:2: warning: unused\n",
            "compiler_out": "Sketch uses 123 bytes (2%). Maximum is 6550 bytes.\n"
            "Global variables use 4 bytes (1%). Maximum is 400 bytes.",
        },
        1,
    )
    report = server.compile_sketch(UNO, "Bad")
    assert report["errors"] == [
        {
            "file": r"C:\Sketch\Bad.ino",
            "line": 15,
            "column": 4,
            "severity": "fatal error",
            "message": "missing header",
        }
    ]
    assert report["warnings"][0]["line"] == 2
    assert report["memory"]["data"] == {"used": 4, "max": 400}


@pytest.mark.parametrize("success", [True, False])
def test_upload_rebuilds_and_gates_on_success(cli, monkeypatch, success):
    monkeypatch.setattr(server.serial_io, "local_port", lambda p: p)
    server.create_sketch("Test", "void setup(){}")
    calls = cli({"success": success, "compiler_err": ""}, int(not success))
    cli()
    result = server.upload_sketch("COM3", UNO, "Test")
    assert result["uploaded"] is success
    build_path = calls[0][calls[0].index("--build-path") + 1]
    assert not Path(build_path).exists()
    assert len(calls) == 1 + int(success)
    if success:
        assert calls[1][1:8] == [
            "upload",
            "--port",
            "COM3",
            "--fqbn",
            UNO,
            "--input-dir",
            build_path,
        ]
