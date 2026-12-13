"""R517 逐图美术/设计体检：从 VMF 直接量可量化指标，供 P2 打分表使用。

为什么不做游戏内探针：这一批要先给"简陋"定个体检基线，凡是能静态算出来的
（材质家族、独特模型、层高平台、面密度、面积、光照实体）先算出来，省得每张图
都开游戏。**视线长度、可走连通这类必须靠 NAV/游戏内探针的指标，本脚本不算**，
在报告里会单独标成"待 P3 探针"，不许拿几何近似充数。

指标口径：
  · 材质家族 = material 路径的第一段（concrete/plaster/metal/...）；tools/* 单列
  · 独特模型 = 实体 model 键或 prop_static 的 model，去重后的数量
  · 层高平台 = 水平面（法线 +Z，用三点平面法线判 |nz|>0.9）里，按面积加权后
    按 z 聚类（间距 >64u 视为不同层），给出层数与前 5 大层的面积占比
  · 面密度 = 总面数 / (包围盒体积/1e6)，单位 面/百万立方单位
  · 光照实体 = light / light_environment / env_sun / env_fog_controller / env_projectedtexture 计数

用法：
  py -3 tool\r517_map_audit.py --vmf-root "D:\\L4D2_Work\\_r511\\build_final" --json D:\\L4D2_Work\\_r517\\map_audit.json
"""
import argparse
import json
import math
import sys
from pathlib import Path

import srctools.vmf as VMF


def plane_normal(pl):
    """三点平面 → 单位法线（VMF 里 plane 存的是 (p1)(p2)(p3)，顺序决定朝向）。"""
    p1, p2, p3 = pl
    ux, uy, uz = p2[0] - p1[0], p2[1] - p1[1], p2[2] - p1[2]
    vx, vy, vz = p3[0] - p1[0], p3[1] - p1[1], p3[2] - p1[2]
    nx = uy * vz - uz * vy
    ny = uz * vx - ux * vz
    nz = ux * vy - uy * vx
    L = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
    return nx / L, ny / L, nz / L


def tri_area(a, b, c):
    ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
    cx = uy * vz - uz * vy
    cy = uz * vx - ux * vz
    cz = ux * vy - uy * vx
    return 0.5 * math.sqrt(cx * cx + cy * cy + cz * cz)


def family(mat):
    m = mat.strip().replace("\\", "/").lower()
    if m.startswith("materials/"):
        m = m[9:]
    parts = m.split("/")
    if parts[0] in ("tools", "dev"):
        return parts[0]
    return parts[0] if len(parts) > 1 else "other"


LIGHT_CLASSES = ("light", "light_environment", "env_sun", "env_fog_controller", "env_projectedtexture")


def audit(vmf_path: Path):
    # 注意：srctools 2.7 的解析入口是类方法 VMF.parse(path)，没有 parse_file
    doc = VMF.VMF.parse(str(vmf_path))
    mats = set()
    fams = set()
    faces = 0
    area = 0.0
    floor_z = []            # [(z, area)] 水平朝上面
    xs, ys, zs = [], [], []
    models = set()
    light_counts = {c: 0 for c in LIGHT_CLASSES}

    helper_brushes = 0
    for solid in doc.brushes:
        # coord2map 是生成器塞进去的"坐标对照盒"，整块跳过，否则包围盒会被拉到
        # 9429×9429 这种假尺寸，面密度直接失真（踩过）。
        solid_fams = {family(side.mat) for side in solid.sides}
        if solid_fams == {"coord2map"}:
            helper_brushes += 1
            continue
        for side in solid.sides:
            # srctools 的 Side 暴露的是 mat / planes / normal，不是 material / plane
            m = side.mat
            mats.add(m.lower())
            fams.add(family(m))
            faces += 1
            pl = side.planes
            try:
                a = tri_area(pl[0], pl[1], pl[2])
            except Exception:
                a = 0.0
            area += a
            nrm = side.normal()      # normal 是方法，不是属性（踩过）
            nz = nrm.z
            if nz > 0.9:      # 朝上的水平面 = 可站立层
                floor_z.append((pl[0][2], a))
            nx, ny = nrm.x, nrm.y
            for bp in pl:
                xs.append(bp[0]); ys.append(bp[1]); zs.append(bp[2])

    # 实体集合在 .entities，不是 .ents
    for ent in doc.entities:
        cls = ent.get("classname", "")
        if cls in light_counts:
            light_counts[cls] += 1
        mdl = ent.get("model", "").strip()
        if mdl:
            models.add(mdl.lower())

    # 层高聚类：按面积加权、间距 >64u 算不同层
    z_sorted = sorted(floor_z, key=lambda t: t[0])
    layers = []
    for z, a in z_sorted:
        if layers and abs(z - layers[-1]["z"]) <= 64:
            layers[-1]["area"] += a
            layers[-1]["z"] = (layers[-1]["z"] * (layers[-1]["n"]) + z) / (layers[-1]["n"] + 1)
            layers[-1]["n"] += 1
        else:
            layers.append({"z": z, "area": a, "n": 1})
    total_floor = sum(l["area"] for l in layers) or 1.0
    top_layers = sorted(layers, key=lambda l: -l["area"])[:5]

    # 顶盖剔除：任何"贴着几何体最高点（<500u）且面积占比 >10%"的水平面，基本是
    # 天花板或天空盒底板，不是可站立层。会误杀真正的屋顶平台，所以原始层数一并输出。
    ceil_z = []
    if layers and xs:
        zmax = max(zs)
        for l in list(layers):
            if zmax - l["z"] < 500 and l["area"] / total_floor > 0.10:
                ceil_z.append(round(l["z"], 1))
                layers.remove(l)
        total_floor = sum(l["area"] for l in layers) or 1.0
        top_layers = sorted(layers, key=lambda l: -l["area"])[:5]
    ceil_flagged = bool(ceil_z)

    ext = None
    if xs:
        ext = {
            "mins": [min(xs), min(ys), min(zs)],
            "maxs": [max(xs), max(ys), max(zs)],
        }
        vol = (ext["maxs"][0] - ext["mins"][0]) * (ext["maxs"][1] - ext["mins"][1]) * (ext["maxs"][2] - ext["mins"][2])
    else:
        vol = 1.0
    footprint_ku2 = 0.0
    if xs:
        vol = (ext["maxs"][0] - ext["mins"][0]) * (ext["maxs"][1] - ext["mins"][1]) * (ext["maxs"][2] - ext["mins"][2])
        footprint_ku2 = ((ext["maxs"][0] - ext["mins"][0]) * (ext["maxs"][1] - ext["mins"][1])) / 1000.0

    return {
        "vmf": vmf_path.name,
        "brushes": len(doc.brushes) - helper_brushes,
        "helper_brushes": helper_brushes,
        "faces": faces,
        "area_total_u2": round(area, 1),
        "materials": len(mats),
        "families": sorted(fams),
        "family_count": len(fams),
        "unique_models": len(models),
        "model_sample": sorted(models)[:8],
        "layers": len(layers),
        "layers_raw": len(layers) + len(ceil_z),
        "ceiling_flagged": ceil_flagged,
        "ceiling_z": ceil_z,
        "layer_top5": [{"z": round(l["z"], 1), "share": round(l["area"] / total_floor, 3)} for l in top_layers],
        "face_density_per_Mu3": round(faces / (vol / 1e6), 2) if vol > 0 else None,
        # 跨类型可比的口径：每 1000 平方单位可站立地面上的面数（细节密度）
        # 注意：这是"所有朝上水平面"的面积和，含笔刷内部面与顶面重叠，
        # 不能当"可站立面积"用。真正的可走面积只能靠 NAV 统计（待 P3 探针）。
        "upface_area_1ku2": round(total_floor / 1000.0, 1),
        # 跨类型可比的细节密度：每 1000 平方单位"平面投影"上的面数（投影 = X 跨度×Y 跨度）
        "faces_per_1ku2_footprint": round(faces / (footprint_ku2), 2) if footprint_ku2 else None,
        "extents": ext,
        "lights": light_counts,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vmf-root", default=r"D:\L4D2_Work\_r511\build_final")
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    root = Path(a.vmf_root)
    files = sorted(root.rglob("*.vmf"))
    if not files:
        print(f"没有 VMF：{root}")
        return 1
    out = {}
    print(f"{'图':28s} {'笔刷':>6s} {'面':>7s} {'材质':>5s} {'家族':>5s} {'模型':>5s} {'层':>4s} {'面密度':>8s} {'光':>5s}")
    for p in files:
        try:
            r = audit(p)
        except Exception as e:
            print(f"{p.name:28s} 解析失败：{type(e).__name__} {e}")
            continue
        out[p.name] = r
        lt = sum(r["lights"].values())
        print(f"{p.name:28s} {r['brushes']:6d} {r['faces']:7d} {r['materials']:5d} "
              f"{r['family_count']:5d} {r['unique_models']:5d} {r['layers']:4d} "
              f"{str(r['face_density_per_Mu3']):>8s} {lt:5d}")
    print(f"\n共 {len(out)} 张")
    if a.json:
        Path(a.json).parent.mkdir(parents=True, exist_ok=True)
        Path(a.json).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
        print("JSON=" + a.json)
    return 0


if __name__ == "__main__":
    sys.exit(main())
