# -*- coding: utf-8 -*-
"""R260：用新正式 BSP（含门框/导轨/灯）做 3 BOT 回归。

探针只复制正式 BSP 并追加 logic_script，不重编译几何；
NAV 沿用 R259 正式 NAV，仅把头部对齐探针 BSP。
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))
import r257_bot_retest as base  # noqa: E402

base.PROBE_BSP_SRC = ROOT / "maps" / "_r260_bot_probe.bsp"
base.PROBE_NAV_SRC = ROOT / "reports" / "r260_bot.nav"
base.NUT_SRC = ROOT / "tool" / "r259_bot_probe.nut"
base.OUT_30 = ROOT / "reports" / "r260_deck_bot_30s.png"
base.OUT_75 = ROOT / "reports" / "r260_deck_bot_75s.png"
base.OUT_CONSOLE = ROOT / "reports" / "r260_deck_bot_console.log"
base.OUT_JSON = ROOT / "reports" / "r260_deck_bot_audit.json"
base.OUT_NAV_TXT = ROOT / "reports" / "r260_deck_nav.txt"
base.OUT_MANIFEST = ROOT / "reports" / "r260_deck_bot_manifest.json"

raise SystemExit(base.main())
