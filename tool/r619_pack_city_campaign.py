#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =====================================================================
# r619_pack_city_campaign.py —— R619 城市三关战役「自包含」VPK 打包器
# =====================================================================
# 背景（为什么重写打包，而不是沿用 R614 打包脚本）：
#   1) R614 把每图 <map>.assets 放进 maps/city_cN.assets/ 子目录，但 Source 引擎
#      只从 VPK 根目录的 materials/ models/ scripts/ 等标准路径挂载资源，不会自动
#      把 maps/*.assets 当挂载点——实拍能显示只是因为游戏 loose 目录里恰好有旧版材质。
#   2) R619-M4~M7 升级后的地面/立面/窗玻璃/室内/亮窗 VTF 与 VMT 全部只在 repo 和
#      游戏 loose，R614 包内仍是 R613 的 32 文件旧资产。
#   3) 本脚本从三图 VMF 的「真实引用」出发，递归解析 VMT 贴图依赖，生成依赖闭包，
#      把全部自定义 VMT/VTF/模型/脚本按标准路径装进 VPK 根目录，再调用游戏自带
#      vpk.exe 打包，最后调用 r619_verify_city_vpk.py 独立校验。
#
# 设计口径：
#   · 只打包，不生成、不编译、不改地图源文件；BSP/NAV 仍用 R613 最终干净基线
#     （gen/city_cN.bsp 与 gen/patched/city_cN.nav，不带实拍相机实体）。
#   · 自定义 VMT 以 repo/materials 为真源；repo 没有的定制夜空盒 VMT 从 c1 assets 读；
#     自定义 VTF 以 repo/materials 为真源，缺失时才回退 c1/c2/c3 assets。
#   · 官方 pak/loose 里的基础游戏贴图不复制进包（不夹带官方素材），只记录为外部依赖；
#     若某个外部依赖在官方游戏里也找不到，记入 external_missing_refs 警告并写报告。
#   · 三图 urban_random.nut 逐行核对只差 SEED_HINT 两行（注释与赋值），而该变量在
#     脚本中只做日志/复现提示、不参与任何事件随机；标准 VPK 只能放一份脚本，因此
#     统一采用 c1 版本并校验三图归一化后逐字节一致，在报告与 README 中披露。
#   · 旧舞台/旧 VPK 不永久删除，改名 stage_bak_* / vpk_bak_*（与 R614 同一口径）。
#
# 用法：
#   python r619_pack_city_campaign.py
#   python r619_pack_city_campaign.py --out-dir D:\L4D2_Work\_r619_city_vpk
# =====================================================================
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import struct
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

from srctools.vpk import VPK

# 与城市打包约定保持一致的基础常量
DEFAULT_WORK_ROOT = r"D:\L4D2_Work\_r613_functional_fix"
DEFAULT_OUT_DIR = r"D:\L4D2_Work\_r619_city_vpk"
DEFAULT_GAME_ROOT = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2"
DEFAULT_BASE = "city_r619_campaign"
LEVELS = ("city_c1", "city_c2", "city_c3")
SKY_FACES = ("bk", "dn", "ft", "lf", "rt", "up")

# VMT 里可能引用贴图的键（全部按小写判断）
TEXTURE_KEYS = {
    "$basetexture", "$bumpmap", "$envmapmask", "$detail", "$selfillummask",
    "$hdrcompressedtexture", "$blendmodulatetexture", "$reflecttexture",
    "$refracttexture", "$normalmap", "$hdrbasetexture", "$hdrbumpmap",
    "$phongexponenttexture", "$ssbump",
}
# 不是贴图路径的特殊取值
SKIP_TEXTURES = {"", "env_cubemap", "env_cubemap_box", "#"}

# VMT / VMF 正则：VMT 的键可能带引号也可能不带（如夜空盒 sky 着色器的 $basetexture）
PAIR_RE = re.compile(r'(?:"([^"]+)"|([A-Za-z$%][A-Za-z0-9_$%]*))\s+"([^"]*)"')
MATERIAL_RE = re.compile(r'"material"\s+"([^"]+)"', re.I)
MODEL_RE = re.compile(r'"model"\s+"([^"]+)"', re.I)
VSCRIPT_RE = re.compile(r'"vscripts"\s+"([^"]+)"', re.I)
SKYNAME_RE = re.compile(r'"skyname"\s+"([^"]+)"', re.I)
INFODECAL_RE = re.compile(r'"classname"\s+"infodecal"[\s\S]{0,400}?"texture"\s+"([^"]+)"', re.I)


def sha256_file(path: Path) -> tuple[int, str]:
    """返回文件 (字节数, SHA256 大写)，分块读取避免大文件占内存。"""
    h = hashlib.sha256()
    size = 0
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
            size += len(chunk)
    return size, h.hexdigest().upper()


def parse_vmt_pairs(path: Path) -> list[tuple[str, str]]:
    """读取 VMT 的所有键值对：去掉 // 行注释后按 "key"/无引号 key + "value" 提取。"""
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    text = re.sub(r"//[^\n]*", "", text)
    return [(m.group(1) or m.group(2), m.group(3)) for m in PAIR_RE.finditer(text)]


def parse_vmf_refs(vmf: Path) -> dict:
    """读取一张 VMF 中实际引用的材质、贴花、天空盒、模型与 VScript。"""
    text = vmf.read_text(encoding="utf-8", errors="replace")
    model_list = [m.strip().lower() for m in MODEL_RE.findall(text)]
    refs = {
        "materials": sorted({m.strip().lower() for m in MATERIAL_RE.findall(text)}),
        "decals": sorted({m.strip().lower() for m in INFODECAL_RE.findall(text)}),
        "skynames": sorted({m.strip().lower() for m in SKYNAME_RE.findall(text)}),
        "models": sorted(set(model_list)),
        # 模型实际引用次数（按图统计，用于报告缺失外部模型的数量）
        "model_counts": dict(Counter(model_list)),
        "vscripts": sorted({m.strip().lower() for m in VSCRIPT_RE.findall(text)}),
    }
    return refs


def backup_existing(path: Path, tag: str) -> Path | None:
    """已存在的旧舞台/旧 VPK 改名备份，不永久删除。"""
    if not path.exists():
        return None
    stamp = datetime.now().strftime("%Y%m%d%H%M%S")
    # 文件名包含原目录/文件名，备份名自解释（如 vpk_bak_20261224_..._city_r619_campaign.vpk）
    dst = path.with_name(f"{tag}_{stamp}_{path.name}")
    idx = 1
    while dst.exists():
        dst = path.with_name(f"{tag}_{stamp}_{idx}_{path.name}")
        idx += 1
    path.rename(dst)
    return dst


class OfficialIndex:
    """官方游戏资源索引：用于区分「基础游戏已有」与「需要打进 VPK 的自定义资源」。"""

    def __init__(self, game_root: Path) -> None:
        self.game_root = game_root
        self.l4d2 = game_root / "left4dead2"
        self.loose_root = self.l4d2 / "pak01_dir"
        self.vpk_names: set[str] = set()
        # 扫描游戏目录下所有 *_dir.vpk 的条目名（小写、正斜杠）
        for vpk_path in sorted(game_root.rglob("*_dir.vpk")):
            try:
                for fi in VPK(str(vpk_path)):
                    self.vpk_names.add(fi.name.replace("\\", "/").lower())
            except Exception:
                # 个别 DLC 索引损坏不应中断主流程；主 pak 已足够判断绝大多数资源
                continue

    def exists(self, rel: str) -> bool:
        """判断相对路径（如 materials/xxx.vmt）在官方 VPK 或解包目录是否存在。"""
        rel = rel.replace("\\", "/").lower()
        if rel in self.vpk_names:
            return True
        return (self.loose_root / rel).is_file()


class CityAssetClosure:
    """按 VMF 真实引用递归收集城市三图所需的全部自定义资源。"""

    def __init__(self, repo_root: Path, work_root: Path, game_root: Path) -> None:
        self.repo = repo_root
        self.work = work_root
        self.game = game_root
        self.official = OfficialIndex(game_root)
        # vpk 相对路径 -> 源文件绝对路径
        self.vmts: dict[str, Path] = {}
        self.vtfs: dict[str, Path] = {}
        self.models: dict[str, Path] = {}
        self.scripts: dict[str, Path] = {}
        # 引用记录与外部依赖
        self.vmf_refs: dict[str, dict] = {}
        self.official_vmt_refs: dict[str, set[str]] = defaultdict(set)
        self.official_vtf_refs: dict[str, set[str]] = defaultdict(set)
        self.official_model_refs: dict[str, set[str]] = defaultdict(set)
        self.missing_external: dict[str, dict] = defaultdict(lambda: {"kind": "", "maps": [], "counts": {}})
        self.vmt_vtf_requesters: dict[str, set[str]] = defaultdict(set)
        self.script_meta: dict = {}
        self.skybox_meta: dict = {}

    # ---------- 查找自定义源文件 ----------
    def _c1_asset(self, rel: str) -> Path:
        return self.work / "c1" / "gen" / "city_c1.assets" / rel

    def find_custom_vmt(self, name: str) -> Path | None:
        """查找自定义 VMT：repo 优先，其次 c1 assets（夜空盒 VMT 由生成器写 assets）。"""
        rel = Path("materials") / (name + ".vmt")
        for p in (self.repo / rel, self._c1_asset(rel.as_posix())):
            if p.is_file():
                return p
        return None

    def find_custom_vtf(self, tex: str) -> Path | None:
        """查找自定义 VTF：repo 优先，其次三图 assets 中任一份。"""
        rel = Path("materials") / (tex + ".vtf")
        cands = [self.repo / rel]
        for n in (1, 2, 3):
            cands.append(self.work / f"c{n}" / "gen" / f"city_c{n}.assets" / rel)
        for p in cands:
            if p.is_file():
                return p
        return None

    def find_custom_model(self, model_rel: str, ext: str) -> Path | None:
        """查找自定义模型文件：repo/tool/generated 优先，其次 c1 assets，再回退游戏 loose。"""
        base = model_rel[:-4] if model_rel.endswith(".mdl") else model_rel
        rel = f"{base}.{ext}"
        cands = [
            self.repo / "tool" / "generated" / rel,
            self._c1_asset(rel),
            self.game / "left4dead2" / rel,
        ]
        for p in cands:
            if p.is_file():
                return p
        return None

    # ---------- 添加到闭包 ----------
    def add_vmt(self, name: str) -> bool:
        name = name.strip().lower()
        if not name:
            return False
        key = f"materials/{name}.vmt"
        if key in self.vmts:
            return True
        src = self.find_custom_vmt(name)
        if src is None:
            return False
        self.vmts[key] = src
        return True

    def add_vtf(self, tex: str) -> bool:
        tex = tex.strip().lower()
        if not tex:
            return False
        key = f"materials/{tex}.vtf"
        if key in self.vtfs:
            return True
        src = self.find_custom_vtf(tex)
        if src is None:
            return False
        self.vtfs[key] = src
        return True

    def mark_missing_external(self, rel: str, kind: str, map_key: str, count: int = 1) -> None:
        """记录游戏里找不到的外部依赖（不计入自定义闭包，但必须显式告警）。"""
        rel = rel.replace("\\", "/").lower()
        rec = self.missing_external[rel]
        rec["kind"] = kind
        if map_key not in rec["maps"]:
            rec["maps"].append(map_key)
        rec["counts"][map_key] = rec["counts"].get(map_key, 0) + count

    # ---------- 主收集流程 ----------
    def collect(self) -> None:
        """解析三图 VMF，收集材质/贴花/夜空盒/模型/脚本，并递归解析 VMT 贴图。"""
        # 1) 读取三图 VMF 引用
        for n, level in enumerate(LEVELS, start=1):
            vmf = self.work / f"c{n}" / "gen" / f"{level}.vmf"
            if not vmf.is_file():
                raise FileNotFoundError(f"缺少 VMF：{vmf}")
            self.vmf_refs[f"c{n}"] = parse_vmf_refs(vmf)

        # 2) VMF 材质引用：自定义入包，官方记外部，找不到则报错
        for map_key, refs in self.vmf_refs.items():
            for mat in refs["materials"]:
                if self.add_vmt(mat):
                    continue
                if self.official.exists(f"materials/{mat}.vmt"):
                    self.official_vmt_refs[f"materials/{mat}.vmt"].add(map_key)
                else:
                    raise RuntimeError(f"材质引用既不是自定义也不在官方资源中：{mat}")

        # 3) 贴花引用（infodecal texture 字段）
        for map_key, refs in self.vmf_refs.items():
            for dec in refs["decals"]:
                if self.add_vmt(dec):
                    continue
                if self.official.exists(f"materials/{dec}.vmt"):
                    self.official_vmt_refs[f"materials/{dec}.vmt"].add(map_key)
                else:
                    raise RuntimeError(f"贴花引用既不是自定义也不在官方资源中：{dec}")

        # 4) 夜空盒：skyname → 6 面 VMT，全部为 R604 定制 VMT（引用官方天空贴图）
        for map_key, refs in self.vmf_refs.items():
            for sky in refs["skynames"]:
                for face in SKY_FACES:
                    name = f"skybox/{sky}{face}"
                    if not self.add_vmt(name):
                        raise RuntimeError(f"缺少定制夜空盒 VMT：{name}")
        # 核对三图天空盒 VMT 逐字节一致（c1/c2/c3 assets）
        sky_names = sorted({s for r in self.vmf_refs.values() for s in r["skynames"]})
        for sky in sky_names:
            parts = {}
            for face in SKY_FACES:
                rel = f"materials/skybox/{sky}{face}.vmt"
                hashes = []
                for n in (1, 2, 3):
                    p = self.work / f"c{n}" / "gen" / f"city_c{n}.assets" / rel
                    hashes.append(sha256_file(p)[1] if p.is_file() else "MISSING")
                parts[face] = {"all_identical": len(set(hashes)) == 1, "sha256": hashes[0]}
                if not parts[face]["all_identical"] or hashes[0] == "MISSING":
                    raise RuntimeError(f"三图夜空盒 VMT 不一致或缺失：{rel} -> {hashes}")
            self.skybox_meta[sky] = parts

        # 5) 模型与 sprite 材质引用
        for map_key, refs in self.vmf_refs.items():
            # 使用 model_counts（实际引用次数），不能按去重集合计数
            for m, cnt in sorted(refs["model_counts"].items()):
                if m.endswith(".vmt"):
                    # env_sprite 等把 sprite 材质名写在 "model" 字段：去掉 materials/ 前缀与 .vmt 后缀后按材质处理
                    mat_rel = m[len("materials/"):] if m.startswith("materials/") else m
                    mat_name = mat_rel[:-4]
                    if self.add_vmt(mat_name):
                        continue
                    if self.official.exists(f"materials/{mat_name}.vmt"):
                        self.official_vmt_refs[f"materials/{mat_name}.vmt"].add(map_key)
                    else:
                        raise RuntimeError(f"sprite 材质既不属于自定义也不在官方资源：{m}")
                    continue
                model_rel = m if m.endswith(".mdl") else m + ".mdl"
                # 自定义模型判定：路径在 models/coord2map/ 下，或 repo/tool/generated 有源文件
                is_custom = model_rel.startswith("models/coord2map/") or (
                    self.repo / "tool" / "generated" / model_rel
                ).is_file()
                if is_custom:
                    base = model_rel[:-4]
                    for ext in ("mdl", "vvd", "dx90.vtx", "phy"):
                        src = self.find_custom_model(model_rel, ext)
                        if src is None:
                            raise FileNotFoundError(f"缺少自定义模型文件：{base}.{ext}")
                        self.models[f"{base}.{ext}"] = src
                    # 模型同名材质（models/coord2map/ac_outdoor_clean001.vmt）
                    model_dir = str(Path(model_rel).parent).replace("\\", "/")
                    stem = Path(model_rel).stem
                    mat_name = f"{model_dir}/{stem}"
                    if self.add_vmt(mat_name):
                        continue
                    # 若同名材质不存在，记录以便人工核查（不阻断，但报告 warning）
                    self.missing_external[f"materials/{mat_name}.vmt"] = {
                        "kind": "model_material", "maps": [map_key], "counts": {map_key: 1}
                    }
                else:
                    if self.official.exists(model_rel):
                        self.official_model_refs[model_rel].add(map_key)
                    else:
                        # 官方路径找不到（如历史错误路径 props_de_prodigy）：显式记警告，不伪造官方文件
                        self.mark_missing_external(model_rel, "official_model", map_key, cnt)

        # 6) VScript：标准 VPK 路径 scripts/vscripts/<name>.nut，采用 c1 规范版
        script_names = sorted({s for r in self.vmf_refs.values() for s in r["vscripts"]})
        for s in script_names:
            rel = f"scripts/vscripts/{s}.nut"
            c1_src = self._c1_asset(rel)
            if not c1_src.is_file():
                raise FileNotFoundError(f"缺少 VScript 源文件：{c1_src}")
            self.scripts[rel] = c1_src
            hashes = {}
            seeds = {}
            for n in (1, 2, 3):
                p = self.work / f"c{n}" / "gen" / f"city_c{n}.assets" / rel
                if not p.is_file():
                    raise FileNotFoundError(f"缺少 VScript：{p}")
                text = p.read_text(encoding="utf-8-sig")
                hashes[f"c{n}"] = sha256_file(p)[1]
                m_seed = re.search(r"SEED_HINT\s*<-\s*(\d+)\s*;", text)
                seeds[f"c{n}"] = int(m_seed.group(1)) if m_seed else None
                # 归一化：把三图种子数字（注释和赋值）都替换为 N 后必须逐字节一致
                norm = re.sub(r"SEED_HINT\s*<-\s*\d+\s*;", "SEED_HINT <- N;", text)
                norm = re.sub(r"// Seed hint:\s*\d+", "// Seed hint: N", norm)
                if n == 1:
                    norm1 = norm
                elif norm != norm1:
                    raise RuntimeError(f"VScript 除 SEED_HINT 外还有其他差异：{s} c{n}")
            self.script_meta[s] = {
                "vpk_path": rel,
                "canonical_source": "c1",
                "per_map_sha256": hashes,
                "seed_hints": seeds,
                "identical_after_seed_normalize": True,
                "note": "SEED_HINT 在脚本中仅作日志/复现提示，不参与事件随机；三图逻辑完全一致，统一采用 c1 版本",
            }

        # 7) 递归解析所有自定义 VMT 的贴图依赖（含模型材质、贴花材质、夜空盒材质）
        queue = list(self.vmts.keys())
        seen: set[str] = set()
        while queue:
            vkey = queue.pop(0)
            if vkey in seen:
                continue
            seen.add(vkey)
            src = self.vmts[vkey]
            for raw_k, raw_v in parse_vmt_pairs(src):
                if raw_k.strip().lower() not in TEXTURE_KEYS:
                    continue
                val = raw_v.strip().lower().replace("\\", "/")
                if val in SKIP_TEXTURES or val.startswith("#"):
                    continue
                if val.startswith("materials/"):
                    val = val[len("materials/"):]
                if val.endswith(".vtf"):
                    val = val[:-4]
                if not val:
                    continue
                self.vmt_vtf_requesters[val].add(vkey)
                if self.add_vtf(val):
                    continue
                # 不是 VTF：可能是另一个 VMT（如 $detail 引用材质），尝试递归
                if self.add_vmt(val):
                    if f"materials/{val}.vmt" not in seen:
                        queue.append(f"materials/{val}.vmt")
                    continue
                rel_vtf = f"materials/{val}.vtf"
                if self.official.exists(rel_vtf):
                    self.official_vtf_refs[rel_vtf].add(vkey)
                    continue
                raise RuntimeError(f"VMT 依赖贴图既不在自定义资源也不在官方资源：{vkey} -> {rel_vtf}")

        # 8) 清理「模型同名材质缺失」的伪 warning：若后续改成实际材质就移除
        for k in list(self.missing_external.keys()):
            if k.startswith("materials/") and self.add_vmt(k[len("materials/"):-4]):
                del self.missing_external[k]


# 以下函数需要在 collect() 后但打包前生成元数据/README 文本
def build_addoninfo() -> str:
    """生成 addoninfo.txt 文本。"""
    return (
        '"AddonInfo"\n'
        '{\n'
        '\t"addonTitle"\t"城市：三关战役（R619 自包含材质版）"\n'
        '\t"addonName"\t"city_r619"\n'
        '\t"addonVersion"\t"619"\n'
        '\t"addonAuthor"\t"jhhjy"\n'
        '\t"addonDescription"\t"L4D2 随机地图生成器 R619 城市三图：R613 干净功能基线 BSP/NAV + R619-M4~M7 全量城市材质，自包含 VPK 根 materials/models/scripts"\n'
        '}\n'
    )


def build_mission_text() -> str:
    """生成 missions/city_r619.txt 三章合作战役定义。"""
    return (
        '"mission"\n'
        '{\n'
        '\t"Name"\t"cityr619"\n'
        '\t"Version"\t"1"\n'
        '\t"Author"\t"jhhjy"\n'
        '\t"DisplayTitle"\t"城市：三关战役（R619 自包含版）"\n'
        '\t"Description"\t"R619 自包含材质版，三章 city_c1→city_c2→city_c3"\n'
        '\t"modes"\n'
        '\t{\n'
        '\t\t"coop"\n'
        '\t\t{\n'
        '\t\t\t"1"\n'
        '\t\t\t{\n'
        '\t\t\t\t"Map"\t"city_c1"\n'
        '\t\t\t\t"DisplayName"\t"1: 街区入口"\n'
        '\t\t\t}\n'
        '\t\t\t"2"\n'
        '\t\t\t{\n'
        '\t\t\t\t"Map"\t"city_c2"\n'
        '\t\t\t\t"DisplayName"\t"2: 楼群推进"\n'
        '\t\t\t}\n'
        '\t\t\t"3"\n'
        '\t\t\t{\n'
        '\t\t\t\t"Map"\t"city_c3"\n'
        '\t\t\t\t"DisplayName"\t"3: 天台终局"\n'
        '\t\t\t}\n'
        '\t\t}\n'
        '\t}\n'
        '}\n'
    )


def build_readme(closure: CityAssetClosure, map_rows: list[dict], totals: dict) -> str:
    """生成包内 README_INSTALL.txt：清单、安装步骤、脚本口径与已知警告。"""
    bsp_lines = "\n".join(
        f"    - maps/{r['level']}.bsp / .nav：BSP {r['bsp_bytes']:,} B / NAV {r['nav_bytes']:,} B"
        for r in map_rows
    )
    vtf_bytes = sum(r["bytes"] for r in totals["vtf_rows"])
    warn_lines = ""
    notice_no = "四"
    if closure.missing_external:
        warn_lines = "\n四、已知输入警告（不随包修复，已记录在 R619 报告）\n"
        for rel, rec in sorted(closure.missing_external.items()):
            counts = "、".join(f"{k}×{v}" for k, v in sorted(rec["counts"].items()))
            warn_lines += f"  - {rel}（{rec['kind']}）：VMF 引用 {counts}，但官方游戏资源中找不到该路径；\n    本轮打包不改 BSP 源，留待下一次全量 vbsp 重编统一修复。\n"
        notice_no = "五"
    text = f"""城市：三关战役（R619 自包含材质版）安装说明
============================================
包名：city_r619_campaign.vpk
适用：Left 4 Dead 2（Windows / Linux 版均可；包内路径全英文小写）

一、包含内容（全部按 Source 标准挂载路径放在 VPK 根，不依赖 maps/*.assets）
  1. addoninfo.txt / README_INSTALL.txt
  2. missions/city_r619.txt：三关合作战役 city_c1 → city_c2 → city_c3
  3. 三关干净基线（R613 最终 BSP/NAV，不含实拍相机实体）：
{bsp_lines}
  4. materials/：自定义 VMT {totals['vmt']} 个 + 自定义 VTF {totals['vtf']} 张（共 {vtf_bytes:,} B）
     - 涵盖 R619-M4 地面、M5 立面（含真透明 curtain_glass）、M6 窗玻璃/室内、
       M7 六档亮窗，以及霓虹/招牌/夜空盒/贴花/空调外机模型材质与历史依赖；
     - 全部自定义贴图均在 VPK 内，自包含，不依赖游戏 loose 目录。
  5. models/coord2map/ac_outdoor_clean001.{{mdl,vvd,dx90.vtx,phy}}：派生空调外机模型
  6. scripts/vscripts/urban_random.nut：VScript 随机事件层（采用 c1 规范版）
  三张 BSP 均为 R613 最终基线（已烘焙 16 点 env_cubemap）；
  三张 NAV 均与对应 BSP 头部长度一致，主连通率 97.54% / 97.68% / 97.14%。

二、安装步骤
  1. 关闭游戏；
  2. 把 city_r619_campaign.vpk 复制到：
     <Left 4 Dead 2 安装目录>\\left4dead2\\addons\\
  3. 启动游戏，进入“战役 / 附加战役 / 合作模式”，应出现“城市：三关战役（R619 自包含版）”；
  4. 临时测试也可在开发者控制台输入：map city_c1
  5. 若此前装过 city_r612_campaign.vpk / city_r613_campaign.vpk 或同名单图，
     请先用回收站移走旧包，避免同名地图冲突。

三、脚本口径披露
  - 三图 urban_random.nut 逐行比对只有 SEED_HINT 两行不同（c1=2001、c2=2002、c3=3004），
    归一化后三图逐字节一致；SEED_HINT 在脚本内只用于日志/复现提示，不参与事件随机；
  - 标准 VPK 只能有一份 scripts/vscripts/urban_random.nut，本包统一放 c1 规范版。
{warn_lines}
{notice_no}、注意
  - 本包为本地成品打包，未安装进游戏 addons/ 做选图实测；BSP/NAV/全部自定义资产已逐字节校验。
  - 删除旧包请用回收站，不要直接永久删除。
"""
    return text


def main() -> int:
    """主流程：闭包审计 → 暂存 → vpk.exe 打包 → 独立校验 → 汇总 JSON。"""
    ap = argparse.ArgumentParser()
    ap.add_argument("--work-root", default=DEFAULT_WORK_ROOT, help="R613 工作根（含 c1/c2/c3）")
    ap.add_argument("--repo-root", default=str(Path(__file__).resolve().parent.parent), help="仓库根")
    ap.add_argument("--game-root", default=DEFAULT_GAME_ROOT, help="L4D2 游戏根")
    ap.add_argument("--out-dir", default=DEFAULT_OUT_DIR, help="输出目录")
    ap.add_argument("--base", default=DEFAULT_BASE, help="舞台/VPK 基名")
    args = ap.parse_args()

    work_root = Path(args.work_root)
    repo_root = Path(args.repo_root)
    game_root = Path(args.game_root)
    out_dir = Path(args.out_dir)
    base = args.base
    vpk_exe = game_root / "bin" / "vpk.exe"
    verify_py = Path(__file__).resolve().parent / "r619_verify_city_vpk.py"
    for label, p in (("work-root", work_root), ("repo-root", repo_root), ("vpk.exe", vpk_exe), ("verify", verify_py)):
        if not p.exists():
            raise FileNotFoundError(f"{label} 不存在：{p}")
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"[1/5] 依赖闭包审计：repo={repo_root} work={work_root}")

    # 1) 收集三图依赖闭包
    closure = CityAssetClosure(repo_root, work_root, game_root)
    closure.collect()
    print(f"      VMT={len(closure.vmts)} VTF={len(closure.vtfs)} models={len(closure.models)} scripts={len(closure.scripts)}")
    print(f"      官方外部 VMT={len(closure.official_vmt_refs)} VTF={len(closure.official_vtf_refs)} models={len(closure.official_model_refs)}")
    if closure.missing_external:
        print(f"      [WARN] 输入缺失外部引用 {len(closure.missing_external)} 类：")
        for rel, rec in sorted(closure.missing_external.items()):
            print(f"        - {rel} ({rec['kind']}) counts={rec['counts']}")

    # 2) 校验三图 BSP/NAV 并生成舞台
    stage = out_dir / base
    old_stage_bak = backup_existing(stage, "stage_bak")
    if old_stage_bak:
        print(f"[2/5] 旧舞台已备份 -> {old_stage_bak.name}")
    stage.mkdir(parents=True, exist_ok=True)
    print(f"[2/5] 写入舞台：{stage}")

    entries: dict[str, tuple[Path, str]] = {}
    map_rows: list[dict] = []
    for n, level in enumerate(LEVELS, start=1):
        src_bsp = work_root / f"c{n}" / "gen" / f"{level}.bsp"
        src_nav = work_root / f"c{n}" / "gen" / "patched" / f"{level}.nav"
        for p in (src_bsp, src_nav):
            if not p.is_file():
                raise FileNotFoundError(f"缺少 R613 输入：{p}")
        # 检查 BSP 魔数
        with src_bsp.open("rb") as fh:
            if fh.read(4) != b"VBSP":
                raise RuntimeError(f"BSP 魔数不是 VBSP：{src_bsp}")
        # 检查 NAV 魔数 + offset12 == 当前 BSP 长度
        nav_bytes = src_nav.read_bytes()
        if len(nav_bytes) < 16:
            raise RuntimeError(f"NAV 不足 16 字节：{src_nav}")
        magic, ver, sub, bsp_size = struct.unpack("<4I", nav_bytes[:16])
        bsp_len = src_bsp.stat().st_size
        if magic != 0xFEEDFACE or bsp_size != bsp_len:
            raise RuntimeError(f"NAV 与 BSP 不匹配：{level} magic=0x{magic:08X} nav_bsp={bsp_size} bsp={bsp_len}")
        entries[f"maps/{level}.bsp"] = (src_bsp, "bsp")
        entries[f"maps/{level}.nav"] = (src_nav, "nav")
        map_rows.append({
            "level": level, "bsp_bytes": bsp_len, "nav_bytes": len(nav_bytes),
            "nav_magic": f"0x{magic:08X}", "nav_header_bsp_size": bsp_size,
        })

    # 将闭包中的自定义资源加入舞台清单
    for rel, src in closure.vmts.items():
        entries[rel.lower()] = (src, "vmt")
    for rel, src in closure.vtfs.items():
        entries[rel.lower()] = (src, "vtf")
    for rel, src in closure.models.items():
        entries[rel.lower()] = (src, "model")
    for rel, src in closure.scripts.items():
        entries[rel.lower()] = (src, "script")

    # 元数据先写临时文本，最终拷贝也进入 entries 清单
    meta_texts = {
        "addoninfo.txt": build_addoninfo(),
        "missions/city_r619.txt": build_mission_text(),
    }
    # README 依赖计数，先构造临时 entries 字节统计
    vtf_rows = []
    for rel, (src, kind) in entries.items():
        if kind == "vtf":
            sz, _ = sha256_file(src)
            vtf_rows.append({"rel": rel, "bytes": sz})
    totals = {
        "vmt": sum(1 for _, k in entries.values() if k == "vmt"),
        "vtf": sum(1 for _, k in entries.values() if k == "vtf"),
        "vtf_rows": vtf_rows,
        "model": sum(1 for _, k in entries.values() if k == "model"),
        "script": sum(1 for _, k in entries.values() if k == "script"),
    }
    meta_texts["README_INSTALL.txt"] = build_readme(closure, map_rows, totals)

    # 3) 把全部条目复制到舞台
    for vpk_rel, (src, kind) in sorted(entries.items()):
        # 舞台内保留原始文件名大小写（README_INSTALL.txt 为大写），目录为标准小写
        if vpk_rel == "readme_install.txt":
            dst_rel = "README_INSTALL.txt"
        else:
            dst_rel = vpk_rel
        dst = stage / dst_rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
    for rel, text in meta_texts.items():
        dst_rel = "README_INSTALL.txt" if rel == "readme_install.txt" else rel
        dst = stage / dst_rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(text, encoding="utf-8", newline="\n")
        entries[rel] = (dst, "meta")

    # 把包外安装说明也写到输出目录，便于不解包阅读
    (out_dir / "安装说明_R619.md").write_text(
        "# 城市三关战役 R619 安装说明\n\n" + meta_texts["README_INSTALL.txt"], encoding="utf-8"
    )

    # 生成 manifest（逐条目源文件、字节数、SHA256；供独立校验脚本比对）
    manifest_entries = []
    for vpk_rel, (src, kind) in sorted(entries.items()):
        sz, sha = sha256_file(src)
        manifest_entries.append({
            "vpk_path": vpk_rel.lower(),
            "source": str(src),
            "kind": kind,
            "bytes": sz,
            "sha256": sha,
        })
    manifest = {
        "base": base,
        "work_root": str(work_root),
        "repo_root": str(repo_root),
        "game_root": str(game_root),
        "entries": manifest_entries,
        "map_rows": map_rows,
        "script_meta": closure.script_meta,
        "skybox_meta": closure.skybox_meta,
        "official_vmt_refs": {k: sorted(v) for k, v in sorted(closure.official_vmt_refs.items())},
        "official_vtf_refs": {k: sorted(v) for k, v in sorted(closure.official_vtf_refs.items())},
        "official_model_refs": {k: sorted(v) for k, v in sorted(closure.official_model_refs.items())},
        "external_missing_refs": {
            k: v for k, v in sorted(closure.missing_external.items())
        },
    }
    manifest_path = out_dir / "pack_manifest_r619.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    # 4) 调用 vpk.exe 打包（旧的同名 VPK 先备份）
    old_vpk = out_dir / f"{base}.vpk"
    old_vpk_bak = backup_existing(old_vpk, "vpk_bak")
    if old_vpk_bak:
        print(f"[3/5] 旧 VPK 已备份 -> {old_vpk_bak.name}")
    print(f"[3/5] 调用 vpk.exe：{vpk_exe} {base} (cwd={out_dir})")
    proc = subprocess.run(
        [str(vpk_exe), base], cwd=str(out_dir), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=300
    )
    log_path = out_dir / "vpk_build_r619.log"
    log_text = proc.stdout.decode("utf-8", errors="replace") if proc.stdout else ""
    log_path.write_text(log_text, encoding="utf-8")
    if proc.returncode != 0 or not old_vpk.is_file():
        print(log_text)
        raise RuntimeError(f"vpk.exe 失败：exit={proc.returncode} vpk_exists={old_vpk.is_file()}")
    vpk_bytes, vpk_sha = sha256_file(old_vpk)
    print(f"      生成 {old_vpk.name}：{vpk_bytes:,} B SHA256={vpk_sha}")

    # 5) 独立校验
    verify_out = out_dir / "verify_city_r619.json"
    print(f"[4/5] 独立校验：{verify_py.name}")
    vproc = subprocess.run(
        [
            sys.executable, str(verify_py),
            "--vpk", str(old_vpk),
            "--manifest", str(manifest_path),
            "--stage", str(stage),
            "--work-root", str(work_root),
            "--game-root", str(game_root),
            "--out", str(verify_out),
        ],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=300,
    )
    vtext = vproc.stdout.decode("utf-8", errors="replace") if vproc.stdout else ""
    print(vtext.rstrip())
    if vproc.returncode != 0:
        raise RuntimeError(f"VPK 独立校验失败：exit={vproc.returncode}，详情见 {verify_out}")

    # 6) 汇总
    summary = {
        "built_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "vpk": str(old_vpk),
        "vpk_bytes": vpk_bytes,
        "vpk_sha256": vpk_sha,
        "entries": len(manifest_entries),
        "counts": {
            "bsp": sum(1 for e in manifest_entries if e["kind"] == "bsp"),
            "nav": sum(1 for e in manifest_entries if e["kind"] == "nav"),
            "vmt": sum(1 for e in manifest_entries if e["kind"] == "vmt"),
            "vtf": sum(1 for e in manifest_entries if e["kind"] == "vtf"),
            "model": sum(1 for e in manifest_entries if e["kind"] == "model"),
            "script": sum(1 for e in manifest_entries if e["kind"] == "script"),
            "meta": sum(1 for e in manifest_entries if e["kind"] == "meta"),
        },
        "map_rows": map_rows,
        "script_meta": closure.script_meta,
        "external_missing_refs": manifest["external_missing_refs"],
        "verify": str(verify_out),
        "manifest": str(manifest_path),
        "stage": str(stage),
    }
    summary_path = out_dir / "pack_summary_r619.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[5/5] 完成：{old_vpk}")
    print(f"      ENTRIES={len(manifest_entries)} VPK_BYTES={vpk_bytes} VPK_SHA256={vpk_sha}")
    print(f"      SUMMARY={summary_path}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # noqa: BLE001 - 命令行脚本需要清晰错误与退出码
        print(f"PACK_FAILED: {exc}", file=sys.stderr)
        sys.exit(1)