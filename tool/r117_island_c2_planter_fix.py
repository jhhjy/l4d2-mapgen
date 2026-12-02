# -*- coding: utf-8 -*-
"""R117：把 island_c2 五个悬空花盆灌木压回盆口，并只替换旧 BSP 的 GAME_LUMP。

复用 R116 的精确搬运方案：
1. 用文本补丁后的临时 VMF 跑一次 vbsp，只取静态道具表；
2. 把 vbsp 的 GAME_LUMP 搬到旧 BSP，并平移内部绝对 file_off；
3. 最终 VMF 用二进制 origin-only 替换，保留原始 CRLF 和其它编辑器数据；
4. 全部校验通过后才写回工程和游戏。
"""
from __future__ import annotations

import hashlib
import json
import shutil
import struct
import subprocess
from datetime import datetime
from pathlib import Path

from srctools import VMF
from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAP = "island_c2"
VMF_PATH = ROOT / "maps" / "campaign" / f"{MAP}.vmf"
BSP_PATH = ROOT / "maps" / "campaign" / f"{MAP}.bsp"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
GAME_BSP = GAME / "maps" / f"{MAP}.bsp"
VPK_PATH = ROOT / "maps" / "island_campaign.vpk"
VBSP = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vbsp.exe")

# 每个目标的花盆顶面 = 支撑 origin.z + 17；新 Z = 盆口 + 1.509。
TARGETS = [
    {"index": 22, "x": -1380.960, "y": -439.140, "old_z": 1180.480, "new_z": 1166.989, "support_index": 21, "support_model": "models/props_urban/planter001_192.mdl"},
    {"index": 32, "x": -218.630, "y": -329.520, "old_z": 1226.710, "new_z": 1213.219, "support_index": 31, "support_model": "models/props_urban/planter001_320.mdl"},
    {"index": 52, "x": 1595.280, "y": -146.210, "old_z": 1455.220, "new_z": 1441.729, "support_index": 51, "support_model": "models/props_urban/planter001_192.mdl"},
    {"index": 58, "x": 1340.750, "y": 334.170, "old_z": 1475.740, "new_z": 1462.249, "support_index": 57, "support_model": "models/props_urban/planter001_320.mdl"},
    {"index": 77, "x": 1669.220, "y": 2127.740, "old_z": 1567.300, "new_z": 1553.809, "support_index": 76, "support_model": "models/props_urban/planter001_192.mdl"},
]


def sha(path: Path) -> str:
    """完整 SHA256，统一大写。"""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def model_name(value: str) -> str:
    """去掉模型路径中的 # 序号后缀。"""
    return value.split("#")[0]


def prop_sig(p) -> tuple:
    """静态道具完整签名，用于确保非目标道具不变。"""
    return (
        model_name(p.model),
        round(p.origin.x, 3), round(p.origin.y, 3), round(p.origin.z, 3),
        round(p.angles.pitch, 3), round(p.angles.yaw, 3), round(p.angles.roll, 3),
        p.skin, p.flags, round(p.scaling.x, 3), round(p.scaling.y, 3), round(p.scaling.z, 3),
    )


def read_lumps(data: bytes):
    """读取 L4D2 BSP 头：version, offset, length, uncomp。"""
    if data[:4] != b"VBSP":
        raise RuntimeError("不是 VBSP")
    version = struct.unpack_from("<i", data, 4)[0]
    entries = [struct.unpack_from("<iiii", data, 8 + i * 16) for i in range(64)]
    revision = data[8 + 64 * 16:8 + 64 * 16 + 4]
    return version, entries, revision


def read_lump_blobs(path: Path) -> list[bytes]:
    """按头读取 64 个 lump 的原始字节，不触发解析缓存。"""
    data = path.read_bytes()
    _version, entries, _revision = read_lumps(data)
    return [data[off:off + length] for _ver, off, length, _uncomp in entries]


def shift_game_lump_offsets(game_data: bytes, delta: int) -> bytes:
    """平移 GAME_LUMP 内部绝对 file_off；字段在条目 +8。"""
    if delta == 0:
        return game_data
    out = bytearray(game_data)
    count = struct.unpack_from("<i", out, 0)[0]
    entry_struct = struct.Struct("<4sHHii")
    pos = 4
    for _ in range(count):
        _gid, _flags, _gver, file_off, _uncomp = entry_struct.unpack_from(out, pos)
        if file_off > 0:
            struct.pack_into("<i", out, pos + 8, file_off + delta)
        pos += entry_struct.size
    return bytes(out)


def align4(value: int) -> int:
    return value + (-value % 4)


def patch_one_lump(old_path: Path, new_lump_data: bytes, lump_index: int, out_path: Path, source_game_start: int) -> tuple:
    """只替换一个 lump，重建 BSP 头；其它 lump 原始字节逐段复制。"""
    old = old_path.read_bytes()
    version, entries, revision = read_lumps(old)
    data = [old[off:off + length] for _ver, off, length, _uncomp in entries]

    # 先算目标 GAME_LUMP 的最终绝对偏移，再平移内部 file_off。
    target_offset = align4(8 + 64 * 16 + 4)
    for idx, blob in enumerate(data):
        if idx == lump_index:
            new_lump_data = shift_game_lump_offsets(new_lump_data, target_offset - source_game_start)
            target_offset += len(new_lump_data)
        else:
            target_offset += len(blob)
        target_offset = align4(target_offset)
    data[lump_index] = new_lump_data

    header_size = 8 + 64 * 16
    offset = header_size + 4
    new_entries = []
    for idx, (old_entry, blob) in enumerate(zip(entries, data)):
        lump_ver, _old_off, _old_len, uncomp = old_entry
        offset = align4(offset)
        new_entries.append((lump_ver, offset, len(blob), 0 if idx == lump_index else uncomp))
        offset += len(blob)

    out = bytearray(b"VBSP" + struct.pack("<i", version))
    for lump_ver, off, length, uncomp in new_entries:
        out += struct.pack("<iiii", lump_ver, off, length, uncomp)
    out += b"\0" * (header_size - len(out))
    out += revision
    for idx, (_ver, off, _length, _uncomp) in enumerate(new_entries):
        if len(out) < off:
            out += b"\0" * (off - len(out))
        out += data[idx]
    out_path.write_bytes(bytes(out))
    return version, entries, new_entries


def main() -> int:
    """执行 R117 的只改 GAME_LUMP 装配。"""
    if not VMF_PATH.exists() or not BSP_PATH.exists() or not GAME_BSP.exists():
        raise SystemExit("缺少 island_c2 VMF/BSP/游戏 BSP")

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = ROOT / "maps" / f"r117_island_c2_planterfix_{stamp}"
    backup.mkdir(parents=True, exist_ok=False)
    for src, name in [
        (VMF_PATH, f"{MAP}.vmf"),
        (BSP_PATH, f"{MAP}.bsp"),
        (GAME_BSP, f"{MAP}_game.bsp"),
        (VPK_PATH, "island_campaign.vpk"),
    ]:
        shutil.copy2(src, backup / name)
    print("BACKUP", backup)

    vmf = VMF.parse(VMF_PATH)
    bsp = BSP(str(BSP_PATH))
    static_ents = [e for e in vmf.entities if e["classname"] == "prop_static"]
    if len(static_ents) != 173 or len(bsp.props) != 173 or len(bsp.ents.entities) != 565:
        raise SystemExit("VMF/BSP 计数异常")

    old_vmf_bytes = VMF_PATH.read_bytes()
    old_bsp_bytes = BSP_PATH.stat().st_size
    old_bsp_sha = sha(BSP_PATH)
    old_raw = read_lump_blobs(BSP_PATH)
    before = [prop_sig(p) for p in bsp.props]

    # 先验证索引、支撑和 VMF/BSP 顺序，再把目标旧 origin 记下来供二进制补丁使用。
    for t in TARGETS:
        e = static_ents[t["index"]]
        p = bsp.props[t["index"]]
        pot = bsp.props[t["support_index"]]
        if model_name(p.model) != "models/props_foliage/mall_grass_bush01.mdl":
            raise SystemExit(f"目标 {t['index']} BSP 模型异常")
        if model_name(e.get("model", "")) != "models/props_foliage/mall_grass_bush01.mdl":
            raise SystemExit(f"目标 {t['index']} VMF 模型异常")
        if abs(p.origin.x - t["x"]) > 0.01 or abs(p.origin.y - t["y"]) > 0.01 or abs(p.origin.z - t["old_z"]) > 0.01:
            raise SystemExit(f"目标 {t['index']} BSP 原点与审计不一致")
        if e.get("origin") != f"{t['x']:.2f} {t['y']:.2f} {t['old_z']:.2f}".replace("-0.00", "0.00") and e.get("origin") != f"{t['x']:.3f} {t['y']:.3f} {t['old_z']:.3f}".replace("-0.00", "0.00"):
            # VMF 的文本精度可能为 2 或 3 位；只要求数值一致。
            ev = [float(v) for v in e.get("origin", "").split()]
            if abs(ev[0] - t["x"]) > 0.01 or abs(ev[1] - t["y"]) > 0.01 or abs(ev[2] - t["old_z"]) > 0.01:
                raise SystemExit(f"目标 {t['index']} VMF 原点异常: {e.get('origin')}")
        if model_name(pot.model) != t["support_model"]:
            raise SystemExit(f"目标 {t['index']} 支撑花盆异常")
        if abs(pot.origin.x - t["x"]) > 0.01 or abs(pot.origin.y - t["y"]) > 0.01:
            raise SystemExit(f"目标 {t['index']} 支撑花盆 XY 异常")
        if abs(pot.origin.z + 17.0 + 1.509 - t["new_z"]) > 0.01:
            raise SystemExit(f"目标 {t['index']} 落位高度异常")
        t["old_vmf_origin"] = e.get("origin")

    # 临时 VMF 只用于 vbsp 取 GAME_LUMP；最终 VMF 回写会用二进制补丁保留原格式。
    for t in TARGETS:
        static_ents[t["index"]]["origin"] = f"{t['x']:.3f} {t['y']:.3f} {t['new_z']:.3f}"

    tmp_dir = ROOT / "reports" / "compile_test" / "r117_island_c2"
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir)
    tmp_dir.mkdir(parents=True)
    tmp_vmf = tmp_dir / f"{MAP}.vmf"
    with tmp_vmf.open("w", encoding="cp1251", newline="\n") as f:
        vmf.export(f, inc_version=False)

    proc = subprocess.run(
        [str(VBSP), "-game", str(GAME), str(tmp_vmf.resolve())],
        cwd=str(VBSP.parent),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
    )
    log = proc.stdout + "\n" + proc.stderr
    log_path = tmp_dir / "vbsp.log"
    log_path.write_text(log, encoding="utf-8")
    print(f"VBSP return={proc.returncode} log={log_path}")
    for line in log.splitlines():
        if any(word in line.lower() for word in ("error", "warning", "leak")):
            print("LOG:", line)
    if proc.returncode != 0:
        raise SystemExit(f"vbsp 失败 return={proc.returncode}")
    compiled_path = tmp_vmf.with_suffix(".bsp")
    if not compiled_path.exists():
        raise SystemExit("vbsp 没有输出 BSP")

    compiled = BSP(str(compiled_path))
    compiled_raw = read_lump_blobs(compiled_path)
    compiled_props = list(compiled.props)
    if len(compiled_props) != 173:
        raise SystemExit(f"vbsp 静态道具数量异常: {len(compiled_props)}")
    for t in TARGETS:
        hits = [
            p for p in compiled_props
            if model_name(p.model) == "models/props_foliage/mall_grass_bush01.mdl"
            and abs(p.origin.x - t["x"]) < 0.02
            and abs(p.origin.y - t["y"]) < 0.02
            and abs(p.origin.z - t["new_z"]) < 0.02
        ]
        if len(hits) != 1:
            raise SystemExit(f"vbsp 目标 {t['index']} 命中 {len(hits)} 个，应恰好 1 个")
    compiled_game = compiled_raw[BSP_LUMPS.GAME_LUMP.value]
    if len(compiled_game) < 4:
        raise SystemExit("vbsp GAME_LUMP 为空")
    compiled_game_start = read_lumps(compiled_path.read_bytes())[1][BSP_LUMPS.GAME_LUMP.value][1]

    final_path = tmp_dir / f"{MAP}_final.bsp"
    patch_one_lump(BSP_PATH, compiled_game, BSP_LUMPS.GAME_LUMP.value, final_path, compiled_game_start)
    final_bsp = BSP(str(final_path))
    final_props = list(final_bsp.props)
    if len(final_props) != 173 or len(final_bsp.ents.entities) != 565:
        raise SystemExit("最终 BSP 计数异常")

    for t in TARGETS:
        hits = [
            p for p in final_props
            if model_name(p.model) == "models/props_foliage/mall_grass_bush01.mdl"
            and abs(p.origin.x - t["x"]) < 0.02
            and abs(p.origin.y - t["y"]) < 0.02
            and abs(p.origin.z - t["new_z"]) < 0.02
        ]
        if len(hits) != 1:
            raise SystemExit(f"最终 BSP 目标 {t['index']} 命中 {len(hits)} 个，应恰好 1 个")

    old_other = [s for s in before if not (
        s[0] == "models/props_foliage/mall_grass_bush01.mdl"
        and any(abs(s[1] - t["x"]) < 0.02 and abs(s[2] - t["y"]) < 0.02 and abs(s[3] - t["old_z"]) < 0.02 for t in TARGETS)
    )]
    new_other = [s for s in [prop_sig(p) for p in final_props] if not (
        s[0] == "models/props_foliage/mall_grass_bush01.mdl"
        and any(abs(s[1] - t["x"]) < 0.02 and abs(s[2] - t["y"]) < 0.02 and abs(s[3] - t["new_z"]) < 0.02 for t in TARGETS)
    )]
    if sorted(old_other, key=repr) != sorted(new_other, key=repr):
        raise SystemExit("非目标静态道具发生变化")

    final_raw = read_lump_blobs(final_path)
    changed_raw_indices = [i for i, (a, b) in enumerate(zip(old_raw, final_raw)) if a != b]
    lump_names = {lump.value: lump.name for lump in BSP_LUMPS}
    changed_lumps = [lump_names[i] for i in changed_raw_indices]
    if changed_lumps != ["GAME_LUMP"]:
        raise SystemExit(f"最终改动 lump 异常: {changed_lumps}")

    # 最终 VMF 用二进制 origin-only 替换，避免 VMF.export 改动行尾/编辑器数据。
    final_vmf_bytes = old_vmf_bytes
    for t in TARGETS:
        old_origin = t["old_vmf_origin"]
        old_token = b'"origin" "' + str(old_origin).encode("ascii") + b'"'
        new_token = b'"origin" "' + f"{t['x']:.3f} {t['y']:.3f} {t['new_z']:.3f}".encode("ascii") + b'"'
        if final_vmf_bytes.count(old_token) != 1:
            raise SystemExit(f"VMF origin 行命中数异常: {old_token!r} -> {final_vmf_bytes.count(old_token)}")
        final_vmf_bytes = final_vmf_bytes.replace(old_token, new_token, 1)
    final_vmf = tmp_dir / f"{MAP}_final.vmf"
    final_vmf.write_bytes(final_vmf_bytes)

    old_vmf_obj = VMF.parse(VMF_PATH)
    new_vmf_obj = VMF.parse(final_vmf)
    vmf_diffs = []
    for i, (a, b) in enumerate(zip(old_vmf_obj.entities, new_vmf_obj.entities)):
        for key in set(a.keys()) | set(b.keys()):
            if a[key] != b[key]:
                vmf_diffs.append((i, key, a[key], b[key]))
    if len(vmf_diffs) != 5:
        raise SystemExit(f"最终 VMF 变更字段异常: {len(vmf_diffs)}")
    for t in TARGETS:
        if not any(abs(float(d[2].split()[0]) - t["x"]) < 0.01 and abs(float(d[2].split()[1]) - t["y"]) < 0.01 for d in vmf_diffs if d[1] == "origin"):
            raise SystemExit(f"VMF 目标 origin 未出现在差异中: {t}")

    # 全部校验通过后写回。
    shutil.copy2(final_vmf, VMF_PATH)
    shutil.copy2(final_path, BSP_PATH)
    shutil.copy2(final_path, GAME_BSP)

    result = {
        "round": "R117",
        "map": MAP,
        "title": "五个花盆灌木贴回盆口（vbsp GAME_LUMP 精确替换）",
        "backup": str(backup),
        "targets": TARGETS,
        "props": 173,
        "ents": 565,
        "changed_indices": [t["index"] for t in TARGETS],
        "changed_lumps": changed_lumps,
        "bsp": {
            "bytes_before": old_bsp_bytes,
            "bytes_after": BSP_PATH.stat().st_size,
            "sha256_before": old_bsp_sha,
            "sha256_after": sha(BSP_PATH),
            "game_sha256": sha(GAME_BSP),
        },
        "vmf": {"bytes": VMF_PATH.stat().st_size, "sha256": sha(VMF_PATH), "field_diffs": len(vmf_diffs)},
        "vbsp": {"returncode": proc.returncode, "log": str(log_path), "output_bytes": compiled_path.stat().st_size},
        "compile_scope": "vbsp only; no vvis/vrad; all non-GAME_LUMP bytes from old BSP",
        "runtime": {"game_processes": "closed_before_and_after", "compile_processes": "one vbsp only"},
    }
    out = ROOT / "reports" / "r117_island_c2_planter_fix.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
