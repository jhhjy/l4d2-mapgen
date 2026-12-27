#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R657 现代建筑结构图纸探针（中文注释）。

核对 city 生成器统计中的“街墙基座 + 退台上段裙房 + 外露柱网/转换带/屋顶平台栏板”
是否在三张图上逐栋落地，并与 R626 基线对比确认大堂/总高/NAV 地面相关字段未被改动。
输出 JSON + Markdown，供报告引用。不修改任何地图文件。
"""
import argparse
import json
import re
from pathlib import Path

U_PER_M = 39.3701  # 1m = 39.3701 Source 单位（与生成器口径一致）

CHECKS = []


def add(cid, name, ok, detail):
    """登记一条检查结果。"""
    CHECKS.append({"id": cid, "name": name, "ok": bool(ok), "detail": detail})


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stats", required=True)
    ap.add_argument("--vmf", required=True)
    ap.add_argument("--baseline", default="")
    ap.add_argument("--out-json", required=True)
    ap.add_argument("--out-md", required=True)
    args = ap.parse_args()

    stats = load_json(args.stats)
    cc = stats.get("cityCenterCluster") or {}
    towers = cc.get("towers") or []
    pod = cc.get("podium") or {}
    spec = pod.get("structureSpec") or {}
    audit = stats.get("brushAudit") or {}
    pod_towers = [t for t in towers if t.get("podium")]

    # C01 汇总层：两段式裙房标记、6 栋配楼、规格存在
    add("C01", "汇总层两段式裙房标记",
        pod.get("twoTier") is True and pod.get("towers") == 6 and len(pod_towers) == 6 and bool(spec),
        f"twoTier={pod.get('twoTier')}, towers={pod.get('towers')}, specKeys={len(spec)}")

    # C02 层数拆分：基座 3 层 + 上段 1–3 层 = 总层数
    base_ok, base_detail = True, []
    for t in pod_towers:
        p = t["podium"]
        f, b, u = p.get("floors"), p.get("baseFloors"), p.get("upperFloors")
        ok = (b == 3 and u == f - b and 1 <= u <= 3)
        if not ok:
            base_ok = False
        base_detail.append(f"{t['name']}:{f}={b}+{u}")
    add("C02", "基座/上段层数拆分（3 + 1–3）", base_ok, ", ".join(base_detail))

    # C03 四向退台：每侧 >=30u，上段平面严格位于基座平面内，且与 stepBackU 一致
    sb_ok, sb_detail, sb_min = True, [], 10**9
    for t in pod_towers:
        p = t["podium"]
        fp, ufp, sb = p["footprint"], p["upperFootprint"], p["stepBackU"]
        calc = [ufp[0] - fp[0], ufp[1] - fp[1], fp[2] - ufp[2], fp[3] - ufp[3]]
        ok = (sb == calc and min(sb) >= 30 and all(v > 0 for v in sb))
        sb_min = min(sb_min, min(sb))
        if not ok:
            sb_ok = False
        sb_detail.append(f"{t['name']}:{min(sb)}..{max(sb)}u")
    add("C03", "四向退台 >=30u 且与平面一致", sb_ok, f"min={sb_min}u; " + ", ".join(sb_detail))

    # C04 上段裙房与塔楼下段关系：每侧恰外凸 6u，形成避免共面的收边
    rel_ok, rel_detail = True, []
    for t in pod_towers:
        p = t["podium"]
        tf, uf = p["towerLowerFootprint"], p["upperFootprint"]
        deltas = [tf[0] - uf[0], tf[1] - uf[1], uf[2] - tf[2], uf[3] - tf[3]]
        if deltas != [6, 6, 6, 6]:
            rel_ok = False
            rel_detail.append(f"{t['name']}:{deltas}")
    add("C04", "上段裙房=塔楼下段外皮+6u 收边", rel_ok,
        "6/6 栋满足" if rel_ok else "; ".join(rel_detail))

    # C05 基座柱网：每向 2–3 跨，跨距 180–295.3u（约 4.57–7.5m，上限对应 7.5m）
    bay_ok, bay_detail, sp_min, sp_max = True, [], 10**9, 0
    for t in pod_towers:
        p = t["podium"]
        for n, sp in zip(p["structuralBayCount"], p["baySpacingU"]):
            sp_min, sp_max = min(sp_min, sp), max(sp_max, sp)
            if not (2 <= n <= 3 and 180 <= sp <= 295.3):
                bay_ok = False
        bay_detail.append(f"{t['name']}:{p['structuralBayCount']}/{p['baySpacingU']}")
    add("C05", "基座柱网 2–3 跨且跨距 <=7.5m", bay_ok,
        f"spacing={sp_min:.1f}–{sp_max:.1f}u ({sp_min/U_PER_M:.2f}–{sp_max/U_PER_M:.2f}m); " + ", ".join(bay_detail))

    # C06 结构构件计数：每栋外露柱/肋/转换带/栏板段数与柱网一致
    el_ok, el_detail, el_total = True, [], 0
    for t in pod_towers:
        p = t["podium"]
        bx, by = p["structuralBayCount"]
        se = p.get("structuralElements") or {}
        want = (bx - 1) * 2 + (by - 1) * 2
        ok = (se.get("baseBayColumns") == want and se.get("baseCornerColumns") == 4 and
              se.get("upperCornerColumns") == 4 and se.get("upperFins") == 8 and
              se.get("transferBelts") == 1 and se.get("parapetSegments") == 8)
        if not ok:
            el_ok = False
        el_total += sum(int(v) for v in se.values())
        el_detail.append(f"{t['name']}:{sum(int(v) for v in se.values())}")
    add("C06", "结构构件计数与柱网/退台一致", el_ok,
        f"per_tower_total={el_total}; " + ", ".join(el_detail))

    # C07 标高关系：stepZ = 吊顶Z + 顶板20 + 2*层高；平台面 = stepZ+18；栏板=44u
    z_ok, z_detail = True, []
    slab = spec.get("lobbySlabU", 20)
    belt_h = spec.get("transferBeltH", 36)
    parapet = spec.get("parapetH", 44)
    for t in pod_towers:
        p, lo = t["podium"], t["lobby"]
        z_step = lo["ceilZ"] + slab + (p["baseFloors"] - 1) * p["storyHeightU"]
        ok = (p["stepZ"] == z_step and p["terraceDeckZ"] == z_step + belt_h // 2 and p["parapetH"] == parapet)
        if not ok:
            z_ok = False
            z_detail.append(f"{t['name']}:{p['stepZ']} vs {z_step}")
    add("C07", "转换带/平台/栏板标高公式", z_ok,
        f"stepZ=ceilZ+20+2*story; deck=stepZ+{belt_h//2}; parapet={parapet}u; " + ("6/6 栋满足" if z_ok else "; ".join(z_detail)))

    # C08 与 R626 基线比较：总高/裙房层数高度/大堂全部保持不变
    base_ok2, base_detail2 = True, "未提供基线"
    if args.baseline and Path(args.baseline).exists():
        bl = load_json(args.baseline)
        bcc = bl.get("cityCenterCluster") or {}
        bmap = {t["name"]: t for t in bcc.get("towers") or []}
        bad = []
        for t in towers:
            b = bmap.get(t["name"])
            if not b:
                bad.append(f"{t['name']}:missing")
                continue
            keys = [("topZ", t.get("topZ"), b.get("topZ")),
                    ("podiumH", t.get("podiumH"), b.get("podiumH")),
                    ("gTop", t.get("gTop"), b.get("gTop"))]
            tp, bp = t.get("podium") or {}, b.get("podium") or {}
            for k in ("floors", "heightU", "topZ", "footprint", "material"):
                keys.append((f"podium.{k}", tp.get(k), bp.get(k)))
            for k in ("clearHeight", "floorZ", "ceilZ", "doorWidth", "doorHeight", "footprint"):
                keys.append((f"lobby.{k}", (t.get("lobby") or {}).get(k), (b.get("lobby") or {}).get(k)))
            for label, va, vb in keys:
                if va != vb:
                    bad.append(f"{t['name']}.{label}:{va}!={vb}")
        base_ok2 = len(bad) == 0
        base_detail2 = "6 栋总高/裙房/大堂字段与 R626 逐项一致" if base_ok2 else "; ".join(bad[:8])
    add("C08", "R626 基线总高/裙房/大堂字段不变", base_ok2, base_detail2)

    # C09 大堂保留：净高224/门洞168x144/地坪=gTop/平面=基座平面
    lobby_ok, lobby_detail = True, []
    for t in pod_towers:
        lo, p = t["lobby"], t["podium"]
        ok = (lo["clearHeight"] == 224 and lo["doorWidth"] == 168 and lo["doorHeight"] == 144 and
              lo["floorZ"] == t["gTop"] and lo["footprint"] == p["footprint"])
        if not ok:
            lobby_ok = False
            lobby_detail.append(t["name"])
    add("C09", "大堂净高/门洞/平面保持 R603 规格", lobby_ok,
        "6/6 栋 match" if lobby_ok else ",".join(lobby_detail))

    # C10 刷子预算与几何健康：solids<=8192、dupPlanes=0、boundsOut=0、badIds 空
    solids = audit.get("solids", 99999)
    ok10 = (solids <= 8192 and audit.get("dupPlanes") == 0 and audit.get("boundsOut") == 0 and
            not audit.get("badIds"))
    add("C10", "刷子预算/几何健康", ok10,
        f"solids={solids}/8192, faces={audit.get('faces')}, dupPlanes={audit.get('dupPlanes')}, boundsOut={audit.get('boundsOut')}, badIds={len(audit.get('badIds') or [])}")

    # C11 VMF 文本证据：玻璃栏板与铝框材质均出现
    vmf_txt = Path(args.vmf).read_text(encoding="utf-8", errors="ignore")
    glass_n = len(re.findall(r"coord2map/curtain_glass", vmf_txt))
    alu_n = len(re.findall(r"coord2map/frame_alu", vmf_txt))
    add("C11", "VMF 含玻璃栏板/铝构件材质", glass_n > 0 and alu_n > 0,
        f"curtain_glass_refs={glass_n}, frame_alu_refs={alu_n}")

    # C12 与基线相比刷子净增在合理区间（新增两段体量+柱网+转换带+栏板，而非大规模重写）
    delta_ok, delta_detail = True, "未提供基线"
    if args.baseline and Path(args.baseline).exists():
        bl = load_json(args.baseline)
        bsol = (bl.get("brushAudit") or {}).get("solids", 0)
        delta = solids - bsol
        delta_ok = 120 <= delta <= 420
        delta_detail = f"baseline_solids={bsol}, r657_solids={solids}, delta={delta:+d}"
    add("C12", "相对 R626 刷子净增合理", delta_ok, delta_detail)

    passed = sum(1 for c in CHECKS if c["ok"])
    total = len(CHECKS)
    result = {
        "probe": "r657_structure_probe",
        "map": stats.get("name"),
        "seed": stats.get("seed"),
        "stats": str(Path(args.stats)),
        "vmf": str(Path(args.vmf)),
        "baseline": args.baseline,
        "passed": passed,
        "total": total,
        "all_pass": passed == total,
        "checks": CHECKS,
        "summary": {
            "solids": solids,
            "faces": audit.get("faces"),
            "step_back_min_u": sb_min,
            "bay_spacing_min_u": sp_min,
            "bay_spacing_max_u": sp_max,
            "structural_element_total": el_total,
            "towers": [t["name"] for t in pod_towers],
        },
    }
    Path(args.out_json).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    md = [f"# R657 结构图纸探针 · {result['map']}",
          "",
          f"- 结果：**{passed}/{total} PASS**（all_pass={result['all_pass']}）",
          f"- 种子：{result['seed']}；刷子：{solids}/8192，面数：{audit.get('faces')}",
          f"- 退台最小：{sb_min}u（{sb_min/U_PER_M:.2f}m）；柱距：{sp_min:.1f}–{sp_max:.1f}u（{sp_min/U_PER_M:.2f}–{sp_max/U_PER_M:.2f}m）",
          "",
          "| 编号 | 检查 | 结果 | 证据 |",
          "|---|---|---|---|"]
    for c in CHECKS:
        md.append(f"| {c['id']} | {c['name']} | {'PASS' if c['ok'] else 'FAIL'} | {c['detail']} |")
    Path(args.out_md).write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"R657_PROBE {result['map']} {passed}/{total} all_pass={result['all_pass']}")


if __name__ == "__main__":
    main()