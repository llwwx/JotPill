"""Curated built-in themes and color conversion helpers (zero stdlib imports)."""

from __future__ import annotations


def argb(rgb: int, alpha: int = 255) -> int:
    """Pack 24-bit 0xRRGGBB and 8-bit alpha into 32-bit GDI+ ARGB (0xAARRGGBB)."""
    return ((alpha & 0xFF) << 24) | (rgb & 0xFFFFFF)


def colorref(rgb: int) -> int:
    """Convert 24-bit 0xRRGGBB into Win32 COLORREF (0x00BBGGRR)."""
    r = (rgb >> 16) & 0xFF
    g = (rgb >> 8) & 0xFF
    b = rgb & 0xFF
    return (b << 16) | (g << 8) | r


def hex_rgb(rgb: int) -> str:
    """Format 24-bit 0xRRGGBB as '#RRGGBB'."""
    return f"#{rgb & 0xFFFFFF:06X}"


def adjust_rgb(rgb: int, delta_pct: float) -> int:
    """Shift 24-bit 0xRRGGBB luminance subtly (+0.06 brighter, -0.04 deeper)."""
    r = (rgb >> 16) & 0xFF
    g = (rgb >> 8) & 0xFF
    b = rgb & 0xFF
    if delta_pct >= 0.0:
        r = min(255, int(round(r + (255 - r) * delta_pct)))
        g = min(255, int(round(g + (255 - g) * delta_pct)))
        b = min(255, int(round(b + (255 - b) * delta_pct)))
    else:
        factor = max(0.0, 1.0 + delta_pct)
        r = max(0, int(round(r * factor)))
        g = max(0, int(round(g * factor)))
        b = max(0, int(round(b * factor)))
    return (r << 16) | (g << 8) | b


class Theme:
    """Lightweight immutable theme palette with __slots__ (~1 KB total for all themes)."""

    __slots__ = (
        "name",
        "label",
        "is_dark",
        "bg",
        "surface",
        "row_hover",
        "input_bg",
        "border",
        "text",
        "muted",
        "accent",
        "accent_text",
        "tag",
        "tag_text",
        "pill_bg",
        "pill_alpha",
        "pill_border_rgb",
        "pill_border_alpha",
        "pill_hover_border_alpha",
        "ring_track_rgb",
        "ring_track_alpha",
        "priority_high",
        "priority_med",
        "danger",
        "scrollbar_rgb",
        "scrollbar_alpha",
    )

    def __init__(
        self,
        *,
        name: str,
        label: str,
        is_dark: bool,
        bg: int,
        surface: int,
        row_hover: int,
        input_bg: int,
        border: int,
        text: int,
        muted: int,
        accent: int,
        accent_text: int,
        tag: int,
        tag_text: int,
        pill_bg: int,
        pill_alpha: int,
        pill_border_rgb: int,
        pill_border_alpha: int,
        pill_hover_border_alpha: int,
        ring_track_rgb: int,
        ring_track_alpha: int,
        priority_high: int,
        priority_med: int,
        danger: int,
        scrollbar_rgb: int,
        scrollbar_alpha: int,
    ) -> None:
        self.name = name
        self.label = label
        self.is_dark = is_dark
        self.bg = bg
        self.surface = surface
        self.row_hover = row_hover
        self.input_bg = input_bg
        self.border = border
        self.text = text
        self.muted = muted
        self.accent = accent
        self.accent_text = accent_text
        self.tag = tag
        self.tag_text = tag_text
        self.pill_bg = pill_bg
        self.pill_alpha = pill_alpha
        self.pill_border_rgb = pill_border_rgb
        self.pill_border_alpha = pill_border_alpha
        self.pill_hover_border_alpha = pill_hover_border_alpha
        self.ring_track_rgb = ring_track_rgb
        self.ring_track_alpha = ring_track_alpha
        self.priority_high = priority_high
        self.priority_med = priority_med
        self.danger = danger
        self.scrollbar_rgb = scrollbar_rgb
        self.scrollbar_alpha = scrollbar_alpha


THEMES: dict[str, Theme] = {
    "obsidian": Theme(
        name="obsidian",
        label="Obsidian",
        is_dark=True,
        bg=0x131316,
        surface=0x18181E,
        row_hover=0x1C1C21,
        input_bg=0x1A1A20,
        border=0x2A2A32,
        text=0xF4F4F5,
        muted=0x8E8E98,
        accent=0x10B981,
        accent_text=0xFFFFFF,
        tag=0x6366F1,
        tag_text=0xA5B4FC,
        pill_bg=0x131317,
        pill_alpha=238,
        pill_border_rgb=0xFFFFFF,
        pill_border_alpha=38,
        pill_hover_border_alpha=72,
        ring_track_rgb=0xFFFFFF,
        ring_track_alpha=34,
        priority_high=0xF43F5E,
        priority_med=0xF59E0B,
        danger=0xF43F5E,
        scrollbar_rgb=0xFFFFFF,
        scrollbar_alpha=54,
    ),
    "frost": Theme(
        name="frost",
        label="Frost",
        is_dark=False,
        bg=0xFAFAFC,
        surface=0xEFEFF4,
        row_hover=0xF1F1F5,
        input_bg=0xFFFFFF,
        border=0xE2E2E8,
        text=0x18181B,
        muted=0x71717A,
        accent=0x059669,
        accent_text=0xFFFFFF,
        tag=0x4F46E5,
        tag_text=0x4338CA,
        pill_bg=0xFAFAFC,
        pill_alpha=242,
        pill_border_rgb=0x000000,
        pill_border_alpha=22,
        pill_hover_border_alpha=48,
        ring_track_rgb=0x000000,
        ring_track_alpha=26,
        priority_high=0xE11D48,
        priority_med=0xD97706,
        danger=0xE11D48,
        scrollbar_rgb=0x000000,
        scrollbar_alpha=46,
    ),
    "nord": Theme(
        name="nord",
        label="Nord",
        is_dark=True,
        bg=0x2E3440,
        surface=0x353C4A,
        row_hover=0x3B4252,
        input_bg=0x292E39,
        border=0x434C5E,
        text=0xECEFF4,
        muted=0x9AA5B8,
        accent=0x88C0D0,
        accent_text=0x1E232B,
        tag=0x81A1C1,
        tag_text=0xB4D0EC,
        pill_bg=0x2E3440,
        pill_alpha=240,
        pill_border_rgb=0xECEFF4,
        pill_border_alpha=38,
        pill_hover_border_alpha=72,
        ring_track_rgb=0xECEFF4,
        ring_track_alpha=36,
        priority_high=0xF43F5E,
        priority_med=0xF59E0B,
        danger=0xF43F5E,
        scrollbar_rgb=0xECEFF4,
        scrollbar_alpha=54,
    ),
    "rosepine": Theme(
        name="rosepine",
        label="Rosé Pine",
        is_dark=True,
        bg=0x232136,
        surface=0x29263E,
        row_hover=0x2A273F,
        input_bg=0x1F1D30,
        border=0x393552,
        text=0xE0DEF4,
        muted=0x908CAA,
        accent=0xEA9A97,
        accent_text=0x232136,
        tag=0xC4A7E7,
        tag_text=0xD8C4F2,
        pill_bg=0x232136,
        pill_alpha=240,
        pill_border_rgb=0xE0DEF4,
        pill_border_alpha=38,
        pill_hover_border_alpha=72,
        ring_track_rgb=0xE0DEF4,
        ring_track_alpha=36,
        priority_high=0xF43F5E,
        priority_med=0xF59E0B,
        danger=0xF43F5E,
        scrollbar_rgb=0xE0DEF4,
        scrollbar_alpha=54,
    ),
}

THEME_ORDER: tuple[str, ...] = ("obsidian", "frost", "nord", "rosepine")
DEFAULT_THEME: str = "obsidian"


def get_theme(name: str | None) -> Theme:
    """Return a Theme by name, falling back to obsidian."""
    if not name:
        return THEMES[DEFAULT_THEME]
    key = name.strip().lower()
    return THEMES.get(key, THEMES[DEFAULT_THEME])


def next_theme(current: str | None) -> str:
    """Return the next theme name in THEME_ORDER."""
    key = (current or DEFAULT_THEME).strip().lower()
    try:
        idx = THEME_ORDER.index(key)
    except ValueError:
        return THEME_ORDER[0]
    return THEME_ORDER[(idx + 1) % len(THEME_ORDER)]
