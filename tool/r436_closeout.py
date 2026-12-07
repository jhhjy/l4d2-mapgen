# -*- coding: utf-8 -*-
"""r436_closeout.py —— R436 三份台账追加（master 纯 LF；plan/state 纯 CRLF）"""
import os, shutil

W = r"C:\Users\<user>\Documents\agent-workspace\default-workspace"
DOCS = {"master": os.path.join(W, "reports", "r88_master_plan.md"),
        "plan": os.path.join(W, "reports", "r88_autopilot_plan.md"),
        "state": os.path.join(W, "reports", "r88_autopilot_state.md")}
STAMP = os.environ.get("R436_STAMP", "时间未取到")

MASTER = f"""
### R436 剩余源码通读 + 全量实体校验（{STAMP}）

- 覆盖：符号级扫描 game/server|shared|client 6,023 文件；抽出 1,702 实体类、5,461 ConVar；
  FGD 解析 443 定义（base 320 + l4d2 123）。
- 新增 `tool\\r436_symbol_scan.py`、`tool\\r436_fgd_catalog.py`；产物
  `reports\\r436_engine_entities.json`、`reports\\r436_fgd_catalog.json`、`reports\\r436_map_entity_check.json`。
- 16 张现役 VMF 共 18,591 实体全量校验：**38 个非法 classname**。
  `nav_mark_walkable` 18（实为控制台命令，nav_mesh.cpp:2572，种子点从未生效）；
  `camera` 12（全仓无此类）；`weapon_ammo` 8（正确类 `weapon_ammo_spawn`，itemweaponspawn.cpp:1410）。
- 键级结论：`fadedist` 2,506 处应改 `fademindist/fademaxdist`（全仓无 fadedist 字符串）；
  `fogenable2/nearz/maxdistance/suncolor` 引擎不解析；`item9/10/14/15` 合法（CMultiSpawner 动态解析）；
  `uniformscale` 3,107 / `modelscale` 1,733 全仓无解析路径，标注"高概率无效"，待 A/B。
- 光照：`_lightscaleHDR/_AmbientScaleHDR/SunSpreadAngle` 为太阳可调键；tonemap 默认
  percent target 45 / bright 1% / min avg lum 3.0；M2-15 优先夹 autoexposure，不堆灯。
- next_action：P0 修 3 类非法实体 + fadedist 改键；P1 雾键迁移；P2 uniformscale A/B。
"""

PLAN = f"""
## R436 收口（{STAMP}，剩余源码通读）

- 方法：FGD（Hammer 界面定义）与 `LINK_ENTITY_TO_CLASS`（引擎真实类）双名录；
  16 图 18,591 实体逐个校验，避免"FGD 没写就以为错"的误判。
- 真 bug 3 类 38 处：nav_mark_walkable（命令当实体）、weapon_ammo（应为 weapon_ammo_spawn）、camera（不存在）。
- 键级：fadedist 错键 2,506 处；雾 4 键不被解析；itemN 合法；scale 两键高概率无效。
- 光照链数字已落文档：太阳键、雾键、tonemap 默认值、lightmap 16 MB 上限。
- 下一步：改生成器 P0 → 单图重建验证 → 再批量；uniformscale 先做 1×1 A/B 再决定。
"""

STATE = f"""
## R436 剩余源码通读（已收口 {STAMP}）

- 新增：`tool\\r436_symbol_scan.py`、`tool\\r436_fgd_catalog.py`；
  `reports\\r436_src_rest_study.md`、`r436_engine_entities.json`、`r436_fgd_catalog.json`、`r436_map_entity_check.json`。
- 校验：16 图 18,591 实体，非法类 38（nav_mark_walkable 18 / camera 12 / weapon_ammo 8）。
- 键级：fadedist 2,506 应改 fademindist/fademaxdist；fogenable2/nearz/maxdistance/suncolor 无效；
  itemN 合法；uniformscale/modelscale 高概率无效（待 A/B）。
- next_action：P0 改生成器（3 类非法实体 + fadedist），单图重建后跑 `r436_fgd_catalog.py` 复检；
  P1 雾键迁移；P2 scale A/B（同机位两张实拍）。
"""

TEXTS = {"master": MASTER, "plan": PLAN, "state": STATE}


def main():
    bak = r"D:\L4D2_Work\R436_backup"
    os.makedirs(bak, exist_ok=True)
    for key, path in DOCS.items():
        data = open(path, "rb").read()
        shutil.copy2(path, os.path.join(bak, key + ".pre"))
        nl = b"\r\n" if key in ("plan", "state") else b"\n"
        add = TEXTS[key].replace("\n", nl.decode()).encode("utf-8")
        out = data + add
        open(path, "wb").write(out)
        crlf = out.count(b"\r\n")
        print("%-6s %d -> %d B (+%d) crlf=%d lf_only=%d" % (
            key, len(data), len(out), len(add), crlf, out.count(b"\n") - crlf))


if __name__ == "__main__":
    main()
