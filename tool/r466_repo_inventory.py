#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
r466_repo_inventory.py —— M4-02「GitHub 仓库交付」的只读盘点器（全中文注释）

用途
----
1. 盘点仓库工作区（tracked + untracked-not-ignored）的文件数、体积、目录分布；
2. 建立「谁引用谁」的引用图：扫描 .ps1/.mjs/.js/.py/.bat/.cmd/.nut/.json/.md 文本里
   出现的文件名 token，反推每个脚本被哪些文件引用；
3. 从入口（根目录 .bat + 显式声明的入口脚本）出发做可达性闭包；
4. 输出两类清单：
   - keep：入口可达闭包（必须留在仓库）
   - orphan：没有被任何文件引用、也不在闭包里的「孤儿脚本」（M4-02 的归档候选）
5. 全部只读：不移动、不删除、不改写任何工程文件，只写 reports/ 下的报告。

用法
----
python tool/r466_repo_inventory.py            # 生成 reports/r466_repo_inventory.{json,md}
python tool/r466_repo_inventory.py --quiet    # 只在控制台打印一行摘要
"""

import argparse
import json
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime

# 仓库根 = 本文件的上一级目录的上一级（tool/ 的父目录）
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 允许被当作「源码」扫描的文本后缀（只读，不改）
TEXT_SUFFIXES = {
    ".ps1", ".psm1", ".mjs", ".js", ".py", ".bat", ".cmd",
    ".nut", ".json", ".md", ".txt", ".vbs", ".vdf",
}

# 文件名 token：允许路径前缀，但最终只取 basename
TOKEN_RE = re.compile(
    r"[A-Za-z0-9_\-\.\u4e00-\u9fa5]{1,160}\.(?:ps1|psm1|mjs|js|py|bat|cmd|nut)\b",
    re.IGNORECASE,
)

# Python 的 import / from ... import 语句（模块名不带 .py，需单独映射）
PY_IMPORT_RE = re.compile(
    r"^[ \t]*(?:from|import)[ \t]+([A-Za-z0-9_\.]+)",
    re.MULTILINE,
)

# 显式声明的入口（即使暂时没人引用也必须留在仓库）
DECLARED_ENTRIES = [
    "tool/build_all_15maps.ps1",
    "tool/build_type_campaign.ps1",
    "tool/r88_lock.ps1",
    "tool/r463_gate_chain.ps1",
    "tool/nav_generate_map.ps1",
    "tool/r438_compile_all15.ps1",
    "tool/steam_shot_sentinel.ps1",
    "tool/capture-game.ps1",
]

# 单文件扫描上限：超过就不当文本读（防止误吞大文件）
MAX_SCAN_BYTES = 2 * 1024 * 1024


def git_lines(args):
    """调用 git 并返回按行切分的结果（失败返回空列表，不抛异常）。"""
    try:
        out = subprocess.run(
            ["git"] + args,
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
    except OSError:
        return []
    if out.returncode != 0:
        return []
    text = out.stdout.decode("utf-8", "replace")
    return [ln.strip() for ln in text.splitlines() if ln.strip()]


def rel(path):
    """把绝对路径转成仓库内相对路径（统一用 /）。"""
    return os.path.relpath(path, ROOT).replace("\\", "/")


def collect_files():
    """收集 tracked 与 untracked(not ignored) 两类文件清单。"""
    tracked = set(git_lines(["ls-files"]))
    untracked = set(git_lines(["ls-files", "--others", "--exclude-standard"]))
    return tracked, untracked


def scan_refs(all_files):
    """
    扫描所有文本文件，构建 basename -> 引用者集合 的反向表。
    返回 (refs, read_count, skipped_big, duplicate_names)。
    """
    # 先建立 basename 索引，便于判断 token 是否真的是仓库里的文件
    by_name = defaultdict(list)
    for f in all_files:
        by_name[os.path.basename(f).lower()].append(f)

    refs = defaultdict(set)  # basename(lower) -> {引用者相对路径}
    read_count = 0
    skipped_big = 0

    for f in sorted(all_files):
        ext = os.path.splitext(f)[1].lower()
        if ext not in TEXT_SUFFIXES:
            continue
        ap = os.path.join(ROOT, f)
        try:
            size = os.path.getsize(ap)
        except OSError:
            continue
        if size > MAX_SCAN_BYTES:
            skipped_big += 1
            continue
        try:
            with open(ap, "rb") as fh:
                raw = fh.read()
        except OSError:
            continue
        # 统一按 UTF-8 解码（坏字节替换），中文文件名也能匹配
        text = raw.decode("utf-8", "replace")
        read_count += 1
        for m in TOKEN_RE.finditer(text):
            token = m.group(0).replace("\\", "/")
            base = os.path.basename(token).lower()
            if base in by_name:
                refs[base].add(f)
        # Python 的 import 语句不带 .py 后缀，单独补一轮：
        #   import nav_parser / from nav_parser import xxx
        # 按「模块名 == 文件 stem」映射到 tool/ 下的同名 .py
        if ext == ".py":
            for m in PY_IMPORT_RE.finditer(text):
                mod = m.group(1).split(".")[-1].lower()
                key = mod + ".py"
                if key in by_name:
                    refs[key].add(f)

    duplicates = {k: v for k, v in by_name.items() if len(v) > 1}
    return refs, read_count, skipped_big, duplicates


def entry_roots(all_files, refs, by_name):
    """计算入口集合：根目录 .bat 里点名的脚本 + 显式声明入口（存在才收）。"""
    entries = set()
    for f in all_files:
        if "/" in f and not f.startswith("tool/"):
            continue
        if not f.lower().endswith((".bat", ".cmd")):
            continue
        ap = os.path.join(ROOT, f)
        try:
            if os.path.getsize(ap) > MAX_SCAN_BYTES:
                continue
            with open(ap, "rb") as fh:
                text = fh.read().decode("utf-8", "replace")
        except OSError:
            continue
        for m in TOKEN_RE.finditer(text):
            base = os.path.basename(m.group(0).replace("\\", "/")).lower()
            for p in by_name.get(base, []):
                entries.add(p)

    for relpath in DECLARED_ENTRIES:
        if os.path.exists(os.path.join(ROOT, relpath)):
            entries.add(relpath)
    return entries


def closure(entries, refs, by_name):
    """从入口出发做广度优先闭包：被入口（或闭包内文件）引用的脚本都算可达。"""
    seen = set()
    queue = list(entries)
    while queue:
        cur = queue.pop()
        if cur in seen:
            continue
        seen.add(cur)
        # 正向：读这个文件里引用的其他文件
        ap = os.path.join(ROOT, cur)
        ext = os.path.splitext(cur)[1].lower()
        if ext not in TEXT_SUFFIXES:
            continue
        try:
            if os.path.getsize(ap) > MAX_SCAN_BYTES:
                continue
            with open(ap, "rb") as fh:
                text = fh.read().decode("utf-8", "replace")
        except OSError:
            continue
        for m in TOKEN_RE.finditer(text):
            base2 = os.path.basename(m.group(0).replace("\\", "/")).lower()
            for p in by_name.get(base2, []):
                if p not in seen:
                    queue.append(p)
        # Python 模块名按 stem 映射（import xxx 不带后缀）
        if ext == ".py":
            for m in PY_IMPORT_RE.finditer(text):
                key = m.group(1).split(".")[-1].lower() + ".py"
                for p in by_name.get(key, []):
                    if p not in seen:
                        queue.append(p)
    return seen


def round_bucket(name):
    """按文件名里的轮次前缀分桶：r465_xxx -> R465；没有则 'no-round'。"""
    m = re.match(r"^r(\d{3})", os.path.basename(name).lower())
    return ("R" + m.group(1)) if m else "no-round"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quiet", action="store_true", help="只打印一行摘要")
    args = ap.parse_args()

    tracked, untracked = collect_files()
    all_files = sorted(tracked | untracked)

    # 体积与目录分布
    total_bytes = 0
    sizes = {}
    for f in all_files:
        p = os.path.join(ROOT, f)
        try:
            s = os.path.getsize(p)
        except OSError:
            s = 0
        sizes[f] = s
        total_bytes += s

    top_dirs = Counter()
    top_bytes = Counter()
    for f in all_files:
        top = f.split("/")[0] if "/" in f else "(root)"
        top_dirs[top] += 1
        top_bytes[top] += sizes[f]

    ext_hist = Counter(os.path.splitext(f)[1].lower() or "(noext)" for f in all_files)

    refs, read_count, skipped_big, duplicates = scan_refs(all_files)
    by_name = defaultdict(list)
    for f in all_files:
        by_name[os.path.basename(f).lower()].append(f)

    entries = entry_roots(all_files, refs, by_name)
    keep = closure(entries, refs, by_name)

    # 孤儿 = 没有任何引用者、也不在闭包内、也不是入口
    orphan = []
    for f in all_files:
        base = os.path.basename(f).lower()
        if f in keep:
            continue
        if refs.get(base):
            continue  # 有引用者，但不在入口闭包里：属「悬空工具」，另计
        orphan.append(f)

    # 悬空 = 有引用者但不在闭包里（通常是历史脚本互相引用）
    dangling = []
    for f in all_files:
        base = os.path.basename(f).lower()
        if f in keep:
            continue
        if refs.get(base):
            dangling.append(f)

    orphan_rounds = Counter(round_bucket(f) for f in orphan)
    dangling_rounds = Counter(round_bucket(f) for f in dangling)

    report = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "repo_root": ROOT,
        "counts": {
            "tracked": len(tracked),
            "untracked_not_ignored": len(untracked),
            "total": len(all_files),
            "total_bytes": total_bytes,
            "total_mb": round(total_bytes / 1024 / 1024, 2),
            "text_files_scanned": read_count,
            "skipped_big_text": skipped_big,
            "entries": len(entries),
            "keep_closure": len(keep),
            "dangling": len(dangling),
            "orphan": len(orphan),
        },
        "top_dirs_by_count": top_dirs.most_common(20),
        "top_dirs_by_bytes": [(k, v) for k, v in top_bytes.most_common(20)],
        "ext_hist": ext_hist.most_common(20),
        "duplicate_basenames": {k: v for k, v in sorted(duplicates.items())[:50]},
        "entries": sorted(entries),
        "orphan_by_round": sorted(orphan_rounds.items()),
        "dangling_by_round": sorted(dangling_rounds.items()),
        "orphan_sample": sorted(orphan)[:200],
        "dangling_sample": sorted(dangling)[:200],
        "keep_sample": sorted(keep)[:200],
    }

    out_json = os.path.join(ROOT, "reports", "r466_repo_inventory.json")
    out_md = os.path.join(ROOT, "reports", "r466_repo_inventory.md")

    with open(out_json, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)

    lines = []
    lines.append("# R466 仓库只读盘点（M4-02 立卡依据）\n")
    lines.append("- 生成时间：%s" % report["generated_at"])
    lines.append("- 仓库根：`%s`\n" % ROOT)
    lines.append("## 一、规模\n")
    lines.append("| 口径 | 数值 |")
    lines.append("| --- | --- |")
    lines.append("| tracked（git ls-files） | %d |" % len(tracked))
    lines.append("| untracked 未忽略 | %d |" % len(untracked))
    lines.append("| 合计 | %d |" % len(all_files))
    lines.append("| 合计体积 | %.2f MB |" % (total_bytes / 1024 / 1024))
    lines.append("| 扫描的文本文件 | %d（超 2MB 跳过 %d） |" % (read_count, skipped_big))
    lines.append("| 入口文件 | %d |" % len(entries))
    lines.append("| 入口可达闭包 keep | %d |" % len(keep))
    lines.append("| 悬空（有引用但不可达） | %d |" % len(dangling))
    lines.append("| 孤儿（无任何引用） | %d |" % len(orphan))
    lines.append("")
    lines.append("## 二、顶层目录分布（按文件数）\n")
    lines.append("| 目录 | 文件数 | 体积(MB) |")
    lines.append("| --- | --- | --- |")
    for name, cnt in top_dirs.most_common(15):
        lines.append("| %s | %d | %.2f |" % (name, cnt, top_bytes[name] / 1024 / 1024))
    lines.append("")
    lines.append("## 三、扩展名分布（前 15）\n")
    lines.append("| 扩展名 | 数量 |")
    lines.append("| --- | --- |")
    for ext, cnt in ext_hist.most_common(15):
        lines.append("| %s | %d |" % (ext, cnt))
    lines.append("")
    lines.append("## 四、孤儿脚本按轮次分桶（前 30）\n")
    lines.append("| 轮次桶 | 数量 |")
    lines.append("| --- | --- |")
    for bucket, cnt in orphan_rounds.most_common(30):
        lines.append("| %s | %d |" % (bucket, cnt))
    lines.append("")
    lines.append("## 五、悬空脚本按轮次分桶（前 20）\n")
    lines.append("| 轮次桶 | 数量 |")
    lines.append("| --- | --- |")
    for bucket, cnt in dangling_rounds.most_common(20):
        lines.append("| %s | %d |" % (bucket, cnt))
    lines.append("")
    lines.append("> 说明：本报告只读生成，不移动、不删除任何文件。")
    lines.append("> keep 闭包是「从入口能直接/间接触达的脚本」，orphan 只是归档候选，")
    lines.append("> 是否归档要在 M4-02 样板阶段逐类确认（历史脚本可能仍被人工调用）。")

    with open(out_md, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")

    if args.quiet:
        print("R466_INV tracked=%d untracked=%d total=%d keep=%d dangling=%d orphan=%d bytes=%d" % (
            len(tracked), len(untracked), len(all_files), len(keep), len(dangling), len(orphan), total_bytes))
    else:
        print("报告已写入：%s" % out_json)
        print("可读版：%s" % out_md)
        print("tracked=%d untracked=%d total=%d keep=%d dangling=%d orphan=%d" % (
            len(tracked), len(untracked), len(all_files), len(keep), len(dangling), len(orphan)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
