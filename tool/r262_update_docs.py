# -*- coding: utf-8 -*-
"""R262：生成报告/覆盖表，并把结果追加到 plan 与 state。

只写 reports 与计划/状态文档，不修改任何地图文件。
重复运行不会重复追加 R262 段（按 `## R262` 标题判断）。
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
REPORTS = ROOT / "reports"
AUDIT = REPORTS / "r262_15map_full_readonly_audit.json"
PACK = REPORTS / "r262_maze_vpk_audit.json"
SMOKE = REPORTS / "r262_pack_smoke.json"
REPORT = REPORTS / "R262_15图巡检_包同步.md"
COVER = REPORTS / "r262_15map_coverage.md"
STATE = REPORTS / "r88_autopilot_state.md"
PLAN = REPORTS / "r88_autopilot_plan.md"

STATUS = {
    "island_c1": "core OK；NAV 头/影子 BSP/无 DCT 为历史债",
    "island_c2": "core OK；NAV 头/影子 BSP/无 DCT 为历史债",
    "island_c3": "core OK；NAV 头/影子 BSP/无 DCT 为历史债",
    "wheat_c1": "core OK；NAV 头/影子 BSP/无 DCT 为历史债",
    "wheat_c2": "core OK；DCT 警告仍在",
    "wheat_c3": "core OK；NAV 头/影子 BSP/无 DCT 为历史债",
    "maze_alone": "R262 包内 BSP/NAV 对齐；低区入口仍欠",
    "maze_c2": "core OK；1/3 BOT 留地面",
    "maze_c3": "core OK；西台控制面 0",
    "metro_c1": "core OK；PVS 非 0 但旧结论需修正",
    "metro_c2": "core OK；loose 读取",
    "metro_c3": "core OK；loose 读取",
    "skyscraper_c1": "core OK；NAV 头旧、缺近期 smoke",
    "skyscraper_c2": "core OK；R260 未验收、BOT 1/3",
    "skyscraper_c3": "core OK；loose 读取",
}


def load(p: Path) -> dict:
    """读取 JSON。"""
    return json.loads(p.read_text(encoding="utf-8"))


def main() -> None:
    """生成文档并追加计划/状态。"""
    audit = load(AUDIT)
    pack = load(PACK)
    smoke = load(SMOKE)
    rows = {r["map"]: r for r in audit["rows"]}
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    # 1. 正式报告
    lines = [
        "# R262 15 图全量巡检与 maze 包同步",
        "",
        f"- 时间：{now}（UTC+8）。",
        "- 目标图：`maze_alone`（仅发布包完整性）；全量巡检覆盖 15/15。",
        f"- 核心结果：**{audit['passed']}/{audit['total']}**，`all_pass={str(audit['all_pass']).lower()}`。",
        "- 本轮没有编译地图、没有改 VMF/几何；唯一正式改动是 `maze_campaign.vpk` 内 `maze_alone.bsp/.nav` 对齐。",
        "",
        "## 1. 巡检方法",
        "",
        "- 规范源：island/wheat/metro/skyscraper 取 `maps/campaign/`；maze 取 `maps/` 根。",
        "- 核心 90 项与 R247 口径一致：3 包存在 + 3 包条目 + 每图 5 项（源/游戏/解析/哈希/NAV）+ 9 个包内 BSP 哈希。",
        "- 额外诊断：NAV 头 offset 12 的 BSP 尺寸、根目录影子 BSP、PVS 字节长度、BSP 内 DCT、正式 console。",
        "",
        "## 2. 核心失败与唯一改动",
        "",
        "- 改前唯一核心失败：`maze_alone_pack_hash`。包内 BSP 仍是 R241 的 `11,364,143 B / 48D09FC4...`，"
        "而 loose/游戏已是 R261 的 `10,543,668 B / 381C39B0...`。",
        "- 风险：若把该 VPK 放进 addons，会静默覆盖 R261 连续钢坡与坡顶 landing。",
        f"- 备份：`{pack['source_vpk'].rsplit(chr(92), 1)[0]}`。",
        "- 动作：解包 191 条，只替换 `maps/maze_alone.bsp` 与 `maps/maze_alone.nav`，用 `vpk.exe` 完整重建。",
        f"- 包：`{pack['old_vpk_bytes']:,} B / {pack['old_vpk_sha256'][:16]}...` → "
        f"`{pack['new_vpk_bytes']:,} B / {pack['new_vpk_sha256'][:16]}...`，减少 "
        f"`{pack['old_vpk_bytes'] - pack['new_vpk_bytes']:,} B`。",
        f"- 条目：{pack['entries']} 条不变；变化恰为 `{pack['changed'][0]}`、`{pack['changed'][1]}`。",
        "- 包内 `maze_alone` BSP/NAV 与 loose 同哈希；c2/c3 BSP 未变且与 loose 同哈希；三张 maze BSP 均带 DCT；mission 未变。",
        "",
        "## 3. 包载入 smoke",
        "",
        f"- 严格性：临时把游戏目录 loose `maze_alone.bsp/.nav` 改名为 `.r262hidden`，只留 "
        f"`{smoke['addon_name']}` 供图；能载入才证明包内含 R261 图。",
        f"- 结果：`loaded={str(smoke['loaded']).lower()}`、`bad=[]`、截图 "
        f"`{Path(smoke['screenshot']).name}` {smoke['screenshot_size'][0]}×{smoke['screenshot_size'][1]} / "
        f"{smoke['screenshot_bytes']:,} B。",
        f"- console：`Map: maze_alone` 1 次，`FATAL ERROR` 0，测前 console fatal 0；临时 addon/cfg 已删，loose BSP/NAV 恢复同哈希。",
        f"- 诚实说明：console 未打印 addon 名（`addon_seen_in_console={str(smoke['addon_seen_in_console']).lower()}`），"
        "但 loose 图已临时移走，载入只能来自临时包；这是严格间接证明。",
        "",
        "## 4. 15 图核心状态",
        "",
        "| 地图 | 源 BSP | 实体 | 静态 | PVS | 游戏 | NAV | 包 | 最近改动 |",
        "|---|---:|---:|---:|---:|---|---|---|---|",
    ]
    for name, r in rows.items():
        pack_state = "loose" if r.get("pack_entry") is None else ("OK" if r.get("pack_match") else "MISMATCH")
        lines.append(
            f"| {name} | {r.get('bytes', 0):,} B | {r.get('entities', '-')} | {r.get('static_props', '-')} | "
            f"{(r.get('pvs') or 0):,} | {'OK' if r.get('game_match') else 'MISMATCH'} | "
            f"{'OK' if r.get('nav_bytes') else 'MISSING'} | {pack_state} | {r.get('cover_note', '')} |"
        )

    diagnostics = audit.get("diagnostics", [])
    lines += [
        "",
        "## 5. 债务诊断（19 条，不计入核心 90 项）",
        "",
        "- NAV 头 BSP 尺寸不一致 7 图：`island_c1/c2/c3`、`wheat_c1/c2/c3`、`skyscraper_c1`。",
        "- 根目录影子 BSP 与 campaign 规范源不一致 6 图：`island_c1/c2/c3`、`wheat_c1/c2/c3`。",
        "- BSP 内 PAK 无 DCT 6 图：同上 island/wheat 六图；正式 console 仍有 `missing stringtable dictionary`。",
        "- 修正旧结论：`metro_c1` PVS 字节长度为 `2,358,668 B`，不是 0；R245 之后旧 `PVS=0` 结论已过时，"
        "但是否全零仍需解压核验，不能直接写“PVS 已修”。",
        "",
        "完整逐项诊断见 `reports/r262_15map_full_readonly_audit.md`。",
        "",
        "## 6. 未闭环",
        "",
        "- `maze_alone` 低区 z0 入口仍未打通；R261 只证明坡面中段→z192 走道。",
        "- `maze_c2` 1/3 BOT 留地面；`maze_c3` 西台控制面 0。",
        "- `skyscraper_c2` R260 未验收，BOT 1/3 严格 z400、2/3 z412。",
        "- `skyscraper_c1` NAV 头旧、正式 smoke 仅 1,329 B 旧日志。",
        "- island/wheat 六图 NAV 头与影子 BSP 仍旧，属于发布卫生问题，不是本轮阻断。",
        "",
        "## 7. 下一步",
        "",
        "1. R263 优先 `maze_alone` 低区侧向入口：在低区 z0 与坡体东侧之间做真实可走连接，"
        "避免 BOT 卡在 `(2180,1600,0)`；内存不足时只做 VMF 设计/只读审计。",
        "2. R264 转 `skyscraper_c2` R260 回归：门楣/导轨改非碰撞或撤回，复测 3/3 BOT 与灯效。",
        "3. R265 发布卫生轮：7 图 NAV 头同步 + 6 图根目录影子 BSP 清理/对齐 + wheat DCT 核对；不编译。",
        "",
        "## 8. 证据与信心",
        "",
        "- 证据：`r262_15map_full_readonly_audit.json/.md`、`r262_maze_vpk_audit.json`、"
        "`r262_pack_smoke.json`、`r262_maze_pack_smoke.png`、`r262_15map_coverage.md`。",
        "- 信心指数：**8/10**。核心 90/90、包内哈希、严格包载入均有硬证据；"
        "扣分项是 19 条历史债务、包载入 console 未直接打印 addon 名、未做 BOT/战斗回归。",
        "",
    ]
    REPORT.write_text("\n".join(lines), encoding="utf-8")

    # 2. 15 图覆盖表
    cov = [
        "# R262 15 图覆盖表",
        "",
        f"- 生成时间：{now}（UTC+8）。",
        "- 范围：`island_c1/c2/c3`、`wheat_c1/c2/c3`、`maze_alone/maze_c2/maze_c3`、`metro_c1/c2/c3`、`skyscraper_c1/c2/c3`。",
        "- 结论：15/15 已建、15/15 已纳入本轮只读巡检；**核心 90/90**。",
        "- 本轮正式几何改动 **0/15**；发布包完整性改动 **1/15**（`maze_alone` 包内 BSP/NAV 对齐）；无编译。",
        "",
        "| 图 | 最近实质轮次 | 核心 | 包 | 当前状态/欠账 |",
        "|---|---|---|---|---|",
    ]
    for name, r in rows.items():
        pack_state = "loose" if r.get("pack_entry") is None else ("OK" if r.get("pack_match") else "MISMATCH")
        cov.append(
            f"| {name} | {r.get('cover_note', '')} | {'OK' if r.get('parse_error') is None else 'ERR'} | {pack_state} | {STATUS[name]} |"
        )
    cov += [
        "",
        "## 说明",
        "",
        "- 核心 90 项口径与 R247 一致，R262 首次达到 90/90。",
        "- 90/90 只代表源/游戏/包哈希、BSP 解析与 NAV 存在；不代表 BOT、战斗、换关全部通过。",
        "- 19 条债务诊断见 `r262_15map_full_readonly_audit.md`；其中 7 图 NAV 头、6 图影子 BSP、6 图无 DCT。",
        "- `metro_c1` 旧 `PVS=0` 结论已被本轮字节审计推翻为 `2,358,668 B`，但“是否全零”未解压核验。",
        "",
        "## 证据指针",
        "",
        "- `reports/r262_15map_full_readonly_audit.json/.md`",
        "- `reports/r262_maze_vpk_audit.json`",
        "- `reports/r262_pack_smoke.json`、`reports/r262_maze_pack_smoke.png`",
        "- `reports/R262_15图巡检_包同步.md`",
        "",
    ]
    COVER.write_text("\n".join(cov), encoding="utf-8")

    # 3. 追加 state / plan（幂等）
    state_block = f"""

## R262 15 图全量巡检 + maze 包同步（{now}）

- 目标图：`maze_alone`（仅发布包完整性）；全量巡检 15/15；本轮正式几何改动 0/15，包完整性改动 1/15；无编译。
- 环境：开始可用内存 6,470/16,011 MB、占用 59.6%；无 `left4dead2/vbsp/vvis/vrad` 残留；C 127.04 GB、D 184.42 GB 可用。
- 巡检：核心 **90/90**、`all_pass=true`；19 条债务诊断。改前唯一失败 `maze_alone_pack_hash`，包内 BSP 仍是 R241 `11,364,143 B / 48D09FC4...`，源/游戏已是 R261 `10,543,668 B / 381C39B0...`。
- 唯一正式改动：`maze_campaign.vpk` 解包 191 条，只替换 `maps/maze_alone.bsp/.nav` 后完整重建；`77,516,531 B / CF6B...` → `76,693,096 B / 144F...`，减少 823,435 B；changed 恰为两项；c2/c3 BSP 未变且与 loose 同哈希；三张 maze BSP 均带 DCT；mission 未变。
- 包载入 smoke：临时把游戏 loose `maze_alone.bsp/.nav` 改名 `.r262hidden`，只留 `zzzz_r262_maze_pack_test.vpk`；`loaded=true`、`bad=[]`，`r262_maze_pack_smoke.png` 1280×720 / 1,621,075 B / `E506...`；测后 addon/cfg 删除，loose BSP `381C...`、NAV `5BFA...` 恢复同哈希。console 未打印 addon 名，`addon_seen_in_console=false`，属严格间接证明。
- 诊断：7 图 NAV 头 BSP 尺寸不一致（island 3、wheat 3、skyscraper_c1）；6 图根目录影子 BSP 与 campaign 源不一致（island 3、wheat 3）；6 图 BSP 内无 DCT（同 island/wheat）；`metro_c1` PVS 实为 `2,358,668 B`，旧 `PVS=0` 结论过时，但是否全零未解压核验。
- 未闭环：`maze_alone` 低区 z0 入口；`maze_c2` 1/3 BOT；`maze_c3` 西台；`skyscraper_c2` R260 未验收、BOT 1/3 严格 z400；`skyscraper_c1` 旧 NAV 头/旧 smoke。
- 清理：删除 `D:\\L4D2_Work\\r262_maze_vpk_stage` 192 文件 / 153,379,961 B；备份 `D:\\L4D2_Work\\r262_maze_vpk_20261201-2314` 保留；无游戏/编译残留；收尾可用 6,530 MB。
- 回收站：开始 163 项；删除 staging 后 368 项；`Clear-RecycleBin C` 返回 OK，D 挂起后停止；复核可见 399 项，C 1,204 文件/321,916,663 B、D 582 文件/296,888,958 B；**不宣称已完全清空**。
- 覆盖：15/15 已建、15/15 本轮巡检、核心 90/90；R261 前旧 89/90 已正式更新；仍不能把 90/90 当作 BOT/战斗全通过。
- 下一步：R263 `maze_alone` 低区侧向入口（内存不足只做设计/只读）；R264 `skyscraper_c2` R260 回归；R265 7 图 NAV 头 + 6 图影子 BSP + wheat DCT 发布卫生轮；`maze_c2` 1/3、`maze_c3` 西台、`metro_c1` PVS 解压核验排队。
- 报告：`reports/R262_15图巡检_包同步.md`；覆盖 `reports/r262_15map_coverage.md`。
- 信心指数：8/10（核心 90/90、包哈希、严格包载入硬证据；19 条债务、addon 名未进 console、未做 BOT/战斗回归是扣分项）。
"""
    state_text = STATE.read_text(encoding="utf-8")
    if "## R262 15 图全量巡检" not in state_text:
        STATE.write_text(state_text.rstrip() + state_block + "\n", encoding="utf-8")

    plan_block = f"""

## R262 15 图全量巡检 + maze 包同步（{now}）

- 目标图：`maze_alone`（发布包完整性）；全量巡检 15/15；本轮几何 0/15，包完整性 1/15；无编译。
- 结果：核心 **90/90**、`all_pass=true`；改前唯一失败 `maze_alone_pack_hash`，包内 BSP 仍是 R241 `11,364,143 B / 48D0...`，与 R261 源 `10,543,668 B / 381C...` 不一致。
- 改动：只替换 `maze_campaign.vpk` 内 `maps/maze_alone.bsp/.nav`；191 条不变，changed 恰为两项；新包 `76,693,096 B / 144F...`；c2/c3 未变且与 loose 同哈希；三图 BSP 均带 DCT。
- 验证：严格把 loose BSP/NAV 改名，只留临时 addon，`loaded=true / bad=[]`；截图 `r262_maze_pack_smoke.png` 1280×720；测后恢复同哈希。
- 债务：7 图 NAV 头旧（island 3、wheat 3、skyscraper_c1）；6 图影子 BSP 旧（island 3、wheat 3）；6 图 BSP 无 DCT；`metro_c1` PVS 长度 2,358,668 B，旧 PVS=0 结论过时，需解压核验是否全零。
- 下一步：
  1. R263 优先 `maze_alone` 低区 z0 侧向入口；目标消除 BOT 卡 `(2180,1600,0)`，若内存 <4 GB 只做 VMF 设计/只读审计；
  2. R264 `skyscraper_c2` R260 门楣/导轨非碰撞化或回退，复测 3/3 BOT 与灯效；
  3. R265 发布卫生轮：7 图 NAV 头同步 + 6 图根目录影子 BSP 对齐/归档 + wheat DCT 核对，不编译；
  4. 之后 `maze_c2` 1/3 BOT、`maze_c3` 西台、`metro_c1` PVS 解压核验、`skyscraper_c1` 正式 smoke。
- 证据：`reports/R262_15图巡检_包同步.md`、`r262_15map_full_readonly_audit.json/.md`、`r262_maze_vpk_audit.json`、`r262_pack_smoke.json`、`r262_15map_coverage.md`。
"""
    plan_text = PLAN.read_text(encoding="utf-8")
    if "## R262 15 图全量巡检" not in plan_text:
        PLAN.write_text(plan_text.rstrip() + plan_block + "\n", encoding="utf-8")

    print(json.dumps({
        "report": str(REPORT),
        "coverage": str(COVER),
        "state_appended": True,
        "plan_appended": True,
        "core": f"{audit['passed']}/{audit['total']}",
        "pack": pack["new_vpk_sha256"][:16],
        "smoke": smoke["loaded"],
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
