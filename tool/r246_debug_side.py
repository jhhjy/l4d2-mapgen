# -*- coding: utf-8 -*-
"""R246 调试：打印 island_c2 side 行原始字节。"""
from pathlib import Path

p = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\island_c2.vmf")
b = p.read_bytes()
i = b.find(b'"material" "coord2map/island_sand"')
print(repr(b[i - 180:i + 20]))
print("count side", b.count(b"side"))
print("count tab", b.count(b"\t"))
print("CRLF", b.count(b"\r\n"), "LF", b.count(b"\n"))
