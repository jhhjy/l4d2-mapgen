import struct
p=r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\models\props_foliage\wheatfield01.vtf"
d=open(p,'rb').read(120)
for off in range(0,100,2):
    print(off, d[off:off+2].hex(), struct.unpack_from('<H',d,off)[0])
print('u32')
for off in range(0,100,4):
    print(off, d[off:off+4].hex(), struct.unpack_from('<I',d,off)[0])
