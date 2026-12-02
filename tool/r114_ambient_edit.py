# -*- coding: utf-8 -*-
"""R114 只改 metro_c3 的环境反弹光，保留 VMF 原始换行与全部实体。"""
from pathlib import Path

VMF = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\metro_c3.vmf")
BACKUP = VMF.with_name("metro_c3.r114_pre_ambient.vmf")
OLD = b'"100 112 126 240"'
NEW = b'"112 108 100 220"'

data = VMF.read_bytes()
if BACKUP.exists():
    raise RuntimeError(f"备份已存在，拒绝覆盖: {BACKUP}")
BACKUP.write_bytes(data)

# _ambient 与 _ambientHDR 各一处；仅替换值，不改变文件结构和换行。
count = data.count(OLD)
if count != 2:
    raise RuntimeError(f"预期 2 处冷色 ambient，实际 {count}")
new_data = data.replace(OLD, NEW)
if new_data.count(NEW) != 2:
    raise RuntimeError("替换后的暖色 ambient 数量异常")
VMF.write_bytes(new_data)
print({"backup": str(BACKUP), "bytes_before": len(data), "bytes_after": len(new_data), "replaced": count})
