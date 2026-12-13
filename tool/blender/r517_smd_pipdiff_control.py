# -*- coding: utf-8 -*-
"""
r517_smd_pipdiff_control.py —— 任务2 控制项：
1. 复现性：磁盘既有 cube.smd 与本次自研生成版字节比对；
2. 校验器对照：用 ValveSMD / srctools 解析官方 SDK 参考 SMD，证明校验器对合法文件可用；
3. 三角数统计：cube 应为 12 三角（36 顶点行）。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from srctools.smd import Mesh


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def valvesmd_ok(p: Path) -> dict:
    try:
        from valvesmd import Smd
        Smd(str(p))
        return {"valvesmd": "OK"}
    except Exception as exc:  # noqa: BLE001
        return {"valvesmd": f"FAIL {type(exc).__name__}: {exc}"}


def srctools_ok(p: Path) -> dict:
    try:
        Mesh.parse_smd(p.read_bytes().splitlines())
        return {"srctools_parse": "OK"}
    except Exception as exc:  # noqa: BLE001
        return {"srctools_parse": f"FAIL {type(exc).__name__}: {exc}"}


def main() -> int:
    out = {}
    # 1) 复现性：既有磁盘 cube SMD vs 本次自研生成
    old = Path(r"D:\r517_staging\cube\r517_cube.smd")
    new = Path(r"D:\r517_staging\pipdiff\self_r517_cube.smd")
    out["repro"] = {
        "old_sha256": sha(old),
        "new_sha256": sha(new),
        "identical": sha(old) == sha(new),
    }

    # 2) 官方 SDK 参考 SMD 对照（合法文件应被两个校验器接受）
    official = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\sdk_content\modelsrc\props_breakable\smd\wood_railing001a_reference.smd")
    out["official_control"] = {"path": str(official), **valvesmd_ok(official), **srctools_ok(official)}

    # 3) 三角数：逐份统计 triangles 段顶点行数（每三角 3 行）
    for tag, p in [
        ("self", Path(r"D:\r517_staging\pipdiff\self_r517_cube.smd")),
        ("srctools", Path(r"D:\r517_staging\pipdiff\srctools_r517_cube.smd")),
    ]:
        lines = p.read_bytes().decode("latin-1").splitlines()
        # 找到 triangles 段，其后每行不是材质名/end 即顶点行（粗统计：含数字的行）
        in_tri = False
        vert = 0
        for ln in lines:
            s = ln.strip()
            if s == "triangles":
                in_tri = True
                continue
            if in_tri and s == "end":
                break
            if in_tri and s and not s.startswith("drygrass"):
                vert += 1
        out[f"vertlines_{tag}"] = vert
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
