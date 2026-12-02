# -*- coding: utf-8 -*-
"""R258：生成不含 area 283 的手工 NAV 文件，避免重复覆盖。"""
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
DST = ROOT / "reports" / "r258_manual_nav_nodup.txt"


def area(aid, x0, x1, y0, y1, z, conns):
    """拼一个 area。"""
    def c(tag, x, y):
        return f'\t\t"{tag}"\n\t\t{{\n\t\t\t"x"\t\t"{x:.6f}"\n\t\t\t"y"\t\t"{y:.6f}"\n\t\t\t"z"\t\t"{z:.6f}"\n\t\t}}\n'
    s = f'\n\t"{aid}"\n\t{{\n' + c("NorthWest", x0, y0) + c("NorthEast", x1, y0) + c("SouthWest", x0, y1) + c("SouthEast", x1, y1)
    for side, ids in conns.items():
        s += f'\t\t"{side}"\n\t\t{{\n'
        for i, v in enumerate(ids):
            s += f'\t\t\t"{i}"\t\t"{v}"\n'
        s += "\t\t}\n"
    s += '\t\t"Attributes"\t\t"0"\n\t\t"SpawnAttributes"\t\t"0"\n\t}\n'
    return s

parts = [
    area(9001, -3055, -3022, -204, -188, 376.031, {"East": [283], "West": [9002]}),
    area(9002, -3141, -3055, -204, -188, 384.031, {"East": [9001], "North": [9003]}),
    area(9003, -3141, -3055, -220, -204, 392.031, {"South": [9002], "North": [9004]}),
    area(9004, -3141, -3055, -236, -220, 400.031, {"South": [9003], "North": [9005]}),
    area(9005, -3141, -3055, -335, -236, 400.031, {"South": [9004]}),
]
out = '"Selected Nav Areas"\n{\n\t"Version"\t\t"1"\n' + "".join(parts) + "}\n"
DST.write_text(out, encoding="utf-8")
print("BYTES", DST.stat().st_size, "PATH", DST)

