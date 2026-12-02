from srctools import vpk
p=r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk"
v=vpk.VPK(p)
for name in [r"materials/stone/stone_floor_05.vmt", r"materials/nature/blendrockcavewall.vmt"]:
    try:
        f=v[name]
        data=f.read()
        print("====", name, len(data))
        print(data.decode("utf-8", "replace")[:1200])
    except Exception as e:
        print("ERR", name, e)
