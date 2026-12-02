# -*- coding: utf-8 -*-
"""R260：给 R259 的 111 宽检修口加外侧混凝土门框、卷帘导轨和检修灯。

只做视觉收口，不动 R259 的墙洞、上步、NAV 内容或 BOT 路径：
- 门框在墙东面外侧，不进入洞口净宽；
- 卷帘导轨贴洞口南北边缘，最窄净宽仍约 99；
- 检修灯在门框东侧，照亮洞口与 z388 上步。
所有门框/导轨放 func_detail，编译时并入 world，不新增实体数量；
灯是新增 light 实体，正式 BSP 实体数预计 1153 -> 1154。
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from srctools.math import Vec
from srctools.vmf import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "campaign" / "skyscraper_c2.vmf"
STAGE = Path(r"D:\L4D2_Work\r260_portal_stage")
OUT = ROOT / "reports" / "r260_service_portal.json"

FRAME_BOXES = [
    # 首测北柱 0/3，次测去北柱后仍有 2 个 BOT 爬上 z412 边沿；
    # 本轮再移除南北门柱，只留门楣，侧向导轨保留在洞口边缘。
    ("frame_header", -3029.4, -3013.4, -351.0, -208.0, 480.0, 492.0),
]
GUIDE_BOXES = [
    # 导轨从 z388 上步顶面起，避免与 R259 上步实体重叠。
    ("guide_south", -3029.4, -3024.4, -335.0, -329.0, 388.0, 474.0),
    ("guide_north", -3029.4, -3024.4, -230.0, -224.0, 388.0, 474.0),
]
PLANE_RE = re.compile(r'"plane" "\(([^)]+)\) \(([^)]+)\) \(([^)]+)\)"')
ID_RE = re.compile(r'"id" "([0-9]+)"')


def sha(data: bytes) -> str:
    """文件 SHA256，大写。"""
    return hashlib.sha256(data).hexdigest().upper()


def block_end(src: str, open_brace: int) -> int:
    """从 `{` 开始做括号配对，返回右括号后一位。"""
    depth = 0
    quote = False
    esc = False
    for i in range(open_brace, len(src)):
        ch = src[i]
        if quote:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                quote = False
            continue
        if ch == '"':
            quote = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return i + 1
    raise ValueError("括号不配对")


def make_boxes(boxes, side_mat: str, top_mat: str, path: Path) -> list[str]:
    """用 srctools 生成 box brush，导出 scratch，返回 solid 文本。"""
    vmf = VMF()
    for _name, x0, x1, y0, y1, z0, z1 in boxes:
        prism = vmf.make_prism(Vec(x0, y0, z0), Vec(x1, y1, z1), side_mat)
        prism.top.mat = top_mat
        prism.bottom.mat = "TOOLS/TOOLSNODRAW"
        vmf.add_brush(prism)
    STAGE.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        vmf.export(handle)
    text = path.read_text(encoding="utf-8")
    blocks = []
    for match in re.finditer(r"\bsolid\s*\{", text):
        start = match.start()
        end = block_end(text, text.index("{", start))
        blocks.append(text[start:end])
    if len(blocks) != len(boxes):
        raise RuntimeError(f"{path} 生成 {len(blocks)} 个 solid，预期 {len(boxes)}")
    return blocks


def renumber(block: str, next_id: list[int]) -> str:
    """对 solid/brush/side id 连续重编号。"""
    def sub(_match):
        value = next_id[0]
        next_id[0] += 1
        return f'"id" "{value}"'

    return ID_RE.sub(sub, block)


def entity_text(ent_id: int, classname: str, targetname: str, solids: list[str]) -> str:
    """拼一个 func_detail 实体。"""
    return "\n".join([
        "entity",
        "{",
        f'\t"id" "{ent_id}"',
        f'\t"classname" "{classname}"',
        f'\t"targetname" "{targetname}"',
        *solids,
        "}",
        "",
    ])


def light_text(ent_id: int) -> str:
    """拼检修灯实体。"""
    return "\n".join([
        "entity",
        "{",
        f'\t"id" "{ent_id}"',
        '\t"classname" "light"',
        '\t"targetname" "R260_SERVICE_LIGHT"',
        '\t"origin" "-3025 -280 440"',
        '\t"_light" "255 236 200 800"',
        '\t"_distance" "300"',
        '\t"style" "0"',
        '\t"spawnflags" "0"',
        "}",
        "",
    ])


def main() -> int:
    """写入门框、导轨与检修灯。"""
    raw = VMF_PATH.read_bytes()
    src = raw.decode("utf-8")
    old_sha = sha(raw)
    if "R260_SERVICE_FRAME" in src or "R260_SERVICE_LIGHT" in src:
        raise RuntimeError("VMF 已含 R260 门框/检修灯，拒绝重复注入")

    anchor = src.index('"targetname" "R259_DOOR_STEP"')
    ent_start = src.rfind("entity", 0, anchor)
    brace = src.index("{", ent_start)
    step_end = block_end(src, brace)

    frame_blocks = make_boxes(
        FRAME_BOXES, "coord2map/city_facade_concrete", "coord2map/city_facade_concrete",
        STAGE / "frame_scratch.vmf",
    )
    guide_blocks = make_boxes(
        GUIDE_BOXES, "coord2map/city_metal", "coord2map/city_metal",
        STAGE / "guide_scratch.vmf",
    )
    ids = [991001]
    frame_solids = [renumber(block, ids) for block in frame_blocks]
    ids = [991101]
    guide_solids = [renumber(block, ids) for block in guide_blocks]
    frame_entity_id = 991000
    guide_entity_id = 991100
    light_entity_id = 991200

    inserted = "\n".join([
        entity_text(frame_entity_id, "func_detail", "R260_SERVICE_FRAME", frame_solids),
        # 导轨只做视觉，不参与碰撞；避免 BOT 在洞口边缘被 5 厚竖向导轨卡住。
        entity_text(guide_entity_id, "func_illusionary", "R260_ROLLUP_GUIDES", guide_solids),
        light_text(light_entity_id),
    ])
    new_src = src[:step_end] + "\n" + inserted + src[step_end:]
    new_raw = new_src.encode("utf-8")
    VMF_PATH.write_bytes(new_raw)

    check = VMF.parse(VMF_PATH)
    funcs = [e for e in check.entities if str(e.get("classname", "")) == "func_detail"]
    lights = [e for e in check.entities if str(e.get("classname", "")) == "light"]
    if not any(str(e.get("targetname", "")) == "R260_SERVICE_FRAME" for e in funcs):
        raise RuntimeError("门框 func_detail 注入失败")
    if not any(str(e.get("targetname", "")) == "R260_ROLLUP_GUIDES" for e in check.entities):
        raise RuntimeError("卷帘导轨视觉实体注入失败")
    if not any(str(e.get("targetname", "")) == "R260_SERVICE_LIGHT" for e in lights):
        raise RuntimeError("检修灯注入失败")
    solid_delta = len(re.findall(r"\bsolid\s*\{", new_src)) - len(re.findall(r"\bsolid\s*\{", src))
    if solid_delta != 3:
        raise RuntimeError(f"solid 数量异常：净增 {solid_delta}，预期 3")

    audit = {
        "round": "R260",
        "map": "skyscraper_c2",
        "change": "concrete service portal frame + roll-up guides + inspection light",
        "old_bytes": len(raw),
        "new_bytes": len(new_raw),
        "old_sha256": old_sha,
        "new_sha256": sha(new_raw),
        "frame_boxes": [{"name": n, "bbox": [x0, y0, z0, x1, y1, z1]}
                        for n, x0, x1, y0, y1, z0, z1 in FRAME_BOXES],
        "guide_boxes": [{"name": n, "bbox": [x0, y0, z0, x1, y1, z1]}
                        for n, x0, x1, y0, y1, z0, z1 in GUIDE_BOXES],
        "light": {"origin": [-3025, -280, 440], "_light": "255 236 200 800", "_distance": "300"},
        "entity_ids": {"frame": frame_entity_id, "guides": guide_entity_id, "light": light_entity_id},
        "solid_count": len(re.findall(r"\bsolid\s*\{", new_src)),
        "func_detail_count": len(funcs),
        "light_count": len(lights),
        "scratch_frame": str(STAGE / "frame_scratch.vmf"),
        "scratch_guide": str(STAGE / "guide_scratch.vmf"),
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
