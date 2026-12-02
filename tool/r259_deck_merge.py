# -*- coding: utf-8 -*-
"""R259：把 z400 主台面导入引擎自动 NAV，并单独保存候选。

只改临时探针图，不碰正式 skyscraper_c2 BSP/VMF/NAV。
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))
import r259_merge_nav as base  # noqa: E402

base.NAV = ROOT / "reports" / "r259_generated.nav"
base.KV = ROOT / "reports" / "r259_manual_deck.txt"
base.GAME_KV = base.L4D / "maps" / "r259_manual_deck.txt"
base.CFG = base.L4D / "cfg" / "r259_deck_merge.cfg"
base.OUT_NAV = ROOT / "reports" / "r259_generated_deck.nav"
base.OUT_LOG = ROOT / "reports" / "r259_deck_merge_console.log"
base.OUT = ROOT / "reports" / "r259_deck_merge_audit.json"

raise SystemExit(base.main())
