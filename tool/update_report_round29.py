# -*- coding: utf-8 -*-
"""把第二十九批合并进 11 图细节优化报告。

只做文本替换和插入，不改动历史批次记录。
"""

from pathlib import Path

REPORT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\11图细节优化_20261122.md")

text = REPORT.read_text(encoding="utf-8")
original = text


def rep(old: str, new: str, count: int = 1) -> None:
    """精确替换，并断言命中次数，避免误改旧批次。"""
    global text
    hits = text.count(old)
    if hits != count:
        raise SystemExit(f"替换命中 {hits} 次，预期 {count} 次：{old[:90]}")
    text = text.replace(old, new, count)


# 标题与结论
rep("# 11 图纯视觉细节批量优化（二十八轮，2026-11-23 终态）",
    "# 11 图纯视觉细节批量优化（二十九轮，2026-11-23 终态）")

rep("已完成二十八轮纯视觉细节优化**：累计 **146 个**实体",
    "已完成二十九轮纯视觉细节优化**：累计 **150 个**实体")

rep("第二十八批新增 4；另把 c1",
    "第二十八批新增 4、第二十九批新增 4；另把 c1")

rep("第二十八批 4 图 smoke **4/4 PASS**，日志无",
    "第二十八批 4 图 smoke **4/4 PASS**，第二十九批 4 图 smoke **4/4 PASS**，日志无")

rep("第二十六批海岛 i3 补营地椅后重打为 `51,971,060 B / SHA256 0978B6B7C0FA217AF382FC57D82F496B6E5F65494B035447142AC809C4A994D1`；工作区包、addons 包",
    "第二十六批海岛 i3 补营地椅后重打为 `51,971,060 B / SHA256 0978B6B7C0FA217AF382FC57D82F496B6E5F65494B035447142AC809C4A994D1`；第二十九批海岛 i1 补白椅后重打为 `52,001,393 B / SHA256 DF733E3F2BD47A25EF163A0DDD3AE3156D47C7904D6948D5921B803F413E96A7`；工作区包、addons 包")

rep("11 图 BSP 总体积 `218,439,496 → 225,758,972 B`（**+7,319,476 B，约 3.3508%**）",
    "11 图 BSP 总体积 `218,439,496 → 226,014,984 B`（**+7,575,488 B，约 3.4680%**）")

rep("约 0.1126%**。增量全部来自",
    "约 0.1126%**；第二十九批 `225,758,972 → 226,014,984 B`，本轮 **+256,012 B，约 0.1134%**。增量全部来自")

rep("第二十七批、第二十八批各 4 个都没有重跑 FPS，不能把这条读数直接外推到 **146 个实体**。",
    "第二十七批、第二十八批、第二十九批各 4 个都没有重跑 FPS，不能把这条读数直接外推到 **150 个实体**。",
    count=2)

# 当前终态表
rep("## 当前 11 图终态（146 个实体 + 第五批类名修正）",
    "## 当前 11 图终态（150 个实体 + 第五批类名修正）")
rep("新增内容（二十八轮累计）", "新增内容（二十九轮累计）")

rep("第二十八批 `ashtray_stand001` 长椅旁烟灰柱 | 33,830,553",
    "第二十八批 `ashtray_stand001` 长椅旁烟灰柱；第二十九批 `bench002` 第二张绿长椅 | 33,885,738")

rep("第二十七批 `hotel_cart` 站台行李车 | 23,809,089",
    "第二十七批 `hotel_cart` 站台行李车；第二十九批 `luggage_pile1` 售货机旁行李堆 | 23,900,422")

rep("第二十七批 `vending_machine01` 站台售货机 | 22,707,581",
    "第二十七批 `vending_machine01` 站台售货机；第二十九批 `mopbucket01` 站台拖把桶 | 22,786,742")

rep("第十七批 `plastic_flamingo001` 粉色草坪火烈鸟 | 7,451,188",
    "第十七批 `plastic_flamingo001` 粉色草坪火烈鸟；第二十九批 `plastic_chair001` 篝火旁白椅 | 7,481,521")

rep("| **合计** | **146 个实体（含 1 个换模型）** | **225,758,972** | **32,439,014** | **4/4 第二十八批变更图 PASS** |",
    "| **合计** | **150 个实体（含 1 个换模型）** | **226,014,984** | **32,439,014** | **4/4 第二十九批变更图 PASS** |")

rep(
    "第二十八批取 `reports/all_maps_detail_round28_verify_20261123.json` 与 `reports/all_maps_detail_round28_install_20261123.json`；"
    "总表 `reports/all_maps_details_final_20261122.json` 已同步到 `rounds=28 / total_added_props=146 / total_bsp_size_final=225,758,972`。",
    "第二十八批取 `reports/all_maps_detail_round28_verify_20261123.json` 与 `reports/all_maps_detail_round28_install_20261123.json`；"
    "第二十九批取 `reports/all_maps_detail_round29_verify_20261123.json` 与 `reports/all_maps_detail_round29_install_20261123.json`；"
    "总表 `reports/all_maps_details_final_20261122.json` 已同步到 `rounds=29 / total_added_props=150 / total_bsp_size_final=226,014,984`。",
)

# 校验方式：追加第二十九批两条
rep(
    "56. **第二十八批结构校验**：`tool/verify_round28.py` 逐张比对 4 个实体的 VMF/ENT 块（唯一 targetname、model、origin、yaw、classname），并复核 13 项 flags 全 true；总 BSP `225,758,972 B`、PVS `32,439,014 B`、单批 `+253,888 B` 均与预期一致；本批不动海岛，VPK 保持第二十六批终态。",
    "56. **第二十八批结构校验**：`tool/verify_round28.py` 逐张比对 4 个实体的 VMF/ENT 块（唯一 targetname、model、origin、yaw、classname），并复核 13 项 flags 全 true；总 BSP `225,758,972 B`、PVS `32,439,014 B`、单批 `+253,888 B` 均与预期一致；本批不动海岛，VPK 保持第二十六批终态。\n\n"
    "57. **第二十九批 smoke**：`metro_c2`、`metro_c3`、`skyscraper_c2`、`island_c1` 4 图 `PASS`，日志 `smoke_round29_20261123.log` 四行均 `loaded=True | errors=`。\n\n"
    "58. **第二十九批结构校验**：`tool/verify_round29.py` 逐张比对 4 个实体的 VMF/ENT 块（唯一 targetname、model、origin、yaw、classname），并复核 14 项 flags 全 true；总 BSP `226,014,984 B`、PVS `32,439,014 B`、单批 `+256,012 B` 均与预期一致；海岛 VPK `52,001,393 B / SHA256 DF733E3F…`，三份同哈希，包内三张 BSP 与工作区一致。",
)

# 在第二十八批小节前插入第二十九批完整记录
section = """## 第二十九批：站台保洁 + 广场候车 + 海岛营地座位（4 图 4 件）

- 目标：继续给地铁站台、高楼广场和海岛营地补纯视觉生活/环境道具，只改 BSP 的 `ENTITIES` lump，不跑 `vbsp/vvis/vrad`，不动几何、PVS、nav、碰撞。
- 选图：第二十八批后 detail 计数为 `skyscraper_c1 13 / c2 13 / c3 13 / metro_c1 13 / metro_c2 12 / metro_c3 12 / maze_alone 14 / island_c1 13 / island_c2 13 / island_c3 13 / wheat_c1 15`。优先补 detail 为 12 的 `metro_c2 / metro_c3`，另选 `skyscraper_c2` 与 `island_c1`，形成“站台保洁 + 广场候车 + 海岛营地座位”主题。

| 地图 | 新增实体 | 模型 | 落点 | yaw | 旁边参照 |
|---|---|---|---|---|---:|---|
| metro_c2 | `m2_detail_luggagepile` | `models/props_unique/airport/luggage_pile1.mdl` | `-3175 425 -669` | 0 | 售货机西侧约 176，靠柱堆放 |
| metro_c3 | `m3_detail_mopbucket` | `models/props_unique/mopbucket01.mdl` | `-3100 300 -664` | 0 | 杯子堆西侧约 162 |
| skyscraper_c2 | `c2_detail_bench2` | `models/props_urban/bench002.mdl` | `1870 2520 358` | 0 | 第二十六批长椅东侧约 150，留约 45 单位空隙并排成第二张绿长椅 |
| island_c1 | `i1_detail_campchair` | `models/props_urban/plastic_chair001.mdl` | `1400 100 709` | 139 | 篝火东南约 109，白椅面向火堆 |

- 四件全部 `prop_dynamic_override` / `solid=0` / `modelscale=1.0` / `fadedist=2000`；唯一 targetname 在 VMF 与 BSP 内各恰好 1 次。
- **一次回滚与重装**：最初 m2/m3 都放在站台西端 `-3300 300`，结构安装成功，但落点终检发现最近道具分别为 319.5 / 355.1，物件过于孤立。于是从 `maps/_all_details_round29_backup_20261123` 回滚四图到 pre-round29，改 m2 至 `-3175 425`、m3 至 `-3100 300`，再单次干净重装。终检最近道具变为 175.6（m2 售货机）/ 161.6（m3 杯子堆）/ 150.0（c2 旧长椅）/ 100.0（i1 垃圾桶）；`tool/check_round29_points.py` 输出 `all_ok=true`。
- **同步与海岛 VPK**：三张 loose 图 `metro_c2 / metro_c3 / skyscraper_c2` 用 `sync_round29.ps1` 备份并复制到游戏 `maps`。海岛 c1 走 VPK：`sync_round29_island.ps1` 更新 pack 内三张 BSP，重打 `island_campaign.vpk`，并同步工作区、addons、pack 三份。VPK 由 `51,971,060 → 52,001,393 B`，增量恰好 `+30,333 B`，SHA256 `DF733E3F2BD47A25EF163A0DDD3AE3156D47C7904D6948D5921B803F413E96A7`，三份同哈希。
- 随后发现游戏 `maps` 目录还留着旧 `island_c1.bsp`（SHA1 `5659D9…`），已备份为 `game_island_c1.before-round29.bsp` 并替换为终版 `8265E80D…`，避免旧 loose 副本优先于 VPK。VPK 内三张 BSP 与工作区逐字节一致：c1 `8265E80D…`、c2 `3EF9F1C8…`、c3 `B9E9B12A…`。
- **实拍**：c2 两机位一次成功，第二张长椅与旧长椅并排，画面里有野餐桌、垃圾桶和广场环境。m2 近景 `-3300 500 -650 23 329` 顶部略出框；环境机位 `-2900 550 -600 20 204` 被巨柱挡住大半，废弃；改南侧走廊 `-3300 200 -620 20 61` 成功，能同框行李堆、报刊架和长椅，最终细节用环境帧裁切。m3 西侧、低机位、东侧多个机位均被斜拉钢索、棚柱或墙体挡；最终环境用正南横看 `-3100 0 -600 19 90`，细节用南侧近景 `-3100 100 -600 28 90` 的裁切（排除底部队友与 HUD）。i1 两机位一次成功，篝火、白椅、睡袋、火烈鸟、野餐桌与烧烤炉同框。`shot_details.ps1` 的第一张常残留枪身，需把目标角度放第二机位；后续实拍沿用此经验。
- **本批 BSP 变化**：
  - `metro_c2 23,809,089 → 23,900,422 B`，ENT `90,993 → 91,318`，SHA1 `40C4EDA7A27B72C62A97252FAA71308661EFE98A`。
  - `metro_c3 22,707,581 → 22,786,742 B`，ENT `78,845 → 79,158`，SHA1 `B481C7B8F06CC4FCC2F0E895E0D982C52387768E`。
  - `skyscraper_c2 33,830,553 → 33,885,738 B`，ENT `54,873 → 55,178`，SHA1 `5BAC280C77FD2A7473F542C640261BF822B8EA06`。
  - `island_c1 7,451,188 → 7,481,521 B`，ENT `30,004 → 30,321`，SHA1 `8265E80D3FD7D7B5AB3A30CB9318C82F5764765D`。
- 单批 `+256,012 B / 0.1134%`；11 图 `225,758,972 → 226,014,984 B`；最初基准 `218,439,496 B`，累计 `+7,575,488 B / 3.4680%`；PVS 总 `32,439,014 B` 不变。当前 148 detail target + 2 台旧车 = 150 个实体。
- 接触表 `round29_contact_sheet.png` 为 2×4，左环境右细节：c2 广场第二张长椅、m2 售货机旁行李堆、m3 站台拖把桶、i1 篝火旁白椅；已目视确认四件均在画面内，无 HUD 遮挡。

"""
marker = "## 第二十八批：广场长椅烟灰柱 + 圆桌旁塑料椅 + 站台报刊补货堆 + 迷宫撤离蒙布堆（4 图 4 件）"
rep(marker, section + marker)

# 回滚记录
rep(
    "- 第二十八批脚本：`tool/install_round28.py`、`sync_round28.ps1`、`check_round28_points.py`、`verify_round28.py`、`make_contact_round28.py`、`update_final_round28.py`、`probe_detail_point.py`。",
    "- 第二十八批脚本：`tool/install_round28.py`、`sync_round28.ps1`、`check_round28_points.py`、`verify_round28.py`、`make_contact_round28.py`、`update_final_round28.py`、`probe_detail_point.py`。\n"
    "- 第二十九批 4 图原始（即第二十八批终态）：`maps/_all_details_round29_backup_20261123/*.bsp.before-round29.bsp|*.vmf.before-round29.vmf`（m2 23,809,089 / m3 22,707,581 / c2 33,830,553 / island_c1 7,451,188）。\n"
    "- 第二十九批同步前副本：`maps/_all_details_round29_sync_backup_20261123/game_*.before-round29.bsp`；海岛旧 loose 副本 `game_island_c1.before-round29.bsp`。\n"
    "- 第二十九批海岛旧 VPK 与 pack 旧 BSP：`maps/_all_details_round29_island_vpk_backup_20261123/`。\n"
    "- 第二十九批脚本：`tool/install_round29.py`、`sync_round29.ps1`、`sync_round29_island.ps1`、`check_round29_points.py`、`verify_round29.py`、`make_contact_round29.py`、`make_round29_crops.py`、`update_final_round29.py`。",
)

if text == original:
    raise SystemExit("报告没有任何变化，请检查替换条件")

REPORT.write_text(text, encoding="utf-8")
print(f"已更新：{REPORT}")
print(f"字节数：{len(original.encode('utf-8'))} -> {len(text.encode('utf-8'))}")
