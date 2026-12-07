# -*- coding: utf-8 -*-
"""r339：通用战役 smoke（任意图名列表，只加载、不编译、不改图）。

为什么要有它：
    R335/R337 的 smoke 脚本把图名写死在代码里（metro 专用），每换一类就要
    复制一份脚本。生成器的交付形态要求「一条命令可回归」，所以这里把图名
    做成参数，供 wheat / maze / highrise 等任意三关直接复用。

流程（逐关依次启动，一次只开一个游戏实例）：
    1. 启动前读既有 console.log，命中阻断错误就不启动（协议硬要求第 7 条）；
    2. 1280×720 -condebug 直进 +map <图名>，等窗口出现；
    3. 等 console 出现「Map: <图名>」，再等场景稳定若干秒；
    4. 审计 console 的阻断错误与已知噪声；
    5. PrintWindow 抓默认机位截图（截图先落 D:\L4D2_Work\shots，再复制一份到 reports）；
    6. 关进程、核对无残留。

用法：
    pwsh -NoProfile -File ... 不对，这是 python：
    python tool/r339_campaign_smoke.py --tag wheat --maps a,b,c
    python tool/r339_campaign_smoke.py --tag wheat --maps a,b,c --wait 20 --outdir D:\L4D2_Work\shots
"""
from __future__ import annotations

import argparse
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
# 协议第 8 条：截图默认落 D 盘镜头目录，不写 Steam 截图库
DEFAULT_OUTDIR = Path(r"D:\L4D2_Work\shots")

# 阻断级错误模式：出现任意一条即判定未通过（与 R283b 口径一致）
# `missing stringtable dictionary` 已由 R335 对照实验定性为已知噪声，不在阻断表内。
#
# 【R352 补漏】加 VScript 运行时错误。理由：R347 报「15/15 全过、日志零错」时，
# 每张图其实都在抛 "AN ERROR HAS OCCURED [wrong number of parameters]"，
# 但阻断表只覆盖 vbsp/vrad 与引擎级错误，Squirrel 运行时错误全被放行——
# 这个口径缺口让一个「整个随机事件层从未执行」的缺陷躲了 300+ 轮（R349/R351 才挖出来）。
BAD = (
    "STEAMAUTH", "No Steam logon", "Disconnect:", "Error reading material",
    "Material not found", "not precached", "CModelLoader", "MapEntity",
    "Engine Error", "Leak", "classname missing", "Unable to load", "Failed to load",
    "FATAL", "nav file is outdated",
    "Navigation file is missing", "Error loading nav", "CNavMesh::Load",
    "AN ERROR HAS OCCURED",                     # VScript/Squirrel 运行时错误（含参数个数错）
    "the index '",                              # VScript 里访问不存在的全局/方法
    "attempt to use an invalid handle",         # VScript 句柄失效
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
    """等游戏窗口出现；进程提前退出则返回 0。"""
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        hwnd = cap.find_window()
        if hwnd:
            return hwnd
        if proc.poll() is not None:
            return 0
        time.sleep(0.6)
    return 0


def resolve_map_names(items: list, tag: str) -> list:
    """【R424 修复】短图名自动拼接前缀，避免 +map c1 加载成官方图。

    历史缺陷：R421 / R423 分别传 `--maps c1,c2,c3`，脚本把它们当字面图名，
    实际执行 `+map c1` / `+map c2` / `+map c3`。引擎按前缀匹配到了
    c14m1_junkyard / c2m1_highway / c3m1_plankcountry 三张官方图，
    截图与「loaded=true」全部无效（console 里有 `Map: c2m1_highway` 为证）。
    规则：含下划线的视为全名，原样使用；否则拼成 `<tag>_<短名>`。
    """
    out = []
    for it in items:
        out.append(it if "_" in it else f"{tag}_{it}")
    return out


def run_one(map_name: str, wait_s: float, outdir: Path, tag: str) -> dict:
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
        time.sleep(wait_s)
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
        # 先落 D 盘镜头目录（协议第 8 条的唯一合规目录），再复制到 reports 作证据
        outdir.mkdir(parents=True, exist_ok=True)
        out_png = outdir / f"r339_{map_name}.png"
        # R337/R338 教训：窗口可能无响应，PrintWindow 会无限等；这里先探响应，
        # 再带超时抓图，失败就记进报告，绝不让脚本卡死。
        result["hung_before_shot"] = cap.is_hung(hwnd)
        size = None
        for attempt in (1, 2, 3):
            try:
                size = cap.screenshot(hwnd, out_png, timeout_s=20.0)
                break
            except RuntimeError as exc:
                print(f"{map_name} SHOT_FAIL attempt={attempt} reason={exc}")
                result["shot_error"] = str(exc)
                if not cap.wait_responsive(hwnd, 25.0):
                    print(f"{map_name} STILL_HUNG attempt={attempt}")
                    break
        if size is not None:
            result["screenshot"] = {"path": str(out_png), "w": size[0], "h": size[1], "bytes": out_png.stat().st_size}
            # 复制一份到 reports，便于文档引用与跨轮复核
            shutil.copyfile(out_png, REPORTS / f"r339_{map_name}_smoke.png")
        if cap.LOG.exists():
            shutil.copyfile(cap.LOG, REPORTS / f"r339_{map_name}_console.log")
        print(
            f"{map_name} map_line={result['map_line']} bad={result['bad']} "
            f"console={result['console_bytes']}B shot={bool(size)}"
        )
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
    """解析参数 → 逐关 smoke → 汇总 JSON。"""
    ap = argparse.ArgumentParser(description="通用战役 smoke（只加载，不编译）")
    ap.add_argument("--tag", required=True, help="报告前缀，也是短图名的拼接前缀，如 all15_highrise_r423h")
    ap.add_argument("--maps", required=True, help="逗号分隔的图名列表；短名（如 c1）会拼成 <tag>_c1，全名原样使用")
    ap.add_argument("--wait", type=float, default=24.0, help="进图后稳定等待秒数（默认 24）")
    ap.add_argument("--outdir", default=str(DEFAULT_OUTDIR), help="截图输出目录（默认 D:\\L4D2_Work\\shots）")
    args = ap.parse_args()

    maps = resolve_map_names([m.strip() for m in args.maps.split(",") if m.strip()], args.tag)
    print("MAP_NAMES=" + ",".join(maps))
    outdir = Path(args.outdir)

    # 启动前基线：既有 console 若已有阻断错误，直接中止（协议第 7 条）
    pre_text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
    pre_bad = bad_hits(pre_text)
    if pre_text:
        shutil.copyfile(cap.LOG, REPORTS / f"r339_{args.tag}_pre_console.log")
    print(f"PRE_CONSOLE_BYTES={cap.LOG.stat().st_size if cap.LOG.exists() else 0} PRE_BAD={pre_bad}")
    if pre_bad:
        print("PRE_CONSOLE_ERROR_ABORT")
        return 2

    results = []
    for m in maps:
        # 每关必须完全退干净，防止双实例
        for _ in range(20):
            if not cap.find_window():
                break
            time.sleep(0.5)
        else:
            print(f"{m} EXISTING_GAME_WINDOW")
            results.append({"map": m, "loaded": False, "reason": "existing_window"})
            continue
        results.append(run_one(m, args.wait, outdir, args.tag))
        time.sleep(2.0)

    summary = {
        "round": "r339",
        "tag": args.tag,
        "maps": results,
        "all_loaded": all(r.get("loaded") for r in results),
    }
    out_json = REPORTS / f"r339_{args.tag}_smoke.json"
    out_json.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary["all_loaded"] else 7


if __name__ == "__main__":
    raise SystemExit(main())
