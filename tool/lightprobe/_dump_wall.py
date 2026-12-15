# -*- coding: utf-8 -*-
import re
p=r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin11fix\golden_medium_wall_pin11fix.vmf"
t=open(p,'rb').read().decode('utf-8','replace')
# 找 id 882 / 883 / 877 的 solid 块
for sid in (882,883,877):
    m=re.search(r'(?m)^\tsolid\t?$',t)
    # 逐个 solid 扫描
    for mm in re.finditer(r'(?m)^\tsolid[ \t]*$',t):
        s=mm.start()
        # 找块内 id
        e=t.find('\n\t}\n',s)
        blk=t[s:e+5]
        m2=re.search(r'"id"\s+"%d"'%sid,blk)
        if m2 and '"id" "%d"'%sid in blk.split('\n')[1:3][0] if False else m2:
            print("=== solid id %d 块（%d 字节）==="%(sid,len(blk)))
            print(blk[:1600])
            print("...")
            break
