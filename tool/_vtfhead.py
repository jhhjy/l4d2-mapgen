import struct
for p in [r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\models\props_foliage\wheatfield01.vtf.bak-wheat-test", r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\models\props_foliage\wheatfield01.vtf", r"tool\generated\materials\coord2map\ocean_surface.vtf"]:
    d=open(p,'rb').read()
    print(p.split("\\")[-1], len(d), 'ver',struct.unpack_from('<II',d,4),'hdr',struct.unpack_from('<I',d,12)[0],'w/h',struct.unpack_from('<HH',d,16),'flags',hex(struct.unpack_from('<I',d,20)[0]),'frames',struct.unpack_from('<H',d,24)[0],'fmt',struct.unpack_from('<I',d,52)[0])
