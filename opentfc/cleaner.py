"""Empties the contents of a directory, safely.

The directory itself is kept (many apps assume their temp/cache folder
exists); only what's inside it is removed. A target is refused outright if
it resolves to a root-ish path, so a blank/mis-set environment variable can
never turn into "clean the whole drive".
"""

from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

LogFn = Callable[[str], None]

# Resolved paths that must never be emptied, even if something upstream
# computed them by mistake (e.g. an empty TEMP env var resolving to "/").
_FORBIDDEN = {
    Path("/"),
    Path("/home"),
    Path("/root"),
    Path("/usr"),
    Path("/etc"),
    Path.home(),
}


@dataclass
class CleanResult:
    freed_bytes: int = 0
    deleted_count: int = 0
    skipped_count: int = 0

    def __iadd__(self, other: "CleanResult") -> "CleanResult":
        self.freed_bytes += other.freed_bytes
        self.deleted_count += other.deleted_count
        self.skipped_count += other.skipped_count
        return self


def _is_safe_target(path: Path) -> bool:
    try:
        resolved = path.resolve()
    except OSError:
        return False
    if resolved in _FORBIDDEN:
        return False
    # Refuse drive roots ("C:\\") and anything with fewer than 2 path parts,
    # which covers "/", "/tmp"-depth-0 mistakes, etc. "/tmp" itself (2 parts:
    # "/" and "tmp") is intentionally allowed since it's a known-good target.
    if len(resolved.parts) < 2:
        return False
    return True


def _entry_size(entry: Path) -> int:
    if entry.is_symlink() or entry.is_file():
        try:
            return entry.stat().st_size
        except OSError:
            return 0
    total = 0
    try:
        for child in entry.rglob("*"):
            if child.is_file() and not child.is_symlink():
                try:
                    total += child.stat().st_size
                except OSError:
                    pass
    except OSError:
        pass
    return total


def clean_directory(path: Path, *, log: LogFn, dry_run: bool = False) -> CleanResult:
    """Empty a directory's contents, or just measure them if dry_run is set.

    dry_run never calls unlink/rmtree, so it can't fail partway through a
    permission check the way a real delete can — the reported count is an
    estimate of what a real run would remove, not a guarantee.
    """
    result = CleanResult()

    if not _is_safe_target(path):
        log(f"Skipped {path} (refused as unsafe)")
        return result

    if not path.is_dir():
        return result  # nothing to clean; not an error worth reporting

    try:
        entries = list(path.iterdir())
    except OSError as exc:
        log(f"Skipped {path} ({exc.strerror or exc})")
        return result

    for entry in entries:
        size = _entry_size(entry)
        if dry_run:
            result.freed_bytes += size
            result.deleted_count += 1
            continue
        try:
            if entry.is_symlink() or entry.is_file():
                entry.unlink()
            else:
                shutil.rmtree(entry)
            result.freed_bytes += size
            result.deleted_count += 1
        except OSError:
            result.skipped_count += 1

    return result


def human_size(num_bytes: int) -> str:
    size = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024 or unit == "TB":
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TB"
