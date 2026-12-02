"""把 VMF 里的某个材质名批量替换成另一个，和 BSP 的 TEXDATA 替换保持同源。

第58轮：把麦田 `nature/ground_grass02` / `nature/grasswithered00` 换成
`wheat/ground_drygrass`。VMF 里的 displacement 材质也写在 brush side 上，
直接按精确字符串替换最稳，不会漏掉 func_detail / displacement 实体。
"""

from __future__ import annotations

import argparse
import shutil
from datetime import datetime
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("vmf")
    ap.add_argument("old")
    ap.add_argument("new")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    path = Path(args.vmf)
    text = path.read_text(encoding="utf-8")
    old_field = f'"material" "{args.old}"'
    new_field = f'"material" "{args.new}"'
    count = text.lower().count(old_field.lower())
    print(f"{path.name}: {args.old} -> {args.new}, hits={count}")
    if args.dry_run or not count:
        return 0

    bak = path.with_suffix(path.suffix + ".bak-r58-ground-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
    shutil.copy2(path, bak)
    text = text.replace(old_field, new_field)
    path.write_text(text, encoding="utf-8")
    print("backup:", bak.name, "written:", path, path.stat().st_size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
