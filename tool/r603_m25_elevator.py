# -*- coding: utf-8 -*-
"""R603-Q5 M25：地铁枢纽三层电梯实机乘梯验证 + ≥6 张序列实拍。

流程：复制 r603_m25_elevator.nut 到游戏 vscripts → 后台启动 sgmb_metro_c1 →
读取 console.log 预检（无 Error/FATAL 才敲键）→ F10 执行探针 →
按探针 M25_SHOT 标记抓取窗口实拍（capture-game.ps1，不写游戏 screenshot 目录）→
等待 M25_RESULT PASS/FAIL → 关闭游戏并核对零残留 → 把 cfg/nut 移出游戏目录到工作目录。
所有临时文件只移动不永久删除。
"""
from __future__ import annotations

import ctypes
import json
import shutil
import subprocess
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(r"D:\L4D2_Work\repo")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
L4D = GAME / "left4dead2"
CONSOLE = L4D / "console.log"
NUT_SRC = ROOT / "tool" / "r603_m25_elevator.nut"
NUT_DST = L4D / "scripts" / "vscripts" / "r603_m25_elevator.nut"
CFG = L4D / "cfg" / "r603_m25_elevator.cfg"
CAPTURE = ROOT / "tool" / "capture-game.ps1"
OUT = Path(r"D:\L4D2_Work\_r603_q5_m25")
SHOTS = OUT / "shots"
STAGED = OUT / "staged"
MAP = "sgmb_metro_c1"
BAD_PATTERNS = (
    "FATAL ERROR", "Engine Error", "Executable crashed",
    "Unable to load", "Failed to load", "CModelLoader",
)
SHOT_ORDER = ("ext_b3", "b3_door", "b3_panel", "b2_door", "b2_panel", "b1_door", "b1_panel")


def task_names() -> set[str]:
    """取当前进程名集合（小写）。"""
    out = subprocess.run(["tasklist"], capture_output=True, text=True, encoding="utf-8", errors="ignore").stdout
    return {ln.split()[0].lower() for ln in out.splitlines() if ln.strip()}


def focus_window() -> int:
    """把 Left 4 Dead 2 窗口切前台并返回句柄；失败返回 0。"""
    user32 = ctypes.windll.user32
    found = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def cb(h, _):
        title = ctypes.create_unicode_buffer(256)
        user32.GetWindowTextW(h, title, 256)
        if "Left 4 Dead 2" in title.value:
            found.append(h)
        return True

    user32.EnumWindows(cb, 0)
    if not found:
        return 0
    h = found[0]
    user32.ShowWindow(h, 9)
    user32.BringWindowToTop(h)
    user32.SetForegroundWindow(h)
    time.sleep(0.6)
    return h


def tap_key(vk: int) -> None:
    """敲一次键（按下再抬起）。"""
    user32 = ctypes.windll.user32
    user32.keybd_event(vk, 0x43, 0, 0)
    time.sleep(0.08)
    user32.keybd_event(vk, 0x43, 2, 0)


def read_console() -> str:
    """读取 console.log 全文；不存在则返回空串。"""
    try:
        return CONSOLE.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def bad_hits(text: str) -> list[str]:
    """返回 console 中出现的致命错误模式。

    【2026-12-22 实测修正】本机每次启动都会打印
    `Unable to load plugin "addons/metamod/bin/win64/server"`（Metamod 64 位槽位空加载，
    与本地图无关，key54 实拍也带同一行）；只豁免这一行，其他 Unable to load 仍视为致命错误。
    """
    hits: list[str] = []
    for p in BAD_PATTERNS:
        for ln in text.splitlines():
            if p in ln:
                if p == "Unable to load" and "metamod" in ln.lower():
                    continue
                hits.append(p)
                break
    return hits


def capture(label: str, idx: int) -> dict:
    """抓一张游戏窗口 PNG，并把 capture-game 生成的 l4d2_*.png 改名成带标签的文件。"""
    before = {p.name for p in SHOTS.glob("l4d2_*.png")}
    # 【2026-12-22 实测】capture-game.ps1 顶层 Add-Type System.Drawing.Common 在 Windows PowerShell 5.1 报
    # 程序集缺失，必须用 PowerShell 7（pwsh）执行；同时记录 returncode/stderr 便于失败诊断。
    pwsh_exe = shutil.which("pwsh") or "pwsh"
    proc = subprocess.run(
        [pwsh_exe, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(CAPTURE),
         "-Once", "-OutDir", str(SHOTS), "-MaxShots", "1", "-KeepShots", "50"],
        capture_output=True, text=True, encoding="utf-8", errors="ignore", timeout=45,
    )
    time.sleep(0.4)
    new = [p for p in SHOTS.glob("l4d2_*.png") if p.name not in before]
    rec = {"label": label, "idx": idx, "ok": False, "src": "", "dst": "",
           "rc": proc.returncode, "stdout": (proc.stdout or "").strip()[-500:],
           "stderr": (proc.stderr or "").strip()[-500:]}
    if new:
        newest = max(new, key=lambda p: p.stat().st_mtime)
        dst = SHOTS / f"m25_{idx:02d}_{label}.png"
        newest.replace(dst)
        rec.update(ok=True, src=str(newest), dst=str(dst), bytes=dst.stat().st_size)
    elif proc.returncode == 0:
        # 极少数情况下窗口抓图替换了同名秒级文件，直接取最新文件兜底
        files = sorted(SHOTS.glob("l4d2_*.png"), key=lambda p: p.stat().st_mtime)
        if files and files[-1].name not in before:
            dst = SHOTS / f"m25_{idx:02d}_{label}.png"
            files[-1].replace(dst)
            rec.update(ok=True, dst=str(dst), bytes=dst.stat().st_size)
    return rec


def main() -> int:
    for d in (OUT, SHOTS, STAGED):
        d.mkdir(parents=True, exist_ok=True)
    started = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    existing = sorted(n for n in task_names() if n in ("left4dead2.exe", "vbsp.exe", "vvis.exe", "vrad.exe"))
    if existing:
        print(json.dumps({"error": "已有游戏/编译进程", "processes": existing}, ensure_ascii=False))
        return 1
    # 旧的 console.log 先备份（不删除），同时检查上一轮是否有致命错误
    pre_text = read_console()
    pre_bad = bad_hits(pre_text)
    if CONSOLE.exists():
        shutil.copy2(CONSOLE, OUT / "console_before.log")
        # 不删除 console.log（遵守本机不永久删文件规则），只清空内容等待游戏重新写入
        CONSOLE.write_text("", encoding="utf-8")
    # 若游戏目录有上次残留的同脚本/cfg，移到 staged 再写入新的
    for p in (NUT_DST, CFG):
        if p.exists():
            shutil.move(str(p), str(STAGED / (p.name + ".old")))
    shutil.copy2(NUT_SRC, NUT_DST)
    CFG.write_text(
        "// R603 M25 三层电梯实机探针\nsv_cheats 1\ndirector_stop\nbind F10 \"script_execute r603_m25_elevator\"\n",
        encoding="utf-8",
    )

    proc = None
    shots: list[dict] = []
    seen_shots: set[str] = set()
    lines: list[str] = []
    postcheck_bad: list[str] = []
    result_line = ""
    done_line = ""
    passed = False
    error = ""
    try:
        proc = subprocess.Popen([
            str(GAME / "left4dead2.exe"), "-game", "left4dead2",
            "-windowed", "-w", "1280", "-h", "720", "-noborder", "-novid",
            "-condebug", "-nopause", "-nocef", "-nogameoverlay",
            "+sv_cheats", "1", "+exec", CFG.name, "+map", MAP, "coop",
        ], cwd=str(GAME))

        # 1) 等地图加载
        deadline = time.time() + 170
        text = ""
        while time.time() < deadline:
            time.sleep(0.5)
            text = read_console()
            if f"Map: {MAP}" in text or f"maps/{MAP}.bsp" in text:
                break
        else:
            raise RuntimeError("进图超时：console 未出现 Map 行")

        # 2) 进图后先预检 console.log，确认无报错再敲 F10（用户硬规则）
        time.sleep(4.5)
        text = read_console()
        postcheck_bad = bad_hits(text)
        if postcheck_bad:
            raise RuntimeError(f"console 预检发现报错，不敲键：{postcheck_bad}")
        focus_window()
        tap_key(0x79)  # F10
        deadline = time.time() + 15
        while time.time() < deadline:
            time.sleep(0.4)
            if "M25_LOAD" in read_console():
                break
        else:
            focus_window()
            tap_key(0x79)

        # 3) 轮询 console：按 M25_SHOT 标记抓图，等 M25_RESULT
        last_text = ""
        deadline = time.time() + 110
        while time.time() < deadline:
            time.sleep(0.35)
            cur = read_console()
            if cur != last_text:
                last_text = cur
                lines = [ln.strip() for ln in cur.splitlines() if ln.strip().startswith("M25_")]
            for ln in lines:
                if ln.startswith("M25_SHOT "):
                    tag = ln.split()[1]
                    if tag not in seen_shots and tag in SHOT_ORDER:
                        seen_shots.add(tag)
                        time.sleep(0.9)   # 等一帧稳定后再抓
                        rec = capture(tag, len(shots) + 1)
                        shots.append(rec)
                if ln.startswith("M25_RESULT "):
                    result_line = ln
                    if " PASS" in ln:
                        passed = True
                if ln.startswith("M25_DONE"):
                    done_line = ln
            if done_line:
                break
        if not done_line:
            error = "未等到 M25_DONE"
    except Exception as exc:  # noqa: BLE001
        error = str(exc)
    finally:
        final_text = read_console()
        if CONSOLE.exists():
            shutil.copy2(CONSOLE, OUT / "console_after.log")
        if proc is not None and proc.poll() is None:
            proc.kill()
            try:
                proc.wait(timeout=10)
            except Exception:
                pass
        time.sleep(1.5)
        # 把临时脚本/cfg 从游戏目录移回工作目录（不永久删除）
        for p in (NUT_DST, CFG):
            if p.exists():
                try:
                    shutil.move(str(p), str(STAGED / p.name))
                except Exception:
                    pass
        residual = sorted(n for n in task_names() if n in ("left4dead2.exe", "vbsp.exe", "vvis.exe", "vrad.exe"))

    all_lines = [ln.strip() for ln in final_text.splitlines() if ln.strip().startswith("M25_")]
    bad = bad_hits(final_text)
    pos = {}
    for ln in all_lines:
        if ln.startswith("M25_POS "):
            kv = {}
            for tok in ln.split()[1:]:
                if "=" in tok:
                    k, v = tok.split("=", 1)
                    try:
                        kv[k] = float(v)
                    except ValueError:
                        kv[k] = v
            pos[str(kv.get("tag", ""))] = kv
    ok_shots = [s for s in shots if s.get("ok")]

    # 2026-12-22：script_execute 版由 Python 侧按 M25_POS 的 elev_z / host_z 位移判定（不依赖 VScript 跨片段变量）
    def _pz(tag: str, key: str) -> float:
        """取某标签的位置字段；缺失时返回哨兵 -99999。"""
        try:
            return float(pos[tag][key])
        except Exception:
            return -99999.0

    checks = {}
    for name, a, b, lo, hi in (
        ("up1", "b3_door", "b2_door", 140.0, 220.0),
        ("up2", "b2_door", "b1_door", 140.0, 220.0),
        ("dn1", "b1_door", "down_b2", -220.0, -140.0),
        ("dn2", "down_b2", "b3_end", -220.0, -140.0),
    ):
        de = _pz(b, "elev_z") - _pz(a, "elev_z")
        dz = _pz(b, "host_z") - _pz(a, "host_z")
        checks[name] = bool(lo <= de <= hi and lo <= dz <= hi)
        checks[name + "_de"] = round(de, 2)
        checks[name + "_dz"] = round(dz, 2)
    passed = bool(pos and all(checks[k] for k in ("up1", "up2", "dn1", "dn2")))
    result_line = (
        "M25_RESULT " + ("PASS" if passed else "FAIL") +
        " up1=" + str(checks.get("up1")) + " up2=" + str(checks.get("up2")) +
        " dn1=" + str(checks.get("dn1")) + " dn2=" + str(checks.get("dn2")) +
        " de=" + str([checks.get("up1_de"), checks.get("up2_de"), checks.get("dn1_de"), checks.get("dn2_de")]) +
        " dz=" + str([checks.get("up1_dz"), checks.get("up2_dz"), checks.get("dn1_dz"), checks.get("dn2_dz")])
    )

    ok_shots = [s for s in shots if s.get("ok")]
    result = {
        "round": "R603-Q5-M25",
        "map": MAP,
        "started": started,
        "finished": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "pre_console_bad_before_launch": pre_bad,
        "console_precheck_bad": postcheck_bad,
        "console_bad": bad,
        "result_line": result_line,
        "pass_probe": passed,
        "shots_ok": len(ok_shots),
        "shots_required": 6,
        "pass": bool(passed and len(ok_shots) >= 6 and not bad and not residual and not error),
        "error": error,
        "positions": pos,
        "shots": shots,
        "residual_process": residual,
        "lines": all_lines,
        "console_after": str(OUT / "console_after.log"),
    }
    (OUT / "m25_result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k not in ("lines", "positions")}, ensure_ascii=False, indent=2))
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())