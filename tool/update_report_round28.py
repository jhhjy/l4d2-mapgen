# -*- coding: utf-8 -*-
"""更新 11 图细节报告到第二十八批终态。"""
from __future__ import annotations

from pathlib import Path

REPORT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\11图细节优化_20261122.md")
text = REPORT.read_text(encoding="utf-8")


def rep(old: str, new: str, count: int = 1) -> None:
    """精确替换并确认命中次数，避免报告被改错位置。"""
    global text
    n = text.count(old)
    if n != count:
        raise SystemExit(f"命中次数不符：期望 {count}，实际 {n}；片段：{old[:80]}")
    text = text.replace(old, new)


# 顶部标题与结论
rep("# 11 图纯视觉细节批量优化（二十七轮，2026-11-23 终态）", "# 11 图纯视觉细节批量优化（二十八轮，2026-11-23 终态）")
rep("已完成二十七轮纯视觉细节优化**：累计 **142 个**实体", "已完成二十八轮纯视觉细节优化**：累计 **146 个**实体")
rep("第二十七批新增 4；另把", "第二十七批新增 4、第二十八批新增 4；另把")
rep("第二十七批 4 图 smoke **4/4 PASS**，日志无", "第二十七批 4 图 smoke **4/4 PASS**，第二十八批 4 图 smoke **4/4 PASS**，日志无")
rep(
    "11 图 BSP 总体积 `218,439,496 → 225,505,084 B`（**+7,065,588 B，约 3.2346%**）",
    "11 图 BSP 总体积 `218,439,496 → 225,758,972 B`（**+7,319,476 B，约 3.3508%**）",
)
rep(
    "第二十七批 `225,211,029 → 225,505,084 B`，本轮 **+294,055 B，约 0.1306%**。",
    "第二十七批 `225,211,029 → 225,505,084 B`，本轮 **+294,055 B，约 0.1306%**；第二十八批 `225,505,084 → 225,758,972 B`，本轮 **+253,888 B，约 0.1126%**。",
)
rep(
    "第二十七批 4 个都没有重跑 FPS，不能把这条读数直接外推到 **142 个实体**。",
    "第二十七批、第二十八批各 4 个都没有重跑 FPS，不能把这条读数直接外推到 **146 个实体**。",
    count=2,
)

# 终态表标题与四行内容
rep("## 当前 11 图终态（142 个实体 + 第五批类名修正）", "## 当前 11 图终态（146 个实体 + 第五批类名修正）")
rep("| 地图 | 新增内容（二十七轮累计） | BSP 当前 (B) | PVS (B) | smoke |", "| 地图 | 新增内容（二十八轮累计） | BSP 当前 (B) | PVS (B) | smoke |")
rep(
    "第二十六批 `bench001` 绿色长椅 | 33,775,676 |",
    "第二十六批 `bench001` 绿色长椅；第二十八批 `ashtray_stand001` 长椅旁烟灰柱 | 33,830,553 |",
)
rep(
    "第二十六批 `round_table001` 露天圆桌 | 35,587,753 |",
    "第二十六批 `round_table001` 露天圆桌；第二十八批 `plastic_chair001` 圆桌旁塑料椅 | 35,639,558 |",
)
rep(
    "第二十六批 `newspaper_dispensers` 四联报刊箱 | 16,667,310 |",
    "第二十六批 `newspaper_dispensers` 四联报刊箱；第二十八批 `newspaperstack01` 报刊补货堆 | 16,748,841 |",
)
rep(
    "第二十七批 `dumpster_2` 广场垃圾箱 | 22,885,445 |",
    "第二十七批 `dumpster_2` 广场垃圾箱；第二十八批 `standing_tarp_tall` 撤离蒙布堆 | 22,951,120 |",
)
rep(
    "| **合计** | **142 个实体（含 1 个换模型）** | **225,505,084** | **32,439,014** | **4/4 第二十七批变更图 PASS** |",
    "| **合计** | **146 个实体（含 1 个换模型）** | **225,758,972** | **32,439,014** | **4/4 第二十八批变更图 PASS** |",
)
rep(
    "第二十七批取 `reports/all_maps_detail_round27_verify_20261123.json` 与 `reports/all_maps_detail_round27_install_20261123.json`；总表 `reports/all_maps_details_final_20261122.json` 已同步到 `rounds=27 / total_added_props=142 / total_bsp_size_final=225,505,084`。",
    "第二十七批取 `reports/all_maps_detail_round27_verify_20261123.json` 与 `reports/all_maps_detail_round27_install_20261123.json`；第二十八批取 `reports/all_maps_detail_round28_verify_20261123.json` 与 `reports/all_maps_detail_round28_install_20261123.json`；总表 `reports/all_maps_details_final_20261122.json` 已同步到 `rounds=28 / total_added_props=146 / total_bsp_size_final=225,758,972`。",
)

# 校验记录追加两条
VERIFY_INSERT = """

55. **第二十八批 smoke**：`skyscraper_c2`、`skyscraper_c3`、`metro_c1`、`maze_alone` 4 图 `PASS`，日志 `smoke_round28_20261123.log` 四行均 `loaded=True | errors=`。
56. **第二十八批结构校验**：`tool/verify_round28.py` 逐张比对 4 个实体的 VMF/ENT 块（唯一 targetname、model、origin、yaw、classname），并复核 13 项 flags 全 true；总 BSP `225,758,972 B`、PVS `32,439,014 B`、单批 `+253,888 B` 均与预期一致；本批不动海岛，VPK 保持第二十六批终态。
"""
rep("54. **第二十七批结构校验**：`tool/verify_round27.py` 逐张比对 4 个实体的 VMF/ENT 块（唯一 targetname、model、origin、yaw、classname），并复核 13 项 flags 全 true；总 BSP `225,505,084 B`、PVS `32,439,014 B`、单批 `+294,055 B` 均与预期一致；本批不动海岛，VPK 保持第二十六批终态。", "54. **第二十七批结构校验**：`tool/verify_round27.py` 逐张比对 4 个实体的 VMF/ENT 块（唯一 targetname、model、origin、yaw、classname），并复核 13 项 flags 全 true；总 BSP `225,505,084 B`、PVS `32,439,014 B`、单批 `+294,055 B` 均与预期一致；本批不动海岛，VPK 保持第二十六批终态。" + VERIFY_INSERT)

SECTION = """## 第二十八批：广场长椅烟灰柱 + 圆桌旁塑料椅 + 站台报刊补货堆 + 迷宫撤离蒙布堆（4 图 4 件）

- 目标：继续给高楼广场、地铁站台与迷宫走廊补纯视觉生活/环境道具，只改 BSP 的 `ENTITIES` lump，不跑 `vbsp/vvis/vrad`，不动几何、PVS、nav、碰撞。
- 选图：第二十七批后 detail 计数最低的 `skyscraper_c2 / skyscraper_c3 / metro_c1`（各 12），第四张取 `maze_alone`（13）；每图各补 1 件。

| 地图 | 新增实体 | 模型 | 落点 | yaw | 旁边参照 |
|---|---|---|---|---|---:|---|
| skyscraper_c2 | `c2_detail_ashtray` | `models/props_urban/ashtray_stand001.mdl` | `1720 2650 356.75` | 0 | 北侧长椅群前方约 130 的步道边，烟灰柱与长椅同框 |
| skyscraper_c3 | `c3_detail_chair` | `models/props_urban/plastic_chair001.mdl` | `1600 2500 382.24` | 180 | 露天圆桌东侧约 117，白椅面向圆桌 |
| metro_c1 | `m1_detail_newspaperstack` | `models/props/cs_militia/newspaperstack01.mdl` | `-1000 -1050 -670.3` | 0 | 四联报刊箱东南约 72，补一摞待投报纸 |
| maze_alone | `maze_detail_tarp` | `models/props_misc/standing_tarp_tall.mdl` | `1450 1950 0.675` | 0 | 广场西北空地、垃圾箱西约 206，蒙布覆盖的撤离遗留 |

- 四件全部 `prop_dynamic_override` / `solid=0` / `modelscale=1.0` / `fadedist=2000`；唯一 targetname 在 VMF 与 BSP 各恰好 1 次。
- 落点终检 `tool/check_round28_points.py` 输出 `all_ok=true`：c2 最近 `bench001` 130.0、c3 最近 `round_table001` 116.6、m1 最近 `newspaper_dispensers` 72.1、maze 最近 `dumpster_2` 206.2；四图贴地、包围盒全高采样、LOS/FOV、唯一 targetname 全部通过。
- 干净安装：先备份四图 pre-round28 VMF/BSP 与游戏副本，再按终版 plan 单次 `install_round28.py` 安装、`sync_round28.ps1` 同步；本批没有试移位残留。

**实拍踩坑与复核**：
- `setang` 的俯仰角符号与上一批记录相反：负值是抬头。c2/c3/m1 首轮三张负俯角照片分别拍到天空/楼顶/天花板，已全部废弃；改用正值俯角后重拍。
- c2 首轮第一机位 `1720 2850 390` 被长椅靠背挡住落点，改西侧 `1550 2650 390` 后烟灰柱与长椅同框；第二机位 `1950 2650 375` 保留，作为近景/尺度参考。
- c3 首轮后侧机位 `1800 2500 390` 前景被报刊箱占满，改用西侧 `1450 2500 390` 拍正面桌边，再补近距东侧 `1720 2500 390`；初版、后侧、东南、正北四个机位只作诊断废片。
- m1 首轮西侧机位 `-1120 -1050 -655` 落在墙内，setpos 被弹回 `-2443 4026`；终版用 `-900 -1120 -655` 近景和 `-900 -950 -655` 侧视，后者补 `r_drawviewmodel 0` 后无枪身遮挡。
- maze 走廊受 playerclip/mapfix 限制，只有 `1650 1950 40` 一个有效机位；其他 x/y 或 z 组合都会被弹回 `2432 -200 62`，因此第二张图取同一终版帧的细节裁切，不伪造第二机位。

| 地图 | BSP 前 (B) | BSP 后 (B) | 增量 (B) | ENT 前 → 后 | BSP SHA1（后） | PVS |
|---|---:|---:|---:|---|---|---|
| skyscraper_c2 | 33,775,676 | 33,830,553 | +54,877 | 54,556 → 54,873 | `7C625FFEEE29E4413B2A1B31A51F95B5B1DA6ED2` | `A11DAE0D…` 不变 |
| skyscraper_c3 | 35,587,753 | 35,639,558 | +51,805 | 51,481 → 51,798 | `373873EDB7F63BE4119306705044CC938A0504BA` | `2F332D05…` 不变 |
| metro_c1 | 16,667,310 | 16,748,841 | +81,531 | 81,198 → 81,529 | `0B1D78F2ADDF1719AA8A535A3849912B263C42A1` | `06C85AE5…` 不变 |
| maze_alone | 22,885,445 | 22,951,120 | +65,675 | 65,349 → 65,664 | `3FBF60DB4059CACB490B8D993CA536F9F0BB4E20` | `7E5EB64D…` 不变 |
| **四图合计** | **108,916,184** | **109,170,072** | **+253,888** | — | — | **不变** |

- 本批 **+253,888 B / 约 0.1126%**；11 图 `225,505,084 → 225,758,972 B`，相对最初基准 `218,439,496 B` 累计 **+7,319,476 B / 约 3.3508%**；PVS 总计仍 `32,439,014 B`。工作区四图 BSP 与游戏 `left4dead2/maps` 同名文件 Length + SHA1 逐张一致。
- 13 项 flags 全 true（`reports/all_maps_detail_round28_verify_20261123.json`）：`all_vmf_blocks_unique_and_ok`、`all_bsp_ent_blocks_unique_and_ok`、`all_pvs_same`、`all_changed_lumps_only_entities`、`all_game_copies_same`、`all_pack_copies_same`、`all_vpk_copies_same`、`vpk_bytes_match_expected`、`vpk_sha256_match_expected`、`smoke_4_of_4`、`total_bsp_matches_expected`、`total_pvs_matches_expected`、`batch_delta_matches_expected`。
- smoke：`reports/walk_run/smoke_round28_20261123.log` 四行均 `PASS | loaded=True | errors=`，4/4。
- 海岛未改动：`island_campaign.vpk` 保持 `51,971,060 B / SHA256 0978B6B7C0FA217AF382FC57D82F496B6E5F65494B035447142AC809C4A994D1`，工作区/addons/pack 三包同哈希。

**终版实拍**：
- c2 `round28_c2_ashtray2_a.png` 为广场环境机位，烟灰柱在步道中央、右侧是长椅；`_b.png` 为近景，烟灰柱在长椅与队友之间，尺度清楚。
- c3 `round28_c3_chair2_a.png` 从西侧拍白椅正面，圆桌在右前景；`round28_c3_chair5_a.png` 从东侧近距拍白椅背面/侧面，圆桌在左，两图都能看清椅子与桌子的关系。
- m1 `round28_m1_newsstack2_a.png` 近景报纸堆在四联报刊箱前，报头折面可读；`round28_m1_newsstack3_b.png` 侧视无枪身，报纸堆与拖把桶、木箱同框。
- maze `round28_maze_tarp_b.png` 为唯一有效环境机位，白色蒙布堆在走廊立柱旁；`round28_maze_tarp_detail.png` 为同一终版帧的细节裁切，蒙布褶皱与轮廓清楚。
- 接触表：`reports/walk_run/round28_contact_sheet.png`（2×4，四图环境/细节两张）。

- 计划：`reports/all_maps_detail_plan_round28_20261123.json`
- 安装：`reports/all_maps_detail_round28_install_20261123.json`
- 落点终检：`reports/all_maps_detail_round28_points_20261123.json`（`all_ok=true`）
- 校验：`reports/all_maps_detail_round28_verify_20261123.json`
- 接触表：`reports/walk_run/round28_contact_sheet.png`

"""
rep("## 第二十七批：站台行李车/售货机 + 高楼广场邮筒 + 迷宫保洁点（4 图 4 件）", SECTION + "## 第二十七批：站台行李车/售货机 + 高楼广场邮筒 + 迷宫保洁点（4 图 4 件）")

# 回滚清单追加
ROLLBACK_INSERT = """
- 第二十七批 4 图原始（即第二十六批终态）：`maps/_all_details_round27_backup_20261123/*.bsp.before-round27.bsp|*.vmf.before-round27.vmf`（c2 33,775,676 / c3 35,587,753 / c1 29,178,867 / maze 22,885,445）；同步前游戏副本 `maps/_all_details_round27_sync_backup_20261123/game_*.before-round27.bsp`
- 第二十八批 4 图原始（即第二十七批终态）：`maps/_all_details_round28_backup_20261123/*.bsp.before-round28.bsp|*.vmf.before-round28.vmf`（c2 33,775,676 / c3 35,587,753 / m1 16,667,310 / maze 22,885,445）；同步前游戏副本 `maps/_all_details_round28_sync_backup_20261123/game_*.before-round28.bsp`
- 第二十八批脚本：`tool/install_round28.py`、`sync_round28.ps1`、`check_round28_points.py`、`verify_round28.py`、`make_contact_round28.py`、`update_final_round28.py`、`probe_detail_point.py`。
"""
rep("- 第二十六批脚本：`tool/plan_round26.py`、`install_round26.py`、`sync_round26.ps1`、`sync_round26_island.ps1`、`check_round26_points.py`、`verify_round26.py`、`make_contact_round26.py`、`update_final_round26.py`；试拍移位复用 `move_round24_entity.py`。", "- 第二十六批脚本：`tool/plan_round26.py`、`install_round26.py`、`sync_round26.ps1`、`sync_round26_island.ps1`、`check_round26_points.py`、`verify_round26.py`、`make_contact_round26.py`、`update_final_round26.py`；试拍移位复用 `move_round24_entity.py`。" + ROLLBACK_INSERT)

REPORT.write_text(text, encoding="utf-8")
print(REPORT, REPORT.stat().st_size)
