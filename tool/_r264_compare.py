# -*- coding: utf-8 -*-
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
root=Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports")
before=Image.open(root/"r264_skyscraper_c2_door_before.png").convert("RGB").resize((640,360))
after=Image.open(root/"r264_skyscraper_c2_door_visual.png").convert("RGB").resize((640,360))
canvas=Image.new("RGB",(1280,400),(24,24,24))
canvas.paste(before,(0,40)); canvas.paste(after,(640,40))
d=ImageDraw.Draw(canvas)
font=ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc",24)
d.text((10,6),"R260 同机位（改前）",font=font,fill=(230,230,230))
d.text((650,6),"R264 补光后",font=font,fill=(230,230,230))
canvas.save(root/"r264_door_compare.png")
print(root/"r264_door_compare.png", (root/"r264_door_compare.png").stat().st_size)
