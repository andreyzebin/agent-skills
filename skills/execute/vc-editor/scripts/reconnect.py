#!/usr/bin/env python3
"""Restart only the current user's mcp-chrome-bridge listener on port 12306."""
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time

try:
    sockets = subprocess.check_output(["ss", "-ltnp", "sport = :12306"], text=True)
    listeners = sorted(set(re.findall(r"pid=(\d+)", sockets)))
    if len(listeners) != 1:
        raise RuntimeError(f"Expected one identifiable listener on port 12306, found {len(listeners)}")
    proc = Path("/proc") / listeners[0]
    args = (proc / "cmdline").read_bytes().split(b"\0")
    if proc.stat().st_uid != os.getuid() or not any(
        arg.endswith(b"/mcp-chrome-bridge/dist/index.js") for arg in args
    ):
        raise RuntimeError("Port 12306 belongs to a different process")
    os.kill(int(listeners[0]), signal.SIGTERM)
    time.sleep(1.4)
    print("Bridge listener restarted. Retry vc.mjs tabs with the same authenticated Chrome profile.")
except (OSError, RuntimeError, subprocess.SubprocessError) as error:
    sys.exit(f"ERROR: {error}")
