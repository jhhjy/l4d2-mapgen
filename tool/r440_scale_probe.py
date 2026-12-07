# -*- coding: utf-8 -*-
"""r440_scale_probe.py —— uniformscale / modelscale 死键定性探针图生成器

背景（R440）：
    15 张地图的 VMF 里存在大量 `uniformscale` / `modelscale` 键。R436 的源码
    检索只找到 `scalevalue` 一个键（baseanimating.cpp:135），FGD 里也没有这两个
    键。为了拿到「引擎实际行为」的实测证据，本脚本生成一张最小探针图：

        - 同一房间里并排放 4 个 prop_static（vending_machine01）
        - 后方再放 3 个 prop_dynamic（bench001）
        - 每个模型只有一个变量不同：无键 / uniformscale 3 / modelscale 3 /
          uniformscale 0.35

    进游戏后一张截图即可判定：若某个模型明显放大 3 倍，说明键有效；若 7 个
    模型尺寸完全一致，说明两个键都是死键（与源码结论一致）。

用法：
    python tool/r440_scale_probe.py
    # 输出 D:\\L4D2_Work\\R440_probe\\r440_scale_probe.vmf
"""

from pathlib import Path

# ---------------------------------------------------------------------------
# 房间尺寸（单位：Hammer unit）。所有坐标都以「内壁」为准，墙体往外长 16u。
# ---------------------------------------------------------------------------
X0, X1 = -320, 560      # 东西向内壁
Y0, Y1 = -300, 300      # 南北向内壁
Z0, Z1 = 0, 320         # 地面与天花板内表面
T = 16                  # 墙体/楼板厚度

# 材质全部取自现役 metro c1 里出现次数最多的 stock 材质，保证能解析
MAT_FLOOR = "concrete/concrete_floor_01"
MAT_WALL = "concrete/cinderwall02"
MAT_CEIL = "metal/ceiling_white01"

# 模型：静态用自动售货机（高约 72u，放大 3 倍非常显眼），动态用长椅
MDL_STATIC = "models/props_office/vending_machine01.mdl"
MDL_DYNAMIC = "models/props_urban/bench001.mdl"

# 实体/笔刷 id 分配器（VMF 要求每个 solid / side / entity 有唯一 id）
_next_id = [1]


def nid():
    """返回下一个可用 id。"""
    v = _next_id[0]
    _next_id[0] += 1
    return v


def box(x0, x1, y0, y1, z0, z1, mat):
    """按 Source 的 6 面顺序生成一个长方体笔刷（平面点位顺序照抄现役 VMF）。"""
    sid = nid()
    planes = [
        # 下表面（z0）
        (x0, y0, z0, x1, y0, z0, x1, y1, z0),
        # 上表面（z1）
        (x0, y1, z1, x1, y1, z1, x1, y0, z1),
        # 侧面 y1
        (x0, y1, z0, x1, y1, z0, x1, y1, z1),
        # 侧面 y0
        (x1, y0, z0, x0, y0, z0, x0, y0, z1),
        # 侧面 x1
        (x1, y1, z0, x1, y0, z0, x1, y0, z1),
        # 侧面 x0（点位顺序照抄现役 VMF：y1→y0→y0，反序会让法线朝内）
        (x0, y1, z1, x0, y0, z1, x0, y0, z0),
    ]
    out = ["\tsolid", "\t{"]
    out.append(f'\t\t"id" "{sid}"')
    for p in planes:
        out.append("\t\tside")
        out.append("\t\t{")
        out.append(f'\t\t\t"id" "{nid()}"')
        out.append('\t\t\t"plane" "(%d %d %d) (%d %d %d) (%d %d %d)"' % p)
        out.append(f'\t\t\t"material" "{mat}"')
        # u/v 轴与缩放照抄现役 VMF 的默认写法
        out.append('\t\t\t"uaxis" "[1 0 0 0] 0.25"')
        out.append('\t\t\t"vaxis" "[0 -1 0 0] 0.25"')
        out.append('\t\t\t"rotation" "0"')
        out.append('\t\t\t"lightmapscale" "16"')
        out.append('\t\t\t"smoothing_groups" "0"')
        out.append("\t\t}")
    out.append('\t\teditor')
    out.append('\t\t{')
    out.append('\t\t\t"color" "0 180 0"')
    out.append('\t\t\t"visgroupshown" "1"')
    out.append('\t\t\t"visgroupautoshown" "1"')
    out.append("\t\t}")
    out.append("\t}")
    return "\n".join(out)


def entity(classname, origin, **kv):
    """生成一个点实体；kv 按需追加（顺序固定，便于 diff）。"""
    out = ["\tentity", "\t{", f'\t\t"id" "{nid()}"', f'\t\t"classname" "{classname}"']
    for k, v in kv.items():
        out.append(f'\t\t"{k}" "{v}"')
    out.append(f'\t\t"origin" "{origin}"')
    out.append('\t\teditor')
    out.append('\t\t{')
    out.append('\t\t\t"color" "220 30 220"')
    out.append('\t\t\t"visgroupshown" "1"')
    out.append('\t\t\t"visgroupautoshown" "1"')
    out.append("\t\t}")
    out.append("\t}")
    return "\n".join(out)


def build():
    parts = []
    parts.append(
        "versioninfo\n{\n"
        '\t"editorversion" "400"\n'
        '\t"editorbuild" "5304"\n'
        '\t"mapversion" "1"\n'
        '\t"formatversion" "100"\n'
        '\t"prefab" "0"\n}'
    )
    parts.append("visgroups\n{\n}")
    parts.append(
        "viewsettings\n{\n"
        '\t"bSnapToGrid" "1"\n'
        '\t"bShowGrid" "1"\n'
        '\t"bShowLogicalGrid" "0"\n'
        '\t"nGridSpacing" "64"\n'
        '\t"bShow3DGrid" "0"\n}'
    )

    # ---------------- world：房间六面 ----------------
    solids = [
        box(X0 - T, X1 + T, Y0 - T, Y1 + T, Z0 - T, Z0, MAT_FLOOR),   # 地面
        box(X0 - T, X1 + T, Y0 - T, Y1 + T, Z1, Z1 + T, MAT_CEIL),    # 天花板
        box(X0 - T, X0, Y0 - T, Y1 + T, Z0, Z1, MAT_WALL),            # 西墙
        box(X1, X1 + T, Y0 - T, Y1 + T, Z0, Z1, MAT_WALL),            # 东墙
        box(X0, X1, Y0 - T, Y0, Z0, Z1, MAT_WALL),                    # 南墙
        box(X0, X1, Y1, Y1 + T, Z0, Z1, MAT_WALL),                    # 北墙
    ]
    world = ['world', '{', f'\t"id" "{nid()}"', '\t"classname" "worldspawn"',
             '\t"mapversion" "1"', '\t"skyname" "sky_l4d_rural02_ldr"']
    world += solids
    world += ['\teditor', '\t{', '\t\t"color" "255 255 255"', '\t}', '}']
    parts.append("\n".join(world))

    ents = []

    # ---------------- 静态对照组（x=140，从左到右四个）----------------
    # 注意：顺序固定为 无键 / uniformscale 3 / modelscale 3 / uniformscale 0.35
    static_y = [-180, -60, 60, 180]
    ents.append(entity("prop_static", f"140 {static_y[0]} 0",
                       model=MDL_STATIC, targetname="p_static_none"))
    ents.append(entity("prop_static", f"140 {static_y[1]} 0",
                       model=MDL_STATIC, targetname="p_static_uniform3",
                       uniformscale="3"))
    ents.append(entity("prop_static", f"140 {static_y[2]} 0",
                       model=MDL_STATIC, targetname="p_static_model3",
                       modelscale="3"))
    ents.append(entity("prop_static", f"140 {static_y[3]} 0",
                       model=MDL_STATIC, targetname="p_static_uniform03",
                       uniformscale="0.35"))

    # ---------------- 动态对照组（x=380，三个）----------------
    dynamic_y = [-120, 0, 120]
    ents.append(entity("prop_dynamic", f"380 {dynamic_y[0]} 0",
                       model=MDL_DYNAMIC, targetname="p_dyn_none", solid="6"))
    ents.append(entity("prop_dynamic", f"380 {dynamic_y[1]} 0",
                       model=MDL_DYNAMIC, targetname="p_dyn_model3",
                       modelscale="3", solid="6"))
    ents.append(entity("prop_dynamic", f"380 {dynamic_y[2]} 0",
                       model=MDL_DYNAMIC, targetname="p_dyn_uniform3",
                       uniformscale="3", solid="6"))

    # ---------------- 出生点与灯光 ----------------
    # 出生点朝 +x（yaw 0），一眼能看全两排模型
    ents.append(entity("info_player_start", f"-260 0 32", angles="0 0 0"))
    ents.append(entity("light", "0 0 300", _light="255 255 255 320",
                       _distance="1200", _quadratic="1"))
    ents.append(entity("light", "220 -160 260", _light="190 210 255 200",
                       _distance="900", _quadratic="1"))
    ents.append(entity("light", "220 160 260", _light="255 235 205 200",
                       _distance="900", _quadratic="1"))
    # 探针用 VScript：把 7 个模型的运行时缩放值打进 console.log（失败不致命）
    ents.append(entity("logic_script", "0 0 64",
                       targetname="r440_script", vscripts="r440_scale_probe"))

    # ---------------- 收尾 ----------------
    parts.append("cameras\n{\n" '\t"activecamera" "-1"\n}')
    parts.append("cordons\n{\n" '\t"active" "0"\n}')
    parts.extend(ents)
    return "\n".join(parts) + "\n"


if __name__ == "__main__":
    out_dir = Path(r"D:\L4D2_Work\R440_probe")
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / "r440_scale_probe.vmf"
    text = build()
    # VMF 统一 CRLF（与现役 15 图一致），避免 vbsp 在混合行尾上出怪问题
    with open(out, "w", encoding="utf-8", newline="\r\n") as f:
        f.write(text)
    print("wrote", out, out.stat().st_size, "B")
