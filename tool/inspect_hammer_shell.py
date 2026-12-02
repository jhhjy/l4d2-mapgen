# 检查 Hammer 手工生成的外壳刷体边界
# 用途：确认六块空心盒刷体是否完整包围 metro_c1，并输出材质名
from pathlib import Path
from srctools import vmf

VMF_PATH = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\_seal\hammer_metro_c1_20261122.vmf")
TARGET_IDS = {7891, 7892, 7893, 7894, 7895, 7896, 7897}

map_obj = vmf.VMF.parse(VMF_PATH)

# srctools 的 brush 集合在不同版本字段名略有差异，这里做兼容读取
brushes = getattr(map_obj, "brushes", None)
if brushes is None:
    brushes = getattr(map_obj, "solids", [])

for brush in brushes:
    bid = getattr(brush, "id", None)
    if bid not in TARGET_IDS:
        continue
    vertices = []
    textures = set()
    for side in getattr(brush, "side", []):
        if getattr(side, "texture", None):
            textures.add(side.texture)
        for v in getattr(side, "verts", []):
            vertices.append((v.x, v.y, v.z))
    if not vertices:
        print(f"ID={bid} 无顶点")
        continue
    xs = [v[0] for v in vertices]
    ys = [v[1] for v in vertices]
    zs = [v[2] for v in vertices]
    print(
        f"ID={bid} bounds=({min(xs):.2f},{min(ys):.2f},{min(zs):.2f}).."
        f"({max(xs):.2f},{max(ys):.2f},{max(zs):.2f}) "
        f"tex={sorted(textures)}"
    )
