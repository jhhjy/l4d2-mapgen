# -*- coding: utf-8 -*-
"""R166：查询麦田信箱/木围栏模型的包围盒与静态标记，只读。"""
from __future__ import annotations

from srctools.filesys import VPKFileSystem
from srctools.mdl import Model

GAME = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2"
FS = VPKFileSystem(GAME + r"\pak01_dir.vpk")
MODELS = [
    "models/props_urban/mail_box001.mdl",
    "models/props_street/mail_dropbox.mdl",
    "models/props_urban/wood_fence001_128.mdl",
    "models/props_urban/wood_fence002_128.mdl",
    "models/props_urban/fence_post001.mdl",
    "models/props_urban/wood_post001.mdl",
    "models/props/de_inferno/wood_fence.mdl",
]


def main() -> None:
    """逐个输出尺寸与 flag。"""
    for path in MODELS:
        try:
            mdl = Model(FS, FS[path])
            mn, mx = mdl.hull_min, mdl.hull_max
            print(
                f"{path}|min=({mn.x:.2f},{mn.y:.2f},{mn.z:.2f})|"
                f"max=({mx.x:.2f},{mx.y:.2f},{mx.z:.2f})|"
                f"dims=({mx.x-mn.x:.2f},{mx.y-mn.y:.2f},{mx.z-mn.z:.2f})|"
                f"flags={mdl.flags}|skins={len(mdl.skins)}"
            )
        except Exception as exc:
            print(f"ERR {path}: {exc}")


if __name__ == "__main__":
    main()
