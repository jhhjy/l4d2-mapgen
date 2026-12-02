# -*- coding: utf-8 -*-
"""R240：只把 wheat_c2 的天气脚本引用从共享 r88_weather 换成专用长雨脚本。"""
from __future__ import annotations

import hashlib
from pathlib import Path

VMF = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\wheat_c2.vmf")
OLD = b'"vscripts" "r88_weather"'
NEW = b'"vscripts" "r88_weather_wheat_c2"'


def main() -> None:
    """只替换一次，避免误改其他 logic_script 或实体。"""
    data = VMF.read_bytes()
    count = data.count(OLD)
    if count != 1:
        raise SystemExit(f"预期 1 处 r88_weather，实际 {count} 处")
    data = data.replace(OLD, NEW, 1)
    VMF.write_bytes(data)
    print("bytes", len(data), "sha", hashlib.sha256(data).hexdigest().upper())
    print("new_refs", data.count(NEW), "old_refs", data.count(OLD))


if __name__ == "__main__":
    main()
