# -*- coding: utf-8 -*-
"""清点 VMF 里所有 light_environment / 太阳/环境光配置，检查是否有多个太阳（会扰乱 vrad）。
用法: python list_env.py <vmf>
"""
import re
import sys

SRC = sys.argv[1]
text = open(SRC, 'rb').read().decode('latin-1')

# 按 entity { ... } 粗切，逐块找 classname light_environment
blocks = re.split(r'(?m)^entity\s*$', text)
n = 0
for b in blocks:
    if '"classname" "light_environment"' not in b:
        continue
    n += 1
    kv = dict(re.findall(r'"([^"]+)"\s+"([^"]*)"', b))
    print('#%d origin=%s pitch=%s  sun=%s  ambient=%s  sunHDR=%s  ambHDR=%s' % (
        n, kv.get('origin'), kv.get('pitch'), kv.get('_light'),
        kv.get('_ambient'), kv.get('_lightHDR'), kv.get('_ambientHDR')))

print()
print('light_environment 实体数 = %d' % n)

# 顺带统计 light 与 light_spot 总数
print('light 实体 = %d' % text.count('"classname" "light"'))
print('light_spot 实体 = %d' % text.count('"classname" "light_spot"'))
print('env_projectedtexture = %d' % text.count('"classname" "env_projectedtexture"'))