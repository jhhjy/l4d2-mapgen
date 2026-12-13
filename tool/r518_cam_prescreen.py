# -*- coding: utf-8 -*-
# r518_cam_prescreen.py — 拍前试片自检：近黑 / 过曝即判 FAIL，要求当场换机位重拍
# 用法：py -3 r518_cam_prescreen.py <图片.jpg> [图片2.jpg ...]
# 判据（主代理定）：mean<15 近黑；mean>220 或 p99>=250 过曝；否则 PASS。
# 退出码：全部 PASS=0；任一 FAIL=1；缺图/无 PIL=3。
import sys, os
try:
    from PIL import Image
except ImportError:
    print("NO_PIL")
    sys.exit(3)

def stat(path):
    im = Image.open(path).convert("L")
    px = list(im.getdata())
    n = len(px)
    mean = sum(px) / n
    s = sorted(px)
    p99 = s[int(n * 0.99)]
    return mean, p99

bad = 0
for f in sys.argv[1:]:
    if not os.path.exists(f):
        print(f"FAIL MISSING {f}")
        bad += 1
        continue
    mean, p99 = stat(f)
    if mean < 15:
        verdict = "FAIL 近黑"
    elif mean > 220 or p99 >= 250:
        verdict = "FAIL 过曝"
    else:
        verdict = "PASS"
    if verdict != "PASS":
        bad += 1
    print(f"{verdict} mean={mean:.1f} p99={p99} {os.path.basename(f)}")

sys.exit(0 if bad == 0 else 1)
