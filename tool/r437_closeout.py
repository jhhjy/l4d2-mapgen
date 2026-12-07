# -*- coding: utf-8 -*-
"""
r437_closeout.py —— 把 R437 收口段追加进三份台账

约束（沿用 R434-R436 的踩坑经验）：
  - master 是纯 LF；plan/state 是纯 CRLF，追加必须匹配原行尾；
  - 正文含中文，不能用 % 格式化，统一 str + encode('utf-8')；
  - 写前备份到 D:\\L4D2_Work\\R437_backup。
"""
import os
import shutil

REPORTS = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports"
BACKUP = r"D:\L4D2_Work\R437_backup"

MASTER = """
### R437 源码结论落地 + maze 重建验收（2026-12-06 03:39）

- 生成器源头：`make_maze_alone.py` 的 `weapon_ammo`→`weapon_ammo_spawn`（2 处）；
  `coord2map.mjs` / `patch_elevator_gen.mjs` 删除 `nav_mark_walkable` 点实体（共 4 行模板）；
  30 个生产 VMF 的脚本 `fadedist`→`fademaxdist`（35 处）；新增 `tool\\r437_fix_sources.py`、
  `tool\\r437_vmf_hygiene.py`（构建后清洗器）。
- 16 张现役 VMF 清洗：弹药类改名 8、删假导航种子 18、fadedist 2,506、
  雾键 24、影子距离 6、太阳颜色 9；备份在 `D:\\L4D2_Work\\R437_vmf_backup`。
- FGD 复检：非法 classname **38→0**（12 个 `camera` 为 Hammer 编辑器机位，按 editor-only 豁免）；
  非法键 **10,519→7,974**（减少 2,545，与 2,506+24+6+9 逐项吻合）；实体 18,591→18,573。
- maze 重建：VMF 1,879,440/2,739,717/3,639,975 B；BSP 14,621,648/15,544,296/21,208,940 B；
  VPK **60,770,473 B** 已装 addons；smoke 3/3 `bad=[]`。
- 下一步：其余 12 张 campaign VMF 已清洗但 BSP/VPK 未重编，按 island/wheat/metro/skyscraper
  分类型重建复拍；`uniformscale/modelscale` 做 1×/2× A/B；VPK 体积下降 4.47 MB 待逐项核对。
"""

PLAN = """
## R437 收口（2026-12-06 03:39，源码结论落地）

- 源头修复：`make_maze_alone.py` 弹药类 `weapon_ammo`→`weapon_ammo_spawn`；
  `coord2map.mjs:2006` 与 `patch_elevator_gen.mjs:20` 的 `nav_mark_walkable` 点实体删除
  （源码 nav_mesh.cpp:2572 证实它是 ConCommand，不是实体）。
- 键名修复：30 个生产 VMF 脚本、35 处 `fadedist`→`fademaxdist`；报告/校验脚本不动，避免改坏历史描述。
- 新增 `tool\\r437_vmf_hygiene.py`：按 classname 定向迁移雾/影子/太阳键，删假种子、改弹药类；
  `--check` 统计、`--apply` 备份后写回。16 图实跑：8 / 18 / 2,506 / 24 / 6 / 9。
- 复检：`r436_fgd_catalog.py` 加 `EDITOR_ONLY={camera}` 后，bad_cls 38→0；
  bad_key 10,519→7,974；实体 18,591→18,573。
- maze 全链：`-Type maze -Compile -Package -Install -Force` 重建 3 关，
  VPK 60,770,473 B，smoke 3/3（`r339_r437_maze_smoke.json`，bad=[]）。
- 未完成：island/wheat/metro/skyscraper 12 张只洗了 VMF、BSP/VPK 仍旧；
  scale 两键仍待 A/B；VPK 比旧包小 4.47 MB 待核对条目。
"""

STATE = """
## R437 源码结论落地（已收口 2026-12-06 03:39）

- 源头：`make_maze_alone.py` 弹药 2 处改 `weapon_ammo_spawn`；`coord2map.mjs`、`patch_elevator_gen.mjs`
  删除 `nav_mark_walkable` 假种子；30 个脚本 35 处 `fadedist`→`fademaxdist`。
- 新增：`tool\\r437_fix_sources.py`、`tool\\r437_vmf_hygiene.py`、`reports\\r437_fix_landing.md`、
  `reports\\r437_vmf_hygiene.json`、`reports\\r437_map_entity_check.json`。
- 16 图清洗：弹药 8、种子 18、fadedist 2,506、雾 24、影子 6、太阳 9；备份 `D:\\L4D2_Work\\R437_vmf_backup`。
- 复检：非法类 38→0（camera 12 按编辑器实体豁免）；非法键 10,519→7,974；实体 18,591→18,573。
- maze 重建：VPK 60,770,473 B 已装；smoke 3/3 `bad=[]`（`r339_r437_maze_smoke.json`）。
- next_action：其余 12 图按类型重建 BSP/VPK 并复拍（雾键生效后视觉可能变化）；
  `uniformscale/modelscale` 做同机位 1×/2× A/B；核对 VPK 体积差 4.47 MB 的条目去向。
"""


def append(path, section, label):
    data = open(path, "rb").read()
    if not data.endswith(b"\n"):
        data += b"\r\n" if data.count(b"\r\n") > (data.count(b"\n") - data.count(b"\r\n")) else b"\n"
    crlf = data.count(b"\r\n")
    lf = data.count(b"\n") - crlf
    eol = b"\r\n" if crlf >= lf else b"\n"
    body = section.replace("\n", eol.decode()).encode("utf-8")
    shutil.copy2(path, os.path.join(BACKUP, os.path.basename(path)))
    with open(path, "ab") as f:
        f.write(body)
    out = open(path, "rb").read()
    print("%-8s %s  %d B  CRLF=%d LF_only=%d" % (
        label, os.path.basename(path), len(out), out.count(b"\r\n"),
        out.count(b"\n") - out.count(b"\r\n")))


def main():
    os.makedirs(BACKUP, exist_ok=True)
    append(os.path.join(REPORTS, "r88_master_plan.md"), MASTER, "master")
    append(os.path.join(REPORTS, "r88_autopilot_plan.md"), PLAN, "plan")
    append(os.path.join(REPORTS, "r88_autopilot_state.md"), STATE, "state")


if __name__ == "__main__":
    main()
