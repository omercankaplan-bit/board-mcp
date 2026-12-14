import json
import subprocess

import pytest


@pytest.fixture(autouse=True)
def workspace(tmp_path, monkeypatch):
    monkeypatch.setenv("BOARD_MCP_ROOT", str(tmp_path))
    monkeypatch.delenv("BOARD_MCP_ARDUINO_CLI", raising=False)
    return tmp_path


@pytest.fixture
def cli(monkeypatch):
    """Queue CLI output without running real programs or touching hardware."""
    calls = []
    responses = []

    def enqueue(body="", status=0, stderr=""):
        responses.append((body, status, stderr))
        return calls

    def run(args, **kwargs):
        calls.append(args)
        assert kwargs["timeout"] > 0
        assert not kwargs.get("shell")
        assert args[-2:] == ["--format", "json"]
        body, status, stderr = responses.pop(0)
        if isinstance(body, Exception):
            raise body
        out = body if isinstance(body, str) else json.dumps(body)
        return subprocess.CompletedProcess(args, status, out, stderr)

    monkeypatch.setattr(subprocess, "run", run)
    return enqueue
