"""Thin dispatcher: Windows -> native C17 binaries; POSIX -> zero-dep Markdown CLI."""

from __future__ import annotations

import os
import subprocess
import sys

from . import __version__

THEMES = ("obsidian", "frost", "nord", "rosepine")


def _find_native_exe(name: str) -> str | None:
    here = os.path.dirname(os.path.abspath(__file__))
    base = os.environ.get("JOTPILL_HOME") or os.path.join(
        os.environ.get("APPDATA") or os.path.expanduser("~"), "jotpill"
    )
    for p in (os.path.join(here, "bin", name), os.path.join(base, "bin", name)):
        if os.path.isfile(p):
            return p
    return None


def main_gui() -> int:
    if sys.platform != "win32":
        sys.stderr.write("JotPill desktop capsule requires Windows. Use `jotpill ls` / `add`.\n")
        return 1
    exe = _find_native_exe("jotpillw.exe")
    if not exe:
        sys.stderr.write("Native jotpillw.exe not built. Run `python build_native.py`.\n")
        return 1
    subprocess.Popen([exe], creationflags=0x08000208, close_fds=True)
    return 0


def _data_dir() -> str:
    if ov := os.environ.get("JOTPILL_HOME", "").strip():
        return ov
    xdg = os.environ.get("XDG_CONFIG_HOME")
    return (
        os.path.join(xdg, "jotpill")
        if xdg
        else os.path.join(os.path.expanduser("~"), ".config", "jotpill")
    )


def _parse_meta(raw: str) -> tuple[str, list[str], str, int]:
    parts, tags, due, prio = [], [], "", 0
    for tok in raw.strip().split():
        low = tok.lower()
        if low in ("!1", "!high"):
            prio = 1
        elif low in ("!2", "!med", "!medium"):
            prio = prio or 2
        elif tok.startswith("#") and tok[1:].strip("#"):
            if all(t.lower() != tok[1:].lower() for t in tags):
                tags.append(tok[1:])
        elif tok.startswith("@") and tok[1:].strip("@"):
            due = tok[1:]
        else:
            parts.append(tok)
    return (" ".join(parts).strip() or raw.strip()), tags, due, prio


def _load_md(path: str) -> tuple[str, list[tuple[bool, str]]]:
    if not os.path.isfile(path):
        return "# JotPill\n\n", []
    with open(path, encoding="utf-8-sig") as f:
        lines = f.read().splitlines()
    hdr, items, in_body = [], [], False
    for ln in lines:
        s = ln.lstrip()
        if (
            len(s) >= 6
            and s[0] in "-*"
            and s[1:3] == " ["
            and s[3] in " xX"
            and s[4:6] == "] "
            and s[6:].strip()
        ):
            in_body = True
            items.append((s[3] != " ", s[6:].strip()))
        elif not in_body:
            hdr.append(ln)
    while hdr and not hdr[-1].strip():
        hdr.pop()
    return ("\n".join(hdr) + "\n\n") if hdr else "", items


def _save_md(path: str, hdr: str, items: list[tuple[bool, str]]) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    body = "\n".join(f"- [{'x' if d else ' '}] {r}" for d, r in items)
    txt = f"{hdr}{body}\n" if body else (hdr or "# JotPill\n\n")
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(txt)
    os.replace(tmp, path)


def _posix_cli(args: list[str]) -> int:
    args = [a for a in args if a != "--plain"]
    cmd, d = (args[0].lower() if args else "ls"), _data_dir()
    todo_p, cfg_p = os.path.join(d, "todo.md"), os.path.join(d, "config.ini")
    if cmd in ("-v", "--version"):
        print(f"jotpill {__version__}")
        return 0
    if cmd in ("-h", "--help"):
        print("jotpill — commands: add, ls, done, undo, rm, clear, theme, path")
        return 0
    if cmd == "path":
        print(f"data:   {d}\ntodo:   {todo_p}\nconfig: {cfg_p}")
        return 0
    if cmd == "theme":
        cur, lines = "obsidian", []
        if os.path.isfile(cfg_p):
            with open(cfg_p, encoding="utf-8-sig") as f:
                lines = f.read().splitlines()
            for ln in lines:
                if ln.strip().lower().startswith("theme="):
                    cur = ln.split("=", 1)[1].strip().lower()
        if len(args) < 2:
            print("\n".join(f"{'*' if t == cur else ' '} {t}" for t in THEMES))
            return 0
        tgt = args[1].lower()
        if tgt not in THEMES:
            print(f"Error: unknown theme '{tgt}'", file=sys.stderr)
            return 2
        os.makedirs(d, exist_ok=True)
        tmp = f"{cfg_p}.{os.getpid()}.tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            kept = [ln for ln in lines if not ln.strip().lower().startswith("theme=")]
            f.write("\n".join([*kept, f"theme={tgt}"]) + "\n")
        os.replace(tmp, cfg_p)
        print(f"Theme set to {tgt}")
        return 0
    hdr, items = _load_md(todo_p)
    if cmd == "add":
        raw = " ".join(args[1:]).strip()
        if not raw or raw.splitlines() != [raw]:
            print("Error: task text must be non-empty and fit on one line.", file=sys.stderr)
            return 2
        items.append((False, raw))
        _save_md(todo_p, hdr, items)
        print(f"Added #{len(items)}: [ ] {raw}")
        return 0
    if cmd in ("ls", "list"):
        if "--tag" in args and (
            args[-1] == "--tag" or args[args.index("--tag") + 1].startswith("--")
        ):
            print("Error: --tag requires a tag name.", file=sys.stderr)
            return 2
        mode = "active" if "--active" in args else ("done" if "--done" in args else "all")
        tag = (
            args[args.index("--tag") + 1].lstrip("#").lower()
            if "--tag" in args and args.index("--tag") + 1 < len(args)
            else None
        )
        shown = 0
        for idx, (done, raw) in enumerate(items, 1):
            title, tags, due, prio = _parse_meta(raw)
            if (mode == "active" and done) or (mode == "done" and not done):
                continue
            if tag and all(t.lower() != tag for t in tags):
                continue
            pr = " !1" if prio == 1 else (" !2" if prio == 2 else "")
            meta = (f"  @{due}" if due else "") + "".join(f"  #{t}" for t in tags)
            print(f"{idx} [{'x' if done else ' '}]{pr} {title}{meta}")
            shown += 1
        if not shown:
            print("No tasks yet." if not items else "No matching tasks.")
        else:
            dn = sum(1 for d_, _ in items if d_)
            print(f"\n{len(items) - dn} pending · {dn} done · {len(items)} total")
        return 0
    if cmd in ("done", "undo", "rm"):
        try:
            idx = int(args[1])
            if not (1 <= idx <= len(items)):
                raise ValueError
        except (IndexError, ValueError):
            print("Error: task index out of range.", file=sys.stderr)
            return 1
        title = _parse_meta(items[idx - 1][1])[0]
        if cmd == "rm":
            items.pop(idx - 1)
        else:
            items[idx - 1] = (cmd == "done", items[idx - 1][1])
        _save_md(todo_p, hdr, items)
        verb = {"rm": "Removed", "done": "Completed", "undo": "Reopened"}[cmd]
        print(f"{verb} #{idx}: {title}")
        return 0
    if cmd == "clear":
        rem = [it for it in items if not it[0]]
        if n := len(items) - len(rem):
            _save_md(todo_p, hdr, rem)
        print(f"Cleared {n} completed task(s).")
        return 0
    print(f"Error: unknown command '{cmd}'.", file=sys.stderr)
    return 2


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else list(argv)
    if sys.platform == "win32":
        if not args:
            return main_gui()
        exe = _find_native_exe("jotpill.exe")
        if not exe:
            sys.stderr.write("Native jotpill.exe not built. Run `python build_native.py`.\n")
            return 1
        return subprocess.run([exe, *args], check=False).returncode
    return _posix_cli(args)


if __name__ == "__main__":
    raise SystemExit(main())
