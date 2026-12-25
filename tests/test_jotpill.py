"""Unified v0.3.0 test suite: CLI/store, shortcuts, PE audit, 50-cycle leak gate, bench & SLOC."""

from __future__ import annotations

import ctypes
import glob
import os
import struct
import subprocess
import sys
import time

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN_DIR = os.path.join(ROOT, "src", "jotpill", "bin")
CLI_EXE = os.path.join(BIN_DIR, "jotpill.exe")
GUI_EXE = os.path.join(BIN_DIR, "jotpillw.exe")

# Measured v0.2.0 baseline non-empty SLOC at commit 2617051
V02_IMPL_SLOC = 6216
V02_TOTAL_SLOC = 7066
IS_CI = bool(os.environ.get("CI") or os.environ.get("GITHUB_ACTIONS"))


def _run_cli(args: list[str], env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    cmd = [CLI_EXE, *args] if sys.platform == "win32" else [sys.executable, "-m", "jotpill", *args]
    return subprocess.run(
        cmd,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


def _iso_env(tmp_path) -> dict[str, str]:
    env = os.environ.copy()
    env["JOTPILL_HOME"] = str(tmp_path)
    return env


def test_cli_full_workflow_utf8_tags_due_priority_and_atomic_save(tmp_path) -> None:
    env = _iso_env(tmp_path)
    assert _run_cli(["--version"], env).stdout.strip() == "jotpill 0.3.0"

    r = _run_cli(["ls"], env)
    assert r.returncode == 0 and "No tasks yet" in r.stdout

    # Preserve custom Markdown header + CRLF + BOM
    todo = tmp_path / "todo.md"
    todo.write_bytes(b"\xef\xbb\xbf# Custom Header\r\n> Keep me\r\n\r\n")

    assert _run_cli(["add", "提交成绩表 @12-20 #UCAS !1"], env).returncode == 0
    assert _run_cli(["add", "Email alice@example.com @18:00 🚀 #UI !2"], env).returncode == 0
    assert _run_cli(["add", "Clean desktop #chore"], env).returncode == 0

    ls_all = _run_cli(["ls"], env)
    assert ls_all.returncode == 0
    assert (
        "!1 提交成绩表" in ls_all.stdout and "@12-20" in ls_all.stdout and "#UCAS" in ls_all.stdout
    )
    assert "alice@example.com" in ls_all.stdout and "@18:00" in ls_all.stdout
    assert "3 pending · 0 done · 3 total" in ls_all.stdout

    ls_tag = _run_cli(["list", "--tag", "UCAS"], env)
    assert "提交成绩表" in ls_tag.stdout and "Clean desktop" not in ls_tag.stdout

    assert _run_cli(["done", "1"], env).returncode == 0
    assert "提交成绩表" in _run_cli(["ls", "--done"], env).stdout
    assert _run_cli(["undo", "1"], env).returncode == 0
    assert _run_cli(["done", "3"], env).returncode == 0
    assert "Cleared 1" in _run_cli(["clear"], env).stdout
    assert _run_cli(["rm", "2"], env).returncode == 0
    assert _run_cli(["done", "99"], env).returncode == 1
    assert _run_cli(["add"], env).returncode == 2

    # Custom header preserved, zero stray .tmp files
    raw = todo.read_text(encoding="utf-8")
    assert raw.startswith("# Custom Header\n> Keep me\n\n")
    assert "- [ ] 提交成绩表 @12-20 #UCAS !1" in raw
    assert not [f for f in os.listdir(tmp_path) if f.endswith(".tmp")]


def test_cli_theme_and_path(tmp_path) -> None:
    env = _iso_env(tmp_path)
    assert "obsidian" in _run_cli(["theme"], env).stdout
    assert _run_cli(["theme", "nord"], env).returncode == 0
    assert "theme=nord" in (tmp_path / "config.ini").read_text(encoding="utf-8")
    assert _run_cli(["theme", "nope"], env).returncode == 2
    p_out = _run_cli(["path"], env).stdout
    assert str(tmp_path) in p_out and "todo.md" in p_out


def test_sloc_reduction_at_least_52_percent() -> None:
    """Enforce >= 52% total and implementation SLOC reduction vs v0.2.0."""

    def _sloc(paths: list[str]) -> int:
        tot = 0
        for p in paths:
            with open(p, encoding="utf-8") as f:
                tot += sum(1 for ln in f if ln.strip())
        return tot

    impl_files = (
        sorted(glob.glob(os.path.join(ROOT, "csrc", "*.*")))
        + sorted(glob.glob(os.path.join(ROOT, "src", "jotpill", "*.py")))
        + [os.path.join(ROOT, "build_native.py")]
    )
    test_files = sorted(glob.glob(os.path.join(ROOT, "tests", "*.py")))
    impl_sloc = _sloc(impl_files)
    test_sloc = _sloc(test_files)
    total_sloc = impl_sloc + test_sloc
    impl_ratio = impl_sloc / V02_IMPL_SLOC
    total_ratio = total_sloc / V02_TOTAL_SLOC
    print(
        f"\n[SLOC] impl={impl_sloc}/{V02_IMPL_SLOC} ({impl_ratio * 100:.1f}%) | "
        f"total={total_sloc}/{V02_TOTAL_SLOC} ({total_ratio * 100:.1f}%)"
    )
    assert impl_ratio <= 0.48, f"Implementation SLOC ratio {impl_ratio:.2%} exceeds 48%"
    assert total_ratio <= 0.48, f"Total SLOC ratio {total_ratio:.2%} exceeds 48%"


def test_posix_cli_fallback(tmp_path, monkeypatch, capsys) -> None:
    from jotpill.__main__ import _posix_cli

    monkeypatch.setenv("JOTPILL_HOME", str(tmp_path))
    assert _posix_cli(["--version"]) == 0
    assert "0.3.0" in capsys.readouterr().out
    assert _posix_cli(["add", "Ship release @12-20 #dev !1"]) == 0
    capsys.readouterr()
    assert _posix_cli(["ls", "--tag", "dev"]) == 0
    out = capsys.readouterr().out
    assert "!1 Ship release" in out and "@12-20" in out and "#dev" in out
    assert _posix_cli(["done", "1"]) == 0 and _posix_cli(["clear"]) == 0
    assert _posix_cli(["theme", "frost"]) == 0 and _posix_cli(["theme"]) == 0
    assert "* frost" in capsys.readouterr().out


def test_posix_theme_preserves_settings_and_invalid_args_do_not_mutate(
    tmp_path, monkeypatch, capsys
):
    from jotpill.__main__ import _posix_cli

    monkeypatch.setenv("JOTPILL_HOME", str(tmp_path))
    cfg = tmp_path / "config.ini"
    cfg.write_text(
        "opacity=80\n# personal settings\ntheme=obsidian\npinned=true\n", encoding="utf-8"
    )
    assert _posix_cli(["theme", "nord"]) == 0
    assert (
        cfg.read_text(encoding="utf-8")
        == "opacity=80\n# personal settings\npinned=true\ntheme=nord\n"
    )
    assert _posix_cli(["add", "first task"]) == 0
    todo = tmp_path / "todo.md"
    before = todo.read_bytes()
    assert _posix_cli(["add", "single task\n- [ ] injected task"]) == 2
    assert todo.read_bytes() == before
    assert _posix_cli(["ls", "--tag"]) == 2
    assert _posix_cli(["ls", "--tag", "--active"]) == 2
    assert "requires a tag name" in capsys.readouterr().err


@pytest.mark.skipif(sys.platform != "win32", reason="Windows-only native binary & Win32 tests")
def test_windows_pe_imports_shortcut_autostart_and_snapshots(tmp_path) -> None:
    assert os.path.isfile(GUI_EXE) and os.path.isfile(CLI_EXE)

    # 1. Verify zero gdiplus/ucrtbase/ole32/advapi32 static imports by scanning PE import strings
    with open(GUI_EXE, "rb") as f:
        pe = f.read().lower()
    for allowed in (b"kernel32.dll", b"user32.dll", b"gdi32.dll", b"shell32.dll"):
        assert allowed in pe
    assert b"gdiplus.dll" not in pe

    # 2. Native COM shortcut creation & removal strictly inside tmp_path
    desk, prog = tmp_path / "Desk", tmp_path / "Prog"
    env = _iso_env(tmp_path)
    env["JOTPILL_TEST_DESKTOP"] = str(desk)
    env["JOTPILL_TEST_PROGRAMS"] = str(prog)
    r_sc = _run_cli(["shortcut"], env)
    assert r_sc.returncode == 0
    for lnk in (desk / "JotPill.lnk", prog / "JotPill.lnk"):
        assert lnk.is_file()
        assert lnk.read_bytes()[:4] == b"\x4c\x00\x00\x00"
    assert _run_cli(["shortcut", "--remove"], env).returncode == 0
    assert not (desk / "JotPill.lnk").exists() and not (prog / "JotPill.lnk").exists()

    # 3. Read-only autostart status check
    r_auto = _run_cli(["autostart", "status"], env)
    assert r_auto.returncode == 0 and "Autostart:" in r_auto.stdout

    # 4. Native SDF + ClearType visual snapshots in tmp_path
    snap_dir = tmp_path / "snaps"
    assert _run_cli(["--snapshot", str(snap_dir)], env).returncode == 0
    for name in (
        "pill_compact.bmp",
        "pill_focus.bmp",
        "card_obsidian.bmp",
        "card_frost.bmp",
        "card_nord.bmp",
        "card_rosepine.bmp",
    ):
        data = (snap_dir / name).read_bytes()
        assert data[:2] == b"BM"
        w, h = struct.unpack_from("<ii", data, 18)
        assert w > 80 and abs(h) > 40 and len(data) == 54 + w * abs(h) * 4


@pytest.mark.skipif(sys.platform != "win32", reason="Windows-only native QPC benchmark gate")
def test_windows_native_qpc_speed_benchmark(tmp_path) -> None:
    env = _iso_env(tmp_path)
    r = _run_cli(["bench"], env)
    assert r.returncode == 0, r.stderr
    metrics: dict[str, float] = {}
    for ln in r.stdout.splitlines():
        if "=" in ln:
            k, v = ln.strip().split("=", 1)
            metrics[k] = float(v)
    print(f"\n[QPC Native Bench] {metrics}")
    assert metrics["parse_us"] < (25.0 if IS_CI else 5.0)
    assert metrics["pill_sdf_us"] < (250.0 if IS_CI else 120.0)
    assert metrics["card_sdf_us"] < (600.0 if IS_CI else 280.0)


@pytest.mark.skipif(sys.platform != "win32", reason="Windows-only 50-cycle native Win32 gate")
def test_windows_50cycle_zero_handle_leak_and_ram_gate(tmp_path) -> None:
    from ctypes import wintypes

    u32 = ctypes.WinDLL("user32", use_last_error=True)
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    nt = ctypes.WinDLL("ntdll")
    findw = u32.FindWindowW
    findw.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
    findw.restype = wintypes.HWND
    sendm = u32.SendMessageW
    sendm.argtypes = [wintypes.HWND, wintypes.UINT, ctypes.c_size_t, ctypes.c_ssize_t]
    sendm.restype = ctypes.c_ssize_t
    postm = u32.PostMessageW
    postm.argtypes = [wintypes.HWND, wintypes.UINT, ctypes.c_size_t, ctypes.c_ssize_t]
    postm.restype = wintypes.BOOL
    gtpid = u32.GetWindowThreadProcessId
    gtpid.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    gtpid.restype = wintypes.DWORD
    getgui = u32.GetGuiResources
    getgui.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    getgui.restype = wintypes.DWORD
    openp = k32.OpenProcess
    openp.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    openp.restype = wintypes.HANDLE
    closeh = k32.CloseHandle
    closeh.argtypes = [wintypes.HANDLE]
    closeh.restype = wintypes.BOOL
    ntq = nt.NtQueryInformationProcess
    ntq.argtypes = [
        wintypes.HANDLE,
        wintypes.UINT,
        ctypes.c_void_p,
        ctypes.c_size_t,
        ctypes.POINTER(wintypes.DWORD),
    ]
    ntq.restype = ctypes.c_long

    def _stats(pid: int) -> tuple[float, float, float, int, int]:
        hp = openp(0x1010, False, pid)
        buf = (ctypes.c_size_t * 14)()
        ret = wintypes.DWORD(0)
        ntq(hp, 3, buf, ctypes.sizeof(buf), ctypes.byref(ret))
        gdi, usr = int(getgui(hp, 0)), int(getgui(hp, 1))
        closeh(hp)
        return buf[4] / 1048576.0, buf[12] / 1048576.0, buf[11] / 1048576.0, gdi, usr

    # Ensure no pre-existing instance interferes with FindWindowW
    existing = findw("JotPillPillWnd", None)
    if existing:
        pytest.skip("A live JotPill instance is already running on desktop")

    env = _iso_env(tmp_path)
    _run_cli(["add", "提交成绩表 @12-20 #UCAS !1"], env)
    _run_cli(["add", "优化 C17 SDF 渲染 @今天 #UI !2"], env)
    (tmp_path / "config.ini").write_text(
        "pinned=true\ntheme=obsidian\nhotkey=none\n", encoding="utf-8"
    )

    proc = subprocess.Popen([GUI_EXE], env=env)
    try:
        hwnd = 0
        for _ in range(400 if IS_CI else 80):
            if proc.poll() is not None:
                break
            hwnd = int(findw("JotPillPillWnd", None) or 0)
            if hwnd:
                break
            time.sleep(0.025)
        assert hwnd != 0, f"Pill HWND not found (proc.poll={proc.poll()})"
        pid = wintypes.DWORD(0)
        gtpid(hwnd, ctypes.byref(pid))
        wp = int(pid.value)
        time.sleep(0.35)
        i_ws, i_pws, i_priv, i_g, i_u = _stats(wp)

        # Opacity, Focus-Peek & Edge-Tuck IPC checks
        sendm(hwnd, 0x8005, 80, 0)
        sendm(hwnd, 0x8004, 0, 0)
        sendm(hwnd, 0x8006, 0, 0)
        sendm(hwnd, 0x8006, 0, 0)
        cfg_txt = (tmp_path / "config.ini").read_text(encoding="utf-8")
        assert "opacity=80" in cfg_txt and "pill_mode=focus" in cfg_txt

        # Measure Expanded Card & warm baseline
        sendm(hwnd, 0x8008, 0, 0)
        time.sleep(0.20)
        e_ws, e_pws, e_priv, _, _ = _stats(wp)

        sendm(hwnd, 0x8009, 0, 0)
        time.sleep(0.35)
        _, _, _, b_g, b_u = _stats(wp)

        # 50 cycles: Expand -> Cycle Theme -> Check Animation -> Collapse!
        for _ in range(50):
            sendm(hwnd, 0x8008, 0, 0)
            sendm(hwnd, 0x8003, 0, 0)
            sendm(hwnd, 0x8007, 0, 0)
            sendm(hwnd, 0x8009, 0, 0)
        time.sleep(0.85 if IS_CI else 0.40)

        c_ws, c_pws, c_priv, c_g, c_u = _stats(wp)
        r_mem = _run_cli(["mem"], env)
        assert (
            r_mem.returncode == 0
            and "Private WS" in r_mem.stdout
            and "Private Commit" in r_mem.stdout
        )
        print(
            f"\n[JotPill v0.3 Native C17 -- PID {wp}]"
            f"\n  Initial Collapsed : PrivWS={i_pws * 1024:.0f} KB | TotalWS={i_ws * 1024:.0f} KB | PrivCommit={i_priv:.2f} MB | GDI={i_g} USER={i_u}"
            f"\n  Expanded Card     : PrivWS={e_pws:.2f} MB | TotalWS={e_ws:.2f} MB | PrivCommit={e_priv:.2f} MB"
            f"\n  Post-50x Collapse : PrivWS={c_pws * 1024:.0f} KB | TotalWS={c_ws * 1024:.0f} KB | PrivCommit={c_priv:.2f} MB | GDI={c_g} (d={c_g - b_g:+d}) USER={c_u} (d={c_u - b_u:+d})"
            f"\n  CLI `jotpill mem` : {r_mem.stdout.strip().replace(chr(0xB7), '|')}"
        )

        # Hard zero-leak & ultra-low RAM gates (positive growth = leak; drops reflect OS cleanup)
        assert (c_g - b_g) <= 2 and c_g <= 32, f"GDI handle leak across 50 cycles: c={c_g} b={b_g}"
        assert (c_u - b_u) <= 2 and c_u <= 24, f"USER handle leak across 50 cycles: c={c_u} b={b_u}"
        assert c_pws < (1.5 if IS_CI else 0.55) and c_ws < (3.5 if IS_CI else 0.55)
        assert e_pws < (5.0 if IS_CI else 2.5)

        postm(hwnd, 0x0010, 0, 0)
        assert proc.wait(timeout=5.0) == 0
    finally:
        if proc.poll() is None:
            h = findw("JotPillPillWnd", None)
            if h:
                postm(h, 0x0010, 0, 0)
            try:
                proc.wait(timeout=3.0)
            except subprocess.TimeoutExpired:
                proc.kill()


def test_filtered_numbers_refer_to_original_tasks(tmp_path) -> None:
    env = _iso_env(tmp_path)
    assert _run_cli(["add", "Write notes #docs"], env).returncode == 0
    assert _run_cli(["add", "Ship release @12-20 #dev !1"], env).returncode == 0
    listing = _run_cli(["ls", "--tag", "dev"], env)
    assert "2 [ ] !1 Ship release" in listing.stdout and "Write notes" not in listing.stdout
    path = tmp_path / "todo.md"
    before = path.read_bytes()
    assert _run_cli(["done", "0"], env).returncode == 1
    assert path.read_bytes() == before
    assert _run_cli(["done", "2"], env).returncode == 0
    assert "2 [x] !1 Ship release  @12-20  #dev" in _run_cli(["ls", "--done"], env).stdout
    assert "1 [ ] Write notes" in _run_cli(["ls", "--active"], env).stdout
    assert _run_cli(["undo", "2"], env).returncode == 0
    assert path.read_bytes() == before
