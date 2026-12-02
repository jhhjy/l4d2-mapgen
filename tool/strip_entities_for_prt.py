# -*- coding: utf-8 -*-
"""只保留 world 刷体，删除所有 entity 块，用于给存在实体泄漏的地图生成 .prt。
最终 BSP 不会被替换，只取临时编译产生的 portal 文件。
"""
import re
import sys
from pathlib import Path

src = Path(sys.argv[1])
dst = Path(sys.argv[2])
text = src.read_text(encoding="utf-8-sig", errors="replace")
# VMF 的实体块格式固定：entity 换行 { 若干 keyvalue }；world 块不匹配 entity。
new_text, n = re.subn(r"(?ms)^entity\s*\n\{.*?^\}\s*$", "", text)
dst.write_text(new_text, encoding="utf-8")
print(f"{src} -> {dst}，删除 entity 块 {n} 个")
