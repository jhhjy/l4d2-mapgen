# -*- coding: utf-8 -*-
"""R237：向 island_c3 VMF 加入临时实拍相机实体。"""
from __future__ import annotations

import hashlib
from pathlib import Path

VMF = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\island_c3.vmf")
BLOCK = b'''entity
{
	"id" "992236"
	"classname" "logic_script"
	"targetname" "r237_cam_script"
	"origin" "0 0 5417"
	"vscripts" "r237_cam"
}
entity
{
	"id" "992237"
	"classname" "point_viewcontrol"
	"targetname" "r237_cam"
	"origin" "-4100 -4100 250"
	"angles" "0 315 0"
	"spawnflags" "0"
}
'''


def main() -> None:
    """在 cameras 块前插入相机实体。"""
    data = VMF.read_bytes()
    if b'"targetname" "r237_cam"' in data:
        raise SystemExit("相机实体已存在")
    idx = data.find(b"cameras\r\n{")
    if idx < 0:
        idx = data.find(b"cameras\n{")
    if idx < 0:
        raise SystemExit("找不到 cameras 块")
    result = data[:idx] + BLOCK + b"\r\n" + data[idx:]
    VMF.write_bytes(result)
    print("bytes", len(result), "sha", hashlib.sha256(result).hexdigest().upper())


if __name__ == "__main__":
    main()
