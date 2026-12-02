# -*- coding: utf-8 -*-
"""R257 对照探针：仅移除 roof_ac，看 z400 台面是否出现 NAV 面。

流程：正式 VMF -> 删除 r251_skyscraper_c2_roof_ac 实体 -> vbsp ->
补 DCT + logic_script -> 启动 nav_generate -> GetNearestNavArea 查询。
只写临时 _r257_noac_probe，不碰正式 VMF/BSP。
"""
from __future__ import annotations

import ctypes
import hashlib
import io
import json
import re
import shutil
import struct
import subprocess
import time
import zipfile
from datetime import datetime
from pathlib import Path

from srctools import Entity
from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
L4D = GAME / "left4dead2"
BIN = GAME / "bin"
SRC_VMF = ROOT / "maps" / "campaign" / "skyscraper_c2.vmf"
PROBE_VMF = ROOT / "maps" / "campaign" / "_r257_noac_probe.vmf"
PROBE_BSP = ROOT / "maps" / "campaign" / "_r257_noac_probe.bsp"
FORMAL_BSP = ROOT / "maps" / "campaign" / "skyscraper_c2.bsp"
MAP = "_r257_noac_probe"
GAME_BSP = L4D / "maps" / f"{MAP}.bsp"
GAME_NAV = L4D / "maps" / f"{MAP}.nav"
CFG = L4D / "cfg" / "r257_noac_nav.cfg"
CONSOLE = L4D / "console.log"
NUT = L4D / "scripts" / "vscripts" / "r257_bot_probe.nut"
OUT_JSON = ROOT / "reports" / "r257_noac_probe_audit.json"
OUT_LOG = ROOT / "reports" / "r257_noac_probe_console.log"
VBSP_LOG = ROOT / "reports" / "r257_noac_probe_vbsp.log"
HEADER = 12
PAK_INDEX = 40
DCT_NAME = "stringtable_dictionary.dct"


def sha(p: Path) -> str:
    """大写 SHA256。"""
    return hashlib.sha256(p.read_bytes()).hexdigest().upper() if p.exists() else ""


def block_end(s: str, ob: int) -> int:
    """括号配对。"""
    depth = 0
    q = False
    esc = False
    for i in range(ob, len(s)):
        c = s[i]
        if q:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                q = False
            continue
        if c == '"':
            q = True
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return i + 1
    raise ValueError("括号不配对")


def build_vmf() -> dict:
    """删除空调实体，保留其余全部几何。"""
    src = SRC_VMF.read_text(encoding="utf-8")
    matches = []
    for m in re.finditer(r"\bentity\s*\{", src):
        s = m.start()
        ob = src.index("{", s)
        e = block_end(src, ob)
        b = src[s:e]
        if '"classname" "prop_static"' in b and '"targetname" "r251_skyscraper_c2_roof_ac"' in b:
            matches.append((s, e))
    if len(matches) != 1:
        raise RuntimeError(f"roof_ac 匹配 {len(matches)} 个，预期 1")
    s, e = matches[0]
    new_src = src[:s] + src[e:]
    PROBE_VMF.write_bytes(new_src.encode("utf-8"))
    return {"ac_removed": True, "vmf_bytes": PROBE_VMF.stat().st_size, "vmf_sha256": sha(PROBE_VMF)}


def compile_vbsp() -> dict:
    """只跑 vbsp，快检几何/碰撞。"""
    if PROBE_BSP.exists():
        PROBE_BSP.unlink()
    with VBSP_LOG.open("w", encoding="utf-8") as f:
        p = subprocess.run([str(BIN / "vbsp.exe"), "-game", str(L4D), str(PROBE_VMF)],
                           stdout=f, stderr=subprocess.STDOUT, cwd=str(GAME))
    if p.returncode != 0:
        raise RuntimeError(f"vbsp 失败 exit={p.returncode}")
    return {"bsp_bytes": PROBE_BSP.stat().st_size, "bsp_sha256": sha(PROBE_BSP)}


def add_script_and_dct() -> dict:
    """注入 logic_script，并追加正式 skyscraper DCT。"""
    formal = FORMAL_BSP.read_bytes()
    off, length, ver, four = struct.unpack_from("<iiii", formal, HEADER + PAK_INDEX * 16)
    z = zipfile.ZipFile(io.BytesIO(formal[off:off + length]))
    dct = z.read(DCT_NAME)

    bsp = BSP(PROBE_BSP)
    before = list(bsp.ents.entities)
    bsp.ents.add_ent(Entity(bsp.ents, keys={
        "classname": "logic_script",
        "origin": "-3095 -320 400",
        "vscripts": "r257_bot_probe",
        "spawnflags": "0",
    }))
    bsp.save()

    raw = PROBE_BSP.read_bytes()
    off2, length2, ver2, four2 = struct.unpack_from("<iiii", raw, HEADER + PAK_INDEX * 16)
    items = []
    if length2:
        pz = zipfile.ZipFile(io.BytesIO(raw[off2:off2 + length2]))
        items = [(n, pz.read(n)) for n in pz.namelist() if n != DCT_NAME]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as outz:
        for n, b in items:
            outz.writestr(n, b)
        outz.writestr(DCT_NAME, dct)
    pak = buf.getvalue()
    final = bytearray(raw)
    new_off = len(final)
    final.extend(pak)
    base = HEADER + PAK_INDEX * 16
    struct.pack_into("<i", final, base + 0, new_off)
    struct.pack_into("<i", final, base + 4, len(pak))
    struct.pack_into("<i", final, base + 8, 0)
    struct.pack_into("<i", final, base + 12, 0)
    PROBE_BSP.write_bytes(final)

    check = BSP(PROBE_BSP)
    ents = list(check.ents.entities)
    return {
        "entities_before": len(before),
        "entities_after": len(ents),
        "dct_bytes": len(dct),
        "final_bsp_bytes": PROBE_BSP.stat().st_size,
        "final_bsp_sha256": sha(PROBE_BSP),
    }


def find_window() -> int:
    """找游戏窗口。"""
    u = ctypes.windll.user32
    found = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def cb(h, _):
        title = ctypes.create_unicode_buffer(256)
        u.GetWindowTextW(h, title, 256)
        if "Left 4 Dead 2" in title.value:
            found.append(h)
        return True

    u.EnumWindows(cb, 0)
    return found[0] if found else 0


def focus(h: int) -> bool:
    """切前台并核对。"""
    u = ctypes.windll.user32
    if u.GetForegroundWindow() == h:
        return True
    fg = u.GetForegroundWindow()
    t1 = u.GetWindowThreadProcessId(h, None)
    t2 = u.GetWindowThreadProcessId(fg, None)
    at = False
    if t1 and t2 and t1 != t2:
        at = bool(u.AttachThreadInput(t2, t1, True))
    u.ShowWindow(h, 9)
    u.BringWindowToTop(h)
    u.SetForegroundWindow(h)
    time.sleep(0.4)
    if at:
        u.AttachThreadInput(t2, t1, False)
    return u.GetForegroundWindow() == h


def tap(vk: int) -> None:
    """单键。"""
    u = ctypes.windll.user32
    u.keybd_event(vk, 0x43, 0, 0)
    time.sleep(0.08)
    u.keybd_event(vk, 0x43, 2, 0)


def main() -> int:
    """构建、编译、跑 nav_generate、查询台面。"""
    started = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = ROOT / "reports" / f"r257_noac_backup_{started}"
    backup.mkdir(parents=True, exist_ok=True)
    proc = None
    try:
        task = subprocess.run(["tasklist"], capture_output=True, text=True, encoding="utf-8", errors="ignore").stdout
        names = {line.split()[0].lower() for line in task.splitlines() if line.strip()}
        for n in ("left4dead2.exe", "vbsp.exe", "vvis.exe", "vrad.exe"):
            if n in names:
                raise RuntimeError(f"已有 {n} 在运行")

        vmf = build_vmf()
        bsp1 = compile_vbsp()
        shutil.copy2(PROBE_BSP, backup / "probe_bsp_before")
        bsp2 = add_script_and_dct()
        shutil.copy2(PROBE_BSP, backup / "probe_bsp")

        shutil.copy2(PROBE_BSP, GAME_BSP)
        shutil.copy2(ROOT / "tool" / "r257_nav_nearest.nut", NUT)
        CFG.write_text(
            "// R257 noac probe nav generate\n"
            'bind F12 "echo R257_NOAC_NAV_KEY;nav_generate;nav_save;echo R257_NOAC_NAV_DONE"\n'
            "sv_cheats 1\nr_drawviewmodel 0\ndirector_stop\n",
            encoding="utf-8",
        )
        CONSOLE.unlink(missing_ok=True)
        GAME_NAV.unlink(missing_ok=True)
        proc = subprocess.Popen([
            str(GAME / "left4dead2.exe"), "-game", "left4dead2",
            "-windowed", "-w", "1280", "-h", "720", "-noborder", "-novid",
            "-condebug", "-nopause", "-nocef", "-nogameoverlay",
            "+exec", CFG.name, "+map", MAP, "coop",
        ], cwd=str(GAME))

        text = ""
        for _ in range(300):
            time.sleep(0.5)
            if CONSOLE.exists():
                text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
                if f"Map: {MAP}" in text and "R257_NEAR_THINK_START" in text:
                    break
        else:
            raise RuntimeError("无空调探针未载入")

        h = 0
        for _ in range(60):
            h = find_window()
            if h:
                break
            time.sleep(0.3)
        if not h:
            raise RuntimeError("没找到窗口")
        if not focus(h):
            raise RuntimeError("窗口未切前台")
        time.sleep(0.8)
        tap(0x7B)  # F12 nav_generate

        nav_done = False
        near_done = False
        for _ in range(300):
            time.sleep(0.5)
            text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
            nav_done = "R257_NOAC_NAV_DONE" in text
            near_done = "R257_NEAR_DONE" in text
            if nav_done and near_done:
                break
        shutil.copy2(CONSOLE, OUT_LOG)
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=8)
        time.sleep(2.0)
        GAME_BSP.unlink(missing_ok=True)
        GAME_NAV.unlink(missing_ok=True)
        NUT.unlink(missing_ok=True)
        CFG.unlink(missing_ok=True)

        lines = [
            line for line in text.splitlines()
            if line.startswith(("R257_NEAR_", "R257_NOAC_NAV", "Map:", "Unknown command"))
        ]
        result = {
            "round": "R257-noac-probe",
            "map": MAP,
            **vmf,
            **bsp1,
            **bsp2,
            "nav_done": nav_done,
            "near_done": near_done,
            "query_lines": lines,
            "console_log": str(OUT_LOG),
            "vbsp_log": str(VBSP_LOG),
            "temp_cleaned": not GAME_NAV.exists() and not GAME_BSP.exists(),
            "backup_dir": str(backup),
        }
        OUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    finally:
        if proc is not None and proc.poll() is None:
            proc.kill()
            try:
                proc.wait(timeout=8)
            except Exception:
                pass
            try:
                GAME_BSP.unlink(missing_ok=True)
                GAME_NAV.unlink(missing_ok=True)
                NUT.unlink(missing_ok=True)
                CFG.unlink(missing_ok=True)
            except Exception as e:
                print("RESTORE_FAILED", e)


if __name__ == "__main__":
    raise SystemExit(main())
