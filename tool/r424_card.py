# -*- coding: utf-8 -*-
"""R424 写盘：master 追加 M2-15 批次卡与首段进度（纯 LF 追加，不整文件回写）。"""
import os

MASTER = r'C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r88_master_plan.md'

SEC = """
### 批次卡 M2-15（R424 立卡）：全场曝光定标（其余过曝图）

- **背景**：R423 证明 `SetAutoExposureMin` 是唯一有效旋钮（`max` 与 `percentBrightPixels` 无效）。R424 用全名重跑 smoke 后确认另有 4 张图在出生机位过曝——wheat 三关 173.3–176.0 亮度 / 24.2%–27.1% 裁剪，metro c1 171.4/20.20%、c2 168.8/15.94%，island c1 174.1/22.60%；另有 3 类偏暗但裁剪 ≤1.6%（cruise 70.4–96.8、skyisle 92.8–100.4、maze 77.5–114.1），不作处理。
- **目标**：把过曝图按类型定标到「裁剪相对现状降幅 ≥55% 且亮度落 140–170」（R423 改判口径），保留各类型时段氛围（wheat dusk 暖金、metro predawn 冷、island day 亮）。
- **影响面**：`tool\\build_type_campaign.ps1` 的 wheat / metro / island 三个分支各加 `--tone-min`；`tool\\coord2map.mjs` 不改（旋钮已在 R423 具备）；新增探针 `tool\\r424_tone_probe.py`（只读、不改工程）。
- **做法**：逐类型进游戏用 `ent_fire tonemap_global SetAutoExposureMin` 在同机位扫档（出生机位，与 smoke 普查同机位），按曲线选 min；再单图重建样板 → 全量三关。
- **验收**：出生机位裁剪降幅 ≥55%、亮度 140–170；vbsp 0 Error / 0 LEAK；双端 BSP/NAV 同哈希；smoke 用全名加载且 bad=[]。
- **回滚点**：`D:\\L4D2_Work\\R424_backup\\`（smoke 脚本改前版 + 三份文档 `.pre`）；旧 VPK 归档 `D:\\L4D2_Work\\archive\\addons_dup\\R424\\`。
- **预计轮数**：3（wheat 探针+样板 / wheat 全量 / metro + island）。
- **起止**：2026-12-05 21:41 起。
- **进度**：R424 立项，见下条。

### M2-15 进度（R424）

- **缺陷（本轮发现，推翻两轮结论）**：`tool\\r339_campaign_smoke.py` 把 `--maps` 当字面图名。R421（island r421i）与 R423（highrise r423h）都传了 `--maps c1,c2,c3`，脚本执行的是 `+map c1` / `+map c2` / `+map c3`，引擎按前缀加载了官方图 `c14m1_junkyard` / `c2m1_highway` / `c3m1_plankcountry`——留存的 `reports\\r339_c2_console.log` 里有 `Map: c2m1_highway`、`r339_c3_console.log` 里有 `Map: c3m1_plankcountry` 为证，`r339_c1_console.log` 通篇是 `maps/c14m1_junkyard/...` 的 cubemap 警告。**结论：这两轮的「smoke 3/3 loaded」不成立，作废。** R407w / R420h 当时传的是全名，不受影响。
- **修复**：新增 `resolve_map_names()`——含下划线的按全名原样使用，否则拼成 `<tag>_<短名>`；`--tag` 与 `--maps` 的帮助文本同步说明；启动时打印 `MAP_NAMES=`。文件 9,543→10,400 B（纯 LF，229 行），改前版 `D:\\L4D2_Work\\R424_backup\\r339_campaign_smoke.py.pre`。
- **重跑（全名生效，逐关核对 console 的 `Map:` 行）**：highrise `all15_highrise_r423h` 3/3 `map_line=True`、`bad=[]`；island `all15_island_r421i` 3/3 `map_line=True`、`bad=[]`。报告 `reports\\r339_all15_highrise_r423h_smoke.json`（已覆盖为真实结果）与 `reports\\r339_all15_island_r421i_smoke.json`。
- **真实曝光（出生机位，Rec.601 + max(R,G,B)≥245、每 4px 采样）**：highrise **120.8 / 0.75%**、153.1 / 10.86%、137.1 / 0.47%（R423 的 tone-min 0.35 在出生视角同样生效）；island **174.1 / 22.60%**、131.3 / 12.25%、110.0 / 2.07%。
- **全场普查（wheat/metro/cruise/skyisle/maze 用各自全名 smoke 图，口径同上）**：wheat 173.3/27.02、176.0/27.10、175.6/24.20；metro 171.4/20.20、168.8/15.94、131.3/4.55；cruise 96.8/1.55、79.5/0.29、70.4/0.73；skyisle 92.8/0.67、100.4/0.53、96.6/0.48；maze 114.1/0.55、80.5/1.07、77.5/1.02。数据 `D:\\L4D2_Work\\R424_build\\r424_census.json` / `r424_highrise_real.json` / `r424_island_real.json`。
- **排序**：wheat（3 关全超）→ island c1（22.6%）→ metro c1/c2（20.2% / 15.9%）。偏暗三类不动。
"""


def main() -> None:
    with open(MASTER, 'rb') as f:
        text = f.read().decode('utf-8')
    assert '\r\n' not in text, 'master 必须是纯 LF'
    if not text.endswith('\n'):
        text += '\n'
    text += SEC
    with open(MASTER, 'wb') as f:
        f.write(text.encode('utf-8'))
    print('master', os.path.getsize(MASTER))


if __name__ == '__main__':
    main()
