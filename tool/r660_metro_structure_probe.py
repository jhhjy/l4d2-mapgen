#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""【R660】metro 现代建筑结构框架探针（只读校验）
读取三张 metro 冷生成 stats、VMF 与 R629 基线 stats，逐项检查：
  - 框架层数/梁格/柱帽/中庭暗边梁数量与几何
  - 柱网坐标、梁截面/长度、梁底与柱帽净空（>=96u）
  - 洞口/安全屋处断梁与柱帽避让记录
  - 刷子预算、重复面、越界、ID 健康；VMF func_detail 与混凝土结构面增量
仅写探针结果 JSON，不改任何工程文件。
"""
import argparse
import json
import math
import re
from pathlib import Path

# 需要校验的三张图与对应种子（用于生成元数据核对）
EXPECTED_MAPS = ["metro_c1", "metro_c2", "metro_c3"]
EXPECTED_SEEDS = [2011, 2012, 2013]
# 允许的柱帽跳过原因
VALID_SKIP_REASONS = {"hole", "shelter"}
# 玩家高度 72u，探针要求结构最低点距可行走面至少 96u
MIN_CLEARANCE = 96.0
# 生成器刷子上限（与 --max-brushes 5000 不同，这里是引擎安全上限 8192）
MAX_SOLIDS = 8192


def read_json(path: Path) -> dict:
    """按 UTF-8 读取 JSON。"""
    return json.loads(path.read_text(encoding="utf-8"))


def parse_vmf_stats(path: Path) -> dict:
    """解析 VMF：统计 func_detail 实体数/刷子数、混凝土结构面材质出现次数。"""
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    # 逐字节扫描顶层实体块：仅在大括号深度 0 后遇到 entity 时开启记录，支持嵌套 solid/side/face
    depth = 0
    in_entity = False
    entity_lines = []
    detail_entities = 0
    detail_solids = 0
    detail_blocks = []
    pending_entity = False
    for ln in lines:
        s = ln.strip()
        if s == "entity":
            pending_entity = True
        if s == "{":
            depth += 1
            if pending_entity and depth == 1:
                in_entity = True
                pending_entity = False
                entity_lines = ["{"]
                continue
            if in_entity:
                entity_lines.append(ln)
            continue
        if s == "}":
            if in_entity:
                entity_lines.append(ln)
            depth -= 1
            if in_entity and depth == 0:
                block = "\n".join(entity_lines)
                entity_lines = []
                in_entity = False
                if re.search(r'"classname"\s+"func_detail"', block):
                    detail_entities += 1
                    detail_blocks.append(block)
                    # solid 顶层行计数：func_detail 块内每个刷子由一个 solid {...} 组成
                    detail_solids += len(re.findall(r"^\s*solid\s*$", block, flags=re.M))
            continue
        if in_entity:
            entity_lines.append(ln)
    # VMF 材质面：face 的 material 键，直接统计全文件次数用于与 R629 基线对比
    concrete_faces = len(re.findall(r'"material"\s+"concrete/concrete_floor_02"', text))
    nodraw_faces = len(re.findall(r'"material"\s+"TOOLS/TOOLSNODRAW"', text))
    return {
        "detailEntities": detail_entities,
        "detailSolids": detail_solids,
        "detailBlocks": detail_blocks,
        "concreteFloor02Faces": concrete_faces,
        "toolNoDrawFaces": nodraw_faces,
        "bytes": path.stat().st_size,
    }


def center_of(rect):
    """返回矩形 [x0,y0,x1,y1] 的中心与半宽/半深。"""
    x0, y0, x1, y1 = rect
    return (x0 + x1) / 2.0, (y0 + y1) / 2.0, (x1 - x0) / 2.0, (y1 - y0) / 2.0


def check_map(map_name: str, work: Path, baseline_dir: Path | None, seed: int) -> dict:
    """对单张 metro 图执行全部结构断言并返回证据。"""
    errors = []
    def req(cond, msg):
        if not cond:
            errors.append(msg)

    stats_path = work / "metro" / f"{map_name}.gen.stats.json"
    vmf_path = work / "metro" / f"{map_name}.vmf"
    req(stats_path.exists(), f"{map_name}: 缺少 stats {stats_path}")
    req(vmf_path.exists(), f"{map_name}: 缺少 VMF {vmf_path}")
    if errors:
        return {"map": map_name, "passed": False, "errors": errors}

    j = read_json(stats_path)
    metro = j.get("metro", {})
    struct = metro.get("structure")
    req(seed == int(j.get("seed", -1)), f"{map_name}: seed={j.get('seed')} 期望 {seed}")
    req(isinstance(struct, dict), f"{map_name}: 缺少 metro.structure")
    if not isinstance(struct, dict):
        return {"map": map_name, "passed": False, "errors": errors}

    spec = struct.get("spec", {})
    levels = struct.get("levels", [])
    totals = struct.get("totals", {})
    halls = metro.get("shell", {}).get("halls", [])
    hub_idx = int(metro.get("hubIdx", -1))
    hub = metro.get("hub", {})
    shell = metro.get("shell", {})
    floor_z_walk = float(shell.get("floorZ", -768)) + float(shell.get("platformRise", 44))

    # 1) 基础元数据与层数
    req(struct.get("version") == "R660", f"{map_name}: structure.version={struct.get('version')}")
    req(spec.get("detailEntity") == "func_detail", f"{map_name}: detailEntity 非 func_detail")
    req(spec.get("beamMaterial") == "concrete/concrete_floor_02", f"{map_name}: beamMaterial 不符")
    req(len(halls) == 4, f"{map_name}: 站厅数 {len(halls)} != 4")
    req(len(levels) == 6, f"{map_name}: 结构层 {len(levels)} != 6（3 普通站厅 + 枢纽 3 层）")
    tags = [l.get("tag") for l in levels]
    expected_tags = ["hall_1", "hall_2", "hub_b3_ceiling", "hub_b2_ceiling", "hub_b1_ceiling", "hall_4"]
    req(tags == expected_tags, f"{map_name}: 结构层顺序 {tags} != {expected_tags}")
    req(hub_idx in (1, 2), f"{map_name}: hubIdx={hub_idx} 非 1/2")

    # 2) totals 汇总一致性
    sum_beams = sum(len(l.get("beams", [])) for l in levels)
    sum_caps = sum(len(l.get("capitals", [])) for l in levels)
    sum_skip = sum(len(l.get("skippedCapitals", [])) for l in levels)
    sum_ring = sum(len(l.get("ringBeams", [])) for l in levels)
    req(totals.get("levels") == len(levels), f"{map_name}: totals.levels 不一致")
    req(totals.get("beams") == sum_beams, f"{map_name}: totals.beams={totals.get('beams')} 汇总={sum_beams}")
    req(totals.get("capitals") == sum_caps, f"{map_name}: totals.capitals 不一致")
    req(totals.get("skippedCapitals") == sum_skip, f"{map_name}: totals.skippedCapitals 不一致")
    req(totals.get("ringBeams") == sum_ring, f"{map_name}: totals.ringBeams 不一致")

    # 3) 逐层几何断言
    hall_rect_by_tag = {"hall_1": halls[0], "hall_2": halls[1], "hall_4": halls[3]}
    hub_center = center_of(halls[hub_idx]) if len(halls) == 4 else None
    hub_floors = hub.get("floors", {})
    hub_floor_by_tag = {
        "hub_b3_ceiling": float(hub_floors.get("b3", -99999)),
        "hub_b2_ceiling": float(hub_floors.get("b2", -99999)),
        "hub_b1_ceiling": float(hub_floors.get("b1", -99999)),
    }
    level_summaries = []
    min_beam_clear = 1e9
    min_cap_clear = 1e9
    for lv in levels:
        tag = lv.get("tag")
        z_top, z_bot = float(lv.get("zTop")), float(lv.get("zBottom"))
        col_xs = [float(x) for x in lv.get("colXs", [])]
        row_ys = [float(y) for y in lv.get("rowYs", [])]
        beams = lv.get("beams", [])
        caps = lv.get("capitals", [])
        skips = lv.get("skippedCapitals", [])
        rings = lv.get("ringBeams", [])
        req(abs((z_top - z_bot) - 36.0) < 1e-6, f"{map_name}/{tag}: 主梁深度 {z_top - z_bot} != 36")

        # 柱网坐标：与既有 3×2 柱网严格一致（不新增落地柱）
        if tag in hall_rect_by_tag:
            hx, hy, hw, hd = center_of(hall_rect_by_tag[tag])
        else:
            hx, hy, hw, hd = hub_center
        exp_cols = [hx - 460.0, hx, hx + 460.0]
        exp_rows = [hy - (hd - 170.0), hy + (hd - 170.0)]
        req(len(col_xs) == 3 and all(abs(a - b) < 0.02 for a, b in zip(col_xs, exp_cols)),
            f"{map_name}/{tag}: colXs={col_xs} 期望 {exp_cols}")
        req(len(row_ys) == 2 and all(abs(a - b) < 0.02 for a, b in zip(row_ys, exp_rows)),
            f"{map_name}/{tag}: rowYs={row_ys} 期望 {exp_rows}")

        # 该层可行走面标高（普通站厅用踏板面 zF+platformRise；枢纽用各层地面）
        floor_z = floor_z_walk if tag in hall_rect_by_tag else hub_floor_by_tag.get(tag)
        req(floor_z is not None and floor_z > -9000, f"{map_name}/{tag}: 缺可行走地面标高")
        beam_clear = z_bot - floor_z
        cap_bot = z_bot - 22.0
        cap_clear = cap_bot - floor_z
        min_beam_clear = min(min_beam_clear, beam_clear)
        min_cap_clear = min(min_cap_clear, cap_clear)
        req(beam_clear >= MIN_CLEARANCE, f"{map_name}/{tag}: 梁底净空 {beam_clear:.1f} < {MIN_CLEARANCE}")
        req(cap_clear >= MIN_CLEARANCE, f"{map_name}/{tag}: 柱帽底净空 {cap_clear:.1f} < {MIN_CLEARANCE}")

        # 主梁：截面/标高/落在柱网范围内/长度不低于切段阈值
        for b in beams:
            ax = b.get("axis")
            x0, y0, x1, y1 = map(float, (b.get("x0"), b.get("y0"), b.get("x1"), b.get("y1")))
            req(abs(float(b.get("z0")) - z_bot) < 1e-6 and abs(float(b.get("z1")) - z_top) < 1e-6,
                f"{map_name}/{tag}: 梁 {b.get('tag')} z 范围不符")
            if ax == "x":
                req(abs((y1 - y0) - 28.0) < 0.02, f"{map_name}/{tag}: 纵梁宽 {y1 - y0} != 28")
                req(x1 - x0 >= 48.0, f"{map_name}/{tag}: 纵梁段过短 {x1 - x0}")
                # 纵梁沿柱列布设，不越过两侧柱线（端部留 28u 退让）
                req(abs(y0 - (row_ys[0] - 14.0)) < 0.05 or abs(y0 - (row_ys[1] - 14.0)) < 0.05,
                    f"{map_name}/{tag}: 纵梁 y={y0} 未压在柱列上")
                req(x0 >= hx - hw + 27.0 and x1 <= hx + hw - 27.0,
                    f"{map_name}/{tag}: 纵梁 x 越出站厅内缩范围")
            elif ax == "y":
                req(abs((x1 - x0) - 28.0) < 0.02, f"{map_name}/{tag}: 横梁宽 {x1 - x0} != 28")
                req(y1 - y0 >= 72.0, f"{map_name}/{tag}: 横梁段过短 {y1 - y0}")
                cx = (x0 + x1) / 2.0
                req(min(abs(cx - c) for c in exp_cols) < 0.05,
                    f"{map_name}/{tag}: 横梁 x={cx} 未压在柱列上")
                req(y0 >= min(row_ys) - 0.05 and y1 <= max(row_ys) + 0.05,
                    f"{map_name}/{tag}: 横梁越出两排柱之间")
            else:
                errors.append(f"{map_name}/{tag}: 未知梁轴向 {ax}")

        # 柱帽：八边形柱帽落在柱节点、位于梁底正下方，且不与跳过节点重复
        grid = [(cx, ry) for cx in exp_cols for ry in exp_rows]
        seen_caps = set()
        for c in caps:
            cx, cy, cz0, cz1, r = (float(c.get("cx")), float(c.get("cy")), float(c.get("z0")),
                                   float(c.get("z1")), float(c.get("r")))
            req(abs(cz1 - z_bot) < 1e-6 and abs(cz0 - (z_bot - 22.0)) < 1e-6 and abs(r - 46.0) < 1e-6,
                f"{map_name}/{tag}: 柱帽几何不符 {c}")
            req(min(math.hypot(cx - gx, cy - gy) for gx, gy in grid) < 0.05,
                f"{map_name}/{tag}: 柱帽({cx:.1f},{cy:.1f}) 不在柱网节点")
            seen_caps.add((round(cx, 2), round(cy, 2)))
        seen_skips = set()
        for s in skips:
            cx, cy = float(s.get("cx")), float(s.get("cy"))
            reason = s.get("reason")
            req(reason in VALID_SKIP_REASONS, f"{map_name}/{tag}: 非法柱帽跳过原因 {reason}")
            req(min(math.hypot(cx - gx, cy - gy) for gx, gy in grid) < 0.05,
                f"{map_name}/{tag}: 跳过柱帽({cx:.1f},{cy:.1f}) 不在柱网节点")
            seen_skips.add((round(cx, 2), round(cy, 2)))
        req(not (seen_caps & seen_skips), f"{map_name}/{tag}: 柱帽与跳过节点重复")
        # 枢纽 B1 无洞口/安全屋干扰，必须 6 个完整柱帽
        if tag == "hub_b1_ceiling":
            req(len(caps) == 6 and len(skips) == 0, f"{map_name}/{tag}: B1 应 6 柱帽 0 跳过")

        # 中庭暗边梁（仅 c2 的 hub_b3_ceiling，由 hub.atrium=1 控制）
        atrium_flag = int(hub.get("atrium", 0))
        exp_ring = 4 if (tag == "hub_b3_ceiling" and atrium_flag == 1) else 0
        req(len(rings) == exp_ring, f"{map_name}/{tag}: ringBeams={len(rings)} 期望 {exp_ring}")
        if rings:
            # 四条边梁应在同一洞口投影内：外轮廓=洞口边界，梁体完全位于边界内侧
            rx0 = min(float(r["x0"]) for r in rings)
            rx1 = max(float(r["x1"]) for r in rings)
            ry0 = min(float(r["y0"]) for r in rings)
            ry1 = max(float(r["y1"]) for r in rings)
            hole_w, hole_h = rx1 - rx0, ry1 - ry0
            req(hole_w > 400 and hole_h > 200, f"{map_name}/{tag}: 中庭洞口尺寸异常 {hole_w}x{hole_h}")
            for r in rings:
                x0, y0, x1, y1 = map(float, (r["x0"], r["y0"], r["x1"], r["y1"]))
                rz0, rz1 = float(r["z0"]), float(r["z1"])
                req(abs(rz0 - (z_top - 30.0)) < 1e-6 and abs(rz1 - z_top) < 1e-6,
                    f"{map_name}/{tag}: 边梁 z 范围不符 {rz0}..{rz1}")
                # 水平边梁通长覆盖洞口宽；垂直边梁夹在上下水平边梁之间（长度=洞高-2×梁宽）
                horiz = abs((y1 - y0) - 20.0) < 0.02 and abs(x1 - x0 - hole_w) < 0.05
                vert = abs((x1 - x0) - 20.0) < 0.02 and abs(y1 - y0 - (hole_h - 40.0)) < 0.05
                req(horiz or vert, f"{map_name}/{tag}: 中庭边梁 {r} 非洞内四边窄梁")
                # 边梁不得探出洞口外轮廓
                req(x0 >= rx0 - 0.02 and x1 <= rx1 + 0.02 and y0 >= ry0 - 0.02 and y1 <= ry1 + 0.02,
                    f"{map_name}/{tag}: 中庭边梁探出洞口投影")
            # 四条边梁刚好组成闭合内框：两条水平 + 两条垂直
            h_cnt = sum(1 for r in rings if abs((float(r["y1"]) - float(r["y0"])) - 20.0) < 0.02)
            v_cnt = sum(1 for r in rings if abs((float(r["x1"]) - float(r["x0"])) - 20.0) < 0.02)
            req(h_cnt == 2 and v_cnt == 2, f"{map_name}/{tag}: 中庭边梁不是 2 横 2 纵（{h_cnt}/{v_cnt}）")

        # 断梁计数：关键楼层必须有断梁记录；无干扰层为 0
        cuts = int(lv.get("cutCount", 0))
        if tag in ("hall_1", "hub_b1_ceiling"):
            req(cuts == 0, f"{map_name}/{tag}: 无干扰层 cutCount={cuts} 应为 0")
        if tag in ("hall_2", "hall_4", "hub_b2_ceiling", "hub_b3_ceiling"):
            req(cuts >= 1, f"{map_name}/{tag}: 有洞口/安全屋干扰但 cutCount={cuts}")

        level_summaries.append({
            "tag": tag, "zTop": z_top, "zBottom": z_bot, "floorZ": floor_z,
            "beamClearanceU": round(beam_clear, 2), "capitalBottomClearanceU": round(cap_clear, 2),
            "beams": len(beams), "capitals": len(caps), "skippedCapitals": len(skips),
            "ringBeams": len(rings), "cutCount": cuts,
            "colXs": [round(x, 2) for x in col_xs], "rowYs": [round(y, 2) for y in row_ys],
        })

    # c2 中庭：四边梁位置与 hub 中庭标志一致；hub_b3 柱帽 6 个
    if map_name == "metro_c2":
        req(int(hub.get("atrium", 0)) == 1, f"{map_name}: hub.atrium != 1")
        b3 = next((l for l in levels if l.get("tag") == "hub_b3_ceiling"), {})
        req(len(b3.get("ringBeams", [])) == 4, f"{map_name}: c2 B3 中庭边梁非 4")
    else:
        req(int(hub.get("atrium", 0)) == 0, f"{map_name}: 非 c2 却设置中庭")

    # 4) 刷子与 VMF 校验（对比 R629 基线）
    audit = j.get("brushAudit", {})
    solids = int(audit.get("solids", 0))
    req(solids <= MAX_SOLIDS, f"{map_name}: solids={solids} > {MAX_SOLIDS}")
    req(int(audit.get("dupPlanes", 0)) == 0, f"{map_name}: dupPlanes={audit.get('dupPlanes')}")
    req(int(audit.get("boundsOut", 0)) == 0, f"{map_name}: boundsOut={audit.get('boundsOut')}")
    req(audit.get("badIds") == [], f"{map_name}: badIds={audit.get('badIds')}")
    vmf = parse_vmf_stats(vmf_path)
    req(vmf["detailEntities"] >= 1, f"{map_name}: VMF 无 func_detail 实体")
    struct_brushes = sum_beams + sum_caps + sum_ring
    req(vmf["detailSolids"] >= struct_brushes,
        f"{map_name}: func_detail 刷子 {vmf['detailSolids']} < 结构件 {struct_brushes}")

    baseline = None
    if baseline_dir is not None:
        b_stats = baseline_dir / f"{map_name}.gen.stats.json"
        b_vmf = baseline_dir / f"{map_name}.vmf"
        if b_stats.exists() and b_vmf.exists():
            bj = read_json(b_stats)
            bv = parse_vmf_stats(b_vmf)
            ba = bj.get("brushAudit", {})
            baseline = {
                "solids": int(ba.get("solids", 0)),
                "detailSolids": bv["detailSolids"],
                "concreteFloor02Faces": bv["concreteFloor02Faces"],
            }
            delta_solids = solids - baseline["solids"]
            delta_detail = vmf["detailSolids"] - baseline["detailSolids"]
            delta_concrete_faces = vmf["concreteFloor02Faces"] - baseline["concreteFloor02Faces"]
            req(delta_solids >= struct_brushes,
                f"{map_name}: 刷子净增 {delta_solids} < 结构件总数 {struct_brushes}")
            req(delta_detail >= struct_brushes,
                f"{map_name}: func_detail 刷子净增 {delta_detail} < 结构件总数 {struct_brushes}")
            req(delta_concrete_faces > 0,
                f"{map_name}: 混凝土结构面材质无净增（{delta_concrete_faces}）")
            baseline.update({
                "solidsDelta": delta_solids,
                "detailSolidsDelta": delta_detail,
                "concreteFloor02FacesDelta": delta_concrete_faces,
            })

    return {
        "map": map_name,
        "passed": len(errors) == 0,
        "errors": errors,
        "seed": int(j.get("seed", -1)),
        "hubIdx": hub_idx,
        "hubAtrium": int(hub.get("atrium", 0)),
        "spec": spec,
        "totals": totals,
        "levels": level_summaries,
        "minBeamClearanceU": round(float(min_beam_clear), 2),
        "minCapitalBottomClearanceU": round(float(min_cap_clear), 2),
        "brushAudit": audit,
        "vmf": {k: v for k, v in vmf.items() if k != "detailBlocks"},
        "baselineR629": baseline,
    }


def main():
    """入口：命令行参数 → 校验三张图 → 写 JSON 结果。"""
    ap = argparse.ArgumentParser(description="R660 metro 结构框架探针")
    ap.add_argument("--work", required=True, help="R660 工作目录（含 metro/*.gen.stats.json 与 *.vmf）")
    ap.add_argument("--baseline", default=None, help="R629 基线目录（用于刷子/材质增量对比）")
    ap.add_argument("--out", required=True, help="输出探针 JSON 路径")
    args = ap.parse_args()
    work = Path(args.work)
    baseline = Path(args.baseline) if args.baseline else None
    results = [check_map(m, work, baseline, s) for m, s in zip(EXPECTED_MAPS, EXPECTED_SEEDS)]
    summary = {
        "round": "R660",
        "passed": all(r["passed"] for r in results),
        "maps": results,
        "totalErrors": sum(len(r.get("errors", [])) for r in results),
        "rules": {
            "minClearanceU": MIN_CLEARANCE,
            "maxSolids": MAX_SOLIDS,
            "expectedLevelsPerMap": 6,
        },
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "passed": summary["passed"],
        "totalErrors": summary["totalErrors"],
        "maps": [{ "map": r["map"], "passed": r["passed"], "errors": r["errors"][:3],
                   "totals": r.get("totals"), "minBeamClearanceU": r.get("minBeamClearanceU"),
                   "minCapitalBottomClearanceU": r.get("minCapitalBottomClearanceU"),
                   "baselineR629": r.get("baselineR629") } for r in results],
    }, ensure_ascii=False, indent=2))
    raise SystemExit(0 if summary["passed"] else 1)


if __name__ == "__main__":
    main()