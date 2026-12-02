#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
BSP 二进制探针 v2 —— 直接读 Source 引擎 .bsp 的 lump 表与实体块，不做反编译。

为什么要做这个：
  DSH 上一轮是从反编译出来的 VMF 统计 brush/灯/props，反编译本身有损（会丢实体、
  丢细节、把 func_detail 合并掉），而且拿不到面数/顶点/平面的真实值。
  .bsp 是编译产物，lump 目录里就写着每类数据的真实字节数，是"这张图到底多大"
  最权威的口径。

输出：
  1) 64 个 lump 的 offset/length（原始规模，最可信，不依赖对元素大小的猜测）
  2) 依据已知结构大小推算的计数（planes/texdata/faces/leaves/nodes/models），
     并用"能否整除"作为自查——整除才认，不整除就标记为不确定
  3) 实体块（ENTITIES lump 是纯文本，直接正则统计 classname）
  4) 玩法关键实体单列：panic / tank / checkpoint / 起点 / 补给 / trigger

用法：
  python _bsp_probe.py <bsp 路径> [--json 输出.json]
  python _bsp_probe.py --dir <目录> [--json 输出.json]    # 批量
"""
import json
import os
import re
import struct
import sys

# Source 引擎 BSP 头部结构（这里踩过两次坑，都记下来免得再犯）：
#
# 坑一：lump 表起点随版本变。
#   v20 及更早： "VBSP"(4) + version(4)                         + 表
#   v21（L4D2 就是 21）："VBSP"(4) + version(4) + mapRevision(4) + 表
#   → 写死起点 8 会把 (version, mapRevision) 当成第一项，全体错位。
#
# 坑二：lump 表项是 16 字节，不是 8 字节。
#   真实结构： struct lump_t { int fileofs; int filelen; int version; char fourCC[4]; }
#   → 按 8 字节步进时，每个真实项后面紧跟它自己的 version 和 fourCC，
#     于是"读到"的下一项恰好是 (0,0) 或 (0, fourCC)，表现为奇数项全为 0、
#     面数/平面/顶点全查不到，而第一项 ENTITIES 却正常——极具迷惑性。
#
# 实测确认：base=12 + stride=16 时各 lump 的 offset/length 才全部自洽。
LUMP_COUNT = 64
LUMP_STRIDE = 16

# lump 编号 → 名称。只列我们会用到的，其余照编号输出原始值。
LUMP_NAMES = {
    0: "ENTITIES",
    1: "PLANES",
    2: "TEXDATA",
    3: "VERTEX",
    4: "VISIBILITY",
    5: "NODES",
    6: "TEXINFO",
    7: "FACES",
    8: "LIGHTING",
    9: "OCCLUSION",
    10: "LEAVES",
    11: "FACEBRUSH",
    12: "EDGES",
    13: "SURFEDGES",
    14: "MODELS",
    15: "WORLDLIGHTS",
    16: "LEAVEBRUSH",
    17: "LEAVEFACES",
    18: "LEAVEBSP",
    19: "BRUSHSIDES",
    20: "AREAS",
    21: "AREAPORTALS",
    22: "PORTALS",
    23: "CLUSTERS",
    24: "PORTALVERTS",
    25: "CLUSTERPORTALS",
    26: "DISPVERT",
    27: "DISPINFO",
    28: "PHYSICS",
    29: "PHYSICSDISP",
    30: "VERTEXNORMALS",
    31: "VERTEXNORMALINDICES",
    32: "DISPVERTINDICES",
    33: "DISPLIGHTMAPSAMPLE",
    34: "GAMELUMP",
    35: "LEAFAMBSP",
    36: "LEAFAMBRUSH",
    37: "LEAFAMBPORTALS",
    38: "LEAFAMBCLUSTERS",
    39: "LEAFAMBVERTS",
    40: "LEAFAMBCLUSTERPORTALS",
    41: "LEAFWATERBSP",
    42: "LEAFWATERBRUSH",
    43: "LEAFWATERPORTALS",
    44: "LEAFWATERCLUSTERS",
    45: "LEAFWATERVERTS",
    46: "LEAFWATERCLUSTERPORTALS",
    47: "LEAFWATERINFO",
    48: "LEAFBSP",
    49: "LEAFBRUSH",
    50: "LEAFPORTALS",
    51: "LEAFCLUSTERS",
    52: "LEAFVERTS",
    53: "LEAFCLUSTERPORTALS",
    54: "UMBRELLA",
    55: "LEAFAMBVERTEXNORMALS",
    56: "DISPMULTIBLEND",
    57: "PROPLIST",
    58: "CUBEMAPS",
}

# 每个元素的字节数（Source BSP 惯例）。这些值用于推算计数，
# 凡是整除不上的都标 uncertain，绝不硬报一个看起来像真的数。
# 有多个候选的（如 VERTEX 的 36/32）挨个试，能整除就采用，都不行才标 ?，
# 因为不同编译时期、不同分支的顶点结构体大小并不统一。
ELEM_SIZES = {
    "PLANES": (20,),
    "TEXDATA": (32,),
    "VERTEX": (36, 32),
    "NODES": (32,),
    "TEXINFO": (72,),
    "FACES": (56,),
    "LEAVES": (32,),
    "MODELS": (48,),
    "BRUSHSIDES": (8,),
    "AREAS": (8,),
    "AREAPORTALS": (12,),
    "EDGES": (4,),
    "SURFEDGES": (4,),
    "DISPINFO": (204,),
    "CUBEMAPS": (16,),
}

# 玩法关键实体：直接按 classname 归类统计。
# 这些是判断"这张图是不是有正经战役节奏"的核心指标。
GAMEPLAY_KEYS = {
    "info_player_start": "玩家起点",
    "info_player_checkpoint": "检查点",
    "info_zombie_spawn": "僵尸刷新点",
    "weapon_spawn": "武器补给",
    "weapon_first_aid_kit_spawn": "医疗包",
    "weapon_pain_pills_spawn": "止痛药",
    "weapon_pistol_spawn": "手枪补给",
    "weapon_ammo_spawn": "弹药",
    "weapon_grenade_launcher_spawn": "榴弹",
    "prop_minigun": "机枪",
    "info_director": "AI 导演",
    "point_template": "模板",
    "env_soundscape": "声景",
    "func_elevator": "电梯",
    "func_button": "按钮",
    "prop_door_rotating": "旋转门",
    "func_door": "滑门",
    "func_breakable": "可破物",
    "trigger_once": "一次性触发",
    "trigger_multiple": "多次触发",
    "trigger_hurt": "伤害区",
    "logic_relay": "逻辑中继",
    "logic_auto": "自动逻辑",
    "game_end": "结束机关",
    "point_servercommand": "服务器命令",
    "env_fade": "渐黑",
    "env_shake": "震屏",
    "prop_dynamic": "动态道具",
    "prop_static": "静态道具",
    "prop_physics": "物理道具",
    "light": "点光源",
    "light_spot": "聚光灯",
    "func_detail": "细节刷",
    "func_brush": "功能刷",
}

# 僵尸潮 / 坦克 / panic 相关：这三类是 L4D2 战役节奏的骨架。
HORDE_TOKENS = ("director", "PanicEvent", "SpawnZombie", "Tank", "horde")


def read_lump_table(data):
    """读 64 项 lump 表，返回 (版本, [(编号, 名称, offset, length)])。"""
    if data[0:4] != b"VBSP":
        raise ValueError("魔数不是 VBSP，可能不是 Source BSP")
    version = struct.unpack_from("<i", data, 4)[0]
    # v21 多了 mapRevision 字段，表起点要往后挪 4 字节
    base = 12 if version >= 21 else 8
    if len(data) < base + LUMP_COUNT * LUMP_STRIDE:
        raise ValueError("文件太短，lump 表不完整")
    lumps = []
    for i in range(LUMP_COUNT):
        off = base + i * LUMP_STRIDE   # 每项 16 字节：fileofs/filelen/version/fourCC
        o, ln = struct.unpack_from("<ii", data, off)
        lumps.append((i, LUMP_NAMES.get(i, f"LUMP_{i}"), o, ln))
    return version, lumps


def parse_entities(data, lumps):
    """ENTITIES lump 是纯文本（一堆 { "classname" "xxx" ... }），直接正则统计。"""
    ents = next((l for l in lumps if l[1] == "ENTITIES"), None)
    if not ents or ents[3] <= 0:
        return {}, "", {}
    raw = data[ents[2]: ents[2] + ents[3]]
    text = raw.split(b"\x00")[0].decode("utf-8", errors="replace")

    counts = {}
    for m in re.finditer(r'"classname"\s+"([^"]+)"', text):
        counts[m.group(1)] = counts.get(m.group(1), 0) + 1

    # 统计模型引用次数，用来判断这张图是"模型驱动"还是"刷子驱动"
    models = {}
    for m in re.finditer(r'"model"\s+"(models/[^"]+)"', text):
        models[m.group(1)] = models.get(m.group(1), 0) + 1

    # 找僵尸潮/坦克/panic 的输出连接，看这张图有没有手动编排的战斗节奏
    horde_lines = [ln.strip() for ln in text.splitlines() if any(t in ln for t in HORDE_TOKENS)]
    return counts, text, {"models": models, "hordeConnections": len(horde_lines)}


def probe(path):
    with open(path, "rb") as f:
        data = f.read()
    version, lumps = read_lump_table(data)

    # 先按原始字节量排序，规模一目了然
    table = []
    for i, name, o, ln in lumps:
        if ln <= 0:
            continue
        row = {"lump": i, "name": name, "bytes": ln}
        # 能整除才给计数，否则标不确定；多候选的挨个试
        for sz in ELEM_SIZES.get(name, ()):
            if ln % sz == 0:
                row["count"] = ln // sz
                break
        else:
            if name in ELEM_SIZES:
                row["count"] = None
                row["note"] = "元素大小不整除，拒绝报数"
        table.append(row)

    counts, ent_text, extra = parse_entities(data, lumps)

    # 玩法关键实体按中文名归类，没出现的就不列
    gameplay = {}
    for cls, label in GAMEPLAY_KEYS.items():
        n = counts.get(cls)
        if n:
            gameplay[label] = n

    top_models = sorted(extra["models"].items(), key=lambda kv: -kv[1])[:15]
    # 唯一模型路径总数要单独留一个字段：之前只用 top15 的长度当"模型种类"，
    # 那是截断后的值，会低估真实多样性，不能拿来做基线对照。
    unique_models = len(extra["models"])

    # 道具实体总数（prop_static / prop_physics / prop_dynamic 等一网打尽），
    # 这是判断场景"装点密度"的正确口径；MODELS lump 记的是 brush model，不是道具。
    prop_total = sum(v for k, v in counts.items() if k.startswith("prop_"))

    return {
        "file": os.path.basename(path),
        "path": path,
        "sizeBytes": len(data),
        "bspVersion": version,
        "entityCount": sum(counts.values()),
        "classnameCounts": counts,
        "gameplay": gameplay,
        "hordeConnectionLines": extra["hordeConnections"],
        "uniqueModels": unique_models,
        "propTotal": prop_total,
        "topModels": top_models,
        "lumps": table,
    }


def fmt_md(results, title):
    """把结果写成 Markdown 对照表 + 明细。"""
    lines = [f"# {title}", "", f"共 {len(results)} 张图。", ""]

    # 读法说明：不写清楚这几条，表格里的 0 会被误读成"这张图没有僵尸"
    lines.append("## 零、怎么读这张表（三条须知）")
    lines.append("")
    lines.append("1. **僵尸刷新点列几乎全是 0，不代表图上没有僵尸。** L4D2 的 AI 出生位置")
    lines.append("   主要由 **nav 网格** 决定，实体里的 `info_zombie_spawn` 只是部分图用的补充手法。")
    lines.append("   所以这一列低是正常的，真正的密度要读 .nav，不是读实体块。")
    lines.append("2. **检查点列全 0 同理。** 战役检查点由章节边界与 `func_checkpoint` 决定，")
    lines.append("   而且每关通常单独一个 BSP，检查点在关与关之间，不落在本关实体里。")
    lines.append("3. **面数 / 平面数来自 lump 字节量除以固定结构体大小**，整除校验通过才填数，")
    lines.append("   不通过一律标 `?`。**道具数**是实体块里所有 `prop_*` 的总和，")
    lines.append("   **唯一模型**是不重复的模型路径数——这两列才反映场景装点密度。")
    lines.append("   注意 `MODELS` lump 记的是 brush model（世界刷 + func_brush），**不是道具模型**，别混。")
    lines.append("")

    # 主表：规模与玩法密度
    lines.append("## 一、规模与玩法密度总表")
    lines.append("")
    lines.append("| 地图 | BSP 大小 | 实体 | 面数 | 平面 | 道具 | 唯一模型 | 光源 | panic/潮 |")
    lines.append("|---|---|---|---|---|---|---|---|---|")
    for r in results:
        def cnt(name):
            for l in r["lumps"]:
                if l["name"] == name:
                    return l.get("count") if l.get("count") is not None else "?"
            return 0
        lights = r["classnameCounts"].get("light", 0) + r["classnameCounts"].get("light_spot", 0)
        lines.append(
            f"| {r['file']} | {r['sizeBytes']/1048576:.1f} MB | {r['entityCount']} | "
            f"{cnt('FACES')} | {cnt('PLANES')} | {r['propTotal']} | {r['uniqueModels']} | "
            f"{lights} | {r['hordeConnectionLines']} |"
        )

    # 每张图的实体分布 top
    lines.append("")
    lines.append("## 二、各图实体分布（前 12）")
    for r in results:
        lines.append("")
        lines.append(f"### {r['file']}")
        lines.append(f"- BSP 版本 {r['bspVersion']}，实体 {r['entityCount']} 个")
        top = sorted(r["classnameCounts"].items(), key=lambda kv: -kv[1])[:12]
        for cls, n in top:
            label = GAMEPLAY_KEYS.get(cls, "")
            lines.append(f"- `{cls}` × {n}" + (f"（{label}）" if label else ""))
        if r["topModels"]:
            lines.append("- 高频模型：")
            for m, n in r["topModels"][:8]:
                lines.append(f"  - {n} × `{m}`")

    # lump 明细：只对最大那张图展开，避免文档过长
    if results:
        biggest = max(results, key=lambda r: r["sizeBytes"])
        lines.append("")
        lines.append(f"## 三、lump 字节量明细（最大图 {biggest['file']}）")
        lines.append("")
        lines.append("| lump | 名称 | 字节 | 计数 | 备注 |")
        lines.append("|---|---|---|---|---|")
        for l in sorted(biggest["lumps"], key=lambda x: -x["bytes"])[:20]:
            lines.append(
                f"| {l['lump']} | {l['name']} | {l['bytes']:,} | "
                f"{l.get('count') if l.get('count') is not None else '-'} | {l.get('note','')} |"
            )
    return "\n".join(lines)


def main():
    args = sys.argv[1:]
    if not args:
        print("用法: python _bsp_probe.py <bsp> | --dir <目录> [--json out.json]")
        return 1

    want_json = None
    if "--json" in args:
        i = args.index("--json")
        want_json = args[i + 1]
        args = args[:i] + args[i + 2:]

    targets = []
    if args[0] == "--dir":
        root = args[1]
        for dp, _, fns in os.walk(root):
            for fn in fns:
                if fn.lower().endswith(".bsp"):
                    targets.append(os.path.join(dp, fn))
    else:
        targets = [args[0]]

    results = []
    for t in targets:
        try:
            results.append(probe(t))
            print(f"[OK] {os.path.basename(t)}")
        except Exception as e:
            print(f"[FAIL] {os.path.basename(t)}: {e}")

    if want_json:
        with open(want_json, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=1)
        print(f"JSON -> {want_json}")

    md = fmt_md(results, "三方图 BSP 二进制解析")
    md_path = (want_json.replace(".json", ".md") if want_json else "bsp-probe.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(md)
    print(f"Markdown -> {md_path}")
    print(md[:2500])
    return 0


if __name__ == "__main__":
    sys.exit(main())
