"""Windows-only live GUI smoke test: -OO daemon, 30-cycle zero-handle-leak gate, UX & RAM."""

from __future__ import annotations

import ctypes
import os
import subprocess
import sys
import time
from ctypes import wintypes

import pytest

from jotpill.config import Config, load_config, save_config
from jotpill.ipc import (
    WM_JOTPILL_CYCLE_THEME,
    WM_JOTPILL_RELOAD,
    WM_JOTPILL_SET_OPACITY,
    WM_JOTPILL_TOGGLE,
    WM_JOTPILL_TOGGLE_MODE,
    WM_JOTPILL_TOGGLE_TUCK,
    find_card_window,
    find_existing_window,
    get_gui_resources,
    get_process_memory_bytes,
    get_running_pid,
)
from jotpill.store import add_task

WM_CLOSE = 0x0010
WM_MOUSEMOVE = 0x0200
WM_LBUTTONDBLCLK = 0x0203
WM_KEYDOWN = 0x0100
VK_DOWN = 0x28
VK_ESCAPE = 0x1B


def _post_to_hwnd(hwnd: int, msg: int, wparam: int = 0, lparam: int = 0) -> None:
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    post = user32.PostMessageW
    post.argtypes = [wintypes.HWND, wintypes.UINT, ctypes.c_size_t, ctypes.c_ssize_t]
    post.restype = wintypes.BOOL
    assert post(hwnd, msg, wparam, lparam)


def _pack_lparam(x: int, y: int) -> int:
    return ((y & 0xFFFF) << 16) | (x & 0xFFFF)


@pytest.mark.skipif(sys.platform != "win32", reason="Windows-only live Win32 GUI smoke test")
def test_win32_v02_daemon_30cycle_handle_leak_and_memory(tmp_path) -> None:
    cfg_path = str(tmp_path / "config.ini")
    todo_path = str(tmp_path / "todo.md")
    save_config(
        Config(theme="obsidian", pill_mode="compact", pinned=True, hotkey="none", opacity=100),
        cfg_path,
    )
    add_task("提交成绩表 @12-20 #UCAS !1", todo_path)
    add_task("验证 GDI+ 渲染与 30 轮零句柄泄漏 @今天 #UI !2", todo_path)
    add_task("撰写 v0.2 双语发布说明 #docs", todo_path)

    env = os.environ.copy()
    env["JOTPILL_HOME"] = str(tmp_path)

    # Spawn the dedicated `-OO` resident daemon!
    proc = subprocess.Popen(
        [sys.executable, "-OO", "-m", "jotpill._daemon"],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    try:
        hwnd = 0
        win_pid = 0
        deadline = time.monotonic() + 8.0
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                out, err = proc.communicate(timeout=2)
                pytest.fail(
                    f"Daemon exited prematurely ({proc.returncode}): stdout={out!r} stderr={err!r}"
                )
            found = find_existing_window()
            if found:
                pid = get_running_pid()
                if pid:
                    hwnd = found
                    win_pid = pid
                    break
            time.sleep(0.05)

        assert hwnd != 0 and win_pid != 0, "Timed out waiting for JotPillPillWnd"
        time.sleep(0.25)

        # 1. Initial collapsed footprint & baseline GDI/USER handles (CardWindow is lazy!)
        init_mem = get_process_memory_bytes(win_pid)
        init_gui = get_gui_resources(win_pid)
        assert init_mem is not None and init_gui is not None
        assert find_card_window() == 0, "CardWindow should be created lazily on first expand"
        init_ws_mb = init_mem[0] / (1024 * 1024)
        init_priv_mb = init_mem[1] / (1024 * 1024)

        # 2. Exercise Opacity IPC (80%), Focus-Peek toggle, and Edge-Tuck toggle
        _post_to_hwnd(hwnd, WM_JOTPILL_SET_OPACITY, 80, 0)
        _post_to_hwnd(hwnd, WM_JOTPILL_TOGGLE_MODE)
        _post_to_hwnd(hwnd, WM_JOTPILL_TOGGLE_TUCK)
        time.sleep(0.20)
        cfg_mid = load_config(cfg_path)
        assert cfg_mid.opacity == 80
        assert cfg_mid.pill_mode == "focus"
        assert cfg_mid.edge_tuck is True

        # Turn edge_tuck back off cleanly
        _post_to_hwnd(hwnd, WM_JOTPILL_TOGGLE_TUCK)
        time.sleep(0.10)
        assert load_config(cfg_path).edge_tuck is False

        # 3. Expand Card (triggers lazy CardWindow creation) & test keyboard/hover/dblclick
        _post_to_hwnd(hwnd, WM_JOTPILL_TOGGLE)
        time.sleep(0.30)
        card_hwnd = find_card_window()
        assert card_hwnd != 0, "Expected JotPillCardWnd after first expand"
        _post_to_hwnd(card_hwnd, WM_KEYDOWN, VK_DOWN, 0)
        _post_to_hwnd(card_hwnd, WM_MOUSEMOVE, 0, _pack_lparam(120, 145))
        _post_to_hwnd(card_hwnd, WM_MOUSEMOVE, 0, _pack_lparam(125, 145))
        _post_to_hwnd(card_hwnd, WM_LBUTTONDBLCLK, 0, _pack_lparam(120, 145))
        time.sleep(0.08)
        # Esc exits edit mode first without collapsing card
        _post_to_hwnd(card_hwnd, WM_KEYDOWN, VK_ESCAPE, 0)
        time.sleep(0.08)

        exp_mem = get_process_memory_bytes(win_pid)
        assert exp_mem is not None
        exp_ws_mb = exp_mem[0] / (1024 * 1024)
        exp_priv_mb = exp_mem[1] / (1024 * 1024)

        # Collapse once to establish warm steady-state baseline GDI/USER handle count
        _post_to_hwnd(hwnd, WM_JOTPILL_TOGGLE)
        time.sleep(0.35)
        base_gui = get_gui_resources(win_pid)
        assert base_gui is not None

        # 4. 30-Cycle Rapid Stress Test: Expand -> Cycle Theme -> Hover -> Collapse
        for i in range(30):
            _post_to_hwnd(hwnd, WM_JOTPILL_TOGGLE)
            _post_to_hwnd(hwnd, WM_JOTPILL_CYCLE_THEME)
            _post_to_hwnd(card_hwnd, WM_MOUSEMOVE, 0, _pack_lparam(100 + (i % 5) * 4, 150))
            if i == 15:
                add_task("CLI 实时同步测试 @明天 #IPC !1", todo_path)
                _post_to_hwnd(hwnd, WM_JOTPILL_RELOAD)
            _post_to_hwnd(hwnd, WM_JOTPILL_TOGGLE)
            time.sleep(0.03)

        # Wait for 250ms two-stage post-collapse settle trim (`gc.collect` + `_heapmin` + `EmptyWorkingSet`)
        time.sleep(0.45)

        end_mem = get_process_memory_bytes(win_pid)
        end_gui = get_gui_resources(win_pid)
        assert end_mem is not None and end_gui is not None
        col_ws_mb = end_mem[0] / (1024 * 1024)
        col_priv_mb = end_mem[1] / (1024 * 1024)
        delta_gdi = end_gui[0] - base_gui[0]
        delta_user = end_gui[1] - base_gui[1]

        print(
            f"\n[JotPill v0.2 `-OO` Daemon — PID {win_pid}]"
            f"\n  Initial Collapsed : WS = {init_ws_mb:.2f} MB | Private = {init_priv_mb:.2f} MB | GDI={init_gui[0]} USER={init_gui[1]}"
            f"\n  Expanded Card     : WS = {exp_ws_mb:.2f} MB | Private = {exp_priv_mb:.2f} MB"
            f"\n  Post-30x Collapse : WS = {col_ws_mb:.2f} MB | Private = {col_priv_mb:.2f} MB | GDI={end_gui[0]} (Δ{delta_gdi:+d}) USER={end_gui[1]} (Δ{delta_user:+d})"
        )

        # Strict Zero-Handle-Leak & Low-RAM Gates
        assert abs(delta_gdi) <= 2, f"GDI handle leak detected across 30 cycles: Δ={delta_gdi}"
        assert abs(delta_user) <= 2, f"USER handle leak detected across 30 cycles: Δ={delta_user}"
        assert col_ws_mb < 10.0, f"Post-collapse working set unexpectedly high: {col_ws_mb:.2f} MB"

        # 5. Clean shutdown via WM_CLOSE
        _post_to_hwnd(hwnd, WM_CLOSE)
        out, err = proc.communicate(timeout=5.0)
        assert proc.returncode == 0, (
            f"Non-zero exit {proc.returncode}: stdout={out!r} stderr={err!r}"
        )
        assert err.strip() == "", f"Unexpected stderr output: {err!r}"
    finally:
        if proc.poll() is None:
            leftover = find_existing_window()
            if leftover:
                _post_to_hwnd(leftover, WM_CLOSE)
            try:
                proc.wait(timeout=3.0)
            except subprocess.TimeoutExpired:
                proc.terminate()
                try:
                    proc.wait(timeout=2.0)
                except subprocess.TimeoutExpired:
                    proc.kill()


@pytest.mark.skipif(sys.platform != "win32", reason="Windows-only GDI+ render snapshot test")
def test_win32_v02_visual_snapshots_in_tmp(tmp_path) -> None:
    """Render v0.2 Pill, Tucked Tab & Card surfaces into tmp_path PNGs (zero repo scratch files)."""
    from jotpill.gdiplus_api import (
        PIXEL_FORMAT_32BPP_PARGB,
        GdipCreateBitmapFromScan0,
        GdipDeleteGraphics,
        GdipDisposeImage,
        GdipGetImageGraphicsContext,
        GdipGraphicsClear,
        configure_graphics,
    )
    from jotpill.icon_gen import _encode_png_rgba
    from jotpill.store import Task
    from jotpill.themes import get_theme
    from jotpill.win32_ui import (
        BI_RGB,
        BITMAPINFO,
        BITMAPINFOHEADER,
        DIB_RGB_COLORS,
        CreateCompatibleDC,
        CreateDIBSection,
        DeleteDC,
        DeleteObject,
        GetDC,
        JotPillApp,
        ReleaseDC,
        SelectObject,
    )

    def _render_png(w: int, h: int, fn, bg: int) -> bytes:
        sdc = GetDC(0)
        mdc = CreateCompatibleDC(sdc)
        bmi = BITMAPINFO()
        bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        bmi.bmiHeader.biWidth = w
        bmi.bmiHeader.biHeight = -h
        bmi.bmiHeader.biPlanes = 1
        bmi.bmiHeader.biBitCount = 32
        bmi.bmiHeader.biCompression = BI_RGB
        ptr = ctypes.c_void_p(0)
        hbmp = CreateDIBSection(mdc, ctypes.byref(bmi), DIB_RGB_COLORS, ctypes.byref(ptr), None, 0)
        old = SelectObject(mdc, hbmp)
        gbmp = ctypes.c_void_p(0)
        g = ctypes.c_void_p(0)
        try:
            GdipCreateBitmapFromScan0(
                w, h, w * 4, PIXEL_FORMAT_32BPP_PARGB, ptr, ctypes.byref(gbmp)
            )
            GdipGetImageGraphicsContext(gbmp, ctypes.byref(g))
            configure_graphics(g, clear_type=False)
            GdipGraphicsClear(g, bg)
            fn(g, float(w), float(h))
            GdipDeleteGraphics(g)
            g = ctypes.c_void_p(0)
            GdipDisposeImage(gbmp)
            gbmp = ctypes.c_void_p(0)
            return _encode_png_rgba(w, h, ctypes.string_at(ptr.value, w * h * 4))
        finally:
            if g.value:
                GdipDeleteGraphics(g)
            if gbmp.value:
                GdipDisposeImage(gbmp)
            SelectObject(mdc, old)
            DeleteObject(hbmp)
            DeleteDC(mdc)
            ReleaseDC(0, sdc)

    app = JotPillApp()
    try:
        app._dpi = 144
        app._scale = 1.5
        app._tasks = [
            Task("提交成绩表 @12-20 #UCAS !1"),
            Task("优化 GDI+ 渐变胶囊 @今天 #UI !2"),
            Task("发布 v0.2 独立安装包 #docs"),
            Task("验证 30 轮零句柄泄漏 #性能", done=True),
        ]
        app._undo.push(app._tasks)
        app._show_undo_btn = True
        app._sync_visible_items()
        app._update_card_hit_rects()
        app._ram_label = "0.9 MB RAM"
        app._edit_focused = True
        app._editing_orig_idx = 0
        app._selected_row = 1
        app._hover_state = ("btn_mode", -1, "")

        cw, ch = app._card_pixel_size()
        card_png = _render_png(cw, ch, app._paint_card_contents, 0xFF131316)
        (tmp_path / "v02_card_obsidian.png").write_bytes(card_png)
        assert card_png.startswith(b"\x89PNG\r\n\x1a\n") and len(card_png) > 2000

        app._theme = get_theme("frost")
        app._cfg.theme = "frost"
        frost_png = _render_png(cw, ch, app._paint_card_contents, 0xFFFAFAFC)
        (tmp_path / "v02_card_frost.png").write_bytes(frost_png)
        assert frost_png.startswith(b"\x89PNG\r\n\x1a\n") and len(frost_png) > 2000

        app._theme = get_theme("obsidian")
        app._cfg.theme = "obsidian"
        app._cfg.pill_mode = "focus"
        pw, ph = app._pill_pixel_size()
        focus_png = _render_png(pw, ph, app._paint_pill_vector, 0xFF1E222D)
        (tmp_path / "v02_pill_focus.png").write_bytes(focus_png)
        assert focus_png.startswith(b"\x89PNG\r\n\x1a\n") and len(focus_png) > 800
    finally:
        app._release_card_resources()
        app._gdip.shutdown()
