"""Resolve sketch directories without allowing project-local link escapes."""

import os
import re
import stat
from pathlib import Path

from .cli import BoardError


def root() -> Path:
    path = Path(os.environ.get("BOARD_MCP_ROOT") or Path.cwd()).expanduser().resolve()
    if not path.is_dir():
        raise BoardError(f"BOARD_MCP_ROOT must be an existing directory: {path}")
    return path


def sketch_dir(sketch_path: str) -> Path:
    base = root()
    user_path = Path(sketch_path)
    if not sketch_path.strip() or ".." in user_path.parts:
        raise BoardError("Use a sketch path under BOARD_MCP_ROOT without '..'.")
    if os.name == "nt" and any(":" in p for p in user_path.parts if p != user_path.anchor):
        raise BoardError("Alternate data streams are not allowed.")
    path = (base / user_path).resolve()
    if not path.is_relative_to(base):
        raise BoardError("Sketch path escapes BOARD_MCP_ROOT.")
    if path.is_file() and path.name == path.parent.name + ".ino":
        path = path.parent
    if not path.is_dir() or not path.is_relative_to(base):
        raise BoardError("Expected an existing sketch folder or its matching .ino file.")

    # CLI also consumes included source files and local libraries below the sketch.
    def check_tree(folder: Path) -> None:
        for child in folder.iterdir():
            info = child.lstat()
            if stat.S_ISLNK(info.st_mode) or (
                getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            ):
                raise BoardError(f"Linked sketch entries are not allowed: {child}")
            if stat.S_ISDIR(info.st_mode):
                check_tree(child)
            elif not stat.S_ISREG(info.st_mode):
                raise BoardError(f"Expected a regular sketch file: {child}")

    if not (path / f"{path.name}.ino").is_file():
        raise BoardError(f"Missing main sketch file: {path.name}.ino")
    check_tree(path)
    return path


def create(name: str, code: str) -> dict[str, str]:
    if not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_-]{0,62}", name) or re.fullmatch(
        r"CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9]", name, re.I
    ):
        raise BoardError("Invalid sketch name. Use 1-63 letters, digits, underscores or hyphens.")
    if not code.strip():
        raise BoardError("Sketch code is empty.")
    folder = root() / name
    try:
        folder.mkdir()
    except FileExistsError as exc:
        raise BoardError(f"Sketch already exists: {folder}") from exc
    target = folder / f"{name}.ino"
    with target.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(code)
    return {"sketch_path": str(folder), "file": str(target)}
