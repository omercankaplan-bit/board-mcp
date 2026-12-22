import json
import subprocess
from unittest.mock import MagicMock

import pytest
import serial

from board_mcp import serial_io, server
from board_mcp.cli import BoardError


@pytest.fixture
def device(monkeypatch):
    connection = MagicMock()
    monkeypatch.setattr(serial, "Serial", connection)
    return connection.return_value.__enter__.return_value


def test_read_byte_cap(device):
    device.read.side_effect = lambda n: b"x" * n
    assert serial_io._exchange("COM3", 9600, 1, 4100, None) == {
        "bytes_read": 4100,
        "text": "x" * 4100,
        "limit_reached": True,
    }
    assert device.read.call_count == 2


@pytest.mark.parametrize(
    ("stop", "cap", "expected"),
    [(True, 10, b"ok\r\n"), (True, 2, b"ok"), (False, 6, b"ok\r\n42")],
)
def test_read_line(device, stop, cap, expected):
    from io import BytesIO

    stream = BytesIO(b"ok\r\n42")
    device.read.side_effect = stream.read
    assert serial_io._exchange("COM3", 9600, 1, cap, None, stop) == {
        "text": expected.decode(),
        "bytes_read": len(expected),
        "limit_reached": len(expected) == cap,
    }
    assert stream.tell() == len(expected)


@pytest.mark.parametrize("stop", [True, False])
def test_read_deadline(device, monkeypatch, stop):
    ticks = iter([0, 0.09, 0.11])
    monkeypatch.setattr(serial_io.time, "monotonic", lambda: next(ticks))
    device.read.return_value = b"\xff"
    assert serial_io._exchange("COM3", 9600, 0.1, 99, None, stop)["text"] == "\ufffd"
    assert device.timeout == pytest.approx(0.01)


def test_write_utf8(device):
    device.write.return_value = 3
    assert serial_io._exchange("COM3", 9600, 0, 0, "Ö\n") == {"bytes_written": 3}
    device.write.assert_called_once_with("Ö\n".encode())
    device.write.return_value = 1
    with pytest.raises(serial.SerialException):
        serial_io._exchange("COM3", 9600, 0, 0, "Ö\n")


def test_serial_worker(monkeypatch):
    monkeypatch.setattr(serial_io, "local_port", lambda p: p)

    def run(args, **kwargs):
        request = json.loads(kwargs["input"])
        assert "-I" in args
        assert request["baud"] == 115200
        assert not kwargs.get("shell")
        if request["data"] is None:
            assert request["stop_at_newline"] is True
            assert kwargs["timeout"] == 6
            raise subprocess.TimeoutExpired(args, 6)
        return subprocess.CompletedProcess(args, 0, '{"bytes_written":1}', "")

    monkeypatch.setattr(subprocess, "run", run)
    with pytest.raises(BoardError, match="timed out"):
        server.serial_read("COM3", 115200, 1, stop_at_newline=True)
    assert server.serial_write("COM3", "x", 115200)["bytes_written"] == 1
    with pytest.raises(BoardError, match="UTF-8"):
        server.serial_write("COM3", "Ö" * 32769)


@pytest.mark.parametrize("port", ["--help", "socket://example.com:123", "/dev/mem", "file.txt"])
def test_invalid_ports(port):
    with pytest.raises(BoardError):
        serial_io.local_port(port)


@pytest.mark.parametrize(
    ("duration", "count"), [(31, 1), (0, 1), (1, 65537), (1, 0), (float("nan"), 1)]
)
def test_read_limits(duration, count):
    with pytest.raises(BoardError, match="Invalid read"):
        server.serial_read("COM3", 9600, duration, count)
