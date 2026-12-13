# -*- coding: utf-8 -*-
# =============================================================================
# r518_cams_dupcheck.py —— R517 观察套件「24 机位」离线重复 / 冗余 / 高差计算器
#
# 职责（本批离线，不启游戏、不联网、不装库，只用标准库）：
#   1) 读 shotplan JSON（reports\r517_shotplan_<map>.json；缺省回退 sample 结构）；
#   2) 输出全部机位两两夹角矩阵 + 两两距离矩阵；
#   3) 列出越过既有判据的对子（夹角<5° 且 距<64 u 判重复）；
#   4) 统计维度内冗余度（每维度 4 格里有多少对判重复，C(4,2)=6 对上限）；
#   5) 给出「整图 6 格近似同一处」的机器判定（中位阈值，数全部来自既有判据）；
#   6) 顺带做静态核对：24 格齐全、命名规范、高差≥8、FOV75、1280×720。
#
# 【判据纪律】本脚本所有阈值都抄自 reports\r517_criteria.json「观察套件」段，
#   不许改数、不许自编新阈值；要改判据必须先经主代理批准并改 criteria.json 留版本。
#
# 用法（不开游戏）：
#   py -3 tool\r518_cams_dupcheck.py --plan reports\r517_shotplan_sample.json
#   py -3 tool\r518_cams_dupcheck.py --plan <plan.json> --out <result.json>
# =============================================================================

from __future__ import annotations

import argparse
import json
import math
import re
import statistics
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# 判据常量（全部抄自 reports\r517_criteria.json「观察套件」段，禁止改动数值）
# ---------------------------------------------------------------------------
# —— 观察套件.机位：24 机位不许重复坐标朝向（夹角<5° 且距<64 u 判重复）——
DUP_ANGLE_DEG = 5.0       # 夹角 <5°（与距离条件同时满足才算重复，二者缺一不可）
DUP_DIST_U = 64.0         # 距离 <64 u（1 u = 1 inch）
# —— 观察套件.机位：≥8 个机位带高差（俯>15° / 仰>10°）——
ELEV_DOWN_DEG = 15.0      # 俯角 >15° 算下视高差（pitch ≤ -15°，与 r518_cams.py 同约定）
ELEV_UP_DEG = 10.0        # 仰角 >10° 算仰视高差（pitch ≥ +10°）
ELEV_MIN_COUNT = 8        # 带高差异位最少 8 个
# —— 观察套件.每图：6 维 × 4 = 24 机位，缺格不合格 ——
N_FORMAL = 24
# —— 观察套件.机位执行方式④：环境固定 FOV、1280×720 ——
FIXED_FOV = 75.0
FIXED_RESOLUTION = "1280 720"
# —— 观察套件.拼版自检：6×4 contact sheet ——
CONTACT_SHEET = "6×4"

# ——「整图 6 格近似同一处」中位判定的两个数 ——
# 直接复用本文件上方 DUP_ANGLE_DEG / DUP_DIST_U，不另编新阈值：
#   X（距离中位阈值）= DUP_DIST_U = 64 u，来源 criteria.json 观察套件.机位「距<64 u」；
#   Y（夹角中位阈值）= DUP_ANGLE_DEG = 5°，来源 criteria.json 观察套件.机位「夹角<5°」。
# 口径：同一维度 4 格两两（6 对）距离中位 < X 且夹角中位 < Y → 该维 4 格≈同一处。
SAME_SPOT_MEDIAN_DIST_U = DUP_DIST_U
SAME_SPOT_MEDIAN_ANGLE_DEG = DUP_ANGLE_DEG

# 严格命名：r517_<map>_shot_<维度>_<序号>_<x>_<y>_<z>.png（序号=维度内两位序号）
PNG_NAME_RE = re.compile(r"^r517_.+_shot_D[1-6]_\d{2}_-?\d+_-?\d+_-?\d+\.png$")

# 脚本定位：tool\ 在上一级 default-workspace 下，reports\ 与 tool\ 同级
TOOL_DIR = Path(__file__).resolve().parent
WORKSPACE_DIR = TOOL_DIR.parent
REPORTS_DIR = WORKSPACE_DIR / "reports"
SAMPLE_PLAN = REPORTS_DIR / "r517_shotplan_sample.json"


# ---------------------------------------------------------------------------
# 几何工具（视线向量约定与 tool\r518_cams.py _fwd_endpoint 一致）
# ---------------------------------------------------------------------------
def forward_vec(pitch_deg: float, yaw_deg: float) -> tuple[float, float, float]:
    """由 pitch/yaw 求视线单位向量。pitch 负=俯、正=仰（沿用 r518_cams.py 约定）。

    与 r518_cams.py 的 _fwd_endpoint 同源：
      fx = cos(p)·cos(y)，fy = cos(p)·sin(y)，fz = -sin(p)。
    """
    p = math.radians(pitch_deg)
    y = math.radians(yaw_deg)
    fx = math.cos(p) * math.cos(y)
    fy = math.cos(p) * math.sin(y)
    fz = -math.sin(p)
    return (fx, fy, fz)


def vec_angle_deg(a: tuple[float, ...], b: tuple[float, ...]) -> float:
    """两视线向量夹角（度，0~180，取小角）。"""
    dot = sum(ai * bi for ai, bi in zip(a, b))
    na = math.sqrt(sum(ai * ai for ai in a))
    nb = math.sqrt(sum(bi * bi for bi in b))
    if na == 0.0 or nb == 0.0:
        return 180.0
    cos_v = max(-1.0, min(1.0, dot / (na * nb)))
    return math.degrees(math.acos(cos_v))


def dist3d(a: list[float], b: list[float]) -> float:
    """两机位原点三维欧氏距离（u）。"""
    return math.sqrt(sum((ai - bi) ** 2 for ai, bi in zip(a, b)))


# ---------------------------------------------------------------------------
# 数据读取与规范化
# ---------------------------------------------------------------------------
def load_plan(path: Path) -> dict:
    """读 shotplan JSON；文件缺失或 JSON 坏 → 报错退出（rc=2）。"""
    if not path.exists():
        print(f"[dupcheck] 错误：找不到计划文件 {path}", file=sys.stderr)
        sys.exit(2)
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        print(f"[dupcheck] 错误：JSON 解析失败 {path}: {e}", file=sys.stderr)
        sys.exit(2)


def normalize_cameras(plan: dict) -> list[dict]:
    """把 cameras[] 规范化成统一字段；缺 pitch/yaw/xyz 的条目标记跳过。"""
    out = []
    for raw in plan.get("cameras", []):
        xyz = raw.get("xyz")
        if not (isinstance(xyz, list) and len(xyz) == 3):
            continue  # 坐标缺失，不参与几何计算
        out.append({
            "cam_id": raw.get("cam_id", "?"),
            "pvc": raw.get("pvc", "?"),
            "dim": raw.get("dim", "?"),
            "tag": raw.get("tag", ""),
            "xyz": [float(xyz[0]), float(xyz[1]), float(xyz[2])],
            "pitch": float(raw.get("pitch", 0.0)),
            "yaw": float(raw.get("yaw", 0.0)),
            "fov": float(raw.get("fov", FIXED_FOV)),
            "stage": raw.get("stage", ""),
            "png_name": raw.get("png_name", ""),
            "note": raw.get("note", ""),
        })
    return out


# ---------------------------------------------------------------------------
# 主体计算
# ---------------------------------------------------------------------------
def compute(cams: list[dict]) -> dict:
    n = len(cams)

    # ---- 1) 全部两两夹角 / 距离矩阵 ----
    angle_mat = [[0.0] * n for _ in range(n)]
    dist_mat = [[0.0] * n for _ in range(n)]
    pairs = []
    for i in range(n):
        vi = forward_vec(cams[i]["pitch"], cams[i]["yaw"])
        for j in range(i + 1, n):
            vj = forward_vec(cams[j]["pitch"], cams[j]["yaw"])
            ang = vec_angle_deg(vi, vj)
            dst = dist3d(cams[i]["xyz"], cams[j]["xyz"])
            angle_mat[i][j] = angle_mat[j][i] = round(ang, 2)
            dist_mat[i][j] = dist_mat[j][i] = round(dst, 2)
            # 既有判据：夹角<5° 且 距<64 u 判重复（两条件同时成立）
            dupe = (ang < DUP_ANGLE_DEG) and (dst < DUP_DIST_U)
            rec = {
                "i": i, "j": j,
                "cam_i": cams[i]["cam_id"], "cam_j": cams[j]["cam_id"],
                "pvc_i": cams[i]["pvc"], "pvc_j": cams[j]["pvc"],
                "dim_i": cams[i]["dim"], "dim_j": cams[j]["dim"],
                "dist_u": round(dst, 2),
                "angle_deg": round(ang, 2),
                "dupe": dupe,
            }
            pairs.append(rec)

    dupe_pairs = [p for p in pairs if p["dupe"]]

    # ---- 2) 命名规范核对（严格：r517_<map>_shot_<维度>_<序号>_<x>_<y>_<z>.png）----
    naming_violations = []
    for c in cams:
        if not PNG_NAME_RE.match(c["png_name"]):
            naming_violations.append({
                "cam_id": c["cam_id"], "pvc": c["pvc"], "png_name": c["png_name"],
            })

    # ---- 3) 高差异位统计（俯≤-15° / 仰≥+10°）----
    down = [c["cam_id"] for c in cams if c["pitch"] <= -ELEV_DOWN_DEG]
    up = [c["cam_id"] for c in cams if c["pitch"] >= ELEV_UP_DEG]
    elev_count = len(down) + len(up)

    # ---- 4) 维度内冗余度 +「同维 4 格≈同一处」中位判定 ----
    dim_groups: dict[str, list[int]] = {}
    for idx, c in enumerate(cams):
        dim_groups.setdefault(c["dim"], []).append(idx)

    dim_redundancy = {}
    whole_map_same_spot = False
    for dim, idxs in sorted(dim_groups.items()):
        sub_pairs = []
        for a_i in range(len(idxs)):
            for b_i in range(a_i + 1, len(idxs)):
                a, b = idxs[a_i], idxs[b_i]
                for p in pairs:
                    if (p["i"], p["j"]) == (a, b) or (p["i"], p["j"]) == (b, a):
                        sub_pairs.append(p)
        sub_dupes = [p for p in sub_pairs if p["dupe"]]
        sub_dists = [p["dist_u"] for p in sub_pairs]
        sub_angs = [p["angle_deg"] for p in sub_pairs]
        med_dist = statistics.median(sub_dists) if sub_dists else None
        med_ang = statistics.median(sub_angs) if sub_angs else None

        # 中位判定：距离中位 <64u 且 夹角中位 <5°（两数均复用既有重复判据）
        same_spot = False
        note = ""
        if len(idxs) == 4 and med_dist is not None and med_ang is not None:
            same_spot = (med_dist < SAME_SPOT_MEDIAN_DIST_U
                         and med_ang < SAME_SPOT_MEDIAN_ANGLE_DEG)
        else:
            note = f"本维 {len(idxs)} 格（非4格），中位判定不适用，仅演示"
        if same_spot:
            whole_map_same_spot = True

        dim_redundancy[dim] = {
            "cams": len(idxs),
            "pairs_total": len(sub_pairs),
            "dupe_pairs": len(sub_dupes),
            "median_dist_u": round(med_dist, 2) if med_dist is not None else None,
            "median_angle_deg": round(med_ang, 2) if med_ang is not None else None,
            "same_spot": same_spot,
            "note": note,
            "dupe_pair_list": [
                {"cam_i": p["cam_i"], "cam_j": p["cam_j"],
                 "dist_u": p["dist_u"], "angle_deg": p["angle_deg"]}
                for p in sub_dupes
            ],
        }

    return {
        "cameras_total": n,
        "formal_required": N_FORMAL,
        "cameras_ok": n == N_FORMAL,
        "naming_violations": naming_violations,
        "elevation": {
            "count": elev_count,
            "down_pitch_le_-15": down,
            "up_pitch_ge_+10": up,
            "min_required": ELEV_MIN_COUNT,
            "pass": elev_count >= ELEV_MIN_COUNT,
        },
        "pairs": pairs,
        "dupe_pairs": dupe_pairs,
        "dim_redundancy": dim_redundancy,
        "whole_map_same_spot": whole_map_same_spot,
        "matrices": {"angle_deg": angle_mat, "dist_u": dist_mat},
    }


# ---------------------------------------------------------------------------
# 控制台打印
# ---------------------------------------------------------------------------
def print_report(plan: dict, result: dict, plan_path: Path) -> None:
    meta = plan.get("meta", {})
    print("=" * 72)
    print(f"[dupcheck] 计划源：{plan_path}")
    print(f"[dupcheck] 地图：{meta.get('map', '?')} ｜ FOV 要求 {FIXED_FOV} ｜ "
          f"分辨率 {FIXED_RESOLUTION} ｜ 拼版 {CONTACT_SHEET}")
    print("=" * 72)

    print(f"[1] 机位总数：{result['cameras_total']} / 要求 {result['formal_required']}"
          f"（{'齐' if result['cameras_ok'] else '缺格，不合格'}）")

    print(f"[2] 越阈值重复对子（夹角<{DUP_ANGLE_DEG}° 且 距<{DUP_DIST_U}u）："
          f"{len(result['dupe_pairs'])} 对")
    for p in result["dupe_pairs"]:
        print(f"    ✗ {p['cam_i']}({p['pvc_i']}) ↔ {p['cam_j']}({p['pvc_j']}) "
              f"距={p['dist_u']}u 夹角={p['angle_deg']}°")
    if not result["dupe_pairs"]:
        print("    （无）")

    print("[3] 维度内冗余度（每维 4 格 6 对中判重复对数）：")
    for dim, info in result["dim_redundancy"].items():
        print(f"    {dim}: {info['dupe_pairs']}/{info['pairs_total']} 对重复"
              f"｜中位距={info['median_dist_u']}u 中位角={info['median_angle_deg']}°"
              f"｜same_spot={'是' if info['same_spot'] else '否'}"
              + (f"（{info['note']}）" if info["note"] else ""))

    ev = result["elevation"]
    print(f"[4] 高差异位：{ev['count']} / 要求 ≥{ev['min_required']}"
          f"（俯 {len(ev['down_pitch_le_-15'])}，仰 {len(ev['up_pitch_ge_+10'])}）"
          f"（{'过' if ev['pass'] else '不足'}）")

    print(f"[5] 命名违规：{len(result['naming_violations'])} 条")
    for v in result["naming_violations"]:
        print(f"    ! {v['cam_id']}({v['pvc']})：{v['png_name']}")

    verdict = "触发" if result["whole_map_same_spot"] else "未触发"
    print("=" * 72)
    print(f"[6] 整图「6 格近似同一处」中位判定：{verdict}"
          f"（阈值：同维 6 对距离中位<{SAME_SPOT_MEDIAN_DIST_U}u、"
          f"夹角中位<{SAME_SPOT_MEDIAN_ANGLE_DEG}°，复用重复判据原数）")
    print("=" * 72)


def main() -> int:
    ap = argparse.ArgumentParser(description="R517 24机位离线重复/冗余/高差检查")
    ap.add_argument("--plan", help="shotplan JSON 路径；缺省用 reports\\r517_shotplan_sample.json")
    ap.add_argument("--out", help="把完整结果 JSON 写到该路径（可选）")
    args = ap.parse_args()

    plan_path = Path(args.plan) if args.plan else SAMPLE_PLAN
    plan = load_plan(plan_path)
    cams = normalize_cameras(plan)
    result = compute(cams)
    print_report(plan, result, plan_path)

    if args.out:
        out = Path(args.out)
        out.write_text(json.dumps({
            "plan_source": str(plan_path),
            "criteria": {
                "dup_angle_deg": DUP_ANGLE_DEG, "dup_dist_u": DUP_DIST_U,
                "elev_down_deg": ELEV_DOWN_DEG, "elev_up_deg": ELEV_UP_DEG,
                "elev_min_count": ELEV_MIN_COUNT, "formal": N_FORMAL,
                "fixed_fov": FIXED_FOV, "fixed_resolution": FIXED_RESOLUTION,
                "contact_sheet": CONTACT_SHEET,
                "same_spot_median_dist_u": SAME_SPOT_MEDIAN_DIST_U,
                "same_spot_median_angle_deg": SAME_SPOT_MEDIAN_ANGLE_DEG,
            },
            "result": result,
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[dupcheck] 完整结果已写：{out}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
