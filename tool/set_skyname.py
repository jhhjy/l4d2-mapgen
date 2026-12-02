# -*- coding: utf-8 -*-
"""只改 BSP/VMF 的 worldspawn skyname，不重编地图。

天空是运行期资源，改 worldspawn 的 skyname 不会影响几何、lightmap、
cubemap 和 nav，适合给黑天空的图补一层云层/地平线。

用法：
  python set_skyname.py <bsp 或 vmf> <skyname>
"""
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

from srctools.bsp import BSP


def backup(path: Path) -> Path:
    """先备份原文件，避免天空试验污染正式图。"""
    bak = path.with_suffix(path.suffix + ".bak-sky-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
    shutil.copy2(path, bak)
    return bak


def set_bsp(path: Path, skyname: str) -> int:
    bsp = BSP(path)
    old = bsp.ents.spawn["skyname"]
    if old == skyname:
        print(f"SKIP {path.name}: already {skyname}")
        return 0
    bsp.ents.spawn["skyname"] = skyname
    bak = backup(path)
    bsp.save(path)
    print(f"OK {path.name}: {old} -> {skyname} ({path.stat().st_size} bytes, backup {bak.name})")
    return 0


def set_vmf(path: Path, skyname: str) -> int:
    # VMF 只替换 worldspawn 里的第一处 skyname，保留其余手工排版。
    text = path.read_text(encoding="utf-8", errors="ignore")
    pattern = re.compile(r'"skyname"\s+"[^"]*"')
    hits = pattern.findall(text)
    if len(hits) != 1:
        print(f"FAIL {path.name}: expected 1 skyname, found {len(hits)}")
        return 2
    old = hits[0].split('"')[3]
    if old == skyname:
        print(f"SKIP {path.name}: already {skyname}")
        return 0
    new_text = pattern.sub(f'"skyname" "{skyname}"', text, count=1)
    bak = backup(path)
    path.write_text(new_text, encoding="utf-8")
    print(f"OK {path.name}: {old} -> {skyname} ({path.stat().st_size} bytes, backup {bak.name})")
    return 0


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: set_skyname.py <bsp 或 vmf> <skyname>")
        return 1
    path = Path(sys.argv[1])
    skyname = sys.argv[2]
    if path.suffix.lower() == ".bsp":
        return set_bsp(path, skyname)
    if path.suffix.lower() == ".vmf":
        return set_vmf(path, skyname)
    print(f"FAIL {path.name}: only .bsp or .vmf")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
