# -*- coding: utf-8 -*-
# 用途：修正 skyscraper_c1 里 nick 的 survivor 站位（与 ellis 完全重叠）
# 关键约束：VMF 是纯 LF 行尾、无 BOM，必须做字节级替换，不能用文本库重写（会变成 CRLF 并涨 20 万字节）
import sys

VMF = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\skyscraper_c1.vmf"
OLD = b"-1256.2 -1239.97 315.8"     # ellis 与 nick 共用的旧坐标
NEW = b"-1436.2 -1369.97 315.8"     # 房间西南角（空着的那个角）
ANCHOR = b"survivor_start_4"        # nick 这个实体的 targetname，用它定位，避免误改 ellis

with open(VMF, "rb") as f:
    data = f.read()

pos = data.find(ANCHOR)
if pos < 0:
    sys.exit("没找到 survivor_start_4")

# 从锚点往前找最近的 "origin" "，那就是 nick 的坐标行
o = data.rfind(b'"origin" "', 0, pos)
if o < 0:
    sys.exit("没找到 nick 的 origin")

vstart = o + len(b'"origin" "')      # 值的起始位置
vend = data.find(b'"', vstart)       # 值的结束引号
old_val = data[vstart:vend]

if old_val != OLD:
    sys.exit("nick 的 origin 不是预期值，实际为 %r，未改动" % old_val)

newdata = data[:vstart] + NEW + data[vend:]
with open(VMF, "wb") as f:
    f.write(newdata)

print("已改：nick origin %s -> %s" % (OLD.decode(), NEW.decode()))
print("文件大小 %d -> %d（差 %d）" % (len(data), len(newdata), len(newdata) - len(data)))
