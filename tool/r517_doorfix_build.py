# -*- coding: utf-8 -*-
# R517 腿I 裁定47：c32 复制件门修复构建脚本（只读原载体，输出新 VMF，不覆盖 c32）
# 做三件：
#   1) 修两扇 prop_door_rotating_checkpoint：origin 落铰链脚、补官方字段集、axis；
#   2) 给两洞口加 func_detail 门套刷（两垛 reveal + 门楣 trim，六面标准轴对齐盒）；
#   3) 注入 point_viewcontrol（关态/开态/门槛近景 + 观察机位）与零键控 relay 截图链。
# 产物 VMF 落 _runs\20261213_doorfix_01\，随后跑 r520_preflight 与 vbsp。
import itertools
import shutil
from pathlib import Path

from srctools.math import Vec
from srctools.vmf import VMF, Output

SRC_VMF = Path(r"D:\L4D2_Work\_r517\rp5_takeover\r517_rp5_first_takeover_c32.vmf")
RUN_DIR = Path(r"D:\L4D2_Work\_r517\_runs\20261213_doorfix_01")
OUT_VMF = RUN_DIR / "r517_doorfix_c32.vmf"
RUN_DIR.mkdir(parents=True, exist_ok=True)

# 铰链脚坐标（VMF 实测：起点洞口西垛 / 救援洞口西垛，地坪 z0=1276）
HINGE_A = (2269.17, -730.71, 1276.0)   # 起点门A 铰链
HINGE_B = (-2634.75, -756.14, 1276.0)  # 救援门B 铰链

# 官方字段集（照 c1m1_hotel checkpoint_entrance 行）
OFFICIAL_FIELDS = {
    "spawnflags": "8192",
    "distance": "90",
    "hardware": "1",
    "skin": "0",
    "speed": "200",
    "disableshadows": "1",
    "rendercolor": "255 255 255",
}


def find_ent(vmf, eid):
    # srctools 实体 id 在 .id 属性，dict 的 "id" 键为空
    for e in vmf.entities:
        if str(getattr(e, "id", None)) == str(eid):
            return e
    return None


def _face_normal(pts):
    """由面三点（Vec）按右手序求面法向，返回单位 Vec。"""
    n = (pts[1] - pts[0]).cross(pts[2] - pts[0])
    return n.norm()


def build_box(donor, box, mat="concrete/cinderwall02"):
    """从一块合法六面盒刷克隆，重写为目标轴对齐盒（门套刷）。

    不用手写平面：直接复用 donor 的面骨架，按其法向把三点换成目标盒面上的
    三个顶点，保证绕向/法向正确，避免 vbsp "bounds out of range" 崩溃。
    box = (x0,y0,z0,x1,y1,z1)。
    """
    x0, y0, z0, x1, y1, z1 = box
    mn = Vec(x0, y0, z0)
    mx = Vec(x1, y1, z1)
    b = donor.copy()
    for side in b.sides:
        n = _face_normal(side.planes)
        # 取法向主导轴（最接近 ±X/±Y/±Z 的分量）
        ax = max(range(3), key=lambda i: abs(n[i]))
        sign = 1 if n[ax] > 0 else -1
        fixed = mx[ax] if sign > 0 else mn[ax]
        free = [i for i in range(3) if i != ax]
        # 该固定面上的四个角点
        corners = []
        for a in (0, 1):
            for c in (0, 1):
                p = [mn[0], mn[1], mn[2]]
                p[ax] = fixed
                p[free[0]] = mx[free[0]] if a else mn[free[0]]
                p[free[1]] = mx[free[1]] if c else mn[free[1]]
                corners.append(Vec(*p))
        # 在四组三角中挑出与原法向同向的绕向
        chosen = None
        for tri in itertools.combinations(range(4), 3):
            p0, p1, p2 = (corners[t] for t in tri)
            if (p1 - p0).cross(p2 - p0).dot(n) > 0:
                chosen = (p0, p1, p2)
                break
        assert chosen is not None, f"面绕向未匹配 ax={ax}"
        side.planes = list(chosen)
        side.mat = mat
    return b


def main():
    shutil.copy2(SRC_VMF, OUT_VMF)
    vmf = VMF.parse(str(OUT_VMF))

    # ---- 1) 修两扇门实体 ----
    for eid, hinge in ((8441, HINGE_A), (8469, HINGE_B)):
        e = find_ent(vmf, eid)
        assert e is not None, f"门实体 {eid} 未找到"
        hx, hy, hz = hinge
        e["origin"] = f"{hx:.2f} {hy:.2f} {hz:.2f}"
        e["angles"] = "0 0 0"
        for k, v in OFFICIAL_FIELDS.items():
            e[k] = v
        # axis 字段：铰链轴点 = origin（官方 axis 两点同值）
        e["axis"] = f"{hx:.2f} {hy:.2f} {hz:.2f},{hx:.2f} {hy:.2f} {hz:.2f}"
        print(f"[fix] 门 {eid} -> origin={e['origin']} axis={e['axis']}")

    # ---- 2) 门套刷盒（克隆合法六面盒刷，srctools 直接入 world，不走文本）----
    # 起点洞口：x[2269.17,2381.17] y[-738.71,-722.71] z[1276,1404]
    # 救援洞口：x[-2634.75,-2522.75] y[-764.14,-748.14] z[1276,1404]
    donor = next(s for s in vmf.spawn.solids if len(s.sides) == 6)
    casing_boxes = [
        # 起点：西垛 reveal / 东垛 reveal / 门楣 trim
        (2265.17, -738.71, 1276.0, 2269.17, -722.71, 1404.0),
        (2381.17, -738.71, 1276.0, 2385.17, -722.71, 1404.0),
        (2269.17, -738.71, 1404.0, 2381.17, -722.71, 1408.0),
        # 救援：西垛 reveal / 东垛 reveal / 门楣 trim
        (-2638.75, -764.14, 1276.0, -2634.75, -748.14, 1404.0),
        (-2522.75, -764.14, 1276.0, -2518.75, -748.14, 1404.0),
        (-2634.75, -764.14, 1404.0, -2522.75, -748.14, 1408.0),
    ]
    for box in casing_boxes:
        vmf.spawn.solids.append(build_box(donor, box))
    print(f"[casing] 门套刷 {len(casing_boxes)} 块已入 world")

    # ---- 3) PVC 机位（FOV 75，禁 setpos）----
    cams = [
        ("pvc_close", 2325.17, -790.0, 1300.0, 0.0, 90.0, 75.0),
        ("pvc_open", 2325.17, -790.0, 1300.0, 0.0, 90.0, 75.0),
        ("pvc_threshold", 2325.17, -732.0, 1282.0, -8.0, 90.0, 75.0),
        ("pvc_45", 2250.0, -790.0, 1300.0, 0.0, 45.0, 75.0),
        ("pvc_inside", 2325.0, -690.0, 1310.0, 0.0, 270.0, 75.0),
        ("pvc_frame", 2285.0, -745.0, 1330.0, 0.0, 90.0, 75.0),
    ]
    for name, x, y, z, pitch, yaw, fov in cams:
        e = vmf.create_ent("point_viewcontrol")
        e["targetname"] = name
        e["origin"] = f"{x:.2f} {y:.2f} {z:.2f}"
        e["angles"] = f"{pitch:.1f} {yaw:.1f} 0"
        # point_viewcontrol 读 fov 键（非 fieldofview），错键会回退默认 90
        e["fov"] = f"{fov:.0f}"

    # ---- 4) 零键控 relay 截图链：logic_auto.OnMapSpawn -> rel_doorfix ----
    auto = None
    for e in vmf.entities:
        if e["classname"] == "logic_auto":
            auto = e
            break
    assert auto is not None, "logic_auto 未找到"
    # rel_doorfix 输出序列（delay 秒）
    chain = [
        (0.0, "pvc_close", "Enable", ""),
        (0.0, "checkpoint_entrance", "Close", ""),
        (0.8, "cmd_shot", "Command", "screenshot"),
        (1.1, "pvc_close", "Disable", ""),
        (1.4, "checkpoint_entrance", "Open", ""),
        (1.6, "pvc_open", "Enable", ""),
        (2.4, "cmd_shot", "Command", "screenshot"),
        (2.7, "pvc_open", "Disable", ""),
        (3.0, "pvc_threshold", "Enable", ""),
        (3.8, "cmd_shot", "Command", "screenshot"),
        (4.1, "pvc_threshold", "Disable", ""),
    ]
    rel = vmf.create_ent("logic_relay")
    rel["targetname"] = "rel_doorfix"
    for delay, targ, inp, param in chain:
        rel.outputs.append(Output("OnTrigger", targ, inp, param, delay=delay))
    # point_servercommand 执行 screenshot：必须写 command 键值，
    # 否则收到 Command 输入也无命令可执行（上一版零帧根因之一）
    srv = vmf.create_ent("point_servercommand")
    srv["targetname"] = "cmd_shot"
    srv["command"] = "screenshot"
    # logic_auto 触发 rel_doorfix
    auto.outputs.append(Output("OnMapSpawn", "rel_doorfix", "Trigger", "", delay=0.5))

    # srctools 无 save，用 export() 导出文本再写盘（门套刷已在 vmf.spawn.solids）
    OUT_VMF.write_text(vmf.export(), encoding="utf-8")
    print(f"[save] {OUT_VMF}")


if __name__ == "__main__":
    main()
