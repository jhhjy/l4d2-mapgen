# -*- coding: utf-8 -*-
"""R238：移除 wheat_c1 的临时实拍相机实体。"""
from __future__ import annotations

import hashlib
from pathlib import Path

VMF = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\wheat_c1.vmf")


def main() -> None:
    """删除末尾插入的 r238 相机块。"""
    data = VMF.read_bytes()
    start = data.find(b'entity\n{\n\t"id" "992338"')
    if start < 0:
        start = data.find(b'entity\r\n{\r\n\t"id" "992338"')
    if start < 0:
        raise SystemExit("找不到相机块起点")
    end = data.find(b"cameras\r\n{", start)
    if end < 0:
        end = data.find(b"cameras\n{", start)
    if end < 0:
        raise SystemExit("找不到 cameras 块")
    result = data[:start] + data[end:]
    if b"r238_cam" in result:
        raise SystemExit("仍有 r238_cam 残留")
    VMF.write_bytes(result)
    print("bytes", len(result), "sha", hashlib.sha256(result).hexdigest().upper())


if __name__ == "__main__":
    main()
