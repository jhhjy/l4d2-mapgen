"""打印一个 prop_static 实体块。"""
from pathlib import Path

s = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_alone.vmf.bak-r221-20261130-123503").read_text(encoding="utf-8")
i = s.find('"classname" "prop_static"')
print(s[max(0, i - 200):i + 500])
