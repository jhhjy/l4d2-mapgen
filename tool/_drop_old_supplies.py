# 一次性清理：删掉旧版 _start_supplies 整段（34 个 weapon spawn 候选点）
# 用标记定位，不做行号硬编码，避免前面插入注释后行号漂移
from pathlib import Path

p = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\tool\make_maze_alone.py")
s = p.read_text(encoding="utf-8")

start_mark = "_start_supplies = ["
end_mark = "for _cls, _x, _y, _z, _kw in _start_supplies:"

if start_mark not in s:
    print("SKIP: 已经删过了")
else:
    i = s.index(start_mark)
    j = s.index(end_mark)
    k = s.index("**_kw)", j) + len("**_kw)")
    # 连同紧随的换行一起吃掉
    while k < len(s) and s[k] in "\r\n":
        k += 1
    s = s[:i] + s[k:]
    p.write_text(s, encoding="utf-8", newline="\n")
    print("DELETED_CHARS", k - i)

# 确认没有残留引用
for name in ("_start_supplies", "SX", "SY"):
    hits = [n for n, line in enumerate(s.split("\n"), 1) if name in line]
    print(f"残留 {name}: {len(hits)} 处 -> {hits[:8]}")
