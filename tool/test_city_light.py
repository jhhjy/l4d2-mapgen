"""单灯测试：城市 c1 只放一盏 4 亮度动态灯，确认阈值和光池大小。"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from add_dynamic_lights import add_lights  # noqa: E402

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
src = ROOT / "maps" / "campaign" / "skyscraper_c1.bsp"
dst = ROOT / "maps" / "skyscraper_c1_dl5.bsp"
add_lights(src, dst, [(-2500, -2200, 640, 255, 190, 130, 700, 4)])
print(dst, dst.stat().st_size)
