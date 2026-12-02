# -*- coding: utf-8 -*-
"""把 c1 的红色卡座 booth01 换成真正的报刊架，并移到空地。

只改 ENTITIES：VMF 与 BSP 内同一个 targetname 的 model/origin。
不重编译，几何、PVS、nav、碰撞、光照全部不动。
"""
from __future__ import annotations

import argparse
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import plan_round7 as r7
from install_all_details import (  # noqa: E402
    BSP_BLOCK_RE,
    ENTITY_RE,
    parse_lumps,
    read_text,
    rebuild_bsp,
    sha1,
    write_text,
)

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps/campaign/skyscraper_c1.vmf"
BSP = ROOT / "maps/campaign/skyscraper_c1.bsp"
TARGET = "c1_detail_newsstand"
OLD_MODEL = "models/props_downtown/booth01.mdl"
NEW_MODEL = "models/props_street/newspaper_dispensers.mdl"
NEW_ORIGIN = (-2150.0, -2030.0, 597.3179)
NEW_ANGLES = "0 90 0"
CAMERA = (-2250.0, -2400.0, 700.0)
YAW = 90.0
BACKUP = ROOT / "maps/_all_details_round8_backup_20261122"


def replace_entity_fields(
    text: str,
    pattern: re.Pattern,
    target: str,
    model: str,
    origin: str,
    angles: str,
) -> tuple[str, bool]:
    """在 targetname 对应的实体块里替换 model、origin 与 angles。"""
    changed = False

    def repl(match: re.Match) -> str:
        nonlocal changed
        block = match.group(0)
        if f'"targetname" "{target}"' not in block:
            return block
        block2, n1 = re.subn(r'("model"\s+")[^"]*(")', lambda m: m.group(1) + model + m.group(2), block, count=1)
        block3, n2 = re.subn(r'("origin"\s+")[^"]*(")', lambda m: m.group(1) + origin + m.group(2), block2, count=1)
        block4, n3 = re.subn(r'("angles"\s+")[^"]*(")', lambda m: m.group(1) + angles + m.group(2), block3, count=1)
        if n1 and n2 and n3:
            changed = True
        return block4

    return pattern.sub(repl, text), changed


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true", help="真正写入；默认只读校验")
    args = ap.parse_args()

    vmf_text = read_text(VMF)
    bsp_bytes = BSP.read_bytes()
    header, lumps = parse_lumps(bsp_bytes)
    ent_off, ent_len, _ver, _four = lumps[0]
    ent_text = bsp_bytes[ent_off:ent_off + ent_len].decode("latin-1").rstrip("\x00")

    m = re.search(
        r"\{[^{}]*\"targetname\"\s+\"" + re.escape(TARGET) + r"\"[^{}]*\}",
        ent_text,
        re.S,
    )
    if not m:
        raise SystemExit(f"BSP 里找不到 {TARGET}")
    old_block = m.group(0)
    old_origin_text = re.search(r'"origin"\s+"([^"]*)"', old_block).group(1)
    old_model_text = re.search(r'"model"\s+"([^"]*)"', old_block).group(1)
    print(f"[OLD] {TARGET} model={old_model_text} origin={old_origin_text}")
    if old_model_text != OLD_MODEL:
        print(f"[WARN] 预期旧模型 {OLD_MODEL}，实际 {old_model_text}")

    # 校验新点：贴地、四角、机位视线/FOV、离其它道具的距离。
    hmin, hmax = r7.model_hull(NEW_MODEL)
    x, y, z = NEW_ORIGIN
    ref_floor = z + hmin[2] - 0.5
    bsp = r7.BSP(BSP)
    floor = r7.find_floor(bsp, x, y, ref_floor + 500, ref_floor)
    floor_z, mat = floor if floor else (None, None)
    floor_ok = floor_z is not None and abs(floor_z - ref_floor) <= 2.0
    # 模型转到 yaw 90 后，长边沿 X；四角必须按旋转后的包围盒查，
    # 否则会把花坛壁当成空地（第一次就踩了这个坑）。
    half_x = max(abs(hmin[1]), abs(hmax[1])) + 4
    half_y = max(abs(hmin[0]), abs(hmax[0])) + 4
    corners_ok = True
    for sx in (-1, 0, 1):
        for sy in (-1, 0, 1):
            if sx == 0 and sy == 0:
                continue
            if (
                r7.solid_at(bsp, x + sx * half_x, y + sy * half_y, z + 5)
                or r7.solid_at(bsp, x + sx * half_x, y + sy * half_y, z + 20)
            ):
                corners_ok = False
    center_ok = not r7.solid_at(bsp, x, y, z + 5)
    los = r7.line_of_sight(bsp, CAMERA, (x, y, z + 40))
    fov = r7.fov_ok(CAMERA, YAW, (x, y, z + 40))
    old_x, old_y, _old_z = [float(v) for v in old_origin_text.split()[:3]]
    nearest = None
    for px, py, pz, pm, _pc in r7.existing_props(BSP):
        # 排除旧卡座自身。
        if pm == OLD_MODEL and abs(px - old_x) < 1 and abs(py - old_y) < 1:
            continue
        if abs(pz - floor_z) > 160:
            continue
        dist = math.hypot(px - x, py - y)
        if nearest is None or dist < nearest[0]:
            nearest = (dist, pm)
    print(
        f"[CHECK] floor={floor_z} mat={mat} floor_ok={floor_ok} "
        f"corners={corners_ok} center={center_ok} los={los} fov={fov} "
        f"nearest={None if nearest is None else round(nearest[0], 1)} "
        f"{None if nearest is None else nearest[1]}"
    )
    if not all([floor_ok, corners_ok, center_ok, los, fov]) or nearest is None or nearest[0] < 65:
        raise SystemExit("新报刊架落点校验未通过，停止写入")

    origin_s = f"{x:g} {y:g} {z:g}"
    new_vmf, vmf_changed = replace_entity_fields(vmf_text, ENTITY_RE, TARGET, NEW_MODEL, origin_s, NEW_ANGLES)
    new_ent_text, ent_changed = replace_entity_fields(ent_text, BSP_BLOCK_RE, TARGET, NEW_MODEL, origin_s, NEW_ANGLES)
    if not vmf_changed or not ent_changed:
        raise SystemExit(f"替换失败 VMF={vmf_changed} ENT={ent_changed}")
    new_ent_bytes = (new_ent_text.rstrip() + "\x00").encode("latin-1")
    new_bsp, meta = rebuild_bsp(bsp_bytes, new_ent_bytes)

    pvs_before = sha1(bsp_bytes[lumps[4][0]:lumps[4][0] + lumps[4][1]])
    _, new_lumps = parse_lumps(new_bsp)
    pvs_after = sha1(new_bsp[new_lumps[4][0]:new_lumps[4][0] + new_lumps[4][1]])
    if pvs_before != pvs_after:
        raise SystemExit(f"PVS 哈希变化 {pvs_before} -> {pvs_after}")
    print(
        f"[OK] BSP {len(bsp_bytes):,}->{len(new_bsp):,} "
        f"ENT {ent_len:,}->{len(new_ent_bytes):,} PVS {pvs_before[:8]} 不变"
    )

    if args.write:
        BACKUP.mkdir(parents=True, exist_ok=True)
        b_vmf = BACKUP / "skyscraper_c1.vmf.before-round8.vmf"
        b_bsp = BACKUP / "skyscraper_c1.bsp.before-round8.bsp"
        if not b_vmf.exists():
            b_vmf.write_bytes(vmf_text.encode("utf-8"))
        if not b_bsp.exists():
            b_bsp.write_bytes(bsp_bytes)
        write_text(VMF, new_vmf)
        BSP.write_bytes(new_bsp)
        print(f"[WRITE] {VMF}")
        print(f"[WRITE] {BSP}")
    else:
        print("[DRY-RUN] 未写入")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
