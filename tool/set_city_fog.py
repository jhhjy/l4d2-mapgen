# -*- coding: utf-8 -*-
"""统一城市图的 env_fog_controller 参数（BSP 与 VMF 双侧）。

用途：
  城市三图已经有 env_fog_controller，只是原参数偏远、雾几乎不出现。
  本工具只改已有实体的键值，不新增实体、不重编 BSP；改前自动备份。

用法：
  python set_city_fog.py
  python set_city_fog.py --root "C:\\...\\maps\\campaign" --names skyscraper_c1 skyscraper_c2 skyscraper_c3
  python set_city_fog.py --dry-run

默认值：
  fogstart=600, fogend=4800, fogmaxdensity=0.9,
  fogcolor=fogcolor2="135 120 110"
"""
from __future__ import annotations

import argparse
import re
import shutil
from datetime import datetime
from pathlib import Path

from srctools.bsp import BSP


def backup(path: Path, tag: str) -> Path:
    """在改文件前生成带时间戳的备份，避免覆盖原文件。"""
    bak = path.with_suffix(path.suffix + f".bak-{tag}-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
    shutil.copy2(path, bak)
    return bak


def patch_bsp(path: Path, values: dict[str, str], dry_run: bool) -> int:
    """改 BSP entity lump 里已有的 env_fog_controller，返回命中实体数。"""
    bsp = BSP(path)
    changed = 0
    for ent in bsp.ents.entities:
        if ent["classname"] != "env_fog_controller":
            continue
        for key, val in values.items():
            ent[key] = val
        changed += 1

    if changed == 0:
        print(f"SKIP {path.name}: 没有 env_fog_controller")
        return 0
    if dry_run:
        print(f"DRY  {path.name}: 将改 {changed} 个雾控制器")
        return changed

    bak = backup(path, "fogpass")
    bsp.save(path)
    print(f"OK   {path.name}: {changed} 个雾控制器，备份 {bak.name}")
    return changed


def patch_vmf(path: Path, values: dict[str, str], dry_run: bool) -> int:
    """改 VMF 文本里已有的雾键值；只替换这些键，不重排整个 VMF。"""
    text = path.read_text(encoding="utf-8", errors="ignore")
    hits = 0
    new_text = text
    for key, val in values.items():
        # 匹配 "fogstart" "500" 这类键值对，保留原有缩进和引号风格
        pattern = re.compile(r'("' + re.escape(key) + r'"\s+")[^"]*(")')
        new_text, n = pattern.subn(lambda m: m.group(1) + val + m.group(2), new_text)
        hits = max(hits, n)

    if hits == 0:
        print(f"SKIP {path.name}: 没有匹配的雾键")
        return 0
    if dry_run:
        print(f"DRY  {path.name}: 将改 {hits} 组雾键")
        return hits

    bak = backup(path, "fogpass")
    path.write_text(new_text, encoding="utf-8")
    print(f"OK   {path.name}: 雾键已更新，备份 {bak.name}")
    return hits


def main() -> int:
    parser = argparse.ArgumentParser(description="统一城市图 env_fog_controller")
    parser.add_argument(
        "--root",
        default=r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign",
        help="地图目录",
    )
    parser.add_argument(
        "--names",
        nargs="+",
        default=["skyscraper_c1", "skyscraper_c2", "skyscraper_c3"],
        help="地图基名，不带扩展名",
    )
    parser.add_argument("--fogstart", default="600")
    parser.add_argument("--fogend", default="4800")
    parser.add_argument("--fogmaxdensity", default="0.9")
    parser.add_argument("--fogcolor", default="135 120 110")
    parser.add_argument("--dry-run", action="store_true", help="只打印，不写文件")
    args = parser.parse_args()

    values = {
        "fogstart": args.fogstart,
        "fogend": args.fogend,
        "fogmaxdensity": args.fogmaxdensity,
        "fogcolor": args.fogcolor,
        "fogcolor2": args.fogcolor,
    }

    root = Path(args.root)
    total = 0
    for name in args.names:
        bsp_path = root / f"{name}.bsp"
        vmf_path = root / f"{name}.vmf"
        if bsp_path.exists():
            total += patch_bsp(bsp_path, values, args.dry_run)
        else:
            print(f"SKIP {bsp_path}: 文件不存在")
        if vmf_path.exists():
            total += patch_vmf(vmf_path, values, args.dry_run)
        else:
            print(f"SKIP {vmf_path}: 文件不存在")

    print(f"DONE: {total} 处更新" + ("（dry-run）" if args.dry_run else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
