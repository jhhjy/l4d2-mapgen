# 把麦丛模型几何缩到 1/4：vbsp 会忽略 prop_static 的 uniformscale，
# 所以只能直接改 VVD 顶点坐标和 MDL 包围盒，否则 5.5m 高的麦子会吞掉 2m 栅栏。
import struct, shutil, os

GAME = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2"
SRC = os.path.join(GAME, r"models\props_foliage\wheat_field_split01")
DST = os.path.join(GAME, r"models\props_foliage\wheat_field_s01")
SCALE = 0.3

for ext in (".mdl", ".vvd", ".dx90.vtx"):
    shutil.copyfile(SRC + ext, DST + ext)
    print("copy", ext)

# --- VVD：头部 64 字节 + vertexDataStart(64) 才是真正的 LOD0 顶点起点。
# 每个顶点 48 字节：坐标在 +0，法线在 +12（法线不缩，保持单位长度）。 ---
p = DST + ".vvd"
b = bytearray(open(p, "rb").read())
num_lod = struct.unpack_from("<I", b, 12)[0]
count = struct.unpack_from("<I", b, 16)[0]          # LOD0 顶点数
base = 64 + struct.unpack_from("<I", b, 56)[0]      # 顶点数据绝对起点 = 128
for i in range(count):
    o = base + i * 48
    x, y, z = struct.unpack_from("<3f", b, o)
    struct.pack_into("<3f", b, o, x * SCALE, y * SCALE, z * SCALE)
open(p, "wb").write(b)
print("vvd scaled verts=%d lods=%d base=%d" % (count, num_lod, base))

# --- MDL：包围盒 min/max 一起缩，同时把内部模型名改成新文件名 ---
p = DST + ".mdl"
b = bytearray(open(p, "rb").read())
for off in (104, 116):
    x, y, z = struct.unpack_from("<3f", b, off)
    struct.pack_into("<3f", b, off, x * SCALE, y * SCALE, z * SCALE)
# studiohdr_t.name 在 12 偏移、64 字节；不改的话引擎可能按旧名去 VPK 找 cane 的 VVD。
name = b"props_foliage\\wheat_field_s01.mdl"
b[12:76] = name.ljust(64, b"\0")
open(p, "wb").write(b)
print("mdl bbox + name updated")

bb = open(DST + ".mdl", "rb").read()
print("new hull", tuple(round(x, 1) for x in struct.unpack_from("<3f", bb, 104)),
      tuple(round(x, 1) for x in struct.unpack_from("<3f", bb, 116)))

