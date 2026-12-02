# -*- coding: utf-8 -*-
"""R273：skyscraper_c2 三 BOT 回归包装器。

复用 R257 的预载 NAV 测试驱动，但换用 R273 探针脚本与独立输出；
为防误写正式地图，formal NAV 只指向 reports 里的临时副本。
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))
import r257_bot_retest as base  # noqa: E402

# 探针 BSP 由 r257_make_probe_bsp.py 从正式 BSP 复制并注入 logic_script。
base.PROBE_BSP_SRC = ROOT / "maps" / "_r257_bot_probe.bsp"
base.PROBE_NAV_SRC = ROOT / "maps" / "_r257_bot_probe.nav"
base.NUT_SRC = ROOT / "tool" / "r273_bot_probe.nut"

base.OUT_30 = ROOT / "reports" / "r273_skyscraper_c2_bot_30s.png"
base.OUT_75 = ROOT / "reports" / "r273_skyscraper_c2_bot_75s.png"
base.OUT_CONSOLE = ROOT / "reports" / "r273_skyscraper_c2_bot_console.log"
base.OUT_JSON = ROOT / "reports" / "r273_skyscraper_c2_bot_audit.json"
base.OUT_NAV_TXT = ROOT / "reports" / "r273_skyscraper_c2_nav.txt"
base.OUT_MANIFEST = ROOT / "reports" / "r273_bot_manifest.json"

# 关键防误写：把测试驱动眼中的“正式 NAV”换成临时副本。
formal_nav_temp = ROOT / "reports" / "r273_formal_nav_no_write.nav"
formal_nav_temp.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(ROOT / "maps" / "campaign" / "skyscraper_c2.nav", formal_nav_temp)
base.GAME_FORMAL_NAV = formal_nav_temp

raise SystemExit(base.main())
