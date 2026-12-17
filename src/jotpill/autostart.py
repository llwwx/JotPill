"""Zero-admin Windows HKCU Run autostart manager (lazily imports winreg only)."""

from __future__ import annotations

import sys

RUN_SUBKEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_VALUE_NAME = "JotPill"


def _get_winreg(winreg_mod=None):
    if winreg_mod is not None:
        return winreg_mod
    if sys.platform != "win32":
        return None
    import winreg

    return winreg


def build_autostart_command() -> str:
    """Build console-free Windows Run command pointing to `jotpillw.exe` or `pythonw.exe`."""
    from .shortcut import resolve_launch_target

    exe, args, _ = resolve_launch_target()
    return f'"{exe}" {args}'.strip() if args else f'"{exe}"'


def get_autostart_command(winreg_mod=None) -> str | None:
    """Return registered HKCU Run command for JotPill, or None if disabled."""
    wr = _get_winreg(winreg_mod)
    if wr is None:
        return None
    try:
        with wr.OpenKey(wr.HKEY_CURRENT_USER, RUN_SUBKEY, 0, wr.KEY_READ) as key:
            val, _ = wr.QueryValueEx(key, RUN_VALUE_NAME)
            return str(val) if val else None
    except OSError:
        return None


def is_autostart_enabled(winreg_mod=None) -> bool:
    """Return True if JotPill is enabled in HKCU Run."""
    return bool(get_autostart_command(winreg_mod=winreg_mod))


def set_autostart(enabled: bool, command: str | None = None, winreg_mod=None) -> str | None:
    """Enable or disable HKCU Run autostart without administrator privileges."""
    wr = _get_winreg(winreg_mod)
    if wr is None:
        raise RuntimeError("Windows autostart requires Windows")

    if enabled:
        cmd = command or build_autostart_command()
        with wr.CreateKeyEx(wr.HKEY_CURRENT_USER, RUN_SUBKEY, 0, wr.KEY_SET_VALUE) as key:
            wr.SetValueEx(key, RUN_VALUE_NAME, 0, wr.REG_SZ, cmd)
        return cmd

    try:
        with wr.OpenKey(wr.HKEY_CURRENT_USER, RUN_SUBKEY, 0, wr.KEY_SET_VALUE) as key:
            wr.DeleteValue(key, RUN_VALUE_NAME)
    except FileNotFoundError:
        pass
    except OSError:
        pass
    return None
