# -*- coding: utf-8 -*-
# 对比地铁 c1/c2/c3 与农场 wheat 在 farz+1000 前后的 PVS 体积和可见簇比例
import os, json
import srctools.bsp as B

root = r"C:\Users\<user>\Documents\agent-workspace\default-workspace"
probe = os.path.join(root, "maps", "campaign", "_farz1000_metro_wheat_probe")
names = ["metro_c1", "metro_c2", "metro_c3", "wheat_c1"]
rows = []

for name in names:
    for label, path in [
        ("old", os.path.join(root, "maps", "campaign", name + ".bsp")),
        ("new", os.path.join(probe, name + ".bsp")),
    ]:
        b = B.BSP(path)
        pvs_len = len(b.lumps[B.BSP_LUMPS.VISIBILITY].data)
        vis = b.visibility
        pv = vis.potentially_visible if vis else []
        n = len(pv)
        if n == 0:
            rows.append(dict(name=name, ver=label, clusters=0, avg_visible=0, avg_ratio=0, pvs_len=pvs_len, bsp_size=os.path.getsize(path)))
            continue
        bits = []
        for arr in pv:
            x = int.from_bytes(arr, "little")
            if n % 8:
                x &= (1 << n) - 1
            bits.append(x.bit_count())
        rows.append(dict(
            name=name,
            ver=label,
            clusters=n,
            avg_visible=sum(bits) / n,
            avg_ratio=sum(bits) / n / n,
            pvs_len=pvs_len,
            bsp_size=os.path.getsize(path),
        ))

out = os.path.join(root, "reports", "farz1000_metro_wheat_compare_20261122.json")
with open(out, "w", encoding="utf-8") as f:
    json.dump(rows, f, ensure_ascii=False, indent=2)

print("WROTE", out)
for r in rows:
    print(f"{r['name']:10s} {r['ver']:3s} clusters={r['clusters']:5d} avg_visible={r['avg_visible']:7.1f} ratio={r['avg_ratio']*100:5.1f}% pvs={r['pvs_len']:,} B bsp={r['bsp_size']:,} B")
