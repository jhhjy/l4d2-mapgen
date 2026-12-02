# 只读：用 srctools 解析 VMF，核对 rescue_board / finale_end_trigger 的真实笔刷范围
from srctools import keyvalues, vmf

PATH = r"C:\Users\<user>\Documents\agent-workspace\maps\campaign\wheat_c1.vmf"
text = open(PATH, 'r', encoding='utf-8', errors='ignore').read()
kv = keyvalues.Keyvalues.parse(text)
m = vmf.VMF.parse(kv)
for ent in m.entities:
    if ent['targetname'] in ('rescue_board', 'finale_end_trigger'):
        print('---', ent['targetname'], ent['classname'])
        for solid in ent.solids:
            print('  bbox', solid.get_bbox())
