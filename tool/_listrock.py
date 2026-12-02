from srctools import vpk
p=r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk"
v=vpk.VPK(p)
names=[]
for fi in v:
    n=str(getattr(fi,'path',getattr(fi,'name',fi)))
    low=n.lower()
    if low.endswith('.vmt') and ('rock' in low or 'stone_' in low or 'cliff' in low):
        names.append(n)
print(len(names))
for n in sorted(names)[:100]: print(n)
