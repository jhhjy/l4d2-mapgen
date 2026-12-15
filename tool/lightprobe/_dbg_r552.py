# -*- coding: utf-8 -*-
import sys, re
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import make_r552_sample as M
import random
buf=open(M.BASE,'rb').read(); txt=buf.decode('utf-8','replace')
spans=M.solid_spans(buf)
tgts=[]
for si,(s,e) in enumerate(spans):
    blk=buf[s:e].decode('utf-8','replace'); sides=M.parse_sides(blk)
    if len(sides)!=6: continue
    bb=M.bbox_of_sides(sides)
    for t in M.TARGETS:
        if all(abs(bb[k]-t["bbox"][k])<1.0 for k in range(6)):
            tgts.append({"span":(s,e),"sides":sides,"bbox":bb,"nax":t["nax"],"out_v":t["out_v"],"ddir":t["ddir"],"aax":t["aax"]}); break
maxid=max(int(x) for x in re.findall(r'"id"\s+"(\d+)"',txt))
out,st=M.build("prob",txt,tgts,[maxid+10],[6000000],random.Random(M.SEED))
print("brush_added",st["brushes_added"],"removed",st["brushes_removed"],"delta",st["brush_delta"])
print("solid行数", len(re.findall(r'(?m)^[ \t]*solid[ \t]*\r?$',out)))
# 找不在行首的 solid
bad=[m.start() for m in re.finditer(r'solid',out) if not re.match(r'^[ \t]*solid[ \t]*$', out[out.rfind('\n',0,m.start())+1:out.find('\n',m.start())])]
print("非行首 solid 次数", len(bad))
for b in bad[:6]:
    print(repr(out[max(0,b-90):b+40]))
