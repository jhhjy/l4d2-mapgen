import os, json
import srctools.bsp as B

root = r"C:\Users\<user>\Documents\agent-workspace\default-workspace"
paths = {
 'skyscraper_c1': r"maps\campaign\skyscraper_c1.bsp",
 'skyscraper_c2': r"maps\campaign\skyscraper_c2.bsp",
 'skyscraper_c3': r"maps\campaign\skyscraper_c3.bsp",
 'metro_c1': r"maps\campaign\metro_c1.bsp",
 'metro_c2': r"maps\campaign\metro_c2.bsp",
 'metro_c3': r"maps\campaign\metro_c3.bsp",
 'maze_alone': r"maps\maze_alone.bsp",
 'island_c1': r"maps\campaign\island_c1.bsp",
 'island_c2': r"maps\campaign\island_c2.bsp",
 'island_c3': r"maps\campaign\island_c3.bsp",
 'wheat_c1': r"maps\campaign\wheat_c1.bsp",
}
rows=[]
for name, rel in paths.items():
    p=os.path.join(root, rel)
    b=B.BSP(p)
    pvs_len=len(b.lumps[B.BSP_LUMPS.VISIBILITY].data)
    vis=b.visibility
    pv=vis.potentially_visible if vis else []
    n=len(pv)
    if n==0:
        rows.append(dict(name=name,clusters=0,avg_visible=0,avg_ratio=0,min_ratio=0,max_ratio=0,pvs_len=pvs_len,bytes_per_cluster=0))
        continue
    bits=[]; ratios=[]
    for arr in pv:
        x=int.from_bytes(arr,'little')
        if n % 8:
            x &= (1 << n) - 1
        c=x.bit_count()
        bits.append(c); ratios.append(c/n)
    rows.append(dict(name=name,clusters=n,avg_visible=sum(bits)/n,avg_ratio=sum(ratios)/n,min_ratio=min(ratios),max_ratio=max(ratios),pvs_len=pvs_len,bytes_per_cluster=pvs_len/n))

out=os.path.join(root,'reports','pvs_visibility_stats_20261122.json')
with open(out,'w',encoding='utf-8') as f: json.dump(rows,f,ensure_ascii=False,indent=2)
print('WROTE',out)
for r in rows:
    print(f"{r['name']:14s} clusters={r['clusters']:5d} avg_visible={r['avg_visible']:7.1f} ratio={r['avg_ratio']*100:5.1f}% min={r['min_ratio']*100:5.1f}% max={r['max_ratio']*100:5.1f}% pvs={r['pvs_len']:,} B/cluster={r['bytes_per_cluster']:.1f}")
