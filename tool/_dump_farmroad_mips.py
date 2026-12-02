# 只读导出 farm_road 每一层 mip，检查远距离是否出现菱形格子。
from PIL import Image

p = r"tool\generated\materials\coord2map\farm_road.vtf"
raw = open(p, "rb").read()
w = h = 256
off = len(raw)
for i in range(9):
    off -= w * h * 3
    data = raw[off:off + w * h * 3]
    im = Image.frombytes("RGB", (w, h), data)
    r, g, b = im.split()
    im = Image.merge("RGB", (b, g, r))
    im.save(rf"reports\walk_run\_farm_road_mip{i}.png")
    print(i, w, h, off)
    w = max(1, w // 2)
    h = max(1, h // 2)
