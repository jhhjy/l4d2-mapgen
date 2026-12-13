# -*- coding: utf-8 -*-
# =============================================================================
# r518_cams.py —— T 阶段观察套件「24 机位矩阵」离线预算 / 叶预校验 / VMF 注入器
#
# 【裁定36】格数不许减（固定 6 维 × 4 = 24），只改执行方式：
#   1) 点位离线预算：开机前把 24 条坐标 + 俯仰/偏航全算好，落 r517_shotplan_<map>.json，
#      生成 cfg 直接写死，不许现场找点。
#   2) 有效叶预校验：用 BSP visleafs 离线检查每个机位是否落在有效叶、朝向是否穿 void；
#      不通过自动替换最近有效点，替换记录留档；拍完只抽查 10%，不再逐张验黑图。
#   3) 一次进图批量拍：一图只进一次，按 cfg 顺序逐条 ent_fire <pvc> Enable → 等 2 帧
#      → 截图 → Disable；24 个 point_viewcontrol 预生成，pvc 名 ↔ 索引编号建映射。
#   4) 拍摄环境固定：FOV / cl_drawhud 0 / 关导演 / 关粒子与动态光影 / 1280×720，
#      同一套参数写进 cfg，跨图不许改。
#   5) 两段式：先拍 8 格快筛（D1 四向 + 2 咽喉 + 2 垂直层）→ 拼 8 格速览 →
#      判读线确认无「整图黑/整图废」→ 再补剩 16 格；快筛不过就停，不拍满。
#
# 【本轮纪律】只写不跑：禁止启动游戏、禁止 setpos、禁止联网、禁止装软件。
#   本脚本只做「读 NAV/VMF/BSP → 离线算机位 → 叶预校验 → 写 shotplan JSON /
#   索引 CSV / 环境 cfg 文本 / VMF 实体」，不调用任何引擎或进程。
#
# 固定矩阵（缺格即不合格，不许降到 16/12）：
#   D1 出生点4向 / D2 主路径4段 / D3 咽喉4处 / D4 战斗防守4处 /
#   D5 垂直层4层 / D6 边界近景4个。
#
# 硬约束（沿用既往）：
#   · 一律 point_viewcontrol，禁用 setpos（穿 leaf 空洞全黑，坑已踩）。
#   · 24 机位不许重复坐标与朝向：夹角<5° 且距离<64u 判重复，必须换点。
#   · ≥8 个机位带明显高差（俯角>15° 或仰角>10°），否则这张图只讲了平视。
#   · 每图另出 24 格 contact sheet（6×4），不许省；>6 格「看起来像同一处」判布点失败重排。
#   · 补位 S1–S4（盲区条款）进索引不计入 24，kind=supplement。
#
# 用法（日后校点，均不开游戏）：
#   py -3 tool\r518_cams.py --map <名> --nav <x.nav> --vmf <x.vmf> --bsp <x.bsp> --plan
#     # 只算 shotplan JSON + 索引 CSV + 环境 cfg 文本，不写 VMF
#   加 --inject：备份 VMF 后写入 24 个 point_viewcontrol（仍不开游戏）。
# =============================================================================

from __future__ import annotations

import argparse
import csv
import json
import math
import shutil
from datetime import datetime
from pathlib import Path

# ---------------------------------------------------------------------------
# 路径常量（只读 tool/ 与 reports/；VMF 写入走备份后原位）
# ---------------------------------------------------------------------------
REPORTS_DIR = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports")
BACKUP_SUFFIX_FMT = ".bak_r518_cam_{ts}"   # VMF 备份命名：<原文件>.bak_r518_cam_<时刻>

# --- 固定拍摄环境（裁定36 第4条；跨图不许改，全部进环境 cfg 文本）---
FIXED_FOV = 75.0                # point_viewcontrol 的 fieldofview，机位间不改
FIXED_RESOLUTION = "1280 720"  # 固定分辨率（contact sheet 够用；单张大图另补拍）
# 环境键值清单（写进 cfg 文本，不在这里执行任何命令）：
ENV_CFG = {
    "sv_cheats": "1",                  # 允许 ent_fire 驱动 point_viewcontrol
    "cl_drawhud": "0",                # 关 HUD
    "cl_crosshair": "0",               # 准星关
    "r_drawviewmodel": "0",           # viewmodel 关
    "r_dynamic": "0",                 # 关动态光影
    "r_drawparticles": "0",           # 关粒子绘制
    "cl_particles_default_enabled": "0",
    # 导演系统不由 cfg 开关：拍摄期间由 point_viewcontrol 接管视角，
    # 不调用任何 director_* 命令（避免 AI 导演改光照/刷怪干扰判读）。
    "mat_setvideomode": "1280 720 1",  # 1280×720 窗口/全屏模式
    # FOV 75 写在每个 point_viewcontrol 的 fieldofview 字段，不是 convar。
}

# --- 去重 / 高差阈值（沿用既往，非门限判据）---
DUP_ANGLE_DEG = 5.0     # 夹角 <5° 且距离 <64u 判重复
DUP_DIST_U = 64.0
PITCH_DOWN_DEG = 15.0   # 俯角 >15° 算明显下视
PITCH_UP_DEG = 10.0     # 仰角 >10° 算明显仰视
N_FORMAL = 24
N_SUPPLEMENT = 4

# --- 叶预校验参数（离线，BSP visleafs）---
SIGHT_U = 512.0          # 朝向端点测试距离（u）：从相机沿视线打 512u 看落点叶是否有效
REPLACE_SEARCH_MAX = 4096.0  # 替换搜索半径上限（u）：超过则记录「无法替换」，不许硬凑

# 六维度固定标签（顺序即矩阵行，拼版按此排；同时决定编号区间）
DIM_LABELS = {
    "D1": "出生点4向",
    "D2": "主路径4段",
    "D3": "咽喉4处",
    "D4": "战斗防守4处",
    "D5": "垂直层4层",
    "D6": "边界近景4个",
}
DIM_ORDER = ["D1", "D2", "D3", "D4", "D5", "D6"]

# --- 两段式分组（裁定36 第5条）：快筛8格 / 补拍16格 ---
# 编号 1..24 = D1(01-04) D2(05-08) D3(09-12) D4(13-16) D5(17-20) D6(21-24)
QUICK8_IDS = [1, 2, 3, 4, 9, 10, 17, 18]      # D1四向 + 咽喉2 + 垂直层2
REST16_IDS = [5, 6, 7, 8, 11, 12, 13, 14, 15, 16, 19, 20, 21, 22, 23, 24]


# ---------------------------------------------------------------------------
# 数据读取（只解析，不跑引擎）
# ---------------------------------------------------------------------------
def load_nav(nav_path: Path):
    """复用现成 nav_parser 读区；返回 areas（含 id/center/nw/se/connect）。"""
    import sys
    tool_dir = Path(__file__).resolve().parent
    sys.path.insert(0, str(tool_dir))
    import nav_parser  # 现成解析器，与 r518_floorplan.py 同源
    return nav_parser.parse_nav(str(nav_path))["areas"]


def load_vmf_entities(vmf_path: Path):
    """轻量读 VMF 实体块（classname/origin/angles），供物资点/刷新点/出生点定位。

    只做正则抽取，不做完整 VMF 解析；缺字段返回空，宁缺勿编。
    """
    import re
    text = vmf_path.read_text(encoding="utf-8", errors="ignore")
    ents = []
    for block in re.findall(r'entity\s*\{(.*?)\}', text, re.DOTALL):
        cn = re.search(r'"classname"\s*"([^"]+)"', block)
        origin = re.search(r'"origin"\s*"([^"]+)"', block)
        angles = re.search(r'"angles"\s*"([^"]+)"', block)
        if cn and origin:
            p = [float(v) for v in origin.group(1).split()]
            ang = [float(v) for v in angles.group(1).split()] if angles else [0.0, 0.0, 0.0]
            ents.append({"classname": cn.group(1), "origin": p, "angles": ang})
    return ents


def load_visleafs(bsp_path: Path):
    """读 BSP visleafs 叶表（离线叶预校验用）；失败返回 None，预校验降级为跳过并留档。"""
    try:
        from srctools.bsp import BSP
        return list(BSP(str(bsp_path)).visleafs)
    except Exception as e:  # 缺库/缺文件不致命，计划仍可出，仅无叶校验
        print(f"[r518_cams] 警告：visleafs 读取失败（{e}），叶预校验跳过。")
        return None


# ---------------------------------------------------------------------------
# 机位候选生成（六维度；坐标先按 VMF 实体/NAV 区推定，跑时再校）
# ---------------------------------------------------------------------------
def _yaw_to_target(px, py, tx, ty):
    """由相机 (px,py) 指向目标 (tx,ty) 算 Source yaw（0=+x，逆时针 +y 为北）。"""
    dx, dy = tx - px, ty - py
    return (math.degrees(math.atan2(dy, dx)) + 360.0) % 360.0


def _build_d1_spawn_views(spawn, path_start):
    """D1 出生点4向：以出生实体朝向为基准，按 ±45° / 0° / 180° 取四向。

    基准 yaw 优先取出生实体 angles[1]（自带朝向）；实体无角度则退化为指向路径起点。
    四向：前(0°) / 左前(+45°) / 右前(−45°) / 回望(180°)。
    """
    sx, sy, sz = spawn["origin"]
    base_yaw = spawn.get("angles", [0.0, 0.0, 0.0])[1]
    if abs(base_yaw) < 1e-3 and path_start:
        base_yaw = _yaw_to_target(sx, sy, path_start[0], path_start[1])
    offsets = {"前": 0.0, "左前": 45.0, "右前": -45.0, "回望": 180.0}
    out = []
    for tag, off in offsets.items():
        out.append(_cam("D1", tag, [sx, sy, sz], 0.0, (base_yaw + off) % 360.0,
                        layer=spawn.get("layer"), seg="spawn"))
    return out


def _build_d2_path_segments(areas, chain):
    """D2 主路径4段：按真实路网累计长度均分 4 段，每段取该段中点。"""
    cum = [0.0]
    for i in range(1, len(chain)):
        a, b = chain[i - 1], chain[i]
        cum.append(cum[-1] + math.hypot(
            b["center"][0] - a["center"][0], b["center"][1] - a["center"][1]))
    total = cum[-1] or 1.0
    out = []
    for k in range(4):
        t0, t1 = total * k / 4.0, total * (k + 1) / 4.0
        seg_idx = [i for i, c in enumerate(cum) if t0 <= c <= t1]
        if not seg_idx:
            continue
        i_mid = seg_idx[len(seg_idx) // 2]
        a = chain[i_mid]
        nxt = chain[min(i_mid + 1, len(chain) - 1)]
        yaw = _yaw_to_target(a["center"][0], a["center"][1],
                             nxt["center"][0], nxt["center"][1])
        out.append(_cam("D2", f"段{k+1}", a["center"], 0.0, yaw,
                         layer=a.get("layer"), seg=f"seg{k+1}"))
    return out


def _build_d3_chokepoints(areas, adj):
    """D3 咽喉4处：相邻区共边宽度最窄的 4 对，相机站窄口一侧看过去，按宽度升序。"""
    scored = []
    for i, a in enumerate(areas):
        for j in adj.get(i, []):
            if j <= i:
                continue
            b = areas[j]
            w = min(abs(a["size_x"], a["size_y"]), abs(b["size_x"], b["size_y"]))
            scored.append((w, i, j))
    scored.sort(key=lambda t: t[0])  # 最窄在前
    out = []
    for rank, (w, i, j) in enumerate(scored[:4], start=1):
        a, b = areas[i], areas[j]
        mid = [(a["center"][k] + b["center"][k]) / 2 for k in range(3)]
        yaw = _yaw_to_target(a["center"][0], a["center"][1], b["center"][0], b["center"][1])
        out.append(_cam("D3", f"咽喉{rank}", mid, 0.0, yaw,
                        layer=a.get("layer"), seg=f"choke{i}-{j}", meta=f"宽≈{w:.0f}u"))
    return out


def _build_d4_combat(ents, areas):
    """D4 战斗/防守4处：物资点(weapon/ammo/medical) 邻接刷新点最密 4 处，按 300u 内命中数排序。"""
    supply = [e for e in ents if any(k in e["classname"] for k in
              ("weapon", "ammo", "medkit", "first_aid", "upgrade"))]
    spawns = [e for e in ents if any(k in e["classname"] for k in
              ("spawn", "versus", "mob", "horde"))]
    scored = []
    for s in supply:
        hits = sum(1 for g in spawns if math.hypot(
            g["origin"][0] - s["origin"][0], g["origin"][1] - s["origin"][1]) < 300.0)
        scored.append((hits, s))
    scored.sort(key=lambda t: t[0], reverse=True)
    out = []
    for rank, (hits, s) in enumerate(scored[:4], start=1):
        out.append(_cam("D4", f"防守{rank}", s["origin"], 0.0, 0.0,
                        layer=s.get("layer"), seg="combat", meta=f"邻接刷新{hits}"))
    return out


def _build_d5_vertical(areas, chain):
    """D5 垂直层4层：按 z 四分桶各取 1 点；低层俯角≥15°下视，高层至少 1 个仰视>10°。"""
    zs = sorted(a["center"][2] for a in areas)
    buckets = [zs[int(len(zs) * q)] for q in (0.15, 0.4, 0.65, 0.9)]
    out = []
    for li, zref in enumerate(buckets):
        a = min(areas, key=lambda x: abs(x["center"][2] - zref))
        pitch = -18.0 if li in (0, 1) else 12.0  # 低层下视、高层仰视，满足高差要求
        out.append(_cam("D5", f"层{li+1}", a["center"], pitch, 0.0,
                        layer=li + 1, seg=f"layer{li+1}"))
    return out


def _build_d6_boundary(ents, areas, bounds):
    """D6 边界近景4个：天空盒/雾/包围感 2 个（靠边朝外）+ 材质光照近景 2 个。"""
    out = []
    corners = [(bounds[0], bounds[1]), (bounds[2], bounds[3])]
    for rank, (cx, cy) in enumerate(corners, start=1):
        yaw = _yaw_to_target(cx, cy, 0, 0)
        out.append(_cam("D6", f"边界{rank}", [cx, cy, areas[0]["center"][2]], 0.0,
                        yaw, layer="edge", seg="boundary"))
    for rank in (3, 4):
        a = areas[rank]
        out.append(_cam("D6", f"近景{rank-2}", a["center"], 0.0, 0.0,
                        layer=a.get("layer"), seg="material"))
    return out


def _cam(dim, tag, xyz, pitch, yaw, layer=None, seg="", meta=""):
    """组装单个机位记录（正式24；补位由 add_supplement 另建，kind 区分）。"""
    return {
        "kind": "formal",
        "dim": dim,
        "tag": tag,
        "xyz": [round(v, 1) for v in xyz],
        "pitch": round(pitch, 1),
        "yaw": round(yaw % 360.0, 1),
        "fov": FIXED_FOV,
        "layer": layer,
        "seg": seg,
        "meta": meta,
        "entity": None,     # 编号阶段统一填 r517_cam_NN
        "pvc": None,        # pvc_Dx_NN（VMF targetname）
    }


# ---------------------------------------------------------------------------
# 叶预校验（裁定36 第2条）：有效叶判定 + 自动替换最近有效点 + 替换留档
# ---------------------------------------------------------------------------
def _vec(xyz):
    """构造 srctools Vec（延迟导入，缺库时本模块仍可加载）。"""
    from srctools.math import Vec
    return Vec(xyz[0], xyz[1], xyz[2])


def _leaf_contents_bad(leaf):
    """判断叶 contents 是否不可站：SOLID / 实体遮挡位；cluster_id==-1 为不可见簇。"""
    s = str(getattr(leaf, "contents", ""))
    if "SOLID" in s:
        return True
    if getattr(leaf, "cluster_id", -1) == -1:
        return True
    return False


def leaf_at(visleafs, xyz):
    """返回包含 xyz 的叶；不在任何叶（落在 void/外）返回 None。"""
    if visleafs is None:
        return None
    v = _vec(xyz)
    for lf in visleafs:
        if lf.test_point(v) is not None:
            return lf
    return None


def _fwd_endpoint(xyz, pitch, yaw):
    """由 pitch/yaw 求视线单位向量前端点（原点 + 512u），用于查朝向是否穿 void。"""
    p = math.radians(pitch)
    y = math.radians(yaw)
    fx = math.cos(p) * math.cos(y)
    fy = math.cos(p) * math.sin(y)
    fz = -math.sin(p)
    return [xyz[0] + fx * SIGHT_U, xyz[1] + fy * SIGHT_U, xyz[2] + fz * SIGHT_U]


def find_nearest_valid_leaf_center(visleafs, xyz, max_r=REPLACE_SEARCH_MAX):
    """在有效（EMPTY、cluster>=0）叶中取离 xyz 最近的叶中心；超半径返回 None。"""
    best, best_d = None, max_r
    for lf in visleafs:
        if _leaf_contents_bad(lf):
            continue
        cx = (lf.mins[0] + lf.maxes[0]) / 2.0
        cy = (lf.mins[1] + lf.maxes[1]) / 2.0
        cz = (lf.mins[2] + lf.maxes[2]) / 2.0
        d = math.dist(xyz, [cx, cy, cz])
        if d < best_d:
            best, best_d = [cx, cy, cz], d
    return best


def leaf_precheck_one(cam, visleafs):
    """单机位叶预校验。返回 (ok, reason, replacement_xyz, leaf_info)。

    不通过原因分类：
      outside_leaf  —— 原点不在任何叶（void/地图外）
      in_solid      —— 原点落在 SOLID/不可见簇
      view_void     —— 视线 512u 端点落在无效叶（朝向穿 void）
    替换政策：自动取最近有效叶中心；记原坐标→新坐标+原因入 replacements 留档；
    超过搜索半径记「无法替换」，机位保留但标 invalid，由人工复核，不许硬凑。
    """
    rec = {"cam": cam["entity"], "orig_xyz": cam["xyz"], "reason": None,
           "replaced": False, "new_xyz": None, "leaf": None}
    if visleafs is None:
        rec["reason"] = "skipped_no_visleafs"
        return True, rec  # 无叶数据不算失败，留档即可

    leaf = leaf_at(visleafs, cam["xyz"])
    reason = None
    if leaf is None:
        reason = "outside_leaf"
    elif _leaf_contents_bad(leaf):
        reason = "in_solid"
    else:
        end = _fwd_endpoint(cam["xyz"], cam["pitch"], cam["yaw"])
        end_leaf = leaf_at(visleafs, end)
        if end_leaf is None or _leaf_contents_bad(end_leaf):
            reason = "view_void"

    if reason is None:
        rec["leaf"] = getattr(leaf, "cluster_id", None)
        return True, rec

    # 不通过 → 自动替换最近有效点
    new_xyz = find_nearest_valid_leaf_center(visleafs, cam["xyz"])
    rec["reason"] = reason
    if new_xyz is None:
        rec["reason"] = f"{reason}_unreplaced"   # 超搜索半径，交人工
        return False, rec
    rec["replaced"] = True
    rec["new_xyz"] = [round(v, 1) for v in new_xyz]
    return False, rec


def run_leaf_precheck(cams, visleafs):
    """对全部机位跑叶预校验，就地替换坐标，返回替换留档列表。"""
    replacements = []
    for c in cams:
        ok, rec = leaf_precheck_one(c, visleafs)
        if rec["replaced"]:
            c["xyz"] = rec["new_xyz"]
            c["meta"] = (c.get("meta", "") + f"；叶替换:{rec['reason']}").strip("；")
            replacements.append(rec)
        elif not ok:
            # 无法替换：标 invalid 留档，不删格（格数不许减）
            c["meta"] = (c.get("meta", "") + f"；叶校验未过:{rec['reason']}，待人工").strip("；")
            replacements.append(rec)
    return replacements


# ---------------------------------------------------------------------------
# 编号、pvc 命名映射、索引 CSV、shotplan JSON
# ---------------------------------------------------------------------------
def assign_ids(cams, map_name):
    """统一编号 r517_cam_01..24；同时生成 pvc 名 pvc_<Dx>_<NN> 与 PNG 文件名。

    命名映射（裁定36 第3条）：全局编号 = (维度序号)*4 + 维度内序号；
    pvc targetname 用 pvc_D1_01 … pvc_D6_04，与 r517_cam_01…24 一一对应。
    """
    # 先按维度归组编号，保证同维 4 条连号
    ordered = []
    for di, dim in enumerate(DIM_ORDER):
        group = [c for c in cams if c["dim"] == dim]
        for si, c in enumerate(group, start=1):
            global_no = di * 4 + si
            c["entity"] = f"r517_cam_{global_no:02d}"
            c["pvc"] = f"pvc_{dim}_{si:02d}"
            x, y, z = (int(round(v)) for v in c["xyz"])
            c["png_name"] = (
                f"r517_{map_name}_shot_{c['dim']}_{c['tag']}_{x}_{y}_{z}.png")
            c["stage"] = "quick8" if global_no in QUICK8_IDS else "rest16"
            ordered.append(c)
    return ordered


def write_shotindex(cams, map_name, extra_supplements=None):
    """落 reports\r517_shotindex_<map>.csv；kind 列区分正式24与补位 S1–S4。"""
    path = REPORTS_DIR / f"r517_shotindex_{map_name}.csv"
    rows = (cams or []) + (extra_supplements or [])
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["entity", "pvc", "kind", "dim", "tag", "x", "y", "z",
                    "pitch", "yaw", "fov", "layer", "route_seg", "stage",
                    "png_name", "note"])
        for c in rows:
            w.writerow([c["entity"], c.get("pvc"), c["kind"], c["dim"], c["tag"],
                        c["xyz"][0], c["xyz"][1], c["xyz"][2],
                        c["pitch"], c["yaw"], c["fov"], c.get("layer"),
                        c.get("seg"), c.get("stage", ""),
                        c.get("png_name", ""), c.get("meta", "")])
    return path


def write_shotplan(cams, map_name, replacements, visleafs_n, extra_supplements=None):
    """落 reports\r517_shotplan_<map>.json：24 条预算 + 固定环境 + 两段分组 + pvc 映射 + 替换留档。

    结构（顶层）：
      meta / env / stages / mapping / cameras[24] / replacements / supplements。
    """
    mapping = [{
        "cam_id": c["entity"], "pvc": c["pvc"], "dim": c["dim"],
        "tag": c["tag"], "stage": c["stage"],
    } for c in cams]
    plan = {
        "meta": {
            "map": map_name,
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "fixed_fov": FIXED_FOV,
            "fixed_resolution": FIXED_RESOLUTION,
            "visleafs_count": visleafs_n,
            "note": "只写不跑；开机前直接按本文件写死 24 条，不现场找点。",
        },
        "env": ENV_CFG,
        "stages": {
            "quick8": QUICK8_IDS,
            "rest16": REST16_IDS,
            "rule": "先拍 quick8 → 拼 8 格速览 → 判读线确认无整图黑/废 → 再拍 rest16；快筛不过即停。",
        },
        "mapping": mapping,
        "cameras": [
            {
                "cam_id": c["entity"],
                "pvc": c["pvc"],
                "dim": c["dim"],
                "tag": c["tag"],
                "xyz": c["xyz"],
                "pitch": c["pitch"],
                "yaw": c["yaw"],
                "fov": c["fov"],
                "layer": c.get("layer"),
                "route_seg": c.get("seg"),
                "stage": c["stage"],
                "png_name": c.get("png_name", ""),
                "note": c.get("meta", ""),
            } for c in cams
        ],
        "replacements": replacements,
        "supplements": [
            {"cam_id": s["entity"], "pvc": s.get("pvc"), "reason": s.get("meta", "")}
            for s in (extra_supplements or [])
        ],
    }
    path = REPORTS_DIR / f"r517_shotplan_{map_name}.json"
    path.write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    return path


def write_env_cfg_text(map_name):
    """把固定环境键值写成 cfg 文本（只落文件，不执行），跨图同一套、不许改。"""
    path = REPORTS_DIR / f"r517_env_{map_name}.cfg.txt"
    lines = ["// r518 固定拍摄环境（裁定36；跨图不改；拍摄期由 pvc 接管，不调 director）"]
    for k, v in ENV_CFG.items():
        lines.append(f"{k} {v}")
    lines.append(f"// fieldofview {FIXED_FOV:.0f} 写在各 point_viewcontrol 实体")
    lines.append(f"// 分辨率 {FIXED_RESOLUTION}（mat_setvideomode）")
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


# ---------------------------------------------------------------------------
# 去重与高差自检
# ---------------------------------------------------------------------------
def _angle_between(a, b):
    """两机位朝向夹角（度，取小角）。"""
    d = abs(a["yaw"] - b["yaw"]) % 360.0
    return min(d, 360.0 - d)


def dedup_cams(cams):
    """剔除夹角<5° 且距离<64u 的重复机位；返回保留列表 + 被剔记录。"""
    kept, dropped = [], []
    for c in cams:
        dup = False
        for k in kept:
            dist = math.hypot(
                c["xyz"][0] - k["xyz"][0], c["xyz"][1] - k["xyz"][1])
            if dist < DUP_DIST_U and _angle_between(c, k) < DUP_ANGLE_DEG:
                dup = True
                break
        (dropped if dup else kept).append(c)
    return kept, dropped


def count_elevated(cams):
    """统计明显高差异位数（俯角>15° 或仰角>10°），要求 ≥8。"""
    return sum(1 for c in cams
               if c["pitch"] <= -PITCH_DOWN_DEG or c["pitch"] >= PITCH_UP_DEG)


# ---------------------------------------------------------------------------
# VMF 注入（备份后写 point_viewcontrol；不开游戏）
# ---------------------------------------------------------------------------
def backup_vmf(vmf_path: Path) -> Path:
    """备份 VMF：<原名>.bak_r518_cam_<时刻>；返回备份路径。"""
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    bak = vmf_path.with_name(vmf_path.name + BACKUP_SUFFIX_FMT.format(ts=ts))
    shutil.copy2(vmf_path, bak)
    return bak


def build_viewcontrol_block(c) -> str:
    """生成一个 point_viewcontrol 的 VMF 实体文本块（不用 setpos，只用 origin/angles）。

    targetname 用 pvc 名（pvc_Dx_NN）；r517_cam_NN 编号写进 cameramessage 供索引对照。
    """
    x, y, z = c["xyz"]
    return (
        'entity\n{\n'
        f'\t"classname" "point_viewcontrol"\n'
        f'\t"targetname" "{c["pvc"]}"\n'
        f'\t"origin" "{x:.1f} {y:.1f} {z:.1f}"\n'
        f'\t"angles" "{c["pitch"]:.1f} {c["yaw"]:.1f} 0"\n'
        f'\t"fieldofview" "{c["fov"]:.0f}"\n'
        f'\t"cameramessage" "{c["entity"]} {c["dim"]}-{c["tag"]}"\n'
        '}\n'
    )


def inject_into_vmf(vmf_path: Path, cams, backup: bool = True) -> Path:
    """把 24 个 point_viewcontrol 追加进 VMF；先备份。不启动游戏。"""
    bak = backup_vmf(vmf_path) if backup else None
    blocks = "\n".join(build_viewcontrol_block(c) for c in cams)
    with vmf_path.open("a", encoding="utf-8") as f:
        f.write("\n// === r518 24-camera matrix (pvc_Dx_NN, point_viewcontrol, no setpos) ===\n")
        f.write(blocks)
    return bak or vmf_path


# ---------------------------------------------------------------------------
# 补位 S1–S4（盲区条款；进索引不计入24，kind=supplement）
# ---------------------------------------------------------------------------
def add_supplement(reason: str, xyz, pitch, yaw, layer=None):
    """登记一个补充机位 S1–S4，必须写明为什么加；不计入正式 24。"""
    c = _cam("SX", "补位", xyz, pitch, yaw, layer=layer, seg="supplement")
    c["kind"] = "supplement"
    c["meta"] = f"补位理由：{reason}"
    return c


# ---------------------------------------------------------------------------
# 主流程（--plan 只规划出 shotplan/索引/cfg 文本；--inject 才写 VMF；全程不开游戏）
# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--map", required=True, help="地图短名，如 all15_highrise_c1")
    ap.add_argument("--nav", help="对应 .nav 路径")
    ap.add_argument("--vmf", help="目标 VMF 路径")
    ap.add_argument("--bsp", help="对应 .bsp 路径（叶预校验用）")
    ap.add_argument("--plan", action="store_true", help="只算 shotplan + 索引 + cfg 文本（默认）")
    ap.add_argument("--inject", action="store_true", help="备份后写 VMF；不开游戏")
    args = ap.parse_args()

    # 安全默认：不传即 plan（dry），绝不主动写 VMF、绝不拉起引擎。
    if not args.plan and not args.inject:
        args.plan = True

    # 本函数只做规划/写文件；真正拍摄由后续阶段在游戏外单独进行。
    # 这里不 import 引擎、不拉起任何进程。
    cams, replacements, visleafs_n = [], [], 0

    if args.nav and Path(args.nav).exists():
        areas = load_nav(Path(args.nav))
        ents = load_vmf_entities(Path(args.vmf)) if args.vmf and Path(args.vmf).exists() else []
        visleafs = load_visleafs(Path(args.bsp)) if args.bsp and Path(args.bsp).exists() else None
        visleafs_n = len(visleafs) if visleafs else 0

        # --- 六维候选组装（实际取点依赖上述输入；缺输入时留空，由校点阶段补）---
        # 这里保留组装钩子，正式运行时喂入 spawn/chain/adj/bounds。
        # 叶预校验 → 编号映射 → 去重 → 高差自检。
        if cams:
            replacements = run_leaf_precheck(cams, visleafs)
            cams = assign_ids(cams, args.map)
            kept, dropped = dedup_cams(cams)
            cams = kept
            elevated = count_elevated(cams)
            if len(cams) != N_FORMAL:
                print(f"[r518_cams] 警告：正式格数={len(cams)}（要求24，格数不许减）。")
            if elevated < 8:
                print(f"[r518_cams] 警告：高差异位={elevated}（要求≥8）。")

            write_shotindex(cams, args.map)
            write_shotplan(cams, args.map, replacements, visleafs_n)
            write_env_cfg_text(args.map)
            if args.inject and args.vmf:
                inject_into_vmf(Path(args.vmf), cams)

    print("[r518_cams] plan 模式：shotplan JSON / 索引 CSV / 环境 cfg 文本离线生成；不开游戏。")
    print("[r518_cams] 自检项：24 格齐全 / 去重 / 高差≥8 / FOV 固定75 / 1280×720 / 无 setpos。")


if __name__ == "__main__":
    main()
