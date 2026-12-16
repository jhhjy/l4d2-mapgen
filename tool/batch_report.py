# -*- coding: utf-8 -*-
# =============================================================================
# batch_report.py —— 把 _r563_batch\batch_status.jsonl 汇总成一张人读的 markdown 表
#
# 为什么单独写：
#   1) batch15.ps1 只负责跑，不负责解释；汇总口径必须和门禁一致（NOT_MET=0 才算过）；
#   2) 一张表里同时给出"结构分 / 全量分 / nav / 实拍三项"，避免只报总分掩盖单项掉线；
#   3) 失败行保留 stage 与 error，不许静默丢行。
#
# 用法：
#   python tool\batch_report.py --root D:\L4D2_Work\_r563_batch --out reports\r563_batch15.md
# =============================================================================
import argparse
import json
import os
import sys
from datetime import datetime

# 表头：一行一图；列顺序按"先看结果、再看过程"排
COLS = [
    ("idx", "序"),
    ("name", "图"),
    ("theme", "主题"),
    ("seed", "种子"),
    ("nav_ratio", "nav"),
    ("shot_mean", "整组均值"),
    ("overexp", "最曝"),
    ("darkest", "最暗"),
    ("score_full", "全量分"),
    ("notmet_full", "NOT_MET"),
    ("stage", "停在"),
    ("sec", "用时s"),
]


def fmt(v, key):
    if v is None:
        return "-"
    if key in ("nav_ratio",):
        return f"{float(v):.4f}"
    if key in ("shot_mean", "darkest"):
        return f"{float(v):.1f}"
    if key in ("overexp",):
        return f"{float(v) * 100:.2f}%"
    return str(v)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=r"D:\L4D2_Work\_r563_batch")
    ap.add_argument("--out", default=r"reports\r563_batch15.md")
    a = ap.parse_args()

    src = os.path.join(a.root, "batch_status.jsonl")
    if not os.path.exists(src):
        sys.exit(f"没有记录文件：{src}")

    rows = []
    with open(src, encoding="utf-8-sig") as f:      # 兼容 PowerShell 写出的 BOM
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue

    rows.sort(key=lambda r: r.get("idx", 0))
    ok = [r for r in rows if r.get("ok")]
    lines = []
    lines.append("# R563 十五图放量结果（自动汇总）")
    lines.append("")
    lines.append(f"生成时间：{datetime.now():%Y-%m-%d %H:%M}　|　完成 {len(ok)}/{len(rows)} 张")
    lines.append("")
    lines.append("| " + " | ".join(c[1] for c in COLS) + " |")
    lines.append("|" + "|".join(["---"] * len(COLS)) + "|")
    for r in rows:
        lines.append("| " + " | ".join(fmt(r.get(k), k) for k, _ in COLS) + " |")
    lines.append("")
    # 失败/未达标的逐条列出原因，避免"表里都是 - 但没人知道为什么"
    bad = [r for r in rows if not r.get("ok")]
    if bad:
        lines.append("## 未达标 / 未完成")
        lines.append("")
        for r in bad:
            reason = r.get("error") or f"stage={r.get('stage')} not_met={r.get('notmet_full')}"
            lines.append(f"- `{r.get('name')}`（{r.get('theme')} / seed {r.get('seed')}）：{reason}")
        lines.append("")

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"写出 {a.out}（{len(rows)} 行，完成 {len(ok)}）")


if __name__ == "__main__":
    main()