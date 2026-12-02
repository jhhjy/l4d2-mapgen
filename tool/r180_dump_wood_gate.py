# 打印木闸实体原始块，确认 classname/health/material 与输出
from pathlib import Path

t = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_route_test.vmf").read_text(
    encoding="utf-8", errors="replace"
)
needle = '"targetname" "maze_wood_gate_0"'
i = t.find(needle)
if i < 0:
    raise SystemExit("NOT_FOUND")
start = t.rfind("entity", 0, i)
end = t.find("\nentity", i)
print(repr(t[start:end]))
