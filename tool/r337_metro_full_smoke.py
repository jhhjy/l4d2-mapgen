# -*- coding: utf-8 -*-
"""r337：all15_metro_r337full（metro 三关生成包）的正式 smoke（只加载，不编译、不改图）。

流程（逐关 c1 → c2 → c3，每关单独一次启动）：
1. 启动前读既有 console.log，命中阻断错误就不启动（协议硬要求）；
2. 单实例 1280×720 进图，等场景稳定；
3. 读 console 检查「Map: <图名>」与阻断错误；
4. 抓默认机位截图并关闭游戏，不留残留进程。
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

# 复用 R144 的窗口查找/截图/等图能力（模块级 MAP 需按关同步）
sys.path.insert(0, str(Path(__file__).resolve().parent))
import r144_launch_capture as cap  # noqa: E402

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
REPORTS = ROOT / "reports"
MAPS = ["all15_metro_r337full_c1", "all15_metro_r337full_c2", "all15_metro_r337full_c3"]

# --only <图名>：只跑单关，用于快速验证脚本改动（不污染三关总报告）
_ARGV = sys.argv[1:]
ONLY = _ARGV[_ARGV.index("--only") + 1] if "--only" in _ARGV else None

OUT_JSON = REPORTS / ("r337_metro_gen_smoke.json" if not ONLY else f"r337_metro_smoke_{ONLY}.json")
PRE_LOG = REPORTS / "r337_pre_console.log"

# 阻断级错误模式：出现任意一条即判定未通过（与 R283b 口径一致）
# 例外：`missing stringtable dictionary` 已从阻断表移除。理由（r337 实测对照）：
#   ① 它由「加载 loose BSP（NAV 生成阶段）」产生，此时周边 VPK 被临时改名，必然缺 stringtable；
#   ② `vpk l` 对照证明既有 5 个正式包（island/metro 各 84 个 coord2map 材质、无 resource/ 目录）
#      同样不含 stringtable 资源，却能长期正常游玩；
#   ③ 引擎文案里的 "don't ship this way" 是对缺 resource/ 的提醒，不阻断加载（Map 行照常出现）。
# 因此归为已知噪声（与 `Invalid counterterrorist spawnpoint` 同类），只在报告里如实记录命中次数。
BAD = (
    "STEAMAUTH", "No Steam logon", "Disconnect:", "Error reading material",
    "Material not found", "not precached", "CModelLoader", "MapEntity",
    "Engine Error", "Leak", "classname missing", "Unable to load", "Failed to load",
    "FATAL", "nav file is outdated",
    "Navigation file is missing", "Error loading nav", "CNavMesh::Load",
)
# 已知噪声：记录命中次数但不判定失败
NOISE = ("missing stringtable dictionary", "invalid counterterrorist spawnpoint")


def bad_hits(text: str) -> list[str]:
    """返回命中的阻断错误模式，大小写不敏感。"""
    low = text.lower()
    return [p for p in BAD if p.lower() in low]


def noise_hits(text: str) -> dict:
    """返回已知噪声的命中次数（只记录，不判失败）。"""
    low = text.lower()
    return {p: low.count(p.lower()) for p in NOISE if low.count(p.lower()) > 0}


def wait_window(proc: subprocess.Popen, timeout_s: float = 72.0) -> int:
    """等游戏窗口出现；提前退出则返回 0。"""
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        hwnd = cap.find_window()
        if hwnd:
            return hwnd
        if proc.poll() is not None:
            return 0
        time.sleep(0.6)
    return 0


def run_one(map_name: str) -> dict:
    """单关 smoke：启动 → 等图 → 稳定 → 审计 → 截图 → 关进程。"""
    result = {
        "map": map_name, "map_line": False, "loaded": False, "bad": [], "noise": {},
        "console_bytes": 0, "screenshot": None, "exit_code": None,
    }
    if cap.LOG.exists():
        cap.LOG.unlink()
    proc = subprocess.Popen(
        [
            str(cap.EXE), "-novid", "-console", "-condebug", "-windowed",
            "-w", "1280", "-h", "720", "-nogameoverlay",
            "+map", map_name,
        ],
        cwd=str(cap.GAME_DIR),
    )
    try:
        hwnd = wait_window(proc)
        if not hwnd:
            result["exit_code"] = proc.poll()
            print(f"{map_name} NO_GAME_WINDOW exit={result['exit_code']}")
            return result
        cap.focus(hwnd)
        # R144 的 wait_map 读模块级 MAP，必须同步到本关
        cap.MAP = map_name
        result["map_line"] = cap.wait_map()
        # 等场景稳定，留出 NAV、导演和物理首轮 tick；不键控、不切菜单
        time.sleep(24.0)
        if proc.poll() is not None:
            result["exit_code"] = proc.returncode
            print(f"{map_name} RUNTIME_EXIT={proc.returncode}")
            return result
        text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
        result["console_bytes"] = cap.LOG.stat().st_size if cap.LOG.exists() else 0
        result["bad"] = bad_hits(text)
        result["noise"] = noise_hits(text)
        result["loaded"] = bool(result["map_line"]) and not result["bad"]
        cap.focus(hwnd)
        out_png = REPORTS / f"r337_{map_name}_smoke.png"
        # R337 教训：窗口可能无响应，PrintWindow 会无限等。这里先等它恢复响应，
        # 再带超时抓图；仍然失败就把 hung 记进报告，不再让脚本卡死。
        result["hung_before_shot"] = cap.is_hung(hwnd)
        size = None
        for attempt in (1, 2, 3):
            try:
                size = cap.screenshot(hwnd, out_png, timeout_s=20.0)
                break
            except RuntimeError as exc:
                print(f"{map_name} SHOT_FAIL attempt={attempt} reason={exc}")
                result["shot_error"] = str(exc)
                # 每轮先等窗口恢复响应，再试下一次
                if not cap.wait_responsive(hwnd, 25.0):
                    print(f"{map_name} STILL_HUNG attempt={attempt}")
                    break
        if size is not None:
            result["screenshot"] = {"path": str(out_png), "w": size[0], "h": size[1], "bytes": out_png.stat().st_size}
        if cap.LOG.exists():
            shutil.copyfile(cap.LOG, REPORTS / f"r337_{map_name}_console.log")
        print(f"{map_name} map_line={result['map_line']} bad={result['bad']} console={result['console_bytes']}B shot={bool(size)}")
        return result
    finally:
        # 无论成功与否都关闭本轮启动的游戏实例，避免残留
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)


def main() -> int:
    """三关依次 smoke，汇总写 JSON。"""
    # 启动前基线：既有 console 若已有阻断错误，直接中止
    pre_text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
    pre_bad = bad_hits(pre_text)
    if pre_text:
        shutil.copyfile(cap.LOG, PRE_LOG)
    print(f"PRE_CONSOLE_BYTES={cap.LOG.stat().st_size if cap.LOG.exists() else 0} PRE_BAD={pre_bad}")
    if pre_bad:
        print("PRE_CONSOLE_ERROR_ABORT")
        return 2

    results = []
    for m in ([ONLY] if ONLY else MAPS):
        # 每关必须完全退干净，防止双实例
        for _ in range(20):
            if not cap.find_window():
                break
            time.sleep(0.5)
        else:
            print(f"{m} EXISTING_GAME_WINDOW")
            results.append({"map": m, "loaded": False, "reason": "existing_window"})
            continue
        results.append(run_one(m))
        time.sleep(2.0)

    summary = {
        "round": "r337",
        "maps": results,
        "all_loaded": all(r.get("loaded") for r in results),
    }
    OUT_JSON.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary["all_loaded"] else 7


if __name__ == "__main__":
    raise SystemExit(main())
