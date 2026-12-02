from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
W,H=640,360; pad=8; label=34; cols=4; rows=3
items=[
 ('skyscraper_c1','高楼c1 机场行李角','round38_c1_b.png'),
 ('skyscraper_c2','高楼c2 街边施工角','round38_c2_b.png'),
 ('skyscraper_c3','高楼c3 废弃店面角','round38_c3_b.png'),
 ('metro_c1','地铁c1 站台保洁角','round38_m1_b.png'),
 ('metro_c2','地铁c2 候车区报刊角','round38_m2two_a.png'),
 ('metro_c3','地铁c3 站台杂物角','round38_m3_a.png'),
 ('maze_alone','迷宫 后巷垃圾角','round38_maze_a.png'),
 ('island_c1','海岛c1 营地渔获角','round38_i1_a.png'),
 ('island_c2','海岛c2 营地渔获角','round38_i2_a.png'),
 ('island_c3','海岛c3 营地渔获角','round38_i3_a.png'),
 ('wheat_c1','农场c1 机具干草角','round38_wheat_a.png'),
]
font=ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc',22)
titlef=ImageFont.truetype(r'C:\Windows\Fonts\msyhbd.ttc',34)
canvas=Image.new('RGB',(cols*(W+pad)+pad, 70+rows*(H+label+pad)+pad),(22,24,28))
d=ImageDraw.Draw(canvas)
d.text((pad+4,18),'L4D2 第38轮 · 11图现实场景细节（61件）',font=titlef,fill=(240,240,240))
for i,(m,cn,fn) in enumerate(items):
    r,c=divmod(i,cols)
    x=pad+c*(W+pad); y=70+pad+r*(H+label+pad)
    im=Image.open(Path('reports/walk_run')/fn).convert('RGB').resize((W,H))
    canvas.paste(im,(x,y))
    d.text((x+6,y+H+4),f'{m}  {cn}',font=font,fill=(225,225,225))
canvas.save('reports/walk_run/round38_contact_sheet.png')
print(canvas.size)
