import struct, hashlib, pathlib
orig=pathlib.Path('maps/campaign/island_c1.bsp').read_bytes(); new=pathlib.Path('maps/_quality_probe_island_c1_20261124/island_c1.bsp').read_bytes()
L=lambda d:[struct.unpack_from('<iii4s',d,12+i*16) for i in range(64)]
a=L(orig); b=L(new)
for i in [0,4,8,15,24,42,53,54]:
 print(i, a[i][1], '->', b[i][1])
print('size',len(orig),'->',len(new))
for i in [0,4,24]:
 ha=hashlib.sha1(orig[a[i][0]:a[i][0]+a[i][1]]).hexdigest(); hb=hashlib.sha1(new[b[i][0]:b[i][0]+b[i][1]]).hexdigest()
 print('lump',i,'same',ha==hb)
print('HDR worldlights', b[54][1], 'HDR light', b[53][1])
