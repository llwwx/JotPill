"""Procedural multi-DPI Windows `.ico` vector generator (lazily loaded only)."""

from __future__ import annotations

import ctypes
import os
import struct
import sys
import zlib

from .config import get_icon_path
from .themes import argb

ICON_SIZES: tuple[int, ...] = (16, 24, 32, 48, 64, 256)


def _encode_png_rgba(width: int, height: int, bgra_bytes: bytes) -> bytes:
    """Deterministic pure-Python RGBA PNG encoder from GDI+ 32bppARGB (BGRA) buffer."""
    raw = bytearray()
    mv = memoryview(bgra_bytes)
    row_stride = width * 4
    for y in range(height):
        raw.append(0)  # Filter type 0 (None)
        row = mv[y * row_stride : (y + 1) * row_stride]
        for i in range(0, row_stride, 4):
            # GDI+ 32bppARGB memory byte order on little-endian x86/x64 is B, G, R, A
            raw.append(row[i + 2])
            raw.append(row[i + 1])
            raw.append(row[i])
            raw.append(row[i + 3])

    def _chunk(tag: bytes, payload: bytes) -> bytes:
        crc = zlib.crc32(tag + payload) & 0xFFFFFFFF
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(raw), level=9)
    return (
        b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", idat) + _chunk(b"IEND", b"")
    )


def _render_icon_frame_png(size: int) -> bytes:
    """Render a flagship squircle icon frame at `size x size` px via GDI+."""
    if sys.platform != "win32":
        raise RuntimeError("GDI+ icon generation requires Windows")

    from .gdiplus_api import (
        INTERPOLATION_MODE_HIGH_QUALITY_BICUBIC,
        PIXEL_FORMAT_32BPP_ARGB,
        PIXEL_OFFSET_MODE_HIGH_QUALITY,
        SMOOTHING_MODE_ANTIALIAS,
        GdipCreateBitmapFromScan0,
        GdipDeleteGraphics,
        GdipDisposeImage,
        GdipGetImageGraphicsContext,
        GdipGraphicsClear,
        GdipSetInterpolationMode,
        GdipSetPixelOffsetMode,
        GdipSetSmoothingMode,
        draw_checkmark,
        draw_progress_ring,
        draw_specular_capsule_border,
        fill_circle,
        fill_rounded_rect_gradient,
    )

    sz = int(size)
    stride = sz * 4
    buf = (ctypes.c_ubyte * (stride * sz))()
    gp_bmp = ctypes.c_void_p(0)
    g = ctypes.c_void_p(0)

    status = GdipCreateBitmapFromScan0(
        sz,
        sz,
        stride,
        PIXEL_FORMAT_32BPP_ARGB,
        ctypes.cast(buf, ctypes.c_void_p),
        ctypes.byref(gp_bmp),
    )
    if status != 0 or not gp_bmp.value:
        raise RuntimeError(f"GdipCreateBitmapFromScan0 failed: status={status}")

    try:
        GdipGetImageGraphicsContext(gp_bmp, ctypes.byref(g))
        GdipSetSmoothingMode(g, SMOOTHING_MODE_ANTIALIAS)
        GdipSetPixelOffsetMode(g, PIXEL_OFFSET_MODE_HIGH_QUALITY)
        GdipSetInterpolationMode(g, INTERPOLATION_MODE_HIGH_QUALITY_BICUBIC)
        GdipGraphicsClear(g, 0x00000000)

        # 1. Obsidian-to-Zinc squircle tile (#1C1C22 -> #101014)
        pad = max(0.5, sz * 0.045)
        w = sz - pad * 2.0
        h = sz - pad * 2.0
        radius = sz * 0.245
        fill_rounded_rect_gradient(
            g,
            pad,
            pad,
            w,
            h,
            radius,
            argb(0x1C1C22, 255),
            argb(0x101014, 255),
        )

        # 2. Subtle top-lit specular glass rim (rgba(255,255,255,0.22) -> 0.04)
        rim_w = max(1.0, sz * 0.011) if sz >= 48 else 1.0
        inset = pad + rim_w * 0.5
        draw_specular_capsule_border(
            g,
            inset,
            inset,
            sz - inset * 2.0,
            sz - inset * 2.0,
            max(1.0, radius - rim_w * 0.5),
            argb(0xFFFFFF, 58),
            argb(0xFFFFFF, 10),
            rim_w,
        )

        # 3. Soft emerald center glow + 270 deg rounded progress arc (#10B981)
        cx = sz * 0.5
        cy = sz * 0.5
        fill_circle(g, cx, cy, sz * 0.36, argb(0x10B981, 22))
        ring_stroke = max(1.9, sz * 0.088)
        draw_progress_ring(
            g,
            cx,
            cy,
            sz * 0.58,
            ring_stroke,
            0.75,
            argb(0xFFFFFF, 32),
            argb(0x10B981, 255),
        )

        # 4. Crisp anti-aliased white vector checkmark
        check_stroke = max(1.6, sz * 0.076)
        draw_checkmark(g, cx, cy + sz * 0.01, sz * 0.35, argb(0xF4F4F5, 255), check_stroke)
    finally:
        if g.value:
            GdipDeleteGraphics(g)
        GdipDisposeImage(gp_bmp)

    return _encode_png_rgba(sz, sz, bytes(buf))


def pack_ico_from_png_frames(frames: list[tuple[int, bytes]]) -> bytes:
    """Pack `(size, png_bytes)` frames into a standard multi-DPI Windows `.ico` binary."""
    count = len(frames)
    if count <= 0:
        raise ValueError("At least one icon frame is required")

    header = struct.pack("<HHH", 0, 1, count)
    entries = bytearray()
    offset = 6 + count * 16
    payload = bytearray()

    for size, png_data in frames:
        dim = 0 if size >= 256 else int(size)
        entries.extend(
            struct.pack(
                "<BBBBHHII",
                dim,
                dim,
                0,
                0,
                1,
                32,
                len(png_data),
                offset,
            )
        )
        payload.extend(png_data)
        offset += len(png_data)

    return header + bytes(entries) + bytes(payload)


def build_ico_bytes(sizes: tuple[int, ...] = ICON_SIZES) -> bytes:
    """Generate complete multi-DPI Windows `.ico` bytes using GDI+."""
    from .gdiplus_api import GdiplusSession

    session = GdiplusSession()
    try:
        frames = [(sz, _render_icon_frame_png(sz)) for sz in sizes]
    finally:
        session.shutdown()
    return pack_ico_from_png_frames(frames)


def generate_icon_file(dest_path: str, sizes: tuple[int, ...] = ICON_SIZES) -> str:
    """Atomically generate and write a multi-DPI `.ico` file."""
    data = build_ico_bytes(sizes=sizes)
    parent = os.path.dirname(os.path.abspath(dest_path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    tmp = f"{dest_path}.{os.getpid()}.tmp"
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, dest_path)
    return dest_path


def ensure_app_icon(data_dir: str | None = None, force: bool = False) -> str:
    """Ensure `%APPDATA%\\jotpill\\jotpill.ico` exists and return its path."""
    path = get_icon_path(data_dir)
    if force or not os.path.isfile(path):
        generate_icon_file(path)
    return path
