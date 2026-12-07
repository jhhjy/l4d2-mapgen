# -*- coding: utf-8 -*-
# R427 M2-15：给构建脚本的按关卡参数表补 island c1 的曝光下限 0.70
p = r'C:\Users\<user>\Documents\agent-workspace\default-workspace\tool\build_type_campaign.ps1'
b = open(p, 'rb').read()
t = b.decode('utf-8')
old = """    'metro' = @{
        1 = @('--tone-min', '0.80')
        2 = @('--tone-min', '0.80')
    }
}"""
new = """    'metro' = @{
        1 = @('--tone-min', '0.80')
        2 = @('--tone-min', '0.80')
    }
    # 【R427 M2-15】island 出生机位过曝（普查 174.1/22.60%）：island 默认下限本就是 0.9，
    # 探针扫档 149.7/20.1% -> min 0.70 得 143.8/8.46%（裁剪降 57.9%）；c2 12.25%、c3 2.07% 不高，保持默认。
    'island' = @{
        1 = @('--tone-min', '0.70')
    }
}"""
assert t.count(old) == 1, ('anchor', t.count(old))
out = t.replace(old, new)
ob = out.encode('utf-8')
open(p, 'wb').write(ob)
print('PATCH_OK', len(b), '->', len(ob))
