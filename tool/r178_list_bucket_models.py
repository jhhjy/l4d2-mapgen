# R178：列出 VPK 内桶/清洁类模型，挑选可见资产替换
from pathlib import Path
import srctools

VPK_PATH = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk"
vpk = srctools.VPK(VPK_PATH)
keys = ("bucket", "pail", "mop", "janitor", "clean")
for name in vpk.filenames():
    low = name.lower()
    if low.endswith(".mdl") and any(k in low for k in keys):
        print(name)
