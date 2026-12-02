# -*- coding: utf-8 -*-
"""更新 11 图细节优化报告：顶部总览、终态表、编号审计、第三十四批正文与回滚记录。"""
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
replace_once("# 11 图纯视觉细节批量优化（三十三轮，2026-11-23 终态）",
             "# 11 图纯视觉细节批量优化（三十四轮，2026-11-23 终态）")
replace_once("已完成三十三轮纯视觉细节优化", "已完成三十四轮纯视觉细节优化")
replace_once("累计 **164 个 detail 实体**", "累计 **168 个 detail 实体**")
replace_once("总实体 **166 个**", "总实体 **170 个**")
replace_once("第三十三批新增 4；另把", "第三十三批新增 4、第三十四批新增 4；另把")
replace_once("第三十三批 4 图 smoke **4/4 PASS**，日志无",
             "第三十三批 4 图 smoke **4/4 PASS**，第三十四批 4 图 smoke **4/4 PASS**，日志无")
replace_once("第三十三批海岛 i2/i3 改动后重打为 `52,145,406 B / SHA256 056AF118B0929E72CB47D3CCA4CC1806104BB61B629A418DAE5367FCA1E60F58`；工作区包",
             "第三十三批海岛 i2/i3 改动后重打为 `52,145,406 B / SHA256 056AF118B0929E72CB47D3CCA4CC1806104BB61B629A418DAE5367FCA1E60F58`；第三十四批海岛 i1 补丙烷气罐后重打为 `52,176,381 B / SHA256 B663F1DD540D4BF2A12F984158F1BACD8FB7DE65FE04EAF7BCB3FA4363765DBF`；工作区包")
replace_once("11 图 BSP 总体积 `218,439,496 → 226,930,822 B`（**+8,491,326 B，约 3.8873%**）；",
             "11 图 BSP 总体积 `218,439,496 → 227,139,009 B`（**+8,699,513 B，约 3.9826%**）；")
replace_once("第三十三批 `226,715,878 → 226,930,822 B`，本轮 **+214,944 B，约 0.0948%**。增量全部",
             "第三十三批 `226,715,878 → 226,930,822 B`，本轮 **+214,944 B，约 0.0948%**；第三十四批 `226,930,822 → 227,139,009 B`，本轮 **+208,187 B，约 0.0917%**。增量全部")

# 2. FPS 说明两处：顶部结论与 FPS 小节
replace_all("第二十七批、第二十八批、第二十九批、第三十批、第三十一批、第三十二批、第三十三批各 4 个",
            "第二十七批、第二十八批、第二十九批、第三十批、第三十一批、第三十二批、第三十三批、第三十四批各 4 个", 2)
replace_all("不能把这条读数直接外推到 **166 个实体**。",
            "不能把这条读数直接外推到 **170 个实体**。", 2)

# 3. 当前 11 图终态表
replace_once("## 当前 11 图终态（166 个实体 + 第五批类名修正）",
             "## 当前 11 图终态（170 个实体 + 第五批类名修正）")
replace_once("| 地图 | 新增内容（三十三轮累计） | BSP 当前 (B) | PVS (B) | smoke |",
             "| 地图 | 新增内容（三十四轮累计） | BSP 当前 (B) | PVS (B) | smoke |")
replace_once("第三十二批 `plastic_chair001` 花坛南侧白塑料椅 | 29,356,355 |",
             "第三十二批 `plastic_chair001` 花坛南侧白塑料椅；第三十四批 `urban_pot_fancy01` 广场 ATM 旁绿植 | 29,416,166 |")
replace_once("第三十一批 `trashcan01` 站台保洁角垃圾桶 | 22,866,227 |",
             "第三十一批 `trashcan01` 站台保洁角垃圾桶；第三十四批 `luggage1` 保洁角失物行李箱 | 22,946,035 |")
replace_once("第三十一批 `plastic_chair001` 篝火西南第二把白椅 | 7,512,177 |",
             "第三十一批 `plastic_chair001` 篝火西南第二把白椅；第三十四批 `propanecanister001a` 营地烧烤炉旁丙烷气罐 | 7,543,152 |")
replace_once("第十七批 `outhouse002` 绿色移动旱厕 | 15,268,978 |",
             "第十七批 `outhouse002` 绿色移动旱厕；第三十四批 `gascan001a` 农场油泵旁汽油桶 | 15,306,571 |")
replace_once("| **合计** | **164 detail + 2 台旧车 = 166 个实体（含 1 个换模型）** | **226,930,822** | **32,439,014** | **4/4 第三十三批变更图 PASS** |",
             "| **合计** | **168 detail + 2 台旧车 = 170 个实体（含 1 个换模型）** | **227,139,009** | **32,439,014** | **4/4 第三十四批变更图 PASS** |")
replace_once("第三十三批取 `reports/all_maps_detail_round33_verify_20261123.json` 与 `reports/all_maps_detail_round33_install_20261123.json`；总表 `reports/all_maps_details_final_20261122.json` 已同步到 `rounds=33 / total_added_props=166 / total_bsp_size_final=226,930,822`。",
             "第三十三批取 `reports/all_maps_detail_round33_verify_20261123.json` 与 `reports/all_maps_detail_round33_install_20261123.json`；第三十四批取 `reports/all_maps_detail_round34_verify_20261123.json` 与 `reports/all_maps_detail_round34_install_20261123.json`；总表 `reports/all_maps_details_final_20261122.json` 已同步到 `rounds=34 / total_added_props=170 / total_bsp_size_final=227,139,009`。")

# 4. 第三十四批正文，插在第三十三批之后、第三十一批之前
section = """## 第三十四批：站台保洁角失物、广场绿植、营地烧烤气罐与农场汽油桶（4 图 4 件）

- 目标：继续给地铁站台、高楼广场、海岛营地和农场补纯视觉生活/环境道具，只改 BSP 的 `ENTITIES` lump，不跑 `vbsp/vvis/vrad`，不动几何、PVS、nav、碰撞。
- 选图：第三十三批后 detail 计数为 `c1 15 / c2 15 / c3 15 / m1 15 / m2 15 / m3 14 / maze 15 / i1 15 / i2 15 / i3 15 / wheat 15`，共 164。按“低计数 + 未近期触碰”选 `metro_c3`（14 件）、`skyscraper_c1`、`island_c1`、`wheat_c1`，主题定为“站台保洁角失物、广场绿植、营地烧烤气罐、农场汽油桶”。候选扫描分别得到 m3 主区 230、m3 保洁角备选 232、c1 231、i1 113、wheat 331 个候选点。
- **m3 三次落点迭代**：初版 `-2300 490 -671.5` 在失物招领区，环境图被大白板压住，细节图只剩墙板，废弃；改到保洁角 `-3030 450 -671.5`，重装后仍被墙板底部压住，行李箱只露一条黑边，细节图几乎只剩一条腿，废弃；最终落到保洁角前方 `-3030 380 -671.5`，环境图可同框拖把桶、垃圾桶、油桶和行李箱，细节图行李箱完整居中，背景是白/红墙板。三次改坐标都执行“恢复 round34 安装前 VMF/BSP → 按终态坐标重装”，没有原地移动 targetname，避免 BSP 尾部残留旧 ENTITIES 副本。
- **c1 机位迭代**：初版从南侧 `-2020 -2380` 拍，餐车完全挡住绿植，废弃；改从东侧 `-1700 -2130 650 18 180` 拍，绿植居中，ATM、电话亭、餐车、出租车同框；细节 `-1750 -2130 620 18 180` 绿植完整、ATM 与餐车作背景，可用。
- **i1 细节机位**：环境 `1500 560 790 18 265` 一次可用；细节原 `1500 450 740 25 265` 气罐偏底，俯角加到 36 仍偏下，最终把相机脚位降到 `1500 450 700 25 265`，气罐完整可读，烧烤炉、野餐桌、轮胎同框。
- **wheat 机位**：环境 `1900 2850 600 16 255` 与细节 `1880 2760 570 26 255` 一次可用，红色汽油桶居中，油泵、拖拉机、干草垛、旱厕同框。

| 地图 | 新增实体 | 模型 | 落点 | yaw | 旁边参照 |
|---|---|---|---|---:|---|
| metro_c3 | `m3_detail_suitcase` | `models/props_unique/airport/luggage1.mdl` | `-3030 380 -671.5` | 30 | 保洁角垃圾桶/拖把桶/油桶前方约 80，最近泡沫杯 82.5；行李箱与保洁角同框 |
| skyscraper_c1 | `c1_detail_planter` | `models/props_foliage/urban_pot_fancy01.mdl` | `-1890 -2130 595.695` | 0 | ATM 旁约 110.0，绿植在南侧餐车与出租车之间 |
| island_c1 | `i1_detail_propane` | `models/props_junk/propanecanister001a.mdl` | `1480 330 683.665` | 0 | 烧烤炉旁约 104.4，气罐在营地北侧草地 |
| wheat_c1 | `wheat_detail_gascan` | `models/props_junk/gascan001a.mdl` | `1840 2660 530.219` | 20 | 油泵旁约 92.2，汽油桶在油泵与拖拉机之间 |

- 四件全部 `prop_dynamic_override` / `solid=0` / `modelscale=1.0` / `fadedist=2000`；唯一 targetname 在 VMF 与 BSP 内各恰好 1 次。
- **安装与同步**：`install_round34.py` 只改四图 VMF/BSP 的 ENTITIES lump，安装前备份 `maps/_all_details_round34_backup_20261123`。`metro_c3 / skyscraper_c1 / wheat_c1` 用 `sync_round34_city.ps1` 同步游戏 `maps`；`island_c1` 用 `sync_round34_island.ps1` 更新 pack 内三张海岛 BSP、重打 `island_campaign.vpk`，并同步工作区/addons/pack 三份与游戏 loose 副本。m3 三次改坐标均从备份重装并重新同步。
- **本批 BSP 变化（终态）**：
  - `metro_c3 22,866,227 → 22,946,035 B`，ENT `79,475 → 79,795`（+320），SHA1 `EC3EFF62EA24689AA19EEDC24213173AF8883877 → 298EAB9D6799CDFEF1D311EB11D280113728E10A`。
  - `skyscraper_c1 29,356,355 → 29,416,166 B`，ENT `59,475 → 59,798`（+323），SHA1 `BB616C1DC710A1C114DAEDE87F85BB1206806579`。
  - `island_c1 7,512,177 → 7,543,152 B`，ENT `30,641 → 30,960`（+319），SHA1 `CB8108EAF00EC3F6724E3E345DD998F35A8061C3`。
  - `wheat_c1 15,268,978 → 15,306,571 B`，ENT `37,266 → 37,579`（+313），SHA1 `776AA5E7F68A98399CB0348EEDC5AED4E3322D4B`。
- 单批 `+208,187 B / 0.0917%`；11 图 `226,930,822 → 227,139,009 B`；最初基准 `218,439,496 B`，累计 `+8,699,513 B / 3.9826%`；PVS 总 `32,439,014 B` 不变，四图 PVS 哈希 `F276BA41 / 66824D26 / 05F641F6 / 4AB9FE11` 前后一致。BSP 增量主要是 ENTITIES 文本整体重写追加到文件尾部，不是 PVS/光照/几何变大。
- **海岛 VPK**：重打后 `52,145,406 → 52,176,381 B`，SHA256 `B663F1DD540D4BF2A12F984158F1BACD8FB7DE65FE04EAF7BCB3FA4363765DBF`；工作区/addons/pack 三份同哈希，包内 `island_c1 7,543,152 / CB8108EA…`、`island_c2 7,743,611 / DEDC791B…`、`island_c3 10,484,097 / 60B9DAB6…`，与工作区逐张一致。
- **落点终检**：`tool/check_round34_points.py` 输出 `all_ok=true`。m3 地面 `-672`、最近泡沫杯 `82.5`、机位距离 `168.0`；c1 地面 `595`、最近 ATM `110.0`、距离 `193.1`；i1 地面 `671.252`、最近烧烤炉 `104.4`、距离 `246.5`；wheat 地面 `519`、最近油泵 `92.2`、距离 `205.4`。四件包围盒全高采样无 SOLID，LOS/FOV/唯一性全 true。
- **结构校验**：`tool/verify_round34.py` 18 项 flags 全 true，包括 VMF/ENT 块唯一且字段一致、四条安装记录与当前 BSP/备份逐项吻合、四图 PVS 不变、除 ENTITIES 外无别的 lump 变化、三张 loose 图游戏副本逐字节一致、海岛 pack/VPK 一致、smoke 4/4、总 BSP/PVS/单批增量与预期一致、8 张终版截图和接触表存在、落点终检全绿。
- **安装记录重建**：`install_round34.py --maps metro_c3` 重装 m3 时覆盖了输出文件，c1/i1/wheat 三条记录丢失。`tool/rebuild_round34_install_record.py` 用安装前备份在临时目录复跑同一安装脚本，四条记录与当前正式 VMF/BSP **逐字节一致**，再写回 `reports/all_maps_detail_round34_install_20261123.json`。
- **smoke**：`reports/walk_run/smoke_round34_final_20261123.log` 四行 `metro_c3 / skyscraper_c1 / island_c1 / wheat_c1` 均 `PASS | loaded=True | errors=`，4/4；smoke 前先读 `console.log`，`Host_Error=false / Engine_error=false`。
- **实拍机位**：m3 环境 `-3000 220 -610 15 100`、细节 `-3010 300 -630 22 100`；c1 环境 `-1700 -2130 650 18 180`、细节 `-1750 -2130 620 18 180`；i1 环境 `1500 560 790 18 265`、细节 `1500 450 700 25 265`；wheat 环境 `1900 2850 600 16 255`、细节 `1880 2760 570 26 255`。截图脚本每次加 `r_drawviewmodel 0`，相机眼高约脚位 +62。
- **接触表**：`reports/walk_run/round34_contact_sheet.png` 为 2×4、1,240×1,532、3,175,289 B，左环境右细节：m3 保洁角行李箱、c1 广场 ATM 旁绿植、i1 营地烧烤炉旁丙烷气罐、wheat 农场油泵旁汽油桶；四件均在画面内，主体可读。m3 细节图右下有队友手部入镜，属轻微瑕疵；i1 气罐体积偏小但完整可读。

- 计划：`reports/all_maps_detail_plan_round34_20261123.json`
- 候选：`reports/all_maps_detail_round34_candidates_20261123.json`、`reports/all_maps_detail_round34_m3b_candidates_20261123.json`
- 安装：`reports/all_maps_detail_round34_install_20261123.json`（四条记录已按备份重建）
- 落点终检：`reports/all_maps_detail_round34_points_20261123.json`（`all_ok=true`）
- 校验：`reports/all_maps_detail_round34_verify_20261123.json`（18 flags 全 true）
- 接触表：`reports/walk_run/round34_contact_sheet.png`

"""
anchor = "## 第三十一批：站台保洁 + 海岛营地炊事与对坐（4 图 4 件）"
replace_once(anchor, section + anchor)

# 5. 编号审计
audit = """
73. **第三十四批 smoke**：`metro_c3`、`skyscraper_c1`、`island_c1`、`wheat_c1` 4 图 `PASS`，日志 `smoke_round34_final_20261123.log` 四行均 `loaded=True | errors=`；m3 终版 `-3030 380` 已包含在内，smoke 前 `console.log` 无 `Host_Error` / `Engine Error`。

74. **第三十四批结构校验**：`tool/verify_round34.py` 逐张比对 4 个实体的 VMF/ENT 块（唯一 targetname、model、origin、yaw、classname），并复核 18 项 flags 全 true；总 BSP `227,139,009 B`、PVS `32,439,014 B`、单批 `+208,187 B` 均与预期一致；海岛 VPK `52,176,381 B / SHA256 B663F1DD…`，三份同哈希，包内三张 BSP 与工作区一致；四条安装记录与备份/现状逐字节吻合。

75. **第三十四批落点终检**：`tool/check_round34_points.py` 输出 `all_ok=true`，四图 floor/no_solid/nearest/los/fov/unique 全 true；m3 地面 `-672`、最近泡沫杯 `82.5`；c1 地面 `595`、最近 ATM `110.0`；i1 地面 `671.252`、最近烧烤炉 `104.4`；wheat 地面 `519`、最近油泵 `92.2`。

76. **第三十四批计数复核**：`tool/count_detail_targets.py` 当前统计 11 张 VMF 中 targetname 含 `detail` 的实体为 **168 个**；加第一轮两台旧车 = **170 个**，与总表口径一致。逐图计数 `c1 16 / c2 15 / c3 15 / m1 15 / m2 15 / m3 15 / maze 15 / i1 16 / i2 15 / i3 15 / wheat 16`。
"""
anchor2 = "\n## 第一轮逐图明细（第二轮前基线）"
replace_once(anchor2, audit + anchor2)

# 6. 回滚记录
rollback = """
- 第三十四批 4 图原始（即第三十三批终态）：`maps/_all_details_round34_backup_20261123/*.bsp.before-round34.bsp|*.vmf.before-round34.vmf`（m3 22,866,227 / c1 29,356,355 / i1 7,512,177 / wheat 15,268,978；m3 经历三次落点重建）。
- 第三十四批市区同步前副本：`maps/_all_details_round34_sync_backup_20261123/game_metro_c3.before-round34.bsp`、`game_skyscraper_c1.before-round34.bsp`、`game_wheat_c1.before-round34.bsp`。
- 第三十四批海岛旧 VPK 与 pack 旧 BSP：`maps/_all_details_round34_island_vpk_backup_20261123/pack_island_c*.before-round34.bsp`、`island_campaign.vpk.before-round34.vpk`、`island_campaign_addon.vpk.before-round34.vpk`、`pack_island_vpk.before-round34.vpk`。
- 第三十四批脚本：`tool/plan_round34.py`、`make_plan_round34.py`、`install_round34.py`、`sync_round34_city.ps1`、`sync_round34_island.ps1`、`scan_round34_m3b.py`、`dump_round34_props.py`、`rebuild_round34_install_record.py`、`check_round34_points.py`、`verify_round34.py`、`make_contact_round34.py`、`merge_round34_reports.py`、`update_report_round34.py`。
- 第三十四批总表合并前备份：`reports/all_maps_details_final_20261122.json.before-round34`。
"""
text = text.rstrip() + "\n" + rollback

P.write_text(text, encoding="utf-8")
print("report updated", P.stat().st_size)
