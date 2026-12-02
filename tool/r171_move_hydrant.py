# -*- coding: utf-8 -*-
"""R171：把消防栓从偏右落点前移到默认视野内。

新 origin 与旧 origin 字符串长度相同，直接在 ENT/VMF 原始字节中替换，
不改 ENT 长度、不重建 BSP。替换前校验该点 VMF 地面顶面为 595。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from srctools.vmf import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP_PATH = ROOT / "maps" / "campaign" / "skyscraper_c1.bsp"
VMF_PATH = ROOT / "maps" / "campaign" / "skyscraper_c1.vmf"
OUT = ROOT / "reports" / "r171_skyscraper_c1_hydrant_move.json"

TARGET = "r171_skyscraper_c1_hydrant"
OLD = "-1425.00 -1200.00 595.75"
NEW = "-1425.00 -1240.00 595.75"
FLOOR = 595.0


def sha(path: Path) -> str:
    """文件 SHA256，大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> None:
    """校验地面，替换 BSP/VMF 的 origin 字符串。"""
    vmf = VMF.parse(str(VMF_PATH))
    tops = []
    for brush in vmf.brushes:
        bb = brush.get_bbox()
        if bb[0][0] <= -1425 <= bb[1][0] and bb[0][1] <= -1240 <= bb[1][1]:
            tops.append(round(bb[1][2], 2))
    if FLOOR not in tops:
        raise SystemExit(f"新落点地面不支持 595: {sorted(set(tops), reverse=True)[:8]}")

    old_b = OLD.encode("ascii")
    new_b = NEW.encode("ascii")
    if len(old_b) != len(new_b):
        raise SystemExit("origin 长度不一致，不能直接替换")

    bsp = BSP_PATH.read_bytes()
    if bsp.count(old_b) != 1:
        raise SystemExit(f"BSP 旧 origin 出现 {bsp.count(old_b)} 次")
    BSP_PATH.write_bytes(bsp.replace(old_b, new_b))

    vmf_bytes = VMF_PATH.read_bytes()
    if vmf_bytes.count(old_b) != 1:
        raise SystemExit(f"VMF 旧 origin 出现 {vmf_bytes.count(old_b)} 次")
    VMF_PATH.write_bytes(vmf_bytes.replace(old_b, new_b))

    result = {
        "round": "R171",
        "target": TARGET,
        "old_origin": OLD,
        "new_origin": NEW,
        "ground_tops": sorted(set(tops), reverse=True)[:8],
        "bsp_bytes": BSP_PATH.stat().st_size,
        "bsp_sha256": sha(BSP_PATH),
        "vmf_bytes": VMF_PATH.stat().st_size,
        "vmf_sha256": sha(VMF_PATH),
        "all_pass": True,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
