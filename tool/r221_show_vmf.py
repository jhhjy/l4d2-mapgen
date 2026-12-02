"""打印 VMF 插入点与世界块结构。"""
from pathlib import Path

s = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_alone.vmf").read_text(encoding="utf-8")
i = s.find('"id" "17"')
print(s[max(0, i - 500):i + 220])
print("---WORLD---")
j = s.find("world")
print(s[j:j + 320])
