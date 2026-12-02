from PIL import Image
from pathlib import Path
im=Image.open("references/bili/deep_frames/MAIN_26p6min.jpg").convert("RGB")
pts={"sky":(400,80),"far_field":(220,230),"mid_straw":(200,280),"foreground":(120,360),"dark_roof":(600,200)}
for k,(x,y) in pts.items():
 print(k, im.getpixel((x,y)))
# average regions
for k,box in {"field":(120,200,350,340),"sky":(250,20,500,100),"fore":(20,300,250,430)}.items():
 crop=im.crop(box); px=list(crop.getdata()); avg=tuple(round(sum(p[i] for p in px)/len(px)) for i in range(3)); print(k,avg)
