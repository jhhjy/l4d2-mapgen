import struct, pathlib
maps=['skyscraper_c1','skyscraper_c2','skyscraper_c3','metro_c1','metro_c2','metro_c3','maze_alone','island_c1','island_c2','island_c3','wheat_c1']
names={0:'ENT',1:'PLANES',2:'TEX',3:'VERT',4:'VIS',5:'NODES',6:'TEXINFO',7:'FACES',8:'LIGHT',9:'CLIP',10:'LEAF',11:'MARKS',12:'EDGE',13:'SEDGE',14:'MODEL',15:'WL',16:'LEAFFACE',17:'LEAFBRUSH',18:'BRUSH',19:'BSIDE',20:'AREA',21:'APORT',22:'PORTAL',23:'CLUSTER',24:'PROP',25:'PROPHDR',26:'DISP',27:'MACRO',28:'TEXDATA?',29:'?',30:'?',31:'?',32:'?',33:'?',34:'?',35:'?',36:'?',37:'?',38:'?',39:'?',40:'?',41:'?',42:'?',43:'?',44:'?',45:'?',46:'?',47:'?',48:'?',49:'?',50:'?',51:'?',52:'?',53:'?',54:'?',55:'?',56:'?',57:'?',58:'?',59:'?',60:'?',61:'?',62:'?',63:'?'}
for m in maps:
 p=pathlib.Path('maps')/('maze_alone.bsp' if m=='maze_alone' else f'campaign/{m}.bsp')
 d=p.read_bytes(); L=[struct.unpack_from('<iii4s',d,12+i*16) for i in range(64)]
 print('\n',m,len(d))
 for i,(o,l,v,four) in enumerate(L):
  if i in (0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27) and l:
   print(f'  {i:2d} {names.get(i,"?"):8s} {l:9d}')
 for i in [8,15,53,54,55,56,57,58,59,60,61,62,63]:
  if L[i][1]: print(f'   ** {i} size={L[i][1]}')
