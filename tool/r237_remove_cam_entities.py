# -*- coding: utf-8 -*-
"""R237：移除临时实拍相机实体。"""
from __future__ import annotations

import hashlib
from pathlib import Path

VMF = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\island_c3.vmf")
BLOCKS = [
    b'''entity
{
\t"id" "992236"
\t"classname" "logic_script"
\t"targetname" "r237_cam_script"
\t"origin" "0 0 5000"
\t"vscripts" "r237_cam"
}
''',
    b'''entity
{
\t"id" "992237"
\t"classname" "point_viewcontrol"
\t"targetname" "r237_cam"
\t"origin" "-4100 -4100 250"
\t"angles" "0 315 0"
\t"spawnflags" "0"
}
''',
]


def main() -> None:
    """删除相机块并校验。"""
    data = VMF.read_bytes()
    for block in BLOCKS:
        if block not in data:
            raise SystemExit("找不到相机实体块")
        data = data.replace(block, b"", 1)
    if b"r237_cam" in data:
        raise SystemExit("仍有 r237_cam 残留")
    VMF.write_bytes(data)
    print("bytes", len(data), "sha", hashlib.sha256(data).hexdigest().upper())


if __name__ == "__main__":
    main()
