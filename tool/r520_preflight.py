#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
r520_preflight.py —— 进图前体检 + 双证核验（裁定 60 / 61）

两个模式：
  1) 静态体检（默认）：解析 VMF，检查天空结构、NODRAW 顶棚、门实体、skyname。
  2) 双证核验（--verify-run）：检查"日志里有标记" 且 "目录里有对应文件" 两件事是否同时成立。

为什么要有这两个模式：
  有两次坑同一个病根——"定案写在历史里，但没变成检查项"：
    · 门坏了没人发现（全图 prop_door_rotating = 0，两个门洞只是墙上的洞）；
    · 天空结构整个缺失（sky_camera=0、tools/toolsskybox=0、顶棚六面全 TOOLS/TOOLSNODRAW）。
  还有一次坑是"测试说完成了但根本没跑"——继电器输入名写成 OnTrigger（Source 里输入叫 Trigger），
  整条链从第一步就断，日志 0 命中、截图目录空。所以完成判定必须是双证。

静态检查项（顺序即优先级）：
  S1  sky_camera 计数 = 1（建议 scale 0.0625，位置在密封壳外侧）
  S2  tools/toolsskybox 密封壳存在且六向闭合
  S3  无"整块 TOOLS/TOOLSNODRAW 且面很大"的顶棚/边界（这类等于没有可见结构）
  S4  prop_door_rotating(_checkpoint) 计数 > 0（=0 即判"门不存在"）
  S5  worldspawn 的 skyname 非空
  S6  继电器输入名体检：目标输入里出现 "OnTrigger" 即 FAIL（应为 "Trigger"）

用法：
  py -3 r520_preflight.py --vmf <图.vmf> [--json out.json] [--compile]
  py -3 r520_preflight.py --verify-run --log <console.log> --dir <截图目录> --markers "H0_PING,H_DONE" [--json out.json]
退出码：0 = 全 PASS；1 = 有 FAIL（供脚本串联，不许肉眼放过）。

单位：1 u = 1 inch = 0.0254 m。
"""

import argparse
import json
import os
import re
import subprocess
import time
import sys
from pathlib import Path

# srctools 的向量类型：S7 判断"相机是否埋进实体"时要用
from srctools.math import Vec

NODRAW_MATS = {"TOOLS/TOOLSNODRAW", "TOOLS/NODRAW", "TOOLSNODRAW"}
SKYBOX_MATS = {"TOOLS/TOOLSSKYBOX", "TOOLSSKYBOX"}
AREA_THRESHOLD_U2 = 400 * 400   # 400×400 u ≈ 10.2×10.2 m，小于它的面不判"顶棚"
IMG_EXTS = {".png", ".jpg", ".jpeg", ".tga", ".bmp"}


# ---------------- VMF 读取 ----------------
def load_vmf(path):
    """srctools 2.7：先用 Keyvalues.parse 读文本树，再 VMF.parse 转成对象"""
    import srctools.keyvalues as kv
    import srctools.vmf as svmf

    text = Path(path).read_text(encoding="utf-8", errors="replace")
    tree = kv.Keyvalues.parse(text, flags={"allow_escapes": False})
    return svmf.VMF.parse(tree, preserve_ids=True)


def mat_name(side):
    """side.mat 在 2.7 里是材质名字符串（不是对象）"""
    return str(getattr(side, "mat", "")).upper().replace("\\", "/")


def side_points(side):
    """side.planes 是三个 Vec（平面上三点），用于估面积"""
    return getattr(side, "planes", None)


def side_normal(side):
    """side.normal() 是方法，返回单位法向"""
    try:
        return side.normal()
    except Exception:
        return None


def tri_area(p1, p2, p3):
    ux, uy, uz = p2.x - p1.x, p2.y - p1.y, p2.z - p1.z
    vx, vy, vz = p3.x - p1.x, p3.y - p1.y, p3.z - p1.z
    cx, cy, cz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
    return 0.5 * ((cx * cx + cy * cy + cz * cz) ** 0.5)


def face_area(side):
    pts = side_points(side)
    if not pts or len(pts) < 3:
        return 0.0
    return tri_area(pts[0], pts[1], pts[2])


# ---------------- 静态体检 ----------------
def check_vmf(vmf, vmf_path_for_text=""):
    checks = []

    # S1 sky_camera
    sky_cams = [e for e in vmf.entities if str(e["classname"]).strip().lower() == "sky_camera"]
    checks.append({
        "id": "S1", "名称": "sky_camera 计数 = 1",
        "通过": len(sky_cams) == 1, "实测": len(sky_cams),
        "命中": [{"id": e.id, "scale": e.get("scale", ""), "origin": e.get("origin", "")} for e in sky_cams],
        "说明": "scale 建议 0.0625，放在密封壳外侧 +2048 处",
    })

    # S2 toolsskybox 密封壳
    sky_faces = 0
    dirs = set()
    for solid in vmf.iter_wbrushes():
        for side in solid.sides:
            if mat_name(side) not in SKYBOX_MATS:
                continue
            sky_faces += 1
            n = side_normal(side)
            if n is None:
                continue
            if abs(n.x) >= 0.9:
                dirs.add("+X" if n.x > 0 else "-X")
            if abs(n.y) >= 0.9:
                dirs.add("+Y" if n.y > 0 else "-Y")
            if abs(n.z) >= 0.9:
                dirs.add("+Z" if n.z > 0 else "-Z")
    axes = {d[1] for d in dirs}   # 出现的轴（X/Y/Z）
    closed = (len(axes) == 3) and (len(dirs) >= 6)
    checks.append({
        "id": "S2", "名称": "tools/toolsskybox 密封壳存在且六向闭合",
        "通过": (sky_faces > 0) and closed,
        "实测": {"面数": sky_faces, "方向": sorted(dirs)},
        "命中": [] if (sky_faces > 0 and closed) else ["缺面或方向不全"],
        "说明": "历史定案：hollow −16、边长 2048",
    })

    # S3 整块 NODRAW 的大面
    nodraw_big = []
    for solid in vmf.iter_wbrushes():
        mats = [mat_name(s) for s in solid.sides]
        if not mats or all(m in NODRAW_MATS for m in mats) is False:
            continue
        if not all(m in NODRAW_MATS for m in mats):
            continue
        max_area = max((face_area(s) for s in solid.sides), default=0.0)
        if max_area >= AREA_THRESHOLD_U2:
            nodraw_big.append({
                "solid_id": solid.id, "面数": len(mats),
                "最大面_u2": round(max_area, 1),
                "最大面_m2": round(max_area * 0.00064516, 2),
            })
    checks.append({
        "id": "S3", "名称": "无『整块 TOOLSNODRAW 且面很大』的顶棚/边界",
        "通过": len(nodraw_big) == 0, "实测": len(nodraw_big),
        "命中": nodraw_big[:12],
        "说明": f"阈值：整块全 NODRAW 且最大面 ≥{AREA_THRESHOLD_U2} u²（≈{round(AREA_THRESHOLD_U2*0.00064516,1)} m²）",
    })

    # S4 门实体
    doors = [e for e in vmf.entities
             if str(e["classname"]).strip().lower() in ("prop_door_rotating", "prop_door_rotating_checkpoint")]
    checks.append({
        "id": "S4", "名称": "prop_door_rotating 计数 > 0",
        "通过": len(doors) > 0, "实测": len(doors),
        "命中": [{"id": e.id, "classname": str(e["classname"]), "origin": e.get("origin", ""),
                  "angles": e.get("angles", ""), "axis": e.get("axis", "")} for e in doors],
        "说明": "计数 0 即判『门不存在』；有门还须 origin 在门边、axis 落在铰链、pitch=0",
    })

    # S7 机位不在实体内部（相机埋进 brush 会拍出全黑或纯红 dev 材质，等于白拍）
    inside_bad = []
    pvcs = [e for e in vmf.entities if str(e["classname"]).strip().lower() == "point_viewcontrol"]
    solids_all = list(vmf.iter_wbrushes())
    for e in pvcs:
        org = str(e.get("origin", ""))
        try:
            px, py, pz = [float(x) for x in org.split()][:3]
        except Exception:
            inside_bad.append({"pvc": e.get("targetname", e.id), "origin": org,
                               "原因": "origin 解析失败"})
            continue
        for s in solids_all:
            try:
                # point_inside(bound=8)：点在刷内或距面不足 8 u 时判为贴边
                if s.point_inside(Vec(px, py, pz), bound=8.0):
                    inside_bad.append({"pvc": e.get("targetname", e.id), "origin": org,
                                       "solid_id": s.id, "原因": "相机在实体内部或贴面 <8u"})
                    break
            except Exception:
                continue
    checks.append({
        "id": "S7", "名称": "point_viewcontrol 机位均不在实体内部（≥8 u 净空）",
        "通过": len(inside_bad) == 0,
        "实测": {"机位数": len(pvcs), "越界": len(inside_bad)},
        "命中": inside_bad[:12],
        "说明": "相机埋进 brush 会拍出全黑或纯红，属废片；进图前必须清掉",
    })

    # S5 skyname（VMF.parse 可能不保留无 id 的 worldspawn 实体，这里直接扫原文，最稳）
    sky = ""
    raw = Path(vmf_path_for_text).read_text(encoding="utf-8", errors="replace") if vmf_path_for_text else ""
    m = re.search(r'"skyname"\s+"([^"]*)"', raw)
    if m:
        sky = m.group(1)
    checks.append({
        "id": "S5", "名称": "worldspawn skyname 非空",
        "通过": sky.strip() != "", "实测": sky,
        "命中": [] if sky.strip() else ["skyname 缺失或为空"],
        "说明": "坏天空多半先在这里露头；用原文正则读，避免 worldspawn 无 id 被解析器丢掉",
    })

    # S6 继电器输入名（OnTrigger 当输入 = 无效输入，链第一步就断）
    bad_inputs = []
    for ent in vmf.entities:
        for out in list(ent.outputs):
            target = str(getattr(out, "target", ""))
            inp = str(getattr(out, "input", ""))
            if inp.strip() == "OnTrigger":
                bad_inputs.append({"输出源": f"{ent.id}:{getattr(out, 'output', '')}",
                                   "目标实体": target, "输入名": inp})
    checks.append({
        "id": "S6", "名称": "继电器输入名无 OnTrigger（应写 Trigger）",
        "通过": len(bad_inputs) == 0, "实测": len(bad_inputs),
        "命中": bad_inputs[:12],
        "说明": "Source 里 logic_relay 的输入叫 Trigger；OnTrigger 是输出名，写成输入 = 静默无效",
    })

    return checks


# ---------------- 双证核验 ----------------
def verify_run(log_path, dir_path, markers):
    res = {"模式": "verify-run", "检查项": []}
    log_text = Path(log_path).read_text(encoding="utf-8", errors="replace") if Path(log_path).exists() else ""
    log_lines = log_text.splitlines()

    # 证一：日志里有标记（给行号，便于复查）
    for m in markers:
        hits = [i + 1 for i, ln in enumerate(log_lines) if m in ln]
        res["检查项"].append({
            "证据": "日志标记", "标记": m, "通过": len(hits) > 0,
            "行号": hits[:5], "说明": f"{log_path}",
        })

    # 证二：目录里有图片文件（按扩展名计数，列最近 3 个）
    files = []
    if Path(dir_path).is_dir():
        for p in Path(dir_path).rglob("*"):
            if p.is_file() and p.suffix.lower() in IMG_EXTS:
                files.append(p)
    files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    res["检查项"].append({
        "证据": "目录文件", "目录": str(dir_path), "通过": len(files) > 0,
        "文件数": len(files),
        "最近3": [{"名": p.name, "bytes": p.stat().st_size,
                   "mtime": __import__("datetime").datetime.fromtimestamp(p.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S")}
                  for p in files[:3]],
    })

    ok = all(c["通过"] for c in res["检查项"])
    res["结论"] = "PASS" if ok else "FAIL"
    return res


# ---------------- 主入口 ----------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vmf", default="", help="静态体检用的 VMF")
    ap.add_argument("--json", default="", help="结果落 JSON")
    ap.add_argument("--compile", action="store_true", help="额外跑 vbsp 查 leak")
    ap.add_argument("--bsp", default="", help="S8 用：对应 BSP 路径，检查时间戳不早于 VMF")
    ap.add_argument("--verify-run", action="store_true", help="切到双证核验模式")
    ap.add_argument("--log", default="", help="双证：console.log 路径")
    ap.add_argument("--dir", default="", help="双证：产物目录（如 screenshots）")
    ap.add_argument("--markers", default="", help="双证：逗号分隔的标记串")
    args = ap.parse_args()

    if args.verify_run:
        if not args.log or not args.dir or not args.markers:
            print("verify-run 需要 --log --dir --markers 三个参数")
            sys.exit(1)
        payload = verify_run(args.log, args.dir, [m.strip() for m in args.markers.split(",") if m.strip()])
        print(f"== 双证核验：{payload['结论']}")
        for c in payload["检查项"]:
            print(("[PASS] " if c["通过"] else "[FAIL] ") + str(c))
    else:
        if not args.vmf:
            print("静态体检需要 --vmf")
            sys.exit(1)
        vmf = load_vmf(args.vmf)
        checks = check_vmf(vmf, args.vmf)
        if args.bsp:
            # S8：BSP 时间戳不得早于 VMF —— 时间戳倒挂等于"拿旧件拍新图"，白跑一轮
            bp = Path(args.bsp)
            vp = Path(args.vmf)
            if not bp.exists():
                checks.append({"id": "S8", "名称": "BSP 存在且不早于 VMF",
                               "通过": False, "实测": "BSP 不存在", "命中": [str(bp)],
                               "说明": "先编 vbsp+vrad 再进图"})
            else:
                bt, vt = bp.stat().st_mtime, vp.stat().st_mtime
                checks.append({"id": "S8", "名称": "BSP 存在且不早于 VMF",
                               "通过": bt >= vt,
                               "实测": {"bsp_mtime": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(bt)),
                                      "vmf_mtime": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(vt)),
                                      "bsp_bytes": bp.stat().st_size},
                               "命中": [] if bt >= vt else ["BSP 比 VMF 旧：拍的是上一版几何"],
                               "说明": "改完 VMF 必须重跑 vbsp+vrad，BSP 时间戳要晚于 VMF"})
        fails = [c for c in checks if not c["通过"]]
        payload = {"vmf": os.path.abspath(args.vmf),
                   "结论": "PASS" if not fails else "FAIL",
                   "检查项": checks}
        print(f"== r520_preflight：{args.vmf}")
        print(f"== 结论：{payload['结论']}（{len(checks)-len(fails)}/{len(checks)} 通过）")
        for c in checks:
            print(("[PASS] " if c["通过"] else "[FAIL] ") + f"{c['id']} {c['名称']} —— 实测 {c['实测']}")
            if not c["通过"]:
                for h in c["命中"]:
                    print(f"        命中：{h}")
                print(f"        说明：{c['说明']}")
        if args.compile:
            res = run_vbsp(args.vmf)
            payload["vbsp"] = res
            print(f"== vbsp：{res}")

    if args.json:
        d = os.path.dirname(os.path.abspath(args.json))
        if d:
            os.makedirs(d, exist_ok=True)
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        print(f"== 已写 {args.json}")

    sys.exit(0 if payload["结论"] == "PASS" else 1)


def run_vbsp(vmf_path):
    vbsp = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vbsp.exe"
    game_dir = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2"
    if not os.path.exists(vbsp):
        return {"error": f"vbsp 不存在：{vbsp}"}
    res = subprocess.run([vbsp, "-game", game_dir, vmf_path], capture_output=True, text=True)
    out = (res.stdout or "") + (res.stderr or "")
    return {"rc": res.returncode, "leak_hits": len(re.findall(r"LEAK", out)), "tail": out[-300:]}


if __name__ == "__main__":
    main()



