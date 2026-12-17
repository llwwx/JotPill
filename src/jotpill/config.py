"""Pure os/sys key=value configuration, geometry clamping & hotkey parsing."""

from __future__ import annotations

import os
import sys

from .themes import DEFAULT_THEME, THEMES

VALID_PILL_MODES: tuple[str, ...] = ("compact", "focus")
DEFAULT_HOTKEY: str = "alt+shift+t"
MIN_OPACITY = 55
MAX_OPACITY = 100

# Win32 RegisterHotKey modifier constants
MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000

_NAMED_VKS: dict[str, int] = {
    "space": 0x20,
    "tab": 0x09,
    "enter": 0x0D,
    "return": 0x0D,
    "esc": 0x1B,
    "escape": 0x1B,
    "insert": 0x2D,
    "ins": 0x2D,
    "delete": 0x2E,
    "del": 0x2E,
    "home": 0x24,
    "end": 0x23,
    "pageup": 0x21,
    "pgup": 0x21,
    "pagedown": 0x22,
    "pgdn": 0x22,
    "up": 0x26,
    "down": 0x28,
    "left": 0x25,
    "right": 0x27,
}
for _i in range(1, 13):
    _NAMED_VKS[f"f{_i}"] = 0x6F + _i


def get_data_dir() -> str:
    """Resolve JotPill data directory (respecting JOTPILL_HOME)."""
    override = os.environ.get("JOTPILL_HOME", "").strip()
    if override:
        return override
    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
        return os.path.join(base, "jotpill")
    xdg = os.environ.get("XDG_CONFIG_HOME")
    if xdg:
        return os.path.join(xdg, "jotpill")
    return os.path.join(os.path.expanduser("~"), ".config", "jotpill")


def get_config_path(data_dir: str | None = None) -> str:
    """Return path to config.ini."""
    return os.path.join(data_dir or get_data_dir(), "config.ini")


def get_todo_path(data_dir: str | None = None) -> str:
    """Return path to todo.md."""
    return os.path.join(data_dir or get_data_dir(), "todo.md")


def get_icon_path(data_dir: str | None = None) -> str:
    """Return path to generated multi-DPI jotpill.ico."""
    return os.path.join(data_dir or get_data_dir(), "jotpill.ico")


def clamp_opacity(value: int) -> int:
    """Clamp pill opacity percentage into [55, 100]."""
    return max(MIN_OPACITY, min(MAX_OPACITY, int(value)))


class Config:
    """Lightweight flat key=value application configuration."""

    __slots__ = ("x", "y", "pinned", "theme", "pill_mode", "hotkey", "opacity", "edge_tuck")

    def __init__(
        self,
        x: int | None = None,
        y: int | None = None,
        pinned: bool = False,
        theme: str = DEFAULT_THEME,
        pill_mode: str = "compact",
        hotkey: str = DEFAULT_HOTKEY,
        opacity: int = MAX_OPACITY,
        edge_tuck: bool = False,
    ) -> None:
        self.x = x
        self.y = y
        self.pinned = bool(pinned)
        self.theme = theme if theme in THEMES else DEFAULT_THEME
        self.pill_mode = pill_mode if pill_mode in VALID_PILL_MODES else "compact"
        self.hotkey = hotkey.strip().lower() if hotkey and hotkey.strip() else DEFAULT_HOTKEY
        self.opacity = clamp_opacity(opacity)
        self.edge_tuck = bool(edge_tuck)


def _parse_int_or_none(val: str) -> int | None:
    s = val.strip()
    if not s or s.lower() == "none":
        return None
    try:
        return int(s)
    except ValueError:
        return None


def _parse_bool(val: str) -> bool:
    return val.strip().lower() in ("1", "true", "yes", "on")


def load_config(path: str | None = None) -> Config:
    """Load config.ini without importing configparser or json."""
    cfg = Config()
    cfg_path = path or get_config_path()
    if not os.path.isfile(cfg_path):
        return cfg
    try:
        with open(cfg_path, encoding="utf-8-sig") as f:
            lines = f.read().splitlines()
    except OSError:
        return cfg

    for raw_line in lines:
        line = raw_line.strip()
        if not line or line.startswith("#") or line.startswith(";") or line.startswith("["):
            continue
        eq = line.find("=")
        if eq <= 0:
            continue
        key = line[:eq].strip().lower()
        val = line[eq + 1 :].strip()
        if key == "x":
            cfg.x = _parse_int_or_none(val)
        elif key == "y":
            cfg.y = _parse_int_or_none(val)
        elif key == "pinned":
            cfg.pinned = _parse_bool(val)
        elif key == "theme":
            low = val.lower()
            if low in THEMES:
                cfg.theme = low
        elif key == "pill_mode":
            low = val.lower()
            if low in VALID_PILL_MODES:
                cfg.pill_mode = low
        elif key == "hotkey":
            cfg.hotkey = val.lower() if val else "none"
        elif key == "opacity":
            parsed = _parse_int_or_none(val)
            if parsed is not None:
                cfg.opacity = clamp_opacity(parsed)
        elif key == "edge_tuck":
            cfg.edge_tuck = _parse_bool(val)
    return cfg


def save_config(cfg: Config, path: str | None = None) -> None:
    """Atomically write config.ini via temporary file + os.replace."""
    cfg_path = path or get_config_path()
    parent = os.path.dirname(cfg_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    x_str = "" if cfg.x is None else str(int(cfg.x))
    y_str = "" if cfg.y is None else str(int(cfg.y))
    pinned_str = "true" if cfg.pinned else "false"
    theme_str = cfg.theme if cfg.theme in THEMES else DEFAULT_THEME
    mode_str = cfg.pill_mode if cfg.pill_mode in VALID_PILL_MODES else "compact"
    hotkey_str = cfg.hotkey if cfg.hotkey else "none"
    opacity_str = str(clamp_opacity(cfg.opacity))
    tuck_str = "1" if cfg.edge_tuck else "0"

    content = (
        "# JotPill configuration\n"
        f"x={x_str}\n"
        f"y={y_str}\n"
        f"pinned={pinned_str}\n"
        f"theme={theme_str}\n"
        f"pill_mode={mode_str}\n"
        f"hotkey={hotkey_str}\n"
        f"opacity={opacity_str}\n"
        f"edge_tuck={tuck_str}\n"
    )
    tmp_path = f"{cfg_path}.{os.getpid()}.tmp"
    with open(tmp_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp_path, cfg_path)


def clamp_rect_pos(
    x: int,
    y: int,
    width: int,
    height: int,
    work_left: int,
    work_top: int,
    work_right: int,
    work_bottom: int,
    margin: int = 0,
) -> tuple[int, int]:
    """Clamp a window's (x, y) cleanly within monitor work-area bounds."""
    min_x = work_left + margin
    max_x = max(min_x, work_right - width - margin)
    min_y = work_top + margin
    max_y = max(min_y, work_bottom - height - margin)
    cx = min(max(x, min_x), max_x)
    cy = min(max(y, min_y), max_y)
    return cx, cy


def snap_to_edges(
    x: int,
    y: int,
    width: int,
    height: int,
    work_left: int,
    work_top: int,
    work_right: int,
    work_bottom: int,
    threshold: int = 16,
    margin: int = 6,
) -> tuple[int, int]:
    """Clamp to work area and magnetically snap when within threshold of any edge."""
    nx, ny = clamp_rect_pos(
        x,
        y,
        width,
        height,
        work_left,
        work_top,
        work_right,
        work_bottom,
        margin=0,
    )
    if abs(nx - work_left) <= threshold:
        nx = work_left + margin
    elif abs((work_right - width) - nx) <= threshold:
        nx = max(work_left + margin, work_right - width - margin)

    if abs(ny - work_top) <= threshold:
        ny = work_top + margin
    elif abs((work_bottom - height) - ny) <= threshold:
        ny = max(work_top + margin, work_bottom - height - margin)

    return nx, ny


def parse_hotkey(spec: str | None) -> tuple[int, int] | None:
    """Parse hotkey string like 'alt+shift+t' into (win32_modifiers, vk_code)."""
    if not spec:
        return None
    s = spec.strip().lower()
    if not s or s == "none":
        return None

    parts = [p.strip() for p in s.split("+") if p.strip()]
    if not parts:
        return None

    mods = 0
    vk: int | None = None
    for part in parts:
        if part == "alt":
            mods |= MOD_ALT
        elif part in ("ctrl", "control"):
            mods |= MOD_CONTROL
        elif part == "shift":
            mods |= MOD_SHIFT
        elif part in ("win", "meta", "super"):
            mods |= MOD_WIN
        else:
            if vk is not None:
                return None
            if len(part) == 1:
                ch = part.upper()
                code = ord(ch)
                if (65 <= code <= 90) or (48 <= code <= 57):
                    vk = code
                else:
                    return None
            elif part in _NAMED_VKS:
                vk = _NAMED_VKS[part]
            else:
                return None

    if vk is None:
        return None
    return mods, vk


def format_hotkey_label(spec: str | None) -> str:
    """Format a hotkey spec cleanly for UI display (e.g. 'Alt+Shift+T')."""
    if not spec or spec.strip().lower() == "none":
        return ""
    mapping = {
        "alt": "Alt",
        "ctrl": "Ctrl",
        "control": "Ctrl",
        "shift": "Shift",
        "win": "Win",
        "meta": "Win",
        "super": "Win",
        "space": "Space",
        "esc": "Esc",
        "escape": "Esc",
    }
    out: list[str] = []
    for part in spec.strip().lower().split("+"):
        p = part.strip()
        if not p:
            continue
        if p in mapping:
            out.append(mapping[p])
        else:
            out.append(p.upper() if len(p) <= 3 else p.capitalize())
    return "+".join(out)
