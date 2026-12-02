import numpy as np, struct
from PIL import Image
p=r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\models\props_foliage\wheatfield01.vtf"
d=open(p,'rb').read()
hdr=struct.unpack_from('<I',d,12)[0]
w,h=struct.unpack_from('<HH',d,16)
print('hdr',hdr,'w/h',w,h,'len',len(d))
arr=np.frombuffer(d,dtype=np.uint8,count=w*h*4,offset=hdr).reshape(h,w,4)
Image.fromarray(arr,'RGBA').save(r"reports\walk_run\wheat_raw.png")
print(arr[100,100])
