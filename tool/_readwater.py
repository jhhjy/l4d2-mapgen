from srctools import vpk
p=r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk"
v=vpk.VPK(p)
for name in [r"materials/dev/dev_water2.vmt",r"materials/dev/dev_water3.vmt",r"materials/liquids/water_c5m5_flow.vmt",r"materials/liquids/water_c2m1.vmt",r"materials/dev/ocean.vmt",r"materials/liquids/urbanwater_river.vmt"]:
    try:
        data=v[name].read().decode("utf-8","replace")
        print("====",name); print(data[:800])
    except Exception as e: print("ERR",name,e)
