from srctools import vpk
p=r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk"
v=vpk.VPK(p)
for fi in v:
    n=str(getattr(fi,'path',getattr(fi,'name',fi))).lower()
    if n.endswith('.vmt') and ('water' in n or 'ocean' in n):
        print(n)
