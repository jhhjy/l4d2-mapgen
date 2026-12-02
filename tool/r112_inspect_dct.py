# -*- coding: utf-8 -*-
"""R112：列出指定 BSP PAKFILE 内 .dct 的大小与哈希。"""
from __future__ import annotations

import hashlib
import io
import sys
import zipfile
from pathlib import Path

from srctools.bsp import BSP, BSP_LUMPS


def main() -> int:
    for p in sys.argv[1:]:
        path = Path(p)
        bsp = BSP(str(path))
        pak = bytes(bsp.lumps[BSP_LUMPS.PAKFILE].data)
        with zipfile.ZipFile(io.BytesIO(pak)) as z:
            print("BSP", path, path.stat().st_size)
            for name in z.namelist():
                if name.lower().endswith(".dct"):
                    data = z.read(name)
                    print(" ", name, len(data), hashlib.sha256(data).hexdigest().upper())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
