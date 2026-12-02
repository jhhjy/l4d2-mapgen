# -*- coding: utf-8 -*-
"""R144 收口：更新 15 图基线矩阵，并把 R144 写入 state / plan。"""

from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
STATE = ROOT / "reports" / "r88_autopilot_state.md"
PLAN = ROOT / "reports" / "r88_autopilot_plan.md"

MATRIX = """## 全图覆盖矩阵（15 图，必须轮转）

用户已追加要求“优化所有地图”，因此每轮必须点名目标图，并记录覆盖状态；每 15 轮至少完成一次全图巡检，不允许长期只修 `wheat_c2`。

| 地图 | 当前基线 | 首要优化方向 |
|---|---|---|
| island_c1 | 11,738,652 B / 1,165 ents / 606 static props / 16 区热带雨 | R115 heavy 100；R116 花盆灌木已修；下一步出生甲板/林缘层次 |
| island_c2 | 11,737,136 B / 565 ents / 173 static props / 16 区热带雨 | R117 花盆灌木；R132 湿木地板；下一步出生屋外侧/海滩 |
| island_c3 | 21,105,732 B / 550 ents / 184 static props / 16 区热带雨 / DCT | R118 花盆灌木；R133 湿沙+搁浅小艇；下一步海滩远景 |
| wheat_c1 | 15,250,504 B / 1,012 ents / 1,656 static props / 18 闪电点 | R134 出生土屋暖灯；下一步田埂/灌溉细节 |
| wheat_c2 | 15,201,052 B / 1,030 ents / 1,680 static props / 18 闪电点 | R135 暴雨湿土路；下一步雷声人耳/闪电视角 |
| wheat_c3 | 15,246,276 B / 1,004 ents / 1,658 static props / 18 闪电点 | R136 雷雨信标；下一步通信节点周边 |
| maze_alone | 14,243,815 B / 528 ents / 243 static props / 雾控制器 | R142 出生室出口牌；下一步长走廊可读性 |
| maze_c2 | 14,253,916 B / 633 ents / 243 static props / PVS 786,558 | R143 出生室消防水带箱；下一步走廊可读性 |
| maze_c3 | 14,573,046 B / 526 ents / 243 static props / PVS 1,955,315 | R144 出生室消防立管；下一步长走廊可读性 |
| metro_c1 | 14,491,418 B / 477 ents / 159 static props / PVS 2,368,898 | R104 PVS；R125 出生地面杂物；下一步站台细节 |
| metro_c2 | 24,196,524 B / 711 ents / 217 static props / PVS 6,496,880 | R110 共享吊顶；R126 出生座椅；下一步站台细节 |
| metro_c3 | 36,177,614 B / 634 ents / 219 static props / PVS 5,300,143 | R114 环境反弹光；R130 夜班垃圾桶/报纸；下一步其他站位 |
| skyscraper_c1 | 20,443,949 B / 1,121 ents / 653 static props / 城市雨 | R127 西墙根街面杂物；下一步立面/屋顶层次 |
| skyscraper_c2 | 22,165,680 B / 1,148 ents / 666 static props / 城市雨 | R128 出生点旧井盖；下一步屋顶层次 |
| skyscraper_c3 | 23,182,648 B / 1,143 ents / 737 static props / 城市雨 | R129 排水沟/油漆桶；下一步屋顶层次 |

审计来源：`reports/r144_allmaps_audit.json` / `.md`（2026-11-29 只读巡检，15/15 规范源与游戏同哈希，60/60 检查通过；`maps` 根目录下 island/wheat 6 张旧影子副本仍在，未删）。

"""

R144_STATE = """
- R144 `maze_c3` 出生室消防立管（2026-11-29 02:40–02:53）：
  - 目标：`maze_c3` 自 R121 只做过 DCT/开局换关修复；出生室北墙左侧、门洞旁空白；本轮只补一根旧消防立管，增加红色视觉锚点与室内消防设施连续性；不改几何/光照/天气/VPK 以外的资源/DCT。
  - 先核对：项目根与游戏副本均为 14,497,582 B / `3A43F5F1...`，不需要先修旧基线；备份 `maps/r144_maze_c3_gasmeter_20261129-0240/`（原 BSP、VMF 3,472,843 B、VPK 78,536,192 B / `628C4570...` 及游戏副本）。
  - 试错：① `models/props_urban/gas_meter.mdl` origin `1840 -12 32`，实拍像墙上的白色马桶，否决；② `fairgrounds_electric_box001.mdl` origin `1790 -6.2 1` angles `0 90 0`，实拍像白色货架，否决；两次都在 BSP/VPK 实拍后回滚，不保留。
  - 最终实体：`r144_maze_c3_firepipe`，`classname prop_dynamic_override`，`model models/props_equipment/firepipe01.mdl`，origin `1840.00 -5.00 32.00`，angles `0.0 180.0 0.0`，`solid 6`；模型 flags `0x11` 带 static_prop，必须 override 才渲染。VMF 已同步，3,473,244 B。
  - BSP：14,497,582 B / `3A43F5F1...` → 14,573,046 B / `DDAC1D37...`（+75,464 B；新 ENTITIES 块 75,464 B 插在原 PAK 前，PAK 偏移 12,918,827→12,994,291，PAK 长度 1,578,755 不变）；实体 525→526，static props 243 不变；64 lump 仅 ENTITIES 变化，其余 63 个逐字节一致。
  - VPK：191 条 78,536,192 B / `628C4570...` → 78,611,656 B / `AE4279E1...`；相对备份包只变 `maps/maze_c3.bsp`；项目包/游戏 addons/包内 BSP/游戏 loose 同哈希。
  - 审计：`reports/r144_maze_c3_final_audit.json` 32/32，`all_pass=true`；`r144_maze_c3_vpk_audit.json` `all_expected=true` / `all_game_match=true`；注入记录 `r144_maze_c3_firepipe_inject.json` 已改 `final_accepted`。
  - 控制台：`reports/r144_maze_c3_console.log` 6,361 B；`Map: maze_c3=1`、`Host_NewGame=2`；`This map is not final=0`、`missing stringtable dictionary=0`、`Error reading material=0`、`Material not found=0`、`not precached=0`、`CModelLoader=0`、`MapEntity=0`、`Engine Error=0`、`Leak=0`、`classname missing=0`；`Invalid counterterrorist spawnpoint=8` 为原图既有噪声。
  - 实拍：`r144_maze_c3_before.png` / `r144_maze_c3_firepipe.png` 同出生视角；对照 `r144_maze_c3_compare.png`，ROI `(400,120,500,390)` 红色像素 0→2,878、近白 3→238；细节 `r144_maze_c3_firepipe_crop.png`。画面中红色竖管、阀门和白管在门洞左侧清楚可见；队友位置不同，不是严格同状态。
  - 15 图巡检：`r144_allmaps_audit.json` / `.md` 60/60，15/15 规范源与游戏同哈希；规范源规则 island/wheat/metro/skyscraper→`maps/campaign`，maze→`maps/` 根；发现 island/wheat 根目录同名 BSP 是旧影子副本（6 张，只读记录，未删）；metro/skyscraper 无战役 VPK，按 loose 读取。
  - 局限：只测出生点一个机位，未做走位/碰撞/换关回归；`solid 6` 已设碰撞但未绕行实测；VMF 已同步但未从 VMF 重编译复核。
  - 清理：`_r144_stage_maze` / `_r144_stage_maze.vpk` / `_r144_type_probe` 已删；失败实拍 gas meter/meter box 与 4 张候选贴图预览已删；游戏已关，vbsp/vvis/vrad 0；回收站未清空，`Clear-RecycleBin` 45 秒后台任务仍挂起被停止，Shell 计数 2,004，未宣称已清理。
  - 下一步：R145 优先 `island_c2` 出生屋外侧/海滩单点，或 `maze_c3` 长走廊可读性；仍单图单改动；不新建定时任务。
"""

R144_PLAN = """
- R144 `maze_c3` 出生室消防立管（2026-11-29 02:40–02:53）：
  - 目标：`maze_c3` 出生室北墙左侧、门洞旁补一根旧消防立管；只改一张图、只加一组实体，不改几何/光照/天气/换关。
  - 先核对：根 BSP 与游戏副本同为 14,497,582 B / `3A43F5F1...`；备份 `maps/r144_maze_c3_gasmeter_20261129-0240/`。
  - 试错：`gas_meter` 像白色马桶、`fairgrounds_electric_box001` 像白货架，均否决；最终 `models/props_equipment/firepipe01.mdl` 以 `prop_dynamic_override` 渲染，`solid 6`。
  - 最终：BSP 14,573,046 B / `DDAC1D37...`，实体 525→526，static props 243，64 lump 仅 ENTITIES 变化；VPK 191 条 78,611,656 B / `AE4279E1...`，只变 `maps/maze_c3.bsp`；VMF 3,473,244 B。
  - 审计：`reports/r144_maze_c3_final_audit.json` 32/32；console 6,361 B，无材质/模型/MapEntity/CModelLoader/Engine Error/Leak；`Invalid counterterrorist spawnpoint=8` 为既有噪声。
  - 实拍：`r144_maze_c3_before.png` / `r144_maze_c3_firepipe.png` / `r144_maze_c3_compare.png` / `r144_maze_c3_firepipe_crop.png`；ROI 红色像素 0→2,878、近白 3→238。
  - 15 图巡检：`reports/r144_allmaps_audit.json` / `.md`，60/60，15/15 规范源与游戏同哈希；根目录 island/wheat 6 张旧影子副本仍未删。
  - 清理：staging、失败实拍与候选贴图预览已删；回收站未清空（Shell 2,004 项），不宣称已清理。
  - 下一步：R145 `island_c2` 出生屋外侧/海滩单点，或 `maze_c3` 长走廊可读性；仍单图单改动；不新建定时任务。
"""


def main() -> None:
    """替换矩阵并追加 R144 记录。"""
    state = STATE.read_text(encoding="utf-8")
    plan = PLAN.read_text(encoding="utf-8")

    start = plan.index("## 全图覆盖矩阵（15 图，必须轮转）")
    end = plan.index("## 每轮固定流程（建议 30–55 分钟）")
    plan = plan[:start] + MATRIX + plan[end:]

    if "- R144" not in state:
        state = state.rstrip() + R144_STATE
    if "- R144" not in plan:
        plan = plan.rstrip() + R144_PLAN

    STATE.write_text(state.rstrip() + "\n", encoding="utf-8")
    PLAN.write_text(plan.rstrip() + "\n", encoding="utf-8")
    print("STATE_BYTES", STATE.stat().st_size)
    print("PLAN_BYTES", PLAN.stat().st_size)
    print("STATE_HAS_R144", "- R144" in STATE.read_text(encoding="utf-8"))
    print("PLAN_HAS_R144", "- R144" in PLAN.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
