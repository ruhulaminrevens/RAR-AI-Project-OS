"""Shared conservative path checks; trusted, single-writer worktree required."""
import os
from pathlib import Path
import stat


class Stop(Exception):
    pass


def linked(path):
    try:
        s = path.lstat()
    except FileNotFoundError:
        return False
    return stat.S_ISLNK(s.st_mode) or bool(getattr(s, "st_file_attributes", 0) & 0x400)


def safe_path(root, rel, directory=False):
    root = Path(root)
    raw = str(rel)
    # Path objects on Windows use native separators; reject foreign syntax on POSIX.
    if os.name == "nt" and isinstance(rel, Path):
        raw = rel.as_posix()
    if "\\" in raw or ":" in raw or "\x00" in raw:
        raise Stop("Unsafe relative path")
    if raw == "." and directory:
        parts = []
    else:
        parts = raw.split("/")
        if not parts or any(not p or p in (".", "..") or p.casefold() == ".git"
                            or p.endswith((" ", ".")) or p.split(".")[0].upper() in
                            {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)),
                             *(f"LPT{i}" for i in range(1, 10))}
                            or any(ord(c) < 32 or c in '<>\"|?*' for c in p) for p in parts):
            raise Stop("Unsafe relative path")
    if not root.is_dir() or linked(root):
        raise Stop("Unsafe root")
    dest = root.joinpath(*parts)
    for parent in [dest, *dest.parents]:
        if parent == root:
            break
        if linked(parent) or (parent.exists() and parent != dest and not parent.is_dir()):
            raise Stop("Unsafe path or reparse point")
    if not dest.resolve().is_relative_to(root.resolve()):
        raise Stop("Path escapes root")
    if dest.exists() and not (dest.is_dir() if directory else dest.is_file()):
        raise Stop("Unexpected path type")
    return dest
