# -*- coding: utf-8 -*-
"""R238：wheat_c1 改专用长雨脚本 + 临时实拍相机。"""
from __future__ import annotations

import hashlib
from pathlib import Path

VMF = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\wheat_c1.vmf")
BLOCK = b'''entity
{
\t"id" "992338"
\t"classname" "logic_script"
\t"targetname" "r238_cam_script"
\t"origin" "0 0 4500"
\t"vscripts" "r238_cam"
}
entity
{
\t"id" "992339"
\t"classname" "point_viewcontrol"
\t"targetname" "r238_cam"
\t"origin" "-5855.28 -5855.28 1730"
\t"angles" "-6 45 0"
\t"spawnflags" "0"
}
'''


def main() -> None:
    """替换脚本名并插入相机块。"""
    data = VMF.read_bytes()
    old = b'"vscripts" "r88_weather"'
    new = b'"vscripts" "r88_weather_wheat_c1"'
    if old not in data:
        raise SystemExit("找不到原天气脚本引用")
    data = data.replace(old, new, 1)
    if b'"targetname" "r238_cam"' in data:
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
