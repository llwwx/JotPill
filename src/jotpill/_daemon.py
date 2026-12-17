"""Dedicated `-OO` resident daemon entrypoint (minimal zero-bloat import path)."""

from __future__ import annotations

import sys


def main() -> int:
    if sys.platform != "win32":
        sys.stderr.write("JotPill desktop daemon requires Windows.\n")
        return 1
    from .ipc import notify_toggle

    if notify_toggle():
        return 0
    from .win32_ui import run

    return run()


if __name__ == "__main__":
    raise SystemExit(main())
