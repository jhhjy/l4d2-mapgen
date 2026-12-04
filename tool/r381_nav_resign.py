# -*- coding: utf-8 -*-
"""R381：把 NAV 头里的 bsp_size（offset12）重签到当前 BSP 长度。

背景与合法性：
  L4D2 的 NAV 是 BSP 的兄弟文件（打进 VPK 的 maps/<name>.nav），头 16 字节布局是
  magic / version / bsp_size / area_count，其中 bsp_size 只是「这份 NAV 是按哪个体
  积的 BSP 生成的」的陈旧性检查字段（build_type_campaign.ps1 打包时会核对它）。
  本轮六关只加了点实体（checkpoint 门 + logic_auto），若 r381_bsp_lumpdiff.py 判定
  世界几何 lump 逐字节一致，则这份 NAV 的可走面对同一批 brush/face 仍然成立，
  只需把 bsp_size 回填成新 BSP 长度，不必重跑 nav_generate（约 402 s/关）。
  回填后必须用引擎探针（tool\r372_navpath_test.py）实机复核路网，探针不过则作废。

用法：
  python tool\\r381_nav_resign.py --nav <x.nav> --bsp <x.bsp> [--apply]
  不带 --apply 为只读预演；报告写 reports\r381_nav_resign.json（追加式）。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
REPORT = ROOT / "reports" / "r381_nav_resign.json"


def sha256(p: Path) -> str:
    """整文件 SHA256（大写），用于改动前后对账。"""
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()


def main() -> int:
    """读头 → 比对 → 可选回填 → 记录。"""
    ap = argparse.ArgumentParser()
    ap.add_argument("--nav", required=True)
    ap.add_argument("--bsp", required=True)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    nav, bsp = Path(args.nav), Path(args.bsp)
    if not nav.exists():
        raise SystemExit(f"NAV 不存在：{nav}")
    if not bsp.exists():
        raise SystemExit(f"BSP 不存在：{bsp}")

    raw = bytearray(nav.read_bytes())
    if len(raw) < 16:
        raise SystemExit("NAV 头不足 16 字节")
    # 头字段顺序（实测 CE FA ED FE / 10 / 0E / bsp_size）：
    #   offset0  magic 0xFEEDFACE、offset4 version=16、offset8 次版本/保留=14、
    #   offset12 bsp_size（build_type_campaign.ps1 打包时核对的就是这一个）、offset16 area_count 起
    magic, version, field8, hdr_bsp = struct.unpack_from("<IIII", raw, 0)
    bsp_size = bsp.stat().st_size
    need = hdr_bsp != bsp_size
    before = sha256(nav)

    if need and args.apply:
        struct.pack_into("<I", raw, 12, bsp_size)
        nav.write_bytes(raw)

    # 面积数单独从 offset16 读，避免和 offset8 混为一谈
    area_count = struct.unpack_from("<I", nav.read_bytes(), 16)[0] if len(raw) >= 20 else -1

    rec = {
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "nav": nav.name,
        "bsp": bsp.name,
        "nav_bytes": nav.stat().st_size,
        "nav_magic": hex(magic),
        "nav_version": version,
        "nav_field8": field8,
        "nav_area_count": area_count,
        "bsp_bytes": bsp_size,
        "header_bsp_size_before": hdr_bsp,
        "header_bsp_size_after": struct.unpack_from("<I", nav.read_bytes(), 12)[0],
        "patched": bool(need and args.apply),
        "sha256_before": before,
        "sha256_after": sha256(nav),
    }
    print(json.dumps(rec, ensure_ascii=False, indent=2))

    # 追加式报告，便于打包时核对「哪几关的 NAV 是重签来的」
    hist = []
    if REPORT.exists():
        try:
            hist = json.loads(REPORT.read_text(encoding="utf-8"))
        except Exception:
            hist = []
    hist.append(rec)
    REPORT.write_text(json.dumps(hist, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
