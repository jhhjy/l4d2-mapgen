"""测试：给麦田 BSP 副本加几盏运行期动态暖光，看能否救回暗部。"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from inject_visual_entities import append_entities  # noqa: E402

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
LIGHTS = [
    (-7146, -7061, 700),
    (2000, 2600, 700),
    (-3181, 600, 760),
    (-5575, -1200, 760),
    (2872, 4300, 760),
]
blocks = []
for x, y, z in LIGHTS:
    blocks.append(f"""
{{
"classname" "light_dynamic"
"origin" "{x} {y} {z}"
"_light" "255 206 150 260"
"distance" "1100"
"brightness" "5"
"style" "0"
}}
""")

src = Path(sys.argv[1])
dst = Path(sys.argv[2])
append_entities(src, dst, "".join(blocks))
print(dst, dst.stat().st_size)
