# -*- coding: utf-8 -*-
"""把 BSP ENT 里的 og_weed_* 实体回写到 VMF 源文件，避免重新 vbsp 后草全部丢失。

用法：
    python tool/sync_overgrowth_to_vmf.py
    python tool/sync_overgrowth_to_vmf.py --map skyscraper_c1

特性：
- 先删除 VMF 里旧的 og_weed_* 实体块，再追加当前 BSP 里的草实体，重复运行不会叠加两份；
- 每张图先备份为 *.vmf.bak-overgrowth-<时间>；
- 写完后用 srctools.vmf 解析一遍，实体数量与 BSP 对不上就报错。
"""
from __future__ import annotations

import argparse
import re
import shutil
import struct
from datetime import datetime
from pathlib import Path

from srctools.vmf import VMF

ROOT = Path(__file__).resolve().parent.parent
CAMPAIGN = ROOT / "maps" / "campaign"
MAPS = [
    "skyscraper_c1", "skyscraper_c2", "skyscraper_c3",
    "metro_c1", "metro_c2", "metro_c3",
    "island_c1", "island_c2", "island_c3",
    "maze_alone", "maze_c2", "maze_c3",
    "wheat_c1", "wheat_c2", "wheat_c3",
]


def bsp_path(name: str) -> Path:
    p = CAMPAIGN / f"{name}.bsp"
    if not p.exists():
        p = ROOT / "maps" / f"{name}.bsp"
    return p


def vmf_path(name: str) -> Path:
    p = CAMPAIGN / f"{name}.vmf"
    if not p.exists():
        p = ROOT / "maps" / f"{name}.vmf"
    return p


def bsp_weed_blocks(path: Path) -> list[str]:
    """从 BSP ENT lump 中取出所有 og_weed_* 实体块（不含 entity 关键字）。"""
    raw = path.read_bytes()
    off, length, version, fourcc = struct.unpack_from("<iiii", raw, 12)
    text = raw[off:off + length].decode("utf-8", "ignore").rstrip("\x00")
    blocks = []
    depth = 0
    start = None
    for i, ch in enumerate(text):
        if ch == "{":
            depth += 1
            if depth == 1:
                start = i
        elif ch == "}":
            depth -= 1
            if depth == 0 and start is not None:
                block = text[start:i + 1]
                if '"targetname" "og_weed_' in block:
                    blocks.append(block)
                start = None
    return blocks


def strip_vmf_weeds(text: str) -> str:
    """删除 VMF 里所有 targetname 为 og_weed_* 的顶层 entity 块。

    VMF 的 entity 块里带嵌套的 editor { ... }，旧版用 [^{}] 正则只能删到
    editor 前半个花括号，会留下半截残块并把后面的草块叠成双份。这里改成
    按花括号配对切完整块，再按 targetname 判断删留。
    """
    out: list[str] = []
    pos = 0
    pat = re.compile(r"(?m)^entity\s*\{")
    while True:
        m = pat.search(text, pos)
        if not m:
            out.append(text[pos:])
            break
        start = m.start()
        brace = text.find("{", m.start())
        depth = 0
        i = brace
        while i < len(text):
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
                if depth == 0:
                    i += 1
                    break
            i += 1
        end = i
        block = text[start:end]
        if '"targetname" "og_weed_' not in block:
            out.append(text[pos:end])
        pos = end
    return "".join(out)


def sync_one(name: str):
    vp = vmf_path(name)
    bp = bsp_path(name)
    if not vp.exists() or not bp.exists():
        print(f"{name}: SKIP missing {'VMF' if not vp.exists() else 'BSP'}")
        return None
    old = vp.read_text(encoding="utf-8", errors="ignore")
    blocks = bsp_weed_blocks(bp)
    new = strip_vmf_weeds(old).rstrip() + "\n\n"
    new += "\n\n".join("entity\n" + b for b in blocks) + "\n"
    bak = vp.with_suffix(".vmf.bak-overgrowth-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
    shutil.copy2(vp, bak)
    vp.write_text(new, encoding="utf-8")
    try:
        parsed = VMF.parse(str(vp))
        vmf_weeds = sum(1 for e in parsed.entities if e.get("targetname", "").startswith("og_weed_"))
    except Exception as e:
        # 迷宫 VMF 里原本有一条 srctools 不认识的 output:
        # "maze_exit_cmd,Command,changelevel maze_c2"（只有 3 段）。
        # 这不影响 Source 读取；这里退化为文本计数 + 花括号闭合检查。
        if '"targetname" "og_weed_' in str(e):
            raise
        vmf_weeds = len(re.findall(r'"targetname"\s+"og_weed_[^"]+"', new))
        if new.count("{") != new.count("}"):
            raise RuntimeError(f"{name}: VMF braces unbalanced")
        print(f"{name}: parser warning ({e}); text count used")
    if vmf_weeds != len(blocks):
        raise RuntimeError(f"{name}: VMF weeds {vmf_weeds} != BSP {len(blocks)}")
    print(f"{name}: BSP {len(blocks)} -> VMF {vmf_weeds}, {vp.stat().st_size} bytes, backup {bak.name}")
    return len(blocks)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--map", default="")
    args = ap.parse_args()
    targets = [args.map] if args.map else MAPS
    total = 0
    for name in targets:
        n = sync_one(name)
        if n:
            total += n
    print(f"TOTAL VMF weeds: {total}")


if __name__ == "__main__":
    main()
