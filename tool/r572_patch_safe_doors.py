# -*- coding: utf-8 -*-
# =============================================================================
# tool/r572_patch_safe_doors.py —— 把已安装地图里的安全屋 checkpoint 门落回地面
# -----------------------------------------------------------------------------
# 问题（R572 用户实拍反馈：所有图的安全门都“在地里”）：
#   checkpoint_door_-02.mdl 的模型原点在**门板竖向中心**（包围盒 z = -52.666..+53.166，
#   门板高 105.832u）；旧生成器把 origin.z 直接写成安全屋地板盒底面 z0，
#   而室内行走面是地板顶面 z0+24，于是门板下沿埋到 z0-52.7，只剩 29u 露头。
#   同时模型门叶沿局部 +Y 展开，旧 yaw 四个方向全部偏 90°（门板垂直于墙）。
#
# 本工具对已编译好的 BSP 做**实体级热修**（不重新 vbsp/vvis/vrad，不动光照与几何）：
#   1) origin.z  += 76.666（= 地板厚 24 + 模型半高 52.666）→ 门底贴地板顶面；
#   2) angles 的 yaw 减 90°（取模 360）→ 门板沿墙、绕铰链正确开合；
#   3) axis 从两点重合改为真正的竖轴（门底 z 到门顶 z），引擎才能计算旋转轴；
#   4) 保存后把同名 .nav 头 offset 12 的 bsp_size 对齐到新 BSP 文件长度，
#      否则引擎会判 NAV 过期而在进图时重新生成。
#
# 用法：
#   python tool/r572_patch_safe_doors.py --maps-dir <游戏 maps 目录>
#       [--out-dir <补丁副本目录>] [--backup-dir <原文件备份目录>] [--names ...]
# 说明：默认处理 15 张战役图（city/metro/island/wheat/maze × c1..c3）+ sgmb_city_c1..c3；
#       若文件里所有 checkpoint 门都已是新格式（axis 两端不同）则跳过、不重复加高。
# =============================================================================
import argparse
import os
import re
import shutil
import struct
import sys

from srctools.bsp import BSP

# 模型半高（来自 r523_legB_door.md 实测 hull_min.z=-52.666 / hull_max.z=+53.166）
DOOR_HALF_LOW = 52.666
DOOR_LIFT = 24.0 + DOOR_HALF_LOW  # 地板厚 24 + 半高 52.666 = 76.666

DEFAULT_NAMES = [
    f"{theme}_c{i}"
    for theme in ("city", "metro", "island", "wheat", "maze")
    for i in (1, 2, 3)
] + ["sgmb_city_c1", "sgmb_city_c2", "sgmb_city_c3"]

# 只处理真正的安全屋门模型（排除其它 prop_door_rotating_checkpoint 变体）
DOOR_MODEL_SUB = "models/props_doors/checkpoint_door_-02.mdl"


def parse_vec(s, n):
    return [float(x) for x in str(s).replace(",", " ").split()[:n]]


def fmt2(v):
    return f"{v:.2f}".rstrip("0").rstrip(".")


def patch_bsp(bsp_path, dst_path):
    """读取 bsp_path，修补所有旧格式 checkpoint 门，另存到 dst_path。返回 (修改数, 跳过数)。"""
    bsp = BSP(bsp_path)
    patched = skipped = 0
    for ent in bsp.ents.iter_ents():
        if ent.get("classname") != "prop_door_rotating_checkpoint":
            continue
        if ent.get("model", "") != DOOR_MODEL_SUB:
            continue
        ox, oy, oz = parse_vec(ent["origin"], 3)
        ang = parse_vec(ent.get("angles", "0 0 0"), 3)
        yaw = ang[1]
        axis_raw = ent.get("axis", "")
        axis_pts = [p for p in axis_raw.split(",") if p.strip()]
        # 判定是否已修：axis 有两个端点且 z 不同 → 已落地，跳过
        if len(axis_pts) >= 2:
            p0 = parse_vec(axis_pts[0], 3)
            p1 = parse_vec(axis_pts[1], 3)
            if abs(p1[2] - p0[2]) > 1.0:
                skipped += 1
                continue
        # 旧格式：origin.z = 地板盒底面 z0；新 origin.z = z0 + 76.666
        nz = oz + DOOR_LIFT
        # 朝向修正：模型门叶沿局部 +Y，旧四向全部偏 90° → 新 yaw = 旧 yaw - 90 (mod 360)
        nyaw = (yaw - 90.0) % 360.0
        ent["origin"] = f"{fmt2(ox)} {fmt2(oy)} {fmt2(nz)}"
        ent["angles"] = f"{fmt2(ang[0])} {fmt2(nyaw)} {fmt2(ang[2])}"
        ent["axis"] = (
            f"{fmt2(ox)} {fmt2(oy)} {fmt2(nz - DOOR_HALF_LOW)},"
            f"{fmt2(ox)} {fmt2(oy)} {fmt2(nz + (105.832 - DOOR_HALF_LOW))}"
        )
        patched += 1
    if patched:
        bsp.save(dst_path)
    return patched, skipped


def patch_nav_size(bsp_path, nav_path):
    """把 NAV 头 offset 12 的 bsp_size 对齐到 BSP 实际字节数（原地改，原子回写）。"""
    if not os.path.exists(nav_path):
        return False, "无 NAV 文件"
    size = os.path.getsize(bsp_path)
    data = bytearray(open(nav_path, "rb").read())
    if len(data) < 16:
        return False, "NAV 太短"
    magic = struct.unpack_from("<I", data, 0)[0]
    if magic != 0xFEEDFACE:
        return False, f"NAV magic 异常 {magic:#x}"
    old = struct.unpack_from("<I", data, 12)[0]
    struct.pack_into("<I", data, 12, size & 0xFFFFFFFF)
    tmp = nav_path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, nav_path)
    return True, f"nav bsp_size {old} -> {size}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--maps-dir", required=True)
    ap.add_argument("--out-dir", default=r"D:\L4D2_Work\_r572_safedoor\patched")
    ap.add_argument("--backup-dir", default=r"D:\L4D2_Work\_r572_safedoor\backup")
    ap.add_argument("--names", nargs="*", default=DEFAULT_NAMES)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    os.makedirs(a.out_dir, exist_ok=True)
    os.makedirs(a.backup_dir, exist_ok=True)

    report = []
    for name in a.names:
        src = os.path.join(a.maps_dir, name + ".bsp")
        if not os.path.exists(src):
            print(f"[{name}] 不存在，跳过")
            continue
        src_nav = os.path.join(a.maps_dir, name + ".nav")
        # 先写到 out_dir 的临时文件，校验后再覆盖游戏目录
        tmp_out = os.path.join(a.out_dir, name + ".bsp")
        patched, skipped = patch_bsp(src, tmp_out)
        if patched == 0:
            print(f"[{name}] 已是新格式（跳过 {skipped} 扇）或未找到安全门，不动文件")
            report.append((name, 0, skipped, "noop", 0, 0))
            continue
        # 确认门数
        total = patched + skipped
        if a.dry_run:
            print(f"[{name}] dry-run：将修 {patched} 扇（已新 {skipped}）")
            continue
        # 备份原 BSP/NAV（只备份一次，不覆盖已有备份）
        for p in (src, src_nav):
            if os.path.exists(p):
                bp = os.path.join(a.backup_dir, os.path.basename(p))
                if not os.path.exists(bp):
                    shutil.copy2(p, bp)
        # 覆盖游戏目录 BSP（同目录临时名 + os.replace，避免写一半）
        stage = src + ".r572tmp"
        shutil.copy2(tmp_out, stage)
        os.replace(stage, src)
        # 原地对齐 NAV 头
        ok, msg = patch_nav_size(src, src_nav)
        new_size = os.path.getsize(src)
        print(f"[{name}] 修 {patched}/{total} 扇，BSP={new_size}B，{msg}")
        report.append((name, patched, skipped, msg, new_size, total))

    print("---- 汇总 ----")
    for r in report:
        print(r)


if __name__ == "__main__":
    sys.exit(main())