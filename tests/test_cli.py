"""Tests for CLI commands isolated via JOTPILL_HOME."""

from __future__ import annotations

import pytest

from jotpill.cli import run_cli


@pytest.fixture
def isolated_home(tmp_path, monkeypatch):
    monkeypatch.setenv("JOTPILL_HOME", str(tmp_path))
    return tmp_path


def test_cli_full_workflow(isolated_home, capsys) -> None:
    # Empty list
    assert run_cli(["--plain", "ls"]) == 0
    out = capsys.readouterr().out
    assert "No tasks yet" in out

    # Add tasks
    assert run_cli(["--plain", "add", "修改论文实验表 #TGRS !1"]) == 0
    out = capsys.readouterr().out
    assert "Added #1" in out and "#TGRS" in out and "!1" in out

    assert run_cli(["--plain", "add", "Write", "unit", "tests", "#code", "!2"]) == 0
    assert "Added #2" in capsys.readouterr().out

    # List active / all / tag
    assert run_cli(["--plain", "ls"]) == 0
    out = capsys.readouterr().out
    assert "修改论文实验表" in out
    assert "Write unit tests" in out
    assert "2 pending · 0 done · 2 total" in out

    assert run_cli(["--plain", "list", "--tag", "TGRS"]) == 0
    out = capsys.readouterr().out
    assert "修改论文实验表" in out
    assert "Write unit tests" not in out

    # Done & undo
    assert run_cli(["--plain", "done", "1"]) == 0
    assert "Completed #1" in capsys.readouterr().out

    assert run_cli(["--plain", "ls", "--done"]) == 0
    assert "修改论文实验表" in capsys.readouterr().out

    assert run_cli(["--plain", "undo", "1"]) == 0
    assert "Reopened #1" in capsys.readouterr().out

    # Done + clear
    assert run_cli(["--plain", "done", "2"]) == 0
    capsys.readouterr()
    assert run_cli(["--plain", "clear"]) == 0
    assert "Cleared 1 completed" in capsys.readouterr().out

    # Remove remaining
    assert run_cli(["--plain", "rm", "1"]) == 0
    assert "Removed #1" in capsys.readouterr().out

    # Invalid index returns 1
    assert run_cli(["--plain", "done", "99"]) == 1
    assert "Error" in capsys.readouterr().err


def test_cli_theme_path_and_mem(isolated_home, capsys) -> None:
    assert run_cli(["theme", "--plain"]) == 0
    out = capsys.readouterr().out
    assert "* obsidian" in out
    assert "frost" in out and "nord" in out and "rosepine" in out

    assert run_cli(["--plain", "theme", "nord"]) == 0
    assert "Nord (nord)" in capsys.readouterr().out

    assert run_cli(["--plain", "theme", "invalid"]) == 2
    assert "unknown theme" in capsys.readouterr().err

    assert run_cli(["--plain", "path"]) == 0
    path_out = capsys.readouterr().out
    assert str(isolated_home) in path_out
    assert "todo.md" in path_out
    assert "config.ini" in path_out

    assert run_cli(["--plain", "mem"]) == 0
    mem_out = capsys.readouterr().out
    assert "JotPill GUI" in mem_out or "Windows" in mem_out
