import struct, numpy as np
p=r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\models\props_foliage\wheatfield01.vtf"
d=open(p,'rb').read(); off=struct.unpack_from('<I',d,12)[0]
w=h=1024
for i in range(5):
    sz=w*h*4
    a=np.frombuffer(d,dtype=np.uint8,count=sz,offset=off).reshape(h,w,4)
    print(i,w,h,'rgb',a[:,:,:3].mean(axis=(0,1)).round(1),'alpha',round(float(a[:,:,3].mean()),1),'black%',round(float(((a[:,:,:3].max(axis=2)<20).mean())*100),1))
    off+=sz; w//=2; h//=2
