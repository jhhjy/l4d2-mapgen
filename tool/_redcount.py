from PIL import Image

for n in ('red_y000', 'red_y030', 'red_y060', 'red_y090'):
    im = Image.open(rf'reports\probe_red\{n}.png').convert('RGB')
    c = sum(1 for r, g, b in im.getdata() if r > 180 and g < 60 and b < 60)
    print(n, c)
