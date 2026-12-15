"""Works out which directories are safe to empty on this OS.

Every path returned here is a *contents* target: cleaner.py empties what's
inside the directory but never deletes the directory itself, and never
touches anything outside the lists built below.
"""

import os
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

# Directory names under a users root (C:/Users, /home, /Users) that are not
# real personal accounts and must never be treated as a user's home.
_SKIP_ACCOUNT_NAMES = {
    "default",
    "default user",
    "defaultaccount",
    "wdagutilityaccount",
    "public",
    "all users",
    ".localized",
    "shared",
}


@dataclass(frozen=True)
class CleanTarget:
    path: Path
    label: str
    category: str  # "temp" or "browser"


def _users_root() -> Path | None:
    if sys.platform == "win32":
        drive = os.environ.get("SystemDrive", "C:")
        return Path(f"{drive}\\Users")
    if sys.platform == "darwin":
        return Path("/Users")
    return Path("/home")


def all_user_homes() -> list[Path]:
    """Every real user's home directory, for use when running elevated."""
    root = _users_root()
    if root is None or not root.is_dir():
        return []
    homes = []
    try:
        for entry in root.iterdir():
            if not entry.is_dir():
                continue
            if entry.name.lower() in _SKIP_ACCOUNT_NAMES:
                continue
            homes.append(entry)
    except OSError:
        pass
    return homes


def shared_temp_targets() -> list[CleanTarget]:
    """Temp locations shared by the whole machine, independent of any one user."""
    targets = []
    if sys.platform == "win32":
        drive = os.environ.get("SystemDrive", "C:")
        targets.append(CleanTarget(Path(f"{drive}\\Windows\\Temp"), "Windows\\Temp", "temp"))
    else:
        targets.append(CleanTarget(Path("/tmp"), "/tmp", "temp"))
        targets.append(CleanTarget(Path("/var/tmp"), "/var/tmp", "temp"))
    return targets


def user_temp_targets(home: Path) -> list[CleanTarget]:
    """The per-user temp directory for a given home directory."""
    if sys.platform == "win32":
        return [CleanTarget(home / "AppData" / "Local" / "Temp", f"{home.name}'s Temp", "temp")]
    if sys.platform == "darwin":
        # Only meaningful for the current user; other accounts' per-user temp
        # folders are randomized under /private/var/folders and not
        # discoverable without already being that user.
        if home == Path.home():
            return [CleanTarget(Path(tempfile.gettempdir()), "User Temp", "temp")]
        return []
    # Linux has no separate per-user temp dir beyond /tmp and /var/tmp.
    return []


def _glob_targets(base: Path, pattern: str, label_prefix: str) -> list[CleanTarget]:
    if not base.is_dir():
        return []
    found = []
    try:
        for match in base.glob(pattern):
            if match.is_dir():
                found.append(CleanTarget(match, f"{label_prefix} ({match.parent.name})", "browser"))
    except OSError:
        pass
    return found


def browser_cache_targets(home: Path) -> list[CleanTarget]:
    """Browser cache directories (not history/cookies/bookmarks) for one user."""
    targets: list[CleanTarget] = []

    if sys.platform == "win32":
        local = home / "AppData" / "Local"
        chromium_apps = [
            ("Google/Chrome/User Data", "Chrome Cache"),
            ("Microsoft/Edge/User Data", "Edge Cache"),
            ("BraveSoftware/Brave-Browser/User Data", "Brave Cache"),
            ("Opera Software/Opera Stable", "Opera Cache"),
        ]
        for rel, label in chromium_apps:
            targets += _glob_targets(local / rel, "*/Cache", label)
            targets += _glob_targets(local / rel, "*/Code Cache", label)
        targets += _glob_targets(local / "Mozilla/Firefox/Profiles", "*/cache2", "Firefox Cache")
        inetcache = local / "Microsoft" / "Windows" / "INetCache"
        if inetcache.is_dir():
            targets.append(CleanTarget(inetcache, "Internet Explorer/Edge Cache", "browser"))

    elif sys.platform == "darwin":
        caches = home / "Library" / "Caches"
        targets += _glob_targets(caches / "Google/Chrome", "*/Cache", "Chrome Cache")
        targets += _glob_targets(caches / "Microsoft Edge", "*/Cache", "Edge Cache")
        targets += _glob_targets(caches / "BraveSoftware/Brave-Browser", "*/Cache", "Brave Cache")
        targets += _glob_targets(caches / "Firefox/Profiles", "*/cache2", "Firefox Cache")
        safari = caches / "com.apple.Safari"
        if safari.is_dir():
            targets.append(CleanTarget(safari, "Safari Cache", "browser"))

    else:  # Linux and other POSIX
        cache = home / ".cache"
        targets += _glob_targets(cache / "google-chrome", "*/Cache", "Chrome Cache")
        targets += _glob_targets(cache / "chromium", "*/Cache", "Chromium Cache")
        targets += _glob_targets(cache / "microsoft-edge", "*/Cache", "Edge Cache")
        targets += _glob_targets(cache / "BraveSoftware/Brave-Browser", "*/Cache", "Brave Cache")
        targets += _glob_targets(cache / "mozilla/firefox", "*/cache2", "Firefox Cache")
        opera = cache / "opera"
        if opera.is_dir():
            targets.append(CleanTarget(opera, "Opera Cache", "browser"))

    return targets


def collect_targets(*, include_browsers: bool, all_users: bool) -> list[CleanTarget]:
    """Build the full, deduplicated list of directories to empty."""
    targets = list(shared_temp_targets())

    homes = all_user_homes() if all_users else [Path.home()]
    if Path.home() not in homes:
        homes.append(Path.home())

    for home in homes:
        targets += user_temp_targets(home)
        if include_browsers:
            targets += browser_cache_targets(home)

    seen = set()
    deduped = []
    for target in targets:
        key = str(target.path.resolve()) if target.path.exists() else str(target.path)
        if key in seen:
            continue
        seen.add(key)
        deduped.append(target)
    return deduped
