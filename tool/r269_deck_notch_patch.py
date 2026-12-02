# -*- coding: utf-8 -*-
"""R269：在 maze_alone 的 z88 楼板 6159 西缘开坡口。

背景：R269 的 2-solid 长坡虽然接到主坡桥，但坡顶 x2184..2320
正好位于 z88..96 楼板下方，NAV 因净空不足不生成坡顶面。
本脚本把世界 brush 6159 拆成 3 块，保留 x2184..2320 / y1628..1688
的开口，使长坡能从楼板西缘穿出；不改实体数量与坡体本身。
"""
from __future__ import annotations

import hashlib
import json
import shutil
from datetime import datetime
from pathlib import Path

from srctools.vmf import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "maze_alone.vmf"
BSP_PATH = ROOT / "maps" / "maze_alone.bsp"
NAV_PATH = ROOT / "maps" / "maze_alone.nav"
OUT_JSON = ROOT / "reports" / "r269_deck_notch_patch.json"

# 原楼板 6159 的范围与本次开口。
DECK_X0, DECK_X1 = 2184.0, 2560.0
DECK_Y0, DECK_Y1 = 1536.0, 2304.0
DECK_Z0, DECK_Z1 = 88.0, 96.0
HOLE_X0, HOLE_X1 = 2184.0, 2320.0
HOLE_Y0, HOLE_Y1 = 1628.0, 1688.0

MAT = "concrete/concrete_floor_01"
SID_BASE = 6336  # 现有最大 solid 6317、实体 6324，后续 ID 安全
SIDE_BASE = 6337


def sha(path: Path) -> str:
    """返回大写 SHA256；不存在时返回空串。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper() if path.exists() else ""


def side_block(side_id: int, points: list[tuple[float, float, float]],
               uaxis: str, vaxis: str) -> str:
    """生成一个 6 面 brush 的单面文本，使用 CRLF 与原 VMF 风格。"""
    pts = " ".join(f"({p[0]:.0f} {p[1]:.0f} {p[2]:.0f})" for p in points)
    return (
        "\t\tside\r\n"
        "\t\t{\r\n"
        f"\t\t\t\"id\" \"{side_id}\"\r\n"
        f"\t\t\t\"plane\" \"{pts}\"\r\n"
        f"\t\t\t\"material\" \"{MAT}\"\r\n"
        f"\t\t\t\"uaxis\" \"{uaxis}\"\r\n"
        f"\t\t\t\"vaxis\" \"{vaxis}\"\r\n"
        "\t\t\t\"rotation\" \"0\"\r\n"
        "\t\t\t\"lightmapscale\" \"16\"\r\n"
        "\t\t\t\"smoothing_groups\" \"0\"\r\n"
        "\t\t}\r\n"
    )


def box_block(solid_id: int, side_base: int,
              x0: float, x1: float, y0: float, y1: float,
              z0: float = DECK_Z0, z1: float = DECK_Z1) -> str:
    """生成轴对齐 6 面箱体；面的法线朝向 brush 内部，沿用 6159 的贴图轴。"""
    uv_top = ("[1 0 0 0] 0.25", "[0 -1 0 0] 0.25")
    uv_y = ("[1 0 0 0] 0.25", "[0 0 -1 0] 0.25")
    uv_x = ("[0 1 0 0] 0.25", "[0 0 -1 0] 0.25")
    sides = [
        # 底面：法线 +z（朝 brush 内部）。
        ([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0)], *uv_top),
        # 顶面：法线 -z。
        ([(x0, y1, z1), (x1, y1, z1), (x1, y0, z1)], *uv_top),
        # 南面 y0：法线 +y。
        ([(x1, y0, z0), (x0, y0, z0), (x0, y0, z1)], *uv_y),
        # 北面 y1：法线 -y。
        ([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1)], *uv_y),
        # 西面 x0：法线 +x。
        ([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1)], *uv_x),
        # 东面 x1：法线 -x。
        ([(x1, y1, z0), (x1, y0, z0), (x1, y0, z1)], *uv_x),
    ]
    out = (
        "\tsolid\r\n"
        "\t{\r\n"
        f"\t\t\"id\" \"{solid_id}\"\r\n"
    )
    for i, (pts, u, v) in enumerate(sides):
        out += side_block(side_base + i, pts, u, v)
    out += "\t}\r\n"
    return out


def brace_end(text: str, start: int) -> int:
    """从 solid 起点按花括号配对找到块结束。"""
    depth = 0
    in_quote = False
    i = start
    while i < len(text):
        ch = text[i]
        if ch == '"':
            in_quote = not in_quote
        elif not in_quote:
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return i + 1
        i += 1
    raise RuntimeError("solid 6159 花括号未配对")


def main() -> int:
    """执行楼板拆分并做字节级、结构级双重校验。"""
    raw = VMF_PATH.read_bytes()
    text = raw.decode("utf-8")
    needle = '\tsolid\r\n\t{\r\n\t\t"id" "6159"\r\n'
    start = text.find(needle)
    if start < 0:
        raise RuntimeError("找不到 solid 6159")
    end = brace_end(text, start)
    old_block = text[start:end]
    if old_block.count('"id" "6159"') != 1:
        raise RuntimeError("solid 6159 匹配不唯一")

    # 三块拼成带西缘开口的楼板：北条、南条、东侧条。
    pieces = [
        (SID_BASE, box_block(SID_BASE, SIDE_BASE, DECK_X0, DECK_X1, DECK_Y0, HOLE_Y0)),
        (SID_BASE + 7, box_block(SID_BASE + 7, SIDE_BASE + 7, DECK_X0, DECK_X1, HOLE_Y1, DECK_Y1)),
        (SID_BASE + 14, box_block(SID_BASE + 14, SIDE_BASE + 14, HOLE_X1, DECK_X1, HOLE_Y0, HOLE_Y1)),
    ]
    new_blocks = "\r\n".join(p[1] for p in pieces) + "\r\n"
    new_text = text[:start] + new_blocks + text[end:]

    old_bytes = len(raw)
    new_raw = new_text.encode("utf-8")
    old_crlf = raw.count(b"\r\n")
    new_crlf = new_raw.count(b"\r\n")
    old_lf = raw.count(b"\n")
    new_lf = new_raw.count(b"\n")

    # 写前先做结构校验：6159 消失、3 块出现、solid 总数只多 2。
    if "\"id\" \"6159\"" in new_text:
        raise RuntimeError("6159 未被完全移除")
    if new_text.count('"id" "6336"') != 1 or new_text.count('"id" "6343"') != 1 or new_text.count('"id" "6350"') != 1:
        raise RuntimeError("新楼板块 ID 数量异常")
    if new_text.count("\tsolid\r\n") != text.count("\tsolid\r\n") + 2:
        raise RuntimeError("solid 总数异常")

    started = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(rf"D:\L4D2_Work\r269_deck_notch_{started}")
    backup.mkdir(parents=True, exist_ok=True)
    for src, name in ((VMF_PATH, "maze_alone_pre_notch.vmf"),
                      (BSP_PATH, "maze_alone_pre_notch.bsp"),
                      (NAV_PATH, "maze_alone_pre_notch.nav")):
        if src.exists():
            shutil.copy2(src, backup / name)

    # 落盘；若 srctools 读回失败，立即恢复改前字节。
    VMF_PATH.write_bytes(new_raw)
    try:
        parsed = VMF.parse(VMF_PATH)
    except Exception:
        VMF_PATH.write_bytes(raw)
        raise

    solids = list(parsed.iter_wbrushes())
    ids = [int(s.id) for s in solids]
    if 6159 in ids:
        raise RuntimeError("解析后仍有 6159")
    for sid in (SID_BASE, SID_BASE + 7, SID_BASE + 14):
        if sid not in ids:
            raise RuntimeError(f"解析后缺少楼板块 {sid}")

    audit = {
        "round": "R269",
        "map": "maze_alone",
        "change": "deck 6159 split: west-edge 136x60 notch for ramp headroom",
        "backup": str(backup),
        "vmf": str(VMF_PATH),
        "old_bytes": old_bytes,
        "new_bytes": len(new_raw),
        "delta_bytes": len(new_raw) - old_bytes,
        "old_sha256": sha(backup / "maze_alone_pre_notch.vmf"),
        "new_sha256": sha(VMF_PATH),
        "line_endings": {
            "old_crlf": old_crlf,
            "old_lf_total": old_lf,
            "old_lf_only": old_lf - old_crlf,
            "new_crlf": new_crlf,
            "new_lf_total": new_lf,
            "new_lf_only": new_lf - new_crlf,
            "inserted_crlf": new_crlf - old_crlf,
        },
        "removed_solid": 6159,
        "new_solids": [SID_BASE, SID_BASE + 7, SID_BASE + 14],
        "hole": {
            "x": [HOLE_X0, HOLE_X1],
            "y": [HOLE_Y0, HOLE_Y1],
            "z": [DECK_Z0, DECK_Z1],
        },
        "pieces": [
            {"id": SID_BASE, "bbox": [DECK_X0, DECK_Y0, DECK_Z0, DECK_X1, HOLE_Y0, DECK_Z1]},
            {"id": SID_BASE + 7, "bbox": [DECK_X0, HOLE_Y1, DECK_Z0, DECK_X1, DECK_Y1, DECK_Z1]},
            {"id": SID_BASE + 14, "bbox": [HOLE_X1, HOLE_Y0, DECK_Z0, DECK_X1, HOLE_Y1, DECK_Z1]},
        ],
        "solid_count_before": len(list(VMF.parse(backup / "maze_alone_pre_notch.vmf").iter_wbrushes())),
        "solid_count_after": len(solids),
    }
    OUT_JSON.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())




