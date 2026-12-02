# -*- coding: utf-8 -*-
"""R259：复用 R257 BOT 重测框架，改用地面出生与修正后的 3 面 NAV。

R257 的解析器与正式 NAV 写回逻辑保留；只替换输入 BSP/NAV/VScript
和输出文件名，避免覆盖 R257 证据。
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))
import r257_bot_retest as base  # noqa: E402

base.PROBE_BSP_SRC = ROOT / "maps" / "_r257_bot_probe.bsp"
base.PROBE_NAV_SRC = ROOT / "reports" / "r259_connected.nav"
base.NUT_SRC = ROOT / "tool" / "r259_bot_probe.nut"
base.OUT_30 = ROOT / "reports" / "r259_skyscraper_c2_bot_30s.png"
base.OUT_75 = ROOT / "reports" / "r259_skyscraper_c2_bot_75s.png"
base.OUT_CONSOLE = ROOT / "reports" / "r259_skyscraper_c2_bot_console.log"
base.OUT_JSON = ROOT / "reports" / "r259_skyscraper_c2_bot_audit.json"
base.OUT_NAV_TXT = ROOT / "reports" / "r259_skyscraper_c2_nav.txt"
base.OUT_MANIFEST = ROOT / "reports" / "r259_bot_manifest.json"

raise SystemExit(base.main())
