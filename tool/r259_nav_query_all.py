# -*- coding: utf-8 -*-
"""R259：查询显式连接三段后的 NAV，确认 283→10650→10651→10652 是否全通。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))
import r259_nav_query as base  # noqa: E402

base.NAV = ROOT / "reports" / "r259_connected_all.nav"
base.OUT_LOG = ROOT / "reports" / "r259_nav_query_all_console.log"
base.OUT = ROOT / "reports" / "r259_nav_query_all.json"

raise SystemExit(base.main())
