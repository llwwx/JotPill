"""Cross-platform terminal CLI for JotPill (lazily imported for subcommands only)."""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .config import get_config_path, get_data_dir, get_todo_path, load_config, save_config
from .ipc import get_gui_resources, get_process_memory_bytes, get_running_pid, notify_reload
from .store import (
    PRIORITY_HIGH,
    PRIORITY_MED,
    Task,
    add_task,
    clear_completed,
    count_stats,
    load_tasks,
    remove_task,
    set_task_done,
)
from .themes import THEME_ORDER, THEMES, hex_rgb


def _use_color(plain: bool = False) -> bool:
    if plain:
        return False
    return bool(getattr(sys.stdout, "isatty", lambda: False)())


def _c(text: str, code: str, color: bool) -> str:
    if not color:
        return text
    return f"\x1b[{code}m{text}\x1b[0m"


def _format_task_row(index: int, task: Task, color: bool) -> str:
    idx_s = _c(f"{index:>2}", "90", color)
    check = _c("[x]", "32", color) if task.done else _c("[ ]", "36", color)

    prio_s = ""
    if task.priority == PRIORITY_HIGH:
        prio_s = _c(" !1", "1;31", color)
    elif task.priority == PRIORITY_MED:
        prio_s = _c(" !2", "33", color)

    title_s = _c(task.title, "90;9", color) if task.done else task.title

    meta_parts: list[str] = []
    if task.due:
        meta_parts.append(_c(f"@{task.due}", "33", color))
    if task.tags:
        meta_parts.extend(_c(f"#{t}", "35", color) for t in task.tags)
    meta_s = f"  {' '.join(meta_parts)}" if meta_parts else ""

    return f"{idx_s} {check}{prio_s} {title_s}{meta_s}"


def _cmd_add(args: argparse.Namespace) -> int:
    raw = " ".join(args.text).strip()
    if not raw:
        print("Error: task text cannot be empty.", file=sys.stderr)
        return 2
    task, idx = add_task(raw)
    synced = notify_reload()
    color = _use_color(args.plain)
    sync_note = _c(" (synced to GUI)", "90", color) if synced else ""
    print(f"{_c('Added', '32', color)} #{idx}: {_format_task_row(idx, task, color)}{sync_note}")
    return 0


def _cmd_ls(args: argparse.Namespace) -> int:
    tasks = load_tasks()
    color = _use_color(args.plain)
    total, pending, done = count_stats(tasks)

    tag_filter = args.tag.strip().lstrip("#").lower() if args.tag else None
    mode = "all"
    if args.active:
        mode = "active"
    elif args.done:
        mode = "done"

    rows: list[tuple[int, Task]] = []
    for idx, task in enumerate(tasks, start=1):
        if mode == "active" and task.done:
            continue
        if mode == "done" and not task.done:
            continue
        if tag_filter and not any(t.lower() == tag_filter for t in task.tags):
            continue
        rows.append((idx, task))

    if not rows:
        if total == 0:
            print(
                _c(
                    'No tasks yet. Add one with: jotpill add "Write release notes @today #work !1"',
                    "90",
                    color,
                )
            )
        else:
            print(_c("No matching tasks.", "90", color))
        return 0

    for idx, task in rows:
        print(_format_task_row(idx, task, color))

    summary = f"{pending} pending · {done} done · {total} total"
    print(_c(f"\n{summary}", "90", color))
    return 0


def _cmd_done(args: argparse.Namespace, mark_done: bool) -> int:
    try:
        task = set_task_done(args.index, mark_done)
    except IndexError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    notify_reload()
    color = _use_color(args.plain)
    verb = "Completed" if mark_done else "Reopened"
    print(f"{_c(verb, '32' if mark_done else '36', color)} #{args.index}: {task.title}")
    return 0


def _cmd_rm(args: argparse.Namespace) -> int:
    try:
        removed = remove_task(args.index)
    except IndexError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    notify_reload()
    color = _use_color(args.plain)
    print(f"{_c('Removed', '31', color)} #{args.index}: {removed.title}")
    return 0


def _cmd_clear(args: argparse.Namespace) -> int:
    removed = clear_completed()
    if removed > 0:
        notify_reload()
    color = _use_color(args.plain)
    print(f"{_c('Cleared', '32', color)} {removed} completed task(s).")
    return 0


def _cmd_theme(args: argparse.Namespace) -> int:
    cfg = load_config()
    color = _use_color(args.plain)
    if not args.name:
        for key in THEME_ORDER:
            th = THEMES[key]
            marker = _c("*", "32", color) if key == cfg.theme else " "
            print(
                f"{marker} {key:<10} {th.label:<12} bg={hex_rgb(th.bg)} accent={hex_rgb(th.accent)}"
            )
        return 0

    target = args.name.strip().lower()
    if target not in THEMES:
        choices = ", ".join(THEME_ORDER)
        print(f"Error: unknown theme '{args.name}'. Available: {choices}", file=sys.stderr)
        return 2
    cfg.theme = target
    save_config(cfg)
    synced = notify_reload()
    th = THEMES[target]
    sync_note = " (synced to GUI)" if synced else ""
    print(f"Theme set to {th.label} ({th.name}){sync_note}")
    return 0


def _cmd_mem(args: argparse.Namespace) -> int:
    if sys.platform != "win32":
        print("Live GUI memory inspection is available on Windows.")
        return 0
    pid = get_running_pid()
    if pid is None:
        print("JotPill GUI is not currently running.")
        return 0
    mem = get_process_memory_bytes(pid)
    if mem is None:
        print(f"JotPill GUI (PID {pid}) is running, but memory counters could not be read.")
        return 1
    ws_bytes, priv_bytes = mem
    ws_mb = ws_bytes / (1024 * 1024)
    priv_mb = priv_bytes / (1024 * 1024)
    print(f"JotPill GUI (PID {pid})")
    print(f"  Working Set:    {ws_mb:.2f} MB ({ws_bytes:,} bytes)")
    print(f"  Private Commit: {priv_mb:.2f} MB ({priv_bytes:,} bytes)")
    gui_res = get_gui_resources(pid)
    if gui_res is not None:
        print(f"  GDI / USER:     {gui_res[0]} GDI handles · {gui_res[1]} USER handles")
    return 0


def _cmd_shortcut(args: argparse.Namespace) -> int:
    if sys.platform != "win32":
        print("Desktop & Start Menu shortcuts are only supported on Windows.")
        return 0
    from .shortcut import install_shortcuts, remove_shortcuts

    if args.remove:
        removed = remove_shortcuts()
        if removed:
            for p in removed:
                print(f"Removed: {p}")
        else:
            print("No JotPill shortcuts found to remove.")
        return 0

    ico_path, desk_lnk, prog_lnk = install_shortcuts()
    notify_reload()
    print(f"Icon:       {ico_path}")
    print(f"Desktop:    {desk_lnk}")
    print(f"Start Menu: {prog_lnk}")
    return 0


def _cmd_autostart(args: argparse.Namespace) -> int:
    if sys.platform != "win32":
        print("Windows Run autostart is only supported on Windows.")
        return 0
    from .autostart import get_autostart_command, set_autostart

    action = (args.action or "status").lower()
    if action == "status":
        cmd = get_autostart_command()
        if cmd:
            print(f"Autostart: enabled ({cmd})")
        else:
            print("Autostart: disabled")
        return 0
    if action == "on":
        cmd = set_autostart(True)
        print(f"Autostart enabled: {cmd}")
        return 0
    if action == "off":
        set_autostart(False)
        print("Autostart disabled.")
        return 0
    print(f"Error: invalid autostart action '{action}' (use on | off | status).", file=sys.stderr)
    return 2


def _cmd_path(args: argparse.Namespace) -> int:
    print(f"data:   {get_data_dir()}")
    print(f"todo:   {get_todo_path()}")
    print(f"config: {get_config_path()}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--plain",
        action="store_true",
        default=argparse.SUPPRESS,
        help="Disable ANSI color output.",
    )

    parser = argparse.ArgumentParser(
        prog="jotpill",
        description="JotPill — ultra-low-memory floating todo capsule & Markdown CLI.",
    )
    parser.add_argument(
        "-v",
        "--version",
        action="version",
        version=f"jotpill {__version__}",
    )
    parser.add_argument(
        "--plain",
        action="store_true",
        default=False,
        help="Disable ANSI color output.",
    )
    sub = parser.add_subparsers(dest="command")

    p_add = sub.add_parser(
        "add",
        parents=[common],
        help="Add a new task (supports #tags, @due, and !1/!2 priority)",
    )
    p_add.add_argument("text", nargs="+", help="Task content")

    for alias in ("ls", "list"):
        p_ls = sub.add_parser(alias, parents=[common], help="List tasks")
        grp = p_ls.add_mutually_exclusive_group()
        grp.add_argument("--all", action="store_true", help="Show all tasks (default)")
        grp.add_argument("--active", action="store_true", help="Show active tasks only")
        grp.add_argument("--done", action="store_true", help="Show completed tasks only")
        p_ls.add_argument("--tag", default=None, help="Filter by #tag")

    p_done = sub.add_parser("done", parents=[common], help="Mark task #N as completed")
    p_done.add_argument("index", type=int, help="1-based task index")

    p_undo = sub.add_parser("undo", parents=[common], help="Mark task #N as active")
    p_undo.add_argument("index", type=int, help="1-based task index")

    p_rm = sub.add_parser("rm", parents=[common], help="Delete task #N")
    p_rm.add_argument("index", type=int, help="1-based task index")

    sub.add_parser("clear", parents=[common], help="Remove all completed tasks")

    p_theme = sub.add_parser("theme", parents=[common], help="List or switch active theme")
    p_theme.add_argument(
        "name", nargs="?", default=None, help="Theme name: obsidian, frost, nord, rosepine"
    )

    p_sc = sub.add_parser(
        "shortcut", parents=[common], help="Create or remove Desktop & Start Menu shortcuts"
    )
    p_sc.add_argument("--remove", action="store_true", help="Remove existing shortcuts")

    p_auto = sub.add_parser(
        "autostart", parents=[common], help="Configure Windows logon autostart (on | off | status)"
    )
    p_auto.add_argument("action", nargs="?", default="status", choices=("on", "off", "status"))

    sub.add_parser("mem", parents=[common], help="Inspect running JotPill GUI memory & GDI handles")
    sub.add_parser("path", parents=[common], help="Print todo.md and config.ini paths")
    return parser


def run_cli(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    cmd = args.command
    if cmd == "add":
        return _cmd_add(args)
    if cmd in ("ls", "list"):
        return _cmd_ls(args)
    if cmd == "done":
        return _cmd_done(args, True)
    if cmd == "undo":
        return _cmd_done(args, False)
    if cmd == "rm":
        return _cmd_rm(args)
    if cmd == "clear":
        return _cmd_clear(args)
    if cmd == "theme":
        return _cmd_theme(args)
    if cmd == "shortcut":
        return _cmd_shortcut(args)
    if cmd == "autostart":
        return _cmd_autostart(args)
    if cmd == "mem":
        return _cmd_mem(args)
    if cmd == "path":
        return _cmd_path(args)
    parser.print_help()
    return 0
