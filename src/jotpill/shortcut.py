"""Native Win32 COM Desktop & Start Menu `.lnk` shortcut creator (lazily loaded only)."""

from __future__ import annotations

import ctypes
import os
import sys
from ctypes import wintypes

from .config import get_data_dir

SHORTCUT_FILENAME = "JotPill.lnk"
SHORTCUT_DESCRIPTION = "JotPill — Ultra-Low-RAM Floating Todo Capsule"

CLSCTX_INPROC_SERVER = 0x1
SHCNE_ASSOCCHANGED = 0x08000000
SHCNF_IDLIST = 0x0000
SW_SHOWNORMAL = 1


class GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", ctypes.c_uint32),
        ("Data2", ctypes.c_uint16),
        ("Data3", ctypes.c_uint16),
        ("Data4", ctypes.c_ubyte * 8),
    ]

    @classmethod
    def from_string(cls, text: str) -> GUID:
        clean = text.strip().strip("{}").replace("-", "")
        if len(clean) != 32:
            raise ValueError(f"Invalid GUID string: {text!r}")
        d1 = int(clean[0:8], 16)
        d2 = int(clean[8:12], 16)
        d3 = int(clean[12:16], 16)
        d4 = (ctypes.c_ubyte * 8)(*(int(clean[16 + i * 2 : 18 + i * 2], 16) for i in range(8)))
        return cls(d1, d2, d3, d4)


# Known Folder & COM Class/Interface GUIDs
FOLDERID_DESKTOP = GUID.from_string("{B4BFCC3A-DB2C-424C-B029-7FE99A87C641}")
FOLDERID_PROGRAMS = GUID.from_string("{A77F5D77-2E2B-44C3-A6A2-ABA601054A51}")

CLSID_SHELL_LINK = GUID.from_string("{00021401-0000-0000-C000-000000000046}")
IID_ISHELL_LINK_W = GUID.from_string("{000214F9-0000-0000-C000-000000000046}")
IID_IPERSIST_FILE = GUID.from_string("{0000010B-0000-0000-C000-000000000046}")


def get_known_folder_path(folder_id: GUID) -> str:
    """Resolve redirected/OneDrive Windows shell folders via SHGetKnownFolderPath."""
    if sys.platform != "win32":
        raise RuntimeError("Windows Known Folders are only available on Windows")

    shell32 = ctypes.WinDLL("shell32", use_last_error=True)
    ole32 = ctypes.WinDLL("ole32", use_last_error=True)

    SHGetKnownFolderPath = shell32.SHGetKnownFolderPath
    SHGetKnownFolderPath.argtypes = [
        ctypes.POINTER(GUID),
        wintypes.DWORD,
        wintypes.HANDLE,
        ctypes.POINTER(ctypes.c_void_p),
    ]
    SHGetKnownFolderPath.restype = ctypes.c_long

    CoTaskMemFree = ole32.CoTaskMemFree
    CoTaskMemFree.argtypes = [ctypes.c_void_p]
    CoTaskMemFree.restype = None

    pwstr = ctypes.c_void_p(0)
    hr = SHGetKnownFolderPath(ctypes.byref(folder_id), 0, None, ctypes.byref(pwstr))
    if hr != 0 or not pwstr.value:
        raise OSError(f"SHGetKnownFolderPath failed with HRESULT 0x{hr & 0xFFFFFFFF:08X}")
    try:
        return ctypes.wstring_at(pwstr.value)
    finally:
        CoTaskMemFree(pwstr.value)


def resolve_launch_target() -> tuple[str, str, str]:
    """Return `(target_exe, arguments, working_dir)` for zero-console launch.

    Prefers installed `jotpillw.exe` GUI-subsystem binary (uv tool / pip scripts),
    falling back to `pythonw.exe -OO -m jotpill._daemon`.
    """
    candidates: list[str] = []

    # 1. Standard uv tool install bin directory (%USERPROFILE%\.local\bin\jotpillw.exe)
    home = os.path.expanduser("~")
    candidates.append(os.path.join(home, ".local", "bin", "jotpillw.exe"))

    # 2. Sibling of current interpreter (e.g. .venv\Scripts\jotpillw.exe)
    exe_dir = os.path.dirname(os.path.abspath(sys.executable))
    candidates.append(os.path.join(exe_dir, "jotpillw.exe"))
    candidates.append(os.path.join(sys.prefix, "Scripts", "jotpillw.exe"))

    # 3. Search PATH
    for entry in os.environ.get("PATH", "").split(os.pathsep):
        if entry.strip():
            candidates.append(os.path.join(entry.strip(), "jotpillw.exe"))

    for cand in candidates:
        if os.path.isfile(cand):
            full = os.path.abspath(cand)
            return full, "", os.path.dirname(full)

    # Graceful fallback: pythonw.exe -OO -m jotpill._daemon
    for py_dir in (exe_dir, sys.base_prefix):
        pyw = os.path.join(py_dir, "pythonw.exe")
        if os.path.isfile(pyw):
            full_pyw = os.path.abspath(pyw)
            return full_pyw, "-OO -m jotpill._daemon", os.path.dirname(full_pyw)

    full_exe = os.path.abspath(sys.executable)
    return full_exe, "-OO -m jotpill._daemon", os.path.dirname(full_exe)


def _vtable_call(com_ptr: ctypes.c_void_p, slot: int, restype, argtypes, *args):
    vtable_ptr = ctypes.cast(com_ptr, ctypes.POINTER(ctypes.c_void_p)).contents
    vtable = ctypes.cast(vtable_ptr, ctypes.POINTER(ctypes.c_void_p))
    fn = ctypes.WINFUNCTYPE(restype, ctypes.c_void_p, *argtypes)(vtable[slot])
    return fn(com_ptr, *args)


def create_shortcut_file(
    lnk_path: str,
    target_path: str,
    *,
    arguments: str = "",
    working_dir: str = "",
    icon_path: str = "",
    icon_index: int = 0,
    description: str = SHORTCUT_DESCRIPTION,
) -> str:
    """Create a native Windows `.lnk` file via COM IShellLinkW + IPersistFile."""
    if sys.platform != "win32":
        raise RuntimeError("Shortcut creation requires Windows")

    ole32 = ctypes.WinDLL("ole32", use_last_error=True)
    CoInitialize = ole32.CoInitialize
    CoInitialize.argtypes = [ctypes.c_void_p]
    CoInitialize.restype = ctypes.c_long

    CoUninitialize = ole32.CoUninitialize
    CoUninitialize.argtypes = []
    CoUninitialize.restype = None

    CoCreateInstance = ole32.CoCreateInstance
    CoCreateInstance.argtypes = [
        ctypes.POINTER(GUID),
        ctypes.c_void_p,
        wintypes.DWORD,
        ctypes.POINTER(GUID),
        ctypes.POINTER(ctypes.c_void_p),
    ]
    CoCreateInstance.restype = ctypes.c_long

    parent = os.path.dirname(os.path.abspath(lnk_path))
    if parent:
        os.makedirs(parent, exist_ok=True)

    hr_init = CoInitialize(None)
    com_inited = hr_init in (0, 1)  # S_OK or S_FALSE
    shell_link = ctypes.c_void_p(0)
    persist_file = ctypes.c_void_p(0)
    try:
        hr = CoCreateInstance(
            ctypes.byref(CLSID_SHELL_LINK),
            None,
            CLSCTX_INPROC_SERVER,
            ctypes.byref(IID_ISHELL_LINK_W),
            ctypes.byref(shell_link),
        )
        if hr != 0 or not shell_link.value:
            raise OSError(f"CoCreateInstance(CLSID_ShellLink) failed: 0x{hr & 0xFFFFFFFF:08X}")

        # IShellLinkW::SetPath (slot 20)
        hr = _vtable_call(shell_link, 20, ctypes.c_long, [wintypes.LPCWSTR], target_path)
        if hr != 0:
            raise OSError(f"IShellLinkW::SetPath failed: 0x{hr & 0xFFFFFFFF:08X}")

        # IShellLinkW::SetArguments (slot 11)
        if arguments:
            _vtable_call(shell_link, 11, ctypes.c_long, [wintypes.LPCWSTR], arguments)

        # IShellLinkW::SetWorkingDirectory (slot 9)
        if working_dir:
            _vtable_call(shell_link, 9, ctypes.c_long, [wintypes.LPCWSTR], working_dir)

        # IShellLinkW::SetDescription (slot 7)
        if description:
            _vtable_call(shell_link, 7, ctypes.c_long, [wintypes.LPCWSTR], description)

        # IShellLinkW::SetShowCmd (slot 15)
        _vtable_call(shell_link, 15, ctypes.c_long, [ctypes.c_int], SW_SHOWNORMAL)

        # IShellLinkW::SetIconLocation (slot 17)
        if icon_path:
            _vtable_call(
                shell_link,
                17,
                ctypes.c_long,
                [wintypes.LPCWSTR, ctypes.c_int],
                icon_path,
                int(icon_index),
            )

        # QueryInterface -> IPersistFile (slot 0)
        hr = _vtable_call(
            shell_link,
            0,
            ctypes.c_long,
            [ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p)],
            ctypes.byref(IID_IPERSIST_FILE),
            ctypes.byref(persist_file),
        )
        if hr != 0 or not persist_file.value:
            raise OSError(f"QueryInterface(IPersistFile) failed: 0x{hr & 0xFFFFFFFF:08X}")

        # IPersistFile::Save (slot 6)
        hr = _vtable_call(
            persist_file,
            6,
            ctypes.c_long,
            [wintypes.LPCWSTR, wintypes.BOOL],
            os.path.abspath(lnk_path),
            True,
        )
        if hr != 0:
            raise OSError(f"IPersistFile::Save failed: 0x{hr & 0xFFFFFFFF:08X}")
        return os.path.abspath(lnk_path)
    finally:
        if persist_file.value:
            _vtable_call(persist_file, 2, wintypes.ULONG, [])
        if shell_link.value:
            _vtable_call(shell_link, 2, wintypes.ULONG, [])
        if com_inited:
            CoUninitialize()


def notify_shell_icon_refresh() -> None:
    """Ask Windows Explorer to immediately refresh cached shortcut icons."""
    if sys.platform != "win32":
        return
    shell32 = ctypes.WinDLL("shell32", use_last_error=True)
    SHChangeNotify = shell32.SHChangeNotify
    SHChangeNotify.argtypes = [ctypes.c_long, wintypes.UINT, ctypes.c_void_p, ctypes.c_void_p]
    SHChangeNotify.restype = None
    SHChangeNotify(SHCNE_ASSOCCHANGED, SHCNF_IDLIST, None, None)


def install_shortcuts(
    *,
    data_dir: str | None = None,
    desktop_dir: str | None = None,
    programs_dir: str | None = None,
    notify_shell: bool = True,
) -> tuple[str, str, str]:
    """Generate multi-DPI `.ico` and create Desktop + Start Menu `JotPill.lnk` shortcuts.

    Returns `(ico_path, desktop_lnk_path, startmenu_lnk_path)`.
    """
    from .icon_gen import ensure_app_icon

    ico_path = ensure_app_icon(data_dir or get_data_dir(), force=True)
    target_exe, args, work_dir = resolve_launch_target()

    desk = desktop_dir or get_known_folder_path(FOLDERID_DESKTOP)
    progs = programs_dir or get_known_folder_path(FOLDERID_PROGRAMS)

    desktop_lnk = create_shortcut_file(
        os.path.join(desk, SHORTCUT_FILENAME),
        target_exe,
        arguments=args,
        working_dir=work_dir,
        icon_path=ico_path,
        description=SHORTCUT_DESCRIPTION,
    )
    startmenu_lnk = create_shortcut_file(
        os.path.join(progs, SHORTCUT_FILENAME),
        target_exe,
        arguments=args,
        working_dir=work_dir,
        icon_path=ico_path,
        description=SHORTCUT_DESCRIPTION,
    )
    if notify_shell:
        notify_shell_icon_refresh()
    return ico_path, desktop_lnk, startmenu_lnk


def remove_shortcuts(
    *,
    desktop_dir: str | None = None,
    programs_dir: str | None = None,
    notify_shell: bool = True,
) -> list[str]:
    """Remove Desktop and Start Menu `JotPill.lnk` shortcuts if present."""
    desk = desktop_dir or get_known_folder_path(FOLDERID_DESKTOP)
    progs = programs_dir or get_known_folder_path(FOLDERID_PROGRAMS)
    removed: list[str] = []
    for folder in (desk, progs):
        p = os.path.join(folder, SHORTCUT_FILENAME)
        if os.path.isfile(p):
            os.remove(p)
            removed.append(p)
    if removed and notify_shell:
        notify_shell_icon_refresh()
    return removed
