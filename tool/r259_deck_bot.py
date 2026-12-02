# -*- coding: utf-8 -*-
"""R259：用「自动 NAV + 手工 z400 主台面」做地面 BOT 最终回归。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))
import r257_bot_retest as base  # noqa: E402

base.PROBE_BSP_SRC = ROOT / "maps" / "_r257_bot_probe.bsp"
base.PROBE_NAV_SRC = ROOT / "reports" / "r259_generated_deck.nav"
base.NUT_SRC = ROOT / "tool" / "r259_bot_probe.nut"
base.OUT_30 = ROOT / "reports" / "r259_deck_bot_30s.png"
base.OUT_75 = ROOT / "reports" / "r259_deck_bot_75s.png"
base.OUT_CONSOLE = ROOT / "reports" / "r259_deck_bot_console.log"
base.OUT_JSON = ROOT / "reports" / "r259_deck_bot_audit.json"
base.OUT_NAV_TXT = ROOT / "reports" / "r259_deck_nav.txt"
base.OUT_MANIFEST = ROOT / "reports" / "r259_deck_bot_manifest.json"

raise SystemExit(base.main())
