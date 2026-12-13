# -*- coding: utf-8 -*-
# 裁定33 P0.3：打印指定 .nav 的区数（一个整数），供落盘防呆守卫读取。
# 只读不写，绝不改动目标文件；解析失败会非 0 退出，由调用方判为异常。
import sys, os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nav_parser

n = nav_parser.parse_nav(sys.argv[1])
print(len(n["areas"]))
