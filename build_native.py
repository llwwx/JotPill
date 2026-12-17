"""Build native x64 JotPill binaries (`jotpillw.exe` & `jotpill.exe`) from `csrc/jotpill.c`."""

from __future__ import annotations

import os
import shutil
import struct
import subprocess
import sys
import zlib

ROOT = os.path.dirname(os.path.abspath(__file__))
CSRC = os.path.join(ROOT, "csrc", "jotpill.c")
ICO = os.path.join(ROOT, "assets", "jotpill.ico")
MANIFEST = os.path.join(ROOT, "csrc", "jotpill.manifest")
OUT_DIR = os.path.join(ROOT, "src", "jotpill", "bin")
LIBS = ("kernel32.lib", "user32.lib", "gdi32.lib", "shell32.lib")


def _png_to_dib_icon(png_data: bytes) -> bytes:
    """Decode filter-0 32bpp RGBA PNG into uncompressed 32bpp DIB icon (avoids WIC load)."""
    pos, w, h, idat = 8, 0, 0, bytearray()
    while pos + 8 <= len(png_data):
        length, tag = struct.unpack_from(">I4s", png_data, pos)
        payload = png_data[pos + 8 : pos + 8 + length]
        if tag == b"IHDR":
            w, h = struct.unpack_from(">II", payload, 0)
        elif tag == b"IDAT":
            idat.extend(payload)
        elif tag == b"IEND":
            break
        pos += 12 + length
    raw, stride = zlib.decompress(bytes(idat)), w * 4 + 1
    hdr = struct.pack("<IIIHHIIIIII", 40, w, h * 2, 1, 32, 0, w * h * 4, 0, 0, 0, 0)
    xor_buf = bytearray()
    for y in range(h - 1, -1, -1):
        row = raw[y * stride + 1 : (y + 1) * stride]
        for x in range(0, w * 4, 4):
            xor_buf.extend((row[x + 2], row[x + 1], row[x], row[x + 3]))
    return hdr + bytes(xor_buf) + (b"\x00" * (((w + 31) // 32) * 4 * h))


def build_res_file(res_path: str) -> str:
    """Compile `assets/jotpill.ico` (DIB for 16..48px, PNG for 64/256px) + manifest into `.res`."""
    with open(ICO, "rb") as f:
        ico = f.read()
    with open(MANIFEST, "rb") as f:
        manifest = f.read()
    _, _, cnt = struct.unpack_from("<HHH", ico, 0)

    def _entry(rt_id: int, name_id: int, data: bytes) -> bytes:
        hdr = struct.pack(
            "<IIHHHHIHHII", len(data), 32, 0xFFFF, rt_id, 0xFFFF, name_id, 0, 0x0030, 0x0409, 0, 0
        )
        return hdr + data + (b"\x00" * ((4 - (len(data) % 4)) % 4))

    res = bytearray(struct.pack("<IIHHHHIHHII", 0, 32, 0xFFFF, 0, 0xFFFF, 0, 0, 0, 0, 0, 0))
    grp = bytearray(struct.pack("<HHH", 0, 1, cnt))
    for i in range(cnt):
        w, h, cc, r2, pl, bpp, sz, off = struct.unpack_from("<BBBBHHII", ico, 6 + i * 16)
        frame = ico[off : off + sz]
        if w != 0 and w <= 48 and frame.startswith(b"\x89PNG"):
            frame = _png_to_dib_icon(frame)
        res.extend(_entry(3, i + 1, frame))
        grp.extend(struct.pack("<BBBBHHIH", w, h, cc, r2, pl, bpp, len(frame), i + 1))
    res.extend(_entry(14, 1, bytes(grp)))
    res.extend(_entry(24, 1, manifest))
    with open(res_path, "wb") as f:
        f.write(res)
    return res_path


def _find_mingw() -> tuple[str, str] | None:
    dirs = [
        r"C:\msys64\mingw64\bin",
        r"C:\ProgramData\Chocolatey\lib\mingw\tools\install\mingw64\bin",
    ]
    if g := shutil.which("gcc"):
        dirs.insert(0, os.path.dirname(g))
    for d in dirs:
        gcc, wr = os.path.join(d, "gcc.exe"), os.path.join(d, "windres.exe")
        if os.path.isfile(gcc) and os.path.isfile(wr):
            return gcc, wr
    return None


def _find_clang_lld() -> tuple[str, str, str] | None:
    m = r"D:\Program Files\Matlab"
    cands = [
        (
            rf"{m}\toolbox\sldrt\clang\win64\clang.exe",
            rf"{m}\toolbox\sldrt\clang\win64\lld.exe",
            rf"{m}\sys\lcc64\lcc64\lib64",
        ),
        (shutil.which("clang") or "", shutil.which("lld") or shutil.which("lld-link") or "", ""),
    ]
    for clang, lld, libdir in cands:
        if clang and os.path.isfile(clang) and lld and os.path.isfile(lld):
            return clang, lld, libdir
    return None


def _find_msvc_vcvars() -> str | None:
    vswhere = r"C:\Program Files (x86)\Microsoft Visual Studio\Installer\vswhere.exe"
    if not os.path.isfile(vswhere):
        return None
    req = "Microsoft.VisualStudio.Component.VC.Tools.x86.x64"
    for extra in ([], ["-prerelease"]):
        try:
            out = subprocess.check_output(
                [
                    vswhere,
                    "-latest",
                    "-products",
                    "*",
                    *extra,
                    "-requires",
                    req,
                    "-property",
                    "installationPath",
                ],
                text=True,
            ).strip()
        except Exception:
            continue
        cand = os.path.join(out, "VC", "Auxiliary", "Build", "vcvars64.bat")
        if out and os.path.isfile(cand):
            return cand
    return None


def _run(cmd: list[str] | str, env: dict[str, str] | None = None) -> None:
    proc = subprocess.run(cmd, env=env, capture_output=True, text=True)
    if proc.returncode != 0:
        if os.environ.get("GITHUB_ACTIONS") == "true":
            lines = [
                ln.strip() for ln in f"{proc.stdout}\n{proc.stderr}".splitlines() if ln.strip()
            ]
            for ln in lines[:25]:
                print(f"::error::{ln}", flush=True)
        raise RuntimeError(f"Build failed ({proc.returncode}): {cmd}\n{proc.stdout}\n{proc.stderr}")


def build_all(out_dir: str = OUT_DIR, compiler: str = "auto") -> tuple[str, str]:
    """Compile `jotpillw.exe` (WINDOWS) and `jotpill.exe` (CONSOLE)."""
    if sys.platform != "win32":
        raise RuntimeError("Native Win32 build requires Windows")
    os.makedirs(out_dir, exist_ok=True)
    res_path = build_res_file(os.path.join(out_dir, "_jotpill.res"))
    targets = (
        (os.path.join(out_dir, "jotpillw.exe"), "WINDOWS", "WinMainCRTStartup", True),
        (os.path.join(out_dir, "jotpill.exe"), "CONSOLE", "mainCRTStartup", False),
    )
    try:
        if compiler in ("auto", "gcc") and (mingw := _find_mingw()):
            gcc, windres = mingw
            env = os.environ.copy()
            env["PATH"] = f"{os.path.dirname(gcc)};{env.get('PATH', '')}"
            res_obj = os.path.join(out_dir, "_jotpill_res.o")
            _run([windres, "-i", res_path, "-J", "res", "-o", res_obj, "-O", "coff"], env=env)
            gflags = [
                "-std=c17",
                "-O2",
                "-s",
                "-nostdlib",
                "-fno-builtin",
                "-fno-math-errno",
                "-fno-stack-protector",
                "-mno-stack-arg-probe",
                "-fno-asynchronous-unwind-tables",
                "-fno-tree-loop-distribute-patterns",
                "-fno-ident",
                "-ffunction-sections",
                "-fdata-sections",
                "-Wl,--gc-sections",
                "-Xlinker",
                "--stack",
                "-Xlinker",
                "131072,16384",
            ]
            glibs = ["-lkernel32", "-luser32", "-lgdi32", "-lshell32"]
            try:
                for exe, _, entry, is_gui in targets:
                    sub = ["-mwindows", "-DJOTPILL_GUI_SUBSYSTEM"] if is_gui else ["-mconsole"]
                    _run(
                        [
                            gcc,
                            *gflags,
                            *sub,
                            f"-Wl,--entry={entry}",
                            CSRC,
                            res_obj,
                            *glibs,
                            "-o",
                            exe,
                        ],
                        env=env,
                    )
            finally:
                if os.path.isfile(res_obj):
                    os.remove(res_obj)
            return targets[0][0], targets[1][0]

        if compiler in ("auto", "clang") and (ci := _find_clang_lld()):
            clang, lld, libdir = ci
            flv = ["-flavor", "link"] if os.path.basename(lld).lower() == "lld.exe" else []
            libs = [os.path.join(libdir, lb) if libdir else lb for lb in LIBS]
            cflags = [
                "-target",
                "x86_64-pc-windows-msvc",
                "-std=c17",
                "-O2",
                "-DNDEBUG",
                "-fno-math-errno",
                "-fno-stack-protector",
                "-mno-stack-arg-probe",
                "-ffunction-sections",
                "-fdata-sections",
            ]
            lflags = ["/NOLOGO", "/NODEFAULTLIB", "/OPT:REF", "/OPT:ICF", "/STACK:131072,16384"]
            for exe, sub, entry, is_gui in targets:
                obj = exe + ".obj"
                mac = ["-DJOTPILL_GUI_SUBSYSTEM"] if is_gui else []
                _run([clang, *cflags, *mac, "-c", CSRC, "-o", obj])
                _run(
                    [
                        lld,
                        *flv,
                        *lflags,
                        f"/SUBSYSTEM:{sub}",
                        f"/ENTRY:{entry}",
                        obj,
                        res_path,
                        *libs,
                        f"/OUT:{exe}",
                    ]
                )
                if os.path.isfile(obj):
                    os.remove(obj)
            return targets[0][0], targets[1][0]

        if compiler in ("auto", "msvc") and (shutil.which("cl") or (vcvars := _find_msvc_vcvars())):
            vcvars = _find_msvc_vcvars()
            bat = os.path.join(out_dir, "_build_msvc.cmd")
            lines = ["@echo off"]
            if vcvars and not shutil.which("cl"):
                lines.append(f'call "{vcvars}" >nul || exit /b 1')
            for exe, sub, entry, is_gui in targets:
                obj, mac = exe + ".obj", ("/DJOTPILL_GUI_SUBSYSTEM" if is_gui else "")
                lines.append(
                    f'cl /nologo /std:c17 /O2 /GS- /Gs999999 /Gy /Gw /DNDEBUG /utf-8 {mac} /c "{CSRC}" "/Fo{obj}" || exit /b 1'
                )
                lines.append(
                    f'link /NOLOGO /NODEFAULTLIB /MANIFEST:NO /OPT:REF /OPT:ICF /STACK:131072,16384 /SUBSYSTEM:{sub} /ENTRY:{entry} "{obj}" "{res_path}" {" ".join(LIBS)} "/OUT:{exe}" || exit /b 1'
                )
            with open(bat, "w", encoding="utf-8", newline="\r\n") as f:
                f.write("\n".join(lines) + "\n")
            try:
                _run(["cmd.exe", "/d", "/c", bat])
            finally:
                for p in (bat, targets[0][0] + ".obj", targets[1][0] + ".obj"):
                    if os.path.isfile(p):
                        os.remove(p)
            return targets[0][0], targets[1][0]
        raise RuntimeError(f"No supported C17 compiler found for --compiler={compiler}.")
    finally:
        if os.path.isfile(res_path):
            os.remove(res_path)


if __name__ == "__main__":
    comp = (
        sys.argv[sys.argv.index("--compiler") + 1]
        if "--compiler" in sys.argv and sys.argv.index("--compiler") + 1 < len(sys.argv)
        else "auto"
    )
    g_exe, c_exe = build_all(compiler=comp)
    print(f"Built {g_exe} ({os.path.getsize(g_exe):,} bytes)")
    print(f"Built {c_exe} ({os.path.getsize(c_exe):,} bytes)")
