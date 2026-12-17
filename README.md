<div align="center">

# JotPill `v0.2`

**Ultra-low-memory, high-craft floating todo capsule & quick-peek panel for Windows**  
*Zero runtime dependencies · 0.9 MB post-collapse Working Set · 0.0% idle CPU · Plain `todo.md`*

[English](README.md) · [简体中文](README.zh-CN.md)

[![License: MIT](https://img.shields.io/badge/License-MIT-10B981.svg?style=flat-square)](LICENSE)
[![Version: 0.2.0](https://img.shields.io/badge/Release-v0.2.0-10B981.svg?style=flat-square)](pyproject.toml)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3B82F6.svg?style=flat-square)](pyproject.toml)
[![Dependencies: 0](https://img.shields.io/badge/Dependencies-Zero-6366F1.svg?style=flat-square)](pyproject.toml)
[![Platform: Windows 10/11 + CLI](https://img.shields.io/badge/Platform-Windows%2010%2F11%20%2B%20Cross--Platform%20CLI-18181B.svg?style=flat-square)](#installation)

<br/>

<img src="assets/hero-showcase.svg" alt="JotPill v0.2 Floating Capsule, Edge Auto-Tuck, Expanded Obsidian Panel, @due &amp; #tag Chips, CLI Sync &amp; RAM Benchmark" width="100%"/>

</div>

---

## Why JotPill?

Most desktop todo widgets force an uncomfortable trade-off: an Electron / Qt app holding **65–200 MB of RAM** just for five tasks, or a dated Tkinter / GDI window with jagged corners and broken Chinese IME input.

**JotPill v0.2** pairs **native Win32 + GDI+ + Windows 11 DWM vector craft** with a **`-OO` resident daemon**, **strict import isolation**, **zero GDI handle leaks**, and a **plain `todo.md` file**:

- **Dynamic-Island Micro-Glass Capsule (`PillWindow`):** 32-bit `PARGB` layered rendering with a 2-stop vertical micro-gradient surface, top-lit specular glass rim, rounded-cap circular progress arc, **Compact** & **Focus-Peek** modes, **`Ctrl+Wheel` opacity OSD (`55%–100%`)**, **`Shift+Wheel` focus cycling**, and optional **Edge Auto-Tuck** (`12 px` glowing accent tab at monitor edges).
- **Windows 11 DWM Hardware Chrome (`CardWindow`):** Lazily created on first expand for an ultra-lean startup. Features native rounded corners, subtle top emerald ambient wash, inline header micro-tooltips, **120 ms ease-out morphing**, **160 ms tactile checkbox + strikethrough sweep animation**, and graceful Windows 10 border fallback.
- **IME-Safe Native Input & Power Ergonomics:** Embedded Win32 `"EDIT"` control centered by live `GetTextMetricsW` across `100%–200%` DPI, protected by `WM_IME_STARTCOMPOSITION` / `WM_IME_ENDCOMPOSITION` guards so Chinese IME candidate popups never collapse the card. Supports **double-click in-place editing**, **full keyboard navigation**, and a **5-step `Ctrl+Z` Undo ring**.
- **Inline `#tag`, `@due`, and `!1` / `!2` Priority Chips:** Write naturally (`提交成绩表 @12-20 #UCAS !1`); JotPill renders warm outlined `@12-20` schedule chips, tinted `#UCAS` chips, and rose/amber priority bars while keeping your raw Markdown verbatim in `todo.md`.
- **Native Desktop & Start Menu Shortcuts + Zero-Admin Autostart:** Built-in 6-resolution (`16–256 px`) procedural `.ico` generator + Win32 COM `IShellLinkW` `.lnk` creator (`jotpill shortcut`, OneDrive-redirected Desktop safe) + `HKCU` Run autostart (`jotpill autostart on`).
- **Four Built-in Themes & Zero-Polling CLI Sync:** Hot-switch **Obsidian**, **Frost**, **Nord**, and **Rosé Pine** live via header, tray, or `jotpill theme <name>`.

### Design Inspirations

- **`yasb` / `boring.notch`** — Dynamic-Island floating capsule, circular progress arc, and focus-task peek.
- **`microsoft/PowerToys` (PowerToys Run)** — Windows 11 DWM native elevation and keyboard-first capture.
- **`Linear` / `Raycast` / `Things 3` / `shadcn/ui`** — Monochrome hierarchy, 1px specular borders, tactile check animations, and calm focus.
- **`sleek` / `todo.txt`** — Human-readable inline `#tags`, `@due`, and `!1` / `!2` priorities over plain text.

---

## Real Measured Memory, Handles & CPU Footprint

Measured live via `tests/test_win32_smoke.py` using `K32GetProcessMemoryInfo` and `GetGuiResources` on **Windows 11 Build 26200 (x64, CPython 3.12.16)**:

| Stage | v0.1 (`--foreground`) | **v0.2 (`-OO` Daemon + Lazy Card + 2-Stage Trim)** |
| :--- | :---: | :---: |
| **Initial Collapsed Pill (Working Set / Private)** | 0.69 MB / 8.21 MB | **0.70 MB / 8.24 MB** (`18 GDI · 9 USER`) |
| **Expanded Card (DWM + GDI+ + EDIT)** | 14.63 MB / 8.94 MB | **16.32 MB / 9.52 MB** (cached DIB + fonts) |
| **Post-Collapse Pill (after 30x stress cycles)** | 2.09 MB / 8.98 MB | **0.94 MB / 9.14 MB** (**-55% WS**) |
| **30-Cycle Handle Leak Delta (`GetGuiResources`)** | — | **`ΔGDI = -1`, `ΔUSER = -1` (0 leak)** |
| **Idle CPU Usage** | `0.0%` | **`0.0%`** (zero background polling timers) |

> **Transparent Benchmark Note:** We report both *Working Set* (physical RAM actively resident, shown in Task Manager's *Memory* column) and *Private Commit* (total private virtual allocation including the CPython 3.12 runtime). On collapse, JotPill deterministically frees all `CardWindow` GDI/GDI+ buffers and fonts, then fires a one-shot `250 ms` settle timer (`KillTimer` immediately) running `gc.collect()`, `ucrtbase._heapmin()`, and `K32EmptyWorkingSet`.

Verify live on your own machine anytime:

```powershell
jotpill mem
```

---

## Installation

### Option 1: Standalone Windows `.exe` (No Python Required)

Download `JotPill-windows-x64.exe` from the [GitHub Releases](../../releases) page (built automatically via `.github/workflows/release.yml` with `--noconsole --onefile --optimize 2 --icon assets/jotpill.ico` + `SHA256SUMS.txt`).

### Option 2: Install via `uv` (Recommended for Developers)

Requires **Python 3.10+** (zero third-party runtime dependencies):

```powershell
git clone https://github.com/your-org/jotpill.git
cd jotpill
uv tool install .
jotpill shortcut          # Creates Desktop & Start Menu JotPill.lnk with multi-DPI icon
```

### Option 3: Install via `pip`

```powershell
git clone https://github.com/your-org/jotpill.git
cd jotpill
pip install .
jotpill shortcut
```

### Launching

- **Desktop / Start Menu Icon** or `jotpill` / `jotpillw`: Launches the console-free `-OO` resident daemon (`pythonw.exe -OO -m jotpill._daemon`). Running again toggles the panel immediately.
- **Autostart at Windows Logon (Zero Admin):** `jotpill autostart on` (or toggle `开机自动启动` in the Tray menu).
- **Linux / macOS:** Full cross-platform Markdown CLI (`jotpill add`, `ls`, `done`, `undo`, `rm`, `clear`, `theme`, `path`).

---

## Mouse & Keyboard Cheatsheet

### Floating Capsule (`PillWindow`)

| Input | Action |
| :--- | :--- |
| **Left-click** | Expand panel (smart-anchored to current monitor quadrant) |
| **Left-drag** | Reposition freely; magnetically snaps within `16 px` of monitor edges (`6 px` margin) |
| **Mouse wheel** | Toggle **Compact** ↔ **Focus-Peek** capsule (or browse focus tasks) |
| **`Shift + Wheel`** | Scroll featured pending task inside Focus-Peek capsule |
| **`Ctrl + Wheel`** | Adjust capsule opacity (`55%–100%`) with `700 ms` inline OSD readout |
| **Middle-click** | Instant toggle between **Compact** and **Focus-Peek** |
| **Right-click** | Native menu (mode, 4 themes, Pin, Edge Auto-Tuck, Autostart, Create Shortcuts, `todo.md`, exit) |
| **`Alt+Shift+T`** | Global hotkey — pop open & focus input bar immediately (or collapse) |

### Expanded Panel (`CardWindow`)

| Input | Action |
| :--- | :--- |
| **`Enter`** in input bar | Add task (or commit in-place edit), save atomically, keep focus |
| **`Esc`** | Exit in-place edit mode first; press again to collapse back to pill |
| **Click checkbox** | Toggle completion with `160 ms` tactile vector animation |
| **Click task row** | Select row for keyboard actions |
| **Double-click task row** | In-place edit raw Markdown (`#tags`, `@due`, `!1`/`!2` preserved) |
| **`↑` / `↓`** | Move keyboard highlight across visible tasks (auto-scrolls) |
| **`Ctrl + Enter`** | Toggle completion of selected task |
| **`Ctrl + Delete`** | Delete selected task (pushes to Undo stack) |
| **`Ctrl + 1 / 2 / 3`** | Switch filter tabs: `全部` / `待办` / `已完成` |
| **`Ctrl + Z`** (or footer `撤销`) | Undo last delete, clear, edit, or toggle (5-step ring buffer) |
| **Right-click task row** | Edit, Copy text, Cycle priority (`!1 → !2 → normal`), Toggle, or Delete |

---

## Inline `#tag`, `@due` & Priority Syntax

Tasks live in a clean Git-friendly Markdown checklist (`%APPDATA%\jotpill\todo.md`, `~/.config/jotpill/todo.md`, or `JOTPILL_HOME`):

```markdown
# JotPill

- [ ] 提交成绩表 @12-20 #UCAS !1
- [ ] Optimize GDI+ micro-gradient capsule @今天 #UI !2
- [ ] Publish v0.2 standalone release #docs
- [x] Verify 30-cycle zero GDI handle leak #perf
```

| Token | Meaning | Display in Card |
| :--- | :--- | :--- |
| `!1` / `!high` | High priority (floats to top & Focus-Peek `#1`) | Rose `#F43F5E` accent bar / dot |
| `!2` / `!med` | Medium priority | Amber `#F59E0B` accent bar / dot |
| `@12-20` / `@今天` / `@18:00` | Inline schedule tag (ignores emails like `a@b.com`) | Warm outlined amber micro-chip |
| `#TagName` | Inline category tag (supports CJK & Unicode) | Tinted rounded `#TagName` chip |

---

## CLI Commands

```powershell
jotpill add "提交成绩表 @12-20 #UCAS !1"
jotpill ls [--active | --done] [--tag UCAS]
jotpill done 1
jotpill undo 1
jotpill rm 2
jotpill clear
jotpill theme [obsidian | frost | nord | rosepine]
jotpill shortcut [--remove]
jotpill autostart [on | off | status]
jotpill mem
jotpill path
```

### Configuration (`config.ini`)

```ini
x=1792
y=14
pinned=false
theme=obsidian
pill_mode=focus
hotkey=alt+shift+t
opacity=100
edge_tuck=0
```

---

## Development

```powershell
uv sync --dev
uv run ruff check .
uv run ruff format --check .
uv run pytest -v -s
```

---

## License

MIT © 2026 JotPill Contributors. See [LICENSE](LICENSE).
