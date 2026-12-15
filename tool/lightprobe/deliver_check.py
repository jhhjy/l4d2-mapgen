# -*- coding: utf-8 -*-
"""交叉核对：主代理的 pin11fix vs 我重出的 pin12，并补齐"只改灯"三项全等断言。

断言四项（主代理 2026-12-15 定的交付纪律）：
  1. 顶层实体数 = 母本实体数 + 新增灯数
  2. light 数 = 母本 light + 新增灯数
  3. solid 数 / side 面数 与母本完全一致
  4. 非光源 classname 直方图差异 = 0
用法: python deliver_check.py <母本.vmf> <交付.vmf> <期望新增灯>
"""
import re
import sys
from collections import Counter

sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import vmf_write as W


def top_stats(path):
    t = open(path, "rb").read().decode("utf-8", "replace")
    s = W.scan_top(t)
    blocks = W.block_texts(t)
    ents = [b for k, b in blocks if k == "entity"]
    cls = Counter()
    for b in ents:
        m = re.search(r'"classname"\s+"([^"]+)"', b)
        cls[m.group(1) if m else "(none)"] += 1
    lig = sum(1 for b in ents if re.search(r'"classname"\s+"light"', b))
    spot = sum(1 for b in ents if re.search(r'"classname"\s+"light_spot"', b))
    nonlight = Counter({k: v for k, v in cls.items() if k not in ("light", "light_spot")})
    return {
        "txt": t, "entities": len(ents), "light": lig, "spot": spot,
        "solid": len(re.findall(r'(?m)^[ \t]*solid[ \t]*\r?$', t)),
        "side": len(re.findall(r'(?m)^[ \t]*side[ \t]*\r?$', t)),
        "nonlight": nonlight, "depth": s["depth_end"], "cls": cls,
    }


def main():
    base, out = sys.argv[1], sys.argv[2]
    exp_new = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    B, O = top_stats(base), top_stats(out)
    ok = True
    lines = []

    def chk(name, a, b, expect=None):
        """a=母本值 b=交付值 expect=给定期望（比 b，不是比 a——上一版这里写错，误报不符）"""
        nonlocal ok
        good = (a == b) if expect is None else (b == expect)
        ok &= good
        lines.append("  %-22s 母本=%-6d 交付=%-6d %s" % (name, a, b, "OK" if good else "!!不符"))

    chk("顶层实体数", B["entities"], O["entities"], B["entities"] + exp_new)
    chk("light 数", B["light"], O["light"], B["light"] + exp_new)
    chk("light_spot 数", B["spot"], O["spot"])
    chk("solid 数", B["solid"], O["solid"])
    chk("side 面数", B["side"], O["side"])
    diff = {k: (B["nonlight"].get(k, 0), O["nonlight"].get(k, 0))
            for k in set(B["nonlight"]) | set(O["nonlight"])
            if B["nonlight"].get(k, 0) != O["nonlight"].get(k, 0)}
    good = (len(diff) == 0)
    ok &= good
    lines.append("  非光源 classname 直方图差异 = %d 项 %s" % (len(diff), "OK" if good else "!!%s" % diff))
    lines.append("  花括号 depth_end 母本=%d 交付=%d" % (B["depth"], O["depth"]))
    lines.append("  文件末尾 40 字符: %r" % O["txt"].rstrip()[-40:])
    print("\n".join(lines))
    print("结论:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())