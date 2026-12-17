"""Tests for multi-DPI `.ico` generator, COM `.lnk` shortcut creation, and mocked autostart."""

from __future__ import annotations

import os
import struct
import sys

import pytest

from jotpill.autostart import (
    RUN_SUBKEY,
    RUN_VALUE_NAME,
    get_autostart_command,
    is_autostart_enabled,
    set_autostart,
)
from jotpill.icon_gen import ICON_SIZES, _encode_png_rgba, pack_ico_from_png_frames


class _FakeRegKey:
    def __init__(self, store: dict[tuple[str, str], str], subkey: str) -> None:
        self._store = store
        self._subkey = subkey

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class _FakeWinreg:
    HKEY_CURRENT_USER = object()
    KEY_READ = 1
    KEY_SET_VALUE = 2
    REG_SZ = 1

    def __init__(self) -> None:
        self.store: dict[tuple[str, str], str] = {}

    def OpenKey(self, hkey, subkey, reserved=0, access=1):
        return _FakeRegKey(self.store, subkey)

    def CreateKeyEx(self, hkey, subkey, reserved=0, access=2):
        return _FakeRegKey(self.store, subkey)

    def QueryValueEx(self, key: _FakeRegKey, name: str):
        if (key._subkey, name) not in self.store:
            raise FileNotFoundError(name)
        return self.store[(key._subkey, name)], self.REG_SZ

    def SetValueEx(self, key: _FakeRegKey, name: str, reserved: int, rtype: int, value: str):
        self.store[(key._subkey, name)] = value

    def DeleteValue(self, key: _FakeRegKey, name: str):
        if (key._subkey, name) not in self.store:
            raise FileNotFoundError(name)
        del self.store[(key._subkey, name)]


def test_png_and_ico_container_packing_cross_platform() -> None:
    # Build two synthetic BGRA buffers (16x16 and 256x256) and verify ICO container format
    png16 = _encode_png_rgba(16, 16, bytes([0x81, 0xB9, 0x10, 0xFF] * (16 * 16)))
    png256 = _encode_png_rgba(256, 256, bytes([0x16, 0x13, 0x13, 0xFF] * (256 * 256)))
    assert png16.startswith(b"\x89PNG\r\n\x1a\n")
    assert png256.startswith(b"\x89PNG\r\n\x1a\n")

    ico = pack_ico_from_png_frames([(16, png16), (256, png256)])
    rsv, typ, cnt = struct.unpack_from("<HHH", ico, 0)
    assert (rsv, typ, cnt) == (0, 1, 2)

    w0, h0, _, _, planes0, bpp0, sz0, off0 = struct.unpack_from("<BBBBHHII", ico, 6)
    w1, h1, _, _, planes1, bpp1, sz1, off1 = struct.unpack_from("<BBBBHHII", ico, 22)
    assert (w0, h0, planes0, bpp0, sz0) == (16, 16, 1, 32, len(png16))
    assert (w1, h1, planes1, bpp1, sz1) == (0, 0, 1, 32, len(png256))
    assert ico[off0 : off0 + sz0] == png16
    assert ico[off1 : off1 + sz1] == png256


@pytest.mark.skipif(sys.platform != "win32", reason="Windows GDI+ & COM shortcut test")
def test_windows_ico_and_com_shortcut_in_tmp_path(tmp_path) -> None:
    from jotpill.icon_gen import generate_icon_file
    from jotpill.shortcut import install_shortcuts, remove_shortcuts

    data_dir = str(tmp_path / "appdata")
    desk_dir = str(tmp_path / "Desktop")
    prog_dir = str(tmp_path / "Programs")
    os.makedirs(desk_dir, exist_ok=True)
    os.makedirs(prog_dir, exist_ok=True)

    # Direct ICO generation check across all 6 sizes
    direct_ico = str(tmp_path / "direct.ico")
    generate_icon_file(direct_ico)
    with open(direct_ico, "rb") as f:
        ico_bytes = f.read()
    rsv, typ, cnt = struct.unpack_from("<HHH", ico_bytes, 0)
    assert (rsv, typ, cnt) == (0, 1, len(ICON_SIZES))
    found_sizes: list[int] = []
    for i in range(cnt):
        w, h, _, _, _, bpp, sz, off = struct.unpack_from("<BBBBHHII", ico_bytes, 6 + i * 16)
        assert w == h and bpp == 32
        assert ico_bytes[off : off + 8] == b"\x89PNG\r\n\x1a\n"
        found_sizes.append(256 if w == 0 else w)
    assert tuple(found_sizes) == ICON_SIZES

    # Full shortcut install strictly inside tmp_path (never touches real Desktop!)
    ico_path, desk_lnk, prog_lnk = install_shortcuts(
        data_dir=data_dir,
        desktop_dir=desk_dir,
        programs_dir=prog_dir,
        notify_shell=False,
    )
    assert os.path.isfile(ico_path)
    assert os.path.isfile(desk_lnk)
    assert os.path.isfile(prog_lnk)

    # Verify Windows Shell Link binary magic header (HeaderSize = 0x0000004C)
    for lnk in (desk_lnk, prog_lnk):
        with open(lnk, "rb") as f:
            raw_lnk = f.read()
        assert len(raw_lnk) > 128
        assert raw_lnk[:4] == b"\x4c\x00\x00\x00"

    removed = remove_shortcuts(desktop_dir=desk_dir, programs_dir=prog_dir, notify_shell=False)
    assert len(removed) == 2
    assert not os.path.exists(desk_lnk)
    assert not os.path.exists(prog_lnk)


def test_autostart_mocked_winreg_roundtrip() -> None:
    fake = _FakeWinreg()
    assert is_autostart_enabled(winreg_mod=fake) is False
    assert get_autostart_command(winreg_mod=fake) is None

    cmd = set_autostart(True, command='"C:\\bin\\jotpillw.exe"', winreg_mod=fake)
    assert cmd == '"C:\\bin\\jotpillw.exe"'
    assert is_autostart_enabled(winreg_mod=fake) is True
    assert get_autostart_command(winreg_mod=fake) == '"C:\\bin\\jotpillw.exe"'
    assert fake.store[(RUN_SUBKEY, RUN_VALUE_NAME)] == '"C:\\bin\\jotpillw.exe"'

    set_autostart(False, winreg_mod=fake)
    assert is_autostart_enabled(winreg_mod=fake) is False
    # Calling off again when already absent is a safe no-op
    set_autostart(False, winreg_mod=fake)
    assert is_autostart_enabled(winreg_mod=fake) is False
