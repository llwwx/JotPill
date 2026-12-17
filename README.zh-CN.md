<div align="center">

# JotPill `v0.2`

**超低内存占用、高颜值原生 Windows 悬浮待办胶囊与速览面板**  
*零第三方运行时依赖 · 折叠态仅 0.9 MB 工作集 · 0.0% 闲置 CPU · 纯净 `todo.md`*

[English](README.md) · [简体中文](README.zh-CN.md)

[![License: MIT](https://img.shields.io/badge/License-MIT-10B981.svg?style=flat-square)](LICENSE)
[![Version: 0.2.0](https://img.shields.io/badge/Release-v0.2.0-10B981.svg?style=flat-square)](pyproject.toml)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3B82F6.svg?style=flat-square)](pyproject.toml)
[![Dependencies: 0](https://img.shields.io/badge/运行时依赖-Zero-6366F1.svg?style=flat-square)](pyproject.toml)
[![Platform: Windows 10/11 + CLI](https://img.shields.io/badge/平台-Windows%2010%2F11%20%2B%20跨平台%20CLI-18181B.svg?style=flat-square)](#安装与启动)

<br/>

<img src="assets/hero-showcase.svg" alt="JotPill v0.2 悬浮胶囊、贴边自动半隐、Obsidian 展开面板、@时间 与 #标签、CLI 同步与内存基准" width="100%"/>

</div>

---

## 为什么选择 JotPill？

桌面待办工具往往面临两难：Electron / Qt 软件动辄常驻 **65–200 MB 内存** 来显示寥寥几条待办；而传统 Tkinter / GDI 窗口不仅锯齿粗糙，还经常在分层窗口中出现中文输入法闪烁或失焦误折叠。

**JotPill v0.2** 将 **原生 Win32 + GDI+ + Windows 11 DWM 矢量质感**、**`-OO` 轻量化驻留守护进程**、**严格导入隔离** 与 **纯文本 `todo.md`** 融为一体：

- **灵动岛微玻璃悬浮胶囊（`PillWindow`）：** 32 位 `PARGB` 逐像素渲染，支持顶部微渐变玻璃表面、1px 顶部高光描边、圆头进度弧、**极简 / 焦点预览**双态切换、**`Ctrl+滚轮` 透明度调节（`55%–100%` 胶囊内联提示）**、**`Shift+滚轮` 焦点任务切换**以及可选的 **贴边自动半隐**（仅露 `12 px` 发光拉手，悬停 `110 ms` 丝滑滑出）。
- **Windows 11 DWM 硬件质感面板（`CardWindow`）：** 首次展开时才懒加载创建，启动极其轻量。具备原生圆角阴影、顶部微光氛围渐变、顶栏内联悬停提示芯片、**120 ms 缓出展开微动效**、**160 ms 勾选矢量回弹与划线扫过动效**，并在 Windows 10 优雅回退 1px 精致边框。
- **中文输入法深度加固与高效键盘流：** 原生 Win32 `"EDIT"` 控件基于 `GetTextMetricsW` 在 `100%–200%` DPI 下精准垂直居中不裁切；监听 `WM_IME_STARTCOMPOSITION` / `WM_IME_ENDCOMPOSITION` 杜绝微软拼音/搜狗输入法选词时误折叠。支持 **双击原地编辑**、**全键盘导航** 与 **5 步 `Ctrl+Z` 撤销栈**。
- **行内 `#标签`、`@时间` 与 `!1` / `!2` 优先级芯片：** 自然输入 `提交成绩表 @12-20 #UCAS !1`，卡片自动呈现暖色描边 `@12-20` 时间芯片、靛蓝 `#UCAS` 标签芯片与玫瑰红/琥珀黄优先级标识，同时 `todo.md` 完整保留原始 Markdown。
- **原生桌面/开始菜单图标与免管理员开机自启：** 内置 6 分辨率（`16–256 px`）矢量 `.ico` 生成器 + Win32 COM `IShellLinkW` 快捷方式创建（`jotpill shortcut`，原生兼容 OneDrive 重定向桌面）+ `HKCU` 开机自启（`jotpill autostart on`）。
- **四套高定主题 + 零轮询 CLI 同步：** 随时热切换 **Obsidian**、**Frost**、**Nord**、**Rosé Pine**；所有 CLI 命令原子落盘并通过 `WM_APP + 1` 瞬时刷新界面。

---

## 实测内存、句柄与 CPU 占用

由自动化测试 `tests/test_win32_smoke.py` 通过 `K32GetProcessMemoryInfo` 与 `GetGuiResources` 在 **Windows 11 Build 26200 (x64, CPython 3.12.16)** 真实测量：

| 指标 | v0.1 (`--foreground`) | **v0.2 (`-OO` 守护进程 + 懒加载面板 + 两阶段回收)** |
| :--- | :---: | :---: |
| **启动折叠态（工作集 / 私有提交）** | 0.69 MB / 8.21 MB | **0.70 MB / 8.24 MB**（`18 GDI · 9 USER`） |
| **展开面板（DWM + GDI+ + EDIT）** | 14.63 MB / 8.94 MB | **16.32 MB / 9.52 MB**（复用 DIB 缓冲与字体） |
| **30 轮压测折叠后（工作集 / 私有提交）** | 2.09 MB / 8.98 MB | **0.94 MB / 9.14 MB**（工作集再降 **55%**） |
| **30 轮压测句柄增量（`GetGuiResources`）** | — | **`ΔGDI = -1`、`ΔUSER = -1`（零泄漏）** |
| **闲置 CPU 占用** | `0.0%` | **`0.0%`**（零后台轮询定时器） |

> **透明指标说明：** 表格同时报告 **活动工作集（Working Set，Windows 任务管理器「内存」列）** 与 **私有提交（Private Commit，含 CPython 3.12 解释器虚拟提交）**。每次折叠时，JotPill 立即销毁全部展开态 GDI/GDI+ 缓冲与字体句柄，并在 `250 ms` 一次性稳态定时器（触发即 `KillTimer`）中依次执行 `gc.collect()`、`ucrtbase._heapmin()` 与 `K32EmptyWorkingSet`。

随时在本机终端实时查验：

```powershell
jotpill mem
```

---

## 安装与启动

### 方式一：独立 Windows `.exe`（免安装 Python）

前往 [GitHub Releases](../../releases) 直接下载 `JotPill-windows-x64.exe`（由 `.github/workflows/release.yml` 自动构建，附带 `SHA256SUMS.txt` 校验）。

### 方式二：使用 `uv` 安装（推荐）

需要 **Python 3.10+**，**零第三方运行时依赖**：

```powershell
git clone https://github.com/your-org/jotpill.git
cd jotpill
uv tool install .
jotpill shortcut          # 自动生成多分辨率 .ico 并创建桌面与开始菜单快捷方式
```

### 方式三：使用 `pip` 安装

```powershell
git clone https://github.com/your-org/jotpill.git
cd jotpill
pip install .
jotpill shortcut
```

### 启动方式

- 双击桌面/开始菜单 **`JotPill`** 图标，或在终端执行 `jotpill` / `jotpillw`（以 `pythonw.exe -OO -m jotpill._daemon` 无黑框常驻后台）。若已运行，再次执行会直接切换展开/折叠。
- 免管理员开机自启：`jotpill autostart on`（或在右键菜单勾选 `开机自动启动`）。
- Linux / macOS：完整支持跨平台 Markdown CLI。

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
- [ ] 优化 GDI+ 渐变胶囊 @今天 #UI !2
- [ ] 发布 v0.2 独立安装包 #docs
- [x] 验证 30 轮零句柄泄漏 #性能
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
jotpill path
```

---

## 开发与测试

```powershell
uv sync --dev
uv run ruff check .
uv run ruff format --check .
uv run pytest -v -s
```

---

## 开源协议

MIT © 2026 JotPill Contributors，详见 [LICENSE](LICENSE)。
