"""Zero-polling Win32 IPC, process memory & GUI handle inspection (safe no-op on non-Windows)."""

from __future__ import annotations

import sys

PILL_WINDOW_CLASS = "JotPillPillWnd"
CARD_WINDOW_CLASS = "JotPillCardWnd"

WM_APP = 0x8000
WM_JOTPILL_RELOAD = WM_APP + 1
WM_JOTPILL_TOGGLE = WM_APP + 2
WM_JOTPILL_CYCLE_THEME = WM_APP + 3
WM_JOTPILL_TOGGLE_MODE = WM_APP + 4
WM_JOTPILL_SET_OPACITY = WM_APP + 5
WM_JOTPILL_TOGGLE_TUCK = WM_APP + 6
WM_JOTPILL_TRAY = WM_APP + 10

GR_GDIOBJECTS = 0
GR_USEROBJECTS = 1

if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes

    WPARAM = ctypes.c_size_t
    LPARAM = ctypes.c_ssize_t
    LRESULT = ctypes.c_ssize_t

    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    PROCESS_VM_READ = 0x0010

    class PROCESS_MEMORY_COUNTERS_EX(ctypes.Structure):
        _fields_ = [
            ("cb", ctypes.c_uint32),
            ("PageFaultCount", ctypes.c_uint32),
            ("PeakWorkingSetSize", ctypes.c_size_t),
            ("WorkingSetSize", ctypes.c_size_t),
            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
            ("PagefileUsage", ctypes.c_size_t),
            ("PeakPagefileUsage", ctypes.c_size_t),
            ("PrivateUsage", ctypes.c_size_t),
        ]

    _user32 = ctypes.WinDLL("user32", use_last_error=True)
    _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

    _FindWindowW = _user32.FindWindowW
    _FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
    _FindWindowW.restype = wintypes.HWND

    _PostMessageW = _user32.PostMessageW
    _PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, WPARAM, LPARAM]
    _PostMessageW.restype = wintypes.BOOL

    _GetWindowThreadProcessId = _user32.GetWindowThreadProcessId
    _GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    _GetWindowThreadProcessId.restype = wintypes.DWORD

    _GetGuiResources = _user32.GetGuiResources
    _GetGuiResources.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    _GetGuiResources.restype = wintypes.DWORD

    _GetCurrentProcess = _kernel32.GetCurrentProcess
    _GetCurrentProcess.argtypes = []
    _GetCurrentProcess.restype = wintypes.HANDLE

    _OpenProcess = _kernel32.OpenProcess
    _OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    _OpenProcess.restype = wintypes.HANDLE

    _CloseHandle = _kernel32.CloseHandle
    _CloseHandle.argtypes = [wintypes.HANDLE]
    _CloseHandle.restype = wintypes.BOOL

    _GetProcessMemoryInfo = getattr(_kernel32, "K32GetProcessMemoryInfo", None)
    _EmptyWorkingSet = getattr(_kernel32, "K32EmptyWorkingSet", None)
    if _GetProcessMemoryInfo is None or _EmptyWorkingSet is None:
        _psapi = ctypes.WinDLL("psapi", use_last_error=True)
        if _GetProcessMemoryInfo is None:
            _GetProcessMemoryInfo = _psapi.GetProcessMemoryInfo
        if _EmptyWorkingSet is None:
            _EmptyWorkingSet = _psapi.EmptyWorkingSet

    _GetProcessMemoryInfo.argtypes = [
        wintypes.HANDLE,
        ctypes.POINTER(PROCESS_MEMORY_COUNTERS_EX),
        wintypes.DWORD,
    ]
    _GetProcessMemoryInfo.restype = wintypes.BOOL

    _EmptyWorkingSet.argtypes = [wintypes.HANDLE]
    _EmptyWorkingSet.restype = wintypes.BOOL

    try:
        _ucrt = ctypes.CDLL("ucrtbase")
        _heapmin_fn = _ucrt._heapmin
        _heapmin_fn.argtypes = []
        _heapmin_fn.restype = ctypes.c_int
    except (OSError, AttributeError):
        _heapmin_fn = None


def find_existing_window() -> int:
    """Return HWND of running JotPillPillWnd, or 0 if not running / non-Windows."""
    if sys.platform != "win32":
        return 0
    hwnd = _FindWindowW(PILL_WINDOW_CLASS, None)
    return int(hwnd) if hwnd else 0


def find_card_window() -> int:
    """Return HWND of running JotPillCardWnd, or 0 if not running / non-Windows."""
    if sys.platform != "win32":
        return 0
    hwnd = _FindWindowW(CARD_WINDOW_CLASS, None)
    return int(hwnd) if hwnd else 0


def post_app_message(msg: int, wparam: int = 0, lparam: int = 0) -> bool:
    """Post an IPC message to an existing JotPillPillWnd instance."""
    hwnd = find_existing_window()
    if not hwnd:
        return False
    return bool(_PostMessageW(hwnd, msg, wparam, lparam))


def notify_reload() -> bool:
    """Notify a running JotPill GUI to reload todo.md and config.ini."""
    return post_app_message(WM_JOTPILL_RELOAD)


def notify_toggle() -> bool:
    """Notify a running JotPill GUI to toggle Pill/Card state."""
    return post_app_message(WM_JOTPILL_TOGGLE)


def get_running_pid() -> int | None:
    """Return PID of the running JotPill GUI window, or None."""
    hwnd = find_existing_window()
    if not hwnd:
        return None
    pid = wintypes.DWORD(0)
    _GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return int(pid.value) if pid.value else None


def _open_query_process(pid: int) -> int:
    handle = _OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION | PROCESS_VM_READ, False, int(pid))
    if not handle:
        handle = _OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
    return int(handle) if handle else 0


def get_process_memory_bytes(pid: int | None = None) -> tuple[int, int] | None:
    """Return (working_set_bytes, private_usage_bytes) for current or given PID."""
    if sys.platform != "win32":
        return None
    counters = PROCESS_MEMORY_COUNTERS_EX()
    counters.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS_EX)

    if pid is None:
        ok = _GetProcessMemoryInfo(_GetCurrentProcess(), ctypes.byref(counters), counters.cb)
        if not ok:
            return None
        return int(counters.WorkingSetSize), int(counters.PrivateUsage)

    handle = _open_query_process(pid)
    if not handle:
        return None
    try:
        ok = _GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb)
        if not ok:
            return None
        return int(counters.WorkingSetSize), int(counters.PrivateUsage)
    finally:
        _CloseHandle(handle)


def get_gui_resources(pid: int | None = None) -> tuple[int, int] | None:
    """Return (gdi_object_count, user_object_count) for current or given PID."""
    if sys.platform != "win32":
        return None
    if pid is None:
        h = _GetCurrentProcess()
        return int(_GetGuiResources(h, GR_GDIOBJECTS)), int(_GetGuiResources(h, GR_USEROBJECTS))

    handle = _open_query_process(pid)
    if not handle:
        return None
    try:
        return int(_GetGuiResources(handle, GR_GDIOBJECTS)), int(
            _GetGuiResources(handle, GR_USEROBJECTS)
        )
    finally:
        _CloseHandle(handle)


def heap_minimize() -> bool:
    """Return unused C runtime heap pages back to Windows via ucrtbase._heapmin()."""
    if sys.platform != "win32" or _heapmin_fn is None:
        return False
    try:
        return _heapmin_fn() == 0
    except OSError:
        return False


def empty_working_set() -> bool:
    """Trim current process working set pages (called on Card -> Pill collapse)."""
    if sys.platform != "win32":
        return False
    return bool(_EmptyWorkingSet(_GetCurrentProcess()))
