"""64-bit ctypes bindings & vector drawing helpers for gdiplus.dll and dwmapi.dll."""

from __future__ import annotations

import ctypes
from ctypes import wintypes

from .themes import Theme, argb, colorref

# ---------------------------------------------------------------------------
# GDI+ Constants
# ---------------------------------------------------------------------------
SMOOTHING_MODE_HIGH_QUALITY = 2
SMOOTHING_MODE_ANTIALIAS = 4
PIXEL_OFFSET_MODE_HIGH_QUALITY = 2
INTERPOLATION_MODE_HIGH_QUALITY_BICUBIC = 7
TEXT_HINT_ANTIALIAS_GRIDFIT = 4
TEXT_HINT_CLEARTYPE_GRIDFIT = 5

PIXEL_FORMAT_32BPP_PARGB = 0x000E200B
PIXEL_FORMAT_32BPP_ARGB = 0x0026200A

UNIT_PIXEL = 2

FONT_STYLE_REGULAR = 0
FONT_STYLE_BOLD = 1

ALIGN_NEAR = 0
ALIGN_CENTER = 1
ALIGN_FAR = 2

TRIMMING_NONE = 0
TRIMMING_ELLIPSIS_CHAR = 3

STRING_FORMAT_FLAGS_NO_WRAP = 0x00001000
STRING_FORMAT_FLAGS_MEASURE_TRAILING_SPACES = 0x00000800

LINE_CAP_ROUND = 2
DASH_CAP_FLAT = 0
LINE_JOIN_ROUND = 2
FILL_MODE_ALTERNATE = 0
WRAP_MODE_TILE_FLIP_XY = 3
COMBINE_MODE_REPLACE = 0

# DWM Constants
DWMWA_USE_IMMERSIVE_DARK_MODE = 20
DWMWA_WINDOW_CORNER_PREFERENCE = 33
DWMWA_BORDER_COLOR = 34
DWMWA_SYSTEMBACKDROP_TYPE = 38

DWMWCP_ROUND = 2
DWMSBT_TRANSIENTWINDOW = 3

FONT_FALLBACK_CHAIN: tuple[str, ...] = (
    "Segoe UI Variable Text",
    "Segoe UI",
    "Microsoft YaHei UI",
)


# ---------------------------------------------------------------------------
# 64-bit Safe Structs
# ---------------------------------------------------------------------------
class GdiplusStartupInput(ctypes.Structure):
    _fields_ = [
        ("GdiplusVersion", ctypes.c_uint32),
        ("DebugEventCallback", ctypes.c_void_p),
        ("SuppressBackgroundThread", ctypes.c_int),
        ("SuppressExternalCodecs", ctypes.c_int),
    ]


class RectF(ctypes.Structure):
    _fields_ = [
        ("X", ctypes.c_float),
        ("Y", ctypes.c_float),
        ("Width", ctypes.c_float),
        ("Height", ctypes.c_float),
    ]


class PointF(ctypes.Structure):
    _fields_ = [
        ("X", ctypes.c_float),
        ("Y", ctypes.c_float),
    ]


# ---------------------------------------------------------------------------
# DLL Loading & Explicit 64-bit argtypes / restype
# ---------------------------------------------------------------------------
_gdip = ctypes.WinDLL("gdiplus", use_last_error=True)

_GpStatus = ctypes.c_int
_GpPtr = ctypes.c_void_p
_GpPtrRef = ctypes.POINTER(ctypes.c_void_p)
_ARGB = ctypes.c_uint32
_REAL = ctypes.c_float


def _bind(func, argtypes, restype=_GpStatus):
    func.argtypes = argtypes
    func.restype = restype
    return func


GdiplusStartup = _bind(
    _gdip.GdiplusStartup,
    [ctypes.POINTER(ctypes.c_size_t), ctypes.POINTER(GdiplusStartupInput), ctypes.c_void_p],
)
GdiplusShutdown = _bind(_gdip.GdiplusShutdown, [ctypes.c_size_t], restype=None)

GdipCreateFromHDC = _bind(_gdip.GdipCreateFromHDC, [wintypes.HDC, _GpPtrRef])
GdipGetImageGraphicsContext = _bind(_gdip.GdipGetImageGraphicsContext, [_GpPtr, _GpPtrRef])
GdipDeleteGraphics = _bind(_gdip.GdipDeleteGraphics, [_GpPtr])
GdipGraphicsClear = _bind(_gdip.GdipGraphicsClear, [_GpPtr, _ARGB])
GdipSetSmoothingMode = _bind(_gdip.GdipSetSmoothingMode, [_GpPtr, ctypes.c_int])
GdipSetPixelOffsetMode = _bind(_gdip.GdipSetPixelOffsetMode, [_GpPtr, ctypes.c_int])
GdipSetInterpolationMode = _bind(_gdip.GdipSetInterpolationMode, [_GpPtr, ctypes.c_int])
GdipSetTextRenderingHint = _bind(_gdip.GdipSetTextRenderingHint, [_GpPtr, ctypes.c_int])
GdipSetClipRect = _bind(
    _gdip.GdipSetClipRect,
    [_GpPtr, _REAL, _REAL, _REAL, _REAL, ctypes.c_int],
)
GdipResetClip = _bind(_gdip.GdipResetClip, [_GpPtr])

GdipCreateBitmapFromScan0 = _bind(
    _gdip.GdipCreateBitmapFromScan0,
    [ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, _GpPtrRef],
)
GdipDisposeImage = _bind(_gdip.GdipDisposeImage, [_GpPtr])
GdipCreateHICONFromBitmap = _bind(
    _gdip.GdipCreateHICONFromBitmap,
    [_GpPtr, ctypes.POINTER(wintypes.HICON)],
)

GdipCreateSolidFill = _bind(_gdip.GdipCreateSolidFill, [_ARGB, _GpPtrRef])
GdipCreateLineBrush = _bind(
    _gdip.GdipCreateLineBrush,
    [
        ctypes.POINTER(PointF),
        ctypes.POINTER(PointF),
        _ARGB,
        _ARGB,
        ctypes.c_int,
        _GpPtrRef,
    ],
)
GdipDeleteBrush = _bind(_gdip.GdipDeleteBrush, [_GpPtr])

GdipCreatePen1 = _bind(_gdip.GdipCreatePen1, [_ARGB, _REAL, ctypes.c_int, _GpPtrRef])
GdipCreatePen2 = _bind(_gdip.GdipCreatePen2, [_GpPtr, _REAL, ctypes.c_int, _GpPtrRef])
GdipSetPenLineCap197819 = _bind(
    _gdip.GdipSetPenLineCap197819,
    [_GpPtr, ctypes.c_int, ctypes.c_int, ctypes.c_int],
)
GdipSetPenLineJoin = _bind(_gdip.GdipSetPenLineJoin, [_GpPtr, ctypes.c_int])
GdipDeletePen = _bind(_gdip.GdipDeletePen, [_GpPtr])

GdipCreatePath = _bind(_gdip.GdipCreatePath, [ctypes.c_int, _GpPtrRef])
GdipDeletePath = _bind(_gdip.GdipDeletePath, [_GpPtr])
GdipAddPathArc = _bind(
    _gdip.GdipAddPathArc,
    [_GpPtr, _REAL, _REAL, _REAL, _REAL, _REAL, _REAL],
)
GdipAddPathLine = _bind(
    _gdip.GdipAddPathLine,
    [_GpPtr, _REAL, _REAL, _REAL, _REAL],
)
GdipClosePathFigure = _bind(_gdip.GdipClosePathFigure, [_GpPtr])

GdipFillPath = _bind(_gdip.GdipFillPath, [_GpPtr, _GpPtr, _GpPtr])
GdipDrawPath = _bind(_gdip.GdipDrawPath, [_GpPtr, _GpPtr, _GpPtr])
GdipFillRectangle = _bind(
    _gdip.GdipFillRectangle,
    [_GpPtr, _GpPtr, _REAL, _REAL, _REAL, _REAL],
)
GdipFillEllipse = _bind(
    _gdip.GdipFillEllipse,
    [_GpPtr, _GpPtr, _REAL, _REAL, _REAL, _REAL],
)
GdipDrawEllipse = _bind(
    _gdip.GdipDrawEllipse,
    [_GpPtr, _GpPtr, _REAL, _REAL, _REAL, _REAL],
)
GdipDrawArc = _bind(
    _gdip.GdipDrawArc,
    [_GpPtr, _GpPtr, _REAL, _REAL, _REAL, _REAL, _REAL, _REAL],
)
GdipDrawLine = _bind(
    _gdip.GdipDrawLine,
    [_GpPtr, _GpPtr, _REAL, _REAL, _REAL, _REAL],
)

GdipCreateFontFamilyFromName = _bind(
    _gdip.GdipCreateFontFamilyFromName,
    [wintypes.LPCWSTR, _GpPtr, _GpPtrRef],
)
GdipGetGenericFontFamilySansSerif = _bind(
    _gdip.GdipGetGenericFontFamilySansSerif,
    [_GpPtrRef],
)
GdipDeleteFontFamily = _bind(_gdip.GdipDeleteFontFamily, [_GpPtr])

GdipCreateFont = _bind(
    _gdip.GdipCreateFont,
    [_GpPtr, _REAL, ctypes.c_int, ctypes.c_int, _GpPtrRef],
)
GdipDeleteFont = _bind(_gdip.GdipDeleteFont, [_GpPtr])

GdipCreateStringFormat = _bind(
    _gdip.GdipCreateStringFormat,
    [ctypes.c_int, ctypes.c_uint16, _GpPtrRef],
)
GdipSetStringFormatAlign = _bind(_gdip.GdipSetStringFormatAlign, [_GpPtr, ctypes.c_int])
GdipSetStringFormatLineAlign = _bind(_gdip.GdipSetStringFormatLineAlign, [_GpPtr, ctypes.c_int])
GdipSetStringFormatTrimming = _bind(_gdip.GdipSetStringFormatTrimming, [_GpPtr, ctypes.c_int])
GdipDeleteStringFormat = _bind(_gdip.GdipDeleteStringFormat, [_GpPtr])

GdipDrawString = _bind(
    _gdip.GdipDrawString,
    [_GpPtr, wintypes.LPCWSTR, ctypes.c_int, _GpPtr, ctypes.POINTER(RectF), _GpPtr, _GpPtr],
)
GdipMeasureString = _bind(
    _gdip.GdipMeasureString,
    [
        _GpPtr,
        wintypes.LPCWSTR,
        ctypes.c_int,
        _GpPtr,
        ctypes.POINTER(RectF),
        _GpPtr,
        ctypes.POINTER(RectF),
        ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int),
    ],
)

# DWM API (optional graceful fallback on older Windows)
try:
    _dwmapi = ctypes.WinDLL("dwmapi", use_last_error=True)
    DwmSetWindowAttribute = _bind(
        _dwmapi.DwmSetWindowAttribute,
        [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD],
        restype=ctypes.c_long,
    )
except OSError:
    DwmSetWindowAttribute = None


# ---------------------------------------------------------------------------
# GDI+ Lifecycle & Font Resolution
# ---------------------------------------------------------------------------
class GdiplusSession:
    """Manages GdiplusStartup / GdiplusShutdown lifetime cleanly."""

    __slots__ = ("_token", "_started", "font_name")

    def __init__(self) -> None:
        self._token = ctypes.c_size_t(0)
        self._started = False
        self.font_name = FONT_FALLBACK_CHAIN[-1]
        inp = GdiplusStartupInput(1, None, 0, 0)
        status = GdiplusStartup(ctypes.byref(self._token), ctypes.byref(inp), None)
        if status != 0:
            raise RuntimeError(f"GdiplusStartup failed with status {status}")
        self._started = True
        self.font_name = resolve_ui_font_name()

    def shutdown(self) -> None:
        if self._started:
            GdiplusShutdown(self._token.value)
            self._started = False


def resolve_ui_font_name() -> str:
    """Resolve first available UI font in Segoe UI Variable Text -> Segoe UI -> Microsoft YaHei UI."""
    for name in FONT_FALLBACK_CHAIN:
        fam = ctypes.c_void_p(0)
        if GdipCreateFontFamilyFromName(name, None, ctypes.byref(fam)) == 0 and fam.value:
            GdipDeleteFontFamily(fam)
            return name
    return FONT_FALLBACK_CHAIN[-1]


def create_font(
    family_name: str, px_size: float, bold: bool = False
) -> tuple[ctypes.c_void_p, ctypes.c_void_p]:
    """Create (GpFontFamily, GpFont) pair; caller must free with delete_font()."""
    fam = ctypes.c_void_p(0)
    if GdipCreateFontFamilyFromName(family_name, None, ctypes.byref(fam)) != 0 or not fam.value:
        GdipGetGenericFontFamilySansSerif(ctypes.byref(fam))
    font = ctypes.c_void_p(0)
    style = FONT_STYLE_BOLD if bold else FONT_STYLE_REGULAR
    GdipCreateFont(fam, float(px_size), style, UNIT_PIXEL, ctypes.byref(font))
    return fam, font


def delete_font(fam: ctypes.c_void_p | None, font: ctypes.c_void_p | None) -> None:
    if font and font.value:
        GdipDeleteFont(font)
    if fam and fam.value:
        GdipDeleteFontFamily(fam)


def configure_graphics(g: ctypes.c_void_p, *, clear_type: bool) -> None:
    """Enable high-craft anti-aliasing and appropriate text rendering hint."""
    GdipSetSmoothingMode(g, SMOOTHING_MODE_ANTIALIAS)
    GdipSetPixelOffsetMode(g, PIXEL_OFFSET_MODE_HIGH_QUALITY)
    GdipSetTextRenderingHint(
        g,
        TEXT_HINT_CLEARTYPE_GRIDFIT if clear_type else TEXT_HINT_ANTIALIAS_GRIDFIT,
    )


# ---------------------------------------------------------------------------
# DWM Windows 11 Chrome Helper
# ---------------------------------------------------------------------------
def apply_dwm_chrome(hwnd: int, theme: Theme) -> bool:
    """Apply Windows 11 DWM rounded corners, dark mode, border color, and backdrop.

    Returns True when Windows 11 native rounded corners are active; False on
    Windows 10 fallback so callers can paint a crisp 1px outer frame.
    """
    if DwmSetWindowAttribute is None or not hwnd:
        return False

    dark_val = ctypes.c_int(1 if theme.is_dark else 0)
    DwmSetWindowAttribute(
        hwnd,
        DWMWA_USE_IMMERSIVE_DARK_MODE,
        ctypes.byref(dark_val),
        ctypes.sizeof(dark_val),
    )

    corner_pref = ctypes.c_int(DWMWCP_ROUND)
    hr_corner = DwmSetWindowAttribute(
        hwnd,
        DWMWA_WINDOW_CORNER_PREFERENCE,
        ctypes.byref(corner_pref),
        ctypes.sizeof(corner_pref),
    )

    border_col = wintypes.DWORD(colorref(theme.border))
    DwmSetWindowAttribute(
        hwnd,
        DWMWA_BORDER_COLOR,
        ctypes.byref(border_col),
        ctypes.sizeof(border_col),
    )

    backdrop = ctypes.c_int(DWMSBT_TRANSIENTWINDOW)
    DwmSetWindowAttribute(
        hwnd,
        DWMWA_SYSTEMBACKDROP_TYPE,
        ctypes.byref(backdrop),
        ctypes.sizeof(backdrop),
    )
    return hr_corner == 0


# ---------------------------------------------------------------------------
# Vector Shape & Icon Primitives (RAII-style cleanup on every call)
# ---------------------------------------------------------------------------
def _make_rounded_rect_path(x: float, y: float, w: float, h: float, r: float) -> ctypes.c_void_p:
    path = ctypes.c_void_p(0)
    GdipCreatePath(FILL_MODE_ALTERNATE, ctypes.byref(path))
    if w <= 0 or h <= 0:
        return path
    rad = max(0.0, min(float(r), float(w) * 0.5, float(h) * 0.5))
    d = rad * 2.0
    if rad < 0.25:
        GdipAddPathLine(path, x, y, x + w, y)
        GdipAddPathLine(path, x + w, y, x + w, y + h)
        GdipAddPathLine(path, x + w, y + h, x, y + h)
        GdipClosePathFigure(path)
        return path

    GdipAddPathArc(path, x, y, d, d, 180.0, 90.0)
    GdipAddPathArc(path, x + w - d, y, d, d, 270.0, 90.0)
    GdipAddPathArc(path, x + w - d, y + h - d, d, d, 0.0, 90.0)
    GdipAddPathArc(path, x, y + h - d, d, d, 90.0, 90.0)
    GdipClosePathFigure(path)
    return path


def fill_rounded_rect_gradient(
    g: ctypes.c_void_p,
    x: float,
    y: float,
    w: float,
    h: float,
    r: float,
    top_argb: int,
    bottom_argb: int,
) -> None:
    """Fill a rounded rectangle with a smooth vertical 2-stop linear gradient."""
    path = _make_rounded_rect_path(x, y, w, h, r)
    p1 = PointF(float(x), float(y))
    p2 = PointF(float(x), float(y + max(1.0, h)))
    brush = ctypes.c_void_p(0)
    GdipCreateLineBrush(
        ctypes.byref(p1),
        ctypes.byref(p2),
        top_argb,
        bottom_argb,
        WRAP_MODE_TILE_FLIP_XY,
        ctypes.byref(brush),
    )
    try:
        GdipFillPath(g, brush, path)
    finally:
        GdipDeleteBrush(brush)
        GdipDeletePath(path)


def fill_rect_gradient(
    g: ctypes.c_void_p,
    x: float,
    y: float,
    w: float,
    h: float,
    top_argb: int,
    bottom_argb: int,
) -> None:
    """Fill a rectangle with a smooth vertical 2-stop linear gradient."""
    p1 = PointF(float(x), float(y))
    p2 = PointF(float(x), float(y + max(1.0, h)))
    brush = ctypes.c_void_p(0)
    GdipCreateLineBrush(
        ctypes.byref(p1),
        ctypes.byref(p2),
        top_argb,
        bottom_argb,
        WRAP_MODE_TILE_FLIP_XY,
        ctypes.byref(brush),
    )
    try:
        GdipFillRectangle(g, brush, float(x), float(y), float(w), float(h))
    finally:
        GdipDeleteBrush(brush)


def fill_rounded_rect(
    g: ctypes.c_void_p,
    x: float,
    y: float,
    w: float,
    h: float,
    r: float,
    color_argb: int,
) -> None:
    path = _make_rounded_rect_path(x, y, w, h, r)
    brush = ctypes.c_void_p(0)
    GdipCreateSolidFill(color_argb, ctypes.byref(brush))
    try:
        GdipFillPath(g, brush, path)
    finally:
        GdipDeleteBrush(brush)
        GdipDeletePath(path)


def draw_rounded_rect(
    g: ctypes.c_void_p,
    x: float,
    y: float,
    w: float,
    h: float,
    r: float,
    color_argb: int,
    stroke_w: float = 1.0,
) -> None:
    path = _make_rounded_rect_path(x, y, w, h, r)
    pen = ctypes.c_void_p(0)
    GdipCreatePen1(color_argb, float(stroke_w), UNIT_PIXEL, ctypes.byref(pen))
    try:
        GdipDrawPath(g, pen, path)
    finally:
        GdipDeletePen(pen)
        GdipDeletePath(path)


def draw_specular_capsule_border(
    g: ctypes.c_void_p,
    x: float,
    y: float,
    w: float,
    h: float,
    r: float,
    top_argb: int,
    bottom_argb: int,
    stroke_w: float = 1.0,
) -> None:
    """Draw a top-lit 1px specular gradient border around a stadium capsule."""
    path = _make_rounded_rect_path(x, y, w, h, r)
    p1 = PointF(float(x), float(y))
    p2 = PointF(float(x), float(y + h))
    brush = ctypes.c_void_p(0)
    pen = ctypes.c_void_p(0)
    GdipCreateLineBrush(
        ctypes.byref(p1),
        ctypes.byref(p2),
        top_argb,
        bottom_argb,
        WRAP_MODE_TILE_FLIP_XY,
        ctypes.byref(brush),
    )
    GdipCreatePen2(brush, float(stroke_w), UNIT_PIXEL, ctypes.byref(pen))
    try:
        GdipDrawPath(g, pen, path)
    finally:
        GdipDeletePen(pen)
        GdipDeleteBrush(brush)
        GdipDeletePath(path)


def draw_soft_capsule_shadow(
    g: ctypes.c_void_p,
    x: float,
    y: float,
    w: float,
    h: float,
    r: float,
    scale: float,
    is_dark: bool,
) -> None:
    """Draw a clean multi-stop ambient drop shadow for layered capsules."""
    # (spread_logical, y_offset_logical, alpha)
    stops = (
        (5.5, 3.0, 12 if is_dark else 8),
        (3.8, 2.2, 18 if is_dark else 12),
        (2.2, 1.5, 26 if is_dark else 16),
        (1.0, 0.9, 34 if is_dark else 22),
    )
    for spread, dy, alpha in stops:
        sp = spread * scale
        oy = dy * scale
        fill_rounded_rect(
            g,
            x - sp,
            y - sp * 0.55 + oy,
            w + sp * 2.0,
            h + sp * 1.4,
            r + sp,
            argb(0x000000, alpha),
        )


def fill_rect(g: ctypes.c_void_p, x: float, y: float, w: float, h: float, color_argb: int) -> None:
    brush = ctypes.c_void_p(0)
    GdipCreateSolidFill(color_argb, ctypes.byref(brush))
    try:
        GdipFillRectangle(g, brush, float(x), float(y), float(w), float(h))
    finally:
        GdipDeleteBrush(brush)


def fill_circle(g: ctypes.c_void_p, cx: float, cy: float, radius: float, color_argb: int) -> None:
    brush = ctypes.c_void_p(0)
    GdipCreateSolidFill(color_argb, ctypes.byref(brush))
    try:
        d = float(radius) * 2.0
        GdipFillEllipse(g, brush, float(cx - radius), float(cy - radius), d, d)
    finally:
        GdipDeleteBrush(brush)


def draw_circle(
    g: ctypes.c_void_p,
    cx: float,
    cy: float,
    radius: float,
    color_argb: int,
    stroke_w: float = 1.5,
) -> None:
    pen = ctypes.c_void_p(0)
    GdipCreatePen1(color_argb, float(stroke_w), UNIT_PIXEL, ctypes.byref(pen))
    try:
        d = float(radius) * 2.0
        GdipDrawEllipse(g, pen, float(cx - radius), float(cy - radius), d, d)
    finally:
        GdipDeletePen(pen)


def draw_line(
    g: ctypes.c_void_p,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    color_argb: int,
    stroke_w: float = 1.0,
    round_caps: bool = False,
) -> None:
    pen = ctypes.c_void_p(0)
    GdipCreatePen1(color_argb, float(stroke_w), UNIT_PIXEL, ctypes.byref(pen))
    if round_caps:
        GdipSetPenLineCap197819(pen, LINE_CAP_ROUND, LINE_CAP_ROUND, DASH_CAP_FLAT)
    try:
        GdipDrawLine(g, pen, float(x1), float(y1), float(x2), float(y2))
    finally:
        GdipDeletePen(pen)


def draw_progress_ring(
    g: ctypes.c_void_p,
    cx: float,
    cy: float,
    diameter: float,
    stroke_w: float,
    progress: float,
    track_argb: int,
    accent_argb: int,
) -> None:
    """Draw an anti-aliased circular progress ring with rounded arc caps."""
    r = diameter * 0.5
    left = cx - r
    top = cy - r

    track_pen = ctypes.c_void_p(0)
    GdipCreatePen1(track_argb, float(stroke_w), UNIT_PIXEL, ctypes.byref(track_pen))
    try:
        GdipDrawEllipse(g, track_pen, left, top, diameter, diameter)
    finally:
        GdipDeletePen(track_pen)

    clamped = max(0.0, min(1.0, float(progress)))
    if clamped <= 0.001:
        return

    sweep = 360.0 * clamped
    arc_pen = ctypes.c_void_p(0)
    GdipCreatePen1(accent_argb, float(stroke_w), UNIT_PIXEL, ctypes.byref(arc_pen))
    GdipSetPenLineCap197819(arc_pen, LINE_CAP_ROUND, LINE_CAP_ROUND, DASH_CAP_FLAT)
    try:
        if clamped >= 0.999:
            GdipDrawEllipse(g, arc_pen, left, top, diameter, diameter)
        else:
            GdipDrawArc(g, arc_pen, left, top, diameter, diameter, -90.0, sweep)
    finally:
        GdipDeletePen(arc_pen)


def draw_checkmark_progress(
    g: ctypes.c_void_p,
    cx: float,
    cy: float,
    size: float,
    color_argb: int,
    progress: float,
    stroke_w: float = 1.8,
) -> None:
    """Draw a progressive anti-aliased vector checkmark (0.0 -> 1.0)."""
    p = max(0.0, min(1.0, float(progress)))
    if p <= 0.01:
        return
    if p >= 0.99:
        draw_checkmark(g, cx, cy, size, color_argb, stroke_w)
        return

    x0 = cx - size * 0.34
    y0 = cy + size * 0.02
    x1 = cx - size * 0.08
    y1 = cy + size * 0.28
    x2 = cx + size * 0.38
    y2 = cy - size * 0.26

    # First leg is ~38% of total stroke length, second leg is ~62%
    split = 0.38
    path = ctypes.c_void_p(0)
    GdipCreatePath(FILL_MODE_ALTERNATE, ctypes.byref(path))
    if p <= split:
        t1 = p / split
        GdipAddPathLine(path, x0, y0, x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1)
    else:
        t2 = (p - split) / (1.0 - split)
        GdipAddPathLine(path, x0, y0, x1, y1)
        GdipAddPathLine(path, x1, y1, x1 + (x2 - x1) * t2, y1 + (y2 - y1) * t2)

    pen = ctypes.c_void_p(0)
    GdipCreatePen1(color_argb, float(stroke_w), UNIT_PIXEL, ctypes.byref(pen))
    GdipSetPenLineCap197819(pen, LINE_CAP_ROUND, LINE_CAP_ROUND, DASH_CAP_FLAT)
    GdipSetPenLineJoin(pen, LINE_JOIN_ROUND)
    try:
        GdipDrawPath(g, pen, path)
    finally:
        GdipDeletePen(pen)
        GdipDeletePath(path)


def draw_checkmark(
    g: ctypes.c_void_p,
    cx: float,
    cy: float,
    size: float,
    color_argb: int,
    stroke_w: float = 1.8,
) -> None:
    """Draw a crisp anti-aliased vector checkmark centered at (cx, cy)."""
    path = ctypes.c_void_p(0)
    GdipCreatePath(FILL_MODE_ALTERNATE, ctypes.byref(path))
    x0 = cx - size * 0.34
    y0 = cy + size * 0.02
    x1 = cx - size * 0.08
    y1 = cy + size * 0.28
    x2 = cx + size * 0.38
    y2 = cy - size * 0.26
    GdipAddPathLine(path, x0, y0, x1, y1)
    GdipAddPathLine(path, x1, y1, x2, y2)

    pen = ctypes.c_void_p(0)
    GdipCreatePen1(color_argb, float(stroke_w), UNIT_PIXEL, ctypes.byref(pen))
    GdipSetPenLineCap197819(pen, LINE_CAP_ROUND, LINE_CAP_ROUND, DASH_CAP_FLAT)
    GdipSetPenLineJoin(pen, LINE_JOIN_ROUND)
    try:
        GdipDrawPath(g, pen, path)
    finally:
        GdipDeletePen(pen)
        GdipDeletePath(path)


def draw_plus_icon(
    g: ctypes.c_void_p,
    cx: float,
    cy: float,
    radius: float,
    color_argb: int,
    stroke_w: float = 1.5,
) -> None:
    draw_line(g, cx - radius, cy, cx + radius, cy, color_argb, stroke_w, round_caps=True)
    draw_line(g, cx, cy - radius, cx, cy + radius, color_argb, stroke_w, round_caps=True)


def draw_close_icon(
    g: ctypes.c_void_p,
    cx: float,
    cy: float,
    radius: float,
    color_argb: int,
    stroke_w: float = 1.5,
) -> None:
    draw_line(
        g, cx - radius, cy - radius, cx + radius, cy + radius, color_argb, stroke_w, round_caps=True
    )
    draw_line(
        g, cx + radius, cy - radius, cx - radius, cy + radius, color_argb, stroke_w, round_caps=True
    )


def draw_minus_icon(
    g: ctypes.c_void_p,
    cx: float,
    cy: float,
    half_w: float,
    color_argb: int,
    stroke_w: float = 1.6,
) -> None:
    draw_line(g, cx - half_w, cy, cx + half_w, cy, color_argb, stroke_w, round_caps=True)


def draw_pin_icon(
    g: ctypes.c_void_p,
    cx: float,
    cy: float,
    size: float,
    color_argb: int,
    active: bool = False,
) -> None:
    """Minimalist geometric pushpin vector icon."""
    s = size * 0.5
    sw = max(1.2, size * 0.12)
    # Pin head (small horizontal bar + body)
    draw_line(
        g,
        cx - s * 0.55,
        cy - s * 0.65,
        cx + s * 0.55,
        cy - s * 0.65,
        color_argb,
        sw,
        round_caps=True,
    )
    draw_line(
        g,
        cx - s * 0.35,
        cy - s * 0.65,
        cx - s * 0.55,
        cy + s * 0.08,
        color_argb,
        sw,
        round_caps=True,
    )
    draw_line(
        g,
        cx + s * 0.35,
        cy - s * 0.65,
        cx + s * 0.55,
        cy + s * 0.08,
        color_argb,
        sw,
        round_caps=True,
    )
    draw_line(
        g,
        cx - s * 0.72,
        cy + s * 0.12,
        cx + s * 0.72,
        cy + s * 0.12,
        color_argb,
        sw,
        round_caps=True,
    )
    # Needle
    draw_line(g, cx, cy + s * 0.12, cx, cy + s * 0.82, color_argb, sw, round_caps=True)
    if active:
        fill_circle(g, cx, cy - s * 0.25, s * 0.28, color_argb)


def draw_pill_mode_icon(
    g: ctypes.c_void_p,
    cx: float,
    cy: float,
    size: float,
    color_argb: int,
    is_focus: bool,
) -> None:
    """Minimalist capsule mode toggle icon (elongated pill with dot)."""
    w = size * (1.18 if is_focus else 0.92)
    h = size * 0.58
    sw = max(1.2, size * 0.12)
    draw_rounded_rect(g, cx - w * 0.5, cy - h * 0.5, w, h, h * 0.5, color_argb, sw)
    if is_focus:
        fill_circle(g, cx - w * 0.24, cy, h * 0.19, color_argb)
        draw_line(g, cx - w * 0.02, cy, cx + w * 0.28, cy, color_argb, sw, round_caps=True)
    else:
        fill_circle(g, cx, cy, h * 0.20, color_argb)


def draw_theme_icon(
    g: ctypes.c_void_p,
    cx: float,
    cy: float,
    size: float,
    accent_argb: int,
    ring_argb: int,
) -> None:
    """Minimalist dual-tone theme switcher dot."""
    r = size * 0.42
    draw_circle(g, cx, cy, r, ring_argb, max(1.2, size * 0.11))
    fill_circle(g, cx, cy, r * 0.58, accent_argb)


# ---------------------------------------------------------------------------
# Text Drawing & Measurement
# ---------------------------------------------------------------------------
def draw_text(
    g: ctypes.c_void_p,
    text: str,
    font: ctypes.c_void_p,
    x: float,
    y: float,
    w: float,
    h: float,
    color_argb: int,
    *,
    h_align: int = ALIGN_NEAR,
    v_align: int = ALIGN_CENTER,
    ellipsis: bool = True,
) -> None:
    if not text or w <= 1.0 or h <= 1.0:
        return
    fmt = ctypes.c_void_p(0)
    GdipCreateStringFormat(STRING_FORMAT_FLAGS_NO_WRAP, 0, ctypes.byref(fmt))
    GdipSetStringFormatAlign(fmt, h_align)
    GdipSetStringFormatLineAlign(fmt, v_align)
    GdipSetStringFormatTrimming(
        fmt,
        TRIMMING_ELLIPSIS_CHAR if ellipsis else TRIMMING_NONE,
    )
    brush = ctypes.c_void_p(0)
    GdipCreateSolidFill(color_argb, ctypes.byref(brush))
    rect = RectF(float(x), float(y), float(w), float(h))
    try:
        GdipDrawString(g, text, -1, font, ctypes.byref(rect), fmt, brush)
    finally:
        GdipDeleteBrush(brush)
        GdipDeleteStringFormat(fmt)


def measure_text_width(
    g: ctypes.c_void_p,
    text: str,
    font: ctypes.c_void_p,
    max_width: float = 1200.0,
    max_height: float = 64.0,
) -> float:
    if not text:
        return 0.0
    fmt = ctypes.c_void_p(0)
    GdipCreateStringFormat(STRING_FORMAT_FLAGS_NO_WRAP, 0, ctypes.byref(fmt))
    GdipSetStringFormatTrimming(fmt, TRIMMING_NONE)
    layout = RectF(0.0, 0.0, float(max_width), float(max_height))
    bounds = RectF(0.0, 0.0, 0.0, 0.0)
    fitted = ctypes.c_int(0)
    lines = ctypes.c_int(0)
    try:
        GdipMeasureString(
            g,
            text,
            -1,
            font,
            ctypes.byref(layout),
            fmt,
            ctypes.byref(bounds),
            ctypes.byref(fitted),
            ctypes.byref(lines),
        )
        return float(bounds.Width)
    finally:
        GdipDeleteStringFormat(fmt)


# ---------------------------------------------------------------------------
# Procedural High-DPI Tray Icon (Zero .ico asset)
# ---------------------------------------------------------------------------
def create_procedural_tray_icon(theme: Theme, size: int = 32) -> int:
    """Render an anti-aliased capsule/checkmark HICON in memory via GDI+."""
    sz = max(16, int(size))
    bmp = ctypes.c_void_p(0)
    status = GdipCreateBitmapFromScan0(sz, sz, 0, PIXEL_FORMAT_32BPP_ARGB, None, ctypes.byref(bmp))
    if status != 0 or not bmp.value:
        return 0

    g = ctypes.c_void_p(0)
    GdipGetImageGraphicsContext(bmp, ctypes.byref(g))
    try:
        configure_graphics(g, clear_type=False)
        GdipGraphicsClear(g, 0x00000000)

        pad = sz * 0.08
        w = sz - pad * 2.0
        h = sz - pad * 2.0
        r = sz * 0.28

        # Capsule tile backdrop
        fill_rounded_rect(g, pad, pad, w, h, r, argb(theme.bg, 255))
        draw_rounded_rect(
            g,
            pad + 0.5,
            pad + 0.5,
            w - 1.0,
            h - 1.0,
            r,
            argb(theme.accent, 215),
            max(1.2, sz * 0.06),
        )
        # Progress arc accent + checkmark
        cx = sz * 0.5
        cy = sz * 0.5
        draw_progress_ring(
            g,
            cx,
            cy,
            sz * 0.56,
            max(1.8, sz * 0.085),
            0.78,
            argb(theme.ring_track_rgb, 60),
            argb(theme.accent, 255),
        )
        draw_checkmark(g, cx, cy, sz * 0.34, argb(theme.text, 255), max(1.6, sz * 0.08))

        hicon = wintypes.HICON(0)
        if GdipCreateHICONFromBitmap(bmp, ctypes.byref(hicon)) == 0 and hicon.value:
            return int(hicon.value)
        return 0
    finally:
        if g.value:
            GdipDeleteGraphics(g)
        GdipDisposeImage(bmp)
