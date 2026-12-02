import srctools.vtf as vtf
from PIL import Image
p = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\coord2map\facade_tile.vtf"
f = vtf.VTF()
with open(p,'rb') as fh: f.read(fh)
print(f.width, f.height, f.format)
img = f.get_image()  # PIL image
img.save(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\walk_run\_tex_facade_tile.png")
print(img.size)
