# -*- coding: utf-8 -*-
"""r440_closeout.py —— R440 收口写盘（证据报告 + 三份台账）

三份台账的行尾口径（R439 起固定）：
    master r88_master_plan.md      纯 LF
    plan   r88_autopilot_plan.md   纯 CRLF
    state  r88_autopilot_state.md  纯 CRLF

踩过的坑（R439）：re.sub 在 CRLF 文件里 `$` 匹配到的是 \\n 之前，`.*` 会把行尾的
\\r 一起吃掉，替换串必须自己补回 \\r，否则整行退化成裸 LF。本脚本沿用该修法。
"""
import json
import re
import shutil
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
REPORTS = ROOT / "reports"
MASTER = REPORTS / "r88_master_plan.md"
PLAN = REPORTS / "r88_autopilot_plan.md"
STATE = REPORTS / "r88_autopilot_state.md"
BACKUP = Path(r"D:\L4D2_Work\R440_backup")

STAMP = datetime.now().strftime("%Y-%m-%d %H:%M")


def backup(p: Path):
    BACKUP.mkdir(parents=True, exist_ok=True)
    dst = BACKUP / p.name
    if not dst.exists():
        shutil.copy2(p, dst)


for p in (MASTER, PLAN, STATE):
    backup(p)

# ---------------------------------------------------------------- 证据报告
ab = json.loads((Path(r"D:\L4D2_Work\R440_probe\ab_measure.json")).read_text(encoding="utf-8"))
pairs = ab["pairs"]
clean = [p for p in pairs if abs(p["d"]) <= 2]
report = f"""# R440 · uniformscale / modelscale 死键定性报告

时间：{STAMP}
批次：M1-11（R440 立卡）

## 一、结论

`uniformscale` 与 `modelscale` 在 L4D2 下**不生效**，三条独立证据一致：

1. 源码全仓检索：`"modelscale"` / `"uniformscale"` 字面量 0 命中；唯一与缩放相关的键是
   `"scalevalue"`（`game/server/baseanimating.cpp:135`，整型 object scale level）。
2. FGD（`bin\\left4dead2.fgd` + `base.fgd`）中同样 0 命中——Hammer 从未把这两个键当过合法键。
3. 运行时读取：探针图三个 prop_dynamic 的 `m_flModelScale` 全部为 1（带 `modelscale 3` /
   `uniformscale 3` 的与不带键的完全一致）。
4. 同机位 A/B：带键版本与删键版本各拍一张，4 台 prop_static 的投影高度逐台比对，
   最大差 0 px。

## 二、探针图

- 生成器：`tool\\r440_scale_probe.mjs`（复用工程 `tool\\lib\\vmf.mjs` 的笔刷写法，
  手写 plane 点序会被 vbsp 判成内外翻转并泄漏——本轮已踩过一次）。
- A 版：`D:\\L4D2_Work\\R440_probe\\r440_scale_probe.vmf`（带键），BSP 150,860 B → nav_generate 后 1,641,584 B。
- B 版：`D:\\L4D2_Work\\R440_probe\\r440_scale_nokeys.vmf`（删键），BSP 150,828 B，差 32 B
  正好等于三条键字符串的长度。
- 房间 880×600×320u，4 台 `prop_static`（`props_office/vending_machine01.mdl`）+
  3 个 `prop_dynamic`（`props_urban/bench001.mdl`），出生点同机位。

## 三、运行时读数（console.log）

```
R440|p_dyn_none|scale=1
R440|p_dyn_model3|scale=1
R440|p_dyn_uniform3|scale=1
```

脚本：`tool\\r440_scale_probe.nut`（`logic_script` 挂载，`NetProps.GetPropFloat(e,"m_flModelScale")`）。
说明 L4D2 的 VScript 确实提供 `NetProps`，读完值正常，不是接口缺失导致的假阴性。

## 四、A/B 像素量化

脚本：`D:\\L4D2_Work\\r440_ab_measure.py`，结果 `D:\\L4D2_Work\\R440_probe\\ab_measure.json`。

| 目标（x 左界） | A 带键高 | B 删键高 | 差 |
| --- | --- | --- | --- |
""" + "\n".join(f"| {p['xA'][0]} | {p['hA']} | {p['hB']} | {p['d']} |" for p in pairs) + f"""

配对 {len(pairs)} 个，其中 {len(clean)} 个差 ≤2 px；唯一异常是 x≈671 那条带 +21 px，
对照实拍可见该带同时覆盖了一台动态长椅，长椅受物理/站位影响发生位移，不是模型缩放。

## 五、影响与下一步

- 这两个键在 15 张现役 VMF 里共 4,840 处（uniformscale 3,107 / modelscale 1,733，R436 统计），
  全部是无效负载，删除不改变任何渲染结果，只减小 VMF/实体块体积。
- 下一轮（R441）：`tool\\r437_vmf_hygiene.py` 增加 scale 规则并 `--apply` 到 12 张现役 ALL15，
  再按类型重建、对齐 NAV、重打包、smoke；maze/cruise/skyisle 的现役 VMF 同步处理。
"""
(REPORTS / "r440_scale_ab.md").write_text(report, encoding="utf-8", newline="\n")

# ---------------------------------------------------------------- master（纯 LF）
m = MASTER.read_text(encoding="utf-8")
block = f"""
### M1-11 进度（R440 定性完成，{STAMP}）

- **结论**：`uniformscale` / `modelscale` 在 L4D2 不生效，四条证据一致——源码 0 字面量（仅
  `"scalevalue"`，baseanimating.cpp:135）、FGD 0 命中、探针图三个 prop_dynamic 运行时
  `m_flModelScale` 全 = 1、同机位 A/B 四台 prop_static 高度差 0 px。
- **新增工具**：`tool\\r440_scale_probe.mjs`（探针图生成，`--strip` 出删键对照版）、
  `tool\\r440_scale_probe.nut`（运行时缩放读数）；报告 `reports\\r440_scale_ab.md`。
- **踩坑**：手写 brush plane 点序会把笔刷写成内外翻转，vbsp 报 `bounds out of range` 并泄漏；
  必须复用 `tool\\lib\\vmf.mjs` 的 `side()`（plane 三点按 p1,p3,p2 写）。
- **下一步**：`r437_vmf_hygiene.py` 加 scale 规则 → 12 张现役 ALL15 重清 → 分类型重建。
"""
# 幂等保护：重复执行时不再追加第二份
if "### M1-11 进度（R440 定性完成" not in m:
    MASTER.write_text(m + block, encoding="utf-8", newline="")

# ---------------------------------------------------------------- plan（纯 CRLF）
# 注意：Path.read_text(newline=) 会 TypeError，必须用 open(newline="")
with open(PLAN, "r", encoding="utf-8", newline="") as f:
    p = f.read()
sec = (
    f"\r\n## R440 收口（{STAMP}，scale 死键定性）\r\n\r\n"
    "- **批次**：M1-11（R440 立卡）——`uniformscale` / `modelscale` 是否被引擎解析。\r\n"
    "- **源码**：全仓 `.cpp/.h` 检索，只有 `\"scalevalue\"`（baseanimating.cpp:135）一个键；\r\n"
    "  `\"modelscale\"` / `\"uniformscale\"` 字面量 0 命中；FGD 同样 0 命中；VBSP staticprop 不读缩放键。\r\n"
    "- **探针**：`tool\\r440_scale_probe.mjs` 复用 `tool\\lib\\vmf.mjs` 生成 880×600×320u 房间，\r\n"
    "  4 台 prop_static（vending_machine01）+ 3 个 prop_dynamic（bench001）；\r\n"
    "  带键 BSP 150,860 B、删键 BSP 150,828 B，差 32 B = 三条键字符串长度。\r\n"
    "- **运行时**：console.log 三段 `R440|p_dyn_*|scale=1`，带 `modelscale 3` / `uniformscale 3`\r\n"
    "  与不带键完全一致；`NetProps.GetPropFloat` 可用，排除接口缺失导致的假阴性。\r\n"
    "- **A/B 像素**：同机位两张实拍逐目标比对，4 台静态模型高度差 0 px；唯一 +21 px 的测量带\r\n"
    "  同时覆盖一台动态长椅，属物理位移干扰（`D:\\L4D2_Work\\R440_probe\\ab_measure.json`）。\r\n"
    "- **smoke**：`r440_scale_probe` 与 `r440_scale_nokeys` 均 `all_loaded=true`、`bad=[]`，\r\n"
    "  截图 `D:\\L4D2_Work\\shots\\r339_r440_scale_probe.png`（1,639,669 B）/ `..._nokeys.png`（1,646,712 B）。\r\n"
    "- **副产物结论**：nav 生成脚本会临时移走 addons 并撤走松散 BSP；跑 smoke 前要手工补 BSP/NAV，\r\n"
    "  且必须先归档旧 console.log（否则 CModelLoader 历史行会触发预检中止）。\r\n"
    "- **链路终止原因（26.5）**：08:14 到点（55 分钟预算用完），剩余工作（清键 + 12 图重建）\r\n"
    "  属重编译批次，单轮放不下；按 `26.4 ①` 收口，next_action 指向 R441 清键与重建。\r\n"
)
PLAN.write_text(p + sec, encoding="utf-8", newline="")

# ---------------------------------------------------------------- state（纯 CRLF）
with open(STATE, "r", encoding="utf-8", newline="") as f:
    s = f.read()
lines = s.split("\r\n")
new_latest = (
    "- 最新轮次：R440 **scale 死键定性完成（M1-11）**：源码 0 字面量（仅 `scalevalue`）+ FGD 0 命中 + "
    "探针图三个 prop_dynamic 运行时 `m_flModelScale` 全 = 1 + 同机位 A/B 四台 prop_static 高度差 0 px，"
    "四条证据一致判定 `uniformscale`/`modelscale` 无效；带键/删键 BSP 只差 32 B（键字符串长度）。"
)
idx = {l.split("：")[0]: i for i, l in enumerate(lines) if l.startswith(("- 最新轮次", "- 上一轮摘要", "- 上两轮摘要", "- 上三轮摘要", "- 上四轮摘要", "- 上五轮摘要"))}
order = ["- 最新轮次", "- 上一轮摘要", "- 上两轮摘要", "- 上三轮摘要", "- 上四轮摘要", "- 上五轮摘要"]
if all(k in idx for k in order):
    old = [lines[idx[k]] for k in order]
    lines[idx["- 最新轮次"]] = new_latest
    for i in range(1, 6):
        src = old[i - 1]
        # 上一轮摘要原本是最新轮次行，开头是「- 最新轮次：」，需要换成「- 上一轮摘要：」
        body = src.split("：", 1)[1] if "：" in src else src
        lines[idx[order[i]]] = f"{order[i]}：{body}"

lines = [l for l in lines]
for i, l in enumerate(lines):
    if l.startswith("- 最近轮次收口："):
        lines[i] = f"- 最近轮次收口：R440（{STAMP}；scale 死键四条证据定性完成，待 R441 清键重建）"
    elif l.startswith("- next_action："):
        lines[i] = (
            "- next_action：R441：`tool\\r437_vmf_hygiene.py` 增加 scale 规则（删 `uniformscale`/`modelscale`），"
            "先对 metro c1 单图 `--apply` + 重建 + FGD 复检，通过后铺到 12 张现役 ALL15 与 "
            "maze/cruise/skyisle 现役 VMF，按类型重编/对齐 NAV/重打包/安装/smoke。"
        )
STATE.write_text("\r\n".join(lines), encoding="utf-8", newline="")

# ---------------------------------------------------------------- 复核
for p_ in (MASTER, PLAN, STATE):
    b = p_.read_bytes()
    crlf = b.count(b"\r\n")
    lf_only = b.count(b"\n") - crlf
    print(f"{p_.name}: {len(b)} B, CRLF={crlf}, lf_only={lf_only}")
print("report:", (REPORTS / "r440_scale_ab.md").stat().st_size, "B")
