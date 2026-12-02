# -*- coding: utf-8 -*-
"""R236：向 VMF 加入预置 point_viewcontrol 相机实体。"""
from __future__ import annotations

import hashlib
from pathlib import Path

VMF = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\island_c2.vmf")
ENTITY = b'''entity
{
	"id" "991237"
	"classname" "point_viewcontrol"
	"targetname" "r236_cam"
	"origin" "-4100 -4100 312"
	"angles" "0 315 0"
	"spawnflags" "0"
}
'''


def main() -> None:
    """在 cameras 块前插入相机实体。"""
    data = VMF.read_bytes()
    if b'"targetname" "r236_cam"' in data:
        raise SystemExit("相机实体已存在")
    idx = data.find(b"cameras\r\n{")
    if idx < 0:
        raise SystemExit("找不到 cameras 块")
    result = data[:idx] + ENTITY + b"\r\n" + data[idx:]
    VMF.write_bytes(result)
    print("bytes", len(result), "sha", hashlib.sha256(result).hexdigest().upper())


if __name__ == "__main__":
    main()
