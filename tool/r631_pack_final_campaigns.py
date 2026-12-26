# -*- coding: utf-8 -*-
"""r631_pack_final_campaigns.py —— R631 Q6 六类 18 图最终交付包打包器。

在 R628 发布打包器基础上升级，全部代码保留中文注释：
  1) metro 三图改用最终正式产物：c1/c3 取 R629 字典修复 BSP 与剪枝 NAV，c2 取 R630
     暖白高光收口后的最终字典修复 BSP 与剪枝 NAV（均含 M26 双废车厢/真锁钥/监控室）；
  2) city 沿用 R626 正式 BSP + R627 最终 NAV，island/bridge/maze/wheat 沿用 R628
     字典修复后的最终 BSP/NAV 与正式 VMF/assets，全部校验 NAV 头 bsp_size；
  【R635 终局口径】wheat/maze/bridge/metro 四类 c3 不再依赖第 4 张 credits 地图，
  改为同图 game_end.EndGame 原地收尾；c3 的 VMF/字典 BSP/对齐 NAV 改取 _r635_work
  正式产物（四图重编、实机触发与门禁均通过），c1/c2 与其余两类地图保持既有终态。
  3) 输出 `_r631_pack\\<type>\\<type>_r631_campaign.vpk`，元数据/安装说明同步 R631，
     srctools 逐条目 SHA256 核对；冲突/缺贴图/缺模型/字节不一致一律非 0。

用法：
  python tool\\r631_pack_final_campaigns.py [--only city,metro]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import struct
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

from srctools.vpk import VPK

ROOT = Path(r"D:\L4D2_Work")
REPO = ROOT / "repo"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
OUT = ROOT / "_r631_pack"
R627 = ROOT / "_r627_work"
R624 = ROOT / "_r624_work"
R626 = ROOT / "_r626_work"
R633 = ROOT / "_r633_work"  # 【R633】终局/换关链路修复后的 city/metro 正式产物根目录
R634 = ROOT / "_r634_work"  # 【R634】运行时冒烟发现六包缺 maps/credits.bsp，从旧包/新工作区提取后作为必备条目打入
R635 = ROOT / "_r635_work"  # 【R635】wheat/maze/bridge/metro 四类 c3 改为同图 game_end.EndGame 原地终局的正式产物根目录


def resolve_credits_bsp() -> tuple[Path, str]:
    """查找终局 `credits` 地图依赖的 maps/credits.bsp，返回 (路径, 来源说明)。

    【R634 修复】R633 重打时游戏侧 `left4dead2\\maps\\credits.bsp` 已缺失，旧打包器只在
    Test-Path 成功时才拷贝，于是六套正式 VPK 全部漏掉 credits.bsp；实机测试发现
    `credits` 地图不存在/不在包内时终局会找不到目标地图。这里强制解析并校验 VBSP
    魔数：优先游戏侧，其次 R634 从旧 addon 提取并经六包同哈希验证的副本，再次本地
    共享缓存；都没有时最后尝试从旧 `all15_*_campaign.vpk` 内的 `maps/credits.bsp`
    （1,398,632 B，六旧包 SHA256 一致）提取到 `_r631_pack\\_shared`。
    仍然找不到时直接抛错，绝不静默打出缺失终局地图的交付包。

    【R634 实测边界】本机游戏本体未自带 credits 地图，且实测三章地图后继续加载第 4 张
    地图会触发引擎 VPK 512 上限（Host_Changelevel 与 Host_NewGame 均复现）；因此
    `credits.bsp` 只保证终局目标地图可寻址，不等于本机 4 连图实机链已通过，详见
    `reports\\r634_runtime_smoke.md`。
    """
    candidates = [
        (GAME / "left4dead2" / "maps" / "credits.bsp", "game_side_maps"),
        (R634 / "credits_src" / "credits.bsp", "r634_extracted_from_legacy_addon"),
        (OUT / "_shared" / "credits.bsp", "r631_pack_shared"),
    ]
    for path, source in candidates:
        if path.is_file():
            with path.open("rb") as fh:
                if fh.read(4) != b"VBSP":
                    raise RuntimeError(f"credits.bsp 魔数不是 VBSP：{path}")
            return path, source
    # 兜底：从旧 all15 战役包中提取同一份官方 credits 地图，写入共享缓存供后续复用
    addons_dir = GAME / "left4dead2" / "addons"
    for old_vpk in sorted(addons_dir.glob("all15_*_campaign.vpk")):
        try:
            vpk = VPK(str(old_vpk))
        except Exception:
            continue
        hit = None
        for fi in vpk:
            name = str(getattr(fi, "filename", fi)).replace("\\", "/").lower()
            if name == "maps/credits.bsp":
                hit = fi
                break
        if hit is None:
            continue
        data = hit.read() if hasattr(hit, "read") else bytes(hit)
        if data[:4] != b"VBSP":
            continue
        shared = OUT / "_shared" / "credits.bsp"
        shared.parent.mkdir(parents=True, exist_ok=True)
        shared.write_bytes(data)
        return shared, f"extracted_from_{old_vpk.name}"
    raise FileNotFoundError(
        "缺少 maps/credits.bsp：游戏侧、_r634_work\\credits_src 与旧 all15 addon 均未找到；"
        "拒绝打出缺少终局目标地图的交付包"
    )

# 六类战役配置：标题/地图顺序/章节展示名沿用 R624 发布口径
TYPES = {
    "island": {"title": "海岛：黑礁灯塔", "maps": ["island_c1", "island_c2", "island_c3"],
               "names": ["1: 黑礁登陆", "2: 绿潮度假村", "3: 零号基地"]},
    "wheat": {"title": "田类：锈谷农场", "maps": ["wheat_c1", "wheat_c2", "wheat_c3"],
              "names": ["1: 断粮公路", "2: 空仓", "3: 雷雨信标"]},
    "maze": {"title": "迷宫：旧仓回声", "maps": ["maze_c1", "maze_c2", "maze_c3"],
             "names": ["1: 旧仓", "2: 水线以下", "3: 禁闭室"]},
    "metro": {"title": "地铁：封站四号线", "maps": ["metro_c1", "metro_c2", "metro_c3"],
              "names": ["1: 封站", "2: 隧道", "3: 指挥室"]},
    "bridge": {"title": "大桥：断线长桥", "maps": ["bridge_c1", "bridge_c2", "bridge_c3"],
               "names": ["1: 引桥", "2: 主跨", "3: 断桥撤离"]},
    "city": {"title": "城市：天际线雨幕", "maps": ["city_c1", "city_c2", "city_c3"],
             "names": ["1: 雨幕", "2: 上行", "3: 天际线"]},
}

TEXTURE_KEYS = {"$basetexture", "$bumpmap", "$envmapmask", "$detail", "$selfillummask",
                "$hdrcompressedtexture", "$blendmodulatetexture", "$reflecttexture",
                "$refracttexture", "$normalmap", "$hdrbasetexture", "$hdrbumpmap",
                "$phongexponenttexture", "$ssbump"}
SKIP_TEXTURES = {"", "env_cubemap", "env_cubemap_box", "#"}
PAIR_RE = re.compile(r'(?:"([^"]+)"|([A-Za-z$%][A-Za-z0-9_$%]*))\s+"([^"]*)"')
MATERIAL_RE = re.compile(r'"material"\s+"([^"]+)"', re.I)
MODEL_RE = re.compile(r'"model"\s+"([^"]+)"', re.I)
SEED_HINT_RE = re.compile(r'^\s*(?://\s*Seed hint\s*:.*|SEED_HINT\s*<-.*)$', re.M | re.I)


def side_materials(txt: str) -> list[str]:
    """只提取 brush `side { ... }` 块里的 material，忽略实体键的 "material"。

    VMF 中 func_breakable 等实体也有 `"material" "1"` 键，旧正则整文件抓会把
    1/4/[object Object] 误当材质名。这里按 side 花括号层级判断，仅在 depth==1
    时读取 material 行，和 Valve 编译器的取值口径一致。
    """
    out: list[str] = []
    in_side = False
    depth = 0
    opened = False
    for line in txt.splitlines():
        s = line.strip()
        if not in_side:
            if s == "side":
                in_side = True
                depth = 0
                opened = False
            continue
        if s == "{":
            depth += 1
            opened = True
        elif s == "}":
            depth -= 1
            if opened and depth <= 0:
                in_side = False
        elif opened and depth == 1:
            m = MATERIAL_RE.search(line)
            if m:
                out.append(m.group(1))
    return out


def sha256_file(path: Path):
    """流式计算文件 SHA256 与字节数，避免大 BSP 整文件读入内存。"""
    h = hashlib.sha256()
    n = 0
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
            n += len(chunk)
    return n, h.hexdigest().upper()


def backup_existing(p: Path, tag: str):
    """旧舞台/旧 VPK 只改名备份，不永久删除。"""
    if not p.exists():
        return None
    bak = p.with_name(f"{tag}_{time.strftime('%Y%m%d_%H%M%S')}_{p.name}")
    p.rename(bak)
    return bak


def load_official_index() -> set[str]:
    """读取游戏全部官方 pak01_dir.vpk（本体+DLC1/2/3+update）索引。

    metro 列车在 left4dead2_dlc2、部分材质在 update；只看本体 pak01 会把官方
    DLC 资源误报成缺失，因此这里合并全部官方 VPK 目录。
    """
    vpks = sorted(GAME.rglob("pak01_dir.vpk"))
    if len(vpks) < 4:
        raise FileNotFoundError(f"官方 VPK 数量异常：{vpks}")
    index = set()
    for vpk_path in vpks:
        for fi in VPK(str(vpk_path)):
            name = getattr(fi, "filename", None) or getattr(fi, "name", str(fi))
            index.add(str(name).replace("\\", "/").lower())
    if len(index) < 5000:
        raise RuntimeError(f"官方 VPK 索引异常：仅 {len(index)} 条")
    return index


def map_paths(t: str, m: str):
    """返回 (VMF, BSP, NAV, 资产目录列表)：四类 c3 取 R635 原地 EndGame 终局产物，其余沿用各图既定终态。"""
    # 【R633 修复口径】metro_c1/c2 补齐 --next-map 换关、全三图重新编译并字典回写；
    # BSP 取 _r633_work\dictfix\bsp，NAV 用原终审拓扑仅对齐 BSP 大小头，VMF 为 R633 最终修补版；
    # 资产目录沿用 R629/R630（仅终局命令字符串变化，材质/脚本资产不变）。
    if t == "metro":
        old_base = (ROOT / "_r630_work" / "metro") if m == "metro_c2" else (ROOT / "_r629_work" / "metro")
        # 【R635】metro_c3 改用同图 EndGame 原地终局的新产物，c1/c2 保持 R633 换关链路终态
        if m == "metro_c3":
            base = R635 / "metro"
            vmf = base / f"{m}.vmf"
            bsp = R635 / "dictfix" / m / f"{m}.bsp"
            nav = R635 / "dictfix" / m / "nav" / f"{m}.nav"
            assets = [old_base / f"{m}.assets"]
            return vmf, bsp, nav, assets
        base = R633 / "metro"
        vmf = base / f"{m}.vmf"
        bsp = R633 / "dictfix" / "bsp" / f"{m}.bsp"
        nav = base / "nav" / f"{m}.nav"
        assets = [old_base / f"{m}.assets"]
        return vmf, bsp, nav, assets
    # 【R633 修复口径】city 三图用当前生成器重建 VMF（c1/c2 仅去 FinaleRelay StartDisabled，
    # c3 自动搜索净空撤离车道恢复 TruckProp/TruckPath01–06），R633 重编 + 烘焙 + NAV 对齐。
    if t == "city":
        base = R633 / "city" / f"c{m[-1]}" / "gen"
        vmf, bsp, nav, assets = base / f"{m}.vmf", base / f"{m}.bsp", base / f"{m}.nav", [base / f"{m}.assets"]
        return vmf, bsp, nav, assets
    # 【R618 收口】海岛 c3 终局灯塔空心化与码头迁至东南登陆滩后重建：
    # VMF/素材取 _r618_work\build 新生成物，BSP/NAV 取 _r618_work\dictfix 的最终字典修复版；
    # c1/c2 继续沿用 R624 正式图与 R628 字典修复产物，不随本次 c3 单关重建改动。
    if t == "island" and m == "island_c3":
        base = ROOT / "_r618_work" / "build"
        vmf = base / f"{m}.vmf"
        bsp = ROOT / "_r618_work" / "dictfix" / "bsp" / f"{m}.bsp"
        nav = ROOT / "_r618_work" / "dictfix" / "nav" / f"{m}.nav"
        assets = [base / f"{m}.assets"]
        return vmf, bsp, nav, assets
    # 【R628 字典修复】从 VPK 只读包加载 BSP 时，引擎无法回写缺失的
    # stringtable_dictionary 会卡住加载；15 张非 city 图已把引擎回写的字典版 BSP
    # 与同步 bsp_size 的 NAV 放入 _r628_work\dictfix，优先于历史证据目录使用。
    fixed_bsp = ROOT / "_r628_work" / "dictfix" / "bsp" / f"{m}.bsp"
    fixed_nav = ROOT / "_r628_work" / "dictfix" / "nav" / f"{m}.nav"
    if t == "island":
        base = R624 / "island"
        vmf, bsp, nav, assets = base / f"{m}.vmf", base / f"{m}.bsp", R627 / "nav" / f"{m}.nav", [base / f"{m}.assets"]
    elif t == "wheat":
        # 【R628】wheat_c2 修复晾晒亭立柱非法材质 "[object Object]" 后重建；
        # VMF/资产取 R628 版本，BSP 与对齐后的 NAV 若该图已重建则优先 R628。
        gen = ROOT / "_r628_work" / "wheat"
        vmf = gen / f"{m}.vmf"
        assets = [gen / f"{m}.assets"]
        bsp = gen / f"{m}.bsp"
        if not bsp.is_file():
            bsp = R627 / "wheat" / f"{m}.bsp"
        nav = ROOT / "_r628_work" / "nav" / f"{m}.nav"
        if not nav.is_file():
            nav = R627 / "nav" / f"{m}.nav"
    else:
        base = R627 / t
        vmf, bsp, nav, assets = base / f"{m}.vmf", base / f"{m}.bsp", R627 / "nav" / f"{m}.nav", [base / f"{m}.assets"]
    # 【R635】wheat/maze/bridge 末关 c3 改为同图 game_end.EndGame 原地终局：
    # VMF、字典 BSP 与已对齐 bsp_size 的 NAV 统一取 _r635_work 的实机/门禁验收产物；
    # 三类的 .assets 仍沿用各自 R627/R628 终态，避免无关资产漂移。
    if m in ("wheat_c3", "maze_c3", "bridge_c3"):
        vmf = R635 / t / f"{m}.vmf"
        bsp = R635 / "dictfix" / m / f"{m}.bsp"
        nav = R635 / "dictfix" / m / "nav" / f"{m}.nav"
        return vmf, bsp, nav, assets
    # 字典修复产物存在则覆盖 BSP/NAV（city 三图本身已带字典，无 dictfix 文件）
    if fixed_bsp.is_file() and fixed_nav.is_file():
        bsp, nav = fixed_bsp, fixed_nav
    return vmf, bsp, nav, assets


def parse_vmt_pairs(path: Path):
    """去掉注释后提取 VMT 键值对。"""
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    text = re.sub(r"//[^\n]*", "", text)
    return [(m.group(1) or m.group(2), m.group(3)) for m in PAIR_RE.finditer(text)]


def addoninfo_text(t: str, cfg: dict) -> str:
    """生成 addoninfo.txt 文本（R631 最终交付标识）。"""
    return ('"AddonInfo"\n{\n'
            f'\t"addonTitle"\t"L4D2 R631 {cfg["title"]} 三关战役"\n'
            f'\t"addonName"\t"{re.sub(r"[^A-Za-z0-9]", "", t + "r631")}"\n\t"addonVersion"\t"631"\n\t"addonAuthor"\t"jhhjy"\n'
            f'\t"addonDescription"\t"R631 最终交付包（Q6 回归收口）：{t} 三关 BSP/NAV/自定义材质闭包"\n}}\n')


def mission_text(t: str, cfg: dict) -> str:
    """生成 missions/r631_<type>.txt 三章战役定义（coop/versus/survival）。

    【R628 发布阻断修复，R631 沿用】L4D2 的 MissionManager 只允许 mission Name 由字母数字组成；
    这里统一去掉非字母数字字符（如 metro_r631 => metror631），并沿用 build_type_campaign.ps1
    的 R346 口径：同一套三关同时挂到 coop / versus / survival，避免菜单模式置灰。
    """
    mission_name = re.sub(r"[^A-Za-z0-9]", "", f"{t}r631")
    # 每个模式复用同一份关卡清单，保持三关地图与显示名完全一致
    level_blocks = []
    for i, (m, dn) in enumerate(zip(cfg["maps"], cfg["names"]), 1):
        level_blocks.append(f'\t\t\t"{i}"\n\t\t\t{{\n\t\t\t\t"Map"\t"{m}"\n'
                            f'\t\t\t\t"DisplayName"\t"{dn}"\n\t\t\t}}\n')
    levels = "".join(level_blocks)
    s = ('"mission"\n{\n'
         f'\t"Name"\t"{mission_name}"\n\t"Version"\t"1"\n\t"Author"\t"jhhjy"\n'
         f'\t"DisplayTitle"\t"{cfg["title"]}"\n'
         f'\t"Description"\t"R631 最终交付：{cfg["title"]} 三关战役"\n\t"modes"\n\t{{\n')
    for mode in ("coop", "versus", "survival"):
        s += f'\t\t"{mode}"\n\t\t{{\n{levels}\t\t}}\n'
    s += "\t}\n}\n"
    return s


def norm_script_seed(text: str) -> str:
    """把脚本 SEED_HINT 行统一遮蔽，用于判定“仅种子提示不同”的可合并冲突。"""
    return SEED_HINT_RE.sub("SEED_HINT = <resolved-r631>", text.replace("\r\n", "\n"))


def pack_type(t: str, cfg: dict, official_index: set[str], credits_path: Path, credits_src: str):
    """打包单个战役：找闭包→解决已知冲突→校验官方依赖→vpk.exe→逐字节核对。"""
    print(f"==== PACK {t} ====", flush=True)
    out_dir = OUT / t
    out_dir.mkdir(parents=True, exist_ok=True)
    base = f"{t}_r631_campaign"
    stage = out_dir / base
    old_stage_bak = backup_existing(stage, "stage_bak")
    if old_stage_bak:
        print("  stage backup ->", old_stage_bak.name)
    stage.mkdir(parents=True, exist_ok=True)

    entries = {}            # VPK 相对路径小写 -> (源文件, 类型)
    conflicts = []          # 未解决冲突（任何残留都会让本轮打包失败）
    resolved_conflicts = [] # 仅 SEED_HINT 不同、已采用首图规范版的冲突
    missing_refs = defaultdict(list)      # 真正缺失的贴图引用
    official_textures = defaultdict(list) # 官方 VPK 确认提供的贴图
    official_materials = defaultdict(list)  # 官方 VPK 确认提供的 VMT
    missing_materials = defaultdict(list)   # 本地与官方都没有的 VMT
    official_models = set()               # 官方 VPK 确认提供的模型
    missing_models = defaultdict(list)    # 本地与官方都没有的模型

    # 1) 三关 BSP/NAV 与 .assets 全量文件
    for m in cfg["maps"]:
        vmf, bsp, nav, asset_dirs = map_paths(t, m)
        for p in (vmf, bsp, nav):
            if not p.is_file():
                raise FileNotFoundError(f"缺少输入 {p}")
        if bsp.read_bytes()[:4] != b"VBSP":
            raise RuntimeError(f"BSP 魔数错误：{bsp}")
        nb = nav.read_bytes()
        magic, _ver, _sub, bsp_sz = struct.unpack("<4I", nb[:16])
        if magic != 0xFEEDFACE or bsp_sz != bsp.stat().st_size:
            raise RuntimeError(f"NAV 与 BSP 不匹配 {m}: magic=0x{magic:08X} "
                               f"nav_bspsize={bsp_sz} bsp={bsp.stat().st_size}")
        entries[f"maps/{m}.bsp"] = (bsp, "bsp")
        entries[f"maps/{m}.nav"] = (nav, "nav")
        # 资产目录全量入包（若存在），同路径同名按内容决策
        for ad in asset_dirs:
            if not ad.is_dir():
                continue
            for p in sorted(ad.rglob("*")):
                if not p.is_file():
                    continue
                rel = p.relative_to(ad).as_posix().lower()
                if rel in entries:
                    kept = entries[rel][0]
                    if sha256_file(p)[1] == sha256_file(kept)[1]:
                        continue  # 完全相同，无需记录
                    # 仅允许已知 VScript 的 SEED_HINT 行差异，规范后完全一致才合并
                    if rel == "scripts/vscripts/urban_random.nut":
                        a_txt = kept.read_text(encoding="utf-8", errors="replace")
                        b_txt = p.read_text(encoding="utf-8", errors="replace")
                        if norm_script_seed(a_txt) == norm_script_seed(b_txt):
                            resolved_conflicts.append({
                                "rel": rel,
                                "kept": str(kept),
                                "dropped": str(p),
                                "reason": "仅 Seed hint 注释与 SEED_HINT 赋值两行不同；脚本其余逐行一致，保留首图规范版",
                                "kept_sha256": sha256_file(kept)[1],
                                "dropped_sha256": sha256_file(p)[1],
                            })
                            continue
                    conflicts.append({"rel": rel, "kept": str(kept), "dropped": str(p)})
                    continue
                entries[rel] = (p, "asset")

    # 【R634】末关 c3 的终局目标是 `credits` 地图，必须随每套 VPK 自带
    # maps/credits.bsp；否则只装单个 VPK 的玩家机在 c3 终局会找不到目标地图。
    if "maps/credits.bsp" in entries:
        raise RuntimeError("maps/credits.bsp 与地图资产条目冲突，需人工核查")
    entries["maps/credits.bsp"] = (credits_path, "credits")

    # 2) VMF 实际引用的自定义材质闭包（.assets 优先，其次 repo/materials）
    asset_roots = []
    for m in cfg["maps"]:
        asset_roots.extend(map_paths(t, m)[3])
    gen_root = REPO / "tool" / "generated"  # 【R628】仅作最后兜底，不能先于 repo/materials
    refs = Counter()
    for m in cfg["maps"]:
        vmf = map_paths(t, m)[0]
        txt = vmf.read_text(encoding="utf-8", errors="replace")
        for mat in side_materials(txt):
            refs[mat.strip().lower().replace("\\", "/")] += 1
    vmt_src = {}
    vtf_src = {}

    def find_vmt(name: str):
        """查找自定义 VMT：.assets → repo/materials → tool/generated 兜底。"""
        if name in vmt_src:
            return vmt_src[name]
        rel = f"materials/{name}.vmt"
        for root in asset_roots:
            p = root / rel
            if p.is_file():
                vmt_src[name] = p
                return p
        for root in (REPO, gen_root):
            p = root / rel
            if p.is_file():
                vmt_src[name] = p
                return p
        return None

    def find_vtf(tex: str):
        """查找自定义 VTF：.assets → repo/materials → tool/generated 兜底。"""
        if tex in vtf_src:
            return vtf_src[tex]
        rel = f"materials/{tex}.vtf"
        for root in asset_roots:
            p = root / rel
            if p.is_file():
                vtf_src[tex] = p
                return p
        for root in (REPO, gen_root):
            p = root / rel
            if p.is_file():
                vtf_src[tex] = p
                return p
        return None

    for raw in sorted(refs):
        name = raw
        if name.startswith("materials/"):
            name = name[len("materials/"):]
        if name.endswith(".vmt"):
            name = name[:-4]
        if find_vmt(name):
            continue
        # 自定义源里没有时，核验官方 VPK 是否提供该 VMT
        if f"materials/{name}.vmt" in official_index:
            official_materials[name].append(raw)
        else:
            missing_materials[name].append(raw)

    # 递归解析 VMT 贴图依赖；每个依赖先查自定义闭包，再查官方 VPK 索引
    queue = list(vmt_src)
    seen = set()
    while queue:
        name = queue.pop(0)
        if name in seen:
            continue
        seen.add(name)
        for k, v in parse_vmt_pairs(vmt_src[name]):
            if k.strip().lower() not in TEXTURE_KEYS:
                continue
            val = v.strip().lower().replace("\\", "/")
            if val in SKIP_TEXTURES or val.startswith("#"):
                continue
            if val.startswith("materials/"):
                val = val[len("materials/"):]
            if val.endswith(".vtf"):
                val = val[:-4]
            if not val:
                continue
            if find_vtf(val):
                continue
            if find_vmt(val):
                if val not in seen:
                    queue.append(val)
                continue
            if f"materials/{val}.vtf" in official_index:
                official_textures[val].append(name)
                continue
            missing_refs[val].append(name)

    for name, p in vmt_src.items():
        entries[f"materials/{name}.vmt"] = (p, "vmt")
    for name, p in vtf_src.items():
        entries[f"materials/{name}.vtf"] = (p, "vtf")

    # 直接引用的模型：自定义文件入包，其余核验官方 VPK；缺失模型硬失败
    model_refs = Counter()
    for m in cfg["maps"]:
        vmf = map_paths(t, m)[0]
        txt = vmf.read_text(encoding="utf-8", errors="replace")
        for md in MODEL_RE.findall(txt):
            md = md.strip().lower().replace("\\", "/")
            if md.startswith("models/"):
                model_refs[md] += 1
    model_added = 0
    for md in sorted(model_refs):
        stem = Path(md).with_suffix("").as_posix()
        custom_found = False
        for ext in (".mdl", ".dx90.vtx", ".vtx", ".vvd", ".phy", ".ani"):
            rel = stem + ext
            found = None
            for root in asset_roots:
                p = root / rel
                if p.is_file():
                    found = p
                    break
            if not found:
                p = REPO / rel
                if p.is_file():
                    found = p
            if found:
                entries[rel] = (found, "model")
                model_added += 1
                custom_found = True
        if not custom_found:
            if f"{stem}.mdl" in official_index:
                official_models.add(md)
            else:
                missing_models[md].append(t)

    # 3) 元数据与安装说明
    meta = {
        "addoninfo.txt": addoninfo_text(t, cfg),
        f"missions/r631_{t}.txt": mission_text(t, cfg),
    }
    counts = Counter(kind for _, kind in entries.values())
    resolved_note = ""
    if any(x["rel"] == "scripts/vscripts/urban_random.nut" for x in resolved_conflicts):
        resolved_note = ("- 脚本冲突处理：三图 `.assets` 内 `scripts/vscripts/urban_random.nut` "
                         "仅 Seed hint 注释与 `SEED_HINT <-` 赋值两行不同，逐行规范化后逻辑完全一致；"
                         "包内采用 c1 规范版。\n")
    dep_note = ""
    if official_textures or official_materials or official_models:
        deps = []
        if official_textures:
            deps.append("官方贴图：" + ", ".join(sorted(official_textures)))
        if official_materials:
            deps.append("官方材质：" + ", ".join(sorted(official_materials)))
        if official_models:
            deps.append("官方模型：%d 个" % len(official_models))
        dep_note = (
            "- 官方依赖：必须使用完整正版 Left 4 Dead 2 资源（`left4dead2\\pak01_dir.vpk`）；"
            + "；".join(deps) + "，均随官方游戏提供，不随本包重复分发。\n"
        )
    readme = (
        f"# {t} 三关战役 R631 安装说明\n\n"
        f"包名：{base}.vpk\n\n"
        f"- 三关地图：{', '.join(cfg['maps'])}\n"
        f"- 条目快照：BSP {counts.get('bsp', 0)} / NAV {counts.get('nav', 0)} / "
        f"VMT {counts.get('vmt', 0)} / VTF {counts.get('vtf', 0)} / "
        f"其他 {sum(v for k, v in counts.items() if k not in ('bsp', 'nav', 'vmt', 'vtf'))}\n"
        f"- 安装：把 {base}.vpk 复制到 `addons` 目录；missions 文本已随包挂载，无需手动复制。\n"
        f"- 卸载：移除 `addons\\{base}.vpk` 即可。\n"
        f"- 终局收尾：包内自带 `maps\\credits.bsp`（1,398,632 B），不依赖游戏侧或外部旧 addon 的 credits 地图。\n"
        + dep_note + resolved_note
    )
    meta["README_INSTALL.txt"] = readme
    for rel, text in meta.items():
        dst = stage / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(text, encoding="utf-8", newline="\n")
        entries[rel.lower()] = (dst, "meta")

    # 4) 复制条目到舞台（条目名保留小写标准路径）
    for rel, (src, kind) in sorted(entries.items()):
        dst_rel = "README_INSTALL.txt" if rel == "readme_install.txt" else rel
        dst = stage / dst_rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.resolve() != dst.resolve():
            shutil.copy2(src, dst)

    # 5) manifest（含来源、字节、哈希、已解决冲突与官方依赖）
    manifest = []
    for rel, (src, kind) in sorted(entries.items()):
        sz, sha = sha256_file(src)
        manifest.append({"vpk_path": rel, "source": str(src), "kind": kind,
                         "bytes": sz, "sha256": sha})
    manifest_obj = {
        "type": t,
        "base": base,
        "credits_bsp": {"vpk_path": "maps/credits.bsp", "source": str(credits_path),
                        "origin": credits_src, "bytes": credits_path.stat().st_size,
                        "sha256": sha256_file(credits_path)[1]},
        "entries": manifest,
        "conflicts": conflicts,
        "resolved_conflicts": resolved_conflicts,
        "missing_texture_refs": {k: sorted(set(v))[:6] for k, v in sorted(missing_refs.items())},
        "official_texture_refs": {k: sorted(set(v))[:6] for k, v in sorted(official_textures.items())},
        "official_material_refs": {k: sorted(set(v))[:6] for k, v in sorted(official_materials.items())},
        "missing_material_refs": {k: sorted(set(v))[:6] for k, v in sorted(missing_materials.items())},
        "official_model_refs": sorted(official_models),
        "missing_model_refs": {k: sorted(set(v))[:6] for k, v in sorted(missing_models.items())},
    }
    mpath = out_dir / "pack_manifest_r631.json"
    mpath.write_text(json.dumps(manifest_obj, ensure_ascii=False, indent=2), encoding="utf-8")

    # 6) vpk.exe 打包（旧包只改名备份）
    old_vpk = out_dir / f"{base}.vpk"
    bak = backup_existing(old_vpk, "vpk_bak")
    if bak:
        print("  vpk backup ->", bak.name)
    proc = subprocess.run([str(GAME / "bin" / "vpk.exe"), base], cwd=str(out_dir),
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=600)
    (out_dir / "vpk_build_r631.log").write_bytes(proc.stdout or b"")
    if proc.returncode != 0 or not old_vpk.is_file():
        raise RuntimeError(f"vpk.exe 失败 {t} exit={proc.returncode}")
    vbytes, vsha = sha256_file(old_vpk)

    # 7) srctools 逐条目逐字节校验（.filename 才是带目录的完整路径）
    vpk = VPK(str(old_vpk))
    actual = {}
    for fi in vpk:
        nm = str(getattr(fi, "filename", None) or fi.name).replace("\\", "/").lower()
        data = fi.read() if hasattr(fi, "read") else bytes(fi)
        actual[nm] = (len(data), hashlib.sha256(data).hexdigest().upper())
    expected = {e["vpk_path"]: (e["bytes"], e["sha256"]) for e in manifest}
    missing = sorted(set(expected) - set(actual))
    extra = sorted(set(actual) - set(expected))
    mismatch = sorted(k for k in set(expected) & set(actual) if expected[k] != actual[k])
    all_match = not missing and not extra and not mismatch

    # 同样做 SHA 的逐条目确认，不依赖前面 entries 的内存结论
    warnings_clean = (not conflicts and not missing_refs and not missing_materials
                      and not missing_models)
    verify = {
        "type": t, "vpk": str(old_vpk), "vpk_bytes": vbytes, "vpk_sha256": vsha,
        "entries_expected": len(expected), "entries_actual": len(actual),
        "missing": missing, "extra": extra, "mismatch": mismatch,
        "ALL_MATCH": all_match,
        "conflicts": len(conflicts),
        "resolved_conflicts": len(resolved_conflicts),
        "missing_texture_refs": len(missing_refs),
        "missing_material_refs": len(missing_materials),
        "missing_model_refs": len(missing_models),
        "warnings_clean": warnings_clean,
    }
    (out_dir / "verify_r631.json").write_text(
        json.dumps(verify, ensure_ascii=False, indent=2), encoding="utf-8")
    summary = {
        "type": t, "vpk": str(old_vpk), "bytes": vbytes, "sha256": vsha,
        "entries": len(manifest), "kinds": dict(Counter(e["kind"] for e in manifest)),
        "credits_sha256": sha256_file(credits_path)[1], "credits_source": credits_src,
        "conflicts": len(conflicts), "resolved_conflicts": len(resolved_conflicts),
        "missing_texture_refs": len(missing_refs),
        "official_texture_refs": sorted(official_textures),
        "official_material_refs": sorted(official_materials),
        "official_model_refs": len(official_models),
        "missing_material_refs": len(missing_materials),
        "missing_model_refs": len(missing_models),
        "ALL_MATCH": all_match, "warnings_clean": warnings_clean,
    }
    (out_dir / "pack_summary_r631.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  RESULT {t}: entries={len(manifest)} vpk_bytes={vbytes} ALL_MATCH={all_match} "
          f"conflicts={len(conflicts)} resolved={len(resolved_conflicts)} "
          f"missing_tex={len(missing_refs)} official_tex={len(official_textures)} "
          f"missing_mat={len(missing_materials)} missing_mdl={len(missing_models)}", flush=True)
    return summary


def main():
    """命令行入口：六类全打或 --only 指定；只有逐字节一致且告警清零才返回 0。"""
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="", help="逗号分隔类型名；空则六类全打")
    args = ap.parse_args()
    ts = [x.strip() for x in args.only.split(",") if x.strip()] or list(TYPES)
    for t in ts:
        if t not in TYPES:
            raise SystemExit(f"未知类型：{t}")
    OUT.mkdir(parents=True, exist_ok=True)
    official_index = load_official_index()
    credits_path, credits_src = resolve_credits_bsp()
    print(f"[R634] credits.bsp = {credits_path} ({credits_path.stat().st_size} B, source={credits_src})", flush=True)
    rows = []
    for t in ts:
        rows.append(pack_type(t, TYPES[t], official_index, credits_path, credits_src))
    # --only 时只更新对应类型的 summary 行；全量时重写总表
    summary_path = OUT / "six_pack_summary_r631.json"
    if args.only and summary_path.is_file():
        old = {r["type"]: r for r in json.loads(summary_path.read_text(encoding="utf-8"))}
        for row in rows:
            old[row["type"]] = row
        rows_all = [old[t] for t in TYPES if t in old]
    else:
        rows_all = rows
    summary_path.write_text(json.dumps(rows_all, ensure_ascii=False, indent=2), encoding="utf-8")
    ok = all(r["ALL_MATCH"] and r["warnings_clean"] for r in rows)
    print("ALL_DONE", sum(1 for r in rows if r["ALL_MATCH"] and r["warnings_clean"]),
          "/", len(rows))
    return 0 if ok else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print("PACK_FAILED:", exc, file=sys.stderr)
        sys.exit(1)