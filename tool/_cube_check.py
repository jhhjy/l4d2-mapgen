import struct,pathlib,hashlib
p=pathlib.Path('maps/_quality_probe_skyscraper_c1_20261124/quality_c1_cube_probe.bsp')
d=p.read_bytes(); L=[struct.unpack_from('<iii4s',d,12+i*16) for i in range(64)]
print('size',len(d))
for i in [0,4,8,24,42,53,54]: print(i,L[i][1])
print('cube samples',L[42][1]//48 if L[42][1] else 0)
