# -*- coding: utf-8 -*-
# =============================================================================
# tool/r603_metro_overview.py —— R603-Q4-M31 metro overview 平面图生成器
# 读取 coord2map 生成的 metro_cX.json 中 overview 段（4 站厅矩形 / route 折线 / 2 竖井 / 枢纽标注），
# 输出标准化 overview JSON 与 PNG 平面图；只读、不修改地图。
# 用法：
#   python tool/r603_metro_overview.py --gen gen/metro_c1.json --out-png ...png --out-json ...json
# =============================================================================
import argparse, json, os, math

def load_json(p):
    return json.load(open(p, encoding='utf-8-sig'))

def get_font(size):
    for fp in (r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf", r"C:\Windows\Fonts\simsun.ttc"):
        if os.path.exists(fp):
            try:
                from PIL import ImageFont
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    from PIL import ImageFont
    return ImageFont.load_default()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--gen', required=True)
    ap.add_argument('--out-png', required=True)
    ap.add_argument('--out-json', required=True)
    ap.add_argument('--map', default='')
    a = ap.parse_args()
    d = load_json(a.gen)
    ov = d.get('overview') or {}
    # 兼容旧 gen json：缺少 overview 时由 route + scale 推导一个最小概况
    route = ov.get('route') or d.get('route') or []
    scale = float(ov.get('stationScale') or 1.0)
    if not ov:
        ov = {'kind': 'metro', 'variant': 0, 'theme': None, 'stationScale': scale,
              'hubs': [], 'shafts': [], 'route': route, 'hubIdx': 2, 'hub': {}}
    bounds = d.get('bounds') or {'x0': -5200, 'y0': -5200, 'x1': 5200, 'y1': 5200}
    W = 1200
    pad = 70
    bw = max(1e-6, bounds['x1'] - bounds['x0'])
    bh = max(1e-6, bounds['y1'] - bounds['y0'])
    sc = min((W - 2 * pad) / bw, (W - 2 * pad) / bh)
    def px(x, y):
        # 地图 +Y 向上，绘图 y 向下：翻转 y 轴
        return (pad + (x - bounds['x0']) * sc, W - pad - (y - bounds['y0']) * sc)
    from PIL import Image, ImageDraw
    img = Image.new('RGB', (W, W), (18, 22, 30))
    dr = ImageDraw.Draw(img)
    f_title = get_font(24)
    f_mid = get_font(17)
    f_small = get_font(13)
    # 外框 / 网格
    dr.rectangle([pad, pad, W - pad, W - pad], outline=(70, 80, 100), width=2)
    # 站厅矩形（4 个）
    halls = ov.get('hubs') or []
    hall_cols = [(60, 110, 180), (60, 110, 180), (200, 150, 50), (60, 110, 180)]
    for i, r in enumerate(halls):
        x0, y0, x1, y1 = r
        p0 = px(x0, y1); p1 = px(x1, y0)
        col = hall_cols[min(i, len(hall_cols) - 1)]
        dr.rectangle([p0[0], p0[1], p1[0], p1[1]], fill=col, outline=(235, 240, 250), width=3)
        tag = 'HUB 3F' if i == ov.get('hubIdx', 2) else f'H{i + 1}'
        dr.text((p0[0] + 8, p0[1] + 6), tag, fill=(255, 255, 255), font=f_mid)
        dr.text((p0[0] + 8, p0[1] + 28), f"{int((x1 - x0) / 39.37)}m x {int((y1 - y0) / 39.37)}m", fill=(230, 236, 245), font=f_small)
    # 隧道折线（每段 L 形：水平后垂直，与生成器走向一致）
    prev = None
    for i, pt in enumerate(route):
        if prev is not None:
            mid = (pt[0], prev[1])
            dr.line([px(prev[0], prev[1]), px(mid[0], mid[1])], fill=(90, 220, 235), width=7)
            dr.line([px(mid[0], mid[1]), px(pt[0], pt[1])], fill=(90, 220, 235), width=7)
        prev = pt
    # 地面上行竖井（2 个）
    shafts = ov.get('shafts') or []
    for i, s in enumerate(shafts):
        sx, sy = s[0], s[1]
        p = px(sx, sy)
        rr = 16
        dr.ellipse([p[0] - rr, p[1] - rr, p[0] + rr, p[1] + rr], fill=(235, 90, 80), outline=(255, 255, 255), width=2)
        dr.text((p[0] + 18, p[1] - 18), f'Shaft {i + 1}', fill=(255, 190, 180), font=f_small)
    # 枢纽内部标注（B3 楼梯/电梯/废车厢、B2 洞口、B1 侧巷/闸机），按 route[hubIdx] 与站体倍率定位
    hub = ov.get('hub') or {}
    hx0 = hy0 = 0.0
    if len(route) > int(ov.get('hubIdx', 2)):
        hx0, hy0 = route[int(ov.get('hubIdx', 2))][0], route[int(ov.get('hubIdx', 2))][1]
    S = scale
    def dot(x, y, col, label, dx=8, dy=-8):
        p = px(x, y)
        dr.ellipse([p[0] - 6, p[1] - 6, p[0] + 6, p[1] + 6], fill=col, outline=(255, 255, 255))
        dr.text((p[0] + dx, p[1] + dy), label, fill=col, font=f_small)
    if hub:
        dot(hx0 + 170 * S, hy0 + 250 * S, (255, 205, 70), 'Stair EN (B3-B2-B1)')
        dot(hx0 - 506 * S, hy0 - 250 * S, (255, 205, 70), 'Stair WS (B3-B2-B1)', -150)
        dot(hx0 + 640 * S, hy0 - 340 * S, (120, 240, 150), 'Elevator 3 stops')
        dot(hx0 - 450 * S, hy0 + 280 * S, (255, 130, 130), 'Wreck car', -90)
        dot(hx0 + 215 * S, hy0 - 480 * S, (170, 170, 255), 'B1 alley/gates', -120, 10)
        if hub.get('atrium'):
            dx0, dy0, dx1, dy1 = hx0 - 260 * S, hy0 - 120 * S, hx0 + 420 * S, hy0 + 128 * S
            p0 = px(dx0, dy1); p1 = px(dx1, dy0)
            dr.rectangle([p0[0], p0[1], p1[0], p1[1]], outline=(255, 180, 80), width=2)
            dr.text((p0[0] + 4, p0[1] + 4), 'Atrium void (B2)', fill=(255, 200, 120), font=f_small)
    # 图例与标题
    theme = ov.get('theme') or '-'
    title = f"METRO OVERVIEW  {a.map or d.get('name', '')}  variant={ov.get('variant', 0)}  theme={theme}  scale={scale:.2f}"
    dr.text((pad, 18), title, fill=(240, 246, 255), font=f_title)
    legend = [((60, 110, 180), 'Station hall (single level)'), ((200, 150, 50), 'Hub station (B1/B2/B3)'),
              ((90, 220, 235), 'L-shaped tunnel route'), ((235, 90, 80), 'Ground shaft'),
              ((255, 205, 70), 'Switchback stairs'), ((120, 240, 150), 'Elevator'), ((255, 130, 130), 'Wreck car')]
    for i, (col, txt) in enumerate(legend):
        yy = W - pad + 12 + i * 0  # 图例放左下角内部，避免超出画布
    ly = pad + 10
    lx = W - pad - 260
    for col, txt in legend:
        dr.rectangle([lx, ly, lx + 16, ly + 12], fill=col, outline=(230, 230, 230))
        dr.text((lx + 24, ly - 2), txt, fill=(225, 232, 245), font=f_small)
        ly += 20
    os.makedirs(os.path.dirname(os.path.abspath(a.out_png)), exist_ok=True)
    img.save(a.out_png)
    out = {'map': a.map or d.get('name', ''), 'kind': 'metro_overview', 'halls': len(halls), 'shafts': len(shafts),
           'route_points': len(route), 'variant': ov.get('variant', 0), 'theme': ov.get('theme'),
           'stationScale': scale, 'hub': hub, 'overview': ov}
    os.makedirs(os.path.dirname(os.path.abspath(a.out_json)), exist_ok=True)
    json.dump(out, open(a.out_json, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('overview', out['map'], 'halls=', len(halls), 'shafts=', len(shafts), 'route=', len(route), '->', a.out_png)

if __name__ == '__main__':
    main()