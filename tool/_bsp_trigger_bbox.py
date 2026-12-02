"""检查 BSP 里某个 brush 实体的真实包围盒，用来确认触发器是不是被编译错了位置。"""
import struct
import re
import sys

PATH = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_alone.bsp"
TARGET = sys.argv[1] if len(sys.argv) > 1 else "maze_exit_trigger"

data = open(PATH, "rb").read()

version = struct.unpack_from("<i", data, 0)[0]
LUMPS = []
# L4D2 的 BSP 头是 ident(4) + version(4) + mapRevision(4) = 12 字节，lump 表从 12 开始
for i in range(64):
    off = 12 + i * 16
    LUMPS.append(struct.unpack_from("<iiii", data, off))
print("BSP version =", version, " size =", len(data))

ent_off, ent_len = LUMPS[0][0], LUMPS[0][1]
models_off, models_len = LUMPS[14][0], LUMPS[14][1]
ent_text = data[ent_off:ent_off + ent_len].decode("utf-8", "ignore")
print("实体表前 200 字符 repr:")
print(repr(ent_text[:200]))

# 按"行首花括号"配对：BSP 实体表是每块以单独一行的 { 开始、} 结束
blocks = []
cur = None
for line in ent_text.splitlines():
    s = line.strip()
    if s == "{":
        cur = []
    elif s == "}":
        if cur is not None:
            blocks.append("\n".join(cur))
        cur = None
    elif cur is not None:
        cur.append(line)

print("实体块数量 =", len(blocks), " 直接字符出现次数 =", ent_text.count("maze_exit_trigger"))

for b in blocks:
    if "maze_exit" in b:
        print("\n--- 含 maze_exit 的实体 ---")
        print(b.strip()[:400])

for b in blocks:
    if ('"%s"' % TARGET) not in b:
        continue
    kv = dict(re.findall(r'"([^"]+)"\s+"([^"]*)"', b))
    model = kv.get("model", "")
    print("\n=== entity found ===")
    for k in ("classname", "targetname", "spawnflags", "wait", "model", "origin"):
        if k in kv:
            print("  %-12s = %s" % (k, kv[k]))
    m = re.match(r"\*(\d+)", model)
    if not m:
        print("  该实体没有 brush model，可能是点实体")
    else:
        mi = int(m.group(1))
        base = models_off + mi * 48
        mins = struct.unpack_from("<3f", data, base)
        maxs = struct.unpack_from("<3f", data, base + 12)
        origin = struct.unpack_from("<3f", data, base + 24)
        print("  model *%d bbox: mins=(%.1f,%.1f,%.1f) maxs=(%.1f,%.1f,%.1f) origin=(%.1f,%.1f,%.1f)"
              % (mi, mins[0], mins[1], mins[2], maxs[0], maxs[1], maxs[2],
                 origin[0], origin[1], origin[2]))

# 顺便把玩家出生点打出来
for b in blocks:
    if '"info_player_start"' in b:
        kv = dict(re.findall(r'"([^"]+)"\s+"([^"]*)"', b))
        print("\ninfo_player_start origin =", kv.get("origin"))
        break

print("\n模型表大小 =", models_len, " 实体表大小 =", ent_len)
