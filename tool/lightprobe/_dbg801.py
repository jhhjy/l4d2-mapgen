import re, sys
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import make_r552_facade as M
txt = open(M.BASE, "rb").read().decode("latin-1")
spans = M.solid_spans(txt)
for si, (s, e) in enumerate(spans):
    blk = txt[s:e]
    sides = M.parse_sides(blk)
    if len(sides) != 6:
        continue
    bb = M.bbox_of_sides(sides)
    cl = M.classify(bb)
    if not cl:
        continue
    nax, th, L = cl
    big = [x["mat"] for x in sides if "xyz"[int(M.np.argmax(M.np.abs(x["n"])))] == nax]
    if not big or not all(m in M.MAT_WHITELIST for m in big):
        continue
    if si in (801,):
        print("si", si, "nax", nax, "th", th, "L", L, "bb", [round(v,2) for v in bb])
        print("mats", big)
