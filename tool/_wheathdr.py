import struct
p=r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\models\props_foliage\wheatfield01.vtf"
d=open(p,'rb').read(200)
print(len(open(p,'rb').read()), d[:4], struct.unpack_from('<II',d,4), struct.unpack_from('<HH',d,12), struct.unpack_from('<HHHH',d,16))
print(d[:80])
