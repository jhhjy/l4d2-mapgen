# -*- coding: utf-8 -*-
"""临时诊断：打印 VMF 里 uaxis 原始字符串的分布（确认 scale 字段真实取值与格式）。"""
import re
import sys
from collections import Counter

p = sys.argv[1]
b = open(p, "rb").read()
us = re.findall(rb'"uaxis"\s+"([^"]*)"', b)
print("uaxis 总数", len(us))
c = Counter(x.decode() for x in us)
for k, v in c.most_common(15):
    print("%7d  %s" % (v, k))