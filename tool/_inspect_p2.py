# 只读解析：列出 wheat_c1 终点广场附近的世界笔刷与实体，定位贴脸大墙和白色栏杆来源。
import math
from srctools.vmf import VMF
from srctools import Vec

P2 = Vec(3146.41, 1441.52, 581.0)
R = 900.0

vmf = VMF.parse(r"..\maps\campaign\wheat_c1.vmf")


def near(v):
    return math.hypot(v.x - P2.x, v.y - P2.y) < R


def brush_info(br):
    bb_min, bb_max = br.get_bbox()
    mats = sorted({s.mat for s in br.sides})
    return bb_min, bb_max, mats


print("=== world brushes near p2 ===")
for br in vmf.brushes:
    bb_min, bb_max, mats = brush_info(br)
    # 只关心离 p2 近、尺寸不至于覆盖整张地图的笔刷
    if bb_min.x > P2.x + R or bb_max.x < P2.x - R:
        continue
    if bb_min.y > P2.y + R or bb_max.y < P2.y - R:
        continue
    if bb_min.z > P2.z + 350 or bb_max.z < P2.z - 120:
        continue
    size = bb_max - bb_min
    if max(size.x, size.y) > 1200:
        continue
    print(f"  bbox {bb_min} .. {bb_max}  size {size}  mats {mats}")

print("=== entities near p2 ===")
for ent in vmf.entities:
    try:
        org = Vec.from_str(ent["origin"]) if "origin" in ent else None
    except Exception:
        org = None
    if org is None:
        continue
    if not near(org):
        continue
    if org.z < P2.z - 150 or org.z > P2.z + 500:
        continue
    keys = {k: ent[k] for k in ("classname", "targetname", "model", "angles", "uniformscale", "solid") if k in ent}
    print(f"  {keys}  origin={org}")
