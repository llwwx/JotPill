"""Subprocess & AST import-budget guard for the resident `_daemon` & GUI path."""

from __future__ import annotations

import ast
import os
import subprocess
import sys

BANNED_RESIDENT_MODULES = (
    "argparse",
    "json",
    "re",
    "pathlib",
    "typing",
    "dataclasses",
    "logging",
    "subprocess",
    "tkinter",
    "urllib",
    "configparser",
    "zlib",
    "winreg",
)

LAZY_ONLY_INTERNAL_MODULES = (
    "jotpill.cli",
    "jotpill.icon_gen",
    "jotpill.shortcut",
    "jotpill.autostart",
)

RESIDENT_FILES = (
    "__init__.py",
    "__main__.py",
    "_daemon.py",
    "themes.py",
    "config.py",
    "store.py",
    "ipc.py",
    "gdiplus_api.py",
    "win32_ui.py",
)


def test_resident_modules_never_import_banned_stdlib() -> None:
    """Verify importing `_daemon` and the resident GUI stack loads zero banned modules."""
    code = (
        "import sys\n"
        "preloaded = set(sys.modules)\n"
        "import jotpill\n"
        "import jotpill._daemon\n"
        "import jotpill.themes\n"
        "import jotpill.config\n"
        "import jotpill.store\n"
        "import jotpill.ipc\n"
        "import jotpill.__main__\n"
        "if sys.platform == 'win32':\n"
        "    import jotpill.gdiplus_api\n"
        "    import jotpill.win32_ui\n"
        "newly_loaded = set(sys.modules) - preloaded\n"
        f"banned = {BANNED_RESIDENT_MODULES!r}\n"
        f"lazy_only = {LAZY_ONLY_INTERNAL_MODULES!r}\n"
        "bad = [m for m in banned if m in newly_loaded]\n"
        "bad += [m for m in lazy_only if m in sys.modules]\n"
        "if bad:\n"
        "    raise SystemExit('BANNED_LOADED:' + ','.join(bad))\n"
        "print('OK:' + str(len(newly_loaded)))\n"
    )
    proc = subprocess.run(
        [sys.executable, "-OO", "-c", code],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, (
        f"Import budget failed: stdout={proc.stdout!r} stderr={proc.stderr!r}"
    )
    assert proc.stdout.strip().startswith("OK:")


def test_resident_source_ast_has_no_top_level_banned_imports() -> None:
    """Static AST guard ensuring no resident module imports any banned stdlib at top level."""
    pkg_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src", "jotpill"))
    banned_set = set(BANNED_RESIDENT_MODULES)
    for fname in RESIDENT_FILES:
        path = os.path.join(pkg_dir, fname)
        with open(path, encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename=fname)
        for node in tree.body:
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root = alias.name.split(".")[0]
                    assert root not in banned_set, f"{fname} has banned top-level import {root!r}"
            elif isinstance(node, ast.ImportFrom) and node.module:
                root = node.module.split(".")[0]
                assert root not in banned_set, f"{fname} has banned top-level import {root!r}"
