# -*- coding: utf-8 -*-
"""R259：按正式实体几何生成 3 个手工 NAV 面。

实体事实（正式 VMF / 正式 BSP 均未改）：
- 北踏步：x -3141..-3055 / y -236..-224 / 顶面 z388
- 主台：  x -3141..-3055 / y -335..-236 / 顶面 z400
- 屋顶地面：area 283，西缘 x=-3025，z376.031

因此只建 3 个 NAV 面：
10650 地面连接面 z376.031（33 宽，西侧与踏步同宽）
10651 北踏步面 z388.031（12 深，和实体踏步完全重合）
10652 主台面 z400.031（99 深，和实体主台完全重合）
"""
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
DST = ROOT / "reports" / "r259_manual_3areas.txt"


def area(aid: int, x0: float, x1: float, y0: float, y1: float, z: float, conns: dict) -> str:
    """生成一个 nav_merge_mesh 可读的 NAV 面。"""
    def corner(tag: str, x: float, y: float) -> str:
        return (
            f'\t\t"{tag}"\n\t\t{{\n'
            f'\t\t\t"x"\t\t"{x:.6f}"\n'
            f'\t\t\t"y"\t\t"{y:.6f}"\n'
            f'\t\t\t"z"\t\t"{z:.6f}"\n'
            f'\t\t}}\n'
        )

    text = f'\n\t"{aid}"\n\t{{\n'
    text += corner("NorthWest", x0, y0)
    text += corner("NorthEast", x1, y0)
    text += corner("SouthWest", x0, y1)
    text += corner("SouthEast", x1, y1)
    for side, ids in conns.items():
        text += f'\t\t"{side}"\n\t\t{{\n'
        for index, value in enumerate(ids):
            text += f'\t\t\t"{index}"\t\t"{value}"\n'
        text += "\t\t}\n"
    text += '\t\t"Attributes"\t\t"0"\n\t\t"SpawnAttributes"\t\t"0"\n\t}\n'
    return text


parts = [
    # 地面连接面：与 area 283 西缘重叠 3 单位，东侧连 283；西侧连踏步。
    area(10650, -3055, -3022, -236, -224, 376.031, {"East": [283], "West": [10651]}),
    # 北踏步：与实体踏步 x/y 完全重合，顶面 z388；北侧（y 减小）连主台。
    area(10651, -3141, -3055, -236, -224, 388.031, {"East": [10650], "North": [10652]}),
    # 主台：与实体主台完全重合，顶面 z400；南侧（y 增大）连踏步。
    area(10652, -3141, -3055, -335, -236, 400.031, {"South": [10651]}),
]
out = '"Selected Nav Areas"\n{\n\t"Version"\t\t"1"\n' + "".join(parts) + "}\n"
DST.write_text(out, encoding="utf-8")
print("BYTES", DST.stat().st_size, "PATH", DST)
