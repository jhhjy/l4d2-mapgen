#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# R603-d 城市图纸规则探针：
#   读取 coord2map 生成的 .gen.stats.json 与 .vmf，核对 R603 图纸规则是否真正落地：
#   D1 街道断面（2×3.5m 车道 / 0.35m 路缘 / 4.0m 人行道 / 退界 3m 商业街·5m 主干道）；
#   D2 配楼实体裙房（2–6 层、层高 156–271u、总高 738–1240u、总高与塔冠位置保持不变）；
#   D3 门脸节奏（每临街边 ≥2 铺、铺宽 3.6–12.2m、连续空白实墙 ≤3.05m、橱窗/店招/霓虹数量）；
#   D4 配楼大堂净高（224u=5.69m、入口门 168×144u）；
#   D5 runs（生成元数据 / 侧车字段 / VMF 与关键材质存在，证明证据链完整）。
# 用法：
#   python r603_city_drawings_probe.py --stats x.gen.stats.json --vmf x.vmf \
#       --out-json drawings_r603.json --out-md drawings_r603.md [--allow-pilot]
import argparse
import json
import sys
from pathlib import Path

U = 39.3701  # 1m = 39.3701u，与 coord2map.mjs 的 u() 同口径

def close(a, b, tol=1.0):
    return abs(float(a) - float(b)) <= tol

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stats", required=True)
    ap.add_argument("--vmf", required=True)
    ap.add_argument("--out-json", required=True)
    ap.add_argument("--out-md", default="")
    ap.add_argument("--allow-pilot", action="store_true", help="试点模式：允许只有 1 栋带裙房")
    args = ap.parse_args()

    checks = []
    def add(cid, name, ok, detail):
        checks.append({"id": cid, "name": name, "ok": bool(ok), "detail": str(detail)})

    sp = Path(args.stats)
    vp = Path(args.vmf)
    stats = {}
    if sp.exists():
        stats = json.loads(sp.read_text(encoding="utf-8"))
    vmf_text = vp.read_text(encoding="utf-8", errors="ignore") if vp.exists() else ""

    # ---------- D1 街道断面 ----------
    st = stats.get("streetSpec") or {}
    counts = st.get("counts") or {}
    d1_ok = bool(st)
    add("D1.1", "streetSpec 落盘", d1_ok, "存在 streetSpec" if d1_ok else "缺少 streetSpec")
    if d1_ok:
        lane_ok = st.get("laneCount") == 2 and 3.25 <= float(st.get("laneWidthM", 0)) <= 3.75
        add("D1.2", "车道 2 条 × 3.25–3.75m", lane_ok,
            f"laneCount={st.get('laneCount')} laneWidthM={st.get('laneWidthM')}")
        sw_ok = (float(st.get("sidewalkWidthM", 0)) >= 4.0
                 and float(st.get("sidewalkMinM", 0)) >= 2.5
                 and float(st.get("sidewalkCommercialMinM", 0)) >= 4.0)
        add("D1.3", "人行道 ≥2.5m / 商业段 ≥4.0m", sw_ok,
            f"实配={st.get('sidewalkWidthM')}m 下限={st.get('sidewalkMinM')}m 商业下限={st.get('sidewalkCommercialMinM')}m")
        curb_ok = 0.25 <= float(st.get("curbWidthM", 0)) <= 0.45
        add("D1.4", "路缘 0.25–0.45m", curb_ok, f"curbWidthM={st.get('curbWidthM')}")
        set_ok = close(st.get("setbackArterialM", 0), 5.0) and close(st.get("setbackCommercialM", 0), 3.0)
        add("D1.5", "退界 主干道 5m / 商业街 3m", set_ok,
            f"arterial={st.get('setbackArterialM')}m commercial={st.get('setbackCommercialM')}m")
        geo_ok = (close(st.get("roadWidthU", 0), 2 * 3.5 * U, 1.5)
                  and close(st.get("curbWidthU", 0), 0.35 * U, 1.0)
                  and int(st.get("sidewalkWidthU", 0)) == round(4.0 * U)
                  and close(st.get("corridorHalfM", 0), 7.85, 0.05)
                  and close(st.get("buildingLineCommercialU", 0), 11.0 * U, 2.0))
        add("D1.6", "断面实配几何一致（7m 路 + 2×0.35m 缘 + 2×4m 人行道 = 15.7m）", geo_ok,
            f"road={st.get('roadWidthU')}u curb={st.get('curbWidthU')}u sidewalk={st.get('sidewalkWidthU')}u "
            f"corridorHalf={st.get('corridorHalfM')}m 商业控制线={round(float(st.get('buildingLineCommercialU',0))/U,2)}m")
        cnt_ok = int(counts.get("road", 0)) > 0 and int(counts.get("pavement", 0)) > 0 and int(counts.get("curbs", 0)) > 0
        add("D1.7", "街道几何实际生成（路/缘/人行道计数 >0）", cnt_ok,
            f"road={counts.get('road')} curbs={counts.get('curbs')} pavement={counts.get('pavement')} "
            f"cross={counts.get('cross')} dashes={counts.get('dashes')}")
    else:
        for cid, nm in [("D1.2","车道"),("D1.3","人行道"),("D1.4","路缘"),("D1.5","退界"),
                        ("D1.6","断面实配"),("D1.7","街道几何计数")]:
            add(cid, nm, False, "缺少 streetSpec")

    # ---------- D2 配楼实体裙房 ----------
    cluster = stats.get("cityCenterCluster") or {}
    towers = cluster.get("towers") or []
    min_towers = 1 if args.allow_pilot else 6
    add("D2.1", "配楼数量满足", len(towers) >= min_towers, f"towers={len(towers)} 需≥{min_towers}")
    pod_towers = [t for t in towers if t.get("podium")]
    need_pod = 1 if args.allow_pilot else len(towers)
    add("D2.2", "实体裙房覆盖（试点=1 / 正式=全部）", len(pod_towers) >= need_pod and len(pod_towers) > 0,
        f"带裙房 {len(pod_towers)}/{len(towers)}（需≥{need_pod}）")
    bad = []
    stories, heights = [], []
    for t in pod_towers:
        p = t.get("podium") or {}
        nm = t.get("name", "?")
        floors = int(p.get("floors", 0))
        story = float(p.get("storyHeightU", 0))
        hgt = float(p.get("heightU", 0))
        top = float(p.get("topZ", 0))
        gtop = float(t.get("gTop", 0))
        legacy_ph = float(t.get("legacyPh", 0))
        h = float(t.get("h", 0))
        stories.append(story); heights.append(hgt)
        exp_h = 244 + (floors - 1) * story
        exp_top = gtop + exp_h
        exp_tower_top = gtop + legacy_ph + h + 352
        ok = (bool(p.get("solid"))
              and 2 <= floors <= 6
              and 156 - 1 <= story <= 271 + 1
              and 3.96 - 0.02 <= story / U <= 6.88 + 0.02
              and 738 <= hgt <= 1240
              and 18.75 - 0.05 <= hgt / U <= 31.5 + 0.05
              and close(hgt, exp_h, 1.0)
              and close(top, exp_top, 1.0)
              and close(float(t.get("topZ", 0)), exp_tower_top, 1.0)
              and top <= gtop + legacy_ph + 0.66 * h - 150)
        if not ok:
            bad.append(f"{nm}:floors={floors},story={story:.1f}u,height={hgt:.1f}u,topZ={top:.1f},gTop={gtop:.1f}")
    add("D2.3", "裙房 2–6 层 / 层高 156–271u / 总高 738–1240u / 大堂 244u 公式一致", len(bad) == 0,
        f"异常={len(bad)}" + (("；" + " | ".join(bad[:4])) if bad else ""))
    preserve_bad = []
    for t in towers:
        gtop = float(t.get("gTop", 0)); legacy_ph = float(t.get("legacyPh", 0)); h = float(t.get("h", 0))
        if not close(float(t.get("topZ", 0)), gtop + legacy_ph + h + 352, 1.0):
            preserve_bad.append(t.get("name", "?"))
    add("D2.4", "总高/塔冠位置相对 R600 保持不变", len(preserve_bad) == 0,
        f"偏差={len(preserve_bad)}" + (("；" + ",".join(preserve_bad)) if preserve_bad else ""))
    if pod_towers:
        add("D2.5", "裙房高度区间（4–6 层、中位≈817u 研究值）",
            4 <= min(int(t["podium"]["floors"]) for t in pod_towers) <= 6,
            f"floors={[t['podium']['floors'] for t in pod_towers]} "
            f"heightU={[round(t['podium']['heightU']) for t in pod_towers]} "
            f"storyM={[round(t['podium']['storyHeightU']/U,2) for t in pod_towers]}")
    else:
        add("D2.5", "裙房高度区间", False, "无带裙房配楼")

    # ---------- D3 门脸节奏 ----------
    sf = stats.get("storefront") or {}
    sf_ok = bool(sf)
    add("D3.1", "storefront 落盘", sf_ok, "存在 storefront" if sf_ok else "缺少 storefront")
    if sf_ok:
        widths = [float(x) for x in (sf.get("bayWidthsU") or [])]
        min_w = min(widths) if widths else 0.0
        max_w = max(widths) if widths else 0.0
        shops = int(sf.get("shops", 0))
        edges = int(sf.get("shopEdges", 0))
        add("D3.2", "每临街边 ≥2 铺（15.24m ≥2 店）",
            edges > 0 and int(sf.get("minShopsPerEdge", 0)) >= 2 and shops >= 2 * edges,
            f"临街边={edges} 铺数={shops} 每边铺数={sf.get('minShopsPerEdge')}–{sf.get('maxShopsPerEdge')}")
        add("D3.3", "铺宽全部落在 3.6–12.2m",
            bool(widths) and len(widths) == shops and min_w >= 3.6 * U - 1.5 and max_w <= 12.2 * U + 1.5,
            f"铺宽={round(min_w/U,2)}–{round(max_w/U,2)}m（n={len(widths)}，shops={shops}）")
        add("D3.4", "连续空白实墙 ≤3.05m（120u）",
            float(sf.get("maxBlankRunU", 9999)) <= 120.1 and float(sf.get("maxBlankWallM", 0)) <= 3.05,
            f"maxBlankRunU={sf.get('maxBlankRunU')}u ({round(float(sf.get('maxBlankRunU',0))/U,2)}m) 上限 3.05m")
        add("D3.5", "门洞避让 ≥128u（实际 148u）",
            float(sf.get("doorGapU", 0)) >= 128.0,
            f"doorGapU={sf.get('doorGapU')}u")
        add("D3.6", "橱窗/店招/霓虹随分铺落地",
            int(sf.get("glass", 0)) >= shops and int(sf.get("signs", 0)) >= shops and int(sf.get("neon", 0)) > 0,
            f"glass={sf.get('glass')} signs={sf.get('signs')} neon={sf.get('neon')} lights={sf.get('lights')} shops={shops}")

    # ---------- D4 配楼大堂净高 ----------
    lobby_bad = []
    for t in towers:
        lb = t.get("lobby") or {}
        if not (close(lb.get("clearHeight", 0), 224, 0.5)
                and close(lb.get("doorHeight", 0), 144, 0.5)
                and float(lb.get("doorWidth", 0)) >= 144
                and close(float(lb.get("ceilZ", 0)) - float(lb.get("floorZ", 0)), 224, 0.5)):
            lobby_bad.append(t.get("name", "?"))
    add("D4.1", "大堂净高 224u（5.69m）", len(towers) > 0 and not lobby_bad,
        f"异常={len(lobby_bad)}；示例={[(t.get('name'), (t.get('lobby') or {}).get('clearHeight')) for t in towers[:3]]}")
    add("D4.2", "入口门洞 168×144u（≥144u 净高下限）",
        len(towers) > 0 and not lobby_bad,
        f"示例={(towers[0].get('lobby') or {}).get('doorWidth') if towers else None}×"
        f"{(towers[0].get('lobby') or {}).get('doorHeight') if towers else None}u")

    # ---------- D5 runs（元数据/侧车/VMF 证据链） ----------
    add("D5.1", "生成 runs 元数据完整（name/seed）",
        bool(stats.get("name")) and isinstance(stats.get("seed"), (int, float)),
        f"name={stats.get('name')} seed={stats.get('seed')}")
    add("D5.2", "VMF 存在且非空", vp.exists() and len(vmf_text) > 10000,
        f"{vp.name} bytes={len(vmf_text)}")
    add("D5.3", "侧车含新字段（streetSpec/storefront/cityCenterCluster）",
        bool(stats.get("streetSpec")) and bool(stats.get("storefront")) and bool(towers),
        f"streetSpec={bool(stats.get('streetSpec'))} storefront={bool(stats.get('storefront'))} towers={len(towers)}")
    pod_mats = sorted({str((t.get("podium") or {}).get("material", "")) for t in pod_towers if (t.get("podium") or {}).get("material")})
    # 裙房材质取自 stats 记录，逐一在 VMF 中核对存在；街道沥青/店铺玻璃同样核对
    has_pod = bool(pod_mats) and all(m in vmf_text for m in pod_mats)
    has_asph = "coord2map/ground_asphalt_a" in vmf_text
    has_shop = "coord2map/shop_glass" in vmf_text
    add("D5.4", "VMF 材质证据（裙房立面/街道沥青/店铺玻璃）",
        has_pod and has_asph and has_shop,
        f"podium={pod_mats} in_vmf={has_pod} ground_asphalt_a={has_asph} shop_glass={has_shop}")
    names = [t.get("name") for t in towers]
    add("D5.5", "配楼命名唯一且 6 栋候选可追溯",
        len(names) == len(set(names)) and len(names) >= min_towers,
        f"names={names}")

    passed = sum(1 for c in checks if c["ok"])
    failed = len(checks) - passed
    out = {
        "schema": "r603_city_drawings_probe/1",
        "stats": str(sp),
        "vmf": str(vp),
        "allow_pilot": bool(args.allow_pilot),
        "total": len(checks),
        "pass": passed,
        "fail": failed,
        "summary": {
            "lane": st.get("laneWidthM") if st else None,
            "sidewalk": st.get("sidewalkWidthM") if st else None,
            "curb": st.get("curbWidthM") if st else None,
            "setback_commercial": st.get("setbackCommercialM") if st else None,
            "setback_arterial": st.get("setbackArterialM") if st else None,
            "towers": len(towers),
            "towers_with_podium": len(pod_towers),
            "podium_floors": [t["podium"]["floors"] for t in pod_towers],
            "podium_heights_u": [round(t["podium"]["heightU"]) for t in pod_towers],
            "podium_story_m": [round(t["podium"]["storyHeightU"]/U, 2) for t in pod_towers],
            "lobby_clear": (towers[0].get("lobby") or {}).get("clearHeight") if towers else None,
            "shops": sf.get("shops"), "shop_edges": sf.get("shopEdges"),
            "bay_m": [round(min(sf.get("bayWidthsU")) / U, 2), round(max(sf.get("bayWidthsU")) / U, 2)] if sf.get("bayWidthsU") else [],
            "glass": sf.get("glass"), "signs": sf.get("signs"), "neon": sf.get("neon"),
        },
        "checks": checks,
    }
    op = Path(args.out_json); op.parent.mkdir(parents=True, exist_ok=True)
    op.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.out_md:
        mp = Path(args.out_md); mp.parent.mkdir(parents=True, exist_ok=True)
        lines = [
            "# R603-d 城市图纸规则探针结果",
            "",
            f"- 地图：`{stats.get('name')}` / seed `{stats.get('seed')}`",
            f"- stats：`{sp}`",
            f"- vmf：`{vp}`",
            f"- 汇总：**PASS {passed}/{len(checks)}，FAIL {failed}**",
            "",
            "| 编号 | 判据 | 状态 | 证据 |",
            "|---|---|---|---|",
        ]
        for c in checks:
            lines.append(f"| {c['id']} | {c['name']} | {'PASS' if c['ok'] else 'FAIL'} | {c['detail'].replace('|','/')} |")
        mp.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"pass": passed, "fail": failed, "total": len(checks)}, ensure_ascii=False))
    return 0 if failed == 0 else 2

if __name__ == "__main__":
    sys.exit(main())