#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R535-9 P0：两版 VMF 的差异定位（材质 / 实体 / 光照）

为什么：同一机位、同一材质集、同一 light_environment，楔形版立面有光、位移面版立面纯黑。
所以必须把"两版到底差在哪"逐项列出来，不许凭印象。

只读 VMF，不编译、不开游戏。注意 "solid" 在实体键值里也出现（形如 "solid" "6"），
块匹配只认独立成行的 solid。
"""
import collections
import re
import sys


def read(path):
    return open(path, "rb").read().decode("utf-8", "replace").lstrip("\ufeff")


def scan(text):
    """返回 (材质计数, 实体 classname 计数, 关键实体键值)"""
    mats = collections.Counter(re.findall(r'"material"\s+"([^"]+)"', text))
    # 实体块：独立成行的 entity
    ents = collections.Counter()
    for m in re.finditer(r'(?m)^[ \t]*entity[ \t]*$', text):
        i = text.find("{", m.end())
        d, j = 0, i
        while j < len(text):
            if text[j] == "{":
                d += 1
            elif text[j] == "}":
                d -= 1
                if d == 0:
                    break
            j += 1
        blk = text[i:j + 1]
        cls = re.search(r'"classname"\s+"([^"]+)"', blk)
        ents[cls.group(1) if cls else "?"] += 1
    # 光照/后处理关键键值
    keys = {}
    for name in ("light_environment", "env_tonemap_controller", "env_fog_controller",
                 "env_sun", "shadow_control", "color_correction", "env_cubemap"):
        for m in re.finditer(r'(?m)^[ \t]*entity[ \t]*$', text):
            i = text.find("{", m.end())
            d, j = 0, i
            while j < len(text):
                if text[j] == "{":
                    d += 1
                elif text[j] == "}":
                    d -= 1
                    if d == 0:
                        break
                j += 1
            blk = text[i:j + 1]
            if re.search(r'"classname"\s+"%s"' % re.escape(name), blk):
                kv = dict(re.findall(r'"([^"]+)"\s+"([^"]*)"', blk))
                keys.setdefault(name, []).append(kv)
    return mats, ents, keys


def main(a, b):
    ta, tb = read(a), read(b)
    ma, ea, ka = scan(ta)
    mb, eb, kb = scan(tb)
    print("=" * 70)
    print("材质差异（A=楔形基线 / B=位移面首图）")
    only_a = set(ma) - set(mb)
    only_b = set(mb) - set(ma)
    print("  只在 A 出现：", sorted(only_a) or "无")
    print("  只在 B 出现：", sorted(only_b) or "无")
    print(f"  {'材质':<40}{'A面数':>8}{'B面数':>8}")
    for k in sorted(set(ma) | set(mb)):
        if ma.get(k, 0) != mb.get(k, 0):
            print(f"  {k:<40}{ma.get(k,0):>8}{mb.get(k,0):>8}")
    print("=" * 70)
    print("实体差异")
    for k in sorted(set(ea) | set(eb)):
        if ea.get(k, 0) != eb.get(k, 0):
            print(f"  {k:<40}{ea.get(k,0):>6}{eb.get(k,0):>6}")
    print("=" * 70)
    print("光照/后处理实体键值")
    for name in ("light_environment", "env_tonemap_controller", "env_sun", "shadow_control"):
        for tag, kk in (("A", ka), ("B", kb)):
            if name in kk:
                print(f"  [{tag}] {name}: {kk[name][0]}")
            else:
                print(f"  [{tag}] {name}: 无")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))