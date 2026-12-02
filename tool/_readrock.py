from srctools import vpk
p=r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk"
v=vpk.VPK(p)
for name in [r"materials/nature/rockwater.vmt",r"materials/nature/cavewallsa.vmt",r"materials/nature/ground_grass02.vmt"]:
    try:
        print("====",name); print(v[name].read().decode("utf-8","replace")[:400])
    except Exception as e: print("ERR",name,e)
