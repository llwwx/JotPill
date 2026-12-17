"""Dual-surface native Win32 + GDI+ + DWM floating UI for JotPill v0.2.

Surface A (`PillWindow`, class `JotPillPillWnd`):
    Per-pixel 32-bit PARGB layered capsule (`UpdateLayeredWindow`) with 2-stop
    micro-gradient glassmorphism, rounded-cap progress ring, Compact & Focus-Peek
    modes, Ctrl+Wheel opacity OSD, Shift+Wheel focus scroll, optional Edge Auto-Tuck,
    global hotkey, and multi-DPI `.ico` tray icon.

Surface B (`CardWindow`, class `JotPillCardWnd`):
    Windows 11 DWM rounded-corner panel (graceful Win10 border fallback) with
    cached reusable GDI backbuffer + GDI+ fonts (disposed deterministically on
    collapse), subtle top accent wash, inline header tooltips, 160ms tactile check
    animation, IME-safe native Win32 EDIT, double-click in-place edit, `@due` &
    `#tag` chips, keyboard navigation, 5-step UndoStack, and two-stage post-collapse
    heap + working-set trimming (`0.0%` idle CPU).
"""

from __future__ import annotations

import ctypes
import gc
import os
import sys
from ctypes import wintypes

from .config import (
    MOD_NOREPEAT,
    Config,
    clamp_opacity,
    clamp_rect_pos,
    format_hotkey_label,
    get_icon_path,
    get_todo_path,
    load_config,
    parse_hotkey,
    save_config,
    snap_to_edges,
)
from .gdiplus_api import (
    ALIGN_CENTER,
    ALIGN_FAR,
    ALIGN_NEAR,
    COMBINE_MODE_REPLACE,
    PIXEL_FORMAT_32BPP_PARGB,
    GdipCreateBitmapFromScan0,
    GdipCreateFromHDC,
    GdipDeleteGraphics,
    GdipDisposeImage,
    GdipGetImageGraphicsContext,
    GdipGraphicsClear,
    GdiplusSession,
    GdipResetClip,
    GdipSetClipRect,
    apply_dwm_chrome,
    configure_graphics,
    create_font,
    create_procedural_tray_icon,
    delete_font,
    draw_checkmark,
    draw_checkmark_progress,
    draw_circle,
    draw_close_icon,
    draw_line,
    draw_minus_icon,
    draw_pill_mode_icon,
    draw_pin_icon,
    draw_plus_icon,
    draw_progress_ring,
    draw_rounded_rect,
    draw_soft_capsule_shadow,
    draw_specular_capsule_border,
    draw_text,
    draw_theme_icon,
    fill_circle,
    fill_rect,
    fill_rect_gradient,
    fill_rounded_rect,
    fill_rounded_rect_gradient,
    measure_text_width,
)
from .ipc import (
    CARD_WINDOW_CLASS,
    PILL_WINDOW_CLASS,
    WM_JOTPILL_CYCLE_THEME,
    WM_JOTPILL_RELOAD,
    WM_JOTPILL_SET_OPACITY,
    WM_JOTPILL_TOGGLE,
    WM_JOTPILL_TOGGLE_MODE,
    WM_JOTPILL_TOGGLE_TUCK,
    WM_JOTPILL_TRAY,
    empty_working_set,
    get_process_memory_bytes,
    heap_minimize,
)
from .store import (
    PRIORITY_HIGH,
    PRIORITY_MED,
    Task,
    UndoStack,
    count_stats,
    cycle_task_priority,
    filter_and_sort_tasks,
    get_focus_tasks,
    load_tasks,
    save_tasks,
)
from .themes import (
    THEME_ORDER,
    THEMES,
    Theme,
    adjust_rgb,
    argb,
    colorref,
    get_theme,
    next_theme,
)

# ---------------------------------------------------------------------------
# 64-bit Safe Win32 Type Definitions & Constants
# ---------------------------------------------------------------------------
WPARAM = ctypes.c_size_t
LPARAM = ctypes.c_ssize_t
LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, WPARAM, LPARAM)

APP_USER_MODEL_ID = "JotPill.Desktop.Capsule"

# Window styles
WS_POPUP = 0x80000000
WS_CHILD = 0x40000000
WS_VISIBLE = 0x10000000
WS_CLIPCHILDREN = 0x02000000
ES_AUTOHSCROLL = 0x0080

WS_EX_TOPMOST = 0x00000008
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_LAYERED = 0x00080000

CS_HREDRAW = 0x0002
CS_VREDRAW = 0x0001
CS_DBLCLKS = 0x0008

# Window messages
WM_DESTROY = 0x0002
WM_ACTIVATE = 0x0006
WM_SETFOCUS = 0x0007
WM_KILLFOCUS = 0x0008
WM_PAINT = 0x000F
WM_CLOSE = 0x0010
WM_ERASEBKGND = 0x0014
WM_SETCURSOR = 0x0020
WM_SETFONT = 0x0030
WM_SETICON = 0x0080
WM_KEYDOWN = 0x0100
WM_CHAR = 0x0102
WM_IME_STARTCOMPOSITION = 0x010D
WM_IME_ENDCOMPOSITION = 0x010E
WM_TIMER = 0x0113
WM_CTLCOLOREDIT = 0x0133
WM_MOUSEMOVE = 0x0200
WM_LBUTTONDOWN = 0x0201
WM_LBUTTONUP = 0x0202
WM_LBUTTONDBLCLK = 0x0203
WM_RBUTTONUP = 0x0205
WM_MBUTTONUP = 0x0208
WM_MOUSEWHEEL = 0x020A
WM_MOUSELEAVE = 0x02A3
WM_DPICHANGED = 0x02E0
WM_HOTKEY = 0x0312

EM_SETSEL = 0x00B1
EM_SETCUEBANNER = 0x1501

WA_INACTIVE = 0
ICON_SMALL = 0
ICON_BIG = 1
IMAGE_ICON = 1
LR_LOADFROMFILE = 0x0010

MK_SHIFT = 0x0004
MK_CONTROL = 0x0008

VK_RETURN = 0x0D
VK_CONTROL = 0x11
VK_ESCAPE = 0x1B
VK_UP = 0x26
VK_DOWN = 0x28
VK_DELETE = 0x2E
VK_1 = 0x31
VK_2 = 0x32
VK_3 = 0x33
VK_Z = 0x5A

# SetWindowPos / ShowWindow / Layered
SW_HIDE = 0
SW_SHOW = 5
SW_SHOWNOACTIVATE = 4
SW_SHOWNORMAL = 1

SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOZORDER = 0x0004
SWP_NOACTIVATE = 0x0010
SWP_FRAMECHANGED = 0x0020
HWND_TOPMOST = ctypes.c_void_p(-1)

GWL_EXSTYLE = -20
GWLP_WNDPROC = -4

AC_SRC_OVER = 0x00
AC_SRC_ALPHA = 0x01
ULW_ALPHA = 0x00000002
LWA_ALPHA = 0x00000002

SRCCOPY = 0x00CC0020
BI_RGB = 0
DIB_RGB_COLORS = 0

TME_LEAVE = 0x00000002
MONITOR_DEFAULTTONEAREST = 0x00000002
SM_CXICON = 11
SM_CXSMICON = 49

IDC_ARROW = 32512
IDC_IBEAM = 32513
IDC_HAND = 32649
HTCLIENT = 1

# Menus
MF_STRING = 0x0000
MF_SEPARATOR = 0x0800
MF_CHECKED = 0x0008
MF_GRAYED = 0x0001
MF_POPUP = 0x0010
TPM_RETURNCMD = 0x0100
TPM_RIGHTBUTTON = 0x0002
TPM_NONOTIFY = 0x0080

# Tray
NIM_ADD = 0x00000000
NIM_MODIFY = 0x00000001
NIM_DELETE = 0x00000002
NIF_MESSAGE = 0x00000001
NIF_ICON = 0x00000002
NIF_TIP = 0x00000004

# Clipboard
CF_UNICODETEXT = 13
GMEM_MOVEABLE = 0x0002

# GDI Font
FW_NORMAL = 400
DEFAULT_CHARSET = 1
OUT_DEFAULT_PRECIS = 0
CLIP_DEFAULT_PRECIS = 0
CLEARTYPE_QUALITY = 5
DEFAULT_PITCH = 0

# Internal Timer & Hotkey IDs (all one-shot or short animation -> KillTimer -> 0.0% idle CPU)
HOTKEY_ID = 0x4A50
TRAY_UID = 1
TIMER_EXPAND_ANIM = 1
TIMER_TRIM_MEM = 2
TIMER_PILL_OSD = 3
TIMER_TUCK_ANIM = 4
TIMER_TUCK_DELAY = 5
TIMER_CHECK_ANIM = 6

# Menu Command IDs
CMD_TOGGLE = 1001
CMD_MODE_COMPACT = 1002
CMD_MODE_FOCUS = 1003
CMD_PIN = 1004
CMD_EDGE_TUCK = 1005
CMD_AUTOSTART = 1006
CMD_SHORTCUT = 1007
CMD_RESET_POS = 1008
CMD_OPEN_TODO = 1009
CMD_CLEAR_DONE = 1010
CMD_EXIT = 1011
CMD_THEME_BASE = 1100

CMD_ROW_EDIT = 2000
CMD_ROW_COPY = 2001
CMD_ROW_PRIO = 2002
CMD_ROW_TOGGLE = 2003
CMD_ROW_DELETE = 2004

# Logical Layout Metrics (at 96 DPI)
PILL_PAD = 8
PILL_H = 36
PILL_COMPACT_W = 96
PILL_FOCUS_W = 236
TUCK_VISIBLE_W = 12

CARD_W = 336
CARD_H = 428
HEADER_H = 44
INPUT_TOP = 46
INPUT_H = 42
TABS_TOP = 92
TABS_H = 28
LIST_TOP = 126
FOOTER_H = 30
LIST_BOTTOM = CARD_H - FOOTER_H
ROW_H = 40

_HEADER_TOOLTIPS: dict[str, str] = {
    "btn_theme": "切换主题",
    "btn_mode": "焦点胶囊",
    "btn_pin": "置顶固定",
    "btn_collapse": "收起胶囊",
}


# ---------------------------------------------------------------------------
# Win32 Structures (64-bit aligned)
# ---------------------------------------------------------------------------
class WNDCLASSEXW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.UINT),
        ("style", wintypes.UINT),
        ("lpfnWndProc", WNDPROC),
        ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int),
        ("hInstance", wintypes.HINSTANCE),
        ("hIcon", wintypes.HICON),
        ("hCursor", wintypes.HANDLE),
        ("hbrBackground", wintypes.HBRUSH),
        ("lpszMenuName", wintypes.LPCWSTR),
        ("lpszClassName", wintypes.LPCWSTR),
        ("hIconSm", wintypes.HICON),
    ]


class PAINTSTRUCT(ctypes.Structure):
    _fields_ = [
        ("hdc", wintypes.HDC),
        ("fErase", wintypes.BOOL),
        ("rcPaint", wintypes.RECT),
        ("fRestore", wintypes.BOOL),
        ("fIncUpdate", wintypes.BOOL),
        ("rgbReserved", ctypes.c_byte * 32),
    ]


class BLENDFUNCTION(ctypes.Structure):
    _fields_ = [
        ("BlendOp", ctypes.c_ubyte),
        ("BlendFlags", ctypes.c_ubyte),
        ("SourceConstantAlpha", ctypes.c_ubyte),
        ("AlphaFormat", ctypes.c_ubyte),
    ]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD),
        ("biWidth", wintypes.LONG),
        ("biHeight", wintypes.LONG),
        ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD),
        ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", wintypes.LONG),
        ("biYPelsPerMeter", wintypes.LONG),
        ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [
        ("bmiHeader", BITMAPINFOHEADER),
        ("bmiColors", wintypes.DWORD * 3),
    ]


class TEXTMETRICW(ctypes.Structure):
    _fields_ = [
        ("tmHeight", wintypes.LONG),
        ("tmAscent", wintypes.LONG),
        ("tmDescent", wintypes.LONG),
        ("tmInternalLeading", wintypes.LONG),
        ("tmExternalLeading", wintypes.LONG),
        ("tmAveCharWidth", wintypes.LONG),
        ("tmMaxCharWidth", wintypes.LONG),
        ("tmWeight", wintypes.LONG),
        ("tmOverhang", wintypes.LONG),
        ("tmDigitizedAspectX", wintypes.LONG),
        ("tmDigitizedAspectY", wintypes.LONG),
        ("tmFirstChar", wintypes.WCHAR),
        ("tmLastChar", wintypes.WCHAR),
        ("tmDefaultChar", wintypes.WCHAR),
        ("tmBreakChar", wintypes.WCHAR),
        ("tmItalic", ctypes.c_ubyte),
        ("tmUnderlined", ctypes.c_ubyte),
        ("tmStruckOut", ctypes.c_ubyte),
        ("tmPitchAndFamily", ctypes.c_ubyte),
        ("tmCharSet", ctypes.c_ubyte),
    ]


class TRACKMOUSEEVENT(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("hwndTrack", wintypes.HWND),
        ("dwHoverTime", wintypes.DWORD),
    ]


class MONITORINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("rcMonitor", wintypes.RECT),
        ("rcWork", wintypes.RECT),
        ("dwFlags", wintypes.DWORD),
    ]


class NOTIFYICONDATAW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("hWnd", wintypes.HWND),
        ("uID", wintypes.UINT),
        ("uFlags", wintypes.UINT),
        ("uCallbackMessage", wintypes.UINT),
        ("hIcon", wintypes.HICON),
        ("szTip", wintypes.WCHAR * 128),
        ("dwState", wintypes.DWORD),
        ("dwStateMask", wintypes.DWORD),
        ("szInfo", wintypes.WCHAR * 256),
        ("uTimeoutOrVersion", wintypes.UINT),
        ("szInfoTitle", wintypes.WCHAR * 64),
        ("dwInfoFlags", wintypes.DWORD),
        ("guidItem", ctypes.c_byte * 16),
        ("hBalloonIcon", wintypes.HICON),
    ]


# ---------------------------------------------------------------------------
# Explicit 64-bit Win32 Function Bindings
# ---------------------------------------------------------------------------
_user32 = ctypes.WinDLL("user32", use_last_error=True)
_gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
_shell32 = ctypes.WinDLL("shell32", use_last_error=True)


def _bind(func, argtypes, restype):
    func.argtypes = argtypes
    func.restype = restype
    return func


# Kernel32
GetModuleHandleW = _bind(_kernel32.GetModuleHandleW, [wintypes.LPCWSTR], wintypes.HMODULE)
GetTickCount64 = _bind(_kernel32.GetTickCount64, [], ctypes.c_uint64)
GlobalAlloc = _bind(_kernel32.GlobalAlloc, [wintypes.UINT, ctypes.c_size_t], wintypes.HGLOBAL)
GlobalLock = _bind(_kernel32.GlobalLock, [wintypes.HGLOBAL], ctypes.c_void_p)
GlobalUnlock = _bind(_kernel32.GlobalUnlock, [wintypes.HGLOBAL], wintypes.BOOL)
GlobalFree = _bind(_kernel32.GlobalFree, [wintypes.HGLOBAL], wintypes.HGLOBAL)

# User32
RegisterClassExW = _bind(_user32.RegisterClassExW, [ctypes.POINTER(WNDCLASSEXW)], wintypes.ATOM)
UnregisterClassW = _bind(
    _user32.UnregisterClassW, [wintypes.LPCWSTR, wintypes.HINSTANCE], wintypes.BOOL
)
CreateWindowExW = _bind(
    _user32.CreateWindowExW,
    [
        wintypes.DWORD,
        wintypes.LPCWSTR,
        wintypes.LPCWSTR,
        wintypes.DWORD,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        wintypes.HWND,
        wintypes.HMENU,
        wintypes.HINSTANCE,
        ctypes.c_void_p,
    ],
    wintypes.HWND,
)
DestroyWindow = _bind(_user32.DestroyWindow, [wintypes.HWND], wintypes.BOOL)
DefWindowProcW = _bind(
    _user32.DefWindowProcW, [wintypes.HWND, wintypes.UINT, WPARAM, LPARAM], LRESULT
)
CallWindowProcW = _bind(
    _user32.CallWindowProcW,
    [ctypes.c_void_p, wintypes.HWND, wintypes.UINT, WPARAM, LPARAM],
    LRESULT,
)
GetMessageW = _bind(
    _user32.GetMessageW,
    [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT],
    wintypes.BOOL,
)
TranslateMessage = _bind(_user32.TranslateMessage, [ctypes.POINTER(wintypes.MSG)], wintypes.BOOL)
DispatchMessageW = _bind(_user32.DispatchMessageW, [ctypes.POINTER(wintypes.MSG)], LRESULT)
PostQuitMessage = _bind(_user32.PostQuitMessage, [ctypes.c_int], None)
SendMessageW = _bind(_user32.SendMessageW, [wintypes.HWND, wintypes.UINT, WPARAM, LPARAM], LRESULT)
PostMessageW = _bind(
    _user32.PostMessageW, [wintypes.HWND, wintypes.UINT, WPARAM, LPARAM], wintypes.BOOL
)

ShowWindow = _bind(_user32.ShowWindow, [wintypes.HWND, ctypes.c_int], wintypes.BOOL)
SetWindowPos = _bind(
    _user32.SetWindowPos,
    [
        wintypes.HWND,
        wintypes.HWND,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        wintypes.UINT,
    ],
    wintypes.BOOL,
)
MoveWindow = _bind(
    _user32.MoveWindow,
    [wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.BOOL],
    wintypes.BOOL,
)
GetWindowRect = _bind(
    _user32.GetWindowRect, [wintypes.HWND, ctypes.POINTER(wintypes.RECT)], wintypes.BOOL
)
InvalidateRect = _bind(
    _user32.InvalidateRect,
    [wintypes.HWND, ctypes.POINTER(wintypes.RECT), wintypes.BOOL],
    wintypes.BOOL,
)
BeginPaint = _bind(_user32.BeginPaint, [wintypes.HWND, ctypes.POINTER(PAINTSTRUCT)], wintypes.HDC)
EndPaint = _bind(_user32.EndPaint, [wintypes.HWND, ctypes.POINTER(PAINTSTRUCT)], wintypes.BOOL)
GetDC = _bind(_user32.GetDC, [wintypes.HWND], wintypes.HDC)
ReleaseDC = _bind(_user32.ReleaseDC, [wintypes.HWND, wintypes.HDC], ctypes.c_int)

UpdateLayeredWindow = _bind(
    _user32.UpdateLayeredWindow,
    [
        wintypes.HWND,
        wintypes.HDC,
        ctypes.POINTER(wintypes.POINT),
        ctypes.POINTER(wintypes.SIZE),
        wintypes.HDC,
        ctypes.POINTER(wintypes.POINT),
        wintypes.COLORREF,
        ctypes.POINTER(BLENDFUNCTION),
        wintypes.DWORD,
    ],
    wintypes.BOOL,
)
SetLayeredWindowAttributes = _bind(
    _user32.SetLayeredWindowAttributes,
    [wintypes.HWND, wintypes.COLORREF, ctypes.c_ubyte, wintypes.DWORD],
    wintypes.BOOL,
)

if ctypes.sizeof(ctypes.c_void_p) == 8:
    GetWindowLongPtrW = _bind(
        _user32.GetWindowLongPtrW, [wintypes.HWND, ctypes.c_int], ctypes.c_ssize_t
    )
    SetWindowLongPtrW = _bind(
        _user32.SetWindowLongPtrW,
        [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t],
        ctypes.c_ssize_t,
    )
else:
    GetWindowLongPtrW = _bind(_user32.GetWindowLongW, [wintypes.HWND, ctypes.c_int], ctypes.c_long)
    SetWindowLongPtrW = _bind(
        _user32.SetWindowLongW, [wintypes.HWND, ctypes.c_int, ctypes.c_long], ctypes.c_long
    )

SetForegroundWindow = _bind(_user32.SetForegroundWindow, [wintypes.HWND], wintypes.BOOL)
SetFocus = _bind(_user32.SetFocus, [wintypes.HWND], wintypes.HWND)
SetCapture = _bind(_user32.SetCapture, [wintypes.HWND], wintypes.HWND)
ReleaseCapture = _bind(_user32.ReleaseCapture, [], wintypes.BOOL)
GetCursorPos = _bind(_user32.GetCursorPos, [ctypes.POINTER(wintypes.POINT)], wintypes.BOOL)
GetKeyState = _bind(_user32.GetKeyState, [ctypes.c_int], ctypes.c_short)
TrackMouseEvent = _bind(_user32.TrackMouseEvent, [ctypes.POINTER(TRACKMOUSEEVENT)], wintypes.BOOL)

SetTimer = _bind(
    _user32.SetTimer,
    [wintypes.HWND, ctypes.c_size_t, wintypes.UINT, ctypes.c_void_p],
    ctypes.c_size_t,
)
KillTimer = _bind(_user32.KillTimer, [wintypes.HWND, ctypes.c_size_t], wintypes.BOOL)

RegisterHotKey = _bind(
    _user32.RegisterHotKey,
    [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT],
    wintypes.BOOL,
)
UnregisterHotKey = _bind(_user32.UnregisterHotKey, [wintypes.HWND, ctypes.c_int], wintypes.BOOL)

MonitorFromWindow = _bind(
    _user32.MonitorFromWindow, [wintypes.HWND, wintypes.DWORD], wintypes.HMONITOR
)
MonitorFromPoint = _bind(
    _user32.MonitorFromPoint, [wintypes.POINT, wintypes.DWORD], wintypes.HMONITOR
)
GetMonitorInfoW = _bind(
    _user32.GetMonitorInfoW, [wintypes.HMONITOR, ctypes.POINTER(MONITORINFO)], wintypes.BOOL
)

LoadCursorW = _bind(_user32.LoadCursorW, [wintypes.HINSTANCE, ctypes.c_void_p], wintypes.HANDLE)
SetCursor = _bind(_user32.SetCursor, [wintypes.HANDLE], wintypes.HANDLE)
LoadImageW = _bind(
    _user32.LoadImageW,
    [
        wintypes.HINSTANCE,
        wintypes.LPCWSTR,
        wintypes.UINT,
        ctypes.c_int,
        ctypes.c_int,
        wintypes.UINT,
    ],
    wintypes.HANDLE,
)
DestroyIcon = _bind(_user32.DestroyIcon, [wintypes.HICON], wintypes.BOOL)

GetWindowTextLengthW = _bind(_user32.GetWindowTextLengthW, [wintypes.HWND], ctypes.c_int)
GetWindowTextW = _bind(
    _user32.GetWindowTextW, [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int], ctypes.c_int
)
SetWindowTextW = _bind(_user32.SetWindowTextW, [wintypes.HWND, wintypes.LPCWSTR], wintypes.BOOL)

CreatePopupMenu = _bind(_user32.CreatePopupMenu, [], wintypes.HMENU)
AppendMenuW = _bind(
    _user32.AppendMenuW,
    [wintypes.HMENU, wintypes.UINT, ctypes.c_size_t, wintypes.LPCWSTR],
    wintypes.BOOL,
)
TrackPopupMenuEx = _bind(
    _user32.TrackPopupMenuEx,
    [wintypes.HMENU, wintypes.UINT, ctypes.c_int, ctypes.c_int, wintypes.HWND, ctypes.c_void_p],
    wintypes.BOOL,
)
DestroyMenu = _bind(_user32.DestroyMenu, [wintypes.HMENU], wintypes.BOOL)

OpenClipboard = _bind(_user32.OpenClipboard, [wintypes.HWND], wintypes.BOOL)
EmptyClipboard = _bind(_user32.EmptyClipboard, [], wintypes.BOOL)
SetClipboardData = _bind(
    _user32.SetClipboardData, [wintypes.UINT, wintypes.HANDLE], wintypes.HANDLE
)
CloseClipboard = _bind(_user32.CloseClipboard, [], wintypes.BOOL)

GetSystemMetrics = _bind(_user32.GetSystemMetrics, [ctypes.c_int], ctypes.c_int)

# Optional DPI APIs (Windows 10+)
_SetProcessDpiAwarenessContext = getattr(_user32, "SetProcessDpiAwarenessContext", None)
if _SetProcessDpiAwarenessContext is not None:
    _bind(_SetProcessDpiAwarenessContext, [ctypes.c_void_p], wintypes.BOOL)
_SetProcessDPIAware = getattr(_user32, "SetProcessDPIAware", None)
if _SetProcessDPIAware is not None:
    _bind(_SetProcessDPIAware, [], wintypes.BOOL)
_GetDpiForWindow = getattr(_user32, "GetDpiForWindow", None)
if _GetDpiForWindow is not None:
    _bind(_GetDpiForWindow, [wintypes.HWND], wintypes.UINT)
_GetSystemMetricsForDpi = getattr(_user32, "GetSystemMetricsForDpi", None)
if _GetSystemMetricsForDpi is not None:
    _bind(_GetSystemMetricsForDpi, [ctypes.c_int, wintypes.UINT], ctypes.c_int)

# Gdi32
CreateCompatibleDC = _bind(_gdi32.CreateCompatibleDC, [wintypes.HDC], wintypes.HDC)
DeleteDC = _bind(_gdi32.DeleteDC, [wintypes.HDC], wintypes.BOOL)
CreateDIBSection = _bind(
    _gdi32.CreateDIBSection,
    [
        wintypes.HDC,
        ctypes.POINTER(BITMAPINFO),
        wintypes.UINT,
        ctypes.POINTER(ctypes.c_void_p),
        wintypes.HANDLE,
        wintypes.DWORD,
    ],
    wintypes.HBITMAP,
)
SelectObject = _bind(_gdi32.SelectObject, [wintypes.HDC, wintypes.HGDIOBJ], wintypes.HGDIOBJ)
DeleteObject = _bind(_gdi32.DeleteObject, [wintypes.HGDIOBJ], wintypes.BOOL)
BitBlt = _bind(
    _gdi32.BitBlt,
    [
        wintypes.HDC,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        wintypes.HDC,
        ctypes.c_int,
        ctypes.c_int,
        wintypes.DWORD,
    ],
    wintypes.BOOL,
)
CreateSolidBrush = _bind(_gdi32.CreateSolidBrush, [wintypes.COLORREF], wintypes.HBRUSH)
SetTextColor = _bind(_gdi32.SetTextColor, [wintypes.HDC, wintypes.COLORREF], wintypes.COLORREF)
SetBkColor = _bind(_gdi32.SetBkColor, [wintypes.HDC, wintypes.COLORREF], wintypes.COLORREF)
GetTextMetricsW = _bind(
    _gdi32.GetTextMetricsW, [wintypes.HDC, ctypes.POINTER(TEXTMETRICW)], wintypes.BOOL
)
CreateFontW = _bind(
    _gdi32.CreateFontW,
    [
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.LPCWSTR,
    ],
    wintypes.HFONT,
)

# Shell32
Shell_NotifyIconW = _bind(
    _shell32.Shell_NotifyIconW, [wintypes.DWORD, ctypes.POINTER(NOTIFYICONDATAW)], wintypes.BOOL
)
ShellExecuteW = _bind(
    _shell32.ShellExecuteW,
    [
        wintypes.HWND,
        wintypes.LPCWSTR,
        wintypes.LPCWSTR,
        wintypes.LPCWSTR,
        wintypes.LPCWSTR,
        ctypes.c_int,
    ],
    wintypes.HINSTANCE,
)
_SetAppUserModelID = getattr(_shell32, "SetCurrentProcessExplicitAppUserModelID", None)
if _SetAppUserModelID is not None:
    _bind(_SetAppUserModelID, [wintypes.LPCWSTR], ctypes.c_long)


# ---------------------------------------------------------------------------
# Low-level Helpers
# ---------------------------------------------------------------------------
def _lo_signed(val: int) -> int:
    v = val & 0xFFFF
    return v - 0x10000 if v >= 0x8000 else v


def _hi_signed(val: int) -> int:
    v = (val >> 16) & 0xFFFF
    return v - 0x10000 if v >= 0x8000 else v


def _ctrl_down() -> bool:
    return bool(GetKeyState(VK_CONTROL) & 0x8000)


def _enable_per_monitor_dpi() -> None:
    if _SetProcessDpiAwarenessContext is not None and _SetProcessDpiAwarenessContext(
        ctypes.c_void_p(-4)
    ):
        return
    if _SetProcessDPIAware is not None:
        _SetProcessDPIAware()


def _get_window_dpi(hwnd: int) -> int:
    if _GetDpiForWindow is not None and hwnd:
        dpi = int(_GetDpiForWindow(hwnd))
        if dpi >= 96:
            return dpi
    return 96


def _get_work_area(hwnd: int | None = None) -> tuple[int, int, int, int]:
    if hwnd:
        hmon = MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST)
    else:
        pt = wintypes.POINT(0, 0)
        hmon = MonitorFromPoint(pt, MONITOR_DEFAULTTONEAREST)
    mi = MONITORINFO()
    mi.cbSize = ctypes.sizeof(MONITORINFO)
    if hmon and GetMonitorInfoW(hmon, ctypes.byref(mi)):
        rc = mi.rcWork
        return int(rc.left), int(rc.top), int(rc.right), int(rc.bottom)
    return 0, 0, 1920, 1040


def _copy_text_to_clipboard(hwnd: int, text: str) -> bool:
    if not OpenClipboard(hwnd):
        return False
    try:
        EmptyClipboard()
        encoded = (text + "\0").encode("utf-16-le")
        hmem = GlobalAlloc(GMEM_MOVEABLE, len(encoded))
        if not hmem:
            return False
        ptr = GlobalLock(hmem)
        if not ptr:
            GlobalFree(hmem)
            return False
        try:
            ctypes.memmove(ptr, encoded, len(encoded))
        finally:
            GlobalUnlock(hmem)
        if not SetClipboardData(CF_UNICODETEXT, hmem):
            GlobalFree(hmem)
            return False
        return True
    finally:
        CloseClipboard()


def _pt_in_rect(px: int, py: int, rect: tuple[int, int, int, int] | None) -> bool:
    if rect is None:
        return False
    x0, y0, x1, y1 = rect
    return x0 <= px <= x1 and y0 <= py <= y1


# ---------------------------------------------------------------------------
# Dual-Surface JotPill v0.2 Application Controller
# ---------------------------------------------------------------------------
class JotPillApp:
    """Single-process native Win32 dual-surface floating Todo app."""

    __slots__ = (
        "_hinst",
        "_gdip",
        "_cfg",
        "_theme",
        "_tasks",
        "_undo",
        "_dpi",
        "_scale",
        "_pill_hwnd",
        "_card_hwnd",
        "_edit_hwnd",
        "_orig_edit_proc",
        "_pill_proc",
        "_card_proc",
        "_edit_proc",
        "_cursor_arrow",
        "_cursor_ibeam",
        "_cursor_hand",
        "_edit_font",
        "_edit_brush",
        "_tray_icon",
        "_icon_big",
        "_icon_small",
        "_tray_added",
        "_hotkey_registered",
        "_has_win11_corners",
        "_card_dc",
        "_card_bmp",
        "_card_old_bmp",
        "_card_buf_w",
        "_card_buf_h",
        "_card_fonts",
        "_pill_hover",
        "_pill_tracking",
        "_pill_down",
        "_pill_dragging",
        "_drag_start_cursor",
        "_drag_start_win",
        "_focus_idx",
        "_pill_osd_text",
        "_tuck_side",
        "_tucked",
        "_tuck_animating",
        "_tuck_start_ms",
        "_tuck_start_x",
        "_tuck_target_x",
        "_tuck_target_state",
        "_tuck_y",
        "_expanded",
        "_in_menu",
        "_ime_composing",
        "_edit_focused",
        "_editing_orig_idx",
        "_filter_mode",
        "_scroll_y",
        "_selected_row",
        "_show_undo_btn",
        "_hover_state",
        "_card_tracking",
        "_card_dragging",
        "_ram_label",
        "_animating",
        "_anim_start_ms",
        "_anim_x",
        "_anim_start_y",
        "_anim_target_y",
        "_check_anim_orig_idx",
        "_check_anim_start_ms",
        "_check_anim_t",
        "_check_anim_target_done",
        "_hit_rects",
        "_visible_items",
    )

    def __init__(self) -> None:
        self._hinst = GetModuleHandleW(None)
        self._gdip = GdiplusSession()

        self._cfg: Config = load_config()
        self._theme: Theme = get_theme(self._cfg.theme)
        self._tasks: list[Task] = load_tasks()
        self._undo = UndoStack(maxlen=5)

        self._dpi: int = 96
        self._scale: float = 1.0

        # Window handles
        self._pill_hwnd: int = 0
        self._card_hwnd: int = 0
        self._edit_hwnd: int = 0
        self._orig_edit_proc: int = 0

        # Keep WNDPROC ctypes callbacks alive for app lifetime
        self._pill_proc = WNDPROC(self._on_pill_msg)
        self._card_proc = WNDPROC(self._on_card_msg)
        self._edit_proc = WNDPROC(self._on_edit_msg)

        # Cursors
        self._cursor_arrow = LoadCursorW(None, ctypes.c_void_p(IDC_ARROW))
        self._cursor_ibeam = LoadCursorW(None, ctypes.c_void_p(IDC_IBEAM))
        self._cursor_hand = LoadCursorW(None, ctypes.c_void_p(IDC_HAND))

        # GDI resources
        self._edit_font: int = 0
        self._edit_brush: int = 0
        self._tray_icon: int = 0
        self._icon_big: int = 0
        self._icon_small: int = 0
        self._tray_added: bool = False
        self._hotkey_registered: bool = False
        self._has_win11_corners: bool = False

        # Cached CardWindow backbuffer & GDI+ fonts (freed immediately on collapse!)
        self._card_dc: int = 0
        self._card_bmp: int = 0
        self._card_old_bmp: int = 0
        self._card_buf_w: int = 0
        self._card_buf_h: int = 0
        self._card_fonts: tuple[tuple[ctypes.c_void_p, ctypes.c_void_p], ...] | None = None

        # Pill state
        self._pill_hover: bool = False
        self._pill_tracking: bool = False
        self._pill_down: bool = False
        self._pill_dragging: bool = False
        self._drag_start_cursor: tuple[int, int] = (0, 0)
        self._drag_start_win: tuple[int, int] = (0, 0)
        self._focus_idx: int = 0
        self._pill_osd_text: str = ""

        # Edge Auto-Tuck state
        self._tuck_side: str = ""  # "" | "left" | "right"
        self._tucked: bool = False
        self._tuck_animating: bool = False
        self._tuck_start_ms: int = 0
        self._tuck_start_x: int = 0
        self._tuck_target_x: int = 0
        self._tuck_target_state: bool = False
        self._tuck_y: int = 0

        # Card state
        self._expanded: bool = False
        self._in_menu: bool = False
        self._ime_composing: bool = False
        self._edit_focused: bool = False
        self._editing_orig_idx: int | None = None
        self._filter_mode: str = "all"
        self._scroll_y: int = 0
        self._selected_row: int = -1
        self._show_undo_btn: bool = False
        # Logical hover tuple: (zone, row_idx, row_action)
        self._hover_state: tuple[str, int, str] = ("", -1, "")
        self._card_tracking: bool = False
        self._card_dragging: bool = False
        self._ram_label: str = "-- MB RAM"

        # Expand animation state (120ms -> immediate KillTimer)
        self._animating: bool = False
        self._anim_start_ms: int = 0
        self._anim_x: int = 0
        self._anim_start_y: int = 0
        self._anim_target_y: int = 0

        # Tactile checkbox animation state (160ms -> immediate KillTimer)
        self._check_anim_orig_idx: int | None = None
        self._check_anim_start_ms: int = 0
        self._check_anim_t: float = 0.0
        self._check_anim_target_done: bool = True

        self._hit_rects: dict[str, tuple[int, int, int, int]] = {}
        self._visible_items: list[tuple[int, Task]] = []

    # -----------------------------------------------------------------------
    # Scaling & Geometry Helpers
    # -----------------------------------------------------------------------
    def _px(self, logical: float) -> int:
        return max(1, int(round(logical * self._scale)))

    def _fpx(self, logical: float) -> float:
        return float(logical) * self._scale

    def _pill_logical_size(self) -> tuple[int, int]:
        capsule_w = PILL_FOCUS_W if self._cfg.pill_mode == "focus" else PILL_COMPACT_W
        return capsule_w + PILL_PAD * 2, PILL_H + PILL_PAD * 2

    def _pill_pixel_size(self) -> tuple[int, int]:
        lw, lh = self._pill_logical_size()
        return self._px(lw), self._px(lh)

    def _card_pixel_size(self) -> tuple[int, int]:
        return self._px(CARD_W), self._px(CARD_H)

    def _default_pill_pos(self) -> tuple[int, int]:
        wl, wt, wr, wb = _get_work_area(self._pill_hwnd or None)
        pw, ph = self._pill_pixel_size()
        margin_x = self._px(18)
        margin_y = self._px(14)
        x = wr - pw - margin_x
        y = wt + margin_y
        return clamp_rect_pos(x, y, pw, ph, wl, wt, wr, wb, margin=self._px(4))

    def _get_pill_pos(self) -> tuple[int, int]:
        rc = wintypes.RECT()
        if self._pill_hwnd and GetWindowRect(self._pill_hwnd, ctypes.byref(rc)):
            return int(rc.left), int(rc.top)
        if self._cfg.x is not None and self._cfg.y is not None:
            return int(self._cfg.x), int(self._cfg.y)
        return self._default_pill_pos()

    def _get_untucked_pill_pos(self) -> tuple[int, int]:
        pw, ph = self._pill_pixel_size()
        wl, wt, wr, wb = _get_work_area(self._pill_hwnd or None)
        if self._cfg.x is not None and self._cfg.y is not None:
            return clamp_rect_pos(self._cfg.x, self._cfg.y, pw, ph, wl, wt, wr, wb, margin=0)
        if not self._tucked:
            return self._get_pill_pos()
        return self._default_pill_pos()

    def _detect_tuck_side(self, x: int, width: int) -> str:
        if not self._cfg.edge_tuck:
            return ""
        wl, _, wr, _ = _get_work_area(self._pill_hwnd or None)
        thresh = self._px(24)
        if abs(x - wl) <= thresh:
            return "left"
        if abs((wr - width) - x) <= thresh:
            return "right"
        return ""

    def _tucked_x_for_side(self, side: str, width: int) -> int:
        wl, _, wr, _ = _get_work_area(self._pill_hwnd or None)
        pad_px = self._px(PILL_PAD)
        vis_px = self._px(TUCK_VISIBLE_W)
        if side == "right":
            return wr - pad_px - vis_px
        return wl - (width - pad_px - vis_px)

    def _sync_visible_items(self) -> None:
        self._visible_items = filter_and_sort_tasks(self._tasks, mode=self._filter_mode)
        self._clamp_scroll()
        if not self._visible_items:
            self._selected_row = -1
        elif self._selected_row >= len(self._visible_items):
            self._selected_row = len(self._visible_items) - 1

    def _clamp_scroll(self) -> None:
        list_h = self._px(LIST_BOTTOM - LIST_TOP)
        content_h = len(self._visible_items) * self._px(ROW_H)
        max_scroll = max(0, content_h - list_h)
        if self._scroll_y < 0:
            self._scroll_y = 0
        elif self._scroll_y > max_scroll:
            self._scroll_y = max_scroll

    def _ensure_selected_visible(self) -> None:
        if self._selected_row < 0:
            return
        row_h = self._px(ROW_H)
        list_h = self._px(LIST_BOTTOM - LIST_TOP)
        top = self._selected_row * row_h
        bot = top + row_h
        if top < self._scroll_y:
            self._scroll_y = top
        elif bot > self._scroll_y + list_h:
            self._scroll_y = bot - list_h
        self._clamp_scroll()

    def _refresh_ram_label(self) -> None:
        mem = get_process_memory_bytes()
        if mem is not None:
            ws_mb = mem[0] / (1024.0 * 1024.0)
            self._ram_label = f"{ws_mb:.1f} MB RAM"

    # -----------------------------------------------------------------------
    # Startup & Lifecycle
    # -----------------------------------------------------------------------
    def start(self) -> int:
        if _SetAppUserModelID is not None:
            _SetAppUserModelID(APP_USER_MODEL_ID)
        _enable_per_monitor_dpi()
        self._register_classes()
        self._create_windows()
        self._apply_window_icons()
        self._setup_tray()
        self._register_global_hotkey()

        # Check initial edge-tuck state
        px, py = self._get_untucked_pill_pos()
        pw, _ = self._pill_pixel_size()
        self._tuck_side = self._detect_tuck_side(px, pw)
        self._tucked = bool(self._tuck_side)
        if self._tucked:
            tx = self._tucked_x_for_side(self._tuck_side, pw)
            self._render_pill(override_pos=(tx, py))
        else:
            self._render_pill()
        ShowWindow(self._pill_hwnd, SW_SHOWNOACTIVATE)

        # Freeze permanent startup objects out of cyclic GC & trim working set immediately
        gc.collect()
        gc.freeze()
        heap_minimize()
        empty_working_set()

        # Strictly event-driven message loop (0.0% idle CPU)
        msg = wintypes.MSG()
        while GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            TranslateMessage(ctypes.byref(msg))
            DispatchMessageW(ctypes.byref(msg))
        return int(msg.wParam)

    def _register_classes(self) -> None:
        wc_pill = WNDCLASSEXW()
        wc_pill.cbSize = ctypes.sizeof(WNDCLASSEXW)
        wc_pill.style = CS_HREDRAW | CS_VREDRAW
        wc_pill.lpfnWndProc = self._pill_proc
        wc_pill.hInstance = self._hinst
        wc_pill.hCursor = self._cursor_arrow
        wc_pill.lpszClassName = PILL_WINDOW_CLASS
        RegisterClassExW(ctypes.byref(wc_pill))

        wc_card = WNDCLASSEXW()
        wc_card.cbSize = ctypes.sizeof(WNDCLASSEXW)
        wc_card.style = CS_HREDRAW | CS_VREDRAW | CS_DBLCLKS
        wc_card.lpfnWndProc = self._card_proc
        wc_card.hInstance = self._hinst
        wc_card.hCursor = self._cursor_arrow
        wc_card.lpszClassName = CARD_WINDOW_CLASS
        RegisterClassExW(ctypes.byref(wc_card))

    def _create_windows(self) -> None:
        wl, wt, wr, wb = _get_work_area(None)
        pw, ph = self._pill_pixel_size()
        if self._cfg.x is not None and self._cfg.y is not None:
            px, py = clamp_rect_pos(self._cfg.x, self._cfg.y, pw, ph, wl, wt, wr, wb, margin=0)
        else:
            px, py = self._default_pill_pos()

        # Surface A: PillWindow (layered PARGB capsule); Surface B created lazily on first expand!
        self._pill_hwnd = int(
            CreateWindowExW(
                WS_EX_TOPMOST | WS_EX_TOOLWINDOW | WS_EX_LAYERED,
                PILL_WINDOW_CLASS,
                "JotPill",
                WS_POPUP,
                px,
                py,
                pw,
                ph,
                None,
                None,
                self._hinst,
                None,
            )
        )
        if not self._pill_hwnd:
            raise RuntimeError("Failed to create PillWindow")

        self._dpi = _get_window_dpi(self._pill_hwnd)
        self._scale = self._dpi / 96.0
        pw, ph = self._pill_pixel_size()
        wl, wt, wr, wb = _get_work_area(self._pill_hwnd)
        if self._cfg.x is not None and self._cfg.y is not None:
            px, py = clamp_rect_pos(self._cfg.x, self._cfg.y, pw, ph, wl, wt, wr, wb, margin=0)
        else:
            px, py = self._default_pill_pos()
        SetWindowPos(self._pill_hwnd, HWND_TOPMOST, px, py, pw, ph, SWP_NOACTIVATE)

    def _ensure_card_window(self) -> None:
        """Lazily create Surface B (`CardWindow` + native EDIT + DWM chrome) on first expand."""
        if self._card_hwnd:
            return
        px, py = self._get_untucked_pill_pos()
        cw, ch = self._card_pixel_size()
        self._card_hwnd = int(
            CreateWindowExW(
                WS_EX_TOPMOST | WS_EX_TOOLWINDOW,
                CARD_WINDOW_CLASS,
                "JotPill",
                WS_POPUP | WS_CLIPCHILDREN,
                px,
                py,
                cw,
                ch,
                None,
                None,
                self._hinst,
                None,
            )
        )
        if not self._card_hwnd:
            raise RuntimeError("Failed to create CardWindow")

        self._has_win11_corners = apply_dwm_chrome(self._card_hwnd, self._theme)
        if self._icon_small:
            SendMessageW(self._card_hwnd, WM_SETICON, ICON_SMALL, self._icon_small)
        if self._icon_big:
            SendMessageW(self._card_hwnd, WM_SETICON, ICON_BIG, self._icon_big)
        self._create_edit_control()
        self._update_card_hit_rects()

    def _create_edit_control(self) -> None:
        self._edit_hwnd = int(
            CreateWindowExW(
                0,
                "EDIT",
                "",
                WS_CHILD | WS_VISIBLE | ES_AUTOHSCROLL,
                self._px(36),
                self._px(58),
                self._px(CARD_W - 54),
                self._px(20),
                self._card_hwnd,
                None,
                self._hinst,
                None,
            )
        )
        if not self._edit_hwnd:
            return
        self._rebuild_edit_gdi_resources()
        self._layout_edit_control()
        cue = ctypes.create_unicode_buffer("添加待办… 支持 #标签 @时间 !1 !2")
        SendMessageW(
            self._edit_hwnd,
            EM_SETCUEBANNER,
            1,
            ctypes.cast(cue, ctypes.c_void_p).value or 0,
        )
        proc_ptr = ctypes.cast(self._edit_proc, ctypes.c_void_p).value
        if proc_ptr:
            self._orig_edit_proc = int(SetWindowLongPtrW(self._edit_hwnd, GWLP_WNDPROC, proc_ptr))

    def _rebuild_edit_gdi_resources(self) -> None:
        if self._edit_font:
            DeleteObject(self._edit_font)
            self._edit_font = 0
        if self._edit_brush:
            DeleteObject(self._edit_brush)
            self._edit_brush = 0

        font_h = -self._px(13.5)
        self._edit_font = int(
            CreateFontW(
                font_h,
                0,
                0,
                0,
                FW_NORMAL,
                0,
                0,
                0,
                DEFAULT_CHARSET,
                OUT_DEFAULT_PRECIS,
                CLIP_DEFAULT_PRECIS,
                CLEARTYPE_QUALITY,
                DEFAULT_PITCH,
                self._gdip.font_name,
            )
        )
        self._edit_brush = int(CreateSolidBrush(colorref(self._theme.input_bg)))
        if self._edit_hwnd and self._edit_font:
            SendMessageW(self._edit_hwnd, WM_SETFONT, self._edit_font, 1)

    def _measure_edit_line_height(self) -> int:
        """Measure actual GDI font metrics across 100%-200% DPI so CJK/descenders never clip."""
        fallback = self._px(19)
        if not self._edit_hwnd or not self._edit_font:
            return fallback
        hdc = GetDC(self._edit_hwnd)
        if not hdc:
            return fallback
        try:
            old = SelectObject(hdc, self._edit_font)
            tm = TEXTMETRICW()
            ok = GetTextMetricsW(hdc, ctypes.byref(tm))
            SelectObject(hdc, old)
            if ok and tm.tmHeight > 0:
                return int(tm.tmHeight) + max(2, self._px(2))
            return fallback
        finally:
            ReleaseDC(self._edit_hwnd, hdc)

    def _layout_edit_control(self) -> None:
        if not self._edit_hwnd:
            return
        shell_top = self._px(INPUT_TOP + 4)
        shell_h = self._px(34)
        eh = min(shell_h - self._px(6), self._measure_edit_line_height())
        ey = shell_top + max(1, (shell_h - eh) // 2)
        ex = self._px(36)
        right_reserve = self._px(108) if self._editing_orig_idx is not None else self._px(18)
        ew = max(self._px(60), self._px(CARD_W) - ex - right_reserve)
        MoveWindow(self._edit_hwnd, ex, ey, ew, eh, True)

    def _update_card_hit_rects(self) -> None:
        s = self._scale
        btn_sz = int(round(26 * s))
        gap = int(round(4 * s))
        top_y = int(round(9 * s))
        right_edge = self._px(CARD_W - 10)

        collapse_r = (right_edge - btn_sz, top_y, right_edge, top_y + btn_sz)
        pin_r = (collapse_r[0] - gap - btn_sz, top_y, collapse_r[0] - gap, top_y + btn_sz)
        mode_r = (pin_r[0] - gap - btn_sz, top_y, pin_r[0] - gap, top_y + btn_sz)
        theme_r = (mode_r[0] - gap - btn_sz, top_y, mode_r[0] - gap, top_y + btn_sz)

        tab_x = self._px(12)
        tab_w = self._px(CARD_W - 24)
        tab_y = self._px(TABS_TOP)
        tab_h = self._px(26)
        seg_w = tab_w // 3
        tab_all = (tab_x, tab_y, tab_x + seg_w, tab_y + tab_h)
        tab_active = (tab_x + seg_w, tab_y, tab_x + seg_w * 2, tab_y + tab_h)
        tab_done = (tab_x + seg_w * 2, tab_y, tab_x + tab_w, tab_y + tab_h)

        input_r = (
            self._px(12),
            self._px(INPUT_TOP + 4),
            self._px(CARD_W - 12),
            self._px(INPUT_TOP + 38),
        )
        clear_r = (
            self._px(CARD_W - 88),
            self._px(LIST_BOTTOM + 2),
            self._px(CARD_W - 10),
            self._px(CARD_H - 2),
        )
        undo_r = (
            self._px(CARD_W - 150),
            self._px(LIST_BOTTOM + 2),
            self._px(CARD_W - 92),
            self._px(CARD_H - 2),
        )

        self._hit_rects = {
            "btn_theme": theme_r,
            "btn_mode": mode_r,
            "btn_pin": pin_r,
            "btn_collapse": collapse_r,
            "header_drag": (0, 0, theme_r[0] - self._px(4), self._px(HEADER_H)),
            "input_shell": input_r,
            "tab_all": tab_all,
            "tab_active": tab_active,
            "tab_done": tab_done,
            "btn_clear": clear_r,
            "btn_undo": undo_r,
        }

    # -----------------------------------------------------------------------
    # Window Icons (`.ico` via LoadImageW), Tray Icon & Global Hotkey
    # -----------------------------------------------------------------------
    def _metric_for_dpi(self, metric: int) -> int:
        if _GetSystemMetricsForDpi is not None:
            return max(16, int(_GetSystemMetricsForDpi(metric, self._dpi)))
        return max(16, int(GetSystemMetrics(metric)))

    def _load_ico_handle(self, size: int) -> int:
        ico_path = get_icon_path()
        if os.path.isfile(ico_path):
            h = LoadImageW(None, ico_path, IMAGE_ICON, size, size, LR_LOADFROMFILE)
            if h:
                return int(h)
        return 0

    def _apply_window_icons(self) -> None:
        sm_sz = self._metric_for_dpi(SM_CXSMICON)
        big_sz = self._metric_for_dpi(SM_CXICON)
        new_small = self._load_ico_handle(sm_sz) or create_procedural_tray_icon(self._theme, sm_sz)
        new_big = self._load_ico_handle(big_sz) or create_procedural_tray_icon(self._theme, big_sz)

        old_small, old_big = self._icon_small, self._icon_big
        self._icon_small = new_small
        self._icon_big = new_big

        for hwnd in (self._pill_hwnd, self._card_hwnd):
            if hwnd:
                if self._icon_small:
                    SendMessageW(hwnd, WM_SETICON, ICON_SMALL, self._icon_small)
                if self._icon_big:
                    SendMessageW(hwnd, WM_SETICON, ICON_BIG, self._icon_big)

        if old_small:
            DestroyIcon(old_small)
        if old_big:
            DestroyIcon(old_big)

    def _setup_tray(self) -> None:
        sm_sz = self._metric_for_dpi(SM_CXSMICON)
        new_icon = self._load_ico_handle(sm_sz) or create_procedural_tray_icon(self._theme, sm_sz)
        old_icon = self._tray_icon
        self._tray_icon = new_icon

        nid = NOTIFYICONDATAW()
        nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
        nid.hWnd = self._pill_hwnd
        nid.uID = TRAY_UID
        nid.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP
        nid.uCallbackMessage = WM_JOTPILL_TRAY
        nid.hIcon = self._tray_icon
        nid.szTip = "JotPill — Floating Todo"

        action = NIM_MODIFY if self._tray_added else NIM_ADD
        if Shell_NotifyIconW(action, ctypes.byref(nid)):
            self._tray_added = True
        if old_icon:
            DestroyIcon(old_icon)

    def _remove_tray(self) -> None:
        if self._tray_added and self._pill_hwnd:
            nid = NOTIFYICONDATAW()
            nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
            nid.hWnd = self._pill_hwnd
            nid.uID = TRAY_UID
            Shell_NotifyIconW(NIM_DELETE, ctypes.byref(nid))
            self._tray_added = False
        if self._tray_icon:
            DestroyIcon(self._tray_icon)
            self._tray_icon = 0

    def _register_global_hotkey(self) -> None:
        if self._hotkey_registered and self._pill_hwnd:
            UnregisterHotKey(self._pill_hwnd, HOTKEY_ID)
            self._hotkey_registered = False
        parsed = parse_hotkey(self._cfg.hotkey)
        if parsed is None or not self._pill_hwnd:
            return
        mods, vk = parsed
        if RegisterHotKey(self._pill_hwnd, HOTKEY_ID, mods | MOD_NOREPEAT, vk):
            self._hotkey_registered = True

    # -----------------------------------------------------------------------
    # Reusable CardWindow Backbuffer & Cached GDI+ Fonts (Disposed on Collapse!)
    # -----------------------------------------------------------------------
    def _ensure_card_backbuffer(self, hdc: int, w: int, h: int) -> int:
        if self._card_dc and self._card_bmp and self._card_buf_w == w and self._card_buf_h == h:
            return self._card_dc
        self._release_card_backbuffer()
        self._card_dc = int(CreateCompatibleDC(hdc))
        bmi = BITMAPINFO()
        bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        bmi.bmiHeader.biWidth = w
        bmi.bmiHeader.biHeight = -h
        bmi.bmiHeader.biPlanes = 1
        bmi.bmiHeader.biBitCount = 32
        bmi.bmiHeader.biCompression = BI_RGB
        bits_ptr = ctypes.c_void_p(0)
        self._card_bmp = int(
            CreateDIBSection(
                self._card_dc, ctypes.byref(bmi), DIB_RGB_COLORS, ctypes.byref(bits_ptr), None, 0
            )
        )
        self._card_old_bmp = int(SelectObject(self._card_dc, self._card_bmp))
        self._card_buf_w = w
        self._card_buf_h = h
        return self._card_dc

    def _release_card_backbuffer(self) -> None:
        if self._card_dc:
            if self._card_old_bmp:
                SelectObject(self._card_dc, self._card_old_bmp)
                self._card_old_bmp = 0
            if self._card_bmp:
                DeleteObject(self._card_bmp)
                self._card_bmp = 0
            DeleteDC(self._card_dc)
            self._card_dc = 0
            self._card_buf_w = 0
            self._card_buf_h = 0

    def _ensure_card_fonts(self) -> tuple[tuple[ctypes.c_void_p, ctypes.c_void_p], ...]:
        if self._card_fonts is None:
            fn = self._gdip.font_name
            self._card_fonts = (
                create_font(fn, self._fpx(14.0), bold=True),  # 0: title
                create_font(fn, self._fpx(12.8), bold=False),  # 1: body
                create_font(fn, self._fpx(11.0), bold=False),  # 2: small
                create_font(fn, self._fpx(10.2), bold=True),  # 3: chip / badge
                create_font(fn, self._fpx(10.0), bold=False),  # 4: tooltip
            )
        return self._card_fonts

    def _release_card_fonts(self) -> None:
        if self._card_fonts is not None:
            for fam, fnt in self._card_fonts:
                delete_font(fam, fnt)
            self._card_fonts = None

    def _release_card_resources(self) -> None:
        """Deterministically free all CardWindow GDI & GDI+ cached buffers/fonts."""
        self._release_card_backbuffer()
        self._release_card_fonts()

    # -----------------------------------------------------------------------
    # Surface A: PillWindow Rendering (32-bit PARGB + Micro-Gradient + Edge Tuck)
    # -----------------------------------------------------------------------
    def _render_pill(self, override_pos: tuple[int, int] | None = None) -> None:
        if not self._pill_hwnd:
            return
        w, h = self._pill_pixel_size()
        if override_pos is not None:
            px, py = override_pos
        elif self._tucked and self._tuck_side:
            _, py = self._get_untucked_pill_pos()
            px = self._tucked_x_for_side(self._tuck_side, w)
        else:
            px, py = self._get_pill_pos()
            wl, wt, wr, wb = _get_work_area(self._pill_hwnd)
            px, py = clamp_rect_pos(px, py, w, h, wl, wt, wr, wb, margin=0)

        screen_dc = GetDC(0)
        mem_dc = CreateCompatibleDC(screen_dc)
        bmi = BITMAPINFO()
        bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        bmi.bmiHeader.biWidth = w
        bmi.bmiHeader.biHeight = -h
        bmi.bmiHeader.biPlanes = 1
        bmi.bmiHeader.biBitCount = 32
        bmi.bmiHeader.biCompression = BI_RGB

        bits_ptr = ctypes.c_void_p(0)
        hbmp = CreateDIBSection(
            mem_dc, ctypes.byref(bmi), DIB_RGB_COLORS, ctypes.byref(bits_ptr), None, 0
        )
        if not hbmp or not bits_ptr.value:
            DeleteDC(mem_dc)
            ReleaseDC(0, screen_dc)
            return

        old_bmp = SelectObject(mem_dc, hbmp)
        gp_bmp = ctypes.c_void_p(0)
        g = ctypes.c_void_p(0)
        try:
            GdipCreateBitmapFromScan0(
                w, h, w * 4, PIXEL_FORMAT_32BPP_PARGB, bits_ptr, ctypes.byref(gp_bmp)
            )
            GdipGetImageGraphicsContext(gp_bmp, ctypes.byref(g))
            configure_graphics(g, clear_type=False)
            GdipGraphicsClear(g, 0x00000000)

            self._paint_pill_vector(g, float(w), float(h))

            GdipDeleteGraphics(g)
            g = ctypes.c_void_p(0)
            GdipDisposeImage(gp_bmp)
            gp_bmp = ctypes.c_void_p(0)

            pt_dst = wintypes.POINT(px, py)
            pt_src = wintypes.POINT(0, 0)
            sz = wintypes.SIZE(w, h)
            const_alpha = max(120, min(255, int(round(255.0 * (self._cfg.opacity / 100.0)))))
            blend = BLENDFUNCTION(AC_SRC_OVER, 0, const_alpha, AC_SRC_ALPHA)
            UpdateLayeredWindow(
                self._pill_hwnd,
                screen_dc,
                ctypes.byref(pt_dst),
                ctypes.byref(sz),
                mem_dc,
                ctypes.byref(pt_src),
                0,
                ctypes.byref(blend),
                ULW_ALPHA,
            )
        finally:
            if g.value:
                GdipDeleteGraphics(g)
            if gp_bmp.value:
                GdipDisposeImage(gp_bmp)
            SelectObject(mem_dc, old_bmp)
            DeleteObject(hbmp)
            DeleteDC(mem_dc)
            ReleaseDC(0, screen_dc)

    def _paint_pill_vector(self, g: ctypes.c_void_p, w: float, h: float) -> None:
        s = self._scale
        th = self._theme
        pad = self._fpx(PILL_PAD)
        cap_x = pad
        cap_y = pad
        cap_w = w - pad * 2.0
        cap_h = h - pad * 2.0
        radius = cap_h * 0.5

        # 1. Multi-stop soft ambient shadow
        draw_soft_capsule_shadow(g, cap_x, cap_y, cap_w, cap_h, radius, s, th.is_dark)

        # 2. 2-stop vertical micro-gradient glassmorphism surface (+6% top -> -4% bottom)
        top_rgb = adjust_rgb(th.pill_bg, 0.06 if th.is_dark else 0.03)
        bot_rgb = adjust_rgb(th.pill_bg, -0.04)
        fill_rounded_rect_gradient(
            g,
            cap_x,
            cap_y,
            cap_w,
            cap_h,
            radius,
            argb(top_rgb, th.pill_alpha),
            argb(bot_rgb, th.pill_alpha),
        )

        # 3. Directional top-lit 1px specular inner glass rim
        top_a = th.pill_hover_border_alpha if self._pill_hover else th.pill_border_alpha
        bot_a = max(10, top_a // 3)
        draw_specular_capsule_border(
            g,
            cap_x + 0.5 * s,
            cap_y + 0.5 * s,
            cap_w - 1.0 * s,
            cap_h - 1.0 * s,
            radius - 0.5 * s,
            argb(th.pill_border_rgb, top_a),
            argb(th.pill_border_rgb, bot_a),
            max(1.0, 1.05 * s),
        )

        # If sitting tucked at a screen edge, accent the 12px visible handle tab
        if self._tucked and not self._tuck_animating and self._tuck_side:
            bar_w = self._fpx(3.2)
            bar_h = self._fpx(16.0)
            bar_y = cap_y + (cap_h - bar_h) * 0.5
            bar_x = (
                cap_x + self._fpx(4.2)
                if self._tuck_side == "right"
                else cap_x + cap_w - self._fpx(4.2) - bar_w
            )
            fill_rounded_rect(
                g,
                bar_x - self._fpx(1.5),
                bar_y - self._fpx(1.5),
                bar_w + self._fpx(3.0),
                bar_h + self._fpx(3.0),
                (bar_w + self._fpx(3.0)) * 0.5,
                argb(th.accent, 55),
            )
            fill_rounded_rect(g, bar_x, bar_y, bar_w, bar_h, bar_w * 0.5, argb(th.accent, 255))
            return

        # 4. Left Circular Progress Ring (16x16 logical, 2.2px rounded-cap stroke)
        total, pending, done = count_stats(self._tasks)
        focus_list = get_focus_tasks(self._tasks)
        progress = (done / total) if total > 0 else 1.0

        ring_cx = cap_x + self._fpx(19.0)
        ring_cy = cap_y + cap_h * 0.5
        ring_d = self._fpx(16.0)
        draw_progress_ring(
            g,
            ring_cx,
            ring_cy,
            ring_d,
            self._fpx(2.2),
            progress,
            argb(th.ring_track_rgb, th.ring_track_alpha),
            argb(th.accent, 255),
        )

        if pending > 0:
            fill_circle(g, ring_cx, ring_cy, self._fpx(4.2), argb(th.accent, 62))
            fill_circle(g, ring_cx, ring_cy, self._fpx(2.3), argb(th.accent, 255))
        else:
            draw_checkmark(
                g, ring_cx, ring_cy, self._fpx(7.8), argb(th.accent, 255), self._fpx(1.7)
            )

        # 5. Text / Opacity OSD / Focus-Peek Content
        fam_m, font_main = create_font(self._gdip.font_name, self._fpx(12.2), bold=False)
        fam_b, font_badge = create_font(self._gdip.font_name, self._fpx(10.5), bold=True)
        try:
            text_x = cap_x + self._fpx(33.0)
            if self._pill_osd_text:
                avail_w = (cap_x + cap_w - self._fpx(10.0)) - text_x
                draw_text(
                    g,
                    self._pill_osd_text,
                    font_main,
                    text_x,
                    cap_y,
                    avail_w,
                    cap_h,
                    argb(th.accent, 255),
                    h_align=ALIGN_NEAR,
                    v_align=ALIGN_CENTER,
                    ellipsis=True,
                )
            elif self._cfg.pill_mode == "focus":
                if focus_list:
                    idx = self._focus_idx % len(focus_list)
                    _, top_task = focus_list[idx]

                    if top_task.priority in (PRIORITY_HIGH, PRIORITY_MED):
                        p_rgb = (
                            th.priority_high
                            if top_task.priority == PRIORITY_HIGH
                            else th.priority_med
                        )
                        fill_circle(
                            g, text_x + self._fpx(3.0), ring_cy, self._fpx(2.6), argb(p_rgb, 255)
                        )
                        text_x += self._fpx(10.0)

                    right_pad = self._fpx(12.0)
                    extra = len(focus_list) - 1
                    if extra > 0:
                        badge_text = f"+{extra}"
                        measured_b = measure_text_width(g, badge_text, font_badge, self._fpx(48.0))
                        badge_w = max(self._fpx(22.0), measured_b + self._fpx(10.0))
                        bx = cap_x + cap_w - right_pad - badge_w
                        bh = self._fpx(18.0)
                        by = ring_cy - bh * 0.5
                        fill_rounded_rect(g, bx, by, badge_w, bh, bh * 0.5, argb(th.accent, 38))
                        draw_text(
                            g,
                            badge_text,
                            font_badge,
                            bx,
                            by,
                            badge_w,
                            bh,
                            argb(th.accent, 255),
                            h_align=ALIGN_CENTER,
                            v_align=ALIGN_CENTER,
                            ellipsis=False,
                        )
                        right_pad += badge_w + self._fpx(6.0)

                    avail_w = max(self._fpx(20.0), (cap_x + cap_w - right_pad) - text_x)
                    draw_text(
                        g,
                        top_task.title,
                        font_main,
                        text_x,
                        cap_y,
                        avail_w,
                        cap_h,
                        argb(th.text, 245),
                        h_align=ALIGN_NEAR,
                        v_align=ALIGN_CENTER,
                        ellipsis=True,
                    )
                else:
                    avail_w = (cap_x + cap_w - self._fpx(12.0)) - text_x
                    draw_text(
                        g,
                        "全部完成 · 点击记录",
                        font_main,
                        text_x,
                        cap_y,
                        avail_w,
                        cap_h,
                        argb(th.muted, 235),
                        h_align=ALIGN_NEAR,
                        v_align=ALIGN_CENTER,
                        ellipsis=True,
                    )
            else:
                label = f"{pending} 待办" if pending > 0 else "✓ 完成"
                col = argb(th.text, 245) if pending > 0 else argb(th.accent, 255)
                avail_w = (cap_x + cap_w - self._fpx(10.0)) - text_x
                draw_text(
                    g,
                    label,
                    font_main,
                    text_x,
                    cap_y,
                    avail_w,
                    cap_h,
                    col,
                    h_align=ALIGN_NEAR,
                    v_align=ALIGN_CENTER,
                    ellipsis=False,
                )
        finally:
            delete_font(fam_m, font_main)
            delete_font(fam_b, font_badge)

    # -----------------------------------------------------------------------
    # Edge Auto-Tuck Animations (110ms slide out/in, 600ms delay -> zero idle timer)
    # -----------------------------------------------------------------------
    def _start_tuck_slide(self, tuck_in: bool) -> None:
        if not self._tuck_side or not self._pill_hwnd:
            return
        KillTimer(self._pill_hwnd, TIMER_TUCK_DELAY)
        pw, _ = self._pill_pixel_size()
        cur_x, cur_y = self._get_pill_pos()
        full_x, full_y = self._get_untucked_pill_pos()
        target_x = self._tucked_x_for_side(self._tuck_side, pw) if tuck_in else full_x
        self._tuck_y = full_y if not tuck_in else cur_y

        if cur_x == target_x and self._tucked == tuck_in:
            return

        self._tucked = tuck_in
        self._tuck_animating = True
        self._tuck_start_ms = int(GetTickCount64())
        self._tuck_start_x = cur_x
        self._tuck_target_x = target_x
        self._tuck_target_state = tuck_in
        # If revealing from tucked state, repaint full capsule immediately before sliding out
        if not tuck_in:
            self._render_pill(override_pos=(cur_x, self._tuck_y))
        SetTimer(self._pill_hwnd, TIMER_TUCK_ANIM, 12, None)

    def _step_tuck_anim(self) -> None:
        if not self._tuck_animating:
            KillTimer(self._pill_hwnd, TIMER_TUCK_ANIM)
            return
        elapsed = int(GetTickCount64()) - self._tuck_start_ms
        t = min(1.0, max(0.0, elapsed / 110.0))
        ease = 1.0 - (1.0 - t) ** 3
        cur_x = int(round(self._tuck_start_x + (self._tuck_target_x - self._tuck_start_x) * ease))
        SetWindowPos(
            self._pill_hwnd, HWND_TOPMOST, cur_x, self._tuck_y, 0, 0, SWP_NOSIZE | SWP_NOACTIVATE
        )
        if t >= 1.0:
            KillTimer(self._pill_hwnd, TIMER_TUCK_ANIM)
            self._tuck_animating = False
            self._tucked = self._tuck_target_state
            self._render_pill(override_pos=(self._tuck_target_x, self._tuck_y))

    # -----------------------------------------------------------------------
    # Surface B: CardWindow Expand / Collapse & Double-Buffered GDI+ Paint
    # -----------------------------------------------------------------------
    def expand_card(self) -> None:
        if self._expanded:
            SetForegroundWindow(self._card_hwnd)
            if self._edit_hwnd:
                SetFocus(self._edit_hwnd)
            return

        self._ensure_card_window()

        # Cancel any pending post-collapse trim or tuck timers on PillWindow
        KillTimer(self._pill_hwnd, TIMER_TRIM_MEM)
        KillTimer(self._pill_hwnd, TIMER_TUCK_ANIM)
        KillTimer(self._pill_hwnd, TIMER_TUCK_DELAY)
        self._tuck_animating = False

        self._tasks = load_tasks()
        self._sync_visible_items()
        self._refresh_ram_label()

        # Smart Anchor Positioning based on PillWindow's monitor quadrant
        wl, wt, wr, wb = _get_work_area(self._pill_hwnd)
        px, py = self._get_untucked_pill_pos()
        pw, ph = self._pill_pixel_size()
        cw, ch = self._card_pixel_size()
        pad_px = self._px(PILL_PAD)

        pill_cx = px + pw // 2
        pill_cy = py + ph // 2
        work_cx = (wl + wr) // 2
        bottom_third_y = wt + ((wb - wt) * 2) // 3

        target_x = px + pw - pad_px - cw if pill_cx >= work_cx else px + pad_px

        if pill_cy >= bottom_third_y or (py + pad_px + ch > wb - self._px(8)):
            target_y = py + ph - pad_px - ch
            anim_offset = self._px(6)
        else:
            target_y = py + pad_px
            anim_offset = -self._px(6)

        target_x, target_y = clamp_rect_pos(
            target_x, target_y, cw, ch, wl, wt, wr, wb, margin=self._px(8)
        )
        start_y = target_y + anim_offset

        ShowWindow(self._pill_hwnd, SW_HIDE)
        self._expanded = True
        self._hover_state = ("", -1, "")
        self._selected_row = -1
        self._show_undo_btn = False
        self._exit_edit_mode(clear_text=False)

        # Start 120ms ease-out micro-animation
        ex_style = int(GetWindowLongPtrW(self._card_hwnd, GWL_EXSTYLE))
        SetWindowLongPtrW(self._card_hwnd, GWL_EXSTYLE, ex_style | WS_EX_LAYERED)
        SetLayeredWindowAttributes(self._card_hwnd, 0, 180, LWA_ALPHA)
        SetWindowPos(self._card_hwnd, HWND_TOPMOST, target_x, start_y, cw, ch, SWP_NOACTIVATE)

        self._layout_edit_control()
        ShowWindow(self._card_hwnd, SW_SHOW)
        SetForegroundWindow(self._card_hwnd)
        if self._edit_hwnd:
            SetFocus(self._edit_hwnd)
        InvalidateRect(self._card_hwnd, None, False)

        self._animating = True
        self._anim_start_ms = int(GetTickCount64())
        self._anim_x = target_x
        self._anim_start_y = start_y
        self._anim_target_y = target_y
        SetTimer(self._card_hwnd, TIMER_EXPAND_ANIM, 12, None)

    def _finish_expand_animation(self) -> None:
        if self._animating:
            KillTimer(self._card_hwnd, TIMER_EXPAND_ANIM)
            self._animating = False
        SetWindowPos(
            self._card_hwnd,
            HWND_TOPMOST,
            self._anim_x,
            self._anim_target_y,
            0,
            0,
            SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE,
        )
        ex_style = int(GetWindowLongPtrW(self._card_hwnd, GWL_EXSTYLE))
        if ex_style & WS_EX_LAYERED:
            SetWindowLongPtrW(self._card_hwnd, GWL_EXSTYLE, ex_style & ~WS_EX_LAYERED)
            SetWindowPos(
                self._card_hwnd,
                HWND_TOPMOST,
                0,
                0,
                0,
                0,
                SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE | SWP_FRAMECHANGED,
            )
        InvalidateRect(self._card_hwnd, None, False)

    def _step_expand_animation(self) -> None:
        if not self._animating:
            KillTimer(self._card_hwnd, TIMER_EXPAND_ANIM)
            return
        elapsed = int(GetTickCount64()) - self._anim_start_ms
        t = min(1.0, max(0.0, elapsed / 120.0))
        ease = 1.0 - (1.0 - t) ** 3
        alpha = int(round(180 + 75 * ease))
        cur_y = int(round(self._anim_start_y + (self._anim_target_y - self._anim_start_y) * ease))

        SetWindowPos(
            self._card_hwnd,
            HWND_TOPMOST,
            self._anim_x,
            cur_y,
            0,
            0,
            SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE,
        )
        SetLayeredWindowAttributes(self._card_hwnd, 0, min(255, max(180, alpha)), LWA_ALPHA)
        if t >= 1.0:
            self._finish_expand_animation()

    def _commit_pending_check_anim(self) -> None:
        if self._check_anim_orig_idx is None:
            return
        KillTimer(self._card_hwnd, TIMER_CHECK_ANIM)
        orig_idx = self._check_anim_orig_idx
        target_done = self._check_anim_target_done
        self._check_anim_orig_idx = None
        self._check_anim_t = 0.0
        if 0 <= orig_idx < len(self._tasks):
            self._undo.push(self._tasks)
            self._tasks[orig_idx].done = target_done
            save_tasks(self._tasks)
            self._sync_visible_items()
            self._refresh_ram_label()

    def _start_check_animation(self, orig_idx: int) -> None:
        if not (0 <= orig_idx < len(self._tasks)):
            return
        if self._check_anim_orig_idx is not None:
            self._commit_pending_check_anim()
            if not (0 <= orig_idx < len(self._tasks)):
                return
        self._check_anim_orig_idx = orig_idx
        self._check_anim_start_ms = int(GetTickCount64())
        self._check_anim_t = 0.0
        self._check_anim_target_done = not self._tasks[orig_idx].done
        SetTimer(self._card_hwnd, TIMER_CHECK_ANIM, 16, None)
        InvalidateRect(self._card_hwnd, None, False)

    def _step_check_animation(self) -> None:
        if self._check_anim_orig_idx is None:
            KillTimer(self._card_hwnd, TIMER_CHECK_ANIM)
            return
        elapsed = int(GetTickCount64()) - self._check_anim_start_ms
        t = min(1.0, max(0.0, elapsed / 160.0))
        self._check_anim_t = t
        if t >= 1.0:
            self._commit_pending_check_anim()
        InvalidateRect(self._card_hwnd, None, False)

    def collapse_to_pill(self) -> None:
        self._commit_pending_check_anim()
        if self._animating:
            KillTimer(self._card_hwnd, TIMER_EXPAND_ANIM)
            self._animating = False
        ex_style = int(GetWindowLongPtrW(self._card_hwnd, GWL_EXSTYLE))
        if ex_style & WS_EX_LAYERED:
            SetWindowLongPtrW(self._card_hwnd, GWL_EXSTYLE, ex_style & ~WS_EX_LAYERED)

        self._expanded = False
        self._edit_focused = False
        self._ime_composing = False
        self._show_undo_btn = False
        self._exit_edit_mode(clear_text=True)
        ShowWindow(self._card_hwnd, SW_HIDE)

        # Stage 1: Deterministically dispose CardWindow backbuffer & cached GDI+ fonts
        self._release_card_resources()

        px, py = self._get_untucked_pill_pos()
        pw, _ = self._pill_pixel_size()
        self._tuck_side = self._detect_tuck_side(px, pw)
        self._tucked = bool(self._tuck_side)
        if self._tucked:
            self._render_pill(override_pos=(self._tucked_x_for_side(self._tuck_side, pw), py))
        else:
            self._render_pill(override_pos=(px, py))
        ShowWindow(self._pill_hwnd, SW_SHOWNOACTIVATE)

        # Stage 2: Schedule one-shot 250ms settle trim (KillTimer immediately when fired!)
        SetTimer(self._pill_hwnd, TIMER_TRIM_MEM, 250, None)

    def toggle_expand(self) -> None:
        if self._expanded:
            self.collapse_to_pill()
        else:
            self.expand_card()

    def _paint_card(self) -> None:
        ps = PAINTSTRUCT()
        hdc = BeginPaint(self._card_hwnd, ctypes.byref(ps))
        if not hdc:
            return
        try:
            cw, ch = self._card_pixel_size()
            mem_dc = self._ensure_card_backbuffer(hdc, cw, ch)
            g = ctypes.c_void_p(0)
            GdipCreateFromHDC(mem_dc, ctypes.byref(g))
            try:
                configure_graphics(g, clear_type=True)
                self._paint_card_contents(g, float(cw), float(ch))
            finally:
                if g.value:
                    GdipDeleteGraphics(g)
            BitBlt(hdc, 0, 0, cw, ch, mem_dc, 0, 0, SRCCOPY)
        finally:
            EndPaint(self._card_hwnd, ctypes.byref(ps))

    def _paint_card_contents(self, g: ctypes.c_void_p, cw: float, ch: float) -> None:
        th = self._theme
        s = self._scale
        hover_zone, hover_row, hover_action = self._hover_state

        # 1. Background + delicate 48px top ambient accent wash + 1px inner top gleam
        fill_rect(g, 0.0, 0.0, cw, ch, argb(th.bg, 255))
        fill_rect_gradient(
            g,
            0.0,
            0.0,
            cw,
            self._fpx(48.0),
            argb(th.accent, 14 if th.is_dark else 12),
            argb(th.accent, 0),
        )
        draw_line(
            g,
            0.0,
            0.5 * s,
            cw,
            0.5 * s,
            argb(0xFFFFFF if th.is_dark else 0x000000, 16 if th.is_dark else 10),
            max(0.8, 1.0 * s),
        )

        # Windows 10 fallback crisp 1px outer border when DWM rounded corners aren't available
        if not self._has_win11_corners:
            draw_rounded_rect(g, 0.5, 0.5, cw - 1.0, ch - 1.0, 0.0, argb(th.border, 255), 1.0)

        fonts = self._ensure_card_fonts()
        f_title = fonts[0][1]
        f_body = fonts[1][1]
        f_small = fonts[2][1]
        f_chip = fonts[3][1]
        f_tip = fonts[4][1]

        total, pending, done = count_stats(self._tasks)

        # ---------------------------------------------------------------
        # Zone 1: Header Bar (0..44)
        # ---------------------------------------------------------------
        title_x = self._fpx(14.0)
        draw_text(
            g,
            "JotPill",
            f_title,
            title_x,
            0.0,
            self._fpx(62.0),
            self._fpx(HEADER_H),
            argb(th.text, 255),
            h_align=ALIGN_NEAR,
            v_align=ALIGN_CENTER,
            ellipsis=False,
        )

        badge_text = f"{pending} 待办" if pending > 0 else f"{done}/{total} 完成"
        badge_w = measure_text_width(g, badge_text, f_chip, self._fpx(100.0)) + self._fpx(22.0)
        bx = title_x + self._fpx(56.0)
        bh = self._fpx(20.0)
        by = (self._fpx(HEADER_H) - bh) * 0.5
        fill_rounded_rect(g, bx, by, badge_w, bh, bh * 0.5, argb(th.surface, 255))
        draw_rounded_rect(g, bx, by, badge_w, bh, bh * 0.5, argb(th.border, 180), max(0.8, 0.9 * s))
        fill_circle(g, bx + self._fpx(8.5), by + bh * 0.5, self._fpx(2.4), argb(th.accent, 255))
        draw_text(
            g,
            badge_text,
            f_chip,
            bx + self._fpx(14.0),
            by,
            badge_w - self._fpx(18.0),
            bh,
            argb(th.muted, 255),
            h_align=ALIGN_NEAR,
            v_align=ALIGN_CENTER,
            ellipsis=False,
        )

        # Header icon buttons
        for key in ("btn_theme", "btn_mode", "btn_pin", "btn_collapse"):
            x0, y0, x1, y1 = self._hit_rects[key]
            bw, bh_b = float(x1 - x0), float(y1 - y0)
            bcx, bcy = x0 + bw * 0.5, y0 + bh_b * 0.5
            hovered = hover_zone == key
            active = (key == "btn_pin" and self._cfg.pinned) or (
                key == "btn_mode" and self._cfg.pill_mode == "focus"
            )
            if hovered:
                fill_rounded_rect(
                    g, float(x0), float(y0), bw, bh_b, self._fpx(6.0), argb(th.row_hover, 255)
                )
            elif active:
                fill_rounded_rect(
                    g, float(x0), float(y0), bw, bh_b, self._fpx(6.0), argb(th.accent, 34)
                )

            icon_col = (
                argb(th.accent, 255) if active else argb(th.text if hovered else th.muted, 255)
            )
            if key == "btn_theme":
                draw_theme_icon(
                    g,
                    bcx,
                    bcy,
                    self._fpx(13.0),
                    argb(th.accent, 255),
                    argb(th.text if hovered else th.muted, 220),
                )
            elif key == "btn_mode":
                draw_pill_mode_icon(
                    g, bcx, bcy, self._fpx(13.5), icon_col, self._cfg.pill_mode == "focus"
                )
            elif key == "btn_pin":
                draw_pin_icon(g, bcx, bcy, self._fpx(12.5), icon_col, active=self._cfg.pinned)
            elif key == "btn_collapse":
                draw_minus_icon(g, bcx, bcy, self._fpx(4.8), icon_col, self._fpx(1.6))

        # ---------------------------------------------------------------
        # Zone 2: Command-Palette Quick Input Bar (46..88)
        # ---------------------------------------------------------------
        ix = self._fpx(12.0)
        iy = self._fpx(INPUT_TOP + 4.0)
        iw = cw - self._fpx(24.0)
        ih = self._fpx(34.0)
        ir = self._fpx(8.0)

        is_editing = self._editing_orig_idx is not None
        ring_rgb = th.tag if is_editing else th.accent
        if self._edit_focused or is_editing:
            draw_rounded_rect(
                g,
                ix - 1.5 * s,
                iy - 1.5 * s,
                iw + 3.0 * s,
                ih + 3.0 * s,
                ir + 1.5 * s,
                argb(ring_rgb, 44),
                self._fpx(2.4),
            )
        fill_rounded_rect(g, ix, iy, iw, ih, ir, argb(th.input_bg, 255))
        border_argb = (
            argb(ring_rgb, 240) if (self._edit_focused or is_editing) else argb(th.border, 255)
        )
        draw_rounded_rect(
            g,
            ix,
            iy,
            iw,
            ih,
            ir,
            border_argb,
            self._fpx(1.2 if (self._edit_focused or is_editing) else 1.0),
        )

        plus_col = (
            argb(ring_rgb, 255) if (self._edit_focused or is_editing) else argb(th.muted, 210)
        )
        draw_plus_icon(
            g, ix + self._fpx(13.5), iy + ih * 0.5, self._fpx(4.4), plus_col, self._fpx(1.5)
        )

        # In-place edit indicator pill on the right inside input shell
        if is_editing:
            eb_w = self._fpx(88.0)
            eb_h = self._fpx(20.0)
            eb_x = ix + iw - eb_w - self._fpx(6.0)
            eb_y = iy + (ih - eb_h) * 0.5
            fill_rounded_rect(g, eb_x, eb_y, eb_w, eb_h, self._fpx(5.0), argb(th.tag, 42))
            draw_text(
                g,
                "编辑中 · Esc取消",
                f_tip,
                eb_x,
                eb_y,
                eb_w,
                eb_h,
                argb(th.tag_text, 255),
                h_align=ALIGN_CENTER,
                v_align=ALIGN_CENTER,
                ellipsis=False,
            )

        # ---------------------------------------------------------------
        # Zone 3A: Filter Segmented Micro-Bar (92..120)
        # ---------------------------------------------------------------
        tx = self._fpx(12.0)
        ty = self._fpx(TABS_TOP)
        tw = cw - self._fpx(24.0)
        th_bar = self._fpx(26.0)
        fill_rounded_rect(g, tx, ty, tw, th_bar, self._fpx(7.0), argb(th.surface, 255))

        tabs = (
            ("tab_all", "all", f"全部 {total}"),
            ("tab_active", "active", f"待办 {pending}"),
            ("tab_done", "done", f"已完成 {done}"),
        )
        for key, mode_val, label in tabs:
            x0, y0, x1, y1 = self._hit_rects[key]
            is_cur = self._filter_mode == mode_val
            is_hov = hover_zone == key
            pad_t = self._fpx(2.5)
            if is_cur:
                fill_rounded_rect(
                    g,
                    x0 + pad_t,
                    y0 + pad_t,
                    (x1 - x0) - pad_t * 2.0,
                    (y1 - y0) - pad_t * 2.0,
                    self._fpx(5.2),
                    argb(th.row_hover if th.is_dark else th.input_bg, 255),
                )
                draw_rounded_rect(
                    g,
                    x0 + pad_t,
                    y0 + pad_t,
                    (x1 - x0) - pad_t * 2.0,
                    (y1 - y0) - pad_t * 2.0,
                    self._fpx(5.2),
                    argb(th.border, 190),
                    max(0.8, 0.9 * s),
                )
            t_col = argb(th.text, 255) if (is_cur or is_hov) else argb(th.muted, 235)
            draw_text(
                g,
                label,
                f_small,
                float(x0),
                float(y0),
                float(x1 - x0),
                float(y1 - y0),
                t_col,
                h_align=ALIGN_CENTER,
                v_align=ALIGN_CENTER,
                ellipsis=False,
            )

        # ---------------------------------------------------------------
        # Zone 3B: Clipped Scrollable Vector Task List (126..398)
        # ---------------------------------------------------------------
        list_top = self._fpx(LIST_TOP)
        list_h = self._fpx(LIST_BOTTOM - LIST_TOP)
        GdipSetClipRect(g, 0.0, list_top, cw, list_h, COMBINE_MODE_REPLACE)

        if not self._visible_items:
            self._paint_empty_state(g, cw, list_top, list_h, f_small)
        else:
            row_h = self._fpx(ROW_H)
            for row_i, (orig_idx, task) in enumerate(self._visible_items):
                ry = list_top + row_i * row_h - float(self._scroll_y)
                if ry + row_h < list_top or ry > list_top + list_h:
                    continue
                is_hov = hover_zone == "row" and row_i == hover_row
                is_del_hov = is_hov and hover_action == "delete"
                is_sel = row_i == self._selected_row
                self._paint_task_row(
                    g, orig_idx, task, ry, cw, row_h, f_body, f_chip, is_hov, is_del_hov, is_sel
                )

            content_h = len(self._visible_items) * row_h
            if content_h > list_h + 1.0:
                track_pad = self._fpx(4.0)
                track_h = list_h - track_pad * 2.0
                thumb_h = max(self._fpx(24.0), track_h * (list_h / content_h))
                ratio = self._scroll_y / max(1.0, content_h - list_h)
                thumb_y = list_top + track_pad + (track_h - thumb_h) * ratio
                sb_w = self._fpx(3.0)
                sb_x = cw - sb_w - self._fpx(3.0)
                fill_rounded_rect(
                    g,
                    sb_x,
                    thumb_y,
                    sb_w,
                    thumb_h,
                    sb_w * 0.5,
                    argb(th.scrollbar_rgb, th.scrollbar_alpha),
                )

        GdipResetClip(g)

        # ---------------------------------------------------------------
        # Zone 4: Footer Status Bar (398..428)
        # ---------------------------------------------------------------
        fy = self._fpx(LIST_BOTTOM)
        fh = self._fpx(FOOTER_H)
        draw_line(
            g,
            self._fpx(12.0),
            fy,
            cw - self._fpx(12.0),
            fy,
            argb(th.border, 165),
            max(0.8, 1.0 * s),
        )

        # Left: Live on-demand Working Set RAM badge
        fill_circle(g, self._fpx(18.0), fy + fh * 0.5, self._fpx(2.8), argb(th.accent, 255))
        draw_text(
            g,
            self._ram_label,
            f_small,
            self._fpx(26.0),
            fy,
            self._fpx(125.0),
            fh,
            argb(th.muted, 240),
            h_align=ALIGN_NEAR,
            v_align=ALIGN_CENTER,
            ellipsis=False,
        )

        # Right: Optional Undo flash pill + Clear Completed / Hotkey hint
        if self._show_undo_btn and self._undo.can_undo:
            ux0, uy0, ux1, uy1 = self._hit_rects["btn_undo"]
            u_hov = hover_zone == "btn_undo"
            uh = self._fpx(19.0)
            uy = fy + (fh - uh) * 0.5
            fill_rounded_rect(
                g,
                float(ux0),
                uy,
                float(ux1 - ux0),
                uh,
                self._fpx(5.0),
                argb(th.accent, 44 if u_hov else 26),
            )
            draw_text(
                g,
                "撤销",
                f_small,
                float(ux0),
                uy,
                float(ux1 - ux0),
                uh,
                argb(th.accent, 255),
                h_align=ALIGN_CENTER,
                v_align=ALIGN_CENTER,
                ellipsis=False,
            )

        if done > 0:
            clr_col = argb(th.text, 255) if hover_zone == "btn_clear" else argb(th.muted, 240)
            draw_text(
                g,
                "清理已完成",
                f_small,
                cw - self._fpx(88.0),
                fy,
                self._fpx(76.0),
                fh,
                clr_col,
                h_align=ALIGN_FAR,
                v_align=ALIGN_CENTER,
                ellipsis=False,
            )
        else:
            hk_label = format_hotkey_label(self._cfg.hotkey)
            if hk_label:
                draw_text(
                    g,
                    hk_label,
                    f_small,
                    cw - self._fpx(110.0),
                    fy,
                    self._fpx(98.0),
                    fh,
                    argb(th.muted, 175),
                    h_align=ALIGN_FAR,
                    v_align=ALIGN_CENTER,
                    ellipsis=False,
                )

        # Inline header micro-pill tooltip placed cleanly left of the 4 header icons (zero EDIT overlap!)
        tip_text = _HEADER_TOOLTIPS.get(hover_zone)
        if tip_text and "btn_theme" in self._hit_rects:
            left_icon_x = float(self._hit_rects["btn_theme"][0])
            tw_tip = measure_text_width(g, tip_text, f_tip, self._fpx(84.0)) + self._fpx(12.0)
            th_tip = self._fpx(20.0)
            tip_x = left_icon_x - tw_tip - self._fpx(6.0)
            tip_y = (self._fpx(HEADER_H) - th_tip) * 0.5
            if tip_x >= bx + badge_w + self._fpx(4.0):
                fill_rounded_rect(
                    g, tip_x, tip_y, tw_tip, th_tip, th_tip * 0.5, argb(th.surface, 255)
                )
                draw_rounded_rect(
                    g,
                    tip_x,
                    tip_y,
                    tw_tip,
                    th_tip,
                    th_tip * 0.5,
                    argb(th.border, 220),
                    max(0.8, 0.9 * s),
                )
                draw_text(
                    g,
                    tip_text,
                    f_tip,
                    tip_x,
                    tip_y,
                    tw_tip,
                    th_tip,
                    argb(th.text, 245),
                    h_align=ALIGN_CENTER,
                    v_align=ALIGN_CENTER,
                    ellipsis=False,
                )

    def _paint_empty_state(
        self,
        g: ctypes.c_void_p,
        cw: float,
        list_top: float,
        list_h: float,
        font_small: ctypes.c_void_p,
    ) -> None:
        th = self._theme
        cx = cw * 0.5
        cy = list_top + list_h * 0.44
        r = self._fpx(18.0)
        fill_circle(g, cx, cy, r, argb(th.accent, 22))
        draw_circle(g, cx, cy, r, argb(th.accent, 110), self._fpx(1.5))
        draw_checkmark(g, cx, cy, self._fpx(14.0), argb(th.accent, 220), self._fpx(1.9))

        msg = "暂无已完成事项" if self._filter_mode == "done" else "一切井井有条 · 回车随时记录"
        draw_text(
            g,
            msg,
            font_small,
            self._fpx(20.0),
            cy + self._fpx(26.0),
            cw - self._fpx(40.0),
            self._fpx(24.0),
            argb(th.muted, 210),
            h_align=ALIGN_CENTER,
            v_align=ALIGN_CENTER,
            ellipsis=False,
        )

    def _paint_task_row(
        self,
        g: ctypes.c_void_p,
        orig_idx: int,
        task: Task,
        ry: float,
        cw: float,
        row_h: float,
        font_body: ctypes.c_void_p,
        font_chip: ctypes.c_void_p,
        hovered: bool,
        delete_hovered: bool,
        selected: bool,
    ) -> None:
        th = self._theme
        s = self._scale
        card_x = self._fpx(8.0)
        card_w = cw - self._fpx(16.0)
        card_y = ry + self._fpx(2.0)
        card_h = row_h - self._fpx(4.0)
        mid_y = card_y + card_h * 0.5

        is_editing_this = self._editing_orig_idx == orig_idx
        if hovered or selected or is_editing_this:
            fill_rounded_rect(
                g, card_x, card_y, card_w, card_h, self._fpx(7.0), argb(th.row_hover, 255)
            )
            if selected or is_editing_this:
                ring_c = th.tag if is_editing_this else th.accent
                draw_rounded_rect(
                    g,
                    card_x + 0.5 * s,
                    card_y + 0.5 * s,
                    card_w - 1.0 * s,
                    card_h - 1.0 * s,
                    self._fpx(7.0),
                    argb(ring_c, 130),
                    max(0.9, 1.0 * s),
                )

        # Priority vertical accent pill (!1 rose, !2 amber)
        if task.priority in (PRIORITY_HIGH, PRIORITY_MED):
            p_rgb = th.priority_high if task.priority == PRIORITY_HIGH else th.priority_med
            p_alpha = 110 if task.done else 255
            bar_w = self._fpx(3.0)
            bar_h = self._fpx(18.0)
            fill_rounded_rect(
                g,
                card_x + self._fpx(4.0),
                mid_y - bar_h * 0.5,
                bar_w,
                bar_h,
                bar_w * 0.5,
                argb(p_rgb, p_alpha),
            )

        # Tactile 160ms check animation interpolation
        animating_this = self._check_anim_orig_idx == orig_idx
        if animating_this:
            t_raw = self._check_anim_t
            ease = 1.0 - (1.0 - t_raw) ** 3
            check_p = ease if self._check_anim_target_done else (1.0 - ease)
            pulse = 1.0 + 0.12 * (1.0 - abs(2.0 * t_raw - 1.0))
        else:
            check_p = 1.0 if task.done else 0.0
            pulse = 1.0

        # Custom anti-aliased vector checkbox (16x16, 4.5px corner radius)
        cb_base = self._fpx(16.0)
        cb_sz = cb_base * pulse
        cb_cx = card_x + self._fpx(13.0) + cb_base * 0.5
        cb_x = cb_cx - cb_sz * 0.5
        cb_y = mid_y - cb_sz * 0.5
        cb_r = self._fpx(4.5) * pulse

        if check_p <= 0.01:
            cb_border = argb(th.accent, 235) if (hovered or selected) else argb(th.muted, 175)
            draw_rounded_rect(g, cb_x, cb_y, cb_sz, cb_sz, cb_r, cb_border, self._fpx(1.5))
        else:
            fill_a = int(round(255 * min(1.0, check_p * 1.25)))
            fill_rounded_rect(g, cb_x, cb_y, cb_sz, cb_sz, cb_r, argb(th.accent, fill_a))
            if check_p < 0.99:
                draw_rounded_rect(
                    g, cb_x, cb_y, cb_sz, cb_sz, cb_r, argb(th.accent, 240), self._fpx(1.4)
                )
            draw_checkmark_progress(
                g,
                cb_cx,
                mid_y,
                cb_sz * 0.68,
                argb(th.accent_text, 255),
                check_p,
                self._fpx(1.8),
            )

        # Right delete button (visible on row hover or keyboard selection)
        right_limit = card_x + card_w - self._fpx(10.0)
        if hovered or selected:
            del_sz = self._fpx(22.0)
            del_x = card_x + card_w - del_sz - self._fpx(6.0)
            del_y = mid_y - del_sz * 0.5
            if delete_hovered:
                fill_rounded_rect(
                    g, del_x, del_y, del_sz, del_sz, self._fpx(5.0), argb(th.danger, 36)
                )
                x_col = argb(th.danger, 255)
            else:
                x_col = argb(th.muted, 210)
            draw_close_icon(
                g, del_x + del_sz * 0.5, del_y + del_sz * 0.5, self._fpx(3.8), x_col, self._fpx(1.5)
            )
            right_limit = del_x - self._fpx(6.0)

        # Pre-measure inline @due chip + up to 2 #tag chips
        # (kind: "due" | "tag", label, width)
        chip_specs: list[tuple[str, str, float]] = []
        chips_total_w = 0.0
        chip_gap = self._fpx(4.5)
        chip_h = self._fpx(18.0)
        max_chips_budget = self._fpx(138.0)

        if task.due:
            due_lbl = f"@{task.due}"
            dw = measure_text_width(g, due_lbl, font_chip, self._fpx(84.0))
            cw_due = min(self._fpx(82.0), dw + self._fpx(11.0))
            chip_specs.append(("due", due_lbl, cw_due))
            chips_total_w += cw_due + chip_gap

        for tag in task.tags[:2]:
            label = f"#{tag}"
            tw = measure_text_width(g, label, font_chip, self._fpx(90.0))
            cw_chip = min(self._fpx(86.0), tw + self._fpx(11.0))
            if chips_total_w + cw_chip <= max_chips_budget:
                chip_specs.append(("tag", label, cw_chip))
                chips_total_w += cw_chip + chip_gap

        text_x = card_x + self._fpx(13.0) + cb_base + self._fpx(10.0)
        avail_for_title = max(
            self._fpx(36.0),
            right_limit - text_x - (chips_total_w + self._fpx(4.0) if chip_specs else 0.0),
        )

        # Task title (smoothly fades to 45% alpha + strikethrough sweep during check animation)
        title_alpha = int(round(255 - 140 * check_p))
        draw_text(
            g,
            task.title,
            font_body,
            text_x,
            card_y,
            avail_for_title,
            card_h,
            argb(th.text, title_alpha),
            h_align=ALIGN_NEAR,
            v_align=ALIGN_CENTER,
            ellipsis=True,
        )

        measured_title = min(
            avail_for_title, measure_text_width(g, task.title, font_body, avail_for_title)
        )
        if check_p > 0.05 and measured_title > 2.0:
            strike_w = measured_title * check_p
            draw_line(
                g,
                text_x,
                mid_y + self._fpx(0.5),
                text_x + strike_w,
                mid_y + self._fpx(0.5),
                argb(th.muted, int(round(165 * check_p))),
                self._fpx(1.1),
            )

        # Draw @due warm outlined chip & #tag tinted capsule chips right after title
        if chip_specs:
            cx_chip = text_x + measured_title + self._fpx(6.0)
            cy_chip = mid_y - chip_h * 0.5
            dim_factor = 0.55 if check_p > 0.5 else 1.0
            for kind, label, cw_chip in chip_specs:
                if cx_chip + cw_chip > right_limit + 1.0:
                    break
                if kind == "due":
                    fill_rounded_rect(
                        g,
                        cx_chip,
                        cy_chip,
                        cw_chip,
                        chip_h,
                        self._fpx(5.0),
                        argb(th.priority_med, int(22 * dim_factor)),
                    )
                    draw_rounded_rect(
                        g,
                        cx_chip,
                        cy_chip,
                        cw_chip,
                        chip_h,
                        self._fpx(5.0),
                        argb(th.priority_med, int(115 * dim_factor)),
                        max(0.8, 0.9 * s),
                    )
                    draw_text(
                        g,
                        label,
                        font_chip,
                        cx_chip,
                        cy_chip,
                        cw_chip,
                        chip_h,
                        argb(th.priority_med, int(240 * dim_factor)),
                        h_align=ALIGN_CENTER,
                        v_align=ALIGN_CENTER,
                        ellipsis=True,
                    )
                else:
                    fill_rounded_rect(
                        g,
                        cx_chip,
                        cy_chip,
                        cw_chip,
                        chip_h,
                        self._fpx(5.0),
                        argb(th.tag, int(42 * dim_factor)),
                    )
                    draw_text(
                        g,
                        label,
                        font_chip,
                        cx_chip,
                        cy_chip,
                        cw_chip,
                        chip_h,
                        argb(th.tag_text, int(245 * dim_factor)),
                        h_align=ALIGN_CENTER,
                        v_align=ALIGN_CENTER,
                        ellipsis=True,
                    )
                cx_chip += cw_chip + chip_gap

    # -----------------------------------------------------------------------
    # Actions, In-Place Edit, Undo & Data Mutations
    # -----------------------------------------------------------------------
    def _enter_edit_mode(self, orig_idx: int) -> None:
        if not (0 <= orig_idx < len(self._tasks)) or not self._edit_hwnd:
            return
        self._editing_orig_idx = orig_idx
        self._layout_edit_control()
        SetWindowTextW(self._edit_hwnd, self._tasks[orig_idx].raw)
        SetFocus(self._edit_hwnd)
        SendMessageW(self._edit_hwnd, EM_SETSEL, 0, -1)
        InvalidateRect(self._card_hwnd, None, False)

    def _exit_edit_mode(self, *, clear_text: bool = True) -> None:
        was_editing = self._editing_orig_idx is not None
        self._editing_orig_idx = None
        if was_editing:
            if clear_text and self._edit_hwnd:
                SetWindowTextW(self._edit_hwnd, "")
            self._layout_edit_control()
            if self._card_hwnd:
                InvalidateRect(self._card_hwnd, None, False)

    def _reload_from_disk(self) -> None:
        self._cfg = load_config()
        new_theme = get_theme(self._cfg.theme)
        theme_changed = new_theme.name != self._theme.name
        self._theme = new_theme
        self._tasks = load_tasks()
        self._sync_visible_items()
        self._register_global_hotkey()
        self._apply_window_icons()

        if theme_changed:
            self._apply_theme_side_effects()
        else:
            self._setup_tray()

        if self._expanded:
            self._refresh_ram_label()
            InvalidateRect(self._card_hwnd, None, False)
            if self._edit_hwnd:
                InvalidateRect(self._edit_hwnd, None, True)
        else:
            px, py = self._get_untucked_pill_pos()
            pw, _ = self._pill_pixel_size()
            self._tuck_side = self._detect_tuck_side(px, pw)
            self._tucked = bool(self._tuck_side)
            self._render_pill()

    def _apply_theme_side_effects(self) -> None:
        if self._card_hwnd:
            self._has_win11_corners = apply_dwm_chrome(self._card_hwnd, self._theme)
            self._rebuild_edit_gdi_resources()
        self._setup_tray()

    def _set_theme(self, theme_name: str) -> None:
        self._cfg.theme = theme_name
        self._theme = get_theme(theme_name)
        save_config(self._cfg)
        self._apply_theme_side_effects()
        if self._expanded:
            InvalidateRect(self._card_hwnd, None, False)
            if self._edit_hwnd:
                InvalidateRect(self._edit_hwnd, None, True)
        else:
            self._render_pill()

    def _cycle_theme(self) -> None:
        self._set_theme(next_theme(self._cfg.theme))

    def _set_opacity(self, new_opacity: int, show_osd: bool = True) -> None:
        clamped = clamp_opacity(new_opacity)
        if clamped != self._cfg.opacity:
            self._cfg.opacity = clamped
            save_config(self._cfg)
        if show_osd and not self._expanded:
            self._pill_osd_text = f"透明度 {self._cfg.opacity}%"
            SetTimer(self._pill_hwnd, TIMER_PILL_OSD, 700, None)
        if not self._expanded:
            self._render_pill()

    def _toggle_edge_tuck(self) -> None:
        self._cfg.edge_tuck = not self._cfg.edge_tuck
        save_config(self._cfg)
        px, py = self._get_untucked_pill_pos()
        pw, _ = self._pill_pixel_size()
        if self._cfg.edge_tuck:
            self._tuck_side = self._detect_tuck_side(px, pw)
            self._tucked = bool(self._tuck_side)
        else:
            KillTimer(self._pill_hwnd, TIMER_TUCK_ANIM)
            KillTimer(self._pill_hwnd, TIMER_TUCK_DELAY)
            self._tuck_animating = False
            self._tuck_side = ""
            self._tucked = False
        if not self._expanded:
            self._render_pill(override_pos=None if self._tucked else (px, py))

    def _set_pill_mode(self, mode: str) -> None:
        if mode not in ("compact", "focus") or self._cfg.pill_mode == mode:
            return
        old_w, _ = self._pill_pixel_size()
        px, py = self._get_untucked_pill_pos()
        wl, wt, wr, wb = _get_work_area(self._pill_hwnd)
        right_aligned = (px + old_w // 2) >= ((wl + wr) // 2)

        self._cfg.pill_mode = mode
        self._focus_idx = 0
        new_w, new_h = self._pill_pixel_size()
        if right_aligned:
            px = px + old_w - new_w
        px, py = clamp_rect_pos(px, py, new_w, new_h, wl, wt, wr, wb, margin=0)
        self._cfg.x, self._cfg.y = px, py
        save_config(self._cfg)

        self._tuck_side = self._detect_tuck_side(px, new_w)
        SetWindowPos(self._pill_hwnd, HWND_TOPMOST, px, py, new_w, new_h, SWP_NOACTIVATE)
        if self._expanded:
            InvalidateRect(self._card_hwnd, None, False)
        else:
            self._render_pill(override_pos=(px, py))

    def _toggle_pill_mode(self) -> None:
        self._set_pill_mode("focus" if self._cfg.pill_mode == "compact" else "compact")

    def _toggle_pin(self) -> None:
        self._cfg.pinned = not self._cfg.pinned
        save_config(self._cfg)
        if self._expanded:
            InvalidateRect(self._card_hwnd, None, False)

    def _reset_position(self) -> None:
        self._cfg.x = None
        self._cfg.y = None
        px, py = self._default_pill_pos()
        pw, ph = self._pill_pixel_size()
        self._cfg.x, self._cfg.y = px, py
        save_config(self._cfg)
        self._tucked = False
        self._tuck_side = self._detect_tuck_side(px, pw)
        SetWindowPos(self._pill_hwnd, HWND_TOPMOST, px, py, pw, ph, SWP_NOACTIVATE)
        if not self._expanded:
            self._render_pill(override_pos=(px, py))

    def _open_todo_file(self) -> None:
        todo_path = get_todo_path()
        if not os.path.isfile(todo_path):
            save_tasks(self._tasks, todo_path)
        ShellExecuteW(self._pill_hwnd, "open", todo_path, None, None, SW_SHOWNORMAL)

    def _submit_edit_task(self) -> None:
        if not self._edit_hwnd:
            return
        n = GetWindowTextLengthW(self._edit_hwnd)
        if n <= 0:
            if self._editing_orig_idx is not None:
                self._exit_edit_mode(clear_text=True)
            return
        buf = ctypes.create_unicode_buffer(n + 2)
        GetWindowTextW(self._edit_hwnd, buf, n + 1)
        raw = buf.value.strip()
        if not raw:
            return

        if self._editing_orig_idx is not None and 0 <= self._editing_orig_idx < len(self._tasks):
            self._undo.push(self._tasks)
            self._tasks[self._editing_orig_idx].update_raw(raw)
            save_tasks(self._tasks)
            self._exit_edit_mode(clear_text=True)
        else:
            self._undo.push(self._tasks)
            self._tasks.append(Task(raw=raw, done=False))
            save_tasks(self._tasks)
            SetWindowTextW(self._edit_hwnd, "")
            if self._filter_mode == "done":
                self._filter_mode = "all"

        self._show_undo_btn = False
        self._sync_visible_items()
        self._refresh_ram_label()
        InvalidateRect(self._card_hwnd, None, False)
        SetFocus(self._edit_hwnd)

    def _delete_task_at(self, orig_idx: int) -> None:
        self._commit_pending_check_anim()
        if 0 <= orig_idx < len(self._tasks):
            self._undo.push(self._tasks)
            self._tasks.pop(orig_idx)
            if self._editing_orig_idx == orig_idx:
                self._exit_edit_mode(clear_text=True)
            save_tasks(self._tasks)
            self._show_undo_btn = True
            self._sync_visible_items()
            self._refresh_ram_label()
            InvalidateRect(self._card_hwnd, None, False)

    def _cycle_task_priority_at(self, orig_idx: int) -> None:
        self._commit_pending_check_anim()
        if 0 <= orig_idx < len(self._tasks):
            self._undo.push(self._tasks)
            cycle_task_priority(self._tasks[orig_idx])
            save_tasks(self._tasks)
            self._sync_visible_items()
            InvalidateRect(self._card_hwnd, None, False)

    def _clear_completed_tasks(self) -> None:
        self._commit_pending_check_anim()
        remaining = [t for t in self._tasks if not t.done]
        if len(remaining) != len(self._tasks):
            self._undo.push(self._tasks)
            self._tasks = remaining
            save_tasks(self._tasks)
            self._show_undo_btn = True
            self._sync_visible_items()
            self._refresh_ram_label()
            if self._expanded:
                InvalidateRect(self._card_hwnd, None, False)
            else:
                self._render_pill()

    def _perform_undo(self) -> bool:
        self._commit_pending_check_anim()
        restored = self._undo.pop()
        if restored is None:
            return False
        self._tasks = restored
        save_tasks(self._tasks)
        self._show_undo_btn = self._undo.can_undo
        self._sync_visible_items()
        self._refresh_ram_label()
        InvalidateRect(self._card_hwnd, None, False)
        return True

    def _switch_filter(self, mode: str) -> None:
        if mode in ("all", "active", "done") and self._filter_mode != mode:
            self._filter_mode = mode
            self._scroll_y = 0
            self._selected_row = -1
            self._sync_visible_items()
            InvalidateRect(self._card_hwnd, None, False)

    # -----------------------------------------------------------------------
    # Native Context Menus (Lazy-loads autostart & shortcut only on demand!)
    # -----------------------------------------------------------------------
    def _show_app_context_menu(self, owner_hwnd: int) -> None:
        self._in_menu = True
        hmenu = CreatePopupMenu()
        hsub = CreatePopupMenu()
        sub_attached = False
        try:
            _, _, done = count_stats(self._tasks)
            try:
                from .autostart import is_autostart_enabled

                auto_on = is_autostart_enabled()
            except Exception:
                auto_on = False

            AppendMenuW(hmenu, MF_STRING, CMD_TOGGLE, "收起胶囊" if self._expanded else "展开面板")
            AppendMenuW(hmenu, MF_SEPARATOR, 0, None)
            AppendMenuW(
                hmenu,
                MF_STRING | (MF_CHECKED if self._cfg.pill_mode == "compact" else 0),
                CMD_MODE_COMPACT,
                "胶囊模式：极简",
            )
            AppendMenuW(
                hmenu,
                MF_STRING | (MF_CHECKED if self._cfg.pill_mode == "focus" else 0),
                CMD_MODE_FOCUS,
                "胶囊模式：焦点预览",
            )
            AppendMenuW(hmenu, MF_SEPARATOR, 0, None)

            for i, key in enumerate(THEME_ORDER):
                th = THEMES[key]
                flags = MF_STRING | (MF_CHECKED if key == self._cfg.theme else 0)
                AppendMenuW(hsub, flags, CMD_THEME_BASE + i, th.label)
            if AppendMenuW(hmenu, MF_POPUP, int(hsub), "切换主题"):
                sub_attached = True

            AppendMenuW(
                hmenu,
                MF_STRING | (MF_CHECKED if self._cfg.pinned else 0),
                CMD_PIN,
                "置顶固定 (Pin)",
            )
            AppendMenuW(
                hmenu,
                MF_STRING | (MF_CHECKED if self._cfg.edge_tuck else 0),
                CMD_EDGE_TUCK,
                "贴边自动半隐",
            )
            AppendMenuW(
                hmenu,
                MF_STRING | (MF_CHECKED if auto_on else 0),
                CMD_AUTOSTART,
                "开机自动启动",
            )
            AppendMenuW(hmenu, MF_STRING, CMD_SHORTCUT, "创建桌面与开始菜单图标")
            AppendMenuW(hmenu, MF_STRING, CMD_RESET_POS, "重置位置")
            AppendMenuW(hmenu, MF_SEPARATOR, 0, None)
            AppendMenuW(hmenu, MF_STRING, CMD_OPEN_TODO, "打开 todo.md")
            AppendMenuW(
                hmenu,
                MF_STRING | (0 if done > 0 else MF_GRAYED),
                CMD_CLEAR_DONE,
                "清理已完成",
            )
            AppendMenuW(hmenu, MF_SEPARATOR, 0, None)
            AppendMenuW(hmenu, MF_STRING, CMD_EXIT, "退出 JotPill")

            pt = wintypes.POINT()
            GetCursorPos(ctypes.byref(pt))
            SetForegroundWindow(owner_hwnd)
            cmd = int(
                TrackPopupMenuEx(
                    hmenu,
                    TPM_RETURNCMD | TPM_RIGHTBUTTON | TPM_NONOTIFY,
                    pt.x,
                    pt.y,
                    owner_hwnd,
                    None,
                )
            )
            PostMessageW(owner_hwnd, 0, 0, 0)
            self._handle_menu_cmd(cmd)
        finally:
            if not sub_attached and hsub:
                DestroyMenu(hsub)
            DestroyMenu(hmenu)
            self._in_menu = False

    def _handle_menu_cmd(self, cmd: int) -> None:
        if cmd == CMD_TOGGLE:
            self.toggle_expand()
        elif cmd == CMD_MODE_COMPACT:
            self._set_pill_mode("compact")
        elif cmd == CMD_MODE_FOCUS:
            self._set_pill_mode("focus")
        elif cmd == CMD_PIN:
            self._toggle_pin()
        elif cmd == CMD_EDGE_TUCK:
            self._toggle_edge_tuck()
        elif cmd == CMD_AUTOSTART:
            try:
                from .autostart import is_autostart_enabled, set_autostart

                set_autostart(not is_autostart_enabled())
            except Exception:
                pass
        elif cmd == CMD_SHORTCUT:
            try:
                from .shortcut import install_shortcuts

                install_shortcuts()
                self._apply_window_icons()
                self._setup_tray()
            except Exception:
                pass
        elif cmd == CMD_RESET_POS:
            self._reset_position()
        elif cmd == CMD_OPEN_TODO:
            self._open_todo_file()
        elif cmd == CMD_CLEAR_DONE:
            self._clear_completed_tasks()
        elif cmd == CMD_EXIT:
            PostMessageW(self._pill_hwnd, WM_CLOSE, 0, 0)
        elif CMD_THEME_BASE <= cmd < CMD_THEME_BASE + len(THEME_ORDER):
            self._set_theme(THEME_ORDER[cmd - CMD_THEME_BASE])

    def _show_row_context_menu(self, row_idx: int) -> None:
        if not (0 <= row_idx < len(self._visible_items)):
            return
        orig_idx, task = self._visible_items[row_idx]
        self._in_menu = True
        hmenu = CreatePopupMenu()
        try:
            AppendMenuW(hmenu, MF_STRING, CMD_ROW_EDIT, "编辑任务 (双击)")
            AppendMenuW(hmenu, MF_STRING, CMD_ROW_COPY, "复制任务文本")
            AppendMenuW(hmenu, MF_STRING, CMD_ROW_PRIO, "切换优先级 (!1 / !2 / 普通)")
            AppendMenuW(hmenu, MF_STRING, CMD_ROW_TOGGLE, "恢复待办" if task.done else "标记完成")
            AppendMenuW(hmenu, MF_SEPARATOR, 0, None)
            AppendMenuW(hmenu, MF_STRING, CMD_ROW_DELETE, "删除任务")

            pt = wintypes.POINT()
            GetCursorPos(ctypes.byref(pt))
            cmd = int(
                TrackPopupMenuEx(
                    hmenu,
                    TPM_RETURNCMD | TPM_RIGHTBUTTON | TPM_NONOTIFY,
                    pt.x,
                    pt.y,
                    self._card_hwnd,
                    None,
                )
            )
            if cmd == CMD_ROW_EDIT:
                self._enter_edit_mode(orig_idx)
            elif cmd == CMD_ROW_COPY:
                _copy_text_to_clipboard(self._card_hwnd, task.title)
            elif cmd == CMD_ROW_PRIO:
                self._cycle_task_priority_at(orig_idx)
            elif cmd == CMD_ROW_TOGGLE:
                self._start_check_animation(orig_idx)
            elif cmd == CMD_ROW_DELETE:
                self._delete_task_at(orig_idx)
        finally:
            DestroyMenu(hmenu)
            self._in_menu = False

    # -----------------------------------------------------------------------
    # Card Hit-Test Helper (Logical Hover Tuple Diffing)
    # -----------------------------------------------------------------------
    def _hit_test_card(self, x: int, y: int) -> tuple[str, int, str]:
        """Return (zone, visible_row_index_or_-1, row_action: ''|'check'|'delete')."""
        for key in (
            "btn_theme",
            "btn_mode",
            "btn_pin",
            "btn_collapse",
            "tab_all",
            "tab_active",
            "tab_done",
        ):
            if _pt_in_rect(x, y, self._hit_rects.get(key)):
                return key, -1, ""

        if (
            self._show_undo_btn
            and self._undo.can_undo
            and _pt_in_rect(x, y, self._hit_rects.get("btn_undo"))
        ):
            return "btn_undo", -1, ""

        _, _, done = count_stats(self._tasks)
        if done > 0 and _pt_in_rect(x, y, self._hit_rects.get("btn_clear")):
            return "btn_clear", -1, ""

        if _pt_in_rect(x, y, self._hit_rects.get("input_shell")):
            return "input_shell", -1, ""

        if _pt_in_rect(x, y, self._hit_rects.get("header_drag")):
            return "header_drag", -1, ""

        list_top = self._px(LIST_TOP)
        list_bottom = self._px(LIST_BOTTOM)
        if list_top <= y < list_bottom and self._visible_items:
            row_h = self._px(ROW_H)
            row_i = (y - list_top + self._scroll_y) // row_h
            if 0 <= row_i < len(self._visible_items):
                cw = self._px(CARD_W)
                if cw - self._px(38) <= x <= cw - self._px(10):
                    return "row", int(row_i), "delete"
                if self._px(14) <= x <= self._px(44):
                    return "row", int(row_i), "check"
                return "row", int(row_i), ""

        return "", -1, ""

    # -----------------------------------------------------------------------
    # Shared Keyboard Shortcut Handler (Card + Subclassed EDIT)
    # -----------------------------------------------------------------------
    def _handle_card_key(self, vk: int, from_edit: bool) -> bool:
        ctrl = _ctrl_down()

        if vk == VK_ESCAPE:
            if self._editing_orig_idx is not None:
                self._exit_edit_mode(clear_text=True)
                return True
            self.collapse_to_pill()
            return True

        if vk == VK_UP:
            if self._visible_items:
                self._selected_row = (
                    len(self._visible_items) - 1
                    if self._selected_row <= 0
                    else self._selected_row - 1
                )
                self._ensure_selected_visible()
                InvalidateRect(self._card_hwnd, None, False)
            return True

        if vk == VK_DOWN:
            if self._visible_items:
                self._selected_row = (
                    0
                    if self._selected_row < 0 or self._selected_row >= len(self._visible_items) - 1
                    else self._selected_row + 1
                )
                self._ensure_selected_visible()
                InvalidateRect(self._card_hwnd, None, False)
            return True

        if ctrl and vk == VK_RETURN:
            if 0 <= self._selected_row < len(self._visible_items):
                self._start_check_animation(self._visible_items[self._selected_row][0])
            return True

        if ctrl and vk == VK_DELETE:
            if 0 <= self._selected_row < len(self._visible_items):
                self._delete_task_at(self._visible_items[self._selected_row][0])
            return True

        if ctrl and vk == VK_1:
            self._switch_filter("all")
            return True
        if ctrl and vk == VK_2:
            self._switch_filter("active")
            return True
        if ctrl and vk == VK_3:
            self._switch_filter("done")
            return True

        if (
            ctrl
            and vk == VK_Z
            and (not from_edit or GetWindowTextLengthW(self._edit_hwnd) == 0)
            and self._undo.can_undo
        ):
            self._perform_undo()
            return True

        return False

    # -----------------------------------------------------------------------
    # Window Procedure: PillWindow
    # -----------------------------------------------------------------------
    def _on_pill_msg(self, hwnd: int, msg: int, wparam: int, lparam: int) -> int:
        if msg == WM_MOUSEMOVE:
            if not self._pill_tracking:
                tme = TRACKMOUSEEVENT(ctypes.sizeof(TRACKMOUSEEVENT), TME_LEAVE, hwnd, 0)
                TrackMouseEvent(ctypes.byref(tme))
                self._pill_tracking = True

            if self._tucked and not self._tuck_animating:
                self._pill_hover = True
                self._start_tuck_slide(tuck_in=False)
            else:
                KillTimer(hwnd, TIMER_TUCK_DELAY)
                if not self._pill_hover:
                    self._pill_hover = True
                    self._render_pill()

            if self._pill_down:
                pt = wintypes.POINT()
                GetCursorPos(ctypes.byref(pt))
                dx = pt.x - self._drag_start_cursor[0]
                dy = pt.y - self._drag_start_cursor[1]
                threshold = self._px(4)
                if not self._pill_dragging and (abs(dx) > threshold or abs(dy) > threshold):
                    self._pill_dragging = True
                if self._pill_dragging:
                    nx = self._drag_start_win[0] + dx
                    ny = self._drag_start_win[1] + dy
                    SetWindowPos(hwnd, HWND_TOPMOST, nx, ny, 0, 0, SWP_NOSIZE | SWP_NOACTIVATE)
            return 0

        if msg == WM_MOUSELEAVE:
            self._pill_tracking = False
            if self._pill_hover:
                self._pill_hover = False
                if not self._tuck_animating:
                    self._render_pill()
            if (
                self._cfg.edge_tuck
                and self._tuck_side
                and not self._tucked
                and not self._pill_dragging
                and not self._in_menu
                and not self._expanded
            ):
                SetTimer(hwnd, TIMER_TUCK_DELAY, 600, None)
            return 0

        if msg == WM_TIMER:
            if wparam == TIMER_TRIM_MEM:
                KillTimer(hwnd, TIMER_TRIM_MEM)
                if not self._expanded:
                    gc.collect()
                    heap_minimize()
                    empty_working_set()
                return 0
            if wparam == TIMER_PILL_OSD:
                KillTimer(hwnd, TIMER_PILL_OSD)
                self._pill_osd_text = ""
                if not self._expanded:
                    self._render_pill()
                return 0
            if wparam == TIMER_TUCK_ANIM:
                self._step_tuck_anim()
                return 0
            if wparam == TIMER_TUCK_DELAY:
                KillTimer(hwnd, TIMER_TUCK_DELAY)
                if not self._pill_hover and not self._expanded and not self._in_menu:
                    self._start_tuck_slide(tuck_in=True)
                return 0

        if msg == WM_SETCURSOR:
            if (lparam & 0xFFFF) == HTCLIENT:
                SetCursor(self._cursor_hand)
                return 1
            return DefWindowProcW(hwnd, msg, wparam, lparam)

        if msg == WM_LBUTTONDOWN:
            pt = wintypes.POINT()
            GetCursorPos(ctypes.byref(pt))
            self._pill_down = True
            self._pill_dragging = False
            self._drag_start_cursor = (int(pt.x), int(pt.y))
            self._drag_start_win = self._get_pill_pos()
            SetCapture(hwnd)
            return 0

        if msg == WM_LBUTTONUP:
            if not self._pill_down:
                return 0
            was_dragging = self._pill_dragging
            self._pill_down = False
            self._pill_dragging = False
            ReleaseCapture()
            if was_dragging:
                px, py = self._get_pill_pos()
                pw, ph = self._pill_pixel_size()
                wl, wt, wr, wb = _get_work_area(hwnd)
                sx, sy = snap_to_edges(
                    px,
                    py,
                    pw,
                    ph,
                    wl,
                    wt,
                    wr,
                    wb,
                    threshold=self._px(16),
                    margin=self._px(6),
                )
                SetWindowPos(hwnd, HWND_TOPMOST, sx, sy, 0, 0, SWP_NOSIZE | SWP_NOACTIVATE)
                self._cfg.x, self._cfg.y = sx, sy
                save_config(self._cfg)
                self._tuck_side = self._detect_tuck_side(sx, pw)
                self._tucked = False
            else:
                self.expand_card()
            return 0

        if msg == WM_MBUTTONUP:
            self._toggle_pill_mode()
            return 0

        if msg == WM_MOUSEWHEEL:
            delta = _hi_signed(wparam)
            keys = wparam & 0xFFFF

            # Ctrl + Wheel: adjust capsule opacity (55%..100%) with 700ms inline OSD
            if keys & MK_CONTROL:
                step = 5 if delta > 0 else -5
                self._set_opacity(self._cfg.opacity + step, show_osd=True)
                return 0

            focus_list = get_focus_tasks(self._tasks)
            # Shift + Wheel: explicitly scroll featured pending task in Focus-Peek pill
            if keys & MK_SHIFT:
                if self._cfg.pill_mode != "focus":
                    self._set_pill_mode("focus")
                if len(focus_list) > 1:
                    self._focus_idx = (self._focus_idx + (-1 if delta > 0 else 1)) % len(focus_list)
                    self._render_pill()
                return 0

            # Plain Wheel: toggle Compact <-> Focus-Peek (and browse focus tasks)
            if delta < 0:
                if self._cfg.pill_mode == "compact":
                    self._set_pill_mode("focus")
                elif len(focus_list) > 1:
                    self._focus_idx = (self._focus_idx + 1) % len(focus_list)
                    self._render_pill()
                else:
                    self._set_pill_mode("compact")
            else:
                if self._cfg.pill_mode == "focus":
                    if len(focus_list) > 1 and self._focus_idx > 0:
                        self._focus_idx -= 1
                        self._render_pill()
                    else:
                        self._set_pill_mode("compact")
                else:
                    self._set_pill_mode("focus")
            return 0

        if msg == WM_RBUTTONUP:
            self._show_app_context_menu(hwnd)
            return 0

        if msg == WM_HOTKEY and wparam == HOTKEY_ID:
            self.toggle_expand()
            return 0

        if msg == WM_JOTPILL_TRAY:
            event = lparam & 0xFFFF
            if event == WM_LBUTTONUP:
                self.toggle_expand()
            elif event == WM_RBUTTONUP:
                self._show_app_context_menu(hwnd)
            return 0

        if msg == WM_JOTPILL_RELOAD:
            self._reload_from_disk()
            return 0

        if msg == WM_JOTPILL_TOGGLE:
            self.toggle_expand()
            return 0

        if msg == WM_JOTPILL_CYCLE_THEME:
            self._cycle_theme()
            return 0

        if msg == WM_JOTPILL_TOGGLE_MODE:
            self._toggle_pill_mode()
            return 0

        if msg == WM_JOTPILL_SET_OPACITY:
            self._set_opacity(int(wparam), show_osd=True)
            return 0

        if msg == WM_JOTPILL_TOGGLE_TUCK:
            self._toggle_edge_tuck()
            return 0

        if msg == WM_DPICHANGED:
            new_dpi = _lo_signed(wparam)
            if new_dpi >= 96 and new_dpi != self._dpi:
                self._apply_dpi_change(new_dpi)
            return 0

        if msg == WM_CLOSE:
            self._cleanup_and_quit()
            return 0

        if msg == WM_DESTROY:
            PostQuitMessage(0)
            return 0

        return DefWindowProcW(hwnd, msg, wparam, lparam)

    def _apply_dpi_change(self, new_dpi: int) -> None:
        self._dpi = new_dpi
        self._scale = self._dpi / 96.0
        if self._card_hwnd:
            self._rebuild_edit_gdi_resources()
            self._layout_edit_control()
            self._update_card_hit_rects()
        self._apply_window_icons()
        self._setup_tray()
        self._release_card_resources()
        pw, ph = self._pill_pixel_size()
        px, py = self._get_untucked_pill_pos()
        SetWindowPos(self._pill_hwnd, HWND_TOPMOST, px, py, pw, ph, SWP_NOACTIVATE)
        if self._card_hwnd:
            cw, ch = self._card_pixel_size()
            SetWindowPos(self._card_hwnd, HWND_TOPMOST, 0, 0, cw, ch, SWP_NOMOVE | SWP_NOACTIVATE)
        if self._expanded:
            InvalidateRect(self._card_hwnd, None, False)
        else:
            self._render_pill()

    # -----------------------------------------------------------------------
    # Window Procedure: CardWindow
    # -----------------------------------------------------------------------
    def _on_card_msg(self, hwnd: int, msg: int, wparam: int, lparam: int) -> int:
        if msg == WM_ERASEBKGND:
            return 1

        if msg == WM_PAINT:
            self._paint_card()
            return 0

        if msg == WM_TIMER:
            if wparam == TIMER_EXPAND_ANIM:
                self._step_expand_animation()
                return 0
            if wparam == TIMER_CHECK_ANIM:
                self._step_check_animation()
                return 0

        if msg == WM_CTLCOLOREDIT:
            hdc = int(wparam)
            SetTextColor(hdc, colorref(self._theme.text))
            SetBkColor(hdc, colorref(self._theme.input_bg))
            return self._edit_brush

        if msg == WM_ACTIVATE:
            state = wparam & 0xFFFF
            if (
                state == WA_INACTIVE
                and self._expanded
                and not self._cfg.pinned
                and not self._in_menu
                and not self._ime_composing
            ):
                other = int(lparam)
                if other not in (self._card_hwnd, self._edit_hwnd, self._pill_hwnd):
                    self.collapse_to_pill()
            return 0

        if msg == WM_MOUSEMOVE:
            if not self._card_tracking:
                tme = TRACKMOUSEEVENT(ctypes.sizeof(TRACKMOUSEEVENT), TME_LEAVE, hwnd, 0)
                TrackMouseEvent(ctypes.byref(tme))
                self._card_tracking = True

            if self._card_dragging:
                pt = wintypes.POINT()
                GetCursorPos(ctypes.byref(pt))
                nx = self._drag_start_win[0] + (pt.x - self._drag_start_cursor[0])
                ny = self._drag_start_win[1] + (pt.y - self._drag_start_cursor[1])
                SetWindowPos(hwnd, HWND_TOPMOST, nx, ny, 0, 0, SWP_NOSIZE | SWP_NOACTIVATE)
                return 0

            # Strict hover-state diffing: zero GDI+ repaint if logical hover tuple is unchanged!
            mx, my = _lo_signed(lparam), _hi_signed(lparam)
            new_hover = self._hit_test_card(mx, my)
            if new_hover != self._hover_state:
                self._hover_state = new_hover
                InvalidateRect(hwnd, None, False)
            return 0

        if msg == WM_MOUSELEAVE:
            self._card_tracking = False
            if self._hover_state != ("", -1, ""):
                self._hover_state = ("", -1, "")
                InvalidateRect(hwnd, None, False)
            return 0

        if msg == WM_SETCURSOR:
            if (lparam & 0xFFFF) == HTCLIENT:
                zone = self._hover_state[0]
                if zone == "input_shell":
                    SetCursor(self._cursor_ibeam)
                elif zone in (
                    "btn_theme",
                    "btn_mode",
                    "btn_pin",
                    "btn_collapse",
                    "tab_all",
                    "tab_active",
                    "tab_done",
                    "btn_clear",
                    "btn_undo",
                    "row",
                ):
                    SetCursor(self._cursor_hand)
                else:
                    SetCursor(self._cursor_arrow)
                return 1
            return DefWindowProcW(hwnd, msg, wparam, lparam)

        if msg == WM_LBUTTONDOWN:
            mx, my = _lo_signed(lparam), _hi_signed(lparam)
            zone, row_i, row_action = self._hit_test_card(mx, my)
            if zone == "header_drag":
                pt = wintypes.POINT()
                GetCursorPos(ctypes.byref(pt))
                rc = wintypes.RECT()
                GetWindowRect(hwnd, ctypes.byref(rc))
                self._card_dragging = True
                self._drag_start_cursor = (int(pt.x), int(pt.y))
                self._drag_start_win = (int(rc.left), int(rc.top))
                SetCapture(hwnd)
                return 0
            if zone == "input_shell":
                if self._edit_hwnd:
                    SetFocus(self._edit_hwnd)
                return 0
            if zone == "btn_theme":
                self._cycle_theme()
            elif zone == "btn_mode":
                self._toggle_pill_mode()
            elif zone == "btn_pin":
                self._toggle_pin()
            elif zone == "btn_collapse":
                self.collapse_to_pill()
            elif zone == "tab_all":
                self._switch_filter("all")
            elif zone == "tab_active":
                self._switch_filter("active")
            elif zone == "tab_done":
                self._switch_filter("done")
            elif zone == "btn_clear":
                self._clear_completed_tasks()
            elif zone == "btn_undo":
                self._perform_undo()
            elif zone == "row" and 0 <= row_i < len(self._visible_items):
                orig_idx = self._visible_items[row_i][0]
                if row_action == "delete":
                    self._delete_task_at(orig_idx)
                elif row_action == "check":
                    self._start_check_animation(orig_idx)
                else:
                    self._selected_row = row_i
                    InvalidateRect(hwnd, None, False)
            return 0

        if msg == WM_LBUTTONDBLCLK:
            mx, my = _lo_signed(lparam), _hi_signed(lparam)
            zone, row_i, row_action = self._hit_test_card(mx, my)
            if zone == "row" and row_action != "delete" and 0 <= row_i < len(self._visible_items):
                self._selected_row = row_i
                self._enter_edit_mode(self._visible_items[row_i][0])
            return 0

        if msg == WM_LBUTTONUP:
            if self._card_dragging:
                self._card_dragging = False
                ReleaseCapture()
                rc = wintypes.RECT()
                if GetWindowRect(hwnd, ctypes.byref(rc)):
                    cw, ch = self._card_pixel_size()
                    wl, wt, wr, wb = _get_work_area(hwnd)
                    cx, cy = clamp_rect_pos(
                        int(rc.left), int(rc.top), cw, ch, wl, wt, wr, wb, margin=self._px(4)
                    )
                    SetWindowPos(hwnd, HWND_TOPMOST, cx, cy, 0, 0, SWP_NOSIZE | SWP_NOACTIVATE)
            return 0

        if msg == WM_RBUTTONUP:
            mx, my = _lo_signed(lparam), _hi_signed(lparam)
            zone, row_i, _ = self._hit_test_card(mx, my)
            if zone == "row" and row_i >= 0:
                self._show_row_context_menu(row_i)
            else:
                self._show_app_context_menu(hwnd)
            return 0

        if msg == WM_MOUSEWHEEL:
            delta = _hi_signed(wparam)
            step = self._px(36)
            self._scroll_y -= int((delta / 120.0) * step)
            self._clamp_scroll()
            InvalidateRect(hwnd, None, False)
            return 0

        if msg == WM_KEYDOWN and self._handle_card_key(int(wparam), from_edit=False):
            return 0

        if msg == WM_DPICHANGED:
            new_dpi = _lo_signed(wparam)
            if new_dpi >= 96 and new_dpi != self._dpi:
                self._apply_dpi_change(new_dpi)
            return 0

        if msg == WM_CLOSE:
            self.collapse_to_pill()
            return 0

        return DefWindowProcW(hwnd, msg, wparam, lparam)

    # -----------------------------------------------------------------------
    # Subclassed Native Win32 EDIT Control (IME-Safe Quick Capture & In-Place Edit)
    # -----------------------------------------------------------------------
    def _on_edit_msg(self, hwnd: int, msg: int, wparam: int, lparam: int) -> int:
        if msg == WM_IME_STARTCOMPOSITION:
            self._ime_composing = True
        elif msg == WM_IME_ENDCOMPOSITION:
            self._ime_composing = False
        elif msg == WM_KEYDOWN:
            vk = int(wparam)
            if vk == VK_RETURN and not _ctrl_down():
                self._submit_edit_task()
                return 0
            if self._handle_card_key(vk, from_edit=True):
                return 0
        elif msg == WM_CHAR:
            if wparam in (VK_RETURN, VK_ESCAPE):
                return 0
        elif msg == WM_SETFOCUS:
            self._edit_focused = True
            InvalidateRect(self._card_hwnd, None, False)
        elif msg == WM_KILLFOCUS:
            self._edit_focused = False
            InvalidateRect(self._card_hwnd, None, False)

        return CallWindowProcW(self._orig_edit_proc, hwnd, msg, wparam, lparam)

    # -----------------------------------------------------------------------
    # Clean Shutdown (Zero Resource Leaks)
    # -----------------------------------------------------------------------
    def _cleanup_and_quit(self) -> None:
        if self._pill_hwnd:
            for tid in (TIMER_TRIM_MEM, TIMER_PILL_OSD, TIMER_TUCK_ANIM, TIMER_TUCK_DELAY):
                KillTimer(self._pill_hwnd, tid)
        if self._card_hwnd:
            for tid in (TIMER_EXPAND_ANIM, TIMER_CHECK_ANIM):
                KillTimer(self._card_hwnd, tid)
        self._animating = False
        self._tuck_animating = False
        self._check_anim_orig_idx = None

        if self._hotkey_registered and self._pill_hwnd:
            UnregisterHotKey(self._pill_hwnd, HOTKEY_ID)
            self._hotkey_registered = False

        self._remove_tray()
        self._release_card_resources()

        if self._card_hwnd:
            DestroyWindow(self._card_hwnd)
            self._card_hwnd = 0
            self._edit_hwnd = 0

        if self._edit_font:
            DeleteObject(self._edit_font)
            self._edit_font = 0
        if self._edit_brush:
            DeleteObject(self._edit_brush)
            self._edit_brush = 0
        if self._icon_small:
            DestroyIcon(self._icon_small)
            self._icon_small = 0
        if self._icon_big:
            DestroyIcon(self._icon_big)
            self._icon_big = 0

        if self._pill_hwnd:
            hwnd = self._pill_hwnd
            self._pill_hwnd = 0
            DestroyWindow(hwnd)

        UnregisterClassW(CARD_WINDOW_CLASS, self._hinst)
        UnregisterClassW(PILL_WINDOW_CLASS, self._hinst)
        self._gdip.shutdown()


def run() -> int:
    """Entry point for the resident Windows UI."""
    if sys.platform != "win32":
        sys.stderr.write("JotPill GUI requires Windows.\n")
        return 1
    app = JotPillApp()
    return app.start()
