# -*- coding: utf-8 -*-
"""
r517_coltest_run.py —— 任务3：$collisionmodel($concave + 手写 phys SMD) 低成本验证编排

流程：
1. 把已编译通过的 cube 参考 SMD 复制为本测试的参考体 coltest_ref.smd；
2. 调用 W.compile_model 跑 studiomdl，统计 ERROR 行数；
3. 检查 gamedir 下四件套 + .phy 是否落盘，抓取日志中 collision/concave/mass 相关行；
4. 输出 JSON 回执，不启动游戏。
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r517_smd_writer as W  # noqa: E402

STAGE = Path(r"D:\r517_staging\coltest")
REF_SRC = Path(r"D:\r517_staging\cube\r517_cube.smd")
REF_DST = STAGE / "coltest_ref.smd"
QC = STAGE / "coltest.qc"
LOG = STAGE / "coltest_build.log"
GAME_OUT = W.L4D_GAME / "models" / "test"


def main() -> int:
    STAGE.mkdir(parents=True, exist_ok=True)
    shutil.copy2(REF_SRC, REF_DST)

    rc, errs, log_text = W.compile_model(QC, LOG)

    # 收集 gamedir 产物
    products = {}
    for ext in (".mdl", ".vvd", ".dx90.vtx", ".phy"):
        p = GAME_OUT / f"r517_coltest{ext}"
        products[ext] = {"exists": p.exists(), "size": p.stat().st_size if p.exists() else 0}

    # 抓取日志关键行
    keys = ("error", "collision", "concave", "mass", "phy", "physics", "triangle", "welding")
    key_lines = [
        ln for ln in log_text.splitlines()
        if any(k in ln.lower() for k in keys)
    ]

    report = {
        "returncode": rc,
        "error_lines": errs,
        "products": products,
        "key_log_lines": key_lines,
        "log_path": str(LOG),
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
