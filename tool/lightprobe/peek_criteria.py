# -*- coding: utf-8 -*-
"""只读：打印 r517_criteria.json 里指定顶层键的内容，方便核对判据原文。
用法: python peek_criteria.py <json路径> <点分路径，如 光照判据.材质红线_R560>
"""
import json
import sys

p = sys.argv[1]
path = sys.argv[2] if len(sys.argv) > 2 else ''
d = json.load(open(p, encoding='utf-8'))

node = d
for part in [x for x in path.split('.') if x]:
    node = node[part]

print(json.dumps(node, ensure_ascii=False, indent=1))