from srctools import vtf
import os
v=vtf.VTF(4,4)
f=v.get()
f.copy_from(bytes([255,0,0,255]*16))
v.compute_mipmaps()
p=r"tool\generated\materials\coord2map\_test.vtf"
os.makedirs(os.path.dirname(p),exist_ok=True)
with open(p,'wb') as fh:
    v.save(fh)
print(os.path.getsize(p))
