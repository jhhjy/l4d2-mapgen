# -*- coding: utf-8 -*-
"""R137：把 island_c1 撤离油灯结果追加进计划与状态。"""
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
PLAN = ROOT / "reports" / "r88_autopilot_plan.md"
STATE = ROOT / "reports" / "r88_autopilot_state.md"

PLAN_TEXT = """
- R137 海岛 c1 撤离油灯（2026-11-28 21:48–22:35）：
  - 目标：`island_c1` 出生木甲板的撤离货盘左前补一盏旧油灯，作为 R131 撤离角的最后一件环境线索；只改 BSP 实体，不改几何/天气/光照贴图/换关。
  - 先试 `coord2map/island_wood -> island_deck` 湿甲板 VMT，实拍只轻微压暗、没有可见湿面高光，判定低价值并回滚；最终包不包含该 VMT。
  - 最终实体：`r137_evac_lantern`（`models/props_unique/spawn_apartment/lantern.mdl`，origin `2752 -385 732`，`prop_dynamic`，`solid 0`）；`r137_lantern_glow`（`sprites/glow01.vmt`，origin `2752 -385 758`，橙色、`rendermode 9`、`scale 0.8`）；`r137_lantern_light`（`light_dynamic`，origin `2752 -385 746`，`_light 255 176 92 255`，brightness 5，distance 360）。
  - BSP 11,464,524 B / `04C1A16B...` → 11,738,652 B / `BC5AB5D0...`；新 ENT 274,128 B，PAK 6,842,184 → 7,116,312，其余 63 个 lump 载荷不变、offset 按 +274,128 后移。
  - VPK 191 条 103,265,689 B / `F31ABB6B...` → 103,539,817 B / `D5421CB7...`；相对基线只变 `maps/island_c1.bsp`；项目源包/游戏 addons/包内 BSP 同哈希。
  - 审计 `reports/r137_island_c1_final_audit.json` 16/16，`all_pass=true`；控制台 `r137_island_c1_final_console.log` 无材质/模型/MapEntity/CModelLoader/NULL/not precached/Engine Error；末尾 `No Steam logon` 是截图后的 Steam 掉线。
  - 实拍 `r137_island_c1_before.png`、`r137_island_c1_lantern_final2.png`、`r137_island_c1_compare.png`、`r137_island_c1_lantern_crop.png`；灯体完整、底座贴甲板、有阴影，但暖光/光晕在默认截图里几乎不可见。
  - 局限：只注入 BSP 实体、未同步 `island_c1.vmf`；`light_dynamic`/`env_sprite` 视觉未验收；只测默认视角，无走位/碰撞/拾取/换关回归；灯 `solid 0` 不挡路。
  - 下一步：R138 `island_c2`，优先给出生区补一处可读的疏散/风暴线索；仍单图单改动。
"""

STATE_TEXT = """
- R137 island_c1 撤离油灯（2026-11-28 21:48–22:35）：
  - 目标：`island_c1` 出生木甲板；唯一主改动是在 R131 撤离货盘左前补一盏旧油灯，完成“撤离角”的环境叙事。`covered_maps=island_c1`；`last_15_rounds=R123,R124,R125,R126,R127,R128,R129,R130,R131,R132,R133,R134,R135,R136,R137`；15/15 已建、15/15 有优化记录；本轮是 `island_c1` 第二次实质优化。
  - 失败/回滚：先做 `island_wood -> island_deck` 湿甲板材质（自定义 phong VMT），实拍仅轻微压暗、没有可见湿面高光，判定低价值并恢复基线；最终 `island_campaign.vpk` 不含 `island_deck.vmt`。两次位置修正：油灯先在托盘外浮空，再降到甲板面。
  - 最终实体：`r137_evac_lantern`（`models/props_unique/spawn_apartment/lantern.mdl`，origin `2752 -385 732`，`prop_dynamic`，`solid 0`）；`r137_lantern_glow`（`sprites/glow01.vmt`，origin `2752 -385 758`，`rendercolor 255 140 50`，`renderamt 255`，`rendermode 9`，`scale 0.8`）；`r137_lantern_light`（`light_dynamic`，origin `2752 -385 746`，`_light 255 176 92 255`，`brightness 5`，`distance 360`）。
  - BSP：11,464,524 B / `04C1A16B...` → 11,738,652 B / `BC5AB5D0...`；ENT `6,568,708/273,476` → `6,842,184/274,128`；PAK `6,842,184/1,578,466` → `7,116,312/1,578,466`；其余 63 个 lump 载荷与相对 offset 关系通过审计。
  - VPK：191 条 103,265,689 B / `F31ABB6B...` → 103,539,817 B / `D5421CB7...`；相对基线只变 `maps/island_c1.bsp`；源包/游戏 addons/包内 BSP 同哈希。
  - 审计：`reports/r137_island_c1_final_audit.json` 16/16，`all_pass=true`；灯体地面接触 732.0、武器净空 `[]`、pack 191 条、only_c1_bsp_changed。
  - 控制台：`reports/r137_island_c1_final_console.log`；`Map: island_c1` 6 次（多轮测试累计），`This map is not final=0`、`missing stringtable dictionary=0`、材质/模型/MapEntity/CModelLoader/NULL/not precached/Engine Error=0；`Invalid counterterrorist spawnpoint=101` 与 `SCRIPT PERF WARNING=31` 为地图/脚本既有噪声；`No Steam logon=15` 主要是截图后 Steam 掉线。
  - 实拍：`reports/r137_island_c1_before.png`、`r137_island_c1_lantern_final2.png`（默认视角，灯体完整、底座贴甲板、有阴影）、`r137_island_c1_compare.png`、`r137_island_c1_lantern_crop.png`。暖光/光晕在默认截图里几乎不可见，未通过“光照可见”验收。
  - 局限：只注入 BSP 实体，未同步 VMF，未来从 VMF 重编译会丢失油灯；`light_dynamic`/`env_sprite` 未显现；只测默认视角，未做走位/碰撞/拾取/战斗/换关回归；游戏已关。
  - 下一步：R138 `island_c2`，仍只做一个高价值改动；不新建定时任务，只有明确说“停止每小时 L4D2 自动优化”才结束。
"""


def main() -> None:
    """幂等追加：同一轮已存在时不重复写。"""
    for path, text, marker in (
        (PLAN, PLAN_TEXT, "- R137 海岛 c1 撤离油灯"),
        (STATE, STATE_TEXT, "- R137 island_c1 撤离油灯"),
    ):
        old = path.read_text(encoding="utf-8")
        if marker in old:
            print(f"SKIP {path.name}")
            continue
        with path.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write("\n" + text.strip() + "\n")
        print(f"APPENDED {path.name}")


if __name__ == "__main__":
    main()
