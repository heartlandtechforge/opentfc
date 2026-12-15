"""The one-window OpenTFC UI: a couple of checkboxes and a Clean button."""

from __future__ import annotations

import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, scrolledtext, ttk

from . import paths
from .cleaner import clean_directory, human_size
from .privilege import is_elevated

_ICON_PATH = Path(__file__).parent / "assets" / "icon.png"


class App(ttk.Frame):
    def __init__(self, master: tk.Tk) -> None:
        super().__init__(master, padding=12)
        self.master = master
        self.elevated = is_elevated()
        self._queue: queue.Queue[str] = queue.Queue()
        self._build_widgets()
        self.grid(sticky="nsew")
        master.columnconfigure(0, weight=1)
        master.rowconfigure(0, weight=1)

    def _build_widgets(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(4, weight=1)

        intro = ttk.Label(
            self,
            text="Empties temp folders (and optionally browser caches).\n"
            "Close your browsers first for the most thorough clean.",
            justify="left",
        )
        intro.grid(row=0, column=0, sticky="w", pady=(0, 8))

        self.browsers_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            self,
            text="Also clear browser caches (Chrome, Firefox, Edge, Brave, Opera, Safari)",
            variable=self.browsers_var,
        ).grid(row=1, column=0, sticky="w")

        self.all_users_var = tk.BooleanVar(value=False)
        all_users_box = ttk.Checkbutton(
            self,
            text="Clean for every user account on this computer",
            variable=self.all_users_var,
            state="normal" if self.elevated else "disabled",
        )
        all_users_box.grid(row=2, column=0, sticky="w", pady=(0, 8))
        if not self.elevated:
            ttk.Label(
                self,
                text="(run as Administrator/root to enable this)",
                foreground="gray",
            ).grid(row=2, column=0, sticky="e")

        self.dry_run_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            self,
            text="Preview only (show what would be removed, will not delete anything)",
            variable=self.dry_run_var,
            command=self._update_button_label,
        ).grid(row=3, column=0, sticky="w", pady=(0, 8))

        self.log_widget = scrolledtext.ScrolledText(self, width=64, height=16, state="disabled")
        self.log_widget.grid(row=4, column=0, sticky="nsew", pady=(0, 8))

        bottom = ttk.Frame(self)
        bottom.grid(row=5, column=0, sticky="ew")
        bottom.columnconfigure(0, weight=1)

        self.status_var = tk.StringVar(value="Ready.")
        ttk.Label(bottom, textvariable=self.status_var).grid(row=0, column=0, sticky="w")

        self.clean_button = ttk.Button(bottom, text="Clean Now", command=self._start_clean)
        self.clean_button.grid(row=0, column=1, sticky="e")

    def _update_button_label(self) -> None:
        self.clean_button.configure(text="Preview" if self.dry_run_var.get() else "Clean Now")

    def _log(self, message: str) -> None:
        self._queue.put(message)

    def _drain_log_queue(self) -> None:
        try:
            while True:
                message = self._queue.get_nowait()
                self.log_widget.configure(state="normal")
                self.log_widget.insert("end", message + "\n")
                self.log_widget.see("end")
                self.log_widget.configure(state="disabled")
        except queue.Empty:
            pass
        if self.clean_button["state"] == "disabled":
            self.master.after(100, self._drain_log_queue)

    def _start_clean(self) -> None:
        dry_run = self.dry_run_var.get()
        self.clean_button.configure(state="disabled")
        self.status_var.set("Previewing..." if dry_run else "Cleaning...")
        self.log_widget.configure(state="normal")
        self.log_widget.delete("1.0", "end")
        self.log_widget.configure(state="disabled")

        include_browsers = self.browsers_var.get()
        all_users = self.all_users_var.get() and self.elevated

        thread = threading.Thread(
            target=self._run_clean, args=(include_browsers, all_users, dry_run), daemon=True
        )
        thread.start()
        self.master.after(100, self._drain_log_queue)

    def _run_clean(self, include_browsers: bool, all_users: bool, dry_run: bool) -> None:
        targets = paths.collect_targets(include_browsers=include_browsers, all_users=all_users)

        total_freed = 0
        total_deleted = 0
        total_skipped = 0
        verb_item = "Would remove" if dry_run else "Removed"

        for target in targets:
            result = clean_directory(target.path, log=self._log, dry_run=dry_run)
            total_freed += result.freed_bytes
            total_deleted += result.deleted_count
            total_skipped += result.skipped_count
            if result.deleted_count or result.skipped_count:
                self._log(
                    f"{target.label}: {verb_item} {result.deleted_count} item(s)"
                    f" ({human_size(result.freed_bytes)})"
                    + (f", {result.skipped_count} in use/skipped" if result.skipped_count else "")
                )

        verb_total = "Would free" if dry_run else "Freed"
        summary = (
            f"{verb_total} {human_size(total_freed)} across {total_deleted} item(s)."
            + (f" {total_skipped} item(s) skipped (in use)." if total_skipped else "")
        )
        self._log(summary)
        self.master.after(0, lambda: self._finish(summary, dry_run))

    def _finish(self, summary: str, dry_run: bool) -> None:
        self.status_var.set(summary)
        self.clean_button.configure(state="normal")
        title = "Preview Complete" if dry_run else "Clean Complete"
        messagebox.showinfo(title, summary, parent=self.master)


def main() -> None:
    root = tk.Tk()
    root.title("OpenTFC — Temp & Cache Cleaner")
    root.minsize(520, 420)
    try:
        root.iconphoto(True, tk.PhotoImage(file=str(_ICON_PATH)))
    except tk.TclError:
        pass  # missing/unreadable icon file is cosmetic, never fatal
    App(root)
    root.mainloop()
