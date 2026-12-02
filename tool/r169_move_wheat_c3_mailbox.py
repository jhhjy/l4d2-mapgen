# -*- coding: utf-8 -*-
"""R169：把已注入的 wheat_c3 信箱前移到出生点左前方，原位替换不追加 ENT。

旧 2830,880 距离较远，默认画面只出现一个小白点；新 2920,900 距相机约 128，
仍在 wheat_rut 田边，底边 521.2。origin 字符串等长，BSP 与 VMF 都可原位替换，
不移动 PAK 偏移，不产生第二段 ENT。
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "wheat_c3.bsp"
VMF = ROOT / "maps" / "campaign" / "wheat_c3.vmf"
GAME_BSP = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\wheat_c3.bsp")
OUT = ROOT / "reports" / "r169_wheat_c3_mailbox_move.json"

OLD = '"origin" "2830.00 880.00 535.20"'
NEW = '"origin" "2920.00 900.00 535.20"'


def sha(path: Path) -> str:
    """文件 SHA256，大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> None:
    """原位替换落点并同步游戏 loose。"""
    raw = BSP.read_bytes()
    if raw.count(OLD.encode()) != 1:
        raise SystemExit("BSP 中旧信箱 origin 不唯一")
    new_raw = raw.replace(OLD.encode(), NEW.encode(), 1)
    if len(new_raw) != len(raw):
        raise SystemExit("BSP 原位替换改变了长度")
    BSP.write_bytes(new_raw)
    shutil.copyfile(BSP, GAME_BSP)

    text = VMF.read_text(encoding="utf-8")
    if text.count(OLD) != 1:
        raise SystemExit("VMF 中旧信箱 origin 不唯一")
    VMF.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")

    result = {
        "round": "R169",
        "map": "wheat_c3",
        "action": "move mailbox forward to spawn-left field edge",
        "old": "2830.00 880.00 535.20",
        "new": "2920.00 900.00 535.20",
        "ground_z": 521.2,
        "model_min_z": -14.0,
        "bottom_z": 521.2,
        "bsp_bytes": BSP.stat().st_size,
        "bsp_sha256": sha(BSP),
        "vmf_bytes": VMF.stat().st_size,
        "vmf_sha256": sha(VMF),
        "game_loose_sha256": sha(GAME_BSP),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
