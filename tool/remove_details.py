# 删除所有 func_detail 实体，做 HashVec 对照实验
# 注意：只用于诊断，输出文件不替换正式地图
from pathlib import Path
import re

SRC = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\_seal\metro_clean_shell.vmf")
DST = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\_seal\metro_clean_shell_nodetail.vmf")

text = SRC.read_text(encoding="utf-8", errors="ignore")


def top_level_blocks(source: str, name: str):
    """返回顶层 name 块的 (start, end, block)。"""
    pattern = re.compile(rf"(?m)^\t*{name}\s*\r?\n\t*\{{\s*$")
    for m in pattern.finditer(source):
        brace_start = source.find("{", m.start())
        depth = 0
        i = brace_start
        while i < len(source):
            if source[i] == "{":
                depth += 1
            elif source[i] == "}":
                depth -= 1
                if depth == 0:
                    yield m.start(), i + 1, source[m.start():i + 1]
                    break
            i += 1


remove_ranges = []
count = 0
for start, end, block in top_level_blocks(text, "entity"):
    if re.search(r'"classname"\s+"func_detail"', block):
        remove_ranges.append((start, end))
        count += 1

# 从后往前删，避免偏移失效
for start, end in reversed(remove_ranges):
    text = text[:start] + text[end:]

DST.write_text(text, encoding="utf-8")
print("删除 func_detail 实体数", count)
print("写出", DST)
print("大小", DST.stat().st_size)
print("solid 数量", len(re.findall(r"(?m)^\t*solid\s*$", text)))
