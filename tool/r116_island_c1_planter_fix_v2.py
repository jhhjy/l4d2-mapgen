# -*- coding: utf-8 -*-
"""R116 v2：用单图 vbsp 生成正确的静态道具表，再只替换旧 BSP 的 GAME_LUMP。

为什么不用 BSP.save：
- srctools 的 save 会重新序列化多个几何 lump；即使视觉正确，也无法证明
  其它 lump 字节未变。
- 本脚本只从 vbsp 产物提取 GAME_LUMP（静态道具位置在这里），其余所有
  lump（几何、实体、光照、PVS、PAKFILE）继续使用旧 BSP 的原始字节。
"""
from __future__ import annotations

import hashlib
import json
import shutil
import struct
import subprocess
from datetime import datetime
from pathlib import Path

from srctools import VMF, Vec
from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAP = "island_c1"
VMF_PATH = ROOT / "maps" / "campaign" / f"{MAP}.vmf"
BSP_PATH = ROOT / "maps" / "campaign" / f"{MAP}.bsp"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
GAME_BSP = GAME / "maps" / f"{MAP}.bsp"
VPK_PATH = ROOT / "maps" / "island_campaign.vpk"
VBSP = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vbsp.exe")

TARGETS = [
    {"index": 20, "x": 1434.740, "y": 1246.290, "old_z": 564.600, "new_z": 551.109, "support_index": 19, "support_model": "models/props_urban/planter001_192.mdl", "support_z": 549.600},
    {"index": 30, "x": 985.680, "y": 2042.770, "old_z": 382.330, "new_z": 368.839, "support_index": 29, "support_model": "models/props_urban/planter001_320.mdl", "support_z": 367.330},
    {"index": 48, "x": -228.590, "y": 1814.790, "old_z": 300.480, "new_z": 286.989, "support_index": 47, "support_model": "models/props_urban/planter001_192.mdl", "support_z": 285.480},
    {"index": 78, "x": -2099.810, "y": 868.600, "old_z": 666.200, "new_z": 652.709, "support_index": 77, "support_model": "models/props_urban/planter001_192.mdl", "support_z": 651.200},
]


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def model_name(value: str) -> str:
    return value.split("#")[0]


def prop_sig(p) -> tuple:
    return (
        model_name(p.model),
        round(p.origin.x, 3), round(p.origin.y, 3), round(p.origin.z, 3),
        round(p.angles.pitch, 3), round(p.angles.yaw, 3), round(p.angles.roll, 3),
        p.skin, p.flags, round(p.scaling.x, 3), round(p.scaling.y, 3), round(p.scaling.z, 3),
    )


def read_lumps(data: bytes):
    """读取 L4D2 BSP 头：VBSP/版本 + 64 个 lump（字段顺序 version, offset, length, uncomp）。"""
    if data[:4] != b"VBSP":
        raise RuntimeError("不是 VBSP")
    version = struct.unpack_from("<i", data, 4)[0]
    entries = []
    for i in range(64):
        lump_ver, offset, length, uncomp = struct.unpack_from("<iiii", data, 8 + i * 16)
        entries.append((lump_ver, offset, length, uncomp))
    revision = data[8 + 64 * 16:8 + 64 * 16 + 4]
    return version, entries, revision


def read_lump_blobs(path: Path) -> list[bytes]:
    """按 BSP 头读取 64 个 lump 的原始字节，不触发 srctools 的解析缓存。"""
    data = path.read_bytes()
    _version, entries, _revision = read_lumps(data)
    return [data[off:off + length] for _ver, off, length, _uncomp in entries]


def shift_game_lump_offsets(game_data: bytes, delta: int) -> bytes:
    """BSP 的 game-lump 内部 file_off 是绝对文件偏移；搬移 GAME_LUMP 时必须按 delta 平移。"""
    if delta == 0:
        return game_data
    out = bytearray(game_data)
    count = struct.unpack_from("<i", out, 0)[0]
    entry_struct = struct.Struct("<4sHHii")
    pos = 4
    for _ in range(count):
        _gid, _flags, _gver, file_off, _uncomp = entry_struct.unpack_from(out, pos)
        # 只平移真实数据，零偏移的占位项保持 0。
        if file_off > 0:
            struct.pack_into("<i", out, pos + 8, file_off + delta)
        pos += entry_struct.size
    return bytes(out)


def align4(value: int) -> int:
    return value + (-value % 4)


def patch_one_lump(
    old_path: Path,
    new_lump_data: bytes,
    lump_index: int,
    out_path: Path,
    source_game_start: int | None = None,
) -> tuple:
    """只替换一个 lump，重建 L4D2 BSP 头；其它 lump 原始字节逐段复制。"""
    old = old_path.read_bytes()
    version, entries, revision = read_lumps(old)
    data = [old[off:off + length] for _ver, off, length, _uncomp in entries]

    # 先计算目标 lump 的最终绝对偏移，再把 game-lump 内部 file_off 平移过去。
    target_offset = align4(8 + 64 * 16 + 4)
    for idx, blob in enumerate(data):
        if idx == lump_index:
            if source_game_start is not None:
                new_lump_data = shift_game_lump_offsets(new_lump_data, target_offset - source_game_start)
            target_offset += len(new_lump_data)
        else:
            target_offset += len(blob)
        target_offset = align4(target_offset)
    data[lump_index] = new_lump_data

    header_size = 8 + 64 * 16
    offset = header_size + 4  # 头部后紧跟 4 字节 map revision
    new_entries = []
    for idx, (old_entry, blob) in enumerate(zip(entries, data)):
        lump_ver, _old_off, _old_len, uncomp = old_entry
        if offset % 4:
            offset += 4 - (offset % 4)
        # 替换的 GAME_LUMP 是未压缩原始数据；其它 lump 保留原 uncomp 标记。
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
    if not VMF_PATH.exists() or not BSP_PATH.exists() or not GAME_BSP.exists():
        raise SystemExit("缺少 island_c1 VMF/BSP/游戏 BSP")

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = ROOT / "maps" / f"r116_island_c1_planterfix_v2_{stamp}"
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
    if len(static_ents) != 606 or len(bsp.props) != 606 or len(bsp.ents.entities) != 1160:
        raise SystemExit("VMF/BSP 计数异常")
    old_bsp_bytes = BSP_PATH.stat().st_size
    old_bsp_sha = sha(BSP_PATH)
    old_raw = read_lump_blobs(BSP_PATH)
    before = [prop_sig(p) for p in bsp.props]

    for t in TARGETS:
        e = static_ents[t["index"]]
        p = bsp.props[t["index"]]
        pot = bsp.props[t["support_index"]]
        if model_name(p.model) != "models/props_foliage/mall_grass_bush01.mdl":
            raise SystemExit(f"目标 {t['index']} BSP 模型异常")
        if model_name(e.get("model", "")) != "models/props_foliage/mall_grass_bush01.mdl":
            raise SystemExit(f"目标 {t['index']} VMF 模型异常")
        if abs(p.origin.x - t["x"]) > 0.01 or abs(p.origin.y - t["y"]) > 0.01 or abs(p.origin.z - t["old_z"]) > 0.01:
            raise SystemExit(f"目标 {t['index']} 当前原点与审计不一致")
        if model_name(pot.model) != t["support_model"]:
            raise SystemExit(f"目标 {t['index']} 支撑花盆异常")
        if abs(pot.origin.x - t["x"]) > 0.01 or abs(pot.origin.y - t["y"]) > 0.01:
            raise SystemExit(f"目标 {t['index']} 支撑花盆 XY 异常")
        if abs((t["new_z"] - t["support_z"]) - 1.509) > 0.01:
            raise SystemExit(f"目标 {t['index']} 落位高度异常")

    for t in TARGETS:
        e = static_ents[t["index"]]
        e["origin"] = f"{t['x']:.3f} {t['y']:.3f} {t['new_z']:.3f}"

    tmp_dir = ROOT / "reports" / "compile_test" / f"r116_{MAP}_v2"
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir)
    tmp_dir.mkdir(parents=True)
    tmp_vmf = tmp_dir / f"{MAP}.vmf"
    with tmp_vmf.open("w", encoding="cp1251", newline="\n") as f:
        vmf.export(f, inc_version=False)

    # 只跑 vbsp；不跑 vvis/vrad。之后只取 GAME_LUMP，光照/PVS/几何使用旧 BSP。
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
    if len(compiled_props) != 606:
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

    # 用旧 BSP 的全部 lump，只替换 GAME_LUMP；内部绝对偏移同步平移。
    final_path = tmp_dir / f"{MAP}_final.bsp"
    patch_one_lump(BSP_PATH, compiled_game, BSP_LUMPS.GAME_LUMP.value, final_path, compiled_game_start)
    final_bsp = BSP(str(final_path))
    final_props = list(final_bsp.props)
    if len(final_props) != 606 or len(final_bsp.ents.entities) != 1160:
        raise SystemExit("最终 BSP 计数异常")

    # vbsp 可能重排静态道具顺序，因此按“模型+XY+新Z”逐目标验证，不依赖索引。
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
    # 除 4 个目标外，其它 602 个道具的完整签名必须一一对应。
    old_other = [s for s in before if not (
        s[0] == "models/props_foliage/mall_grass_bush01.mdl"
        and any(abs(s[1] - t["x"]) < 0.02 and abs(s[2] - t["y"]) < 0.02 and abs(s[3] - t["old_z"]) < 0.02 for t in TARGETS)
    )]
    new_other = [s for s in [prop_sig(p) for p in final_props] if not (
        s[0] == "models/props_foliage/mall_grass_bush01.mdl"
        and any(abs(s[1] - t["x"]) < 0.02 and abs(s[2] - t["y"]) < 0.02 and abs(s[3] - t["new_z"]) < 0.02 for t in TARGETS)
    )]
    old_other = sorted(old_other, key=repr)
    new_other = sorted(new_other, key=repr)
    if old_other != new_other:
        raise SystemExit("非目标静态道具发生变化")
    final_raw = read_lump_blobs(final_path)
    changed_raw_indices = [i for i, (a, b) in enumerate(zip(old_raw, final_raw)) if a != b]
    lump_names = {lump.value: lump.name for lump in BSP_LUMPS}
    changed_lumps = [lump_names[i] for i in changed_raw_indices]
    if changed_lumps != ["GAME_LUMP"]:
        raise SystemExit(f"最终改动 lump 异常: {changed_lumps}")
    changed_indices = [t["index"] for t in TARGETS]

    # 全部校验通过后才写回工程和游戏；VMF 写入临时版本以保持 Hammer 可编辑。
    shutil.copy2(tmp_vmf, VMF_PATH)
    shutil.copy2(final_path, BSP_PATH)
    shutil.copy2(final_path, GAME_BSP)

    result = {
        "round": "R116",
        "map": MAP,
        "title": "四个花盆灌木贴回盆口（vbsp GAME_LUMP 精确替换）",
        "backup": str(backup),
        "targets": TARGETS,
        "props": 606,
        "ents": 1160,
        "changed_indices": changed_indices,
        "changed_lumps": changed_lumps,
        "bsp": {
            "bytes_before": old_bsp_bytes,
            "bytes_after": BSP_PATH.stat().st_size,
            "sha256_before": old_bsp_sha,
            "sha256_after": sha(BSP_PATH),
            "game_sha256": sha(GAME_BSP),
        },
        "vmf": {"bytes": VMF_PATH.stat().st_size, "sha256": sha(VMF_PATH)},
        "vbsp": {"returncode": proc.returncode, "log": str(log_path), "output_bytes": compiled_path.stat().st_size},
        "compile_scope": "vbsp only; no vvis/vrad; all non-GAME_LUMP bytes from old BSP",
        "runtime": {"game_processes": "closed_before_and_after", "compile_processes": "one vbsp only"},
    }
    out = ROOT / "reports" / "r116_island_c1_planter_fix.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())