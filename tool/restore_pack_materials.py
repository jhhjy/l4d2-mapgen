# 从旧 VPK 恢复材质到打包 staging。
# 这次重打只替换了 maps/，把旧包里的雨幕和麦田地面材质弄丢了，导致实拍出现紫色缺失贴图。
from pathlib import Path
import srctools.vpk as vpk

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
JOBS = [
    ("maps/r80_final_packs_before/maze_campaign.vpk", "maps/_pack_maze_campaign"),
    ("maps/r80_final_packs_before/wheat_campaign.vpk", "maps/_pack_wheat_campaign"),
]

for old_rel, stage_rel in JOBS:
    old = ROOT / old_rel
    stage = ROOT / stage_rel
    v = vpk.VPK(old)
    count = 0
    for f in v:
        if not f.filename.startswith("materials/"):
            continue
        dest = stage / f.filename
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(f.read())
        count += 1
    print(f"{stage_rel}: restored {count} materials")
