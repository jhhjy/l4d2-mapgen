import struct, pathlib, hashlib
for p in [r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\elevator_test4.nav", r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\elevator_test4.nav"]:
    b=pathlib.Path(p).read_bytes()
    print(p, len(b), hashlib.sha256(b).hexdigest().upper())
    for off in (0,4,8,12,16,20,24,28):
        print(off, struct.unpack_from('<I',b,off)[0])
    print('magic', b[:4], 'version', struct.unpack_from('<I',b,4)[0], 'sub', struct.unpack_from('<I',b,8)[0], 'bsp', struct.unpack_from('<I',b,12)[0], 'areas', struct.unpack_from('<I',b,16)[0])
