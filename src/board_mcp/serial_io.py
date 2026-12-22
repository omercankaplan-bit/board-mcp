"""Short-lived serial transactions, with a parent-side deadline even for open/close."""

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import serial

from .cli import BoardError, Result

MAX_BYTES = 65536
MAX_SECONDS = 30


def local_port(port: str) -> str:
    if os.name == "nt" and re.fullmatch(r"COM[1-9]\d*", port, re.I | re.ASCII):
        return port.upper()
    if os.name != "nt" and port.startswith("/dev/"):
        device = Path(port).resolve()
        if (
            re.fullmatch(r"/dev/(?:tty|cu\.|rfcomm)[\w.-]+", str(device))
            and device.is_char_device()
        ):
            return str(device)
    raise BoardError("Expected a local serial port such as COM3 or /dev/ttyACM0.")


def transact(
    port: str,
    baud: int,
    *,
    seconds: float = 0,
    max_bytes: int = 0,
    data: str | None = None,
    stop_at_newline: bool = False,
) -> Result:
    if not 1 <= baud <= 4000000:
        raise BoardError("Invalid baud rate.")
    if data is None and (not 0 < seconds <= MAX_SECONDS or not 1 <= max_bytes <= MAX_BYTES):
        raise BoardError("Invalid read duration or byte limit.")
    request = dict(
        port=local_port(port),
        baud=baud,
        seconds=seconds,
        max_bytes=max_bytes,
        data=data,
        stop_at_newline=stop_at_newline,
    )
    if data is not None and not 1 <= len(data.encode()) <= MAX_BYTES:
        raise BoardError(f"Write between 1 and {MAX_BYTES} UTF-8 bytes.")
    # Some OS drivers can block outside pySerial's read/write timeout (e.g. open).
    try:
        result = subprocess.run(
            [sys.executable, "-I", "-m", "board_mcp.serial_io"],
            input=json.dumps(request),
            capture_output=True,
            encoding="utf-8",
            timeout=seconds + 5,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise BoardError(
            f"Serial operation timed out on {port}. Check the port and driver."
        ) from exc
    if result.returncode:
        raise BoardError(f"Serial operation failed on {port}: {result.stderr.strip()[-500:]}")
    return json.loads(result.stdout)


def _exchange(
    port: str,
    baud: int,
    seconds: float,
    max_bytes: int,
    data: str | None,
    stop_at_newline: bool = False,
) -> Result:
    with serial.Serial(port, baud, timeout=0.1, write_timeout=2) as device:
        if data is not None:
            payload = data.encode()
            count = device.write(payload)
            if count != len(payload):
                raise serial.SerialException(f"Only wrote {count} of {len(payload)} bytes")
            return {"bytes_written": count}
        deadline = time.monotonic() + seconds
        buf = bytearray()
        while len(buf) < max_bytes:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            timeout = min(0.1, remaining)
            if device.timeout != timeout:
                device.timeout = timeout
            # A larger read could block past the newline and consume the next line.
            buf.extend(device.read(1 if stop_at_newline else min(4096, max_bytes - len(buf))))
            if stop_at_newline and buf.endswith(b"\n"):
                break
        return {
            "text": buf.decode(errors="replace"),
            "bytes_read": len(buf),
            "limit_reached": len(buf) == max_bytes,
        }


if __name__ == "__main__":
    try:
        print(json.dumps(_exchange(**json.load(sys.stdin))))
    except (serial.SerialException, OSError, ValueError) as exc:
        sys.exit(str(exc))
