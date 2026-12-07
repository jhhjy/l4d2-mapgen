# -*- coding: utf-8 -*-
"""把 11 图细节计划写入 VMF 和 BSP 的 ENTITIES lump。

只改实体文本：不重编译 VBSP/VVIS/VRAD，所以几何、PVS、nav、碰撞都不变。
BSP 用原 lump 逐块复制重建，除 ENTITIES 外的 lump 字节和哈希保持不变。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
DEFAULT_PLAN = ROOT / "reports" / "all_maps_detail_plan_20261122.json"
DEFAULT_BACKUP = ROOT / "maps" / "_all_details_backup_20261122"
DEFAULT_OUT = ROOT / "reports" / "all_maps_details_install_20261122.json"

# 给每台车/每堆杂物一个自然朝向；小道具按 0–90 度散开。
ANGLES = {
    "c2_abandoned_taxi": 300,
    "c3_abandoned_hatch": 200,
    "c1_detail_trash": 17,
    "c2_detail_trash": 63,
    "c3_detail_trash": 38,
    "m1_detail_trash": 22,
    "m2_detail_crate": 41,
    "m3_detail_crate": 14,
    "maze_detail_trash": 55,
    "maze_detail_pallet": 12,
    "i1_detail_crate": 33,
    "i2_detail_pallet": 9,
    "i3_detail_trash": 74,
    "wheat_detail_hay": 90,
    "wheat_detail_pallet": 21,
    "c2_detail_dumpster": 15,
    "c3_detail_dumpster": 160,
    "maze_detail_box1": 20,
    "maze_detail_box2": 55,
    "i3_detail_tire": 0,
}

ENTITY_RE = re.compile(r"entity\s*\{[^{}]*\}", re.S)
BSP_BLOCK_RE = re.compile(r"\{[^{}]*\}", re.S)


def sha1(data: bytes) -> str:
    return hashlib.sha1(data).hexdigest().upper()


def read_text(path: Path) -> str:
    """按原样读取，保留 CRLF。"""
    with path.open("r", encoding="utf-8", newline="") as f:
        return f.read()


def write_text(path: Path, text: str) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        f.write(text)


def max_id(text: str) -> int:
    ids = [int(x) for x in re.findall(r'"id"\s+"(\d+)"', text)]
    return max(ids) if ids else 0


def replace_origin_in_entity(text: str, targetname: str, origin: str) -> tuple[str, bool]:
    """按 entity 块精确替换 targetname 对应实体的 origin。"""
    changed = False

    def repl(match: re.Match) -> str:
        nonlocal changed
        block = match.group(0)
        if f'"targetname" "{targetname}"' not in block:
            return block
        new_block, n = re.subn(r'("origin"\s+")[^"]*(")', lambda m: m.group(1) + origin + m.group(2), block, count=1)
        if n:
            changed = True
        return new_block

    return ENTITY_RE.sub(repl, text), changed


def replace_origin_in_bsp(text: str, targetname: str, origin: str) -> tuple[str, bool]:
    """BSP 的 ENTITIES lump 没有 entity 关键字，块直接以 { 开头。"""
    changed = False

    def repl(match: re.Match) -> str:
        nonlocal changed
        block = match.group(0)
        if f'"targetname" "{targetname}"' not in block:
            return block
        new_block, n = re.subn(r'("origin"\s+")[^"]*(")', lambda m: m.group(1) + origin + m.group(2), block, count=1)
        if n:
            changed = True
        return new_block

    return BSP_BLOCK_RE.sub(repl, text), changed


def make_entity(entity_id: int, target: str, model: str, x: float, y: float, z: float, yaw: float = 0, classname: str = "prop_dynamic") -> str:
    """返回 BSP 风格的实体块（不带 entity 关键字）；写 VMF 时再补 entity。

    classname 默认 prop_dynamic；对 cardboard_box04、wood_pallet001a 等
    只认 prop_physics 的模型，计划里显式写 prop_dynamic_override，避免进图静默消失。
    """
    return (
        "{\n"
        f'\t"id" "{entity_id}"\n'
        f'\t"classname" "{classname}"\n'
        f'\t"angles" "0 {yaw:g} 0"\n'
        '\t"fademaxdist" "2000"\n'
        '\t"modelscale" "1.0"\n'
        f'\t"origin" "{x:g} {y:g} {z:g}"\n'
        '\t"renderamt" "255"\n'
        '\t"rendercolor" "255 255 255"\n'
        '\t"skin" "0"\n'
        '\t"solid" "0"\n'
        '\t"spawnflags" "0"\n'
        f'\t"targetname" "{target}"\n'
        f'\t"model" "{model}"\n'
        "}\n"
    )


def append_entities(text: str, entities: list[str]) -> str:
    """插到根对象最后一个 } 之前。"""
    pos = text.rfind("}")
    if pos < 0:
        raise ValueError("找不到 VMF/ENTITIES 的根 }")
    body = "".join(entities)
    if not text[:pos].endswith("\n"):
        body = "\n" + body
    return text[:pos] + body + text[pos:]


def parse_lumps(data: bytes) -> tuple[bytearray, list[tuple[int, int, int, bytes]]]:
    if data[:4] != b"VBSP":
        raise ValueError("不是 VBSP")
    # L4D2 的 BSP v21 在 version 后还有 4 字节 flags，lump 表从偏移 12 开始。
    header = bytearray(data[:1036])
    lumps = []
    for i in range(64):
        off, length, ver, fourcc = struct.unpack_from("<iii4s", data, 12 + i * 16)
        lumps.append((off, length, ver, fourcc))
    return header, lumps


def rebuild_bsp(data: bytes, new_entities: bytes) -> tuple[bytes, dict]:
    """把新 ENTITIES 追加到文件末尾，只改 ENTITIES 的偏移/长度。

    这样所有原有 lump 的文件偏移一字节不动，内部绝对偏移、PVS、物理、
    光照、pakfile 全部保持原样，是比“逐块重排”更安全的做法。
    """
    header, lumps = parse_lumps(data)
    old_hashes = {i: (off, length, sha1(data[off:off + length])) for i, (off, length, _v, _f) in enumerate(lumps) if i != 0 and length}
    pad = (-len(data)) % 16
    new_off = len(data) + pad
    out = bytearray(data) + b"\0" * pad + new_entities
    struct.pack_into("<ii", header, 12, new_off, len(new_entities))
    out[:1036] = header

    # 校验除 ENTITIES 外的每个 lump 仍在原偏移，且字节完全一致
    _, new_lumps = parse_lumps(bytes(out))
    for i, (new_loff, new_len, _v, _f) in enumerate(new_lumps):
        if i == 0 or not new_len:
            continue
        old_off, old_len, old_hash = old_hashes[i]
        if new_loff != old_off or new_len != old_len:
            raise RuntimeError(f"lump {i} 偏移/长度被改变: {old_off}/{old_len} -> {new_loff}/{new_len}")
        if sha1(bytes(out[new_loff:new_loff + new_len])) != old_hash:
            raise RuntimeError(f"lump {i} 字节被改变")

    return bytes(out), {
        "entity_lump_len": len(new_entities),
        "entity_lump_offset": new_off,
        "lump_hashes_preserved": len(old_hashes),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--maps", nargs="*", default=None, help="只处理这些图；默认全部")
    ap.add_argument("--plan", default=str(DEFAULT_PLAN), help="落点计划 JSON")
    ap.add_argument("--backup", default=str(DEFAULT_BACKUP), help="备份目录")
    ap.add_argument("--out", default=str(DEFAULT_OUT), help="安装结果 JSON")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    plan_path = Path(args.plan)
    backup = Path(args.backup)
    out_path = Path(args.out)
    backup.mkdir(parents=True, exist_ok=True)
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    # 兼容两种计划格式：直接以地图名为 key，或带 batch/date/maps 元数据。
    plan_maps = plan.get("maps", plan)
    fixes = plan.get("c1_existing_fixes", [])
    results = []

    for map_name, cfg in plan_maps.items():
        if map_name == "c1_existing_fixes":
            continue
        if args.maps and map_name not in args.maps:
            continue
        vmf_path = Path(cfg["vmf"])
        bsp_path = Path(cfg["bsp"])
        vmf = read_text(vmf_path)
        data = bsp_path.read_bytes()

        # c1 两台旧车贴地修正（只对 c1 生效）
        if map_name == "skyscraper_c1":
            for fix in fixes:
                vmf, ok1 = replace_origin_in_entity(vmf, fix["target"], f'{fix["x"]:g} {fix["y"]:g} {fix["z"]:g}')
                if not ok1:
                    print(f"[WARN] {map_name} VMF 找不到 {fix['target']}")

        header, lumps = parse_lumps(data)
        ent_off, ent_len, _, _ = lumps[0]
        ent = data[ent_off:ent_off + ent_len].decode("latin-1").rstrip("\x00")
        for fix in fixes if map_name == "skyscraper_c1" else []:
            ent, ok2 = replace_origin_in_bsp(ent, fix["target"], f'{fix["x"]:g} {fix["y"]:g} {fix["z"]:g}')
            if not ok2:
                print(f"[WARN] {map_name} BSP 找不到 {fix['target']}")

        next_id = max(max_id(vmf), max_id(ent)) + 1
        new_entities = []
        new_vmf_entities = []
        for item in cfg["add"]:
            target = item["target"]
            if f'"targetname" "{target}"' in vmf or f'"targetname" "{target}"' in ent:
                print(f"[SKIP] {map_name} 已存在 {target}")
                continue
            block = make_entity(next_id, target, item["model"], item["x"], item["y"], item["z"],
                                item.get("yaw", ANGLES.get(target, 0)),
                                item.get("classname", "prop_dynamic"))
            next_id += 1
            new_entities.append(block)
            new_vmf_entities.append("entity\n" + block)

        new_vmf = append_entities(vmf, new_vmf_entities) if new_vmf_entities else vmf
        new_ent = (ent.rstrip() + "\n" + "".join(new_entities) + "\x00").encode("latin-1")
        new_bsp, meta = rebuild_bsp(data, new_ent)

        before_ent_blocks = len(BSP_BLOCK_RE.findall(ent))
        after_ent_blocks = len(BSP_BLOCK_RE.findall(new_ent.decode("latin-1")))
        result = {
            "map": map_name,
            "vmf": str(vmf_path),
            "bsp": str(bsp_path),
            "added": [
                e["target"]
                for e in cfg["add"]
                if ('"targetname" "%s"' % e["target"]) not in vmf
            ],
            "bsp_before": len(data),
            "bsp_after": len(new_bsp),
            "ent_before": ent_len,
            "ent_after": len(new_ent),
            "ent_blocks_before": before_ent_blocks,
            "ent_blocks_after": after_ent_blocks,
            "bsp_sha1_before": sha1(data),
            "bsp_sha1_after": sha1(new_bsp),
            "entity_sha1_before": sha1(data[ent_off:ent_off + ent_len]),
            "entity_sha1_after": sha1(new_ent),
            "pvs_sha1_before": None,
            "pvs_sha1_after": None,
            "meta": meta,
        }
        # LUMP_VISIBILITY 的索引是 4（0 ENTITIES, 1 PLANES, 2 TEXDATA, 3 VERTEXES, 4 VISIBILITY）
        for idx, key in ((4, "pvs_sha1_before"),):
            off, length, _, _ = lumps[idx]
            result[key] = sha1(data[off:off + length])
        _, new_lumps = parse_lumps(new_bsp)
        off, length, _, _ = new_lumps[4]
        result["pvs_sha1_after"] = sha1(new_bsp[off:off + length])

        print(
            f"{map_name:15s} add={len(result['added']):2d} BSP {len(data):,}->{len(new_bsp):,} "
            f"ENT {ent_len:,}->{len(new_ent):,} blocks {before_ent_blocks}->{after_ent_blocks} "
            f"PVS {result['pvs_sha1_before'][:8]}->{result['pvs_sha1_after'][:8]}"
        )

        if not args.dry_run:
            b_vmf = backup / f"{vmf_path.name}.before-details.vmf"
            b_bsp = backup / f"{bsp_path.name}.before-details.bsp"
            if not b_vmf.exists():
                b_vmf.write_bytes(vmf_path.read_bytes())
            if not b_bsp.exists():
                b_bsp.write_bytes(bsp_path.read_bytes())
            write_text(vmf_path, new_vmf)
            bsp_path.write_bytes(new_bsp)

        results.append(result)

    out_path = Path(out_path)
    if not args.dry_run:
        out_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[WRITE] {out_path}")
    else:
        print("[DRY-RUN] 未写入任何文件")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
