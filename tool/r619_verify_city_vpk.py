#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =====================================================================
# r619_verify_city_vpk.py —— R619 城市三关自包含 VPK 的独立校验器
# =====================================================================
# 校验层次（任何一层失败都会写进 JSON 并返回退出码 1）：
#   1) 逐条目：srctools.vpk.VPK 实际条目集合与 manifest 完全一致（无缺失/无多余），
#      每个条目字节数与 SHA256 既等于 manifest 也等于源文件。
#   2) 地图：三张 BSP 魔数为 VBSP；三份 NAV 魔数为 FEEDFACE 且 offset12==BSP 长度。
#   3) 路径规范：包内不允许 maps/*.assets/ 旧挂载路径、反斜杠、.. 路径穿越。
#   4) 依赖闭包独立复算：重新解析三图 VMF 与包内全部 VMT，确认
#      · 每个自定义材质/贴花/夜空盒/模型/脚本引用都在 VPK 内；
#      · 每个 VMT 的贴图依赖要么在 VPK 内，要么是官方游戏已有贴图；
#      · 包内每张自定义 VTF 都被 VMT 实际引用（无孤儿贴图）。
#   5) 元数据：addoninfo / mission 三章顺序 / README 关键字段。
#   6) 脚本：VPK 内 urban_random.nut 与 c1 规范版逐字节一致，且三图脚本仅 SEED_HINT 不同。
#   7) 外部引用告警：VMF 引用但官方游戏也不存在的模型路径（例如历史错误路径
#      models/props_de_prodigy/...）单独记入 external_missing_refs，不伪装成已修复；
#      all_match 只代表「包内容与自定义闭包全部通过」，external_refs_complete 另列。
#
# 用法：
#   python r619_verify_city_vpk.py --vpk <vp k> --manifest <json> --stage <stage>
#       --work-root <R613工作根> --game-root <L4D2根> --out <verify json>
# =====================================================================
from __future__ import annotations

import argparse
import hashlib
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

from srctools.vpk import VPK

LEVELS = ("city_c1", "city_c2", "city_c3")
SKY_FACES = ("bk", "dn", "ft", "lf", "rt", "up")
TEXTURE_KEYS = {
    "$basetexture", "$bumpmap", "$envmapmask", "$detail", "$selfillummask",
    "$hdrcompressedtexture", "$blendmodulatetexture", "$reflecttexture",
    "$refracttexture", "$normalmap", "$hdrbasetexture", "$hdrbumpmap",
    "$phongexponenttexture", "$ssbump",
}
SKIP_TEXTURES = {"", "env_cubemap", "env_cubemap_box", "#"}

# VMF / VMT 解析正则（与打包器分开实现，保持独立复算；VMT 键允许带引号或不带引号）
PAIR_RE = re.compile(r'(?:"([^"]+)"|([A-Za-z$%][A-Za-z0-9_$%]*))\s+"([^"]*)"')
MATERIAL_RE = re.compile(r'"material"\s+"([^"]+)"', re.I)
MODEL_RE = re.compile(r'"model"\s+"([^"]+)"', re.I)
VSCRIPT_RE = re.compile(r'"vscripts"\s+"([^"]+)"', re.I)
SKYNAME_RE = re.compile(r'"skyname"\s+"([^"]+)"', re.I)
INFODECAL_RE = re.compile(r'"classname"\s+"infodecal"[\s\S]{0,400}?"texture"\s+"([^"]+)"', re.I)


def sha256_bytes(data: bytes) -> str:
    """返回字节串 SHA256 大写十六进制。"""
    return hashlib.sha256(data).hexdigest().upper()


def sha256_file(path: Path) -> tuple[int, str]:
    """返回文件 (字节数, SHA256 大写)，分块读取。"""
    h = hashlib.sha256()
    size = 0
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
            size += len(chunk)
    return size, h.hexdigest().upper()


class OfficialIndex:
    """官方游戏资源索引（所有 *_dir.vpk 条目 + left4dead2/pak01_dir 解包目录）。"""

    def __init__(self, game_root: Path) -> None:
        self.loose_root = game_root / "left4dead2" / "pak01_dir"
        self.vpk_names: set[str] = set()
        for vpk_path in sorted(game_root.rglob("*_dir.vpk")):
            try:
                for fi in VPK(str(vpk_path)):
                    self.vpk_names.add(fi.name.replace("\\", "/").lower())
            except Exception:
                continue

    def exists(self, rel: str) -> bool:
        """判断相对路径在官方资源中是否存在。"""
        rel = rel.replace("\\", "/").lower()
        return rel in self.vpk_names or (self.loose_root / rel).is_file()


def parse_vmf_refs(vmf: Path) -> dict:
    """读取 VMF 中实际引用的材质、贴花、天空盒、模型与 VScript。"""
    text = vmf.read_text(encoding="utf-8", errors="replace")
    model_list = [m.strip().lower() for m in MODEL_RE.findall(text)]
    return {
        "materials": sorted({m.strip().lower() for m in MATERIAL_RE.findall(text)}),
        "decals": sorted({m.strip().lower() for m in INFODECAL_RE.findall(text)}),
        "skynames": sorted({m.strip().lower() for m in SKYNAME_RE.findall(text)}),
        "models": sorted(set(model_list)),
        # 模型实际引用次数（按图统计，用于外部缺失引用计数）
        "model_counts": dict(Counter(model_list)),
        "vscripts": sorted({m.strip().lower() for m in VSCRIPT_RE.findall(text)}),
    }


def parse_vmt_text(text: str) -> list[tuple[str, str]]:
    """解析 VMT 文本：去 // 注释后提取带引号或无引号 key + "value" 对。"""
    text = re.sub(r"//[^\n]*", "", text)
    return [(m.group(1) or m.group(2), m.group(3)) for m in PAIR_RE.finditer(text)]


def normalize_tex(val: str) -> str:
    """把 VMT 贴图值归一化成相对 materials/ 的路径（不含 .vtf 后缀）。"""
    val = val.strip().lower().replace("\\", "/")
    if val.startswith("materials/"):
        val = val[len("materials/"):]
    if val.endswith(".vtf"):
        val = val[:-4]
    return val


def main() -> int:
    """校验主流程。"""
    ap = argparse.ArgumentParser()
    ap.add_argument("--vpk", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--stage", required=True)
    ap.add_argument("--work-root", required=True)
    ap.add_argument("--game-root", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    vpk_path = Path(args.vpk)
    manifest_path = Path(args.manifest)
    stage = Path(args.stage)
    work_root = Path(args.work_root)
    game_root = Path(args.game_root)
    out_path = Path(args.out)

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected_entries = {e["vpk_path"].lower(): e for e in manifest["entries"]}

    # 1) 读取 VPK 全部条目（小写键；记录重复条目）
    vpk = VPK(str(vpk_path))
    actual: dict[str, object] = {}
    duplicate_entries: list[str] = []
    for fi in vpk:
        name = fi.name.replace("\\", "/").lower()
        if name in actual:
            duplicate_entries.append(name)
        actual[name] = fi
    actual_names = sorted(actual.keys())
    expected_names = sorted(expected_entries.keys())
    missing = sorted(set(expected_names) - set(actual_names))
    extra = sorted(set(actual_names) - set(expected_names))

    # 2) 路径规范：禁止旧 maps/*.assets 挂载路径、反斜杠、绝对路径、..
    bad_paths = []
    for name in actual_names:
        if "\\" in name or name.startswith("/") or ".." in name.split("/"):
            bad_paths.append({"name": name, "reason": "路径含反斜杠/绝对路径/.."})
        parts = name.split("/")
        if len(parts) >= 2 and parts[0] == "maps" and parts[1].endswith(".assets"):
            bad_paths.append({"name": name, "reason": "仍使用未挂载的 maps/*.assets 路径"})

    # 3) 逐条目校验（VPK 字节 vs manifest vs 源文件）
    entry_results = []
    actual_bytes: dict[str, bytes] = {}
    ok_entries = not missing and not extra and not duplicate_entries and not bad_paths
    kind_counts: dict[str, int] = defaultdict(int)
    kind_bytes: dict[str, int] = defaultdict(int)
    for name in expected_names:
        exp = expected_entries[name]
        kind = exp["kind"]
        kind_counts[kind] += 1
        rec = {
            "name": name, "kind": kind, "manifest_bytes": exp["bytes"], "manifest_sha256": exp["sha256"],
            "source": exp["source"],
        }
        src = Path(exp["source"])
        rec["source_exists"] = src.is_file()
        if rec["source_exists"]:
            src_bytes, src_sha = sha256_file(src)
            rec["source_match_manifest"] = (src_bytes == exp["bytes"] and src_sha == exp["sha256"])
        else:
            rec["source_match_manifest"] = False
        if name in actual:
            data = actual[name].read()
            actual_bytes[name] = data
            rec["vpk_bytes"] = len(data)
            rec["vpk_sha256"] = sha256_bytes(data)
            rec["match_manifest"] = (
                len(data) == exp["bytes"] and rec["vpk_sha256"] == exp["sha256"]
            )
            kind_bytes[kind] += len(data)
            rec["ok"] = rec["match_manifest"] and rec["source_match_manifest"]
        else:
            rec["ok"] = False
            rec["reason"] = "VPK 中缺失"
        entry_results.append(rec)
        ok_entries = ok_entries and rec["ok"]

    # 4) 地图魔数与 NAV 头部
    map_checks = {}
    ok_maps = True
    for level in LEVELS:
        bsp_name = f"maps/{level}.bsp"
        nav_name = f"maps/{level}.nav"
        bsp_data = actual_bytes.get(bsp_name, b"")
        nav_data = actual_bytes.get(nav_name, b"")
        bsp_ok = bsp_data[:4] == b"VBSP"
        nav_hdr = {"ok": False}
        if len(nav_data) >= 16:
            magic, ver, subver, bsp_size = struct.unpack("<4I", nav_data[:16])
            nav_hdr = {
                "ok": magic == 0xFEEDFACE and bsp_size == len(bsp_data),
                "magic": f"0x{magic:08X}", "version": ver, "subversion": subver,
                "nav_bsp_size": bsp_size, "vpk_bsp_bytes": len(bsp_data),
            }
        map_checks[level] = {
            "bsp_bytes": len(bsp_data), "bsp_sha256": sha256_bytes(bsp_data) if bsp_data else None,
            "magic_vbsp": bsp_ok,
            "nav_bytes": len(nav_data), "nav_sha256": sha256_bytes(nav_data) if nav_data else None,
            "nav_header": nav_hdr,
        }
        ok_maps = ok_maps and bsp_ok and nav_hdr["ok"]

    # 5) 官方资源索引 + 独立复算 VMF 引用闭包
    official = OfficialIndex(game_root)
    vpk_names = set(actual_names)
    vmf_refs = {}
    for n, level in enumerate(LEVELS, start=1):
        vmf = work_root / f"c{n}" / "gen" / f"{level}.vmf"
        if not vmf.is_file():
            raise FileNotFoundError(f"缺少 VMF：{vmf}")
        vmf_refs[f"c{n}"] = parse_vmf_refs(vmf)

    missing_refs: list[dict] = []
    official_vmt_refs: dict[str, list[str]] = defaultdict(list)
    official_model_refs: dict[str, list[str]] = {}
    external_missing_models: dict[str, dict] = defaultdict(lambda: {"kind": "official_model", "maps": [], "counts": {}})
    covered_custom_materials: dict[str, list[str]] = {}
    covered_script_refs: list[str] = []

    # 5.1 VMF material 与 infodecal
    for map_key, refs in vmf_refs.items():
        for mat in refs["materials"]:
            vkey = f"materials/{mat}.vmt"
            if vkey in vpk_names:
                covered_custom_materials.setdefault(mat, []).append(map_key)
            elif official.exists(vkey):
                if map_key not in official_vmt_refs[vkey]:
                    official_vmt_refs[vkey].append(map_key)
            else:
                missing_refs.append({"map": map_key, "kind": "material", "name": mat, "expected": vkey})
        for dec in refs["decals"]:
            vkey = f"materials/{dec}.vmt"
            if vkey in vpk_names:
                covered_custom_materials.setdefault(dec, []).append(map_key)
            elif official.exists(vkey):
                if map_key not in official_vmt_refs[vkey]:
                    official_vmt_refs[vkey].append(map_key)
            else:
                missing_refs.append({"map": map_key, "kind": "decal", "name": dec, "expected": vkey})
        # 5.2 夜空盒 6 面 VMT
        for sky in refs["skynames"]:
            for face in SKY_FACES:
                vkey = f"materials/skybox/{sky}{face}.vmt"
                if vkey not in vpk_names:
                    missing_refs.append({"map": map_key, "kind": "skybox", "name": f"{sky}{face}", "expected": vkey})
        # 5.3 模型 / sprite 材质（按实际引用次数统计）
        for m, cnt in sorted(refs["model_counts"].items()):
            if m.endswith(".vmt"):
                # sprite 材质名可能带 materials/ 前缀：统一去掉前缀与 .vmt 后缀后再查 VPK/官方
                mat = m[len("materials/"):] if m.startswith("materials/") else m
                mat = mat[:-4]
                vkey = f"materials/{mat}.vmt"
                if vkey in vpk_names:
                    covered_custom_materials.setdefault(mat, []).append(map_key)
                elif official.exists(vkey):
                    if map_key not in official_vmt_refs[vkey]:
                        official_vmt_refs[vkey].append(map_key)
                else:
                    missing_refs.append({"map": map_key, "kind": "sprite_material", "name": m, "expected": vkey})
                continue
            model_rel = m if m.endswith(".mdl") else m + ".mdl"
            base = model_rel[:-4]
            # 是否按自定义模型打包：四件套任一在 VPK 中即要求四件套完整
            any_part = any(f"{base}.{ext}" in vpk_names for ext in ("mdl", "vvd", "dx90.vtx", "phy"))
            if any_part:
                for ext in ("mdl", "vvd", "dx90.vtx", "phy"):
                    part = f"{base}.{ext}"
                    if part not in vpk_names:
                        missing_refs.append({"map": map_key, "kind": "model_part", "name": m, "expected": part})
                # 自定义模型同名材质
                model_dir = str(Path(model_rel).parent).replace("\\", "/")
                mat_vmt = f"materials/{model_dir}/{Path(model_rel).stem}.vmt"
                if mat_vmt not in vpk_names:
                    missing_refs.append({"map": map_key, "kind": "model_material", "name": m, "expected": mat_vmt})
            elif official.exists(model_rel):
                official_model_refs.setdefault(model_rel, [])
                if map_key not in official_model_refs[model_rel]:
                    official_model_refs[model_rel].append(map_key)
            else:
                rec = external_missing_models[model_rel]
                if map_key not in rec["maps"]:
                    rec["maps"].append(map_key)
                rec["counts"][map_key] = rec["counts"].get(map_key, 0) + cnt
        # 5.4 VScript
        for s in refs["vscripts"]:
            rel = f"scripts/vscripts/{s}.nut"
            if rel in vpk_names:
                if rel not in covered_script_refs:
                    covered_script_refs.append(rel)
            else:
                missing_refs.append({"map": map_key, "kind": "vscript", "name": s, "expected": rel})

    # 6) 包内 VMT 贴图闭包与 VTF 孤儿检查
    vmt_text_deps: dict[str, set[str]] = defaultdict(set)
    vmt_official_deps: dict[str, list[str]] = defaultdict(list)
    vmt_missing_deps: list[dict] = []
    vmts_without_texture: list[str] = []
    referenced_vtfs: set[str] = set()
    referenced_official_vtfs: set[str] = set()
    for name in actual_names:
        if not name.startswith("materials/") or not name.endswith(".vmt"):
            continue
        text = actual_bytes[name].decode("utf-8-sig", errors="replace")
        pairs = parse_vmt_text(text)
        tex_count = 0
        for k, v in pairs:
            if k.strip().lower() not in TEXTURE_KEYS:
                continue
            val = v.strip().lower()
            if val in SKIP_TEXTURES or val.startswith("#"):
                continue
            val = normalize_tex(val)
            if not val:
                continue
            tex_count += 1
            vt = f"materials/{val}.vtf"
            if vt in vpk_names:
                referenced_vtfs.add(vt)
                vmt_text_deps[name].add(vt)
            elif official.exists(vt):
                referenced_official_vtfs.add(vt)
                if vt not in vmt_official_deps[name]:
                    vmt_official_deps[name].append(vt)
            else:
                vmt_missing_deps.append({"vmt": name, "dep": vt, "raw": v})
        if tex_count == 0:
            vmts_without_texture.append(name)

    all_vtfs_in_vpk = {n for n in actual_names if n.startswith("materials/") and n.endswith(".vtf")}
    orphan_vtfs = sorted(all_vtfs_in_vpk - referenced_vtfs)
    ok_vmt_closure = not vmt_missing_deps and not vmts_without_texture and not orphan_vtfs

    # 7) 脚本口径：VPK 内脚本应为 c1 规范版，三图仅 SEED_HINT 不同
    script_path = "scripts/vscripts/urban_random.nut"
    script_meta = {"vpk_present": script_path in vpk_names}
    if script_meta["vpk_present"]:
        vpk_script_bytes = actual_bytes.get(script_path, b"")
        script_meta["vpk_sha256"] = sha256_bytes(vpk_script_bytes)
        script_meta["vpk_bytes"] = len(vpk_script_bytes)
        per_map = {}
        seeds = {}
        norm_text = None
        for n in (1, 2, 3):
            p = work_root / f"c{n}" / "gen" / f"city_c{n}.assets" / script_path
            if p.is_file():
                b = p.read_bytes()
                per_map[f"c{n}"] = sha256_bytes(b)
                text = b.decode("utf-8-sig")
                m = re.search(r"SEED_HINT\s*<-\s*(\d+)\s*;", text)
                seeds[f"c{n}"] = int(m.group(1)) if m else None
                norm = re.sub(r"SEED_HINT\s*<-\s*\d+\s*;", "SEED_HINT <- N;", text)
                norm = re.sub(r"// Seed hint:\s*\d+", "// Seed hint: N", norm)
                if n == 1:
                    norm_text = norm
                    script_meta["canonical_c1_match"] = (sha256_bytes(b) == script_meta["vpk_sha256"])
                else:
                    if norm != norm_text:
                        script_meta["normalize_failed_map"] = f"c{n}"
        script_meta["per_map_sha256"] = per_map
        script_meta["seed_hints"] = seeds
        script_meta["only_seed_hint_differs"] = all(
            v is not None for v in seeds.values()
        ) and script_meta.get("normalize_failed_map") is None
        script_meta["ok"] = bool(script_meta.get("canonical_c1_match")) and script_meta["only_seed_hint_differs"]
    else:
        script_meta["ok"] = False

    # 8) 元数据文本检查
    def vpk_text(name: str) -> str:
        """读取 VPK 内文本条目并解码，缺失返回空串。"""
        if name not in actual_bytes:
            return ""
        return actual_bytes[name].decode("utf-8-sig", errors="replace")

    mission_text = vpk_text("missions/city_r619.txt")
    addon_text = vpk_text("addoninfo.txt")
    readme_text = vpk_text("readme_install.txt")
    mission_ok = all(tok in mission_text for tok in ("cityr619", "city_c1", "city_c2", "city_c3"))
    pos = [mission_text.find(x) for x in ("city_c1", "city_c2", "city_c3")]
    mission_order_ok = mission_ok and -1 not in pos and pos == sorted(pos)
    addon_ok = all(tok in addon_text for tok in ("R619", "city_r619", "AddonInfo"))
    readme_ok = all(tok in readme_text for tok in ("addons", "city_r619_campaign.vpk", "materials/", "models/", "scripts/vscripts/urban_random.nut"))
    meta_ok = mission_order_ok and addon_ok and readme_ok

    # 9) 汇总
    external_missing = {k: v for k, v in sorted(external_missing_models.items())}
    manifest_missing = manifest.get("external_missing_refs", {})
    # manifest 与独立复算的外部缺失引用需要一致
    external_consistent = (set(manifest_missing.keys()) == set(external_missing.keys())) and all(
        manifest_missing[k].get("counts", {}) == external_missing[k]["counts"]
        for k in external_missing
    )
    custom_closure_ok = (
        not missing_refs and ok_vmt_closure and script_meta.get("ok", False)
        and any(n.startswith("materials/") for n in actual_names)
    )
    all_match = (
        ok_entries and ok_maps and meta_ok and custom_closure_ok and external_consistent
        and not duplicate_entries and not bad_paths
    )
    vpk_size, vpk_sha = sha256_file(vpk_path)
    result = {
        "vpk": str(vpk_path),
        "vpk_bytes": vpk_size,
        "vpk_sha256": vpk_sha,
        "entries_expected": len(expected_names),
        "entries_actual": len(actual_names),
        "entries_kind_counts": dict(sorted(kind_counts.items())),
        "entries_kind_bytes": dict(sorted(kind_bytes.items())),
        "missing": missing,
        "extra": extra,
        "duplicate_entries": duplicate_entries,
        "bad_paths": bad_paths,
        "all_entries_ok": ok_entries,
        "map_checks": map_checks,
        "maps_ok": ok_maps,
        "custom_material_refs": {
            "unique_custom_materials_in_vpk": len(covered_custom_materials),
            "refs": {k: sorted(set(v)) for k, v in sorted(covered_custom_materials.items())},
        },
        "official_vmt_refs": {k: sorted(v) for k, v in sorted(official_vmt_refs.items())},
        "official_model_refs": {k: sorted(v) for k, v in sorted(official_model_refs.items())},
        "external_missing_refs": external_missing,
        "external_missing_refs_match_manifest": external_consistent,
        "external_refs_complete": len(external_missing) == 0,
        "missing_vmf_refs": missing_refs,
        "vmt_closure": {
            "vpk_vmt_count": sum(1 for n in actual_names if n.startswith("materials/") and n.endswith(".vmt")),
            "vpk_vtf_count": len(all_vtfs_in_vpk),
            "referenced_custom_vtfs": len(referenced_vtfs),
            "referenced_official_vtfs": len(referenced_official_vtfs),
            "official_vtf_refs": sorted(referenced_official_vtfs),
            "orphan_vtfs": orphan_vtfs,
            "missing_vmt_deps": vmt_missing_deps,
            "vmts_without_texture": vmts_without_texture,
            "ok": ok_vmt_closure,
        },
        "script": script_meta,
        "metadata_checks": {
            "mission_ok": mission_ok,
            "mission_order_ok": mission_order_ok,
            "addon_ok": addon_ok,
            "readme_ok": readme_ok,
            "meta_ok": meta_ok,
        },
        "custom_closure_ok": custom_closure_ok,
        "all_match": bool(all_match),
        "entry_results": entry_results,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    # 控制台摘要
    print(f"VPK={vpk_path}")
    print(f"BYTES={vpk_size} SHA256={vpk_sha}")
    print(f"ENTRIES expected={len(expected_names)} actual={len(actual_names)} missing={len(missing)} extra={len(extra)} duplicates={len(duplicate_entries)} bad_paths={len(bad_paths)}")
    print("KINDS " + " ".join(f"{k}={v}" for k, v in sorted(kind_counts.items())))
    print(f"MAPS_OK={ok_maps} NAV_HEADER=" + ",".join(f"{k}:{v['nav_header']['ok']}" for k, v in map_checks.items()))
    print(f"CUSTOM_MATERIAL_REFS={len(covered_custom_materials)} OFFICIAL_VMT_REFS={len(official_vmt_refs)}")
    print(f"VMT_CLOSURE vtms={result['vmt_closure']['vpk_vmt_count']} vtfs={len(all_vtfs_in_vpk)} referenced={len(referenced_vtfs)} official_vtfs={len(referenced_official_vtfs)} orphans={len(orphan_vtfs)} missing_deps={len(vmt_missing_deps)}")
    print(f"SCRIPT canonical_c1={script_meta.get('canonical_c1_match')} only_seed_hint={script_meta.get('only_seed_hint_differs')} seeds={script_meta.get('seed_hints')}")
    if external_missing:
        print(f"WARN_EXTERNAL_MISSING_REFS={len(external_missing)} (official assets absent from game, not packaged)")
        for rel, rec in external_missing.items():
            print(f"  - {rel} counts={rec['counts']}")
    print(f"META mission={mission_order_ok} addon={addon_ok} readme={readme_ok}")
    print(f"ALL_MATCH={bool(all_match)} CUSTOM_CLOSURE_OK={custom_closure_ok} EXTERNAL_REFS_COMPLETE={len(external_missing) == 0}")
    return 0 if all_match else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # noqa: BLE001
        print(f"VERIFY_FAILED: {exc}", file=sys.stderr)
        sys.exit(1)