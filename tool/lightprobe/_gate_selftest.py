# -*- coding: utf-8 -*-
"""闸门负样本自测：证明 deliver_gate 能抓住 pin11 那次"灯被嵌进末实体"的 bug。

用坏件 pin11 当"交付件"喂进闸门 —— 期待抛 RuntimeError（顶层实体 1338 ≠ 1338+791）。
再用 pin11fix 喂进去 —— 期待通过。两条都符合才算本闸门有效。
"""
import sys

sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import vmf_write as W

BASE = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin8\golden_medium_wall_pin8.vmf"
BAD = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin11\golden_medium_wall_pin11.vmf"
GOOD = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin11fix\golden_medium_wall_pin11fix.vmf"

base = open(BASE, "rb").read().decode("utf-8", "replace")

print("--- 负样本：坏件 pin11（应被拦下）---")
try:
    W.deliver_gate(open(BAD, "rb").read().decode("utf-8", "replace"), base, 791,
                   bright_value=70, bright_count=791, name="pin11(BAD)")
    print("!! 闸门放过坏件 —— 无效")
    bad_caught = False
except RuntimeError as e:
    print("已拦下（符合预期）")
    print(str(e).splitlines()[0:3])
    bad_caught = True

print("\n--- 正样本：pin11fix（应通过）---")
try:
    rep = W.deliver_gate(open(GOOD, "rb").read().decode("utf-8", "replace"), base, 791,
                         bright_value=70, bright_count=791, name="pin11fix")
    print(rep)
    good_pass = True
except RuntimeError as e:
    print("!! 正样本被误拦：", e)
    good_pass = False

print("\n自测结论:", "PASS（闸门既能抓坏件又不误伤好件）" if (bad_caught and good_pass) else "FAIL")