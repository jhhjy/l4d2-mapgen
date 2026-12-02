# -*- coding: utf-8 -*-
"""R171：确认消防栓模型是否真的在游戏 VPK 中。

扫描游戏根目录、addons、maps 下 VPK，按精确模型路径查找；
找不到就说明模型路径不可用，需要换已验证模型。
"""
from __future__ import annotations

import json
from pathlib import Path

from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
OUT = ROOT / "reports" / "r171_model_check.json"
MODELS = [
    "models/props_urban/fire_hydrant001.mdl",
    "models/props_street/firehydrant.mdl",
    "models/props_interiors/trashcan01.mdl",
]


def main() -> None:
    """逐个模型扫描 VPK。"""
    packs = list(GAME.glob("*.vpk")) + list((GAME / "addons").glob("*.vpk")) + list((GAME / "maps").glob("*.vpk"))
    result = {"models": {}, "pack_count": len(packs)}
    for model in MODELS:
        hits = []
        for path in packs:
            try:
                v = VPK(str(path))
                if model in set(v.filenames()):
                    hits.append({"pack": str(path), "bytes": len(v[model].read())})
            except Exception:
                continue
        result["models"][model] = hits
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
