# -*- coding: utf-8 -*-
"""更新 11 图细节优化报告：顶部总览、终态表、编号审计、第三十六批正文与回滚记录。"""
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
replace_once("# 11 图纯视觉细节批量优化（三十五轮，2026-11-23 终态）",
             "# 11 图纯视觉细节批量优化（三十六轮，2026-11-23 终态）")
replace_once("已完成三十五轮纯视觉细节优化", "已完成三十六轮纯视觉细节优化")
replace_once("累计 **172 个 detail 实体**", "累计 **176 个 detail 实体**")
replace_once("总实体 **174 个**", "总实体 **178 个**")
replace_once("第三十四批新增 4、第三十五批新增 4；", "第三十四批新增 4、第三十五批新增 4、第三十六批新增 4；")
replace_once("第三十五批 4 图 smoke **4/4 PASS**，日志无",
             "第三十五批 4 图 smoke **4/4 PASS**，第三十六批 4 图 smoke **4/4 PASS**，日志无")
replace_once("第三十五批海岛 i2 补营地木箱后重打为 `52,204,542 B / SHA256 CB5A06337A653A79FF28F5117130468FC4A986BC8F9D839A5B0240B39DB3A34E`；工作区包",
             "第三十五批海岛 i2 补营地木箱后重打为 `52,204,542 B / SHA256 CB5A06337A653A79FF28F5117130468FC4A986BC8F9D839A5B0240B39DB3A34E`；第三十六批海岛 i3 补营地木箱后重打为 `52,234,029 B / SHA256 F3940E020CCB60E7680F79A0F37EC2BE165A5F949916E9A2A680FBBA217B2104`；工作区包")
replace_once("11 图 BSP 总体积 `218,439,496 → 227,358,250 B`（**+8,918,754 B，约 4.0829%**）；",
             "11 图 BSP 总体积 `218,439,496 → 227,626,474 B`（**+9,186,978 B，约 4.2057%**）；")
replace_once("第三十五批 `227,139,009 → 227,358,250 B`，本轮 **+219,241 B，约 0.0965%**。增量全部",
             "第三十五批 `227,139,009 → 227,358,250 B`，本轮 **+219,241 B，约 0.0965%**；第三十六批 `227,358,250 → 227,626,474 B`，本轮 **+268,224 B，约 0.1180%**。增量全部")

# 2. FPS 说明两处
replace_all("第二十七批、第二十八批、第二十九批、第三十批、第三十一批、第三十二批、第三十三批、第三十四批、第三十五批各 4 个",
            "第二十七批、第二十八批、第二十九批、第三十批、第三十一批、第三十二批、第三十三批、第三十四批、第三十五批、第三十六批各 4 个", 2)
replace_all("不能把这条读数直接外推到 **174 个实体**。",
            "不能把这条读数直接外推到 **178 个实体**。", 2)

# 3. 当前 11 图终态表
replace_once("## 当前 11 图终态（174 个实体 + 第五批类名修正）",
             "## 当前 11 图终态（178 个实体 + 第五批类名修正）")
replace_once("| 地图 | 新增内容（三十五轮累计） | BSP 当前 (B) | PVS (B) | smoke |",
             "| 地图 | 新增内容（三十六轮累计） | BSP 当前 (B) | PVS (B) | smoke |")
replace_once("第三十三批 `sofa_chair01` 蓝色候车沙发椅 | 24,084,029 |",
             "第三十三批 `sofa_chair01` 蓝色候车沙发椅；第三十六批 `coffee_table_rectangular` 候车沙发茶几 | 24,176,315 |")
replace_once("第三十四批 `luggage1` 保洁角失物行李箱 | 22,946,035 |",
             "第三十四批 `luggage1` 保洁角失物行李箱；第三十六批 `mail_dropbox` 站台蓝色邮筒 | 23,026,161 |")
replace_once("第三十三批 `plastic_flamingo001` 广场购物车旁粉红火烈鸟 | 23,017,105 |",
             "第三十三批 `plastic_flamingo001` 广场购物车旁粉红火烈鸟；第三十六批 `newspaper_dispensers` 街角四联报刊箱 | 23,083,430 |")
replace_once("第三十三批 `bucket_tools02` 冰桶旁烧烤工具桶 | 10,484,097 |",
             "第三十三批 `bucket_tools02` 冰桶旁烧烤工具桶；第三十六批 `wood_crate002a` 营地补给木箱 | 10,513,584 |")
replace_once("| **合计** | **172 detail + 2 台旧车 = 174 个实体（含 1 个换模型）** | **227,358,250** | **32,439,014** | **4/4 第三十五批变更图 PASS** |",
             "| **合计** | **176 detail + 2 台旧车 = 178 个实体（含 1 个换模型）** | **227,626,474** | **32,439,014** | **4/4 第三十六批变更图 PASS** |")
replace_once("第三十五批取 `reports/all_maps_detail_round35_verify_20261123.json` 与 `reports/all_maps_detail_round35_install_20261123.json`；总表 `reports/all_maps_details_final_20261122.json` 已同步到 `rounds=35 / total_added_props=174 / total_bsp_size_final=227,358,250`。",
             "第三十五批取 `reports/all_maps_detail_round35_verify_20261123.json` 与 `reports/all_maps_detail_round35_install_20261123.json`；第三十六批取 `reports/all_maps_detail_round36_verify_20261123.json` 与 `reports/all_maps_detail_round36_install_20261123.json`；总表 `reports/all_maps_details_final_20261122.json` 已同步到 `rounds=36 / total_added_props=178 / total_bsp_size_final=227,626,474`。")

# 4. 第三十六批正文，插在第三十五批之前
section = """## 第三十六批：候车沙发茶几、站台蓝色邮筒、街角报刊箱与营地补给木箱（4 图 4 件）

- 目标：继续给地铁候车区、站台、废弃街角和海岛营地补纯视觉生活/环境道具，只改 BSP 的 `ENTITIES` lump，不跑 `vbsp/vvis/vrad`，不动几何、PVS、nav、碰撞。
- 选图：第三十五批后 detail 计数为 `c1 16 / c2 16 / c3 16 / m1 16 / m2 15 / m3 15 / maze 15 / i1 16 / i2 16 / i3 15 / wheat 16`，共 172。按“低计数且分布均匀”选 `metro_c2`、`metro_c3`、`maze_alone`、`island_c3`，主题定为“候车沙发茶几、站台蓝色邮筒、街角报刊箱、营地补给木箱”。候选扫描分别得到 m2 140、m3 18、maze 272、i3 84 个候选点。
- **m3 机位三次修正**：首版环境 `-2880 450 yaw250` 被一块蓝色波纹板挡住右半屏；第二版 `-2960 480 yaw265` 直接把机位放进波纹板内部，整屏全蓝；第三版 `-2920 400 yaw245`，邮筒居中、左侧长椅、右侧拖把桶与手推车，采用。细节仍为 `-2920 380 yaw241`。
- **i3 两次改点**：首版 `1860 1520 z839.73`，最近烧烤工具桶 90.0；实拍发现街灯杆 `1849.07 1487.21` 正好穿过木箱，环境和细节都不可用。改到 `1920 1450 z856.09`，位于野餐桌北侧约 94.3、避开街灯杆；环境 `1900 1270 yaw92`、细节 `1920 1320 yaw90`，木箱完整、野餐桌/白椅/烧烤桶同框。改点前先从 round36 安装前备份恢复 i3 的 VMF/BSP，再重装，没有原地移动 targetname。
- **m2 机位修正**：初版环境 `-2100 520 yaw270` 白色波纹墙占左半屏；改用西南向 `-2170 500 yaw295`，茶几与蓝色沙发、商业亭、长椅同框，桌面完整。细节仍为 `-2100 450 yaw270`，茶几居中、沙发在左、绿色垃圾桶在右。
- **maze 机位**：环境 `1900 1000 60 18 270`，四联报刊箱在街角消防栓旁、电气箱和立柱作背景；细节 `1900 860 45 25 265`，四个箱体可辨，Coach 静态模型站在箱后，有一点点遮挡但不影响主体识别。

| 地图 | 新增实体 | 模型 | 落点 | yaw | 旁边参照 |
|---|---|---|---|---:|---|
| metro_c2 | `m2_detail_coffeetable` | `models/props_interiors/coffee_table_rectangular.mdl` | `-2100 350 -670.5` | 90 | 最近蓝色沙发 100.0；茶几在沙发西侧，商业亭与长椅作背景 |
| metro_c3 | `m3_detail_mailbox` | `models/props_street/mail_dropbox.mdl` | `-2980 270 -665.352` | 270 | 最近站台长椅 89.4；邮筒在长椅西端，拖把桶与手推车在右 |
| maze_alone | `maze_detail_newspaper` | `models/props_street/newspaper_dispensers.mdl` | `1880 710 2.318` | 270 | 最近消防栓 110.1；四联报刊箱在街角立柱前，电气箱在旁 |
| island_c3 | `i3_detail_supplycrate` | `models/props_junk/wood_crate002a.mdl` | `1920 1450 856.09` | 15 | 最近野餐桌 94.3；木箱在桌北侧草坡，避开街灯杆，白椅/烧烤桶同框 |

- 四件全部 `prop_dynamic_override` / `solid=0` / `modelscale=1.0` / `fadedist=2000`；唯一 targetname 在 VMF 与 BSP 内各恰好 1 次。
- 模型 hull 约：m2 茶几 `64.8×124.6×44.2`（hull min z `-1.00`）；m3 邮筒 `26.4×25.9×53.8`（hull min z `-0.15`）；maze 报刊箱 `29.2×94.2×54.3`（hull min z `-1.82`）；i3 木箱 `42.1×70.2×41.9`（hull min z `-21.01`）。
- **安装与同步**：`install_round36.py` 只改四图 VMF/BSP 的 ENTITIES lump，安装前备份 `maps/_all_details_round36_backup_20261123`。`metro_c2 / c3 / maze_alone` 用 `sync_round36_city.ps1` 同步游戏 `maps`；`island_c3` 用 `sync_round36_island.ps1` 更新 pack 内三张海岛 BSP、重打 `island_campaign.vpk`，并同步工作区/addons/pack 三份与游戏 loose 副本。i3 第二次改点后重新安装并再次重打 VPK。
- **本批 BSP 变化（终态）**：
  - `metro_c2 24,084,029 → 24,176,315 B`，ENT `91,949 → 92,283`（+334），SHA1 以安装记录为准。
  - `metro_c3 22,946,035 → 23,026,161 B`，ENT `79,795 → 80,113`（+318）。
  - `maze_alone 23,017,105 → 23,083,430 B`，ENT `65,985 → 66,310`（+325）。
  - `island_c3 10,484,097 → 10,513,584 B`，ENT `29,153 → 29,472`（+319）。
- 单批 `+268,224 B / 0.1180%`；11 图 `227,358,250 → 227,626,474 B`；最初基准 `218,439,496 B`，累计 `+9,186,978 B / 4.2057%`；PVS 总 `32,439,014 B` 不变，四图 PVS 哈希 `C702489F / F276BA41 / 7E5EB64D / 05B8A75C` 前后一致。BSP 增量主要是 ENTITIES 文本整体重写追加到文件尾部，不是 PVS/光照/几何变大。
- **海岛 VPK**：重打后 `52,204,542 → 52,234,029 B`，SHA256 `F3940E020CCB60E7680F79A0F37EC2BE165A5F949916E9A2A680FBBA217B2104`；工作区/addons/pack 三份同哈希，包内 `island_c1 7,543,152 / CB8108EA…`、`island_c2 7,771,772 / 3F30FE96…`、`island_c3 10,513,584 / 089A1210…`，与工作区逐张一致。
- **落点终检**：`tool/check_round36_points.py` 输出 `all_ok=true`。m2 地面 `-672`、最近沙发 `100.0`、机位距离 `170.4`；m3 地面 `-666`、最近长椅 `89.4`、距离 `144.0`；maze 地面 `0.0`、最近消防栓 `110.1`、距离 `293.1`；i3 地面 `834.58`、最近野餐桌 `94.3`、距离 `182.7`。四件包围盒全高采样无 SOLID，LOS/FOV/唯一性全 true。
- **结构校验**：`tool/verify_round36.py` 18 项 flags 全 true，包括 VMF/ENT 块唯一且字段一致、四条安装记录与当前 BSP/备份逐项吻合、四图 PVS 不变、除 ENTITIES 外无别的 lump 变化、四张图游戏副本逐字节一致、海岛 pack/VPK 一致、smoke 4/4、总 BSP/PVS/单批增量与预期一致、8 张终版截图和接触表存在、落点终检全绿。
- **smoke**：`reports/walk_run/smoke_round36_final_20261123.log` 四行 `metro_c2 / metro_c3 / maze_alone / island_c3` 均 `PASS | loaded=True | errors=`，4/4；smoke 前先读 `console.log`，`Host_Error=false / Engine_error=false`。
- **接触表**：`reports/walk_run/round36_contact_sheet.png` 为 2×4、1,240×1,532、2,999,421 B，左环境右细节：m2 候车沙发茶几、m3 站台蓝色邮筒、maze 街角报刊箱、i3 营地补给木箱。四件均在画面内，主体可读。m2 茶几与沙发同框，白墙仍占左侧约三分之一；m3 邮筒居中，长椅与拖把桶清晰；maze 四个报刊箱可辨，Coach 静态模型有少量遮挡；i3 木箱最稳，桌、椅、桶、车同框。

- 计划：`reports/all_maps_detail_plan_round36_20261123.json`
- 候选：`reports/all_maps_detail_round36_candidates_20261123.json`
- 安装：`reports/all_maps_detail_round36_install_20261123.json`
- 落点终检：`reports/all_maps_detail_round36_points_20261123.json`（`all_ok=true`）
- 校验：`reports/all_maps_detail_round36_verify_20261123.json`（18 flags 全 true）
- 接触表：`reports/walk_run/round36_contact_sheet.png`

"""
anchor = "## 第三十五批：广场街边小圆桌、喷泉旁绿植、站台候车白椅与营地补给木箱（4 图 4 件）"
replace_once(anchor, section + anchor)

# 5. 编号审计
audit = """
81. **第三十六批 smoke**：`metro_c2`、`metro_c3`、`maze_alone`、`island_c3` 4 图 `PASS`，日志 `smoke_round36_final_20261123.log` 四行均 `loaded=True | errors=`；i3 第二次改点已包含在内，smoke 前 `console.log` 无 `Host_Error` / `Engine Error`。

82. **第三十六批结构校验**：`tool/verify_round36.py` 逐张比对 4 个实体的 VMF/ENT 块（唯一 targetname、model、origin、yaw、classname），并复核 18 项 flags 全 true；总 BSP `227,626,474 B`、PVS `32,439,014 B`、单批 `+268,224 B` 均与预期一致；海岛 VPK `52,234,029 B / SHA256 F3940E02…`，三份同哈希，包内三张 BSP 与工作区一致；四条安装记录与备份/现状逐字节吻合。

83. **第三十六批落点终检**：`tool/check_round36_points.py` 输出 `all_ok=true`，四图 floor/no_solid/nearest/los/fov/unique 全 true；m2 地面 `-672`、最近沙发 `100.0`；m3 地面 `-666`、最近长椅 `89.4`；maze 地面 `0.0`、最近消防栓 `110.1`；i3 地面 `834.58`、最近野餐桌 `94.3`。

84. **第三十六批计数复核**：`tool/count_detail_targets.py` 当前统计 11 张 VMF 中 targetname 含 `detail` 的实体为 **176 个**；加第一轮两台旧车 = **178 个**，与总表口径一致。逐图计数 11 张全部 16 个。
"""
anchor2 = "\n## 第一轮逐图明细（第二轮前基线）"
replace_once(anchor2, audit + anchor2)

# 6. 回滚记录
rollback = """
- 第三十六批 4 图原始（即第三十五批终态）：`maps/_all_details_round36_backup_20261123/*.bsp.before-round36.bsp|*.vmf.before-round36.vmf`（m2 24,084,029 / m3 22,946,035 / maze 23,017,105 / i3 10,484,097；i3 经历 1860 1520 到 1920 1450 的二次改点）。
- 第三十六批市区同步前副本：`maps/_all_details_round36_sync_backup_20261123/game_metro_c2.before-round36.bsp`、`game_metro_c3.before-round36.bsp`、`game_maze_alone.before-round36.bsp`。
- 第三十六批海岛旧 VPK 与 pack 旧 BSP：`maps/_all_details_round36_island_vpk_backup_20261123/pack_island_c*.before-round36.bsp`、`island_campaign.vpk.before-round36.vpk`、`island_campaign_addon.vpk.before-round36.vpk`、`pack_island_vpk.before-round36.vpk`。
- 第三十六批脚本：`tool/plan_round36.py`、`make_plan_round36.py`、`install_round36.py`、`sync_round36_city.ps1`、`sync_round36_island.ps1`、`check_round36_points.py`、`verify_round36.py`、`make_contact_round36.py`、`merge_round36_reports.py`、`update_report_round36.py`。
- 第三十六批总表合并前备份：`reports/all_maps_details_final_20261122.json.before-round36`。
"""
text = text.rstrip() + "\n" + rollback

P.write_text(text, encoding="utf-8")
print("report updated", P.stat().st_size)
