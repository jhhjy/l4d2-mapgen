# -*- coding: utf-8 -*-
"""r441_closeout.py —— R441 收口写盘（清洗器 scale 规则 + 副本验证）

行尾口径：master 纯 LF，plan/state 纯 CRLF；CRLF 文件用 open(newline="") 读，
re.sub 替换串自己补 \\r（R439 踩过的坑）。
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
BACKUP = Path(r"D:\L4D2_Work\R441_backup")
STAMP = datetime.now().strftime("%Y-%m-%d %H:%M")

BACKUP.mkdir(parents=True, exist_ok=True)
for p in (MASTER, PLAN, STATE):
    dst = BACKUP / p.name
    if not dst.exists():
        shutil.copy2(p, dst)

# ---------------- master：追加进度（幂等） ----------------
m = MASTER.read_text(encoding="utf-8")
block = f"""
### M1-11 进度（R441 清洗器 scale 规则落地，{STAMP}）

- **工具**：`tool\\r437_vmf_hygiene.py` 新增 `--scale`（默认关闭）与 `--out`；`process()` 增加
  `strip_scale` 参数，按整行删除 `uniformscale` / `modelscale`，统计键 `stats["scale"]`。
- **副本验证**（不动现役 VMF）：metro c1 副本删 46 个（uniformscale 28 + modelscale 18），
  cruise c1 副本顺带删 2 个雾死键；残留键复检全 0，实体数 495/141 不变。
- **编译验证**：删键后的 metro c1 副本 `vbsp -threads 1` exit 0，BSP 2,943,364 B，
  LEAK/leak/Error/FATAL/out of range/no visible sides 全 0；花括号 11,082/11,082 平衡。
- **下一步**：现役 12 张 ALL15 `--scale --apply` → 分类型重编 → NAV 对齐 → 重打包安装 → smoke；
  maze/cruise/skyisle 现役 VMF 同步（cruise/skyisle 另有 fogenable2/nearz 各 6 处）。
"""
if "### M1-11 进度（R441 清洗器 scale 规则落地" not in m:
    MASTER.write_text(m + block, encoding="utf-8", newline="")

# ---------------- plan：追加收口 ----------------
with open(PLAN, "r", encoding="utf-8", newline="") as f:
    p = f.read()
sec = (
    f"\r\n## R441 收口（{STAMP}，清洗器 scale 规则）\r\n\r\n"
    "- **改动**：`tool\\r437_vmf_hygiene.py` 加 `--scale` 开关（默认不删）与 `--out`；\r\n"
    "  删键按整行删除，实体块结构不受影响（统计新增 `scale`）。\r\n"
    "- **副本实测**：metro c1 删 46 键（28 uniformscale + 18 modelscale）、cruise c1 删 2 雾键；\r\n"
    "  残留键 0，实体数 495/141 不变（`D:\\L4D2_Work\\R441_stage\\hygiene_scale.json`）。\r\n"
    "- **编译实测**：删键 metro c1 副本 vbsp exit 0、BSP 2,943,364 B、六类问题词全 0、花括号平衡。\r\n"
    "- **未动现役**：12 张 ALL15 与 maze/cruise/skyisle 现役 VMF 一字未改，避免 VMF/BSP 代次不一致；\r\n"
    "  批量应用与重建放到 R442。\r\n"
    "- **链路终止原因（26.5）**：08:06 收口，R440+R441 合计 47 分钟，剩余预算不足以完成\r\n"
    "  12 张重编（单张 3–5 分钟），按 `26.4 ①` 结束链条；锁已释放，next_action 指向 R442 全量应用。\r\n"
)
PLAN.write_text(p + sec, encoding="utf-8", newline="")

# ---------------- state：摘要轮换 + 收口指针 ----------------
with open(STATE, "r", encoding="utf-8", newline="") as f:
    s = f.read()
lines = s.split("\r\n")
order = ["- 最新轮次", "- 上一轮摘要", "- 上两轮摘要", "- 上三轮摘要", "- 上四轮摘要", "- 上五轮摘要"]
idx = {}
for i, l in enumerate(lines):
    for k in order:
        if l.startswith(k) and k not in idx:
            idx[k] = i
new_latest = (
    "- 最新轮次：R441 **清洗器 scale 规则落地（M1-11）**：`r437_vmf_hygiene.py` 加 `--scale`（默认关）与 `--out`；"
    "metro c1 副本删 46 键（28+18）、cruise c1 删 2 雾键，残留 0、实体数不变；删键后 metro c1 vbsp exit 0、"
    "BSP 2,943,364 B、LEAK/Error/FATAL/out of range 全 0、花括号平衡。现役 VMF 未动。"
)
if all(k in idx for k in order):
    old = [lines[idx[k]] for k in order]
    lines[idx["- 最新轮次"]] = new_latest
    for i in range(1, 6):
        body = old[i - 1].split("：", 1)[1] if "：" in old[i - 1] else old[i - 1]
        lines[idx[order[i]]] = f"{order[i]}：{body}"

for i, l in enumerate(lines):
    if l.startswith("- 最近轮次收口："):
        lines[i] = f"- 最近轮次收口：R441（{STAMP}；清洗器 scale 规则 + 副本编译验证，现役未动）"
    elif l.startswith("- next_action："):
        lines[i] = (
            "- next_action：R442：对 12 张现役 ALL15 跑 `r437_vmf_hygiene.py --scale --apply`，"
            "再按类型用 `r438_compile_all15.ps1` 重编（metro c2 需 staging 重试）、`r438_align_nav.py` 对齐、"
            "`r438_finalize_all15.ps1` 重打包安装、12 图 smoke；maze/cruise/skyisle 现役 VMF 同步清键后重建。"
        )
STATE.write_text("\r\n".join(lines), encoding="utf-8", newline="")

for p_ in (MASTER, PLAN, STATE):
    b = p_.read_bytes()
    crlf = b.count(b"\r\n")
    print(f"{p_.name}: {len(b)} B, CRLF={crlf}, lf_only={b.count(b'\n')-crlf}")
