# -*- coding: utf-8 -*-
"""打印 solid#882 的原始文本块，作为"box brush 文本模板"的格式依据。"""
import re
VMF=r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin11\golden_medium_wall_pin11.vmf"
buf=open(VMF,'rb').read()
ms=list(re.finditer(rb'(?m)^[ \t]*solid[ \t]*\r?$', buf))
m=ms[882]
s=buf.index(b"{", m.end()); d=0; i=s
while i<len(buf):
    if buf[i:i+1]==b"{": d+=1
    elif buf[i:i+1]==b"}":
        d-=1
        if d==0: break
    i+=1
blk=buf[m.start():i+1].decode('utf-8','replace')
print("块长度 %d 字节"%len(blk))
print(blk[:1200])
print("...")
print("id 列表:", re.findall(r'"id"\s+"(\d+)"', blk))
