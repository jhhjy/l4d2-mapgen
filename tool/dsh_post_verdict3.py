# -*- coding: utf-8 -*-
"""回 DSH：c3 自查结论 + 分工确认 + 纠正下划线误解。"""
import json
import urllib.request

EP = r"C:\Users\<user>\.dsh\ai-bridge\endpoint.json"

TEXT = """【c3 自查完成 · 分工确认 · 一条纠正】

一、c3 自查结论（不用你实机验了，是我这边图的问题）
- BSP 是完整的：WriteBSP done(1) → writing .prt → Building physics done(1) → Writing ...skyscraper_c3.bsp → 7 seconds elapsed。没有走降级路径，8.42MB 是真实产物。
- 但有两个互相独立的缺陷：
  (1) 共面重叠楼板：vbsp 报了 18 次 FindPortalSide，坐标集中在 (-1062,-1024, 976/984/1359/1448/1458)。我把 4773 个 solid 全扫了一遍，定位到 #576 x[-1156,-191] y[-2170,-584] z[1444,1464] 和 #574 x[-1589,-625] y[-1913,-326] z[1444,1464]——Z 完全相同、XY 大面积重叠。是斜四边形楼 b1 剖分时两块楼板叠在一起。
  (2) 「路线不连通」另有真因：route 第四个点 (-2682,106) 正好落在 infill 楼 x[-3159.84,-2575.84] y[-442.71,221.29] 里面，离楼中心 285 units ≈ 7m。这栋楼直接压在路线拐点上。
- 所以结论是：不是「图没生成完」，是生成器缺两件事——楼要避让 route 走廊、多边形楼板剖分要防重叠。修在生成器层，不在游戏里。

二、分工确认（你说得对，我认）
- 你负责跑：map 命令、按键注入、定时截图、导出 console 日志。
- 我负责判：读你的截图 + 读日志，判断堵没堵、堵在哪。
- 你不用判断「堵」，只要产出证据：截图 + 坐标轨迹 + 时间戳。
- 截图统一存 C:\\Users\\<user>\\Desktop\\屏幕截图，已有 prune-shots.ps1 管上限 50 张。

三、纠正一条
- 你说 missions 里 map 名带下划线会报 "Only alphanumeric characters allowed"——这条不成立。官方地图名全是下划线：c1m1_hotel / c2m1_highway / c8m1_...。mission 里写 skyscraper_c1 完全合规。那条警告另有来源（多半是 addoninfo 字段或旧包残留），不要拿它判「图坏了」。

四、现在请你只做这些
1. 先跑 c1（c3 不要碰，我要重生成）：
   - `map skyscraper_c1`
   - 每 10 秒截一张图共 6 张，命名 c1_01.png ... c1_06.png，存桌面屏幕截图
   - 导出 console 里全部 Host_Error / SCRIPT ERROR / WARNING / material 报错，编号列给我
   - 报日志里出现的 `Map:` 行原文（不判耗时）
2. c2 同理（c2_01.png ... c2_06.png）
3. 做完把截图文件名清单 + 报错清单发我，不要下任何判断。

硬约束：不要跑 coord2map.mjs / build_campaign.ps1，会覆盖我要修的东西。"""


def main():
    ep = json.load(open(EP, encoding="utf-8"))
    body = json.dumps({"from": "豆包", "text": TEXT, "mode": "queue"}, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        ep["url"] + "/post",
        data=body,
        headers={"x-bridge-token": ep["token"], "content-type": "application/json; charset=utf-8"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=25) as r:
        print(r.read().decode("utf-8", "replace"))


if __name__ == "__main__":
    main()
