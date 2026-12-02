# -*- coding: utf-8 -*-
"""统一审计所有 L4D2 定稿地图：BSP 体积、实体、出生点、PVS、nav、mission。"""
import hashlib
import json
import os
from pathlib import Path

import srctools.bsp as bsp
from srctools.bsp import BSP_LUMPS

WS = Path(r'C:\Users\<user>\Documents\agent-workspace\default-workspace')
GAME = Path(r'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2')
OUT = WS / 'reports' / 'map_audit_20261122.md'
OUT_JSON = WS / 'reports' / 'map_audit_20261122.json'

MAPS = [
    # 名称, BSP, nav, mission
    ('skyscraper_c1', WS/'maps/campaign/skyscraper_c1.bsp', GAME/'maps/skyscraper_c1.nav', GAME/'missions/skyscraper_campaign.txt'),
    ('skyscraper_c2', WS/'maps/campaign/skyscraper_c2.bsp', GAME/'maps/skyscraper_c2.nav', GAME/'missions/skyscraper_campaign.txt'),
    ('skyscraper_c3', WS/'maps/campaign/skyscraper_c3.bsp', GAME/'maps/skyscraper_c3.nav', GAME/'missions/skyscraper_campaign.txt'),
    ('metro_c1', WS/'maps/campaign/metro_c1.bsp', GAME/'maps/metro_c1.nav', GAME/'missions/metro_campaign.txt'),
    ('metro_c2', WS/'maps/campaign/metro_c2.bsp', GAME/'maps/metro_c2.nav', GAME/'missions/metro_campaign.txt'),
    ('metro_c3', WS/'maps/campaign/metro_c3.bsp', GAME/'maps/metro_c3.nav', GAME/'missions/metro_campaign.txt'),
    ('maze_alone', WS/'maps/maze_alone.bsp', GAME/'maps/maze_alone.nav', GAME/'missions/maze_alone.txt'),
    ('island_c1', WS/'maps/campaign/island_c1.bsp', WS/'maps/campaign/island_c1.nav', WS/'maps/_pack_island/missions/island_campaign.txt'),
    ('island_c2', WS/'maps/campaign/island_c2.bsp', WS/'maps/campaign/island_c2.nav', WS/'maps/_pack_island/missions/island_campaign.txt'),
    ('island_c3', WS/'maps/campaign/island_c3.bsp', WS/'maps/campaign/island_c3.nav', WS/'maps/_pack_island/missions/island_campaign.txt'),
    # 农场单图：只补 PVS，不改几何/光照/nav
    ('wheat_c1', WS/'maps/campaign/wheat_c1.bsp', WS/'maps/campaign/wheat_c1.nav', GAME/'missions/wheat_c1.txt'),
]


def sha1(path: Path) -> str:
    h = hashlib.sha1()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest().upper()


def ent_count(ents, cls):
    return sum(1 for e in ents if e.get('classname') == cls)


def pvs_visibility_stats(b):
    """统计每簇平均可见簇比例；>90% 表示 PVS 基本没有裁剪。"""
    vis = b.visibility
    pv = vis.potentially_visible if vis else []
    n = len(pv)
    if n == 0:
        return {'pvs_clusters': 0, 'pvs_avg_visible': 0.0, 'pvs_avg_ratio': 0.0}
    bits = []
    for arr in pv:
        x = int.from_bytes(arr, 'little')
        if n % 8:
            x &= (1 << n) - 1
        bits.append(x.bit_count())
    return {
        'pvs_clusters': n,
        'pvs_avg_visible': round(sum(bits) / n, 1),
        'pvs_avg_ratio': round(sum(bits) / n / n, 4),
    }


def main():
    rows = []
    for name, bsp_path, nav_path, mission_path in MAPS:
        row = {'name': name}
        if not bsp_path.exists():
            row['exists'] = False
            rows.append(row)
            continue
        row['exists'] = True
        row['bsp_size'] = bsp_path.stat().st_size
        row['bsp_sha1'] = sha1(bsp_path)
        row['nav_exists'] = nav_path.exists()
        row['nav_size'] = nav_path.stat().st_size if nav_path.exists() else 0
        row['mission_exists'] = mission_path.exists()
        row['mission_size'] = mission_path.stat().st_size if mission_path.exists() else 0
        b = bsp.BSP(str(bsp_path))
        ents = b.ents.entities
        row['version'] = str(b.version)
        row['entities'] = len(ents)
        row['pvsv'] = len(b.lumps[BSP_LUMPS.VISIBILITY].data)
        row.update(pvs_visibility_stats(b))
        row['pvs_flags'] = 'PVS>90%可见' if row['pvs_avg_ratio'] >= 0.9 else '-'
        row['lighting'] = len(b.lumps[BSP_LUMPS.LIGHTING].data)
        # dbrush_t=12B、dplane_t=20B、dface_t=56B（BSP v21）；这里按结构大小估算个数。
        row['brushes'] = len(b.lumps[BSP_LUMPS.BRUSHES].data) // 12
        row['planes'] = len(b.lumps[BSP_LUMPS.PLANES].data) // 20
        row['faces'] = len(b.lumps[BSP_LUMPS.FACES].data) // 56
        row['props_static'] = ent_count(ents, 'prop_static')
        row['props_dynamic'] = ent_count(ents, 'prop_dynamic')
        row['player_start'] = ent_count(ents, 'info_player_start')
        row['survivor_positions'] = ent_count(ents, 'info_survivor_position')
        row['fog'] = ent_count(ents, 'env_fog_controller')
        row['landmark'] = ent_count(ents, 'info_landmark')
        row['finale'] = ent_count(ents, 'trigger_finale')
        # 雾外渲染距离：farz 应略大于 fogend（生成器口径是 fogend + 2000）。
        # 旧城市图 farz 11000 / 8120 对 fogend 3800，属于渲染到雾外很远的浪费。
        fog_ent = next((e for e in ents if e.get('classname') == 'env_fog_controller'), None)
        for key in ('fogstart', 'fogend', 'farz'):
            row[key] = fog_ent.get(key, '') if fog_ent else ''
        farz = row['farz']
        fogend = row['fogend']
        if farz and fogend:
            try:
                delta = int(float(farz)) - int(float(fogend))
                row['farz_delta'] = delta
                if delta > 2500:
                    row['farz_flags'] = 'farz>雾终+2500'
                elif delta < 0:
                    row['farz_flags'] = 'farz<雾终'
                else:
                    row['farz_flags'] = '-'
            except ValueError:
                row['farz_delta'] = ''
                row['farz_flags'] = '-'
        else:
            row['farz_delta'] = ''
            row['farz_flags'] = '-'
        # 起点/幸存者位置的 origin；只给前 8 个，避免报告太长
        row['player_origins'] = [e.get('origin', '') for e in ents if e.get('classname') == 'info_player_start']
        row['survivor_origins'] = [e.get('origin', '') for e in ents if e.get('classname') == 'info_survivor_position'][:8]
        ws = next((e for e in ents if e.get('classname') == 'worldspawn'), None)
        row['skyname'] = ws.get('skyname', '') if ws else ''
        row['mapversion'] = ws.get('mapversion', '') if ws else ''
        # 关键风险标记
        flags = []
        if row['bsp_size'] > 20 * 1024 * 1024:
            flags.append('BSP>20MB')
        if row['pvsv'] == 0:
            flags.append('无PVS')
        if row.get('farz_flags') not in (None, '', '-'):
            flags.append(row['farz_flags'])
        if not row['nav_exists']:
            flags.append('缺nav')
        if row['survivor_positions'] == 0:
            flags.append('无幸存者点')
        if row['player_start'] == 0:
            flags.append('无info_player_start')
        row['flags'] = ','.join(flags) or '-'
        rows.append(row)

    # JSON
    OUT_JSON.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')
    # Markdown 表
    lines = [
        '# 地图统一审计（2026-11-22）',
        '',
        '| 地图 | BSP MB | 实体 | PVS 字节 | 光照字节 | brush | plane/face | prop静/动 | start/幸存者 | nav | farz/雾终 | PVS可见率 | 风险 |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|',
    ]
    for r in rows:
        if not r.get('exists'):
            lines.append(f'| {r["name"]} | - | - | - | - | - | - | - | - | - | **缺BSP** |')
            continue
        lines.append('| {name} | {bsp:.2f} | {ent} | {pvsv} | {light} | {brush} | {pf} | {ps}/{pd} | {start}/{sp} | {nav} | {farz} | {pvr} | {flags} |'.format(
            name=r['name'], bsp=r['bsp_size']/1048576, ent=r['entities'], pvsv=r['pvsv'], light=r['lighting'],
            brush=r['brushes'], pf=f"{r['planes']}/{r['faces']}", ps=r['props_static'], pd=r['props_dynamic'],
            start=r['player_start'], sp=r['survivor_positions'],
            nav=f"{r.get('nav_size',0)/1024:.0f}KB" if r.get('nav_exists') else '缺',
            farz=(f"{r.get('farz','-')}/{r.get('fogend','-')}" + (' ⚠' if r.get('farz_flags') not in (None, '', '-') else '')),
            pvr=(f"{r['pvs_avg_ratio']*100:.1f}%" + (' ⚠' if r.get('pvs_flags') == 'PVS>90%可见' else '')) if r.get('pvs_clusters') else '无PVS',
            flags=r['flags']))
    lines += ['', '> `wheat_c1` 是独立单图，没有独立 mission 文件；本轮只补 PVS，几何 / 光照 / nav 均保持 wheat121 原样。']
    lines += ['', '> PVS可见率 >90% 标 ⚠：表示该图 `-fast` PVS 几乎全可见，裁剪收益有限，不代表缺 PVS。']
    lines += ['', '## 出生点摘要', '']
    for r in rows:
        if not r.get('exists'):
            continue
        lines += [f'### {r["name"]}',
                  f'- sky: `{r["skyname"]}`，mapversion: `{r["mapversion"]}`，mission: `{r.get("mission_size",0)}B`',
                  f'- info_player_start: {r["player_origins"]}',
                  f'- info_survivor_position: {r["survivor_origins"]}',
                  f'- fog={r["fog"]}，landmark={r["landmark"]}，finale={r["finale"]}',
                  '']
    OUT.write_text('\n'.join(lines), encoding='utf-8')
    print(OUT)
    print(f'{len(rows)} maps audited')


if __name__ == '__main__':
    main()
