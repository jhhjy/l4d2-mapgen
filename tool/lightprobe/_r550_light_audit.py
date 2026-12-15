# -*- coding: utf-8 -*-
"""R550 前置普查：191 个点光源的现状（亮度分布、keyvalue 集合、是否已有衰减键、cone/quadratic 情况）。

不改任何文件，只打印。
用法: python tool/lightprobe/_r550_light_audit.py <vmf>
"""
import re
import sys
from collections import Counter

VMF = sys.argv[1]
buf = open(VMF, "rb").read()
print("文件:", VMF, len(buf), "B\n")


def match_brace(b, s):
    lvl, i = 0, s
    while i < len(b):
        c = b[i:i + 1]
        if c == b"{":
            lvl += 1
        elif c == b"}":
            lvl -= 1
            if lvl == 0:
                return i
        i += 1
    raise RuntimeError("unbalanced")


ents = []
for m in re.finditer(rb'(?m)^entity\s*\r?\n[ \t]*\{', buf):
    lb = buf.index(b"{", m.start())
    rb = match_brace(buf, lb)
    cm = re.search(rb'"classname"\s+"([^"]*)"', buf[lb:rb])
    ents.append((cm.group(1).decode() if cm else "?", lb, rb, m.start()))

cls_count = Counter(e[0] for e in ents)
print("实体总数:", len(ents))
print("点光源类实体计数:", {k: v for k, v in cls_count.items() if k.startswith("light")})

lights = [e for e in ents if e[0] in ("light", "light_spot")]
print("\nlight + light_spot 合计:", len(lights))

# 亮度分布 + keyvalue 集合
bright = Counter()
hdr_vals = Counter()
keys_union = Counter()
atten_keys = Counter()
cone_keys = Counter()
quad = 0
for cls, lb, rb, start in lights:
    body = buf[lb:rb].decode("utf-8", "surrogateescape")
    kv = re.findall(r'"([^"]*)"\s+"([^"]*)"', body)
    kmap = dict(kv)
    lv = kmap.get("_light", "")
    bright[lv] = bright.get(lv, 0) + 1
    hdr_vals[kmap.get("_lightHDR", "(无)")] += 1
    for k in kmap:
        if k.startswith("_") or k in ("style", "spawnflags", "targetname"):
            keys_union[k] += 1
    for k in ("_distance", "_fifty_percent_distance", "_zero_percent_distance", "_quadratic", "_constant_attn", "_linear_attn"):
        if k in kmap:
            atten_keys[(cls, k)] += 1
    if cls == "light_spot":
        for k in ("_inner_cone", "_cone", "_exponent"):
            if k in kmap:
                cone_keys[k] += 1
    if "_quadratic" in kmap:
        quad += 1

print("\n[亮度 _light 取值分布]（共 %d 个实体）" % len(lights))
for v, c in bright.most_common():
    print("  %-26s %4d 个" % (v, c))

print("\n[_lightHDR 取值分布]")
for v, c in hdr_vals.most_common():
    print("  %-26s %4d 个" % (v, c))

print("\n[衰减相关键是否存在]")
for k in ("_distance", "_fifty_percent_distance", "_zero_percent_distance", "_quadratic", "_constant_attn", "_linear_attn"):
    print("  %-26s 出现在 %d 个实体" % (k, sum(v for (c, kk), v in atten_keys.items() if kk == k)))
print("\n[light_spot 的锥角键]")
for k in ("_inner_cone", "_cone", "_exponent"):
    print("  %-26s 出现在 %d 个 light_spot" % (k, cone_keys.get(k, 0)))
print("\n使用 _quadratic 的实体数:", quad)

print("\n[实体里出现过的所有 _ 开头键（数量=出现实体数）]")
for k, c in keys_union.most_common(20):
    print("  %-28s %d" % (k, c))

# 缩进风格（用于插入时对齐）
sample = lights[0]
print("\n[样本实体原文（第一个点光源）]")
print(buf[sample[3]:sample[2] + 2].decode("utf-8", "surrogateescape"))