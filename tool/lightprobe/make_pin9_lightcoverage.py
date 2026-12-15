# -*- coding: utf-8 -*-
"""R554 v2：生成器级"灯覆盖"工序 + 覆盖自检（逐板对齐，非全局网格）。

上一版（v1）的错：
- 用"全局 400u 网格 + 必须落进板内"采样 → 只有 100 个样本（窄条板几乎全被漏掉），
  覆盖率被系统性低估；
- 30→20 的筛选写成"没有 _distance 才改"，但 pin7 已经给那 6 盏补了 _distance 600，
  于是一个都没改到。
本版：
- 采样/布灯都改成"逐板局部网格"（沿板长轴布灯 = 近似道路中心线），样本量按面积走；
- 那 6 盏按**颜色 255 240 210**（全图唯一色）识别：亮度 30→20，并**删掉 `_distance`**（恢复无限远）。

用法: python tool/lightprobe/make_pin9_lightcoverage.py
"""
import hashlib
import json
import math
import os
import re
import time

SRC_DIR = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin8"
DST_DIR = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin9"
SRC = os.path.join(SRC_DIR, "golden_medium_wall_pin8.vmf")
DST = os.path.join(DST_DIR, "golden_medium_wall_pin9.vmf")
COV_JSON = os.path.join(DST_DIR, "light_coverage.json")

ROAD_MATS = {
    "concrete/blacktop_ext_01", "concrete/blacktop_ext_02", "concrete/blacktop_ext_04",
    "concrete/blend_blacktop_02", "concrete/roadcrosswalk_overlay",
    "concrete/street_overlay_parkingstripe", "concrete/blend_concrete_01",
    "concrete/crosswalk", "coord2map/asphalt",
}
WALK_MATS = ROAD_MATS | {
    "concrete/blend_sidewalk_01", "nature/dirt_ext_01", "nature/ground_grass02",
    "coord2map/sidewalk_tile", "coord2map/brick",
}

SOLID_RE = re.compile(rb'(?m)^[ \t]*solid[ \t]*\r?\n[ \t]*\{')
SIDE_RE = re.compile(rb'(?m)^[ \t]*side[ \t]*\r?\n[ \t]*\{')
MAT_RE = re.compile(rb'"material"\s+"([^"]*)"')
PLANE_RE = re.compile(rb'"plane"\s+"\(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\)"')


def match_brace(b, s):
    lvl, i = 0, s
    while i < len(b):
        c = b[i:i + 1]
        if c == b"{":
            lvl += 1
        elif c == b"}":
            lvl -= 1
            if lvl == 0:
                return i
        i += 1
    raise RuntimeError("unbalanced")


def parse_solids(buf):
    out = []
    for m in SOLID_RE.finditer(buf):
        lb = buf.index(b"{", m.start())
        rb = match_brace(buf, lb)
        body = buf[lb:rb + 1]
        xs, ys, zs, upmats = [], [], [], []
        pos = 0
        ok = True
        while True:
            sm = SIDE_RE.search(body, pos)
            if not sm:
                break
            slb = body.index(b"{", sm.start())
            srb = match_brace(body, slb)
            sbody = body[slb:srb + 1]
            pos = srb + 1
            mm = MAT_RE.search(sbody)
            pm = PLANE_RE.search(sbody)
            if not mm or not pm:
                ok = False
                break
            v = [float(x) for x in pm.groups()]
            for k in range(3):
                xs.append(v[k * 3]); ys.append(v[k * 3 + 1]); zs.append(v[k * 3 + 2])
            p1, p2, p3 = v[0:3], v[3:6], v[6:9]
            u = [p2[i] - p1[i] for i in range(3)]
            w = [p3[i] - p1[i] for i in range(3)]
            nz = u[0] * w[1] - u[1] * w[0]
            nx = u[1] * w[2] - u[2] * w[1]
            ny = u[2] * w[0] - u[0] * w[2]
            ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1
            if abs(nz / ln) > 0.9:
                upmats.append(mm.group(1).decode())
        if not ok or not xs:
            continue
        out.append({"bbox": (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs)),
                    "upmats": upmats})
    return out


def parse_lights(buf):
    out = []
    for m in re.finditer(rb'(?m)^entity\s*\r?\n[ \t]*\{', buf):
        lb = buf.index(b"{", m.start())
        rb = match_brace(buf, lb)
        cm = re.search(rb'"classname"\s+"([^"]*)"', buf[lb:rb])
        if not cm or cm.group(1) not in (b"light", b"light_spot"):
            continue
        om = re.search(rb'"origin"\s+"([-\d.]+) ([-\d.]+) ([-\d.]+)"', buf[lb:rb])
        if om:
            out.append((float(om.group(1)), float(om.group(2)), float(om.group(3))))
    return out


def slabs(solids, mat_set, max_thick=64.0, zmax_limit=500.0, min_area=40000.0):
    out = []
    for s in solids:
        x0, y0, z0, x1, y1, z1 = s["bbox"]
        if (z1 - z0) > max_thick or z1 > zmax_limit:
            continue
        if not any(mm in mat_set for mm in s["upmats"]):
            continue
        if (x1 - x0) * (y1 - y0) < min_area:
            continue
        out.append((x0, y0, x1, y1, z1))
    return out


def road_points(boxes, step):
    """沿每块板的长轴按 step 布点，横向取板中线（≈道路中心线）"""
    pts = []
    for (x0, y0, x1, y1, zt) in boxes:
        w, h = x1 - x0, y1 - y0
        if w >= h:
            xc, yc = None, (y0 + y1) / 2.0
            n = max(1, int(round(w / step)))
            for i in range(n):
                x = x0 + (i + 0.5) * (w / n)
                pts.append((x, yc, zt))
        else:
            xc, yc = (x0 + x1) / 2.0, None
            n = max(1, int(round(h / step)))
            for i in range(n):
                y = y0 + (i + 0.5) * (h / n)
                pts.append((xc, y, zt))
    return pts


def grid_samples(boxes, step, inset=20.0):
    """逐板局部网格采样（板内缩 inset），z 取板顶"""
    pts = []
    for (x0, y0, x1, y1, zt) in boxes:
        ax0, ay0, ax1, ay1 = x0 + inset, y0 + inset, x1 - inset, y1 - inset
        if ax1 <= ax0 or ay1 <= ay0:
            pts.append(((x0 + x1) / 2, (y0 + y1) / 2, zt))
            continue
        nx = max(1, int(round((ax1 - ax0) / step)))
        ny = max(1, int(round((ay1 - ay0) / step)))
        for i in range(nx):
            x = ax0 + (i + 0.5) * (ax1 - ax0) / nx
            for j in range(ny):
                y = ay0 + (j + 0.5) * (ay1 - ay0) / ny
                pts.append((x, y, zt))
    # 去重（1u 级）
    seen = set()
    out = []
    for (x, y, z) in pts:
        k = (round(x), round(y), round(z))
        if k in seen:
            continue
        seen.add(k)
        out.append((x, y, z))
    return out


def nearest(pt, lights):
    px, py, pz = pt
    return min(math.dist((px, py, pz), l) for l in lights)


def coverage(samples, lights, thr=600.0):
    d = [nearest(s, lights) for s in samples]
    ds = sorted(d)
    n = len(ds)

    def pct(p):
        return ds[min(n - 1, int(round(p * (n - 1))))] if n else 0.0

    unc = [samples[i] for i, v in enumerate(d) if v >= thr]
    return {"samples": n, "dist_p50": round(pct(.5), 1), "dist_p95": round(pct(.95), 1),
            "dist_max": round(max(ds), 1) if ds else 0.0,
            "uncovered_600u": len(unc), "uncovered": unc}


def main():
    buf = open(SRC, "rb").read()
    print("源文件: %s (%d B)" % (SRC, len(buf)))
    solids = parse_solids(buf)
    lights0 = parse_lights(buf)
    print("solid %d；现有灯 %d" % (len(solids), len(lights0)))

    road_boxes = slabs(solids, ROAD_MATS)
    walk_boxes = slabs(solids, WALK_MATS)
    print("道路板 %d（面积 %.0f u²）；可走板 %d（面积 %.0f u²）"
          % (len(road_boxes), sum((b[2] - b[0]) * (b[3] - b[1]) for b in road_boxes),
             len(walk_boxes), sum((b[2] - b[0]) * (b[3] - b[1]) for b in walk_boxes)))

    # ---- 1) 沿路布灯 ----
    def place(step):
        cand = road_points(road_boxes, step)
        new, drop = [], 0
        pool = list(lights0)
        for (x, y, z) in cand:
            p = (x, y, z + 150.0)
            if any(math.dist(p, q) < 350.0 for q in pool):
                drop += 1
                continue
            new.append(p)
            pool.append(p)
        return new, drop, len(cand)

    step_used = 500.0
    new_lights, drop, n_cand = place(500.0)
    print("\n[布灯 500u] 候选 %d，去重丢弃 %d，新增 %d" % (n_cand, drop, len(new_lights)))
    if len(new_lights) > 60:
        step_used = 600.0
        new_lights, drop, n_cand = place(600.0)
        print("[布灯 600u] 触顶 60 → 重排：候选 %d，丢弃 %d，新增 %d" % (n_cand, drop, len(new_lights)))

    samples = grid_samples(walk_boxes, 400.0)
    print("\n[自检] 采样点 %d" % len(samples))
    cov = coverage(samples, lights0 + new_lights)
    print("  p50=%.1f p95=%.1f max=%.1f uncovered=%d"
          % (cov["dist_p50"], cov["dist_p95"], cov["dist_max"], cov["uncovered_600u"]))

    # ---- 加密：对未覆盖点补灯（每次补完后重算，最多 6 轮）----
    rounds = 0
    densify = []
    while cov["uncovered"] and rounds < 6:
        rounds += 1
        added = 0
        pool = lights0 + new_lights + densify
        for (x, y, z) in cov["uncovered"]:
            p = (x, y, z + 150.0)
            if any(math.dist(p, q) < 350.0 for q in pool):
                continue
            densify.append(p)
            pool.append(p)
            added += 1
        cov = coverage(samples, lights0 + new_lights + densify)
        print("[加密 %d] 补 %d 盏 → uncovered=%d max=%.1f"
              % (rounds, added, cov["uncovered_600u"], cov["dist_max"]))
        if added == 0:
            break

    all_new = new_lights + densify
    all_lights = lights0 + all_new
    cov["new_lights"] = len(new_lights)
    cov["densify_lights"] = len(densify)
    cov["lights_total"] = len(all_lights)
    cov["grid_road"] = step_used
    cov["grid_sample"] = 400.0
    cov["uncovered_list"] = [[round(x, 1), round(y, 1), round(z, 1)] for (x, y, z) in cov["uncovered"][:200]]
    cov.pop("uncovered", None)
    os.makedirs(DST_DIR, exist_ok=True)
    with open(COV_JSON, "w", encoding="utf-8") as f:
        json.dump(cov, f, ensure_ascii=False, indent=2)
    print("  已写 %s" % COV_JSON)

    # ---- 2) 那 6 盏兜底灯：30 → 20，恢复无限远（删 _distance）----
    out = buf
    n_touch = 0
    for m in list(re.finditer(rb'(?m)^entity\s*\r?\n[ \t]*\{', buf))[::-1]:
        lb = buf.index(b"{", m.start())
        rb = match_brace(buf, lb)
        body = buf[lb:rb]
        if b'"classname" "light"' not in body:
            continue
        if b'"255 240 210' not in body:      # 全图唯一色 = 那 6 盏
            continue
        nb = body.replace(b'"_light" "255 240 210 30"', b'"_light" "255 240 210 20"', 1)
        nb = re.sub(rb'\r?\n[ \t]*"_distance"[ \t]*"[^"]*"', b"", nb, count=1)
        out = out[:lb] + nb + out[rb:]
        n_touch += 1
    print("\n[兜底灯] 处理 %d 盏（应 6）：亮度 30→20、删 _distance" % n_touch)

    # ---- 3) 追加新灯 ----
    used_ids = [int(x) for x in re.findall(rb'"id"\s+"(\d+)"', out)]
    nid = max(used_ids) + 1
    blocks = []
    for k, (x, y, z) in enumerate(all_new):
        blocks.append(
            b'entity\n{\n'
            b'\t"id" "' + str(nid + k).encode() + b'"\n'
            b'\t"classname" "light"\n'
            b'\t"origin" "' + ("%.2f %.2f %.2f" % (x, y, z)).encode() + b'"\n'
            b'\t"_light" "255 245 225 90"\n'
            b'\t"_lightHDR" "-1 -1 -1 1"\n'
            b'\t"_distance" "380"\n'
            b'}\n')
    if not out.endswith(b"\n"):
        out += b"\n"
    out += b"\n".join(blocks)

    open(DST, "wb").write(out)
    st = os.stat(DST)
    print("\n落盘: %s" % DST)
    print("大小: %d B（源 %d B，差 %+d B）" % (st.st_size, len(buf), st.st_size - len(buf)))
    print("mtime: %s" % time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(st.st_mtime)))
    print("sha256: %s" % hashlib.sha256(out).hexdigest())

    chk = open(DST, "rb").read()
    print("\n[回读]")
    print("  新增灯 %d（路网 %d + 加密 %d）" % (len(all_new), len(new_lights), len(densify)))
    print("  255 245 225 90 共 %d 次（9 个 D3 旧灯 + %d 新）" % (chk.count(b'"255 245 225 90"'), len(all_new)))
    print("  255 240 210 20: %d（应 6）；255 240 210 30: %d（应 0）"
          % (chk.count(b'"255 240 210 20"'), chk.count(b'"255 240 210 30"')))
    print("  花括号平衡 %d；side %d；solid %d"
          % (chk.count(b"{") - chk.count(b"}"),
             len(re.findall(rb'(?m)^[ \t]*side[ \t]*\r?$', chk)),
             len(re.findall(rb'(?m)^[ \t]*solid[ \t]*\r?\n[ \t]*\{', chk))))
    print("  单行双键检查：引号>4 的行 %d（应 0）"
          % len([1 for line in chk.split(b"\n") if line.count(b'"') > 4]))


if __name__ == "__main__":
    main()