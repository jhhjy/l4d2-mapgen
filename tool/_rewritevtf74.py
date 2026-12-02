from srctools import vtf
import os
v=vtf.VTF(1024,1024,version=(7,4))
f=v.get()
from PIL import Image
import numpy as np
im=Image.open(r"reports\walk_run\ocean_surface_preview.png").convert("RGBA")
f.copy_from(np.array(im).tobytes())
v.compute_mipmaps()
p=r"tool\generated\materials\coord2map\ocean_surface.vtf"
with open(p,'wb') as fh:
    v.save(fh, version=(7,4))
print(os.path.getsize(p))
