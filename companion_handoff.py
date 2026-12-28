"""Offline companion application protocol for the Windows desktop host."""

import argparse
import ctypes
import os
from pathlib import Path
import subprocess
import tempfile


REPLICATOR_EXE = "NMS Base Replicator.exe"
MARKER_NAME = "nms-base-handoff-v1.txt"
REPLICATOR_MARKER = "NMS_BASE_HANDOFF_V1:replicator"
TEMP_SNAPSHOT_ROOT = Path(tempfile.gettempdir()) / "NMSBaseReplicator" / "hand-off"


def parse_desktop_args(argv):
    parser = argparse.ArgumentParser(description="NMS 3D Base Aligner")
    parser.add_argument("--open-base", type=Path, metavar="FILE",
                        help="Open a complete .nmsbase directly in Single Base mode")
    return parser.parse_args(argv)


def replicator_status(folder):
    """Return (compatible executable or None, user-facing status)."""
    if not folder or not str(folder).strip():
        return None, "Not configured; companion hand-off is disabled."
    try:
        directory = Path(folder).resolve()
        exe = directory / REPLICATOR_EXE
        if not exe.is_file():
            return None, f"Cannot find {REPLICATOR_EXE} in this folder."
        if (directory / MARKER_NAME).read_text(encoding="utf-8-sig").strip() != REPLICATOR_MARKER:
            return None, "Incompatible hand-off protocol. Install a compatible Replicator build."
    except (OSError, ValueError, RuntimeError):
        return None, "Cannot verify the hand-off protocol. Install a compatible Replicator build."
    return exe, "Compatible NMS Base Replicator detected."


def same_path(first, second):
    """Also reject aliases/hard links to an input file."""
    first, second = Path(first), Path(second)
    if first.resolve() == second.resolve():
        return True
    try:
        return first.samefile(second)
    except OSError:
        return False


def is_snapshot_destination(path):
    return Path(path).resolve().is_relative_to(TEMP_SNAPSHOT_ROOT.resolve())


def allow_foreground(pid):
    if os.name == "nt":
        try:
            ctypes.windll.user32.AllowSetForegroundWindow(pid)
        except (AttributeError, OSError):
            pass


def activate_foreground(window_id):
    if os.name == "nt":
        try:
            from ctypes import wintypes
            activate = ctypes.windll.user32.SetForegroundWindow
            activate.argtypes = [wintypes.HWND]
            activate.restype = wintypes.BOOL
            activate(window_id)
        except (AttributeError, OSError):
            pass


def launch_replicator(folder, path):
    exe, status = replicator_status(folder)
    if exe is None:
        raise ValueError(status)
    path = Path(path).resolve(strict=True)
    if not path.is_file() or path.suffix.lower() != ".nmsbase":
        raise ValueError("Choose a saved .nmsbase file.")
    process = subprocess.Popen([str(exe), "--source-base", str(path)],
                               cwd=str(exe.parent), shell=False)
    allow_foreground(process.pid)
    return process
