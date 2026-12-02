# -*- coding: utf-8 -*-
"""R265：用抬升空调后的正式 BSP 做 3 BOT 登台回归。

探针只复制正式 BSP 并追加 logic_script，不重编译几何；
NAV 沿用 R260 正式版本，仅把头部对齐探针 BSP。
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))
import r257_bot_retest as base  # noqa: E402

base.PROBE_BSP_SRC = ROOT / "maps" / "_r265_bot_probe.bsp"
base.PROBE_NAV_SRC = ROOT / "reports" / "r265_bot.nav"
base.NUT_SRC = ROOT / "tool" / "r259_bot_probe.nut"
base.OUT_30 = ROOT / "reports" / "r265_deck_bot_30s.png"
base.OUT_75 = ROOT / "reports" / "r265_deck_bot_75s.png"
base.OUT_CONSOLE = ROOT / "reports" / "r265_deck_bot_console.log"
base.OUT_JSON = ROOT / "reports" / "r265_deck_bot_audit.json"
base.OUT_NAV_TXT = ROOT / "reports" / "r265_deck_nav.txt"
base.OUT_MANIFEST = ROOT / "reports" / "r265_deck_bot_manifest.json"

raise SystemExit(base.main())
