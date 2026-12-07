# -*- coding: utf-8 -*-
"""
r437_vmf_hygiene.py —— 对现役 VMF 做“引擎语义清洗”，消灭从未生效的实体/键

依据（R436 通读 + FGD 校验）：
  - weapon_ammo：引擎只注册了 weapon_ammo_spawn（itemweaponspawn.cpp:1410），
    旧类名会被静默丢弃 → 改成正确类。
  - nav_mark_walkable：不是实体类，是控制台命令（nav_mesh.cpp:2572 注册
    ConCommand），写成点实体永远不生成导航种子 → 整块删除。
  - fadedist：引擎/FGD 全仓都没有这个键（prop_static_base 用的是
    fademaxdist/fademindist）→ 键名改成 fademaxdist。
  - env_fog_controller：fogenable2→fogenable、nearz→fogstart、
    maxdistance→farz（fogcontroller.cpp:58-68 只解析这些键）。
  - shadow_control：maxdistance→distance。
  - env_sun：suncolor→rendercolor。
  - camera 是 Hammer 编辑器相机（doc.opts.activeCamera 引用），不是游戏实体，
    保留不动，只在校验器里标为 editor-only。

用法：
  python r437_vmf_hygiene.py --apply      # 备份后原地清洗
  python r437_vmf_hygiene.py --check      # 只统计不写盘
"""
import argparse
import json
import os
import re
import shutil

ROOT = r"C:\Users\<user>\Documents\agent-workspace\default-workspace"
MAPS = os.path.join(ROOT, "maps")
CHECK_JSON = os.path.join(ROOT, "reports", "r436_map_entity_check.json")
BACKUP = r"D:\L4D2_Work\R437_vmf_backup"
OUT_JSON = os.path.join(ROOT, "reports", "r437_vmf_hygiene.json")

KEYMAP = {
    "env_fog_controller": {"fogenable2": "fogenable", "nearz": "fogstart", "maxdistance": "farz"},
    "shadow_control": {"maxdistance": "distance"},
    "env_sun": {"suncolor": "rendercolor"},
}
CLS_RENAME = {"weapon_ammo": "weapon_ammo_spawn"}
DROP_CLS = {"nav_mark_walkable"}


def brace_delta(line):
    """统计引号外的花括号净增量，避免把键值里的 { 当成块边界。"""
    in_q = False
    d = 0
    for c in line:
        if c == '"':
            in_q = not in_q
        elif not in_q:
            if c == '{':
                d += 1
            elif c == '}':
                d -= 1
    return d


def split_blocks(lines):
    """返回顶层块的 (start, end, classname)；end 为闭括号行号（含）。

    【R438 修正】VMF 的实体结构是两行：`entity` 关键字 + `{`。
    旧实现只从 `{` 开始删，删完整类实体后会留下孤立的 `entity` 关键字；
    VBSP 遇到连续 `entity` 会解析错乱（metro c2 实测崩溃）。
    因此块的 start 必须把紧邻的 `entity` 行一起纳入。
    """
    blocks = []
    i = 0
    n = len(lines)
    while i < n:
        if lines[i].strip() == "{":
            depth = 0
            j = i
            while j < n:
                depth += brace_delta(lines[j])
                if depth == 0:
                    break
                j += 1
            if j >= n:
                raise RuntimeError("VMF 大括号不配对，起始行 %d" % (i + 1))
            start = i - 1 if i > 0 and lines[i - 1].strip() == "entity" else i
            block = "".join(lines[start:j + 1])
            m = re.search(r'^\s*"classname"\s+"([^"]+)"', block, re.M)
            blocks.append((start, j, m.group(1) if m else ""))
            i = j + 1
        else:
            i += 1
    return blocks


def rename_key(line, old, new):
    """只改行首键名，保留缩进、分隔空白和值。返回 (新行, 是否命中)。"""
    pat = re.compile(r'^(\s*)"%s"(\s+)' % re.escape(old))
    if pat.match(line):
        return pat.sub(lambda m: m.group(1) + '"' + new + '"' + m.group(2), line, count=1), True
    return line, False


def process(path, apply, strip_scale=False):
    with open(path, "rb") as f:
        raw = f.read()
    text = raw.decode("utf-8")
    lines = text.splitlines(keepends=True)
    stats = {"weapon_ammo": 0, "nav_mark_walkable": 0, "fadedist": 0,
             "fog": 0, "shadow": 0, "sun": 0, "conflict_drop": 0, "scale": 0,
             "before_ents": 0, "after_ents": 0}

    blocks = split_blocks(lines)
    stats["before_ents"] = sum(1 for b in blocks if b[2])

    # 1) 删除整类非法实体（倒序删，避免行号错位）
    drop = [(s, e, cls) for (s, e, cls) in blocks if cls in DROP_CLS]
    for s, e, cls in sorted(drop, reverse=True):
        del lines[s:e + 1]
        stats[cls] += 1

    # 2) 重新分块后做类名/键名替换
    # 【R438 修正】目标键已存在时只能删除旧键，不能再改名：
    #   旧实现把 shadow 的 maxdistance 改成 distance，而实体里本来就有 distance，
    #   结果同一实体出现两个 distance（后者 3000 覆盖前者 120）；
    #   雾的 fogenable2 改成 fogenable 后也与既有 fogenable 重复，后者 0 直接把雾关掉。
    #   现在统一规则：目标键存在 → 删除旧键（保留引擎本来就在用的值）；不存在 → 改名。
    #   倒序遍历块，块内删除行不会影响尚未处理的更前面的块边界。
    blocks = split_blocks(lines)
    stats["after_ents"] = sum(1 for b in blocks if b[2])
    key_counter = {"env_fog_controller": "fog", "shadow_control": "shadow", "env_sun": "sun"}

    for s, e, cls in reversed(blocks):
        if not cls:
            continue

        # 先收集块内所有键行（后续只做行号集合运算，边删边扫会错位）
        key_lines = {}
        for k in range(s, e + 1):
            m = re.match(r'^\s*"([^"]+)"\s+', lines[k])
            if m:
                key_lines.setdefault(m.group(1), []).append(k)

        # 类名替换（只动 classname 这一行）
        if cls in CLS_RENAME:
            for k in key_lines.get("classname", []):
                m = re.match(r'^(\s*"classname"\s+")%s(")' % re.escape(cls), lines[k])
                if m:
                    lines[k] = m.group(1) + CLS_RENAME[cls] + m.group(2) + lines[k][m.end():]
                    stats["weapon_ammo"] += 1
                    break

        renames = []   # (行号, 旧键, 新键)
        deletes = []   # 待删行号

        def plan_key(old, new):
            """规划一个旧键：目标键已存在则删旧键，否则首行改名、余行删除。"""
            idxs = key_lines.get(old, [])
            if not idxs:
                return 0
            if key_lines.get(new):
                deletes.extend(idxs)
                stats["conflict_drop"] += len(idxs)
            else:
                renames.append((idxs[0], old, new))
                deletes.extend(idxs[1:])
            return len(idxs)

        # 全实体通用：fadedist 在任何类里都不是合法键，fademaxdist 才是
        stats["fadedist"] += plan_key("fadedist", "fademaxdist")

        # 目标键替换
        for old, new in KEYMAP.get(cls, {}).items():
            stats[key_counter.get(cls, "fog")] += plan_key(old, new)

        # 【R441 新增】scale 死键清除（默认关闭，需 --scale 打开）
        # 依据 R440 的四条证据：源码 0 字面量（只剩 "scalevalue"）、FGD 0 命中、
        # 运行时 m_flModelScale 全 = 1、同机位 A/B 四台静态模型高度差 0 px。
        # 两个键不改变任何渲染，删除只减小实体块体积；做成开关，避免默认行为突变。
        if strip_scale:
            for old in ("uniformscale", "modelscale"):
                idxs = key_lines.get(old, [])
                if idxs:
                    deletes.extend(idxs)
                    stats["scale"] += len(idxs)

        # 先改名（行号未变），再从大到小删行
        for k, old, new in renames:
            lines[k], _ = rename_key(lines[k], old, new)
        for k in sorted(deletes, reverse=True):
            del lines[k]

    out = "".join(lines)
    if apply:
        os.makedirs(BACKUP, exist_ok=True)
        shutil.copy2(path, os.path.join(BACKUP, os.path.basename(path)))
        with open(path, "wb") as f:
            f.write(out.encode("utf-8"))
    return stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true", help="备份后原地写回")
    ap.add_argument("--check", action="store_true", help="只统计")
    ap.add_argument("--scale", action="store_true",
                    help="删除 uniformscale / modelscale（R440 已证死键；默认不删）")
    ap.add_argument("--out", default="", help="报告输出路径；默认覆盖 reports\\r437_vmf_hygiene.json")
    ap.add_argument("--vmf", action="append", default=[], help="指定 VMF；默认用 R436 的 16 张清单")
    a = ap.parse_args()

    files = a.vmf[:]
    if not files:
        files = [f["vmf"] for f in json.load(open(CHECK_JSON, encoding="utf-8"))["files"]]

    report = {"mode": "apply" if a.apply else "check", "strip_scale": bool(a.scale),
              "files": [], "totals": {}}
    totals = {k: 0 for k in ("weapon_ammo", "nav_mark_walkable", "fadedist", "fog", "shadow", "sun", "scale")}
    for p in files:
        st = process(p, a.apply, strip_scale=a.scale)
        for k in totals:
            totals[k] += st[k]
        report["files"].append({"vmf": p, "stats": st})
        print("%-32s 弹药改名=%d 删种子=%d fadedist=%d 雾=%d 影子=%d 太阳=%d 缩放键=%d 实体 %d→%d" % (
            os.path.basename(p), st["weapon_ammo"], st["nav_mark_walkable"], st["fadedist"],
            st["fog"], st["shadow"], st["sun"], st["scale"], st["before_ents"], st["after_ents"]))
    report["totals"] = totals
    out_json = a.out or OUT_JSON
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print("合计：", totals)
    print("写报告：", out_json)


if __name__ == "__main__":
    main()
