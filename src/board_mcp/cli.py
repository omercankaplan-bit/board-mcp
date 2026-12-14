"""Arduino CLI transport and compact, version-tolerant result formats."""

import json
import os
import re
import subprocess
from typing import Any

INSTALL_URL = "https://docs.arduino.cc/arduino-cli/installation/"
Result = dict[str, Any]


class BoardError(Exception):
    """An actionable tool error safe to report to the MCP client."""


def run_cli(*args: str, timeout: int = 45) -> Result:
    exe = os.environ.get("BOARD_MCP_ARDUINO_CLI") or "arduino-cli"

    def invoke(*flags: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [exe, *args, *flags],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )

    try:
        proc = invoke("--format", "json")
        # Only retry a parser rejection, never a failed installation or flash.
        if proc.returncode and proc.stderr.lower().removeprefix("error: ").startswith(
            "unknown flag: --format"
        ):
            proc = invoke("--json")
    except FileNotFoundError as exc:
        raise BoardError(
            f"arduino-cli not found ({exe}). Install it from {INSTALL_URL} "
            "or set BOARD_MCP_ARDUINO_CLI to its executable."
        ) from exc
    except subprocess.TimeoutExpired as exc:
        raise BoardError(f"arduino-cli {args[0]} timed out after {timeout}s.") from exc
    except OSError as exc:
        raise BoardError(f"Cannot run arduino-cli: {exc}") from exc

    out, err = proc.stdout.strip(), proc.stderr.strip()
    try:
        result = json.loads(out) if out else {}
    except json.JSONDecodeError as exc:
        raise BoardError(f"Invalid JSON from arduino-cli: {(err or out)[-2000:]}") from exc
    if isinstance(result, list):
        result = {"items": result}
    if not isinstance(result, dict):
        raise BoardError("Unexpected JSON from arduino-cli: expected an object or array.")
    if proc.returncode or result.get("error") or result.get("success") is False:
        detail = result.get("error") or err or out or f"exit status {proc.returncode}"
        if args[0] == "compile" and ("compiler_err" in result or "builder_result" in result):
            result.update(success=False, error=str(detail)[-2000:])
        else:
            raise BoardError(f"arduino-cli {args[0]}: {str(detail)[-2000:]}")
    if not out and args[0] != "upload" and args[1:2] != ("install",):
        raise BoardError("Empty JSON response from arduino-cli.")
    return result


def argument(value: str, field: str) -> str:
    value = value.strip()
    if not value or value.startswith("-") or not value.isprintable():
        raise BoardError(f"Invalid {field}: expected a nonempty value, not an option.")
    return value


def search(kind: str, query: str, limit: int) -> Result:
    data = run_cli(kind, "search", argument(query, "query"))
    key = "platforms" if kind == "core" else "libraries"
    items = data.get(key) or data.get("items") or []
    matches = []
    for item in items[:limit]:
        latest = item.get("latest") or {}
        version = item.get("latest_version") or latest.get("version") or item.get("version")
        release = (item.get("releases") or {}).get(version, latest)
        matches.append(
            {
                "id": item.get("id") or item.get("name"),
                "name": item.get("name") or release.get("name"),
                "version": version,
                "installed_version": item.get("installed_version"),
                "description": release.get("sentence"),
            }
        )
    return {"total": len(items), "matches": matches}


_DIAGNOSTIC = re.compile(
    r"^(.+?):(\d+)(?::(\d+))?:\s*(fatal error|error|warning|note):\s*(.*)$", re.M
)
_MEMORY = re.compile(r"^(Sketch uses|Global variables use) (\d+) bytes.*?Maximum is (\d+)", re.M)


def build_report(data: Result) -> Result:
    builder = data.get("builder_result") or {}
    out = data.get("compiler_out") or ""
    err = data.get("compiler_err") or ""
    diagnostics = [
        {
            "file": d.get("file"),
            "line": d.get("line"),
            "column": d.get("column"),
            "severity": d.get("severity", "error").lower(),
            "message": d.get("message", ""),
        }
        for d in builder.get("diagnostics") or []
    ]
    if not diagnostics:
        diagnostics = [
            {
                "file": path.strip(),
                "line": int(line),
                "column": int(column) if column else None,
                "severity": level,
                "message": message.strip(),
            }
            for path, line, column, level, message in _DIAGNOSTIC.findall(err)
        ]
    memory = {}
    for section in builder.get("executable_sections_size") or []:
        memory[section["name"]] = {"used": section["size"], "max": section.get("max_size")}
    if not memory:
        for prefix, used, maximum in _MEMORY.findall(out + "\n" + err):
            key = "text" if prefix == "Sketch uses" else "data"
            memory[key] = {"used": int(used), "max": int(maximum)}
    if not isinstance(data.get("success"), bool):
        raise BoardError("Missing or invalid build success flag from arduino-cli.")
    errors = [d for d in diagnostics if "error" in d["severity"]]
    return {
        "success": data["success"] and not errors,
        "error": data.get("error"),
        "errors": errors[:100],
        "warnings": [d for d in diagnostics if d["severity"] == "warning"][:100],
        "memory": memory,
        "log": (err or out)[-4000:],
    }
