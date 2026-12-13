# -*- coding: utf-8 -*-
"""
r517_rebuild39.py —— 裁定39 合并批：任务A(修顶点序) + 任务B(三族代理绑入九变体) 一次过编译。

硬约束：
- 顶点序修正已在 r517_smd_writer.py 完成（pos→normal→UV，单骨不写尾权重）；
- 九变体用同一脚本一次重导出 + 一次重编译，不分两遍；
- 草/灌/树三族代理 $collisionmodel($concave) 同批绑入各变体 QC；
- 代理三角预算：草≤40 / 灌≤80 / 树≤150，重编译后逐族复核不许涨；
- 不开游戏、不抢实例；vcollide 与实机目视仍合并到一次进图。

校验：ValveSMD 与 srctools 只当解析校验器，不写盘；九份(树含 LOD1)全绿才算修好。
"""
from __future__ import annotations

import difflib
import json
import math
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r517_smd_writer as W  # noqa: E402
import r517_veg_writer as VG  # noqa: E402 （复用确定性几何生成器与 VARIANTS）

# 工作区 / 交付 / 游戏目录
WS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
DELIV_MDL = WS / "assets" / "models" / "vegetation"
GAME_MDL = W.L4D_GAME / "models" / "props_r517_veg"
# 旧序 SMD 快照（改序前后对照）
OLD_SMD = Path(r"D:\r517_staging\rebuild39_snapshot\old_smd")
# 每族代理参数（与任务4 验证过的一致：32 三角）
FAMILY_PROXY = {
    "grass": {"radius": 15.0, "height": 46.0, "cap": 40, "material": "r517_grass"},
    "shrub": {"radius": 26.0, "height": 40.0, "cap": 80, "material": "r517_shrub"},
    "tree": {"radius": 7.0, "height": 72.0, "cap": 150, "material": "r517_tree"},
}
SIDES = 8


# ---------------------------------------------------------------------------
# 八棱柱碰撞代理 SMD（pos-normal-UV 列序，UV 占位；单凸包，32 三角）
# ---------------------------------------------------------------------------
def octagon_prism_smd(radius: float, height: float, material: str) -> tuple[str, int]:
    """生成八棱柱代理 SMD 文本，返回 (文本, 三角数)。底 z=0、顶 z=height、中心原点。"""
    bottom, top = [], []
    for k in range(SIDES):
        a = 2.0 * math.pi * k / SIDES
        x, y = radius * math.cos(a), radius * math.sin(a)
        bottom.append((x, y, 0.0))
        top.append((x, y, height))

    lines = ["version 1", "nodes", '0 "root" -1', "end",
             "skeleton", "time 0", "0 0 0 0 0 0 0", "end", "triangles"]
    tri = 0

    def vline(x, y, z, nx, ny, nz):
        # 官方列序：bone x y z nx ny nz u v（UV 占位 0,0）
        lines.append(f"0 {x:.4f} {y:.4f} {z:.4f} {nx:.4f} {ny:.4f} {nz:.4f} 0.0000 0.0000")

    # 侧壁（8 quad = 16 三角，法线径向）
    for k in range(SIDES):
        k2 = (k + 1) % SIDES
        b0, b1, t0, t1 = bottom[k], bottom[k2], top[k], top[k2]
        ang = 2.0 * math.pi * (k + 0.5) / SIDES
        nx, ny = math.cos(ang), math.sin(ang)
        lines.append(material)
        vline(*b0, nx, ny, 0.0); vline(*b1, nx, ny, 0.0); vline(*t1, nx, ny, 0.0)
        lines.append(material)
        vline(*b0, nx, ny, 0.0); vline(*t1, nx, ny, 0.0); vline(*t0, nx, ny, 0.0)
        tri += 2

    # 顶盖（8 三角，法线 +z）
    for k in range(SIDES):
        k2 = (k + 1) % SIDES
        lines.append(material)
        vline(0.0, 0.0, height, 0.0, 0.0, 1.0)
        vline(*top[k], 0.0, 0.0, 1.0)
        vline(*top[k2], 0.0, 0.0, 1.0)
        tri += 1

    # 底盖（8 三角，法线 -z）
    for k in range(SIDES):
        k2 = (k + 1) % SIDES
        lines.append(material)
        vline(0.0, 0.0, 0.0, 0.0, 0.0, -1.0)
        vline(*bottom[k2], 0.0, 0.0, -1.0)
        vline(*bottom[k], 0.0, 0.0, -1.0)
        tri += 1

    lines.append("end")
    return "\n".join(lines) + "\n", tri


# ---------------------------------------------------------------------------
# 校验器（只读解析，不写盘）
# ---------------------------------------------------------------------------
def validate_smd(path: Path) -> dict:
    """ValveSMD + srctools 双解析；返回各自 OK/FAIL 与报错摘要。"""
    res = {}
    try:
        from valvesmd import Smd
        Smd(str(path))
        res["valvesmd"] = "OK"
    except Exception as exc:  # noqa: BLE001
        res["valvesmd"] = f"FAIL {type(exc).__name__}: {exc}"
    try:
        from srctools.smd import Mesh
        Mesh.parse_smd(path.read_bytes().splitlines())
        res["srctools"] = "OK"
    except Exception as exc:  # noqa: BLE001
        res["srctools"] = f"FAIL {type(exc).__name__}: {exc}"
    return res


def diff_vs_old(old_name: str, new_path: Path) -> dict:
    """新 SMD 与快照旧 SMD 的行级对照：仅顶点行应变化，头/nodes/skeleton 不变。"""
    old = OLD_SMD / old_name
    if not old.exists():
        return {"note": "无旧快照"}
    old_lines = old.read_text(encoding="utf-8", errors="ignore").splitlines()
    new_lines = new_path.read_text(encoding="utf-8", errors="ignore").splitlines()
    ud = list(difflib.unified_diff(old_lines, new_lines, lineterm="", n=0))
    changed = [ln for ln in ud if ln.startswith(("-", "+")) and not ln.startswith(("---", "+++", "@@"))]
    return {
        "old_bytes": old.stat().st_size,
        "new_bytes": new_path.stat().st_size,
        "changed_lines": len(changed),
        "head_unchanged": old_lines[:8] == new_lines[:8],
    }


def build_variant(name: str, family: str, seed: int, scheme, material: str) -> dict:
    stage = VG.STAGING / name
    stage.mkdir(parents=True, exist_ok=True)

    # 1) 用确定性生成器取几何（与旧批同 seed，数值不变，仅字段序变）
    if family == "grass":
        tris = VG.gen_grass(seed)
        lod1 = None
    elif family == "shrub":
        tris = VG.gen_shrub(seed)
        lod1 = None
    else:
        tris, lod1, _tips = VG.gen_tree(seed, scheme)

    # 2) 写身体 SMD（修正后顺序），树另写 LOD1
    smd_text = W.build_smd([(material, tris)])
    smd_path = stage / f"{name}.smd"
    smd_path.write_text(smd_text, encoding="utf-8", newline="\n")
    lod1_path = None
    if lod1 is not None:
        lod1_path = stage / f"{name}_lod1.smd"
        lod1_path.write_text(W.build_smd([(material, lod1)]), encoding="utf-8", newline="\n")

    # 3) 族代理 phys SMD 拷入本变体目录
    cfg = FAMILY_PROXY[family]
    phys_text, proxy_tri = octagon_prism_smd(cfg["radius"], cfg["height"], cfg["material"])
    phys_path = stage / f"{name}_phys.smd"
    phys_path.write_text(phys_text, encoding="utf-8", newline="\n")

    # 4) QC：保留既有 bodygroup/$lod 结构，追加 $collisionmodel($concave)
    qc = [
        f'$modelname "props_r517_veg/{name}.mdl"',
        "$staticprop",
        '$surfaceprop "wood"',
        '$cdmaterials "models/props_r517_veg/"',
        '$bodygroup "studio"',
        "{",
        f'  studio "{name}.smd"',
    ]
    if lod1_path is not None:
        qc.append(f'  studio "{name}_lod1.smd"')
        qc += ["}", "$lod 40", "{", f'  replacemodel "{name}" "{name}_lod1"', "}"]
    else:
        qc.append("}")
    qc += [
        f'$sequence "idle" {{ "{name}.smd" fps 1 }}',
        f'$collisionmodel "{name}_phys.smd" {{',
        "    $mass 5.0",
        "    $concave",
        "}",
        "",
    ]
    qc_path = stage / f"{name}.qc"
    qc_path.write_text("\n".join(qc), encoding="utf-8", newline="\n")

    # 5) 编译（一次过）
    log_path = stage / f"{name}_build.log"
    rc, errs, log_text = W.compile_model(qc_path, log_path)
    warns = [ln for ln in log_text.splitlines() if ln.strip().lower().startswith("warning")]

    # 6) 游戏目录产物四件套
    products = {}
    for ext in (".mdl", ".vvd", ".dx90.vtx", ".phy"):
        p = GAME_MDL / f"{name}{ext}"
        products[ext] = p.stat().st_size if p.exists() else 0

    # 7) 双校验（身体 SMD，树含 LOD1）
    val = {"body": validate_smd(smd_path)}
    if lod1_path is not None:
        val["lod1"] = validate_smd(lod1_path)

    # 8) 拷入交付区
    copied = {}
    for ext, size in products.items():
        src = GAME_MDL / f"{name}{ext}"
        if src.exists():
            dst = DELIV_MDL / src.name
            shutil.copy2(src, dst)
            copied[ext] = dst.stat().st_size

    return {
        "name": name,
        "family": family,
        "seed": seed,
        "scheme": scheme,
        "rc": rc,
        "errors": errs,
        "warnings": len(warns),
        "products": products,
        "copied": copied,
        "validate": val,
        "proxy_triangles": proxy_tri,
        "proxy_cap": cfg["cap"],
        "proxy_cap_ok": proxy_tri <= cfg["cap"],
        "diff": diff_vs_old(f"{name}.smd", smd_path),
        "log": str(log_path),
    }


def main() -> int:
    DELIV_MDL.mkdir(parents=True, exist_ok=True)
    rows = [build_variant(*v[:5]) for v in VG.VARIANTS]
    print(json.dumps(rows, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
