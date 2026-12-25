<div align="center">

<img src="assets/banner.zh-CN.svg" width="960" alt="JotPill · 桌面胶囊与终端共用一份清单">

**在 Windows 桌面胶囊里记下待办，也能从终端维护同一份 Markdown 清单。**

<img src="assets/badges.zh-CN.svg" height="22" alt="JotPill 0.3.0 · Python · C17 + 标准库 · Ruff">

[English](README.md) · **简体中文** · [CI](https://github.com/llwwx/JotPill/actions/workflows/ci.yml) · [许可](LICENSE)

[为什么需要 JotPill？](#为什么需要-jotpill) · [快速上手](#快速上手) · [解读结果](#解读结果) · [输入、输出与退出码](#输入输出与退出码) · [发布前验证](#发布前验证)

</div>

## 为什么需要 JotPill？

随手记的待办可能被埋在文本文件中，筛选后又看不到完整清单。若按屏幕上的行号操作，可能误勾另一项任务。请使用任务旁显示的编号，并保留一份可编辑的 `todo.md`。

JotPill 通过原生 Win32 实现随时可见、按需展开的桌面待办体验，不依赖浏览器运行时，避免为简单清单启动大型桌面框架。

**JotPill v0.3** 将完整的桌面胶囊、展开面板与 CLI 极致蒸馏为单个 **零 CRT（`/NODEFAULTLIB`）原生 C17 Win32 可执行文件（`144 KB`）**，搭载自研 **解析 2D SDF 矢量光栅化引擎** 与 **`64 px` 分带 `gdi32` ClearType 渲染管线** —— **完全移除 `gdiplus.dll`**，v0.3.0 的历史基准显示代码量较 v0.2 精简 **54.3%**，并保留下列核心交互功能：

- **零 `gdiplus.dll` 解析 2D SDF 渲染引擎（`csrc/jotpill.c`）：** 纯寄存器浮点数学光栅化亚像素抗锯齿胶囊、垂直微渐变玻璃表面、`1 px` 顶部高光描边、平滑三次衰减柔光阴影、精确圆头进度弧（`sdArc`）与 `160 ms` 渐进勾选矢量动效 —— 整帧胶囊 SDF 仅 **`29.8 µs`**，展开卡片 SDF 仅 **`68.4 µs`**。
- **`64 px` 分带 ClearType 渲染 + 折叠真销毁（`DestroyWindow`）：** 彻底消除常驻数 MB 的整窗离屏缓冲（闲置位图内存 `0 KB`）；折叠回胶囊时立即 `DestroyWindow(hwnd_card)` 释放 DWM 表面、字体与输入法上下文，并在 `250 ms` 一次性稳态定时器（触发即 `KillTimer`）中执行 `HeapCompact` 与 `K32EmptyWorkingSet`。
- **极致精简的静态 PE 导入表：** `jotpillw.exe` 仅静态依赖 `kernel32.dll`、`user32.dll`、`gdi32.dll`、`shell32.dll` 四个核心系统库；`dwmapi.dll` 按需懒加载，`advapi32.dll`（开机自启）与 `ole32.dll`（COM 快捷方式）仅在执行对应操作时 `LoadLibraryW` 并立即 `FreeLibrary`。
- **灵动岛悬浮胶囊（`PillWindow`）：** 支持 **极简 / 焦点预览** 双态切换、**`Ctrl+滚轮` 透明度调节（`55%–100%` 胶囊内联提示）**、**`Shift+滚轮` 焦点任务切换**、`16 px` 边缘磁吸与可选的 **贴边自动半隐**（仅露 `12 px` 发光拉手，悬停 `110 ms` 丝滑滑出）。
- **中文输入法深度加固与高效键盘流（`CardWindow`）：** Windows 11 原生 DWM 圆角与边框配色（Win10 优雅回退 1px 边框）、`120 ms` 缓出展开微动效、基于 `GetTextMetricsW` 在 `100%–200%` DPI 精准居中的原生 `"EDIT"`、监听 `WM_IME_STARTCOMPOSITION`/`ENDCOMPOSITION` 杜绝中文选词误折叠、**双击原地编辑**、**行内 `#标签`/`@时间`/`!1` `!2` 芯片**、**全键盘导航** 与 **5 步 `Ctrl+Z` 撤销栈**。
- **四套高定主题 + 纯原生桌面快捷方式：** 热切换 **Obsidian**、**Frost**、**Nord**、**Rosé Pine**；`jotpill shortcut` 自动将原生 `jotpillw.exe` / `jotpill.exe` 部署至 `%APPDATA%\jotpill\bin\` 并创建直达原生 `.exe` 的桌面与开始菜单图标（零黑框、零 Python 启动开销）。

---

<p align="center">
  <img src="assets/concept.zh-CN.svg" width="960" alt="筛选前后，编号仍指向同一项任务">
</p>

## 快速上手

### 方式一：独立原生 Windows `.exe`（仅 144 KB，免安装 Python）

前往 [GitHub Releases](https://github.com/llwwx/JotPill/releases) 直接下载 `JotPill-windows-x64.exe`（桌面胶囊）与 `jotpill-cli-windows-x64.exe`（命令行工具），均由 `.github/workflows/release.yml` 从 `csrc/jotpill.c` 直接原生编译并附带 `SHA256SUMS.txt`。

### 方式二：本地源码编译并通过 `uv` 安装

在 Windows 上，需要 **Python 3.10+**（零第三方运行时依赖）以及任一 Windows C17 编译器（MSVC `cl.exe`、Clang+LLD 或 MinGW `gcc`）：

```powershell
git clone https://github.com/llwwx/JotPill.git
cd JotPill
uv run python build_native.py   # 原生编译 144 KB jotpillw.exe 与 172 KB jotpill.exe
uv tool install --editable .
jotpill shortcut                # 部署至 %APPDATA%\jotpill\bin 并创建桌面与开始菜单快捷方式
```

下载后可双击 GUI 版打开胶囊。使用 PowerShell 比对下载文件与同一 Release 的 `SHA256SUMS.txt`：

```powershell
Get-FileHash .\JotPill-windows-x64.exe -Algorithm SHA256
Get-Content .\SHA256SUMS.txt
```

### 启动方式

- 双击桌面/开始菜单 **`JotPill`** 图标：直接运行原生 `%APPDATA%\jotpill\bin\jotpillw.exe`，零黑框、零 Python 启动开销；若已在运行，再次点击或执行 `jotpill` 立即通过 `WM_APP + 2` 切换展开/折叠。
- 免管理员开机自启：`jotpill autostart on`（或在右键菜单勾选 `开机自动启动`）。
- Linux / macOS：内置零依赖 Python 标准库跨平台 Markdown CLI。

### Linux/macOS：60 秒体验 CLI（无需 Windows 编译器）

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

实际汇总（已在 Linux 复核）：

```text
0 pending · 1 done · 1 total
```

`JOTPILL_HOME` 指向临时演示目录，不改动现有待办数据。POSIX 默认使用 `$XDG_CONFIG_HOME/jotpill` 或 `~/.config/jotpill`；Windows GUI、快捷方式、开机自启、Win32 性能统计仅在 Windows 支持。

---

<p align="center">
  <img src="assets/demo.zh-CN.svg" width="960" alt="Windows 命令行 · 空任务目录">
</p>

示例使用空的 `JOTPILL_HOME`。处理自己的清单时，请核对目标任务的实际编号。Windows 命令行需要先完成上面的原生构建。

## 解读结果

列出任务时，命令行会分离标题、到期日、优先级和标签。完成任务会更新 Markdown 复选框。下面从源码仓库运行，使用临时目录隔离数据。

```python
import os
import subprocess
import sys
from tempfile import TemporaryDirectory

with TemporaryDirectory() as home:
    env = dict(os.environ, JOTPILL_HOME=home)
    for args in (["add", "Ship release @12-20 #dev !1"], ["done", "1"], ["ls", "--done"]):
        subprocess.run([sys.executable, "-m", "jotpill", *args], env=env, cwd="src", check=True)
```

安装后可将这条命令加入 CI，检查示例是否通过。

```bash
python -m pytest tests/test_jotpill.py -k filtered
```

[桌面交互预览](assets/hero-showcase.svg)

## 输入、输出与退出码

| 项目 | 约束 |
| --- | --- |
| `JOTPILL_HOME` | 可在运行命令前指定独立数据目录，文件名为 `todo.md`。 |
| `add` | 给整条任务加引号，避免终端截断 `#dev` 或 `!1`。 |
| `done N` / `undo N` | 使用 `ls` 显示的编号，从 1 开始。删除任务后应重新核对清单。 |

`0` 成功 · `1` 任务不存在或 Windows 二进制不可用 · `2` 用法错误。

以 JSON 说明集成时可读取的任务状态。实际存储格式为 Markdown。

```json
{"title": "Ship release", "done": true, "due": "12-20", "tags": ["dev"], "priority": 1}
```

## 历史实测基准对比：v0.2（Python + GDI+）vs. v0.3（原生 C17 SDF）

下方为项目此前在 Windows 11 Build 26200 上记录的 v0.3.0 结果；实际内存和时延随主机、编译器与系统环境变化，本次 README 更新没有重新测量 Windows GUI。

由 `tests/test_jotpill.py` 通过 `NtQueryInformationProcess(VM_COUNTERS_EX2)`、`GetGuiResources` 与 `QueryPerformanceCounter` 在 **Windows 11 Build 26200 (x64)** 实测：

| 指标 | v0.2.0（`Python -OO` + `gdiplus.dll`） | **v0.3.0（原生 C17 + 解析 SDF）** | 提升倍数 |
| :--- | :---: | :---: | :---: |
| **启动折叠态内存**（私有 WS / 总 WS） | `0.70 MB` 总 WS | **`48 KB` 私有 WS / `80 KB` 总 WS** | **工作集降 ~9–15×** |
| **展开面板内存**（私有 WS / 总 WS） | `16.24 MB` 总 WS | **`1.36 MB` 私有 WS / `10.28 MB` 总 WS** | **私有工作集降 11.9×** |
| **压测折叠后内存**（私有 WS / 总 WS） | `0.93 MB` 总 WS（30 轮） | **`104 KB` 私有 WS / `284 KB` 总 WS**（50 轮） | **私有工作集降 ~9×** |
| **私有提交（`PagefileUsage`）** | `8.17–9.45 MB` | **`2.03–2.54 MB`** *（详见下方说明）* | **降低 ~3.8–4.0×** |
| **句柄泄漏检测**（`GetGuiResources`） | `ΔGDI -1 / ΔUSER -1`（30 轮） | **`ΔGDI +1 / ΔUSER -1`（50 轮零泄漏）** | **零泄漏门禁通过** |
| **胶囊 SDF 整帧耗时**（`jotpill bench` QPC） | ~3,000–7,000 µs（GDI+） | **`29.8 µs`**（`0.03 ms`） | **提速 ~100–230×** |
| **卡片 SDF / 含 ClearType 整帧**（QPC） | ~4,000–8,000 µs | **`68.4 µs` SDF / `557 µs` 整帧** | **提速 ~15–100×** |
| **Markdown 任务解析**（`task_parse` QPC） | ~10 µs | **`0.03 µs`** | **提速 ~300×** |
| **CLI 冷启动总耗时**（`jotpill path`） | `75.26 ms` | **`6.00 ms`** 中位数（最低 `5.31 ms`） | **提速 12.5×** |
| **独立 Windows `.exe` 体积** | ~12+ MB（PyInstaller） | **`144 KB`**（GUI）/ **`172 KB`**（CLI） | **体积缩小 ~85×** |
| **全部有效代码行数 SLOC**（实现 / 总计） | `6,216` / `7,066` | **`2,949`（`47.4%`）/ `3,231`（`45.7%`）** | **删减 54.3%，零特性流失** |
| **闲置 CPU 占用** | `0.0%` | **`0.0%`**（纯 `GetMessageW`，零后台轮询） | **零空闲唤醒** |

> **透明内存指标说明：** 我们完整披露三项系统计数器：**私有工作集（Private WS，Windows 任务管理器「内存」列）**、**总工作集（Total WS，含共享系统 DLL 只读代码页）** 与 **私有提交（Private Commit）**。在 Windows 11 Build 26200 上，哪怕是一个零 CRT 空进程 `ExitProcess` 的系统基础私有提交即为 `900 KB`；此外若宿主机装有全局音频/壳层钩子（如 `AudioDevProps2.dll`），任何 Win32 GUI 窗口创建时会被系统注入约 `950 KB` COM/RPC 组件。JotPill 自身的全部状态、任务与 SDF 渲染在折叠态仅占用 `< 64 KB`。

随时在本机终端实时查验内存与 QPC 渲染速度：

```powershell
jotpill mem
jotpill bench
```

---

## 鼠标与快捷键速查

### 悬浮胶囊（`PillWindow`）

| 操作 | 效果 |
| :--- | :--- |
| **左键单击** | 智能贴合屏幕象限展开待办面板 |
| **左键拖拽** | 自由移动；靠近屏幕边缘 `16 px` 内自动磁吸（保留 `6 px` 边距）并保存位置 |
| **鼠标滚轮** | 切换 **极简 / 焦点预览** 形态（或在焦点任务间浏览） |
| **`Shift + 滚轮`** | 专门切换焦点预览胶囊展示的待办项 |
| **`Ctrl + 滚轮`** | 调节胶囊透明度（`55%–100%`），胶囊内联显示 `700 ms` 透明度提示 |
| **中键单击** | 一键切换 **极简 / 焦点预览** |
| **右键单击** | 原生菜单（胶囊模式、4 套主题、置顶固定、贴边自动半隐、开机自启、创建桌面图标、打开 `todo.md`、退出） |
| **`Alt+Shift+T`** | 全局快捷键：瞬间呼出面板并聚焦输入框（已展开时再次按下折叠） |

### 展开面板（`CardWindow`）

| 操作 | 效果 |
| :--- | :--- |
| **输入框按 `Enter`** | 添加新待办（或提交原地编辑），原子保存并保持焦点 |
| **按 `Esc`** | 编辑态下优先退出编辑不关面板；再次按下折叠回胶囊 |
| **点击复选框** | `160 ms` 丝滑勾选与划线扫过动效并切换完成状态 |
| **单击任务行** | 选中当前行用于键盘操作 |
| **双击任务行** | 进入原地编辑模式（完整保留 `#标签`、`@时间`、`!1`/`!2`） |
| **`↑` / `↓`** | 键盘上下移动高亮任务并自动滚动 |
| **`Ctrl + Enter`** | 切换键盘选中任务的完成状态 |
| **`Ctrl + Delete`** | 删除键盘选中任务（进入 5 步撤销栈） |
| **`Ctrl + 1 / 2 / 3`** | 快速切换 `全部` / `待办` / `已完成` 分组 |
| **`Ctrl + Z`（或底栏 `撤销`）** | 一键撤销删除、清理已完成或编辑（5 步环形缓冲） |
| **右键任务行** | 编辑、复制文本、切换优先级（`!1 → !2 → 普通`）、标记完成、删除 |

---

## 行内 `#标签`、`@时间` 与优先级语法

任务以标准 Markdown 清单保存在 `%APPDATA%\jotpill\todo.md`（或 `JOTPILL_HOME`）：

```markdown
# JotPill

- [ ] 提交成绩表 @12-20 #UCAS !1
- [ ] 优化 C17 SDF 渲染引擎 @今天 #UI !2
- [ ] 发布 v0.3 极致原生版 #docs
- [x] 验证 50 轮零句柄泄漏 #性能
```

| 语法标记 | 含义 | 面板呈现 |
| :--- | :--- | :--- |
| `!1` / `!high` | 高优先级（自动置顶与焦点预览首选） | 玫瑰红 `#F43F5E` 竖条 / 圆点 |
| `!2` / `!med` | 中优先级 | 琥珀黄 `#F59E0B` 竖条 / 圆点 |
| `@12-20` / `@今天` / `@18:00` | 行内时间标签（自动跳过邮箱如 `a@b.com`） | 暖琥珀描边微芯片 |
| `#标签名` | 行内分类标签（完美支持中英文） | 主题强调色半透明圆角芯片 |

---

## CLI 常用命令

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

---

## 常见问题

- **Windows 没有生成原生程序：**请检查是否安装支持的 C17 工具链，并运行 `uv run python build_native.py`；也可直接使用官方 Release 二进制。
- **Linux/macOS 无法打开悬浮面板：**这是预期行为，仅提供 Markdown CLI。
- **找不到待办文件：**运行 `jotpill path`；可通过 `JOTPILL_HOME` 隔离多个工作区，保留原始文件备份。
- **报告主题或任务问题：**请提供系统版本、CLI 命令、最小复现与预期行为。

## 开发与测试

```powershell
uv sync --dev
uv run python build_native.py  # 仅 Windows
uv run ruff check .
uv run ruff format --check .
uv run pytest -v -s
```

---

Windows 原生验证由 [GitHub Actions](https://github.com/llwwx/JotPill/actions/workflows/ci.yml) 执行；[v0.3.0 Release 构建](https://github.com/llwwx/JotPill/actions/runs/50010893068) 已验证原生打包和 SHA-256 清单生成。

## 发布前验证

在独立环境中，从干净的仓库根目录运行。完整平台组合见 [CI 配置](.github/workflows/ci.yml)。

```bash
python -m pip install -e . build pytest "ruff==0.17.7"
# Windows x64
python build_native.py
ruff check .
ruff format --check .
python -m pytest -v
python -m build
python tools/check_release.py dist
```

## 开源协议

MIT © 2026 JotPill Contributors，详见 [LICENSE](LICENSE)。
