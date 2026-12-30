#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""只读渲染实体审计（R694 入仓，可复用于所有战役 VPK）。

实现 R693 学习线确认的逐键序规则：不假设 VMF 写入顺序，直接按 BSP 实体 lump 里的
原始键顺序模拟引擎解析 rendercolor / renderamt，再按实体类别分类：
  - env_sprite / env_glow：必须 4 分量颜色且第 4 值=renderamt；rm=5 的 Additive 有效 alpha
    effA=trunc(a*a/255+0.5)（Spawn 时 brightness=GetRenderAlpha，编译期 alpha 被平方），
    effA=0 视为不可见 error；env_glow 别名一律 error（旧缺陷实体）。
  - env_steam / env_steamjet：InitialState 缺失或 0、Rate<=0、Speed<=0、最终 alpha=0 为 error；
    spawnrate/Opacity/density 等非 CSteamJet 键为 warning。
  - func_precipitation：最终 alpha=0 为 error（密度 0 不下雨）；3 分量 rendercolor 为
    warning（键序敏感，renderamt 在前时 alpha 会清 0）；无效键 density 为 warning；
    preciptype 合法 0..8，越界 warning（9 是 off-by-one 特例不归一 RAIN）；按类型输出
    info（3=Snowfall 读 RGB、alpha clamp 0..100；4..8 只吃 alpha 密度；0/1/2 颜色硬编码）；
    renderamt>100 用 byte 截断后的值换算密度；preciptype 0/1 追加 RUNTIME 实机验证提示。
  - env_sun / prop_door_rotating_checkpoint / prop_door_rotating：Normal 或只读 RGB，
    3 分量 alpha 被忽略，仅记为 info（无害卫生项）；带 rendermode≠0 或 renderamt 则
    warning，混合类模式且 alpha==0 则 error（会真透明）。
  - func_brush：携带渲染色键 warning 待人工归类；未归类类：混合模式 alpha==0 升级 error，
    常见 env_*/prop_* 渲染类白名单降级 info，其余 warning。

用法：
  python tool/audit_render_entities.py --vpk-dir D:\\L4D2_Work\\final_packages
  python tool/audit_render_entities.py --vpk-dir ... --out logs/render_entities_audit.json --strict
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import re
import struct
import sys
from pathlib import Path

try:
    from srctools.vpk import VPK
except Exception as exc:  # pragma: no cover - 缺依赖时给出清晰提示
    print(f"ERROR: 需要 srctools 读取 VPK：{exc}", file=sys.stderr)
    raise SystemExit(2)

LINE_RE = re.compile(r'^"([^"]*)"\s+"([^"]*)"$')
KEY_RE = re.compile(r'\s+"([^"]*)"\s+"([^"]*)"')


def parse_entity_lump(text: str) -> list[dict]:
    """把 BSP 实体 lump 文本解析为带原始键序的实体列表（键统一小写）。"""
    ents: list[dict] = []
    cur: dict | None = None
    order: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith('//'):
            continue
        if line == '{':
            cur = {}
            order = []
            continue
        if line == '}':
            if cur is not None:
                cur['__order__'] = order
                ents.append(cur)
            cur = None
            continue
        if cur is None:
            continue
        m = LINE_RE.match(line)
        if m:
            k, v = m.group(1).lower(), m.group(2)
            cur[k] = v
            order.append(k)
            continue
        # 同一行多个键值（少数 BSP 变体）
        for k, v in KEY_RE.findall(line):
            kl = k.lower()
            cur[kl] = v
            order.append(kl)
    return ents


def entity_lump_from_bsp(buf: bytes) -> str:
    """从 VBSP 字节读取实体 lump 文本（L4D2 v21；与仓库既有读取口径一致）。"""
    if buf[:4] != b'VBSP':
        raise ValueError('不是 VBSP 开头')
    ver = struct.unpack_from('<I', buf, 4)[0]
    if ver != 21:
        raise ValueError(f'BSP 版本不是 21：{ver}')
    ofs, length = struct.unpack_from('<ii', buf, 12)
    if ofs < 0 or length <= 0 or ofs + length > len(buf):
        raise ValueError(f'实体 lump 范围异常 ofs={ofs} len={length}')
    return buf[ofs:ofs + length].decode('utf-8', errors='replace')


def _int_byte(text: str) -> int:
    """模拟 Q_atoi + byte 截断：找不到数字按 0，非负数截取 &0xFF。"""
    m = re.search(r'-?\d+', str(text or ''))
    val = int(m.group(0)) if m else 0
    return val & 0xFF


def _trunc_round(x: float) -> int:
    """模拟 trunc(x + 0.5)。"""
    return int(x + 0.5)


def _parse_int(text: str, default: int = 0) -> int:
    """按 Q_atoi 口径取字符串中的第一个整数；找不到数字时返回默认值。"""
    m = re.search(r'-?\d+', str(text or ''))
    return int(m.group(0)) if m else default


# 真正读取 alpha 的混合型 rendermode（kRenderTransColor/Texture/Glow/Additive 等）
BLEND_RENDER_MODES = frozenset({1, 2, 4, 5, 7, 9})

# 未归类时允许从 warning 降级为 info 的常见 env_*/prop_* 渲染类（显式白名单，保持可审计）
COMMON_RENDER_CLASSES = frozenset({
    'env_fog_controller', 'env_smokestack', 'env_smoke_trail', 'env_fire', 'env_embers',
    'env_bubbles', 'env_spark', 'env_explosion', 'env_laser', 'env_beam', 'env_dustpuff',
    'env_waterfall', 'env_sky', 'env_fade', 'env_screenoverlay', 'env_static',
    'env_tonemap_controller', 'prop_dynamic', 'prop_dynamic_override', 'prop_physics',
    'prop_physics_override', 'prop_physics_multiplayer', 'prop_ragdoll', 'prop_detail',
    'prop_static', 'prop_vehicle', 'prop_vehicle_driveable', 'prop_vehicle_jeep',
    'prop_weapon_spawn', 'prop_item_supply', 'prop_four_wheel', 'prop_door_rotating',
})


def simulate_rgba(ent: dict) -> tuple[list[int], int, int]:
    """按 BSP 原始键序模拟 m_clrRender 最终 RGBA 与 rendercolor 分量数。

    返回 (rgba, comp, order_index_summary)：
      rgba=[r,g,b,a]；comp=rendercolor 实际给出的分量数（0 表示无此键）。
    """
    rgba = [255, 255, 255, 255]
    comp = 0
    for key in ent.get('__order__', []):
        if key in ('rendercolor', 'rendercolor32'):
            parts = [p for p in str(ent.get(key, '')).strip().split() if p]
            comp = len(parts)
            vals = [(int(p) & 0xFF) if re.fullmatch(r'-?\d+', p) else 0 for p in parts[:4]]
            while len(vals) < 4:
                vals.append(0)
            rgba = vals
        elif key == 'renderamt':
            rgba[3] = _int_byte(ent.get(key, '0'))
    return rgba, comp, 0


def audit_entity(ent: dict) -> tuple[list[str], list[str], list[str]]:
    """对单个实体执行分类审计，返回 (errors, warnings, infos)。"""
    cls = (ent.get('classname') or '').lower()
    rc_present = 'rendercolor' in ent or 'rendercolor32' in ent
    ra_present = 'renderamt' in ent
    rm_present = 'rendermode' in ent
    tracked = ('env_glow', 'env_sprite', 'env_steam', 'env_steamjet', 'func_precipitation',
               'env_sun', 'prop_door_rotating_checkpoint', 'prop_door_rotating', 'func_brush')
    if not (rc_present or ra_present or rm_present or cls in tracked):
        return [], [], []
    rgba, comp, _ = simulate_rgba(ent)
    alpha = rgba[3]
    errors: list[str] = []
    warnings: list[str] = []
    infos: list[str] = []
    tag = ent.get('targetname') or cls
    rm = _parse_int(ent.get('rendermode', '0'))
    is_blend = rm in BLEND_RENDER_MODES

    if cls in ('env_sprite', 'env_glow'):
        if cls == 'env_glow':
            errors.append(f'{tag}: env_glow 兼容别名，规范应使用 env_sprite')
        if comp != 4:
            errors.append(f'{tag}: rendercolor 必须 4 分量（实际 {comp} 分量，缺省分量按 0 处理）')
        if comp == 4 and ra_present:
            rc_a = int(re.search(r'-?\d+', ent.get('rendercolor', '0 0 0 0').split()[3]).group(0)) & 0xFF if len(ent.get('rendercolor', '').split()) >= 4 else 0
            ra = _int_byte(ent.get('renderamt', '0'))
            if rc_a != ra:
                errors.append(f'{tag}: rendercolor 第4值({rc_a}) != renderamt({ra})，键序会覆盖 alpha')
        if rm == 0:
            errors.append(f'{tag}: env_sprite rendermode=0/Normal 会渲染成不透明未着色面片')
        elif rm == 5:
            # Additive：Spawn 时 brightness=最终 alpha，effA=trunc(a*a/255+0.5)
            eff_a = _trunc_round(alpha * alpha / 255.0)
            if eff_a <= 0:
                errors.append(f'{tag}: rm=5 有效 alpha=0，精灵完全不可见')
            elif eff_a < 16:
                warnings.append(f'{tag}: rm=5 有效 alpha 过低({eff_a})')
        elif rm in (1, 2, 4, 7, 9):
            if alpha <= 0:
                errors.append(f'{tag}: rm={rm} 最终 alpha=0，精灵不可见')
        else:
            warnings.append(f'{tag}: 未覆盖的 rendermode={rm}')
    elif cls in ('env_steam', 'env_steamjet'):
        init = str(ent.get('initialstate', '0')).strip()
        if init in ('', '0'):
            errors.append(f'{tag}: 缺 InitialState=1，CSteamJet::Spawn 不置 m_bEmit')
        rate = ent.get('rate', '0')
        try:
            if float(rate) <= 0:
                errors.append(f'{tag}: Rate<=0 首帧后不再发射')
        except ValueError:
            errors.append(f'{tag}: Rate 非数值({rate})')
        try:
            if float(ent.get('speed', '0')) <= 0:
                errors.append(f'{tag}: Speed<=0 生命周期异常')
        except ValueError:
            errors.append(f'{tag}: Speed 非数值')
        if alpha <= 0:
            errors.append(f'{tag}: m_clrRender.a=0，粒子 alpha=0 被丢弃不可见')
        if comp != 4:
            warnings.append(f'{tag}: env_steam rendercolor 建议 4 分量（当前 {comp}）')
        for bad in ('spawnrate', 'opacity', 'density'):
            if bad in ent:
                warnings.append(f'{tag}: 无效键 {bad}（CSteamJet 不识别）')
        sf = _parse_int(ent.get('spawnflags', '0'))
        if not (sf & 1):
            infos.append(f'{tag}: spawnflags 未含 Emissive(1)，暗区可能偏暗')
    elif cls == 'func_precipitation':
        # 规则 1：最终 alpha=0 → m_flDensity=0，雨/雪不发射（P0）
        if alpha == 0:
            errors.append(f'{tag}: 最终 alpha=0 → m_flDensity=0 不下雨')
        if comp != 4:
            warnings.append(f'{tag}: rendercolor {comp} 分量，键序 renderamt 在前时 alpha 会被清 0（键序敏感）')
        if 'density' in ent:
            warnings.append(f'{tag}: 无效键 density（CPrecipitation 无此键）')
        # 规则 2：preciptype 合法 0..8；9 是 off-by-one 特例，其余越界服务端归 RAIN
        pt_raw = str(ent.get('preciptype', '0')).strip()
        pt = _parse_int(pt_raw, 0)
        if pt_raw and not re.search(r'-?\d+', pt_raw):
            warnings.append(f'{tag}: preciptype 非整数({pt_raw})，按 0 处理')
        if not (0 <= pt <= 8):
            if pt == 9:
                warnings.append(f'{tag}: preciptype=9 超出 0..8（off-by-one 特例：不归一为 RAIN，客户端走 default 粒子型）')
            else:
                warnings.append(f'{tag}: preciptype={pt} 超出 0..8（服务端会归一回 RAIN，建议显式写合法值）')
        if pt == 3:
            infos.append(f'{tag}: preciptype=3 Snowfall：唯一读取 rendercolor RGB 的类型，alpha clamp 0..100 作密度')
        elif 4 <= pt <= 8:
            infos.append(f'{tag}: preciptype={pt} 粒子型：只把 alpha 当密度，rendercolor RGB 不读')
        elif pt in (0, 1, 2):
            infos.append(f'{tag}: preciptype={pt} 颜色硬编码，rendercolor RGB 不被读取')
        # minSpeed/maxSpeed 只有 Snowfall(3) 读取，其它类型出现即无效键
        for spd in ('minspeed', 'maxspeed'):
            if spd in ent and pt != 3:
                warnings.append(f'{tag}: {spd} 仅 Snowfall(preciptype=3) 有效（当前 preciptype={pt} 会被忽略）')
        # 规则 3：renderamt>100 提示改用 byte 截断后的值（255→2.55、256→0）
        if ra_present:
            raw = _parse_int(ent.get('renderamt', '0'))
            if raw != alpha:
                warnings.append(f'{tag}: renderamt 原值 {raw} 超出 byte，按 {alpha} 截断（到 0 会直接停雨）')
            if alpha > 100 and pt in (0, 1, 3):
                infos.append(f'{tag}: renderamt(byte)={alpha}>100，密度 {alpha / 100:.2f} 不 clamp（255→2.55、256→0）')
        # 规则 5：雨/雪运行时无法静态判断是否被非 SURF_SKY 几何阻断
        if pt in (0, 1):
            infos.append(f'{tag}: RUNTIME: 静态无法判断发射是否被非 SURF_SKY 几何阻断，需 r_RainDebugDuration/r_RainProfile 实机验证')
    elif cls == 'env_sun':
        if comp == 3:
            infos.append(f'{tag}: env_sun 3 分量 rendercolor，只读 RGB、alpha 无害（建议统一 4 分量）')
        if ra_present:
            warnings.append(f'{tag}: env_sun 带 renderamt，C_Sun 不读 alpha，易误导（建议移除）')
        if rm_present and rm != 0:
            warnings.append(f'{tag}: env_sun 带 rendermode={rm}，C_Sun 只读 RGB，该键无效（建议移除）')
        if is_blend and alpha == 0:
            errors.append(f'{tag}: env_sun 混合模式 rm={rm} 且 alpha=0（一旦读取 alpha 会完全透明）')
    elif cls in ('prop_door_rotating', 'prop_door_rotating_checkpoint'):
        if comp == 3 and not ra_present and rm == 0:
            infos.append(f'{tag}: {cls} Normal 模式 3 分量色，alpha 被忽略无害（建议统一 4 分量）')
        if ra_present:
            warnings.append(f'{tag}: {cls} 带 renderamt（Normal 模式 alpha 被忽略，非 Normal 才生效）')
        if rm_present and rm != 0:
            warnings.append(f'{tag}: {cls} rendermode={rm}≠0（混合类才读 alpha，需确认第4值/renderamt 一致）')
        if is_blend and alpha == 0:
            errors.append(f'{tag}: {cls} 混合模式 rm={rm} 且 alpha=0，门会完全透明不可见')
    elif cls == 'func_brush':
        if rc_present or ra_present:
            warnings.append(f'{tag}: func_brush 携带 rendercolor/renderamt 键，需人工归类')
    else:
        # 规则 4：未归类实体混合模式 alpha=0 升级 error；常见 env_*/prop_* 渲染类白名单降级 info
        if is_blend and alpha == 0:
            errors.append(f'{tag}: 未归类 {cls} 混合模式 rm={rm} 且 alpha=0，实体不可见')
        elif cls in COMMON_RENDER_CLASSES:
            infos.append(f'{tag}: 未归类常见渲染类 {cls}（comps={comp} a={alpha} rm={rm}），白名单降级 info')
        else:
            warnings.append(f'{tag}: 未归类的渲染色实体 {cls}（comps={comp} a={alpha} rm={rm}）')
    return errors, warnings, infos


def audit_vpk(vpk_path: Path) -> dict:
    """审计单个战役 VPK 里的所有 maps/*.bsp。"""
    vpk = VPK(str(vpk_path))
    bsp_names = sorted(
        fi.filename for fi in vpk.fileinfos()
        if re.match(r'^maps/[^/]+\.bsp$', fi.filename, re.I)
    )
    rows = []
    for name in bsp_names:
        data = vpk[name].read()
        ents = parse_entity_lump(entity_lump_from_bsp(data))
        errors, warnings, infos = [], [], []
        class_counts: dict[str, int] = {}
        for ent in ents:
            cls = (ent.get('classname') or '').lower()
            class_counts[cls] = class_counts.get(cls, 0) + 1
            e, w, i = audit_entity(ent)
            errors.extend(e)
            warnings.extend(w)
            infos.extend(i)
        map_name = re.sub(r'^maps/', '', name, flags=re.I)
        map_name = re.sub(r'\.bsp$', '', map_name, flags=re.I)
        rows.append({
            'type': vpk_path.name.replace('_campaign.vpk', ''),
            'map': map_name,
            'entity_count': len(ents),
            'class_render_counts': {k: v for k, v in {
                'env_sprite': class_counts.get('env_sprite', 0),
                'env_glow': class_counts.get('env_glow', 0),
                'env_steam': class_counts.get('env_steam', 0),
                'func_precipitation': class_counts.get('func_precipitation', 0),
                'env_sun': class_counts.get('env_sun', 0),
                'prop_door_rotating_checkpoint': class_counts.get('prop_door_rotating_checkpoint', 0),
            }.items() if v},
            'errors': errors,
            'warnings': warnings,
            'infos': infos,
        })
    return {'vpk': vpk_path.name, 'maps': rows}


def main(argv: list[str] | None = None) -> int:
    """命令行入口：扫描目录下全部 *_campaign.vpk，打印并可选写出 JSON 报告。"""
    ap = argparse.ArgumentParser(description='L4D2 战役 VPK 渲染实体只读审计（逐键序）')
    ap.add_argument('--vpk-dir', default=str(Path(__file__).resolve().parent.parent.parent / 'final_packages'),
                    help='包含 *_campaign.vpk 的目录（默认仓库上级 final_packages）')
    ap.add_argument('--types', default='', help='逗号分隔的战役前缀，留空审计目录下全部 *_campaign.vpk')
    ap.add_argument('--out', default='', help='可选 JSON 输出路径')
    ap.add_argument('--strict', action='store_true', help='只要存在 warning 也返回非零')
    args = ap.parse_args(argv)
    vpk_dir = Path(args.vpk_dir)
    if not vpk_dir.is_dir():
        print(f'ERROR: VPK 目录不存在：{vpk_dir}', file=sys.stderr)
        return 2
    wanted = [x.strip() for x in args.types.split(',') if x.strip()]
    paths = sorted(set(vpk_dir.glob('*_campaign.vpk')) | set(vpk_dir.glob('*/*_campaign.vpk')))
    if wanted:
        paths = [p for p in paths if p.name.replace('_campaign.vpk', '') in wanted]
    if not paths:
        print('ERROR: 未找到目标 VPK', file=sys.stderr)
        return 2
    rows: list[dict] = []
    packages: list[dict] = []
    for p in paths:
        rec = audit_vpk(p)
        packages.append({'vpk': rec['vpk'], 'maps': len(rec['maps'])})
        rows.extend(rec['maps'])
    total_err = sum(len(r['errors']) for r in rows)
    total_warn = sum(len(r['warnings']) for r in rows)
    total_info = sum(len(r['infos']) for r in rows)
    out = {
        'timestamp': _dt.datetime.now().isoformat(timespec='seconds'),
        'source': str(vpk_dir),
        'packages': packages,
        'total_packages': len(packages),
        'total_maps': len(rows),
        'total_errors': total_err,
        'total_warnings': total_warn,
        'total_infos': total_info,
        'rows': rows,
    }
    for r in rows:
        print(f"{r['type']:9s} {r['map']:16s} errors={len(r['errors'])} warnings={len(r['warnings'])} infos={len(r['infos'])}")
        for msg in r['errors']:
            print('  ERR ', msg)
        for msg in r['warnings']:
            print('  WARN', msg)
    print(f"SUMMARY packages={len(packages)} maps={len(rows)} errors={total_err} warnings={total_warn} infos={total_info}")
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    if total_err > 0 or (args.strict and total_warn > 0):
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
