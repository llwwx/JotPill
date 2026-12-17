"""Fast zero-overhead entry dispatcher (strict resident import isolation)."""

from __future__ import annotations

import os
import sys


def _resolve_pythonw_exe() -> str:
    """Locate sibling pythonw.exe (or base_prefix pythonw.exe) for zero-console spawn."""
    exe_dir = os.path.dirname(os.path.abspath(sys.executable))
    cand = os.path.join(exe_dir, "pythonw.exe")
    if os.path.isfile(cand):
        return cand
    base_cand = os.path.join(sys.base_prefix, "pythonw.exe")
    if os.path.isfile(base_cand):
        return base_cand
    return sys.executable


def _spawn_detached_windows_daemon() -> bool:
    """Launch `pythonw.exe -OO -m jotpill._daemon` detached via Win32 CreateProcessW."""
    import ctypes
    from ctypes import wintypes

    target_exe = _resolve_pythonw_exe()
    cmd_line = f'"{target_exe}" -OO -m jotpill._daemon'

    DETACHED_PROCESS = 0x00000008
    CREATE_NEW_PROCESS_GROUP = 0x00000200
    CREATE_NO_WINDOW = 0x08000000
    flags = DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW

    class STARTUPINFOW(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD),
            ("lpReserved", wintypes.LPWSTR),
            ("lpDesktop", wintypes.LPWSTR),
            ("lpTitle", wintypes.LPWSTR),
            ("dwX", wintypes.DWORD),
            ("dwY", wintypes.DWORD),
            ("dwXSize", wintypes.DWORD),
            ("dwYSize", wintypes.DWORD),
            ("dwXCountChars", wintypes.DWORD),
            ("dwYCountChars", wintypes.DWORD),
            ("dwFillAttribute", wintypes.DWORD),
            ("dwFlags", wintypes.DWORD),
            ("wShowWindow", wintypes.WORD),
            ("cbReserved2", wintypes.WORD),
            ("lpReserved2", ctypes.c_void_p),
            ("hStdInput", wintypes.HANDLE),
            ("hStdOutput", wintypes.HANDLE),
            ("hStdError", wintypes.HANDLE),
        ]

    class PROCESS_INFORMATION(ctypes.Structure):
        _fields_ = [
            ("hProcess", wintypes.HANDLE),
            ("hThread", wintypes.HANDLE),
            ("dwProcessId", wintypes.DWORD),
            ("dwThreadId", wintypes.DWORD),
        ]

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    CreateProcessW = kernel32.CreateProcessW
    CreateProcessW.argtypes = [
        wintypes.LPCWSTR,
        wintypes.LPWSTR,
        ctypes.c_void_p,
        ctypes.c_void_p,
        wintypes.BOOL,
        wintypes.DWORD,
        ctypes.c_void_p,
        wintypes.LPCWSTR,
        ctypes.POINTER(STARTUPINFOW),
        ctypes.POINTER(PROCESS_INFORMATION),
    ]
    CreateProcessW.restype = wintypes.BOOL

    CloseHandle = kernel32.CloseHandle
    CloseHandle.argtypes = [wintypes.HANDLE]
    CloseHandle.restype = wintypes.BOOL

    si = STARTUPINFOW()
    si.cb = ctypes.sizeof(STARTUPINFOW)
    pi = PROCESS_INFORMATION()
    cmd_buf = ctypes.create_unicode_buffer(cmd_line)

    ok = CreateProcessW(
        target_exe,
        cmd_buf,
        None,
        None,
        False,
        flags,
        None,
        None,
        ctypes.byref(si),
        ctypes.byref(pi),
    )
    if ok:
        if pi.hThread:
            CloseHandle(pi.hThread)
        if pi.hProcess:
            CloseHandle(pi.hProcess)
        return True
    return False


def main_gui() -> int:
    """GUI script entrypoint (`jotpillw`) — spawns `-OO` resident daemon or toggles existing."""
    if sys.platform != "win32":
        sys.stderr.write(
            "JotPill floating desktop UI is Windows-only. Use `jotpill ls` / `jotpill add`.\n"
        )
        return 1
    from .ipc import notify_toggle

    if notify_toggle():
        return 0
    if sys.flags.optimize >= 2:
        from .win32_ui import run

        return run()
    if _spawn_detached_windows_daemon():
        return 0
    from .win32_ui import run

    return run()


def main(argv: list[str] | None = None) -> int:
    """Primary entrypoint (`jotpill` / `python -m jotpill`)."""
    args = sys.argv[1:] if argv is None else list(argv)

    if args and args[0] == "--foreground":
        if sys.platform != "win32":
            sys.stderr.write("JotPill floating desktop UI is Windows-only.\n")
            return 1
        from .ipc import notify_toggle

        if notify_toggle():
            return 0
        from .win32_ui import run

        return run()

    if not args:
        if sys.platform == "win32":
            return main_gui()
        from .cli import run_cli

        return run_cli(["ls"])

    from .cli import run_cli

    return run_cli(args)


if __name__ == "__main__":
    raise SystemExit(main())
