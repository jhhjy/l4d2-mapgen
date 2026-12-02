import struct
for p in [r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\models\props_foliage\wheatfield01.vtf", r"tool\generated\materials\models\props_foliage\wheatfield01.vtf"]:
    d=open(p,'rb').read()
    print(p, len(d), d[:4], struct.unpack_from('<II',d,4), 'hdr',struct.unpack_from('<I',d,12)[0],'w/h',struct.unpack_from('<HH',d,16))
