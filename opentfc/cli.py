"""The real entry point: launches the GUI with no arguments, or runs
headless when given cleaning flags (for scripting across many machines).
"""

from __future__ import annotations

import argparse
import sys
import tempfile
from datetime import datetime
from pathlib import Path

from . import paths
from .cleaner import clean_directory, human_size
from .privilege import is_elevated


def _run_headless(args: argparse.Namespace) -> int:
    log_lines: list[str] = []

    def log(message: str) -> None:
        log_lines.append(message)
        print(message)

    all_users = args.all_users
    if all_users and not is_elevated():
        log("Warning: --all-users requires Administrator/root; cleaning current user only.")
        all_users = False

    targets = paths.collect_targets(include_browsers=args.browsers, all_users=all_users)

    total_freed = total_deleted = total_skipped = 0
    verb_item = "Would remove" if args.dry_run else "Removed"

    for target in targets:
        result = clean_directory(target.path, log=log, dry_run=args.dry_run)
        total_freed += result.freed_bytes
        total_deleted += result.deleted_count
        total_skipped += result.skipped_count
        if result.deleted_count or result.skipped_count:
            log(
                f"{target.label}: {verb_item} {result.deleted_count} item(s)"
                f" ({human_size(result.freed_bytes)})"
                + (f", {result.skipped_count} in use/skipped" if result.skipped_count else "")
            )

    verb_total = "Would free" if args.dry_run else "Freed"
    log(
        f"{verb_total} {human_size(total_freed)} across {total_deleted} item(s)."
        + (f" {total_skipped} item(s) skipped (in use)." if total_skipped else "")
    )

    # A --windowed Windows build has no console to print to, so always leave
    # a log file behind too; that's the only way the output is visible there.
    log_path = Path(tempfile.gettempdir()) / f"opentfc-log-{datetime.now():%Y%m%d-%H%M%S}.txt"
    log_path.write_text("\n".join(log_lines) + "\n")
    print(f"Log written to {log_path}")

    return 0


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="opentfc",
        description="Empty temp folders and, optionally, browser caches. "
        "Runs with a GUI when given no flags.",
    )
    parser.add_argument("--clean", action="store_true", help="Run headless (no GUI) and clean immediately.")
    parser.add_argument("--browsers", action="store_true", help="Also clear browser caches.")
    parser.add_argument(
        "--all-users", action="store_true", help="Clean every user account (requires Administrator/root)."
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="Show what would be removed without deleting anything."
    )
    args = parser.parse_args()

    if args.clean or args.dry_run:
        sys.exit(_run_headless(args))

    from .gui import main as gui_main  # deferred: don't require Tkinter for headless/CLI use

    gui_main()
