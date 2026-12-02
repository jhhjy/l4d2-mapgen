from srctools.vmf import VMF

v = VMF.parse('maps/maze_ascent.vmf')
for br in v.brushes:
    verts = [p for s in br.sides for p in s.planes]
    xs = [p.x for p in verts]
    ys = [p.y for p in verts]
    zs = [p.z for p in verts]
    lo = (min(xs), min(ys), min(zs))
    hi = (max(xs), max(ys), max(zs))
    if 4000 < lo[0] < 4600 and 600 < lo[1] < 1700 and abs(hi[2] - 300) < 5:
        print('brush', lo, hi)
        for i, s in enumerate(br.sides):
            print(' ', i, s.mat, s.normal)
