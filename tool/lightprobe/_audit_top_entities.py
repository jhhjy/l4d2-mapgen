# -*- coding: utf-8 -*-
"""审计：对每个 pin 变体做"顶层实体数"体检，看哪些带嵌套 bug。"""
import sys, os, re, glob
sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import vmf_write as W
root=r"D:\L4D2_Work\_r526\pending"
files=sorted(glob.glob(os.path.join(root,"_r534_wedge_wall_pin*","*.vmf")))+[r"D:\L4D2_Work\_r526\pending\_r534_wedge_fix\golden_medium.vmf"]
base=r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin8\golden_medium_wall_pin8.vmf"
def stats(p):
    t=open(p,'rb').read().decode('utf-8','replace')
    s=W.scan_top(t)
    ents=[x for x in W.block_texts(t) if x[0]=="entity"]
    nl=sum(1 for k,b in ents if '"classname" "light"' in b)
    ns=sum(1 for k,b in ents if '"classname" "light_spot"' in b)
    # 文本里 light_spot/light 关键字出现次数（不受嵌套影响）
    txtl=len(re.findall(r'"classname"\s+"light"',t))
    txts=len(re.findall(r'"classname"\s+"light_spot"',t))
    return len(ents), nl, ns, txtl, txts, t.rstrip()[-12:]
print("%-16s %8s %8s %8s | %8s %8s  %s"%("文件","顶层实体","light","spot","文本light","文本spot","尾部"))
for p in files:
    if not os.path.exists(p): continue
    e,nl,ns,tl,ts,tail=stats(p)
    flag="  <<< 嵌套 bug" if (tl+ts)>(nl+ns) else ""
    print("%-46s %6d %6d %6d | %6d %6d  %r%s"%(os.path.basename(os.path.dirname(p))+"\\"+os.path.basename(p),e,nl,ns,tl,ts,tail,flag))
