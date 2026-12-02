import struct,glob,os
for p in glob.glob(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\models\props_foliage\wheat*.mdl"):
    d=open(p,'rb').read()
    hull=struct.unpack_from('<6f',d,112)
    print(os.path.basename(p), "hull", [round(x,1) for x in hull])
