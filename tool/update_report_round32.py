# -*- coding: utf-8 -*-
"""更新 11 图细节优化报告：顶部总览、终态表、编号审计、第三十二批正文与回滚记录。"""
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
replace_once("# 11 图纯视觉细节批量优化（三十一轮，2026-11-23 终态）",
             "# 11 图纯视觉细节批量优化（三十二轮，2026-11-23 终态）")
replace_once("已完成三十一轮纯视觉细节优化", "已完成三十二轮纯视觉细节优化")
replace_once("累计 **156 个 detail 实体**", "累计 **160 个 detail 实体**")
replace_once("总实体 **158 个**", "总实体 **162 个**")
replace_once("第三十一批新增 4；另把", "第三十一批新增 4、第三十二批新增 4；另把")
replace_once("第三十一批 4 图 smoke **4/4 PASS**，日志无",
             "第三十一批 4 图 smoke **4/4 PASS**，第三十二批 4 图 smoke **4/4 PASS**，日志无")
replace_once("9C5DCA7A3318A0C4592B1FDE877B67120E26EE7F53BD9FFC4B960496D4D62D73`；工作区包",
             "9C5DCA7A3318A0C4592B1FDE877B67120E26EE7F53BD9FFC4B960496D4D62D73`；第三十二批不动海岛，VPK 仍保持该值；工作区包")
replace_once("11 图 BSP 总体积 `218,439,496 → 226,466,276 B`（**+8,026,780 B，约 3.6746%**）；",
             "11 图 BSP 总体积 `218,439,496 → 226,715,878 B`（**+8,276,382 B，约 3.7889%**）；")
replace_once("第三十一批 `226,235,650 → 226,466,276 B`，本轮 **+230,626 B，约 0.1019%**。增量全部",
             "第三十一批 `226,235,650 → 226,466,276 B`，本轮 **+230,626 B，约 0.1019%**；第三十二批 `226,466,276 → 226,715,878 B`，本轮 **+249,602 B，约 0.1102%**。增量全部")

# 2. FPS 说明两处：顶部结论与 FPS 小节
replace_all("第二十七批、第二十八批、第二十九批、第三十批、第三十一批各 4 个",
            "第二十七批、第二十八批、第二十九批、第三十批、第三十一批、第三十二批各 4 个", 2)
replace_all("不能把这条读数直接外推到 **158 个实体**。",
            "不能把这条读数直接外推到 **162 个实体**。", 2)

# 3. 当前 11 图终态表
replace_once("## 当前 11 图终态（158 个实体 + 第五批类名修正）",
             "## 当前 11 图终态（162 个实体 + 第五批类名修正）")
replace_once("| 地图 | 新增内容（三十一轮累计） | BSP 当前 (B) | PVS (B) | smoke |",
             "| 地图 | 新增内容（三十二轮累计） | BSP 当前 (B) | PVS (B) | smoke |")
replace_once("第三十批 `ashtray_stand001` 长椅旁烟灰柱 | 29,296,880 |",
             "第三十批 `ashtray_stand001` 长椅旁烟灰柱；第三十二批 `plastic_chair001` 花坛南侧白塑料椅 | 29,356,355 |")
replace_once("第二十九批 `bench002` 第二张绿长椅 | 33,885,738 |",
             "第二十九批 `bench002` 第二张绿长椅；第三十二批 `chair01` 废弃出租车旁木椅 | 33,941,241 |")
replace_once("第三十批 `plastic_chair001` 圆桌第二把白椅 | 35,691,682 |",
             "第三十批 `plastic_chair001` 圆桌第二把白椅；第三十二批 `teddy_bear` 喷泉前玩具熊 | 35,744,126 |")
replace_once("第三十批 `trashcan01` 蓝色长椅旁垃圾桶 | 16,830,696 |",
             "第三十批 `trashcan01` 蓝色长椅旁垃圾桶；第三十二批 `line_post` 候车长椅东侧排队柱 | 16,912,876 |")
replace_once("| **合计** | **156 detail + 2 台旧车 = 158 个实体（含 1 个换模型）** | **226,466,276** | **32,439,014** | **4/4 第三十一批变更图 PASS** |",
             "| **合计** | **160 detail + 2 台旧车 = 162 个实体（含 1 个换模型）** | **226,715,878** | **32,439,014** | **4/4 第三十二批变更图 PASS** |")
replace_once("第三十一批取 `reports/all_maps_detail_round31_verify_20261123.json` 与 `reports/all_maps_detail_round31_install_20261123.json`；总表 `reports/all_maps_details_final_20261122.json` 已同步到 `rounds=31 / total_added_props=158 / total_bsp_size_final=226,466,276`。",
             "第三十一批取 `reports/all_maps_detail_round31_verify_20261123.json` 与 `reports/all_maps_detail_round31_install_20261123.json`；第三十二批取 `reports/all_maps_detail_round32_verify_20261123.json` 与 `reports/all_maps_detail_round32_install_20261123.json`；总表 `reports/all_maps_details_final_20261122.json` 已同步到 `rounds=32 / total_added_props=162 / total_bsp_size_final=226,715,878`。")

# 4. 编号审计：接在 64 后面
audit = """
65. **第三十二批 smoke**：`skyscraper_c1`、`skyscraper_c2`、`skyscraper_c3`、`metro_c1` 4 图 `PASS`，日志 `smoke_round32_20261123.log` 四行均 `loaded=True | errors=`。

66. **第三十二批结构校验**：`tool/verify_round32.py` 逐张比对 4 个实体的 VMF/ENT 块（唯一 targetname、model、origin、yaw、classname），并复核 16 项 flags 全 true；总 BSP `226,715,878 B`、PVS `32,439,014 B`、单批 `+249,602 B` 均与预期一致；海岛 VPK 保持 `52,088,410 B / SHA256 9C5DCA7A…`，三份同哈希，包内三张 BSP 与工作区一致。

67. **第三十二批落点终检**：`tool/check_round32_points.py` 输出 `all_ok=true`，四图 floor/no_solid/nearest/los/fov/unique 全 true；c1 地面 `595.0`、最近木箱 `140.4`；c2 地面 `376.0`、最近出租车 `120.4`；c3 地面 `380.0`、最近喷泉 `120.0`；m1 地面 `-666.0`、最近长椅 `80.6`。

68. **第三十二批计数复核**：`tool/count_detail_targets.py` 当前统计 11 张 VMF 中 targetname 含 `detail` 的实体为 **160 个**；加第一轮两台旧车 = **162 个**，与总表口径一致。逐图计数 `c1 15 / c2 15 / c3 15 / m1 15 / m2 14 / m3 14 / maze 14 / i1 15 / i2 14 / i3 14 / wheat 15`。
"""

section = """## 第三十二批：城市日常四件（4 图 4 件）

- 目标：继续给高楼三图和地铁首图补纯视觉生活/环境道具，只改 BSP 的 `ENTITIES` lump，不跑 `vbsp/vvis/vrad`，不动几何、PVS、nav、碰撞。
- 选图：第三十一批后 detail 计数为 `c1 14 / c2 14 / c3 14 / m1 14 / m2 14 / m3 14 / maze 14 / i1 15 / i2 14 / i3 14 / wheat 15`，从 14 件的地图里选 `skyscraper_c1 / skyscraper_c2 / skyscraper_c3 / metro_c1`，主题定为“城市日常：咖啡椅、街边木椅、喷泉玩具熊、候车排队柱”。

| 地图 | 新增实体 | 模型 | 落点 | yaw | 旁边参照 |
|---|---|---|---|---:|---|
| skyscraper_c1 | `c1_detail_cafechair` | `models/props_urban/plastic_chair001.mdl` | `-2480 -2120 597.237686` | 90 | 花坛南侧约 188、木箱西北约 140.4，椅子落在铺装地面并朝向花坛 |
| skyscraper_c2 | `c2_detail_streetchair` | `models/props_interiors/chair01.mdl` | `1510 1930 399.75684` | 180 | 废弃出租车西侧约 120.4，木椅朝出租车 |
| skyscraper_c3 | `c3_detail_teddy` | `models/props_interiors/teddy_bear.mdl` | `1290 2050 381.472549` | 180 | 干涸喷泉西侧约 120.0，玩具熊朝向镜头 |
| metro_c1 | `m1_detail_linepost` | `models/props_unique/airport/line_post.mdl` | `-1230 -1140 -663.264539` | 0 | 候车长椅东侧约 80.6，柱身在长椅与木箱之间 |

- 四件全部 `prop_dynamic_override` / `solid=0` / `modelscale=1.0` / `fadedist=2000`；唯一 targetname 在 VMF 与 BSP 内各恰好 1 次。
- **v1 初版三件不合格**：c1 的 `chair_cafeteria` 是红色大扶手椅，落在花坛边、被花坛墙挡住，环境图只看到一团红色；c2 的 `plastic_water_jug001` 只有 22cm 高，实拍像一块土黄色方块；m1 的 `water_cooler` 白色瓶体在站台灯光下过曝，且挤在长椅端头。c3 玩具熊本身成立，但细节机位太低、熊被 HUD 底栏遮住一半。
- **v2 换模型后仍有一件不合格**：回滚四图到安装前备份，c1 换 `plastic_chair001` 白塑料椅、c2 换 `chair01` 木椅、m1 换 `airport/line_post` 排队柱，c3 保留玩具熊；c2 木椅细节图干净，m1 排队柱柱身/圆底座/长椅关系清楚，但 c1 白椅仍落在花坛内侧、椅子脚踩进花坛土里，v2 作废。
- **v3 只移 c1**：再次回滚四图，按 v3 计划把 c1 白椅移到花坛南侧 `-2480 -2120`，重新安装、同步、smoke；c1 最终细节图里白椅在画面中央、脚下是铺装地面，背后是花坛、圆桌和木箱，不再踩进花坛。
- **安装与同步**：`install_round32.py` 只改四图 VMF/BSP 的 ENTITIES lump，安装前备份 `maps/_all_details_round32_backup_20261123`；`sync_round32.ps1` 把四张市区 loose BSP 同步到游戏 `maps`，长度与 SHA1 全部一致。本批全部是市区图，不涉及海岛 VPK。
- **本批 BSP 变化**：
  - `skyscraper_c1 29,296,880 → 29,356,355 B`，ENT `59,152 → 59,475`，SHA1 `68E98CE81880EB83517386EB40990C55B91FF5F6`。
  - `skyscraper_c2 33,885,738 → 33,941,241 B`，ENT `55,178 → 55,497`，SHA1 `6292ADBAB9B3B7E591AD1A45CBAE4A843E61BEE0`。
  - `skyscraper_c3 35,691,682 → 35,744,126 B`，ENT `52,114 → 52,430`，SHA1 `512860A95801DED405D2EC8E8D290E99C7BE56F1`。
  - `metro_c1 16,830,696 → 16,912,876 B`，ENT `81,848 → 82,172`，SHA1 `BACBB7B9DD68F81D2D44BC00430458A2DE2C0F81`。
- 单批 `+249,602 B / 0.1102%`；11 图 `226,466,276 → 226,715,878 B`；最初基准 `218,439,496 B`，累计 `+8,276,382 B / 3.7889%`；PVS 总 `32,439,014 B` 不变，四图 PVS 哈希 `66824D26 / A11DAE0D / 2F332D05 / 06C85AE5` 前后一致。当前 **160 detail target + 2 台旧车 = 162 个实体**。
- **落点终检**：`tool/check_round32_points.py` 输出 `all_ok=true`。c1 地面 `595.0`、最近木箱 `140.4`、机位距离 `189.7`；c2 地面 `376.0`、最近出租车 `120.4`、距离 `161.5`；c3 地面 `380.0`、最近喷泉 `120.0`、距离 `147.1`；m1 地面 `-666.0`、最近长椅 `80.6`、距离 `181.1`。四点包围盒全高采样无 SOLID，LOS/FOV/唯一性全 true。
- **结构校验**：`tool/verify_round32.py` 16 项 flags 全 true，包括 VMF/ENT 块唯一且字段一致、四图 PVS 不变、除 ENTITIES 外无别的 lump 变化、四图游戏副本逐字节一致、海岛 pack/VPK 未误改、smoke 4/4、总 BSP/PVS/单批增量与预期一致、8 张终版截图和接触表存在。
- **smoke**：`reports/walk_run/smoke_round32_20261123.log` 四行均 `PASS | loaded=True | errors=`，4/4。
- **实拍机位**：c1 环境 `-2530 -2300 650 18 90`、细节 `-2480 -2220 630 16 90`；c2 环境 `1350 1950 410 18 355`、细节 `1420 1930 405 27 2`；c3 环境 `1150 2080 435 18 348`、细节 `1200 2050 395 30 0`；m1 环境 `-1120 -1000 -610 18 218`、细节 `-1250 -1210 -660 28 74`。c1 原南侧机位右缘有静止尸体/人物入画，向西挪到 `-2530 -2300` 后主体干净；m1 原南侧机位右下有尸体手臂，改从北侧反向拍，排队柱与长椅、木箱同框，代价是前景左下有大木箱。c3 细节把 pitch 从 18 抬到 30，玩具熊完整高于 HUD 底栏。
- **截图脚本修正**：`tool/shot_details.ps1` 新增 `bind 6 "r_drawviewmodel 0"`，并在每次截图前再按一次 6/7 隐藏第一人称武器；补丁后 c2 环境图的双枪视图消失。此前 `bind 7` 在部分地图 spawn 后会被恢复，单靠它不够。
- **接触表**：`reports/walk_run/round32_contact_sheet.png` 为 2×4，左环境右细节：c1 花坛南侧白塑料椅、c2 废弃出租车旁木椅、c3 喷泉前玩具熊、m1 候车长椅东侧排队柱；已目视确认四件均在画面内，主体可读。
- **v1/v2 诊断片**：`round32_c1_cafechair_a/b`、`round32_c1_cafechair_diag_a/b`、`round32_c1_cafechair_v2_a/b`、`round32_c1_cafechair_final_a`、`round32_c1_cafechair_env2_a`、`round32_c1_cafechair_env3_a`、`round32_c2_waterjug_a/b`、`round32_c2_waterjug2_a/b`、`round32_c2_streetchair_a`、`round32_c3_teddy_a/b`、`round32_m1_watercooler_a/b`、`round32_m1_linepost_a`、`round32_m1_linepost_final_a`、`round32_m1_linepost_env2_a`、`round32_m1_linepost_env4_a` 均只作诊断，不作验收。

- 计划：`reports/all_maps_detail_plan_round32_20261123.json`
- 候选：`reports/all_maps_detail_round32_candidates_20261123.json`
- 安装：`reports/all_maps_detail_round32_install_20261123.json`
- 落点终检：`reports/all_maps_detail_round32_points_20261123.json`（`all_ok=true`）
- 校验：`reports/all_maps_detail_round32_verify_20261123.json`（16 flags 全 true）
- 接触表：`reports/walk_run/round32_contact_sheet.png`

"""

marker = "## 第三十一批：站台保洁 + 海岛营地炊事与对坐（4 图 4 件）"
if text.count(marker) != 1:
    raise SystemExit("第三十一批小节标记数量异常")
text = text.replace(marker, audit + "\n" + section + marker, 1)

# 5. 回滚记录：接在第三十一批总表备份之后
rollback_anchor = "- 第三十一批总表合并前备份：`reports/all_maps_details_final_20261122.json.before-round31`。"
rollback_add = """

- 第三十二批 4 图原始（即第三十一批终态）：`maps/_all_details_round32_backup_20261123/*.bsp.before-round32.bsp|*.vmf.before-round32.vmf`（c1 29,296,880 / c2 33,885,738 / c3 35,691,682 / m1 16,830,696）。
- 第三十二批同步前副本：`maps/_all_details_round32_sync_backup_20261123/game_*.before-round32.bsp`；本批不动海岛 VPK，无 VPK 备份。
- 第三十二批脚本：`tool/plan_round32.py`、`make_plan_round32.py`、`install_round32.py`、`sync_round32.ps1`、`make_plan_round32_v2.py`、`make_plan_round32_v3.py`、`check_round32_points.py`、`verify_round32.py`、`make_contact_round32.py`、`merge_round32_reports.py`。
- 第三十二批总表合并前备份：`reports/all_maps_details_final_20261122.json.before-round32`。"""
replace_once(rollback_anchor, rollback_anchor + rollback_add)

P.write_text(text, encoding="utf-8")
print("REPORT updated", P.stat().st_size, "chars", len(text))
