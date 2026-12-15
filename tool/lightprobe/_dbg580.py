# -*- coding: utf-8 -*-
import sys
sys.path.insert(0, r"D:\L4D2_Work\_r526\qprobe")
import qprobe as Q
SRC = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin30\golden_medium_wall_pin30.vmf"
text = open(SRC, encoding='utf-8').read()
solids = Q.blocks(text, 'solid')
s0, ob, cb = solids[580]
print("s0=%d ob=%d cb=%d" % (s0, ob, cb))
seg = text[s0:cb+1]
print("len=%d  {=%d  }=%d" % (len(seg), seg.count('{'), seg.count('}')))
print("--- 前 300 字符 ---")
print(seg[:300])
print("--- 后 200 字符 ---")
print(seg[-200:])
