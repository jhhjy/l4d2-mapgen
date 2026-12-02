# -*- coding: utf-8 -*-
"""R259：用引擎自动生成的 NAV 做地面 BOT 回归。

输入是 _r257_bot_probe.bsp（新门洞与实体上步）与 nav_generate 生成的
r259_generated.nav；BOT 仍从 area 283 真实地面出生，主机在 z400 主台。
只有至少 2 名 BOT 上到主台才允许写正式 NAV。
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))
import r257_bot_retest as base  # noqa: E402

base.PROBE_BSP_SRC = ROOT / "maps" / "_r257_bot_probe.bsp"
base.PROBE_NAV_SRC = ROOT / "reports" / "r259_generated.nav"
base.NUT_SRC = ROOT / "tool" / "r259_bot_probe.nut"
base.OUT_30 = ROOT / "reports" / "r259_door_bot_30s.png"
base.OUT_75 = ROOT / "reports" / "r259_door_bot_75s.png"
base.OUT_CONSOLE = ROOT / "reports" / "r259_door_bot_console.log"
base.OUT_JSON = ROOT / "reports" / "r259_door_bot_audit.json"
base.OUT_NAV_TXT = ROOT / "reports" / "r259_door_nav.txt"
base.OUT_MANIFEST = ROOT / "reports" / "r259_door_bot_manifest.json"

raise SystemExit(base.main())
