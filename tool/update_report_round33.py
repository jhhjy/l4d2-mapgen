# -*- coding: utf-8 -*-
"""更新 11 图细节优化报告：顶部总览、终态表、编号审计、第三十三批正文与回滚记录。"""
from __future__ import annotations

from pathlib import Path

P = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\11图细节优化_20261122.md")
text = P.read_text(encoding="utf-8")


def replace_once(old: str, new: str) -> None:
    """要求旧串只出现一次，避免改错历史段落。"""
    global text
    n = text.count(old)
    if n != 1:
        raise SystemExit(f"替换次数异常（{n}）：{old[:60]}")
    text = text.replace(old, new, 1)


def replace_all(old: str, new: str, expected: int) -> None:
    """允许精确出现的多处替换。"""
    global text
    n = text.count(old)
    if n != expected:
        raise SystemExit(f"批量替换次数异常（{n} != {expected}）：{old[:60]}")
    text = text.replace(old, new)


# 1. 标题与顶部结论
replace_once("# 11 图纯视觉细节批量优化（三十二轮，2026-11-23 终态）",
             "# 11 图纯视觉细节批量优化（三十三轮，2026-11-23 终态）")
replace_once("已完成三十二轮纯视觉细节优化", "已完成三十三轮纯视觉细节优化")
replace_once("累计 **160 个 detail 实体**", "累计 **164 个 detail 实体**")
replace_once("总实体 **162 个**", "总实体 **166 个**")
replace_once("第三十二批新增 4；另把", "第三十二批新增 4、第三十三批新增 4；另把")
replace_once("第三十二批 4 图 smoke **4/4 PASS**，日志无",
             "第三十二批 4 图 smoke **4/4 PASS**，第三十三批 4 图 smoke **4/4 PASS**，日志无")
replace_once("第三十二批不动海岛，VPK 仍保持该值；工作区包",
             "第三十三批海岛 i2/i3 改动后重打为 `52,145,406 B / SHA256 056AF118B0929E72CB47D3CCA4CC1806104BB61B629A418DAE5367FCA1E60F58`；工作区包")
replace_once("11 图 BSP 总体积 `218,439,496 → 226,715,878 B`（**+8,276,382 B，约 3.7889%**）；",
             "11 图 BSP 总体积 `218,439,496 → 226,930,822 B`（**+8,491,326 B，约 3.8873%**）；")
replace_once("第三十二批 `226,466,276 → 226,715,878 B`，本轮 **+249,602 B，约 0.1102%**。增量全部",
             "第三十二批 `226,466,276 → 226,715,878 B`，本轮 **+249,602 B，约 0.1102%**；第三十三批 `226,715,878 → 226,930,822 B`，本轮 **+214,944 B，约 0.0948%**。增量全部")

# 2. FPS 说明两处：顶部结论与 FPS 小节
replace_all("第二十七批、第二十八批、第二十九批、第三十批、第三十一批、第三十二批各 4 个",
            "第二十七批、第二十八批、第二十九批、第三十批、第三十一批、第三十二批、第三十三批各 4 个", 2)
replace_all("不能把这条读数直接外推到 **162 个实体**。",
            "不能把这条读数直接外推到 **166 个实体**。", 2)

# 3. 当前 11 图终态表
replace_once("## 当前 11 图终态（162 个实体 + 第五批类名修正）",
             "## 当前 11 图终态（166 个实体 + 第五批类名修正）")
replace_once("| 地图 | 新增内容（三十二轮累计） | BSP 当前 (B) | PVS (B) | smoke |",
             "| 地图 | 新增内容（三十三轮累计） | BSP 当前 (B) | PVS (B) | smoke |")
replace_once("第三十一批 `mopbucket01` 行李堆西南侧拖把桶 | 23,992,066 |",
             "第三十一批 `mopbucket01` 行李堆西南侧拖把桶；第三十三批 `sofa_chair01` 蓝色候车沙发椅 | 24,084,029 |")
replace_once("第二十八批 `standing_tarp_tall` 撤离蒙布堆 | 22,951,120 |",
             "第二十八批 `standing_tarp_tall` 撤离蒙布堆；第三十三批 `plastic_flamingo001` 广场购物车旁粉红火烈鸟 | 23,017,105 |")
replace_once("第三十批 `garbage_can002` 野餐桌旁金属垃圾桶 | 7,715,769 |",
             "第三十批 `garbage_can002` 野餐桌旁金属垃圾桶；第三十三批 `plastic_basin002` 营地睡袋旁浅蓝洗漱盆 | 7,743,611 |")
replace_once("第三十一批 `bbq_grill` 野餐桌东北烧烤炉 | 10,454,943 |",
             "第三十一批 `bbq_grill` 野餐桌东北烧烤炉；第三十三批 `bucket_tools02` 冰桶旁烧烤工具桶 | 10,484,097 |")
replace_once("| **合计** | **160 detail + 2 台旧车 = 162 个实体（含 1 个换模型）** | **226,715,878** | **32,439,014** | **4/4 第三十二批变更图 PASS** |",
             "| **合计** | **164 detail + 2 台旧车 = 166 个实体（含 1 个换模型）** | **226,930,822** | **32,439,014** | **4/4 第三十三批变更图 PASS** |")
replace_once("第三十二批取 `reports/all_maps_detail_round32_verify_20261123.json` 与 `reports/all_maps_detail_round32_install_20261123.json`；总表 `reports/all_maps_details_final_20261122.json` 已同步到 `rounds=32 / total_added_props=162 / total_bsp_size_final=226,715,878`。",
             "第三十二批取 `reports/all_maps_detail_round32_verify_20261123.json` 与 `reports/all_maps_detail_round32_install_20261123.json`；第三十三批取 `reports/all_maps_detail_round33_verify_20261123.json` 与 `reports/all_maps_detail_round33_install_20261123.json`；总表 `reports/all_maps_details_final_20261122.json` 已同步到 `rounds=33 / total_added_props=166 / total_bsp_size_final=226,930,822`。")

# 4. 第三十三批正文，插在第三十二批之后、第三十一批之前
section = """## 第三十三批：站台休息角、广场火烈鸟与海岛营地（4 图 4 件）

- 目标：继续给地铁站台、迷宫广场和海岛营地补纯视觉生活/环境道具，只改 BSP 的 `ENTITIES` lump，不跑 `vbsp/vvis/vrad`，不动几何、PVS、nav、碰撞。
- 选图：第三十二批后 detail 计数为 `c1 15 / c2 15 / c3 15 / m1 15 / m2 14 / m3 14 / maze 14 / i1 15 / i2 14 / i3 14 / wheat 15`。从 14 件里选 `metro_c2 / metro_c3 / maze_alone / island_c2`，主题定为“站台休息角、广场遗落火烈鸟、营地洗漱盆”。
- **m3 矮桌废弃**：`models/props_interiors/coffee_table_rectangular.mdl` 初装 `-2370 420 -670.5 / yaw 0`，东侧机位被红白巨柱压住，北侧机位落到屋顶/外侧，`-2150 480` 与 `-2240 420` 也只看到柱脚或大箱体，连续几次没有可用构图。已回滚 m3 到安装前 BSP/VMF，m3 终态保持 14 件、BSP 回到 `22,866,227 B / SHA1 EC3EFF62…`，本批第四件改用同样 14 件的 `island_c3`。
- **i3 落点迭代**：工具桶先在烧烤炉北侧 `2030 1320 / 867.86` 试装，实拍落在空草坡、离营地太远；改到烤炉东侧 `2200 1480 / 859.66`，警车占满前景；第三次回滚后落到冰桶西侧 `1860 1610 / 842.93`，环境图能同时框住冰桶、野餐桌、白椅和营火区，细节图主体完整。m2 沙发椅也试过 `-1860 430`（贴墙约10）、`-1680 440`（正对大墙），最终环境 `-1945 500 -610 18 270`、细节 `-1945 420 -660 20 245`；i2 环境改从东侧 `-1450 -2150 1275 18 183` 避开原前景水泥块，细节改从正南 `-1660 -2050 1230 34 270`。

| 地图 | 新增实体 | 模型 | 落点 | yaw | 旁边参照 |
|---|---|---|---|---:|---|
| metro_c2 | `m2_detail_sofa` | `models/props_interiors/sofa_chair01.mdl` | `-2000 350 -670.5` | 90 | 候车长椅北侧约 130.0，沙发朝向站台；环境机位在走廊中线，左右墙仍占边 |
| maze_alone | `maze_detail_flamingo` | `models/props_urban/plastic_flamingo001.mdl` | `2100 2110 0.5` | 180 | 广场购物车东南约 140.0，火烈鸟与购物车、轮椅、消防栓同框 |
| island_c2 | `i2_detail_washbasin` | `models/props_urban/plastic_basin002.mdl` | `-1660 -2160 1220.463` | 0 | 营地睡袋西侧约 125.3，浅蓝盆体在营地平台边 |
| island_c3 | `i3_detail_toolbucket` | `models/props_interiors/bucket_tools02.mdl` | `1860 1610 842.93` | 0 | 冰桶西侧约 64.0，翻倒工具桶在冰桶、野餐桌、白椅和营火区之间 |

- 四件全部 `prop_dynamic_override` / `solid=0` / `modelscale=1.0` / `fadedist=2000`；唯一 targetname 在 VMF 与 BSP 内各恰好 1 次。
- **安装与同步**：`install_round33.py` 只改四图 VMF/BSP 的 ENTITIES lump，安装前备份 `maps/_all_details_round33_backup_20261123`。m2/maze 用 `sync_round33_city.ps1` 同步游戏 `maps`；i2/i3 用 `sync_round33_island.ps1` 更新 pack 内三张海岛 BSP、重打 `island_campaign.vpk`，并同步工作区/addons/pack 三份与游戏 loose 副本。m3 废弃后回滚并重新同步游戏 `metro_c3.bsp`。
- **本批 BSP 变化（终态）**：
  - `metro_c2 23,992,066 → 24,084,029 B`，ENT `91,634 → 91,949`，SHA1 `C0BD62DB188A34BD7E822800260E89F0FE1644CA`。
  - `maze_alone 22,951,120 → 23,017,105 B`，ENT `65,664 → 65,985`，SHA1 `F48F40E771389577B7E95EEEB7EC2742B2BC0042`。
  - `island_c2 7,715,769 → 7,743,611 B`，ENT `27,513 → 27,835`，SHA1 `DEDC791BD30711C12C70E5C3FABB7461434002E4`。
  - `island_c3 10,454,943 → 10,484,097 B`，ENT `28,831 → 29,153`，SHA1 `61235CE6847BAA332693BB5B5EA9FEEF93AF0813`。
  - `metro_c3` 回滚后保持 `22,866,227 B / SHA1 EC3EFF62…`；废弃矮桌版本 `22,946,045 B` 只留在 v1 安装记录。
- 单批 `+214,944 B / 0.0948%`；11 图 `226,715,878 → 226,930,822 B`；最初基准 `218,439,496 B`，累计 `+8,491,326 B / 3.8873%`；PVS 总 `32,439,014 B` 不变，四图 PVS 哈希 `C702489F / 7E5EB64D / D24A4FD5 / 05B8A75C` 前后一致，m3 `F276BA41` 回滚后也不变。
- **海岛 VPK**：重打后 `52,116,252 → 52,145,406 B`，SHA256 `056AF118B0929E72CB47D3CCA4CC1806104BB61B629A418DAE5367FCA1E60F58`；工作区/addons/pack 三份同哈希，包内 `island_c1 7,512,177 / 873DEA22…`、`island_c2 7,743,611 / DEDC791B…`、`island_c3 10,484,097 / 61235CE6…`，与工作区逐张一致。
- **落点终检**：`tool/check_round33_points.py` 输出 `all_ok=true`。m2 地面 `-672`、最近长椅 `130.0`、机位距离 `164.8`；maze 地面 `0.0`、最近购物车 `140.0`、距离 `261.1`；i2 地面 `1218.963`、最近睡袋 `125.3`、距离 `213.1`；i3 地面 `841.322`、最近冰桶 `64.0`、距离 `192.1`。四件包围盒全高采样无 SOLID，LOS/FOV/唯一性全 true。
- **结构校验**：`tool/verify_round33.py` 16 项 flags 全 true，包括 VMF/ENT 块唯一且字段一致、四图 PVS 不变、除 ENTITIES 外无别的 lump 变化、四图游戏副本逐字节一致、海岛 pack/VPK 一致、smoke 4/4、总 BSP/PVS/单批增量与预期一致、8 张终版截图和接触表存在。
- **smoke**：`reports/walk_run/smoke_round33_final_20261123.log` 四行 `metro_c2 / maze_alone / island_c2 / island_c3` 均 `PASS | loaded=True | errors=`，4/4；smoke 前先读 `console.log`，`Host_Error=false / Engine_error=false`。
- **实拍机位**：m2 环境 `-1945 500 -610 18 270`、细节 `-1945 420 -660 20 245`；maze 环境 `1950 1900 60 18 70`、细节 `1980 2020 55 12 37`；i2 环境 `-1450 -2150 1275 18 183`、细节 `-1660 -2050 1230 34 270`；i3 环境 `1680 1610 930 18 0`、细节 `1750 1610 890 32 0`。m2 环境因走廊只有约 5.2m 宽，左右墙仍占边，但沙发、长椅、售货台关系可读；i2 环境左下有水泥块、右侧有红色尸体，洗漱盆主体清楚；i3 细节俯角加到 32，工具桶翻倒姿态和散落工具完整入画。
- **接触表**：`reports/walk_run/round33_contact_sheet.png` 为 2×4，左环境右细节：m2 候车沙发椅、maze 广场粉红火烈鸟、i2 营地洗漱盆、i3 冰桶旁工具桶；已目视确认四件均在画面内，主体可读。

- 计划：`reports/all_maps_detail_plan_round33_20261123.json`（v1 保留 `.v1`，含已废弃的 m3 矮桌）
- 候选：`reports/all_maps_detail_round33_candidates_20261123.json`、`reports/all_maps_detail_round33_i3_candidates_20261123.json`
- 安装：`reports/all_maps_detail_round33_install_20261123.json`（v1 为 m2/m3/maze/i2 初版）
- 落点终检：`reports/all_maps_detail_round33_points_20261123.json`（`all_ok=true`）
- 校验：`reports/all_maps_detail_round33_verify_20261123.json`（16 flags 全 true）
- 接触表：`reports/walk_run/round33_contact_sheet.png`

"""
anchor = "## 第三十一批：站台保洁 + 海岛营地炊事与对坐（4 图 4 件）"
replace_once(anchor, section + anchor)

# 5. 编号审计
audit = """
69. **第三十三批 smoke**：`metro_c2`、`maze_alone`、`island_c2`、`island_c3` 4 图 `PASS`，日志 `smoke_round33_final_20261123.log` 四行均 `loaded=True | errors=`；m3 因矮桌废弃未列入终态 smoke。

70. **第三十三批结构校验**：`tool/verify_round33.py` 逐张比对 4 个实体的 VMF/ENT 块（唯一 targetname、model、origin、yaw、classname），并复核 16 项 flags 全 true；总 BSP `226,930,822 B`、PVS `32,439,014 B`、单批 `+214,944 B` 均与预期一致；海岛 VPK `52,145,406 B / SHA256 056AF118…`，三份同哈希，包内三张 BSP 与工作区一致。

71. **第三十三批落点终检**：`tool/check_round33_points.py` 输出 `all_ok=true`，四图 floor/no_solid/nearest/los/fov/unique 全 true；m2 地面 `-672`、最近长椅 `130.0`；maze 地面 `0.0`、最近购物车 `140.0`；i2 地面 `1218.963`、最近睡袋 `125.3`；i3 地面 `841.322`、最近冰桶 `64.0`。

72. **第三十三批计数复核**：`tool/count_detail_targets.py` 当前统计 11 张 VMF 中 targetname 含 `detail` 的实体为 **164 个**；加第一轮两台旧车 = **166 个**，与总表口径一致。逐图计数 `c1 15 / c2 15 / c3 15 / m1 15 / m2 15 / m3 14 / maze 15 / i1 15 / i2 15 / i3 15 / wheat 15`；m3 仍是唯一 14。
"""
anchor2 = "\n## 第一轮逐图明细（第二轮前基线）"
replace_once(anchor2, audit + anchor2)

# 6. 回滚记录
rollback = """
- 第三十三批 4 图原始（即第三十二批终态）：`maps/_all_details_round33_backup_20261123/*.bsp.before-round33.bsp|*.vmf.before-round33.vmf`（m2 23,992,066 / m3 22,866,227 / maze 22,951,120 / i2 7,715,769 / i3 10,454,943；m3 与 i3 均经历多次回滚重建）。
- 第三十三批市区同步前副本：`maps/_all_details_round33_sync_backup_20261123/game_metro_c2.before-round33.bsp`、`game_metro_c3.before-round33.bsp`、`game_maze_alone.before-round33.bsp`。
- 第三十三批海岛旧 VPK 与 pack 旧 BSP：`maps/_all_details_round33_island_vpk_backup_20261123/pack_island_c*.before-round33.bsp`、`island_campaign.vpk.before-round33.vpk`、`island_campaign_addon.vpk.before-round33.vpk`、`pack_island_vpk.before-round33.vpk`。
- 第三十三批脚本：`tool/plan_round33.py`、`make_plan_round33.py`、`install_round33.py`、`sync_round33_city.ps1`、`sync_round33_island.ps1`、`plan_round33_i3.py`、`make_plan_round33_v2.py`、`merge_round33_install.py`、`check_round33_points.py`、`verify_round33.py`、`make_contact_round33.py`、`merge_round33_reports.py`、`update_report_round33.py`、`dump_round33_props.py`、`dump_all_round33_props.py`、`scan_m2_open.py`、`scan_m2_points.py`、`scan_m2_walls.py`、`scan_m3_open.py`、`probe_round33_models.py`。
- 第三十三批总表合并前备份：`reports/all_maps_details_final_20261122.json.before-round33`；v1 计划/安装记录：`reports/all_maps_detail_plan_round33_20261123.json.v1`、`reports/all_maps_detail_round33_install_20261123.json.v1`。
"""
text = text.rstrip() + "\n" + rollback

P.write_text(text, encoding="utf-8")
print("report updated", P.stat().st_size)
