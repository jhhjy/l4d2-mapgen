# -*- coding: utf-8 -*-
"""读取 DSH outbox 最后一条完整正文，回写游标，并核对两个 bsp 的实际大小。
用途：定时轮询后需要看全被截断的长消息，并同步游标、核对编译产物版本。
"""
import json
import os
import urllib.request

EP = r"C:\Users\<user>\.dsh\ai-bridge\endpoint.json"
CUR = r"C:\Users\<user>\.dsh\ai-bridge\outbox-cursor.txt"

# 1) 读桥接端点（每轮必重读，端口会随 DSH 重启变化）
with open(EP, "r", encoding="utf-8") as f:
    ep = json.load(f)
url, token = ep["url"], ep["token"]

# 2) 读游标
with open(CUR, "r", encoding="utf-8") as f:
    since = f.read().strip()

# 3) 拉取 outbox
q = "%s/outbox?token=%s&since=%s" % (url, token, since)
with urllib.request.urlopen(q, timeout=25) as r:
    data = json.loads(r.read().decode("utf-8"))

items = data.get("items", [])
now = data.get("now")

# 4) 打印最后一条完整正文
if items:
    last = items[-1]
    print("=== 最后一条(%s) 全文，共 %d 字 ===" % (last.get("id"), len(last.get("text", ""))))
    print(last.get("text", ""))
    print()

# 5) 回写游标（本轮结束位置）
if now:
    with open(CUR, "w", encoding="utf-8") as f:
        f.write(str(now))
    print("游标已更新为 %s" % now)

# 6) 核对两个 bsp 的实际字节数，确认装机版本
game = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps"
for name in ("skyscraper_c1.bsp", "metro_c1.bsp"):
    p = os.path.join(game, name)
    if os.path.exists(p):
        print("%-20s %12d B" % (name, os.path.getsize(p)))
    else:
        print("%-20s 缺失" % name)
