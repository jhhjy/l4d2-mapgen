import sys, numpy as np
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import make_r552_facade as M
txt = open(M.BASE, "rb").read().decode("latin-1")
spans = M.solid_spans(txt)
s, e = spans[801]
blk = txt[s:e]
sides = M.parse_sides(blk)
print("nside", len(sides))
for x in sides:
    print(" n=%s mat=%s tri=%s" % (np.round(x["n"],3), x["mat"], [[round(v,2) for v in p] for p in x["tri"]]))
print("bbox", [round(v,2) for v in M.bbox_of_sides(sides)])
