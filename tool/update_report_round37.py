# -*- coding: utf-8 -*-
"""更新 11 图细节优化报告：顶部总览、终态表、编号审计、第三十七批正文与回滚记录。"""
from __future__ import annotations

from pathlib import Path

P = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\11图细节优化_20261122.md")
text = P.read_text(encoding="utf-8")


def replace_once(old: str, new: str) -> None:
    """要求旧串只出现一次，避免改错历史段落。"""
    global text
    n = text.count(old)
    if n != 1:
        raise SystemExit(f"替换次数异常（{n}）：{old[:80]}")
    text = text.replace(old, new, 1)


def replace_all(old: str, new: str, expected: int) -> None:
    """允许精确出现的多处替换。"""
    global text
    n = text.count(old)
    if n != expected:
        raise SystemExit(f"批量替换次数异常（{n} != {expected}）：{old[:80]}")
    text = text.replace(old, new)


# 1. 标题与顶部结论
replace_once("# 11 图纯视觉细节批量优化（三十六轮，2026-11-23 终态）",
             "# 11 图纯视觉细节批量优化（三十七轮，2026-11-23 终态）")
replace_once("已完成三十六轮纯视觉细节优化", "已完成三十七轮纯视觉细节优化")
replace_once("累计 **176 个 detail 实体**", "累计 **180 个 detail 实体**")
replace_once("总实体 **178 个**", "总实体 **182 个**")
replace_once("第三十六批新增 4；", "第三十六批新增 4、第三十七批新增 4；")
replace_once("第三十六批 4 图 smoke **4/4 PASS**，日志无",
             "第三十六批 4 图 smoke **4/4 PASS**，第三十七批 4 图 smoke **4/4 PASS**，日志无")
replace_once("第三十六批海岛 i3 补营地木箱后重打为 `52,234,029 B / SHA256 F3940E020CCB60E7680F79A0F37EC2BE165A5F949916E9A2A680FBBA217B2104`；工作区包",
             "第三十六批海岛 i3 补营地木箱后重打为 `52,234,029 B / SHA256 F3940E020CCB60E7680F79A0F37EC2BE165A5F949916E9A2A680FBBA217B2104`；第三十七批海岛 i1 补营地折叠桌后重打为 `52,265,312 B / SHA256 87D13E78A6381E6D34D46CEE91A923A2D4185994369411AB66F33C99EA62E3D2`；工作区包")
replace_once("11 图 BSP 总体积 `218,439,496 → 227,626,474 B`（**+9,186,978 B，约 4.2057%**）；",
             "11 图 BSP 总体积 `218,439,496 → 227,838,617 B`（**+9,399,121 B，约 4.3028%**）；")
replace_once("第三十六批 `227,358,250 → 227,626,474 B`，本轮 **+268,224 B，约 0.1180%**。增量全部",
             "第三十六批 `227,358,250 → 227,626,474 B`，本轮 **+268,224 B，约 0.1180%**；第三十七批 `227,626,474 → 227,838,617 B`，本轮 **+212,143 B，约 0.0932%**。增量全部")

# 2. FPS 说明
replace_all("第三十五批、第三十六批各 4 个都没有重跑 FPS，不能把这条读数直接外推到 **178 个实体**。",
            "第三十五批、第三十六批、第三十七批各 4 个都没有重跑 FPS，不能把这条读数直接外推到 **182 个实体**。", 2)

# 3. 当前 11 图终态表
replace_once("## 当前 11 图终态（178 个实体 + 第五批类名修正）",
             "## 当前 11 图终态（182 个实体 + 第五批类名修正）")
replace_once("| 地图 | 新增内容（三十六轮累计） | BSP 当前 (B) | PVS (B) | smoke |",
             "| 地图 | 新增内容（三十七轮累计） | BSP 当前 (B) | PVS (B) | smoke |")
replace_once("第三十四批 `urban_pot_fancy01` 广场 ATM 旁绿植 | 29,416,166 |",
             "第三十四批 `urban_pot_fancy01` 广场 ATM 旁绿植；第三十七批 `sofa01` 旅客休息沙发 | 29,476,286 |")
replace_once("第三十五批 `plastic_chair001` 站台候车白椅 | 16,995,377 |",
             "第三十五批 `plastic_chair001` 站台候车白椅；第三十七批 `side_table_square` 站台候车边桌 | 17,078,217 |")
replace_once("第三十四批 `propanecanister001a` 营地烧烤炉旁丙烷气罐 | 7,543,152 |",
             "第三十四批 `propanecanister001a` 营地烧烤炉旁丙烷气罐；第三十七批 `table_folding` 营地折叠桌 | 7,574,435 |")
replace_once("第三十四批 `gascan001a` 农场油泵旁汽油桶 | 15,306,571 |",
             "第三十四批 `gascan001a` 农场油泵旁汽油桶；第三十七批 `table_picnic` 农场野餐桌 | 15,344,471 |")
replace_once("| **合计** | **176 detail + 2 台旧车 = 178 个实体（含 1 个换模型）** | **227,626,474** | **32,439,014** | **4/4 第三十六批变更图 PASS** |",
             "| **合计** | **180 detail + 2 台旧车 = 182 个实体（含 1 个换模型）** | **227,838,617** | **32,439,014** | **4/4 第三十七批变更图 PASS** |")
replace_once("第三十六批取 `reports/all_maps_detail_round36_verify_20261123.json` 与 `reports/all_maps_detail_round36_install_20261123.json`；总表 `reports/all_maps_details_final_20261122.json` 已同步到 `rounds=36 / total_added_props=178 / total_bsp_size_final=227,626,474`。",
             "第三十六批取 `reports/all_maps_detail_round36_verify_20261123.json` 与 `reports/all_maps_detail_round36_install_20261123.json`；第三十七批取 `reports/all_maps_detail_round37_verify_20261123.json` 与 `reports/all_maps_detail_round37_install_20261123.json`；总表 `reports/all_maps_details_final_20261122.json` 已同步到 `rounds=37 / total_added_props=182 / total_bsp_size_final=227,838,617`。")

# 4. 第三十七批正文，插在第三十六批之前
section = """## 第三十七批：旅客休息沙发、站台候车边桌、营地折叠桌与农场野餐桌（4 图 4 件）

- 目标：继续给高楼广场、地铁站台、海岛营地和农场院落补纯视觉生活/环境道具，只改 BSP 的 `ENTITIES` lump，不跑 `vbsp/vvis/vrad`，不动几何、PVS、nav、碰撞。
- 选图：第三十六批后 11 张图已全部 16 个 detail，无法再按“低计数”筛选；本批改按“最近未改动 + 空间分区补空”选 `skyscraper_c1`、`metro_c1`、`island_c1`、`wheat_c1`，主题定为“旅客休息沙发、站台候车边桌、营地折叠桌、农场野餐桌”。候选扫描分别得到 c1 352、m1 8、i1 137、wheat 475 个候选点。
- **wheat 模型三次试装**：首版 `round_table_umbrella002` 实拍只显示一个平躺的伞面、没有桌腿，像伞盖掉在地上；第二次换 `table_cafeteria`，桌面正常但模型自带一块明显的黑色方形假阴影，画面很脏；第三次换 `table_picnic`，桌面、桌腿和长凳都完整，阴影自然。每次试装都先从 `maps/_all_details_round37_backup_20261123` 恢复 wheat 的 VMF/BSP，再重新安装，没有在原地叠加多个 targetname。
- **m1 机位/落点**：边桌 `-1370 -1140` 夹在蓝色站台长椅与红扶手椅之间，最近长椅 80.6；环境 `-1240 -1040 -650 yaw200`，长椅在左前景、边桌居中、红椅与垃圾桶在右；细节 `-1260 -1090 -650 yaw200`，桌面与四腿完整。
- **c1 构图**：沙发 `-1870 -1730` 在行李堆与邮筒之间，最近 `luggage1` 130.0；环境 `-1650 -1650 650 yaw225`，沙发居中前景，出租车、邮筒、餐车同框；细节 `-1700 -1600 640 yaw225`，沙发完整、没有被出租车或邮筒切边。
- **i1 构图**：折叠桌 `1560 400` 在营地推车与丙烷罐之间，最近 `metal_cart` 100.0；环境 `1550 600 745 yaw270`，折叠桌在近景中央，烧烤炉、野餐桌、白椅、火烈鸟同框；细节 `1550 530 720 yaw270`，桌面和折叠腿完整。
- **wheat 构图**：最终野餐桌 `2060 2660` 在户外厕所东侧，最近 `outhouse002` 120.0；环境 `2050 2900 580 yaw270`，野餐桌居中，绿色旱厕、油泵、草垛、拖拉机同框；细节 `2050 2810 565 yaw270`，桌腿与长凳完整，没有黑块假阴影。

| 地图 | 新增实体 | 模型 | 落点 | yaw | 旁边参照 |
|---|---|---|---|---:|---|
| skyscraper_c1 | `c1_detail_sofa` | `models/props_interiors/sofa01.mdl` | `-1870 -1730 596.314` | 45 | 最近 `luggage1` 130.0；沙发在行李堆与邮筒之间，出租车作背景 |
| metro_c1 | `m1_detail_sidetable` | `models/props_interiors/side_table_square.mdl` | `-1370 -1140 -663.557` | 0 | 最近 `bench_indoor001a` 80.6；边桌夹在蓝长椅与红扶手椅之间 |
| island_c1 | `i1_detail_foldingtable` | `models/props_interiors/table_folding.mdl` | `1560 400 657.328` | 0 | 最近 `metal_cart` 100.0；折叠桌在推车、丙烷罐、烧烤炉之间 |
| wheat_c1 | `wheat_detail_patio` | `models/props_interiors/table_picnic.mdl` | `2060 2660 520.5` | 0 | 最近 `outhouse002` 120.0；野餐桌在旱厕东侧，油泵、草垛、拖拉机同框 |

- 四件全部 `prop_dynamic_override` / `solid=0` / `modelscale=1.0` / `fadedist=2000`；唯一 targetname 在 VMF 与 BSP 内各恰好 1 次。
- 模型 hull 约：c1 沙发 `44.0×110.1×40.2`（hull min z `-0.81`）；m1 边桌 `28.0×28.0×33.9`（hull min z `-1.94`）；i1 折叠桌 `40.5×91.3×34.1`（hull min z `-2.09`）；wheat 野餐桌 `56.7×82.4×36.0`（hull min z `-1.00`）。
- **安装与同步**：`install_round37.py` 只改四图 VMF/BSP 的 ENTITIES lump，安装前备份 `maps/_all_details_round37_backup_20261123`。`skyscraper_c1 / metro_c1 / wheat_c1` 用 `sync_round37_city.ps1` 同步游戏 `maps`；`island_c1` 用 `sync_round37_island.ps1` 更新 pack 内三张海岛 BSP、重打 `island_campaign.vpk`，并同步工作区/addons/pack 三份与游戏 loose 副本。
- **本批 BSP 变化（终态）**：
  - `skyscraper_c1 29,416,166 → 29,476,286 B`，ENT `59,798 → 60,110`（+312）。
  - `metro_c1 16,995,377 → 17,078,217 B`，ENT `82,497 → 82,825`（+328）。
  - `island_c1 7,543,152 → 7,574,435 B`，ENT `30,960 → 31,283`（+323）。
  - `wheat_c1 15,306,571 → 15,344,471 B`，ENT `37,579 → 37,895`（+316）。
- 单批 `+212,143 B / 0.0932%`；11 图 `227,626,474 → 227,838,617 B`；最初基准 `218,439,496 B`，累计 `+9,399,121 B / 4.3028%`；PVS 总 `32,439,014 B` 不变，四图 PVS 哈希 `66824D26 / 06C85AE5 / 05F641F6 / 4AB9FE11` 前后一致。BSP 增量主要是 ENTITIES 文本整体重写追加到文件尾部，不是 PVS/光照/几何变大。
- **海岛 VPK**：重打后 `52,234,029 → 52,265,312 B`，SHA256 `87D13E78A6381E6D34D46CEE91A923A2D4185994369411AB66F33C99EA62E3D2`；工作区/addons/pack 三份同哈希，包内 `island_c1 7,574,435 / 76EBF626…`、`island_c2 7,771,772 / 3F30FE96…`、`island_c3 10,513,584 / 089A1210…`，与工作区逐张一致。
- **落点终检**：`tool/check_round37_points.py` 输出 `all_ok=true`。c1 地面 `595.5`、最近行李 130.0、机位距离 236.5；m1 地面 `-666`、最近长椅 80.6、距离 164.1；i1 地面 `~655`、最近推车 100.0、距离 211.4；wheat 地面 `519.0`、最近旱厕 120.0、距离 243.4。四件包围盒全高采样无 SOLID，LOS/FOV/唯一性全 true。
- **结构校验**：`tool/verify_round37.py` 18 项 flags 全 true，包括 VMF/ENT 块唯一且字段一致、四条安装记录与当前 BSP/备份逐项吻合、四图 PVS 不变、除 ENTITIES 外无别的 lump 变化、四张图游戏副本逐字节一致、海岛 pack/VPK 一致、smoke 4/4、总 BSP/PVS/单批增量与预期一致、8 张终版截图和接触表存在、落点终检全绿。
- **smoke**：`reports/walk_run/smoke_round37_final2_20261123.log` 四行 `skyscraper_c1 / metro_c1 / island_c1 / wheat_c1` 均 `PASS | loaded=True | errors=`，4/4；smoke 前先读 `console.log`，`Host_Error=false / Engine_error=false`。
- **接触表**：`reports/walk_run/round37_contact_sheet.png` 为 2×4、1,240×1,532、3,146,147 B，左环境右细节：c1 旅客休息沙发、m1 站台候车边桌、i1 营地折叠桌、wheat 农场野餐桌。四件均在画面内，主体可读；c1 沙发与出租车/邮筒同框，m1 边桌虽小但桌面清楚，i1 折叠桌在近景中央，wheat 野餐桌桌腿和长凳完整。

- 计划：`reports/all_maps_detail_plan_round37_20261123.json`
- 候选：`reports/all_maps_detail_round37_candidates_20261123.json`
- 安装：`reports/all_maps_detail_round37_install_20261123.json`
- 落点终检：`reports/all_maps_detail_round37_points_20261123.json`（`all_ok=true`）
- 校验：`reports/all_maps_detail_round37_verify_20261123.json`（18 flags 全 true）
- 接触表：`reports/walk_run/round37_contact_sheet.png`

"""
anchor = "## 第三十六批：候车沙发茶几、站台蓝色邮筒、街角报刊箱与营地补给木箱（4 图 4 件）"
replace_once(anchor, section + anchor)

# 5. 编号审计
audit = """85. **第三十七批 smoke**：`skyscraper_c1`、`metro_c1`、`island_c1`、`wheat_c1` 4 图 `PASS`，日志 `smoke_round37_final2_20261123.log` 四行均 `loaded=True | errors=`；wheat 三次试装后的最终野餐桌已包含在内，smoke 前 `console.log` 无 `Host_Error` / `Engine Error`。

86. **第三十七批结构校验**：`tool/verify_round37.py` 逐张比对 4 个实体的 VMF/ENT 块（唯一 targetname、model、origin、yaw、classname），并复核 18 项 flags 全 true；总 BSP `227,838,617 B`、PVS `32,439,014 B`、单批 `+212,143 B` 均与预期一致；海岛 VPK `52,265,312 B / SHA256 87D13E78…`，三份同哈希，包内三张 BSP 与工作区一致；四条安装记录与备份/现状逐字节吻合。

87. **第三十七批落点终检**：`tool/check_round37_points.py` 输出 `all_ok=true`，四图 floor/no_solid/nearest/los/fov/unique 全 true；c1 地面 `595.5`、最近行李 `130.0`；m1 地面 `-666`、最近长椅 `80.6`；i1 地面 `~655`、最近推车 `100.0`；wheat 地面 `519.0`、最近旱厕 `120.0`。

88. **第三十七批计数复核**：`tool/count_detail_targets.py` 当前统计 11 张 VMF 中 targetname 含 `detail` 的实体为 **180 个**；其中本批 4 张各 17 个，其余 7 张各 16 个。加第一轮两台旧车 = **182 个**，与总表口径一致。
"""
anchor2 = "\n## 第一轮逐图明细（第二轮前基线）"
replace_once(anchor2, audit + anchor2)

# 6. 回滚记录
rollback = """
- 第三十七批 4 图原始（即第三十六批终态）：`maps/_all_details_round37_backup_20261123/*.bsp.before-round37.bsp|*.vmf.before-round37.vmf`（c1 29,416,166 / m1 16,995,377 / i1 7,543,152 / wheat 15,306,571；wheat 经历 `round_table_umbrella002` → `table_cafeteria` → `table_picnic` 三次试装，每次都从该备份恢复）。
- 第三十七批市区同步前副本：`maps/_all_details_round37_sync_backup_20261123/game_skyscraper_c1.before-round37.bsp`、`game_metro_c1.before-round37.bsp`、`game_wheat_c1.before-round37.bsp`。
- 第三十七批海岛旧 VPK 与 pack 旧 BSP：`maps/_all_details_round37_island_vpk_backup_20261123/pack_island_c*.before-round37.bsp`、`island_campaign.vpk.before-round37.vpk`、`island_campaign_addon.vpk.before-round37.vpk`、`pack_island_vpk.before-round37.vpk`。
- 第三十七批脚本：`tool/plan_round37.py`、`make_plan_round37.py`、`install_round37.py`、`sync_round37_city.ps1`、`sync_round37_island.ps1`、`check_round37_points.py`、`verify_round37.py`、`make_contact_round37.py`、`merge_round37_install.py`、`update_report_round37.py`。
- 第三十七批总表合并前备份：`reports/all_maps_details_final_20261122.json.before-round37`。
"""
text = text.rstrip() + "\n" + rollback

P.write_text(text, encoding="utf-8")
print("report updated", P.stat().st_size)
