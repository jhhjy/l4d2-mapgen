# -*- coding: utf-8 -*-
"""
r436_fgd_catalog.py —— 解析 FGD 实体定义 + 校验工程 VMF 的实体/键值合法性

为什么做这个：
  源码仓库里没有 .fgd，Hammer 的权威实体定义在游戏安装目录 bin 下。
  把 FGD 解析成 JSON 后，生成器每产出一张 VMF 都能离线自检：
    - 用了不存在的 classname（引擎会静默丢弃或报 "classname not found"）
    - 用了实体不认识的 key（键名拼错，值被忽略，排查极费时）

输出：
  reports/r436_fgd_catalog.json     实体目录（含继承链、键、spawnflags、input/output）
  reports/r436_map_entity_check.json 每张 VMF 的检查结果

用法：
  python r436_fgd_catalog.py --fgd <left4dead2.fgd 路径> --base <base.fgd 路径>
                             --vmf <VMF 或目录> [--vmf ...]
                             --out-catalog ... --out-check ...
"""
import argparse
import json
import os
import re
import sys


def strip_comments(text):
    """去掉 // 行注释；保留字符串内的内容（FGD 里 // 不会出现在引号内的键名）。"""
    out = []
    for line in text.splitlines():
        # 简单处理：引号外的 // 截断
        in_q = False
        cut = len(line)
        i = 0
        while i < len(line) - 1:
            if line[i] == '"':
                in_q = not in_q
            elif not in_q and line[i] == '/' and line[i + 1] == '/':
                cut = i
                break
            i += 1
        out.append(line[:cut])
    return "\n".join(out)


def find_block_end(text, start):
    """从 start（'[' 的位置）开始找配对的 ']'，处理嵌套（choices/spawnflags 都是嵌套块）。"""
    depth = 0
    i = start
    in_q = False
    while i < len(text):
        c = text[i]
        if c == '"':
            in_q = not in_q
        elif not in_q:
            if c == '[':
                depth += 1
            elif c == ']':
                depth -= 1
                if depth == 0:
                    return i
        i += 1
    return -1


HEADER_RE = re.compile(r'^@(\w+Class)\s*(.*?)=\s*([A-Za-z0-9_]+)(?:\s*:\s*"(.*)")?', re.S)
BASE_RE = re.compile(r'base\(([^)]*)\)')
KEY_RE = re.compile(r'^\s*([A-Za-z0-9_]+)\(([A-Za-z0-9_]+)\)\s*:', re.M)
INPUT_RE = re.compile(r'^\s*input\s+([A-Za-z0-9_]+)\(([A-Za-z0-9_]+)\)', re.M)
OUTPUT_RE = re.compile(r'^\s*output\s+([A-Za-z0-9_]+)\(([A-Za-z0-9_]+)\)', re.M)
SPAWN_RE = re.compile(r'^\s*(-?\d+)\s*:\s*"([^"]*)"', re.M)


def find_open_bracket(text, start):
    """从 start 起找第一个不在引号内的 '['。描述里常有 '['，不能直接 find。"""
    in_q = False
    for i in range(start, len(text)):
        c = text[i]
        if c == '"':
            in_q = not in_q
        elif c == '[' and not in_q:
            return i
    return -1


def parse_fgd(path, source_tag):
    text = strip_comments(open(path, "r", encoding="utf-8", errors="replace").read())
    ents = {}
    pos = 0
    while True:
        at = text.find("@", pos)
        if at < 0:
            break
        line_end = text.find("\n", at)
        head = text[at:line_end if line_end > 0 else len(text)]
        if "Class" not in head:
            pos = at + 1
            continue
        # 头部可能跨行（长描述），取到第一个引号外的 '[' 之前
        br = find_open_bracket(text, at)
        if br < 0:
            break
        header = text[at:br]
        m = HEADER_RE.match(header)
        if not m:
            pos = br + 1
            continue
        typ, mid, name, desc = m.group(1), m.group(2), m.group(3), (m.group(4) or "")
        bases = []
        bm = BASE_RE.search(mid)
        if bm:
            bases = [x.strip() for x in bm.group(1).split(",") if x.strip()]
        end = find_block_end(text, br)
        if end < 0:
            break
        body = text[br + 1:end]
        keys, inputs, outputs = [], [], []
        for km in KEY_RE.finditer(body):
            keys.append(km.group(1))
        for im in INPUT_RE.finditer(body):
            inputs.append(im.group(1))
        for om in OUTPUT_RE.finditer(body):
            outputs.append(om.group(1))
        spawnflags = []
        sf = body.find("spawnflags(flags)")
        if sf >= 0:
            sb = body.find("[", sf)
            se = find_block_end(body, sb) if sb >= 0 else -1
            if se > sb:
                for sm in SPAWN_RE.finditer(body[sb + 1:se]):
                    spawnflags.append({"bit": int(sm.group(1)), "desc": sm.group(2)})
        # 同名实体：后出现的（left4dead2.fgd）覆盖 base，但保留 base 链
        ents[name] = {
            "type": typ, "bases": bases, "desc": desc.strip(),
            "keys": sorted(set(keys)), "inputs": sorted(set(inputs)),
            "outputs": sorted(set(outputs)), "spawnflags": spawnflags,
            "source": source_tag,
        }
        pos = end + 1
    return ents


def resolve_keys(ents, name, seen=None):
    """沿 base 链合并键名。"""
    if seen is None:
        seen = set()
    if name in seen or name not in ents:
        return set()
    seen.add(name)
    e = ents[name]
    out = set(e["keys"])
    for b in e["bases"]:
        out |= resolve_keys(ents, b, seen)
    return out


UNIVERSAL = {"classname", "origin", "angles", "targetname", "spawnflags",
             "id", "hammerid", "editorclass", "vcadoptional"}

# Hammer 编辑器专用类：camera 由 coord2map 生成、被 doc.opts.activeCamera 引用，
# 只用于编辑器机位，不进入游戏；源码全仓没有它的 LINK_ENTITY_TO_CLASS。
EDITOR_ONLY = {"camera"}


def parse_vmf_entities(path):
    """按行解析 VMF，只取 entity 块第一层的键值。

    关键点：solid/connections 是嵌套块，里面的 plane/material/OnX 不是实体键，
    早期用扁平正则会把它们全算成“未知键”，这里用括号深度排除。
    """
    ents = []
    cur = None
    depth = 0
    pending = False
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            s = line.strip()
            if not s:
                continue
            if s == "entity":
                pending = True
                continue
            if pending and s == "{":
                pending = False
                cur = {}
                depth = 1
                continue
            if cur is None:
                continue
            if s == "{":
                depth += 1
                continue
            if s == "}":
                depth -= 1
                if depth == 0:
                    ents.append({"classname": cur.get("classname", ""), "keys": cur})
                    cur = None
                continue
            if depth == 1:
                m = re.match(r'"([^"]+)"\s+"([^"]*)"', s)
                if m:
                    cur[m.group(1)] = m.group(2)
    return ents


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fgd", required=True)
    ap.add_argument("--base", required=True)
    ap.add_argument("--vmf", action="append", default=[])
    ap.add_argument("--out-catalog", default="")
    ap.add_argument("--out-check", default="")
    ap.add_argument("--engine-json", default="", help="r436_symbol_scan.py 的输出；用于补全 FGD 未收录但引擎存在的类")
    a = ap.parse_args()

    ents = {}
    ents.update(parse_fgd(a.base, "base.fgd"))
    ents.update(parse_fgd(a.fgd, "left4dead2.fgd"))
    print("实体定义：%d（base %d + l4d2 %d，重名覆盖后）" % (
        len(ents), len(parse_fgd(a.base, "base.fgd")), len(parse_fgd(a.fgd, "left4dead2.fgd"))))

    if a.out_catalog:
        json.dump({"count": len(ents), "entities": ents},
                  open(a.out_catalog, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("写目录：", a.out_catalog)

    vmf_files = []
    for v in a.vmf:
        if os.path.isdir(v):
            for root, _, files in os.walk(v):
                vmf_files += [os.path.join(root, f) for f in files if f.lower().endswith(".vmf")]
        else:
            vmf_files.append(v)
    if not vmf_files:
        return

    engine = {}
    if a.engine_json and os.path.exists(a.engine_json):
        engine = json.load(open(a.engine_json, encoding="utf-8")).get("entities", {})
        print("引擎实体类（LINK_ENTITY_TO_CLASS）：%d" % len(engine))

    report = {"fgd_entities": len(ents), "engine_entities": len(engine), "files": []}
    total_unknown_cls = total_unknown_key = 0
    engine_only = 0
    editor_only = 0
    for vp in sorted(vmf_files):
        rows = parse_vmf_entities(vp)
        unknown_cls, unknown_keys = {}, {}
        for r in rows:
            cls = r["classname"]
            if not cls:
                continue
            if cls not in ents:
                if cls in EDITOR_ONLY:
                    editor_only += 1
                elif cls not in engine:
                    unknown_cls[cls] = unknown_cls.get(cls, 0) + 1
                else:
                    engine_only += 1
                continue
            allowed = resolve_keys(ents, cls) | UNIVERSAL
            for k in r["keys"]:
                if k not in allowed:
                    unknown_keys[k] = unknown_keys.get(k, 0) + 1
        total_unknown_cls += sum(unknown_cls.values())
        total_unknown_key += sum(unknown_keys.values())
        report["files"].append({
            "vmf": vp, "entities": len(rows),
            "unknown_classname": unknown_cls, "unknown_key": unknown_keys,
        })
        print("%-60s ent=%5d bad_cls=%2d bad_key=%3d" % (
            os.path.basename(vp), len(rows), len(unknown_cls), len(unknown_keys)))

    report["totals"] = {"unknown_classname": total_unknown_cls,
                        "unknown_key": total_unknown_key,
                        "engine_only_entity_count": engine_only}
    if a.out_check:
        json.dump(report, open(a.out_check, "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        print("写检查：", a.out_check)
    print("合计：bad_cls=%d bad_key=%d" % (total_unknown_cls, total_unknown_key))


if __name__ == "__main__":
    main()
