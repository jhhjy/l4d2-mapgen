# -*- coding: utf-8 -*-
"""把第二十五批写进 11 图细节优化报告，更新顶部累计、终态表与章节/回滚清单。"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
REPORT = ROOT / "reports" / "11图细节优化_20261122.md"


def replace_once(text: str, old: str, new: str) -> str:
    """只允许命中一次，避免误改历史批次。"""
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"替换命中 {count} 次：{old[:80]}")
    return text.replace(old, new)


text = REPORT.read_text(encoding="utf-8")

# 顶部标题与累计计数
text = replace_once(
    text,
    "# 11 图纯视觉细节批量优化（二十四轮，2026-11-23 终态）",
    "# 11 图纯视觉细节批量优化（二十五轮，2026-11-23 终态）",
)
text = replace_once(
    text,
    "已完成二十四轮纯视觉细节优化**：累计 **130 个**实体",
    "已完成二十五轮纯视觉细节优化**：累计 **134 个**实体",
)
text = replace_once(
    text,
    "第二十三批新增 4、第二十四批新增 4；另把",
    "第二十三批新增 4、第二十四批新增 4、第二十五批新增 4；另把",
)
# smoke 与 VPK
text = replace_once(
    text,
    "第二十四批 4 图 smoke **4/4 PASS**，日志无",
    "第二十四批 4 图 smoke **4/4 PASS**，第二十五批 4 图 smoke **4/4 PASS**，日志无",
)
text = replace_once(
    text,
    "第二十四批不动海岛，VPK 仍保持该值；",
    "第二十四批不动海岛，VPK 仍保持该值；第二十五批不动海岛，VPK 继续保持该值；",
)
# 总体积与单批增量
text = replace_once(
    text,
    "- 11 图 BSP 总体积 `218,439,496 → 224,702,444 B`（**+6,262,948 B，约 2.8671%**）；",
    "- 11 图 BSP 总体积 `218,439,496 → 224,995,236 B`（**+6,555,740 B，约 3.0013%**）；",
)
text = replace_once(
    text,
    "第二十四批 `224,457,907 → 224,702,444 B`，本轮 **+244,537 B，约 0.1089%**。",
    "第二十四批 `224,457,907 → 224,702,444 B`，本轮 **+244,537 B，约 0.1089%**；"
    "第二十五批 `224,702,444 → 224,995,236 B`，本轮 **+292,792 B，约 0.1303%**。",
)
# FPS 不能外推（顶部结论与末尾限制各有一次，允许两处一起改）
old_fps = "第二十三批 4 个、第二十四批 4 个都没有重跑 FPS，不能把这条读数直接外推到 **130 个实体**。"
new_fps = "第二十三批 4 个、第二十四批 4 个、第二十五批 4 个都没有重跑 FPS，不能把这条读数直接外推到 **134 个实体**。"
if text.count(old_fps) != 2:
    raise RuntimeError(f"FPS 替换命中 {text.count(old_fps)} 次")
text = text.replace(old_fps, new_fps)

# 终态表标题、表头
text = replace_once(
    text,
    "## 当前 11 图终态（130 个实体 + 第五批类名修正）",
    "## 当前 11 图终态（134 个实体 + 第五批类名修正）",
)
text = replace_once(
    text,
    "| 地图 | 新增内容（二十四轮累计） | BSP 当前 (B) | PVS (B) | smoke |",
    "| 地图 | 新增内容（二十五轮累计） | BSP 当前 (B) | PVS (B) | smoke |",
)
# 四张变动图的累计清单与 BSP（只在“当前 11 图终态”表内替换，避免命中历史表）
table_start = text.index("## 当前 11 图终态")
table_end = text.index("## 第一轮逐图明细", table_start)
table = text[table_start:table_end]


def replace_in_table(old: str, new: str) -> None:
    """在当前终态表内精确替换一次。"""
    global table
    count = table.count(old)
    if count != 1:
        raise RuntimeError(f"终态表替换命中 {count} 次：{old[:80]}")
    table = table.replace(old, new)


replace_in_table(
    "第二十四批 `round_table001` 露天圆桌 | 29,120,338 |",
    "第二十四批 `round_table001` 露天圆桌；第二十五批 `atm01` 自助取款机 | 29,178,867 |",
)
replace_in_table(
    "第二十三批 `mall_display_06` 商场空衣架 | 23,627,402 |",
    "第二十三批 `mall_display_06` 商场空衣架；第二十五批 `phone_booth_airport` 公共电话亭 | 23,718,081 |",
)
replace_in_table(
    "第二十三批 `metal_cart3` 木料手推车 | 22,550,199 |",
    "第二十三批 `metal_cart3` 木料手推车；第二十五批 `file_cabinet1_group` 文件柜 | 22,628,732 |",
)
replace_in_table(
    "第二十三批 `rent_sign2` LEASE 招租牌 | 22,755,042 |",
    "第二十三批 `rent_sign2` LEASE 招租牌；第二十五批 `fire_hydrant001` 消防栓 | 22,820,093 |",
)
replace_in_table(
    "| **合计** | **130 个实体（含 1 个换模型）** | **224,702,444** | **32,439,014** | **4/4 第二十四批变更图 PASS** |",
    "| **合计** | **134 个实体（含 1 个换模型）** | **224,995,236** | **32,439,014** | **4/4 第二十五批变更图 PASS** |",
)
text = text[:table_start] + table + text[table_end:]
# 数据来源尾句
text = replace_once(
    text,
    "第二十四批取 `reports/all_maps_detail_round24_verify_20261123.json` 与 "
    "`reports/all_maps_detail_round24_install_20261123.json`；总表 `reports/all_maps_details_final_20261122.json` "
    "已同步到 `rounds=24 / total_added_props=130 / total_bsp_size_final=224,702,444`。",
    "第二十四批取 `reports/all_maps_detail_round24_verify_20261123.json` 与 "
    "`reports/all_maps_detail_round24_install_20261123.json`；第二十五批取 "
    "`reports/all_maps_detail_round25_verify_20261123.json` 与 `reports/all_maps_detail_round25_install_20261123.json`；"
    "总表 `reports/all_maps_details_final_20261122.json` 已同步到 `rounds=25 / total_added_props=134 / "
    "total_bsp_size_final=224,995,236`。",
)

# 新章节插在第二十四批之后、第二十三批之前，同时补 49/50 条证据
round25_section = """## 第二十五批：地铁站台值守角落 + 广场街具（4 图 4 件）

- 目标：继续给地铁站台与迷宫广场补纯视觉生活/环境道具，只改 BSP 的 `ENTITIES` lump，不跑 `vbsp/vvis/vrad`，不动几何、PVS、nav、碰撞。
- 选图：`skyscraper_c1 / metro_c2 / metro_c3 / maze_alone`；第二十四批后 detail 计数最低的是 metro_c2、metro_c3（各 10），另取 c1、maze（各 11）。

| 地图 | 新增实体 | 模型 | 落点 | yaw | 旁边参照 |
|---|---|---|---|---:|---|
| skyscraper_c1 | `c1_detail_atm` | `models/props_unique/atm01.mdl` | `-1890 -2240 596.55` | 0 | 柱式电话亭东侧约 140、餐车旁 |
| metro_c2 | `m2_detail_phone` | `models/props_unique/airport/phone_booth_airport.mdl` | `-2330 280 -670.5` | 0 | 商业亭南侧、导视牌约 76、绿色垃圾桶西北 |
| metro_c3 | `m3_detail_filecab` | `models/props_interiors/file_cabinet1_group.mdl` | `-2330 270 -664.5` | 90 | 棕色行李箱南侧约 114，失物招领角 |
| maze_alone | `maze_detail_hydrant` | `models/props_urban/fire_hydrant001.mdl` | `2010 1980 0.75` | 0 | 租售牌西南约 110，开阔铺装面 |

- 四件全部 `prop_dynamic_override` / `solid=0` / `modelscale=1.0` / `fadedist=2000`；唯一 targetname 在 VMF 与 BSP 各恰好 1 次。
- 试拍期踩坑：c1 原模型 `props_downtown/atm` 只有 56 高、像路边小售票机，换 `atm01` 后屏幕/按键可读；m2 原计划 `arcadegame01` 只是分件底座，单件正面像四孔炉台，且原落点被商业亭/柱体夹住，改用机场电话亭并落到 `-2330 280`；中途 plan 的 x/y 没回写导致电话亭仍装回 `450`，干净重装前已修正；maze 消防栓第一落点在红砖夹缝里，移到 `2010 1980` 的租售牌旁才进开阔画面。
- 干净安装：试拍期间 c1/m2/maze 多次移位/换模型，最终从 `_all_details_round25_backup_20261123` 回滚四图 VMF/BSP，按终版 plan 单次安装，并从 `_sync_backup` 重新同步游戏副本。

| 地图 | BSP 前 (B) | BSP 后 (B) | 增量 (B) | ENT 前 → 后 | BSP SHA1（后） | PVS |
|---|---:|---:|---:|---|---|---|
| skyscraper_c1 | 29,120,338 | 29,178,867 | +58,529 | 58,210 → 58,515 | `90ADD966847FA553B1C8356800F1052AB4FF7AB7` | `66824D26…` 不变 |
| metro_c2 | 23,627,402 | 23,718,081 | +90,679 | 90,346 → 90,673 | `9E44DA7607DC3214223309441E421B10237F63DB` | `C702489F…` 不变 |
| metro_c3 | 22,550,199 | 22,628,732 | +78,533 | 78,199 → 78,524 | `0A1F3C42D0794947C5181839E3D7307FFA78DDFA` | `F276BA41…` 不变 |
| maze_alone | 22,755,042 | 22,820,093 | +65,051 | 64,722 → 65,037 | `42E34646ABA34389EBF5152E97AEFA9283074133` | `7E5EB64D…` 不变 |
| **四图合计** | **98,052,981** | **98,345,773** | **+292,792** | — | — | **不变** |

- 本批 **+292,792 B / 约 0.1303%**；11 图 `224,702,444 → 224,995,236 B`，相对最初基准 `218,439,496 B` 累计 **+6,555,740 B / 约 3.0013%**；PVS 总计仍 `32,439,014 B`。工作区四图 BSP 与游戏 `left4dead2/maps` 同名文件 Length + SHA1 逐张一致。
- 13 项 flags 全 true（`reports/all_maps_detail_round25_verify_20261123.json`）：`all_vmf_blocks_unique_and_ok`、`all_bsp_ent_blocks_unique_and_ok`、`all_pvs_same`、`all_changed_lumps_only_entities`、`all_game_copies_same`、`all_pack_copies_same`、`all_vpk_copies_same`、`vpk_bytes_match_expected`、`vpk_sha256_match_expected`、`smoke_4_of_4`、`total_bsp_matches_expected`、`total_pvs_matches_expected`、`batch_delta_matches_expected`。
- 落点终检 `tool/check_round25_points.py` 输出 `all_ok=true`：c1 最近 `phone_booth` 140.0、m2 最近 `mall_directory` 76.2、m3 最近 `luggage3` 114.0、maze 最近 `rent_sign2` 110.5；四图贴地、全高采样包围盒、LOS/FOV、唯一 targetname 全部通过。`line_of_sight` 只查 BSP、不查 prop，遮挡仍以实拍为准。
- smoke：`reports/walk_run/smoke_round25_20261123.log` 四行均 `PASS | loaded=True | errors=`，4/4。
- 海岛 VPK 未动，仍 `51,942,533 B / SHA256 E36B10BC5DE03565197C3498440070546AE5D1DB27FE39E2A99D61A809D7E3A3`。

"""

marker = "48. **第二十四批结构校验**：`tool/verify_round24.py` 逐张比对 4 个实体的 VMF/ENT 块（唯一 targetname、model、origin、yaw、classname），并复核 13 项 flags 全 true；总 BSP `224,702,444 B`、PVS `32,439,014 B`、单批 `+244,537 B` 均与预期一致。\n## 第二十三批：地铁站台清洁/陈列/木料车 + 迷宫招租牌（4 图 4 件）"
new_block = (
    "48. **第二十四批结构校验**：`tool/verify_round24.py` 逐张比对 4 个实体的 VMF/ENT 块（唯一 targetname、model、origin、yaw、classname），并复核 13 项 flags 全 true；总 BSP `224,702,444 B`、PVS `32,439,014 B`、单批 `+244,537 B` 均与预期一致。\n"
    "49. **第二十五批 smoke**：`skyscraper_c1`、`metro_c2`、`metro_c3`、`maze_alone` 4 图 `PASS`，日志 `smoke_round25_20261123.log` 四行均 `loaded=True | errors=`。\n"
    "50. **第二十五批结构校验**：`tool/verify_round25.py` 逐张比对 4 个实体的 VMF/ENT 块（唯一 targetname、model、origin、yaw、classname），并复核 13 项 flags 全 true；总 BSP `224,995,236 B`、PVS `32,439,014 B`、单批 `+292,792 B` 均与预期一致。\n\n"
    + round25_section
    + "## 第二十三批：地铁站台清洁/陈列/木料车 + 迷宫招租牌（4 图 4 件）"
)
text = replace_once(text, marker, new_block)

# 实拍抽查补第二十五批
text = replace_once(
    text,
    "c1 初版被流动餐车挡、c2 初版只见黑背、m1 饮水机被站台边挡，均只作诊断废片。",
    "c1 初版被流动餐车挡、c2 初版只见黑背、m1 饮水机被站台边挡，均只作诊断废片。\n"
    "- 第二十五批实拍：`round25_c1_atm_final_a.png`/`round25_c1_atm_final_b.png`（ATM+电话亭/餐车服务角）、"
    "`round25_m2_phone_final_a.png`/`round25_m2_phone_final_b.png`（公共电话亭+商业亭/导视牌）、"
    "`round25_m3_filecab_final_a.png`/`round25_m3_filecab_final_b.png`（文件柜+行李箱失物角）、"
    "`round25_maze_hydrant_final_a.png`/`round25_maze_hydrant_final_b.png`（消防栓+广场租售牌）；"
    "接触表 `round25_details_contact_20261123.jpg`。c1 旧 ATM 太像售票机、m2 arcadegame01 只是分件底座、"
    "m2 电话亭一度装回旧坐标、maze 消防栓红砖夹缝图均只作诊断废片。",
)

# 回滚清单补第二十五批
text = replace_once(
    text,
    "第二十四批 4 图原始（即第二十三批终态）：`maps/_all_details_round24_backup_20261123/*.bsp.before-round24.bsp|*.vmf.before-round24.vmf`（c1 29,062,115 / c2 33,666,854 / c3 35,485,075 / m1 16,505,230）；同步前游戏副本 `maps/_all_details_round24_sync_backup_20261123/game_*.before-round24.bsp`；本轮不动海岛 VPK",
    "第二十四批 4 图原始（即第二十三批终态）：`maps/_all_details_round24_backup_20261123/*.bsp.before-round24.bsp|*.vmf.before-round24.vmf`（c1 29,062,115 / c2 33,666,854 / c3 35,485,075 / m1 16,505,230）；同步前游戏副本 `maps/_all_details_round24_sync_backup_20261123/game_*.before-round24.bsp`；本轮不动海岛 VPK\n"
    "- 第二十五批 4 图原始（即第二十四批终态）：`maps/_all_details_round25_backup_20261123/*.bsp.before-round25.bsp|*.vmf.before-round25.vmf`（c1 29,120,338 / m2 23,627,402 / m3 22,550,199 / maze 22,755,042）；同步前游戏副本 `maps/_all_details_round25_sync_backup_20261123/game_*.before-round25.bsp`；本轮不动海岛 VPK",
)

# 脚本清单补一行
text = replace_once(
    text,
    "- 海岛旧 VPK：",
    "- 第二十五批脚本：`tool/plan_round25.py`、`install_round25.py`、`sync_round25.ps1`、`move_round24_entity.py`、`check_round25_points.py`、`verify_round25.py`、`make_round25_contact.py`、`update_round25_final.py`。\n- 海岛旧 VPK：",
)

REPORT.write_text(text, encoding="utf-8")
print(f"[WRITE] {REPORT} bytes={len(text.encode('utf-8'))}")
