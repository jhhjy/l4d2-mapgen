# -*- coding: utf-8 -*-
"""VMF 写入工具（R555-pin12 事故后的硬纪律）

事故：追加灯块时用 `txt.rstrip().rstrip("}").rstrip()` 找锚点 —— `rstrip("}")` 会把**所有**尾部 `}`
连续削掉（末实体的闭合 + 文件末的闭合），于是新块被塞进最后一个实体内部。
花括号总数仍然配平，任何"括号配平==0"的检查都抓不住。pin10 / pin10c / pin11 三件全部带这个 bug。

本模块提供：
  append_top_level(txt, blocks)  —— 只在**最后一个顶层块闭合之后**追加，不削任何已有 `}`
  scan_top(txt)                  —— 顶层块扫描：块数 / 每块首关键字 / 深度是否归零
  verify(txt, expect)            —— 交付前的硬断言（顶层实体数、light 顶层块数、某亮度的灯数、尾部字符）

硬纪律：任何 VMF 写入后，必须先过 verify()，否则不交付。
"""
import re


def scan_top(txt):
    """按花括号深度扫描顶层块。返回 dict(blocks=[(kind, start, end)], depth_end, entities)"""
    blocks = []
    depth = 0
    start = None
    i = 0
    n = len(txt)
    while i < n:
        ch = txt[i]
        if ch == "{":
            if depth == 0:
                # 顶层块起点：往回找块首关键字
                k = i - 1
                while k >= 0 and txt[k] in " \t\r\n":
                    k -= 1
                e = k
                while k >= 0 and (txt[k].isalnum() or txt[k] in "_"):
                    k -= 1
                kind = txt[k + 1:e + 1]
                start = (kind, i)
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0 and start:
                blocks.append((start[0], start[1], i))
                start = None
            if depth < 0:
                return {"blocks": blocks, "depth_end": depth, "entities": None, "unbalanced_at": i}
        i += 1
    ents = [b for b in blocks if b[0] == "entity"]
    return {"blocks": blocks, "depth_end": depth, "entities": len(ents)}


def block_texts(txt):
    """返回每个顶层块的 (kind, 文本)"""
    s = scan_top(txt)
    return [(k, txt[a:b + 1]) for (k, a, b) in s["blocks"]]


def append_top_level(txt, blocks):
    """在最后一个顶层块之后追加若干顶层块（保证上一块已闭合、不以任何 rstrip 削括号）。"""
    s = scan_top(txt)
    if s["depth_end"] != 0:
        raise RuntimeError("源文件花括号不配平，拒绝写入")
    last_end = max(b[2] for b in s["blocks"]) + 1
    head = txt[:last_end]
    tail = txt[last_end:]                 # 理论上只有空白
    if tail.strip():
        raise RuntimeError("最后顶层块之后还有非空内容，拒绝写入")
    return head + "\n" + "".join(blocks) + tail


def light_entity(x, y, z, rgb=(255, 245, 225), bright=70, dist=350, sid=None, spawnflags=0):
    L = ['entity', '{']
    if sid is not None:
        L.append('\t"id" "%d"' % sid)
    L += ['\t"classname" "light"',
          '\t"origin" "%g %g %g"' % (x, y, z),
          '\t"_light" "%d %d %d %d"' % (rgb[0], rgb[1], rgb[2], bright),
          '\t"_lightHDR" "-1 -1 -1 1"',
          '\t"_distance" "%g"' % dist,
          '\t"spawnflags" "%d"' % spawnflags,
          '}', '']
    return "\n".join(L)


def verify(txt, expect_entities=None, expect_lights=None, expect_bright=None,
           bright_value=None, tail_len=40):
    """交付前硬断言。返回 (ok, report_text)"""
    s = scan_top(txt)
    kinds = {}
    for k, a, b in s["blocks"]:
        kinds[k] = kinds.get(k, 0) + 1
    ents = [t for k, t in block_texts(txt) if k == "entity"]
    lights = [t for t in ents if re.search(r'"classname"\s+"light"', t)]
    lights_spot = [t for t in ents if re.search(r'"classname"\s+"light_spot"', t)]
    rep = []
    ok = True
    rep.append("顶层块数=%d 其中 entity=%d world=%d 其它=%d  深度end=%d"
               % (len(s["blocks"]), kinds.get("entity", 0), kinds.get("world", 0),
                  len(s["blocks"]) - kinds.get("entity", 0) - kinds.get("world", 0), s["depth_end"]))
    if s["depth_end"] != 0:
        ok = False
        rep.append("!! 花括号未归零")
    if expect_entities is not None:
        good = (kinds.get("entity", 0) == expect_entities)
        ok &= good
        rep.append("顶层实体数=%d（期望 %d）%s" % (kinds.get("entity", 0), expect_entities, "OK" if good else "!!不符"))
    if expect_lights is not None:
        # 注意：expect_lights 只数 classname="light" 的块（不含 light_spot），
        # 上一版把两者相加去比，导致 949 对 991 的误报。
        good = (len(lights) == expect_lights)
        ok &= good
        rep.append("light 顶层块=%d（期望 %d）%s；light_spot=%d（另计）"
                   % (len(lights), expect_lights, "OK" if good else "!!不符", len(lights_spot)))
    if bright_value is not None and expect_bright is not None:
        pat = re.compile(r'"_light"\s+"[^"]*\s%d"' % bright_value)
        cnt = sum(1 for t in ents if pat.search(t))
        good = (cnt == expect_bright)
        ok &= good
        rep.append("_light 第四值=%d 的顶层实体=%d（期望 %d）%s"
                   % (bright_value, cnt, expect_bright, "OK" if good else "!!不符"))
    tail = txt.rstrip()[-tail_len:]
    rep.append("文件末尾 %d 字符: %r" % (tail_len, tail))
    if not txt.rstrip().endswith("}"):
        ok = False
        rep.append("!! 文件末尾不是 }")
    return ok, "\n".join(rep)


def deliver_gate(out_txt, base_txt, exp_new_lights, bright_value=70, bright_count=None,
                 name="交付件"):
    """生成器出口硬闸门：**过了才允许落盘**，不过直接抛异常。

    四条（主代理 2026-12-15 定，pin11 嵌套事故后）：
      1. 顶层实体数 = 母本实体数 + 新增灯数
      2. light 数 = 母本 light + 新增灯数
      3. solid 数 / side 面数 与母本完全一致   （抓"改灯顺手动了墙"）
      4. 非光源 classname 直方图差异 = 0        （同上，更严）
    另外查：花括号深度归零、文件末尾是 }、某亮度档灯数。
    返回报告文本；失败抛 RuntimeError（调用方因此不会写出文件）。
    """
    from collections import Counter

    def _stats(t):
        s = scan_top(t)
        blocks = block_texts(t)
        ents = [b for k, b in blocks if k == "entity"]
        cls = Counter()
        for b in ents:
            m = re.search(r'"classname"\s+"([^"]+)"', b)
            cls[m.group(1) if m else "(none)"] += 1
        return {
            "entities": len(ents),
            "light": cls.get("light", 0),
            "spot": cls.get("light_spot", 0),
            "solid": len(re.findall(r'(?m)^[ \t]*solid[ \t]*\r?$', t)),
            "side": len(re.findall(r'(?m)^[ \t]*side[ \t]*\r?$', t)),
            "nonlight": Counter({k: v for k, v in cls.items() if k not in ("light", "light_spot")}),
            "depth": s["depth_end"],
        }

    B, O = _stats(base_txt), _stats(out_txt)
    rep = ["=== %s 出口闸门 ===" % name]
    ok = True

    def chk(label, base_v, out_v, expect=None):
        nonlocal ok
        good = (base_v == out_v) if expect is None else (out_v == expect)
        ok &= good
        rep.append("  %-16s 母本=%-6d 交付=%-6d %s" % (label, base_v, out_v, "OK" if good else "!!不符"))

    chk("顶层实体数", B["entities"], O["entities"], B["entities"] + exp_new_lights)
    chk("light 数", B["light"], O["light"], B["light"] + exp_new_lights)
    chk("light_spot 数", B["spot"], O["spot"])
    chk("solid 数", B["solid"], O["solid"])
    chk("side 面数", B["side"], O["side"])
    diff = {k: (B["nonlight"].get(k, 0), O["nonlight"].get(k, 0))
            for k in set(B["nonlight"]) | set(O["nonlight"])
            if B["nonlight"].get(k, 0) != O["nonlight"].get(k, 0)}
    good = len(diff) == 0
    ok &= good
    rep.append("  非光源 classname 直方图差异 = %d 项 %s" % (len(diff), "OK" if good else "!!%s" % diff))
    if bright_count is not None:
        pat = re.compile(r'"_light"\s+"[^"]*\s%d"' % bright_value)
        cnt = sum(1 for k, b in block_texts(out_txt) if k == "entity" and pat.search(b))
        good = cnt == bright_count
        ok &= good
        rep.append("  _light 第四值=%d 的实体 = %d（期望 %d）%s"
                   % (bright_value, cnt, bright_count, "OK" if good else "!!不符"))
    if O["depth"] != 0:
        ok = False
        rep.append("  !! 花括号深度未归零 = %d" % O["depth"])
    if not out_txt.rstrip().endswith("}"):
        ok = False
        rep.append("  !! 文件末尾不是 }")
    rep.append("  文件末尾 40 字符: %r" % out_txt.rstrip()[-40:])
    txt = "\n".join(rep)
    if not ok:
        raise RuntimeError("出口闸门未通过，拒绝落盘：\n" + txt)
    return txt