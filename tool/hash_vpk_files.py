# -*- coding: utf-8 -*-
"""用 srctools 直接读取 VPK 内 BSP 并比对哈希。"""
import hashlib
import sys
from srctools.filesys import get_filesystem

vpk = sys.argv[1]
fs = get_filesystem(vpk)
for path in sys.argv[2:]:
    with fs[path].open_bin() as f:
        data = f.read()
    print(path, len(data), hashlib.sha1(data).hexdigest().upper())
