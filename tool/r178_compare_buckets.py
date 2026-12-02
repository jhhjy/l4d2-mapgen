# R178：对比候选桶模型包围盒与资产完整性
import struct
import srctools

VPK_PATH = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk"
vpk = srctools.VPK(VPK_PATH)
for model in (
    "models/props_urban/plastic_bucket001.mdl",
    "models/props_interiors/bucket_tools02.mdl",
    "models/props_junk/metalbucket02a.mdl",
):
    data = vpk[model].read()
    hmin = struct.unpack_from("<3f", data, 104)
    hmax = struct.unpack_from("<3f", data, 116)
    stem = model[:-4]
    assets = [stem + ext for ext in (".vvd", ".dx90.vtx", ".phy")]
    print(model, "bbox_z", round(hmin[2], 2), round(hmax[2], 2),
          [vpk[a].size if a in vpk else "缺失" for a in assets])
