# -*- coding: utf-8 -*-
"""R230 读取 MDL 头部包围盒，确定消防水带箱的尺寸与挂墙深度。"""
from __future__ import annotations

import struct
from pathlib import Path

MDL = Path(r"D:\L4D2_Work\r230_firehose\models\props_equipment\firehosebox01.mdl")
with MDL.open("rb") as f:
    data = f.read()
ident, version, checksum = struct.unpack_from("<iii", data, 0)
name = data[12:76].decode("ascii", errors="ignore").rstrip("\x00")
hull_min = struct.unpack_from("<fff", data, 104)
hull_max = struct.unpack_from("<fff", data, 116)
view_min = struct.unpack_from("<fff", data, 128)
view_max = struct.unpack_from("<fff", data, 140)
print("id/ver", ident, version, "checksum", hex(checksum))
print("name", name)
print("hull_min", hull_min, "hull_max", hull_max)
print("view_min", view_min, "view_max", view_max)
print("size", tuple(round(b - a, 2) for a, b in zip(hull_min, hull_max)))
