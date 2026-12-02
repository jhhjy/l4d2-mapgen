"""把参考地图 VPK 里的 BSP/NAV/任务文本抽出来，只用于分析关卡结构。"""
from pathlib import Path
import srctools.vpk

JOBS = [
    (r"C:\Users\<user>\Downloads\map_refs\poolcore\【Map】池核 Poolcore Part 1.vpk",
     r"C:\Users\<user>\Downloads\map_refs\poolcore"),
    (r"C:\Users\<user>\Downloads\map_refs\poolcore\【Map】池核 Poolcore Part 2.vpk",
     r"C:\Users\<user>\Downloads\map_refs\poolcore"),
    (r"C:\Users\<user>\Downloads\map_refs\minimalist\map极简主义.vpk",
     r"C:\Users\<user>\Downloads\map_refs\minimalist"),
]

for vpk_path, out_root in JOBS:
    vpk = srctools.vpk.VPK(vpk_path)
    for item in vpk:
        name = item.name
        if not (name.endswith((".bsp", ".nav", ".vmx", ".txt")) or "mission" in name.lower()):
            continue
        if name.startswith("materials/") or name.startswith("models/"):
            continue
        target = Path(out_root) / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(item.read())
        print(target, target.stat().st_size)
