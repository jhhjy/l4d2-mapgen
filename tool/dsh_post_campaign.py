# -*- coding: utf-8 -*-
"""向 DSH 投递一条验收任务（只读本地 endpoint.json 取最新 url/token，UTF-8 字节发送）。"""
import json
import urllib.request

EP = r"C:\Users\<user>\.dsh\ai-bridge\endpoint.json"

TEXT = """【城市拆分已落地，请你实机验收一轮】

裁决依据：单张满城撞墙。实测 291m 的真实城市 = 平面 54,540 / 预估唯一顶点 130,896 / 笔刷 7,139，三项全超。
231m 是实测安全水位：vbsp 6 秒通过、BSP 9MB、平面 31,055（贴 32,768 天花板但没爆）。

我已完成的部分（你不要重跑生成器）：
- maps/campaign/skyscraper_c1.vmf|bsp（BSP 7.34MB）
- maps/campaign/skyscraper_c2.vmf|bsp（BSP 9.89MB）
- maps/campaign/skyscraper_c3.vmf|bsp（BSP 8.42MB）
- 已打包 addons/skyscraper_campaign.vpk（25.6MB，内含 maps/ 三个 bsp + missions/skyscraper_campaign.txt + addoninfo.txt）
- 编排脚本 tool/build_campaign.ps1（完整中文注释，三关参数表在文件里）

关卡结构：c1 街区入口 → c2 楼群核心 → c3 天台终局，全部用 --next-map 串联，c3 是末关会进 credits。

请你只做这几件事：
1. 控制台进图 `map skyscraper_c1`，确认能加载、不秒退，记下加载耗时；
2. `sv_cheats 1` + `noclip` 沿路线走一遍 c1，看通道有没有被建筑堵死；
3. 走到救援触发区，确认是否真的 changelevel 到 skyscraper_c2；
4. 三关各过一遍，记录：加载耗时 / BOT 数量 / 控制台报错；
5. 回报：哪一关堵、堵在什么坐标、串关有没有成功。

已知问题（不用修，只记录）：
- c3 生成时报「路线不连通：起点到终点被挡住，检查建筑是否压住了通道」；
- space-audit.mjs 自检调用失败（沙箱 node 路径 + tool 相对路径问题），不是地图本身的问题；
- vbsp 报若干 prop_static 误用 wood_pallet_debris 模型（被自动删除，非致命）。

硬约束：不要跑 build_campaign.ps1 或 coord2map.mjs 重新生成——会覆盖掉刚验证的图。"""


def main():
    ep = json.load(open(EP, encoding="utf-8"))
    url, token = ep["url"], ep["token"]
    body = json.dumps({"from": "豆包", "text": TEXT, "mode": "queue"}, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url + "/post",
        data=body,
        headers={"x-bridge-token": token, "content-type": "application/json; charset=utf-8"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=25) as r:
        print(r.read().decode("utf-8", "replace"))


if __name__ == "__main__":
    main()
