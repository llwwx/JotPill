"""Tests for config persistence, bounds clamping, magnetic snapping, hotkeys, and themes."""

from __future__ import annotations

from jotpill.config import (
    MOD_ALT,
    MOD_CONTROL,
    MOD_SHIFT,
    Config,
    clamp_opacity,
    clamp_rect_pos,
    format_hotkey_label,
    load_config,
    parse_hotkey,
    save_config,
    snap_to_edges,
)
from jotpill.themes import (
    THEME_ORDER,
    THEMES,
    adjust_rgb,
    argb,
    colorref,
    get_theme,
    hex_rgb,
    next_theme,
)


def test_all_four_themes_integrity() -> None:
    assert THEME_ORDER == ("obsidian", "frost", "nord", "rosepine")
    assert set(THEMES.keys()) == set(THEME_ORDER)
    assert THEMES["obsidian"].is_dark is True
    assert THEMES["frost"].is_dark is False
    assert THEMES["nord"].is_dark is True
    assert THEMES["rosepine"].is_dark is True

    # Verify next_theme cycles cleanly
    cur = "obsidian"
    seen = [cur]
    for _ in range(4):
        cur = next_theme(cur)
        seen.append(cur)
    assert seen == ["obsidian", "frost", "nord", "rosepine", "obsidian"]

    # Fallback on unknown theme
    assert get_theme("nonexistent").name == "obsidian"
    assert get_theme("NORD").name == "nord"


def test_color_helpers() -> None:
    assert argb(0x10B981, 238) == 0xEE10B981
    assert argb(0xFFFFFF, 0) == 0x00FFFFFF
    # RGB 0x123456 -> COLORREF 0x00563412
    assert colorref(0x123456) == 0x00563412
    assert hex_rgb(0x10B981) == "#10B981"
    assert adjust_rgb(0x141418, 0.06) > 0x141418
    assert adjust_rgb(0x404040, -0.10) < 0x404040
    assert clamp_opacity(10) == 55
    assert clamp_opacity(150) == 100
    assert clamp_opacity(85) == 85


def test_config_roundtrip(tmp_path) -> None:
    cfg_path = str(tmp_path / "config.ini")
    cfg = Config(
        x=1280,
        y=42,
        pinned=True,
        theme="rosepine",
        pill_mode="focus",
        hotkey="ctrl+alt+j",
        opacity=82,
        edge_tuck=True,
    )
    save_config(cfg, cfg_path)

    loaded = load_config(cfg_path)
    assert loaded.x == 1280
    assert loaded.y == 42
    assert loaded.pinned is True
    assert loaded.theme == "rosepine"
    assert loaded.pill_mode == "focus"
    assert loaded.hotkey == "ctrl+alt+j"
    assert loaded.opacity == 82
    assert loaded.edge_tuck is True


def test_config_handles_invalid_values(tmp_path) -> None:
    cfg_path = tmp_path / "config.ini"
    cfg_path.write_text(
        "# comment\nx=notanint\ny=\npinned=yes\ntheme=unknown\npill_mode=invalid\nhotkey=none\n",
        encoding="utf-8",
    )
    loaded = load_config(str(cfg_path))
    assert loaded.x is None
    assert loaded.y is None
    assert loaded.pinned is True
    assert loaded.theme == "obsidian"
    assert loaded.pill_mode == "compact"
    assert loaded.hotkey == "none"


def test_clamp_and_magnetic_snap() -> None:
    # Work area 0,0 -> 1920,1040, pill 112x52
    assert clamp_rect_pos(-50, 2000, 112, 52, 0, 0, 1920, 1040, margin=6) == (6, 982)
    assert clamp_rect_pos(1900, -10, 112, 52, 0, 0, 1920, 1040, margin=6) == (1802, 6)

    # Within 16px of right & top edges -> magnetically snaps with 6px margin
    sx, sy = snap_to_edges(1800, 10, 112, 52, 0, 0, 1920, 1040, threshold=16, margin=6)
    assert (sx, sy) == (1802, 6)

    # Far from edges -> unchanged
    sx2, sy2 = snap_to_edges(500, 400, 112, 52, 0, 0, 1920, 1040, threshold=16, margin=6)
    assert (sx2, sy2) == (500, 400)


def test_hotkey_parser_and_formatter() -> None:
    assert parse_hotkey("alt+shift+t") == (MOD_ALT | MOD_SHIFT, ord("T"))
    assert parse_hotkey("Ctrl + F8") == (MOD_CONTROL, 0x77)
    assert parse_hotkey("none") is None
    assert parse_hotkey("") is None
    assert parse_hotkey("alt+invalidkey") is None
    assert format_hotkey_label("alt+shift+t") == "Alt+Shift+T"
    assert format_hotkey_label("none") == ""
