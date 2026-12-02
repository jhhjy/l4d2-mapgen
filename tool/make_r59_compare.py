# -*- coding: utf-8 -*-
from PIL import Image, ImageDraw, ImageFont

root = r'C:\Users\<user>\Documents\agent-workspace\default-workspace'
ref = Image.open(root + r'\references\bili\deep_frames\MAIN_26p6min.jpg').convert('RGB')
before = Image.open(root + r'\reports\walk_run\r58final2_c1_c_fieldW.png').convert('RGB')
after = Image.open(root + r'\reports\walk_run\r59test_c_nedge.png').convert('RGB')

W, H = 1920, 760
canvas = Image.new('RGB', (W, H), (18, 18, 18))
draw = ImageDraw.Draw(canvas)
font = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 30)
small = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 20)

panels = [
    (ref, '参考：死亡中心 28 年后 26.6min', '苍白枯草 / 白黄雾霾 / 混凝土碎块 / 死树'),
    (before, '第58轮 正式包', '金黄饱和 / 橙粉天空 / 地平线干净'),
    (after, '第59轮 测试图', '灰白天空 / 米黄雾 / 枯树与电线杆'),
]
for i, (im, title, sub) in enumerate(panels):
    x = 30 + i * 630
    draw.text((x, 12), title, font=font, fill=(240, 240, 240))
    draw.text((x, 50), sub, font=small, fill=(185, 185, 185))
    pic = im.resize((600, 338), Image.LANCZOS)
    canvas.paste(pic, (x, 86))
    draw.rectangle([x-2, 84, x+602, 426], outline=(75, 75, 75))

canvas.save(root + r'\reports\walk_run\r59_reference_compare.jpg', quality=91)
print('saved', canvas.size)
