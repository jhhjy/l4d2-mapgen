# -*- coding: utf-8 -*-
"""更新 11 图细节优化报告：顶部总览、终态表、编号审计、第三十五批正文与回滚记录。"""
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
replace_once("# 11 图纯视觉细节批量优化（三十四轮，2026-11-23 终态）",
             "# 11 图纯视觉细节批量优化（三十五轮，2026-11-23 终态）")
replace_once("已完成三十四轮纯视觉细节优化", "已完成三十五轮纯视觉细节优化")
replace_once("累计 **168 个 detail 实体**", "累计 **172 个 detail 实体**")
replace_once("总实体 **170 个**", "总实体 **174 个**")
replace_once("第三十四批新增 4；另把", "第三十四批新增 4、第三十五批新增 4；另把")
replace_once("第三十四批 4 图 smoke **4/4 PASS**，日志无",
             "第三十四批 4 图 smoke **4/4 PASS**，第三十五批 4 图 smoke **4/4 PASS**，日志无")
replace_once("第三十四批海岛 i1 补丙烷气罐后重打为 `52,176,381 B / SHA256 B663F1DD540D4BF2A12F984158F1BACD8FB7DE65FE04EAF7BCB3FA4363765DBF`；工作区包",
             "第三十四批海岛 i1 补丙烷气罐后重打为 `52,176,381 B / SHA256 B663F1DD540D4BF2A12F984158F1BACD8FB7DE65FE04EAF7BCB3FA4363765DBF`；第三十五批海岛 i2 补营地木箱后重打为 `52,204,542 B / SHA256 CB5A06337A653A79FF28F5117130468FC4A986BC8F9D839A5B0240B39DB3A34E`；工作区包")
replace_once("11 图 BSP 总体积 `218,439,496 → 227,139,009 B`（**+8,699,513 B，约 3.9826%**）；",
             "11 图 BSP 总体积 `218,439,496 → 227,358,250 B`（**+8,918,754 B，约 4.0829%**）；")
replace_once("第三十四批 `226,930,822 → 227,139,009 B`，本轮 **+208,187 B，约 0.0917%**。增量全部",
             "第三十四批 `226,930,822 → 227,139,009 B`，本轮 **+208,187 B，约 0.0917%**；第三十五批 `227,139,009 → 227,358,250 B`，本轮 **+219,241 B，约 0.0965%**。增量全部")

# 2. FPS 说明两处
replace_all("第二十七批、第二十八批、第二十九批、第三十批、第三十一批、第三十二批、第三十三批、第三十四批各 4 个",
            "第二十七批、第二十八批、第二十九批、第三十批、第三十一批、第三十二批、第三十三批、第三十四批、第三十五批各 4 个", 2)
replace_all("不能把这条读数直接外推到 **170 个实体**。",
            "不能把这条读数直接外推到 **174 个实体**。", 2)

# 3. 当前 11 图终态表
replace_once("## 当前 11 图终态（170 个实体 + 第五批类名修正）",
             "## 当前 11 图终态（174 个实体 + 第五批类名修正）")
replace_once("| 地图 | 新增内容（三十四轮累计） | BSP 当前 (B) | PVS (B) | smoke |",
             "| 地图 | 新增内容（三十五轮累计） | BSP 当前 (B) | PVS (B) | smoke |")
replace_once("第三十二批 `chair01` 废弃出租车旁木椅 | 33,941,241 |",
             "第三十二批 `chair01` 废弃出租车旁木椅；第三十五批 `round_table001` 街边小圆桌 | 33,997,063 |")
replace_once("第三十二批 `teddy_bear` 喷泉前玩具熊 | 35,744,126 |",
             "第三十二批 `teddy_bear` 喷泉前玩具熊；第三十五批 `urban_pot_fancy01` 喷泉旁绿植 | 35,796,883 |")
replace_once("第三十二批 `line_post` 候车长椅东侧排队柱 | 16,912,876 |",
             "第三十二批 `line_post` 候车长椅东侧排队柱；第三十五批 `plastic_chair001` 站台候车白椅 | 16,995,377 |")
replace_once("第三十三批 `plastic_basin002` 营地睡袋旁浅蓝洗漱盆 | 7,743,611 |",
             "第三十三批 `plastic_basin002` 营地睡袋旁浅蓝洗漱盆；第三十五批 `wood_crate002a` 营地补给木箱 | 7,771,772 |")
replace_once("| **合计** | **168 detail + 2 台旧车 = 170 个实体（含 1 个换模型）** | **227,139,009** | **32,439,014** | **4/4 第三十四批变更图 PASS** |",
             "| **合计** | **172 detail + 2 台旧车 = 174 个实体（含 1 个换模型）** | **227,358,250** | **32,439,014** | **4/4 第三十五批变更图 PASS** |")
replace_once("第三十四批取 `reports/all_maps_detail_round34_verify_20261123.json` 与 `reports/all_maps_detail_round34_install_20261123.json`；总表 `reports/all_maps_details_final_20261122.json` 已同步到 `rounds=34 / total_added_props=170 / total_bsp_size_final=227,139,009`。",
             "第三十四批取 `reports/all_maps_detail_round34_verify_20261123.json` 与 `reports/all_maps_detail_round34_install_20261123.json`；第三十五批取 `reports/all_maps_detail_round35_verify_20261123.json` 与 `reports/all_maps_detail_round35_install_20261123.json`；总表 `reports/all_maps_details_final_20261122.json` 已同步到 `rounds=35 / total_added_props=174 / total_bsp_size_final=227,358,250`。")

# 4. 第三十五批正文，插在第三十四批之后、第三十一批之前
section = """## 第三十五批：广场街边小圆桌、喷泉旁绿植、站台候车白椅与营地补给木箱（4 图 4 件）

- 目标：继续给高楼广场、喷泉、地铁站台和海岛营地补纯视觉生活/环境道具，只改 BSP 的 `ENTITIES` lump，不跑 `vbsp/vvis/vrad`，不动几何、PVS、nav、碰撞。
- 选图：第三十四批后 detail 计数为 `c1 16 / c2 15 / c3 15 / m1 15 / m2 15 / m3 15 / maze 15 / i1 16 / i2 15 / i3 15 / wheat 16`，共 168。按“低计数 + 避开刚改过的 m3”选 `skyscraper_c2`、`skyscraper_c3`、`metro_c1`、`island_c2`，主题定为“街边小圆桌、喷泉旁绿植、站台候车白椅、营地补给木箱”。候选扫描分别得到 c2 346、c3 358、m1 8、i2 387 个候选点。
- **m1 三次改件与贴地修正**：
  - 首版 `m1_detail_suitcase` 行李箱 `-1370 -1140 -665.5 yaw20`。环境图前景被大木箱压住，行李箱在暗色湿地面里又暗又小，细节图对比度低，弃用。
  - 第二版在同一位置改白色塑料候车椅，结果白椅被蓝长椅和排队柱夹住，细节图被长椅完全挡住，弃用。
  - 第三版西移到 `-1520 -1140`，位于红扶手椅西南约 80.6。环境图里白椅、红扶手椅、蓝长椅、垃圾桶同框；细节图白椅完整居中、红椅作前景，可用。
  - 中途发现 `make_plan_round35.py` 仍沿用候选表的 `luggage1` 模型，只换了 targetname；修正为先写 `choice.model`，再重装为 `plastic_chair001`。
  - `plastic_chair001` 的 hull min z 为 `-1.737686`，初版 z `-665.5` 会让椅脚穿地约 1.24；按地面 `-666` 反算 z `-664.262`，落点终检 `floor=true`。每次改点都先恢复 round35 安装前 VMF/BSP 再重装，没有原地移动 targetname。
- **c2 / c3 / i2 机位**：c2 环境 `1200 2000 420 18 350`、细节 `1250 1980 410 24 350`，白色圆桌完整居中，木椅和出租车在后方；c3 环境 `1150 2080 435 15 340`、细节 `1250 2050 420 18 338`，喷泉居中、绿植在喷泉右后、掀背车在右；i2 环境 `-1800 -1350 1280 18 270`、细节 `-1800 -1470 1260 28 270`，木箱在营地前景、野餐桌/白椅/睡袋/营火同框。

| 地图 | 新增实体 | 模型 | 落点 | yaw | 旁边参照 |
|---|---|---|---|---:|---|
| skyscraper_c2 | `c2_detail_plazatable` | `models/props_urban/round_table001.mdl` | `1400 1930 376.75` | 0 | 最近木椅 110.0；白色圆桌在广场空地，出租车与楼体作背景 |
| skyscraper_c3 | `c3_detail_fountainpot` | `models/props_foliage/urban_pot_fancy01.mdl` | `1510 1950 380.695` | 0 | 最近喷泉 141.4；绿植在喷泉右侧，掀背车在右 |
| metro_c1 | `m1_detail_whitechair` | `models/props_urban/plastic_chair001.mdl` | `-1520 -1140 -664.262` | 20 | 最近红扶手椅 80.6；白椅与蓝长椅、红椅形成临时候车角 |
| island_c2 | `i2_detail_supplycrate` | `models/props_junk/wood_crate002a.mdl` | `-1850 -1590 1226.612` | 0 | 最近垃圾桶 130.0；木箱在营地北侧，野餐桌/白椅/营火同框 |

- 四件全部 `prop_dynamic_override` / `solid=0` / `modelscale=1.0` / `fadedist=2000`；唯一 targetname 在 VMF 与 BSP 内各恰好 1 次。
- 模型 hull 约：c2 圆桌 `82.6×86.8×40.7`；c3 绿植 `40.3×53.0×76.5`；m1 白椅 `33.0×32.8×47.9`（hull min z `-1.74`）；i2 木箱 `42.1×70.2×41.9`。
- **安装与同步**：`install_round35.py` 只改四图 VMF/BSP 的 ENTITIES lump，安装前备份 `maps/_all_details_round35_backup_20261123`。`skyscraper_c2 / c3 / metro_c1` 用 `sync_round35_city.ps1` 同步游戏 `maps`；`island_c2` 用 `sync_round35_island.ps1` 更新 pack 内三张海岛 BSP、重打 `island_campaign.vpk`，并同步工作区/addons/pack 三份与游戏 loose 副本。m1 四次重装均从备份恢复后执行，并重新同步。
- **本批 BSP 变化（终态）**：
  - `skyscraper_c2 33,941,241 → 33,997,063 B`，ENT `55,497 → 55,815`（+318），SHA1 `B5D5F262FC95C6A5DBA02C5D361EA2ED13527538`。
  - `skyscraper_c3 35,744,126 → 35,796,883 B`，ENT `52,430 → 52,755`（+325），SHA1 `B7BC17ADA0638E96CC659E9632590FDD726AAE50`。
  - `metro_c1 16,912,876 → 16,995,377 B`，ENT `82,172 → 82,497`（+325），SHA1 `BF5B912DED2C1ECAE07686A40E7ED0111D3FF01C`。
  - `island_c2 7,743,611 → 7,771,772 B`，ENT `27,835 → 28,156`（+321），SHA1 `3F30FE96A430F2E6B0D8E8DF9BEB6A62F742EA1E`。
- 单批 `+219,241 B / 0.0965%`；11 图 `227,139,009 → 227,358,250 B`；最初基准 `218,439,496 B`，累计 `+8,918,754 B / 4.0829%`；PVS 总 `32,439,014 B` 不变，四图 PVS 哈希 `A11DAE0D / 2F332D05 / 06C85AE5 / D24A4FD5` 前后一致。BSP 增量主要是 ENTITIES 文本整体重写追加到文件尾部，不是 PVS/光照/几何变大。
- **海岛 VPK**：重打后 `52,176,381 → 52,204,542 B`，SHA256 `CB5A06337A653A79FF28F5117130468FC4A986BC8F9D839A5B0240B39DB3A34E`；工作区/addons/pack 三份同哈希，包内 `island_c1 7,543,152 / CB8108EA…`、`island_c2 7,771,772 / 3F30FE96…`、`island_c3 10,484,097 / 60B9DAB6…`，与工作区逐张一致。
- **落点终检**：`tool/check_round35_points.py` 输出 `all_ok=true`。c2 地面 `376.75`、最近木椅 `110.0`、机位距离 `213.2`；c3 地面 `380.695`、最近喷泉 `141.4`、距离 `384.3`；m1 地面 `-666`、最近红扶手椅 `80.6`、距离 `297.4`；i2 地面 `1226.612`、最近垃圾桶 `130.0`、距离 `247.4`。四件包围盒全高采样无 SOLID，LOS/FOV/唯一性全 true。
- **结构校验**：`tool/verify_round35.py` 18 项 flags 全 true，包括 VMF/ENT 块唯一且字段一致、四条安装记录与当前 BSP/备份逐项吻合、四图 PVS 不变、除 ENTITIES 外无别的 lump 变化、四张图游戏副本逐字节一致、海岛 pack/VPK 一致、smoke 4/4、总 BSP/PVS/单批增量与预期一致、8 张终版截图和接触表存在、落点终检全绿。
- **smoke**：`reports/walk_run/smoke_round35_final_20261123.log` 四行 `skyscraper_c2 / skyscraper_c3 / metro_c1 / island_c2` 均 `PASS | loaded=True | errors=`，4/4；smoke 前先读 `console.log`，`Host_Error=false / Engine_error=false`。
- **接触表**：`reports/walk_run/round35_contact_sheet.png` 为 2×4、1,240×1,532、3,186,785 B，左环境右细节：c2 街边小圆桌、c3 喷泉旁绿植、m1 站台候车白椅、i2 营地补给木箱。四件均在画面内，主体可读。c2 圆桌体量偏大、周围无椅，单独摆在空地上略孤立；c3 绿植在喷泉边体量偏小但完整；m1 白椅在红椅后方，环境图有部分遮挡，细节图完整；i2 木箱最稳。

- 计划：`reports/all_maps_detail_plan_round35_20261123.json`
- 候选：`reports/all_maps_detail_round35_candidates_20261123.json`
- 安装：`reports/all_maps_detail_round35_install_20261123.json`
- 落点终检：`reports/all_maps_detail_round35_points_20261123.json`（`all_ok=true`）
- 校验：`reports/all_maps_detail_round35_verify_20261123.json`（18 flags 全 true）
- 接触表：`reports/walk_run/round35_contact_sheet.png`

"""
anchor = "## 第三十一批：站台保洁 + 海岛营地炊事与对坐（4 图 4 件）"
replace_once(anchor, section + anchor)

# 5. 编号审计
audit = """
77. **第三十五批 smoke**：`skyscraper_c2`、`skyscraper_c3`、`metro_c1`、`island_c2` 4 图 `PASS`，日志 `smoke_round35_final_20261123.log` 四行均 `loaded=True | errors=`；m1 白椅终版已包含在内，smoke 前 `console.log` 无 `Host_Error` / `Engine Error`。

78. **第三十五批结构校验**：`tool/verify_round35.py` 逐张比对 4 个实体的 VMF/ENT 块（唯一 targetname、model、origin、yaw、classname），并复核 18 项 flags 全 true；总 BSP `227,358,250 B`、PVS `32,439,014 B`、单批 `+219,241 B` 均与预期一致；海岛 VPK `52,204,542 B / SHA256 CB5A0633…`，三份同哈希，包内三张 BSP 与工作区一致；四条安装记录与备份/现状逐字节吻合。

79. **第三十五批落点终检**：`tool/check_round35_points.py` 输出 `all_ok=true`，四图 floor/no_solid/nearest/los/fov/unique 全 true；c2 地面 `376.75`、最近木椅 `110.0`；c3 地面 `380.695`、最近喷泉 `141.4`；m1 地面 `-666`、最近红扶手椅 `80.6`；i2 地面 `1226.612`、最近垃圾桶 `130.0`。

80. **第三十五批计数复核**：`tool/count_detail_targets.py` 当前统计 11 张 VMF 中 targetname 含 `detail` 的实体为 **172 个**；加第一轮两台旧车 = **174 个**，与总表口径一致。逐图计数 `c1 16 / c2 16 / c3 16 / m1 16 / m2 15 / m3 15 / maze 15 / i1 16 / i2 16 / i3 15 / wheat 16`。
"""
anchor2 = "\n## 第一轮逐图明细（第二轮前基线）"
replace_once(anchor2, audit + anchor2)

# 6. 回滚记录
rollback = """
- 第三十五批 4 图原始（即第三十四批终态）：`maps/_all_details_round35_backup_20261123/*.bsp.before-round35.bsp|*.vmf.before-round35.vmf`（c2 33,941,241 / c3 35,744,126 / m1 16,912,876 / i2 7,743,611；m1 经历行李箱、白椅换位、模型修正与贴地修正）。
- 第三十五批市区同步前副本：`maps/_all_details_round35_sync_backup_20261123/game_skyscraper_c2.before-round35.bsp`、`game_skyscraper_c3.before-round35.bsp`、`game_metro_c1.before-round35.bsp`。
- 第三十五批海岛旧 VPK 与 pack 旧 BSP：`maps/_all_details_round35_island_vpk_backup_20261123/pack_island_c*.before-round35.bsp`、`island_campaign.vpk.before-round35.vpk`、`island_campaign_addon.vpk.before-round35.vpk`、`pack_island_vpk.before-round35.vpk`。
- 第三十五批脚本：`tool/plan_round35.py`、`make_plan_round35.py`、`install_round35.py`、`sync_round35_city.ps1`、`sync_round35_island.ps1`、`check_round35_points.py`、`verify_round35.py`、`make_contact_round35.py`、`merge_round35_reports.py`、`update_report_round35.py`。
- 第三十五批总表合并前备份：`reports/all_maps_details_final_20261122.json.before-round35`。
"""
text = text.rstrip() + "\n" + rollback

P.write_text(text, encoding="utf-8")
print("report updated", P.stat().st_size)
