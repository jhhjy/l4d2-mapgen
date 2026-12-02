# -*- coding: utf-8 -*-
"""R236：临时加入自动相机 logic_script，仅用于实拍取证。"""
from __future__ import annotations

import hashlib
from pathlib import Path

VMF = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\island_c2.vmf")
ENTITY = b'''entity
{
	"id" "991236"
	"classname" "logic_script"
	"targetname" "r236_cam_script"
	"origin" "0 0 5417"
	"vscripts" "r236_cam"
}
'''


def main() -> None:
    """在 cameras 块前插入实体。"""
    data = VMF.read_bytes()
    marker = b"cameras\r\n{"
    idx = data.find(marker)
    if idx < 0:
        raise SystemExit("找不到 cameras 块")
    if b'"targetname" "r236_cam_script"' in data:
        raise SystemExit("已存在测试相机实体")
    result = data[:idx] + ENTITY + b"\r\n" + data[idx:]
    VMF.write_bytes(result)
    print("bytes", len(result), "sha", hashlib.sha256(result).hexdigest().upper())


if __name__ == "__main__":
    main()
