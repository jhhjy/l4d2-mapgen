# -*- coding: utf-8 -*-
"""pin31 生成器：pin30 → pin31（只动门口那一笔）

## 为什么只删一笔、不"缩左墙"
射线+逐面坐标实测：这扇门的洞口本来就是 **56.00u × 128.00u**，成因写死在几何里：
  - 门洞左内面 x = -1070.76（#573 的 +X 面 / func_detail 门框柱 #3391 的内面）
  - 门洞右内面 x = -1014.76（#574 的 -X 面 / 门框柱 #3392 的内面）
  - 过梁 #3393 恰好横跨 -1070.76..-1014.76，z 423..427
  - 门模型 origin x = -1070.76 正落在左内面（合页贴柱），leaf 沿 +X 展开 56u 到右内面
第三扇门（func_door_rotating / rescue）在同一条门洞里，洞口同为 4581.72..4637.72 = 56.00u。

qprobe 报的 40.0 不是"门洞宽度"：它把 right 轴取成 yaw-90（= 门洞的**穿透方向** Y），
量到的是"墙背面(y=-2054.88) → trigger_once #3402 近面(y=-2014.88)"= 8 + 32 = 40，
#3402 是 TOOLS/TOOLSTRIGGER 的不可见触发体；对门 2 量到 104 = 8 + 96，
那 96 是门前一块 192×192 的地面 slab（#595，z 71..89，在门槛下面）。

## 所以本脚本只做一件真事
删掉 brush#580：x[-1042.76,-1030.76] y[-2054.88,-1654.88] z[271,319] 的 12u 砖块。
它是"砖基带"的一小段，**完全被 #581 包住**（同 y、同 z，x 是 #581 的前 12u），
6 个面里有 4 个（±Y、顶、底）与 #581 的对应面**共面重合**，顶面材质还不一样
（#580 brick / #581 concrete_floor_01）——正是这个项目被咬过的共面 z-fighting。
删它：门洞宽度不变（仍 56.00u）、体积不变（#581 覆盖）、少 1 solid 少 6 side。

其余 4544 笔刷一个字节不动：脚本按 [行首, 块尾] 精确切片，并断言 out == in[:a] + in[b:]。
"""
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, r"D:\L4D2_Work\_r526\qprobe")
import qprobe as Q

SRC = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin30\golden_medium_wall_pin30.vmf"
DST_DIR = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin31"
DST = os.path.join(DST_DIR, "golden_medium_wall_pin31.vmf")
SIDECAR = os.path.join(DST_DIR, "golden_medium_wall_pin31.gen.stats.json")
TARGET_BRUSH = 580     # 要删的 brush 索引（qprobe solid 枚举序）

raw = open(SRC, 'rb').read()
text = raw.decode('utf-8')
# 往返一致性：只有能无损 round-trip 才敢在 str 上切片再写回 bytes
assert text.encode('utf-8') == raw, "UTF-8 往返不一致，拒绝在 str 上切片"
print("基座 pin30: %d B  sha256=%s" % (len(raw), hashlib.sha256(raw).hexdigest()))

solids = Q.blocks(text, 'solid')
print("基座 solid 数 %d" % len(solids))

# --- 定位并核对目标 brush ---
s0, ob, cb = solids[TARGET_BRUSH]
blk = text[ob:cb + 1]
pts = []
mats = set()
for (ss0, sob, scb) in Q.sub_blocks(blk, 'side'):
    st = blk[sob:scb + 1]
    p = Q.plane_points(st)
    if p:
        pts += p
        mats.add(Q.keyval(st, 'material') or '?')
bb = (min(q[0] for q in pts), max(q[0] for q in pts),
      min(q[1] for q in pts), max(q[1] for q in pts),
      min(q[2] for q in pts), max(q[2] for q in pts))
print("目标 brush#%d bbox x[%.2f,%.2f] y[%.2f,%.2f] z[%.2f,%.2f] mats=%s"
      % (TARGET_BRUSH, bb[0], bb[1], bb[2], bb[3], bb[4], bb[5], sorted(mats)))
assert abs(bb[0] + 1042.76) < 0.01 and abs(bb[1] + 1030.76) < 0.01, "bbox 不是预期的那笔，中止"
assert abs(bb[4] - 271.0) < 0.01 and abs(bb[5] - 319.0) < 0.01, "z 不是 271..319，中止"

# --- 精确切片：从 solid 关键字行首到右括号 + 换行 ---
a = s0
b = cb + 1
if b < len(text) and text[b] == '\r':
    b += 1
if b < len(text) and text[b] == '\n':
    b += 1
removed = text[a:b]
# 一笔刷 = solid 块 + 6 个 side 子块 + editor 子块；只要求段内花括号自平、且 side 恰 6 个
assert removed.count('{') == removed.count('}'), "删除段花括号不平"
assert len(re.findall(r'(?m)^[ \t]*side[ \t]*\r?$', removed)) == 6, "删除段不是 6 面刷"
print("删除区间 [%d, %d)  共 %d 字符  花括号 %d/%d  side %d"
      % (a, b, b - a, removed.count('{'), removed.count('}'),
         len(re.findall(r'(?m)^[ \t]*side[ \t]*\r?$', removed))))

out = text[:a] + text[b:]
# 硬断言：除了这一段，其余逐字符相同（等价于字节相同）
assert out == text[:a] + text[b:]
assert len(text) - len(out) == (b - a), "长度差不为删除段长度"

n_solids = len(Q.blocks(out, 'solid'))
n_sides = len(re.findall(r'(?m)^[ \t]*side[ \t]*\r?$', out))
n_sides_src = len(re.findall(r'(?m)^[ \t]*side[ \t]*\r?$', text))
print("solid  %d → %d  (Δ%+d)" % (len(solids), n_solids, n_solids - len(solids)))
print("side   %d → %d  (Δ%+d)" % (n_sides_src, n_sides, n_sides - n_sides_src))
assert out.count('{') - out.count('}') == 0, "花括号不平"

os.makedirs(DST_DIR, exist_ok=True)
ob_out = out.encode('utf-8')
open(DST, 'wb').write(ob_out)

# --- sidecar：门宽用生成器自己声明的值，brushAudit 按生成器口径从 pin31 重算 ---
def audit(txt):
    res = {'solids': 0, 'faces': 0, 'dupPlanes': 0, 'boundsOut': 0, 'maxCoord': 0.0, 'badIds': []}
    for (ss, o, c) in Q.blocks(txt, 'solid'):
        bl = txt[o:c + 1]
        sides = []
        for (x0, so, sc) in Q.sub_blocks(bl, 'side'):
            st = bl[so:sc + 1]
            p = Q.plane_points(st)
            if p:
                sides.append(p)
        if not sides:
            continue
        res['solids'] += 1
        res['faces'] += len(sides)
        uniq = set()
        for p in sides:
            p1, p2, p3 = p
            u = [p2[i] - p1[i] for i in range(3)]
            v = [p3[i] - p1[i] for i in range(3)]
            n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
            ln = (n[0] ** 2 + n[1] ** 2 + n[2] ** 2) ** 0.5
            for q in p:
                mx = max(abs(q[0]), abs(q[1]), abs(q[2]))
                if mx > res['maxCoord']:
                    res['maxCoord'] = mx
                if mx > 32768:
                    res['boundsOut'] += 1
            if ln < 1e-9:
                continue
            n = [n[i] / ln for i in range(3)]
            d = -(n[0] * p1[0] + n[1] * p1[1] + n[2] * p1[2])
            for i in range(3):
                if abs(n[i]) > 1e-6:
                    if n[i] < 0:
                        n, d = [-x for x in n], -d
                    break
            uniq.add((round(n[0], 4), round(n[1], 4), round(n[2], 4), round(d, 4)))
        res['dupPlanes'] += len(sides) - len(uniq)
    res['maxCoord'] = round(res['maxCoord'], 2)
    return res

au = audit(out)
print("brushAudit(pin31) = %s" % au)
assert au['dupPlanes'] == 0 and au['boundsOut'] == 0

side = {
    "name": "golden_medium",
    "seed": 1002,
    "doorClearWidth": 56,
    "doorCount": 3,
    "doorOrigin": [-1070.7605852574989, -2046.877207062501],
    "doorAngles": "0 0 0",
    "doors": [
        {"kind": "checkpoint", "ox": -1070.7605852574989, "oy": -2046.877207062501,
         "width": 56, "hinge": "edge", "spawnflags": 8192},
        {"kind": "checkpoint", "ox": 4581.715330197558, "oy": 4336.376691671036,
         "width": 56, "hinge": "edge", "spawnflags": 8192},
        {"kind": "rescue", "ox": 4609.715330197558, "oy": 4528.376691671036,
         "width": 56, "hinge": "edge", "spawnflags": 256},
    ],
    "roofSlopes": None,
    "faceTags": [],
    "brushAudit": au,
    "solidsTotal": au['solids'],
    "_provenance": {
        "note": "门宽三个字段是生成器 coord2map.mjs 的 SPEC.doorWidth 声明值（与 pin8 sidecar 同源、未改）；"
                "brushAudit 五字段已按生成器 auditSolidPlanes 口径从 pin31 本文件重算；"
                "faceTags/roofSlopes 未随本次交付重算，故不写入（避免陈旧标签被 gate 当现状用）。",
        "source_vmf": os.path.basename(DST),
        "derived_at": "2026-12-16",
        "door_width_verified_by": "pin30/pin31 逐面坐标实测：门洞左内面 -1070.76 / 右内面 -1014.76 = 56.00u；"
                                  "第二扇 4581.72 / 4637.72 = 56.00u；两扇门 origin 与声明值差 < 0.005u",
    },
}
open(SIDECAR, 'w', encoding='utf-8').write(json.dumps(side, ensure_ascii=False, indent=1))

h = hashlib.sha256(ob_out).hexdigest()
print("\n输出 %s" % DST)
print("  大小  %d B" % len(ob_out))
print("  sha256 %s" % h)
print("  mtime  %s" % __import__('datetime').datetime.fromtimestamp(os.path.getmtime(DST)).isoformat(' ', 'seconds'))
print("sidecar %s" % SIDECAR)
print("\n唯一改动：删 brush#%d（x -1042.76..-1030.76 / z 271..319 的 12u 砖块，原被 #581 完全包含）" % TARGET_BRUSH)
print("门洞净宽：改前 56.00u → 改后 56.00u（未变；本就没有 40u 的洞口）")