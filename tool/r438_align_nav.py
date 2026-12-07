# -*- coding: utf-8 -*-
"""
r438_align_nav.py —— 把现役 ALL15 的 .nav 头 bsp_size 对齐到新编 BSP

为什么需要：
    R438 只改了实体/雾/影子/太阳这几类键，世界几何一笔未动；但重新编译后
    BSP 的实体块与光照块字节数变化，NAV 文件头 offset 12 记录的旧 BSP 长度
    就与新 BSP 不一致，打包器会按「NAV 与 BSP 不同源」硬拒绝。
    引擎自己重写 BSP 补 stringtable 时也是只改这一处（R269 已验证口径），
    NAV 区域几何与连接数据完全不动。

安全边界：
    1. 只接受 magic=0xFEEDFACE、version=16、subVersion=14 的 L4D2 NAV；
    2. 改前把原文件复制到 D:\\L4D2_Work\\R438_nav_backup（同名只备份一次）；
    3. 只写 offset 12 的 4 字节，文件其余字节不碰；
    4. 输出 JSON 记录 old/new 长度与是否改动，供打包与审计引用。
"""
import json
import shutil
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BACKUP = Path(r"D:\L4D2_Work\R438_nav_backup")
REPORTS = ROOT / "reports"
MAGIC = 0xFEEDFACE
VERSION = 16
SUBVER = 14

# 12 张现役图：按类型分组，路径与 R438 编译清单一致
MAPS = {
    "island": [f"all15_island_r429i_c{i}" for i in (1, 2, 3)],
    "wheat": [f"all15_wheat_r425w_c{i}" for i in (1, 2, 3)],
    "metro": [f"all15_metro_r426m_c{i}" for i in (1, 2, 3)],
    "highrise": [f"all15_highrise_r423h_c{i}" for i in (1, 2, 3)],
}
GEN = Path(r"D:\L4D2_Work\ALL15_gen")


def align_one(bsp: Path, nav: Path) -> dict:
    """校验 NAV 头并只改 bsp_size；返回可直接进 JSON 的结果。"""
    rec = {"map": bsp.stem, "bsp": bsp.stat().st_size, "nav": nav.name,
           "old_bsp_size": None, "changed": False, "reason": ""}
    if not nav.exists():
        rec["reason"] = "NAV 缺失"
        return rec

    raw = nav.read_bytes()[:16]
    if len(raw) < 16:
        rec["reason"] = "NAV 头不足 16 字节"
        return rec
    magic, version, subver, old_size = struct.unpack("<IIII", raw)
    if magic != MAGIC or version != VERSION or subver != SUBVER:
        rec["reason"] = f"NAV 头不合法 magic={magic:#x} ver={version} sub={subver}"
        return rec

    rec["old_bsp_size"] = old_size
    if old_size == rec["bsp"]:
        rec["reason"] = "已一致"
        return rec

    BACKUP.mkdir(parents=True, exist_ok=True)
    bak = BACKUP / nav.name
    if not bak.exists():
        shutil.copy2(nav, bak)

    # 原地只改 4 字节，避免重写整个 5 MB 文件
    with nav.open("r+b") as f:
        f.seek(12)
        f.write(struct.pack("<I", rec["bsp"]))
    rec["changed"] = True
    rec["reason"] = "bsp_size 已对齐"
    return rec


def main() -> int:
    """遍历 12 图，逐张对齐并落报告。"""
    results = []
    for typ, names in MAPS.items():
        for name in names:
            bsp = GEN / typ / (name + ".bsp")
            nav = GEN / typ / (name + ".nav")
            if not bsp.exists():
                results.append({"map": name, "reason": "BSP 缺失", "changed": False})
                continue
            results.append(align_one(bsp, nav))

    REPORTS.mkdir(parents=True, exist_ok=True)
    out = REPORTS / "r438_nav_align.json"
    out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")

    changed = sum(1 for r in results if r.get("changed"))
    bad = [r for r in results if r.get("reason") not in ("已一致", "bsp_size 已对齐")]
    print(f"NAV 对齐：{len(results)} 张，改写 {changed} 张，异常 {len(bad)} 张")
    for r in results:
        flag = "改" if r.get("changed") else "稳"
        print(f"  [{flag}] {r['map']}: {r.get('old_bsp_size')} -> {r['bsp']} ({r.get('reason')})")
    print(f"报告：{out}")
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())
