<div align="center">

# JotPill `v0.3`

**Instant task capture in a tiny native Windows desktop capsule.**

Keep tasks in local Markdown. Expand when needed; collapse when done. Linux/macOS users get a command-line version.

[English](README.md) · [简体中文](README.zh-CN.md)

[![CI](https://github.com/llwwx/JotPill/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/llwwx/JotPill/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-10B981.svg?style=flat-square)](LICENSE)
[![Version: 0.3.0](https://img.shields.io/badge/Release-v0.3.0-10B981.svg?style=flat-square)](pyproject.toml)
[![Engine: C17 + SDF](https://img.shields.io/badge/Engine-Native%20C17%20%2B%202D%20SDF-3B82F6.svg?style=flat-square)](csrc/jotpill.c)
[![Dependencies: 0](https://img.shields.io/badge/Dependencies-Zero%20%2F%20No%20CRT-6366F1.svg?style=flat-square)](pyproject.toml)
[![Platform: Windows 10/11 + CLI](https://img.shields.io/badge/Platform-Windows%2010%2F11%20%2B%20POSIX%20CLI-18181B.svg?style=flat-square)](#installation)

[Download for Windows](https://github.com/llwwx/JotPill/releases) · [Installation](#installation) · [Shortcuts](#mouse--keyboard-cheatsheet) · [CLI commands](#cli-commands)

<img src="assets/hero-showcase.svg" alt="JotPill v0.3 Native C17 Floating Capsule, Edge Auto-Tuck, 64px Banded ClearType Card, @due &amp; #tag Chips, QPC Bench &amp; RAM Chart" width="900"/>

*Illustrated interface and interaction overview; measured benchmarks are listed below.*

</div>

---

## Installation

### Option 1: Standalone Native Windows `.exe` (144 KB, No Python Required)

Download `JotPill-windows-x64.exe` (GUI capsule) and `jotpill-cli-windows-x64.exe` (CLI) from [GitHub Releases](https://github.com/llwwx/JotPill/releases) (compiled directly from `csrc/jotpill.c` via `.github/workflows/release.yml` with `SHA256SUMS.txt`).

### Option 2: Build & Install Locally via `uv` (Windows)

On Windows, requires **Python 3.10+** (zero runtime dependencies) and any Windows C17 compiler (MSVC `cl.exe`, Clang+LLD, or MinGW `gcc`) to build the native binaries:

```powershell
git clone https://github.com/llwwx/JotPill.git
cd JotPill
uv run python build_native.py   # Compiles 144 KB jotpillw.exe & 172 KB jotpill.exe
uv tool install --editable .
jotpill shortcut                # Deploys native bins to %APPDATA%\jotpill\bin & creates Desktop/Start Menu .lnk
```

After downloading, launch the GUI executable. Verify the binary hash against `SHA256SUMS.txt` from the same release:

```powershell
Get-FileHash .\JotPill-windows-x64.exe -Algorithm SHA256
Get-Content .\SHA256SUMS.txt
```

### Launching

- **Desktop / Start Menu `JotPill` Icon:** Launches `%APPDATA%\jotpill\bin\jotpillw.exe` directly with zero console window and zero Python wrapper overhead. Running again toggles the panel via `WM_APP + 2`.
- **Autostart at Windows Logon (Zero Admin):** `jotpill autostart on` (or toggle `开机自动启动` in the Tray menu).
- **Linux / macOS:** Zero-dependency Python stdlib CLI fallback (`jotpill add`, `ls`, `done`, `undo`, `rm`, `clear`, `theme`, `path`).

### Linux/macOS: a 60-second CLI demo (no Windows compiler needed)

```bash
git clone https://github.com/llwwx/JotPill.git
cd JotPill
python -m pip install .
export JOTPILL_HOME="$(mktemp -d)"
jotpill add "Review manuscript #work !1"
jotpill ls
jotpill done 1
jotpill ls --done
```

Actual summary (verified on Linux):

```text
0 pending · 1 done · 1 total
```

The temporary `JOTPILL_HOME` isolates demo tasks from your regular data. POSIX storage defaults to `$XDG_CONFIG_HOME/jotpill` or `~/.config/jotpill`. The desktop GUI, shortcuts, autostart and Win32 performance tooling are Windows-only.

---

## Why JotPill v0.3?

JotPill builds a small on-demand desktop interface using native Win32 rather than a browser runtime or a large GUI framework.

**JotPill v0.3** distills the entire desktop engine and CLI into a single **zero-CRT (`/NODEFAULTLIB`) native C17 Win32 executable (`144 KB`)** powered by an **analytical 2D SDF vector rasterizer** and **`64 px` banded `gdi32` ClearType rendering** — with **zero `gdiplus.dll`**, **zero runtime dependencies**, **54% less code than v0.2**, and the following core interaction features:

- **Zero-`gdiplus.dll` Analytical 2D SDF Engine (`csrc/jotpill.c`):** Sub-pixel anti-aliased rounded capsules, vertical micro-gradient glass surfaces, directional `1 px` specular rims, smooth cubic drop shadows, exact rounded-cap circular progress rings (`sdArc`), and progressive `160 ms` vector checkmarks — rasterized in **~29 µs** for the pill and **~68 µs** for the expanded card.
- **`64 px` Banded ClearType Rendering & True `DestroyWindow` Collapse:** Eliminates retained multi-MB backbuffers (`0 KB` retained bitmap RAM). Collapsing immediately calls `DestroyWindow(hwnd_card)` (freeing DWM surfaces, fonts, and CTF/IME contexts), followed by a one-shot `250 ms` settle timer (`KillTimer` immediately) running `HeapCompact` + `K32EmptyWorkingSet`.
- **Minimal Static PE Imports:** `jotpillw.exe` statically imports **only** `kernel32.dll`, `user32.dll`, `gdi32.dll`, and `shell32.dll`. `dwmapi.dll` is loaded lazily on first expand; `advapi32.dll` (autostart) and `ole32.dll` (COM `IShellLinkW` shortcuts) are loaded via `LoadLibraryW` + `FreeLibrary` only when invoked.
- **Dynamic-Island Floating Capsule (`PillWindow`):** **Compact** & **Focus-Peek** modes, **`Ctrl+Wheel` opacity OSD (`55%–100%`)**, **`Shift+Wheel` focus task cycling**, `16 px` magnetic edge snapping, and optional **Edge Auto-Tuck** (`12 px` glowing accent handle with `110 ms` slide-out).
- **IME-Safe Native Input & Power Ergonomics (`CardWindow`):** Windows 11 DWM rounded corners & border tint (Win10 1px border fallback), `120 ms` ease-out morph, native Win32 `"EDIT"` vertically centered via `GetTextMetricsW` across `100%–200%` DPI, `WM_IME_STARTCOMPOSITION` / `ENDCOMPOSITION` protection for Chinese IMEs, **double-click in-place editing**, **inline `#tag`, `@due`, `!1`/`!2` chips**, **full keyboard navigation**, and a **5-step `Ctrl+Z` Undo stack**.
- **Four Built-in Themes & Instant Native Shortcuts:** Hot-switch **Obsidian**, **Frost**, **Nord**, and **Rosé Pine** live. `jotpill shortcut` deploys native `jotpillw.exe` & `jotpill.exe` to `%APPDATA%\jotpill\bin\` and creates Desktop & Start Menu `JotPill.lnk` shortcuts launching pure native C17 with zero console flash.

### Design Inspirations

- **`yasb` / `boring.notch`** — Dynamic-Island floating capsule, circular progress arc, and focus-task peek.
- **`microsoft/PowerToys` (PowerToys Run)** — Windows 11 DWM native elevation and keyboard-first capture.
- **`Linear` / `Raycast` / `Things 3` / `shadcn/ui`** — Monochrome hierarchy, 1px specular borders, tactile check animations, and calm focus.
- **`sleek` / `todo.txt`** — Human-readable inline `#tags`, `@due`, and `!1` / `!2` priorities over plain `todo.md`.

---

## Historical Measured Benchmarks: v0.2 (Python + GDI+) vs. v0.3 (Native C17 SDF)

These are previously recorded v0.3.0 results on Windows 11 Build 26200, not new measurements from this README update. Memory and latency depend on host environment and compiler.

Measured live via `tests/test_jotpill.py`, `NtQueryInformationProcess(VM_COUNTERS_EX2)`, `GetGuiResources`, and `QueryPerformanceCounter` on **Windows 11 Build 26200 (x64)**:

| Metric | v0.2.0 (`Python -OO` + `gdiplus.dll`) | **v0.3.0 (`Native C17` + Analytical SDF)** | Improvement |
| :--- | :---: | :---: | :---: |
| **Initial Collapsed RAM** (Priv WS / Total WS) | `0.70 MB` WS | **`48 KB` Priv WS / `80 KB` Total WS** | **~9×–15× lower WS** |
| **Expanded Card RAM** (Priv WS / Total WS) | `16.24 MB` WS | **`1.36 MB` Priv WS / `10.28 MB` Total WS** | **11.9× lower Priv WS** |
| **Post-Stress Collapse RAM** (Priv WS / Total WS) | `0.93 MB` WS (30x) | **`104 KB` Priv WS / `284 KB` Total WS** (50x) | **~9× lower Priv WS** |
| **Private Commit (`PagefileUsage`)** | `8.17–9.45 MB` | **`2.03–2.54 MB`** *(see note below)* | **~3.8×–4.0× lower** |
| **Handle Leak Delta** (`GetGuiResources`) | `ΔGDI -1 / ΔUSER -1` (30x) | **`ΔGDI +1 / ΔUSER -1` (50x — 0 leak)** | **Zero leak verified** |
| **Pill SDF Raster** (`jotpill bench` QPC) | ~3,000–7,000 µs (GDI+) | **`29.8 µs`** (`0.03 ms`) | **~100×–230× faster** |
| **Card SDF / Full ClearType Frame** (QPC) | ~4,000–8,000 µs | **`68.4 µs` SDF / `557 µs` full frame** | **~15×–100× faster** |
| **Task Markdown Parse** (`task_parse` QPC) | ~10 µs | **`0.03 µs`** | **~300× faster** |
| **CLI End-to-End Cold Start** (`jotpill path`) | `75.26 ms` | **`6.00 ms`** median (`5.31 ms` min) | **12.5× faster** |
| **Standalone Windows `.exe` Size** | ~12+ MB (PyInstaller) | **`144 KB`** (`jotpillw.exe`) / **`172 KB`** (`jotpill.exe`) | **~85× smaller** |
| **Total Codebase SLOC** (Impl / Total) | `6,216` / `7,066` | **`2,949` (`47.4%`) / `3,231` (`45.7%`)** | **-54.3% SLOC, 0 features lost** |
| **Idle CPU Usage** | `0.0%` | **`0.0%`** (pure `GetMessageW`, zero polling) | **Zero idle wakeups** |

> **Transparent Windows 11 Memory Note:** We report all three OS counters: **Private WS** (Task Manager's *Memory* column), **Total WS** (includes shared read-only OS DLL code pages), and **Private Commit** (`PagefileUsage`). On Windows 11 Build 26200, even a 1-line zero-CRT `ExitProcess` binary commits `900 KB` Private Commit, and on hosts with third-party global audio/shell hooks (e.g. `AudioDevProps2.dll`), Windows injects ~`950 KB` of COM/RPC DLLs into every Win32 GUI window process. Across all of JotPill's own state, SDF buffers, and `64 px` strip rendering, JotPill itself allocates `< 64 KB` when collapsed.

Verify live memory and QPC frame speeds on your own machine anytime:

```powershell
jotpill mem
jotpill bench
```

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
- [ ] 优化 C17 SDF 渲染引擎 @今天 #UI !2
- [ ] 发布 v0.3 极致原生版 #docs
- [x] 验证 50 轮零句柄泄漏 #性能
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
jotpill bench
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

## Troubleshooting

- **Native binaries missing on Windows:** run `uv run python build_native.py` with a supported C17 toolchain, or use the standalone release.
- **No floating window on Linux/macOS:** expected; only the Markdown CLI is available there.
- **Where are the tasks?** Run `jotpill path`. Use `JOTPILL_HOME` to isolate profiles and back up your Markdown data.
- **Report a bug:** include OS/build, minimal command or UI sequence, actual result and expected behavior.

## Development

```powershell
uv sync --dev
uv run python build_native.py  # Windows only
uv run ruff check .
uv run ruff format --check .
uv run pytest -v -s
```

---

Native Windows validation is exercised in [GitHub Actions](https://github.com/llwwx/JotPill/actions/workflows/ci.yml); the [v0.3.0 release build](https://github.com/llwwx/JotPill/actions/runs/50010893068) verifies native packaging and SHA-256 generation.

## License

MIT © 2026 JotPill Contributors. See [LICENSE](LICENSE).
