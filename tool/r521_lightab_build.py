# -*- coding: utf-8 -*-
"""
r521_lightab_build.py —— 生成「光档 A / 光档 B」两张确定性测试图（不依赖任何运行时输入）

为什么这么做（离线诊断结论）：
  r517_legH_light.vmf 用「继电器 + SetMaxDensity/TurnOn」在运行期改雾，实测四轮全都毫无变化。
  根因不是名字写错（我把 tonemap_global 与 fogA/fogB 都对过，继电器也确实触发了：日志里
  echo H_A_B / H_B_B 都出来了），而是 **env_fog_controller 同一时刻只有一个在起作用**——
  图里放了 fogA 与 fogB 两个控制器，谁当家不确定，于是无论 fire 哪个都看不出差别。
  同一路还把 tonemap 档差交给自动曝光抹平。
  → 最省事的工程解：**一张图只留一个雾控制器，把雾与光写进 keyvalue（建图即生效）**，
    一张图一个档，两张图各拍三机位，只换光档、机位/FOV 完全一致。运行期不再有任何输入动作。

产出：
  light_test\r521_lightA.vmf  （弱光档 + 厚雾：fog maxdensity=1.0 / start 32 / end 512）
  light_test\r521_lightB.vmf  （强光档 + 通透：fog maxdensity=0  / start 1181 / end 3937）
标记（写进 console.log，便于 --verify-run 对账）：
  A: A_PING / A_SHOT_H / A_SHOT_UP / A_SHOT_DOOR / A_DONE
  B: B_PING / B_SHOT_H / B_SHOT_UP / B_SHOT_DOOR / B_DONE
"""
import sys, json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from srctools import Keyvalues
from srctools.vmf import VMF as _VMF, Output

BASE = Path(r'D:\L4D2_Work\_r517\light_test')
SRC = BASE / 'r517_legH_light.vmf'

# 四个光档预设（同一张图只用一个雾控制器，避免"两个都当家"的不确定）
PRESETS = {
    'A': {
        'fogstart': '32', 'fogend': '512', 'fogmaxdensity': '1.0', 'fogcolor': '16 19 36',
        'fogcolor2': '16 19 36', 'fogdir': '1 0 0',
        'light': '86 101 148 85', 'ambient': '45 52 66 48',      # 弱光档
        'shadowdir': '80 -20 0', 'smoke': '0.075',
    },
    'B': {
        'fogstart': '1181', 'fogend': '3937', 'fogmaxdensity': '0', 'fogcolor': '16 19 36',
        'fogcolor2': '16 19 36', 'fogdir': '1 0 0',
        'light': '220 230 255 200', 'ambient': '81 94 134 148',   # 强光档
        'shadowdir': '80 20 0', 'smoke': '0.045',
    },
}


def build(tag):
    """按档位 tag 造一张图，返回落盘路径与统计。"""
    text = SRC.read_text(encoding='utf-8', errors='replace')
    vmf = _VMF.parse(Keyvalues.parse(text, flags={'allow_escapes': False}))

    preset = PRESETS[tag]

    # 1) 只保留一个雾控制器：留 fogA，删掉 fogB（两个控制器同时存在＝档位不确定的根因）
    fog = None
    for e in list(vmf.entities):
        cn = e['classname']
        if cn == 'env_fog_controller':
            if e['targetname'] == 'fogB':
                vmf.entities.remove(e)
                continue
            fog = e
        elif cn in ('logic_relay', 'logic_auto'):
            vmf.entities.remove(e)          # 旧的继电器链全部拆掉，重搭一条
        elif cn == 'point_servercommand':
            e['targetname'] = 'p0_cmd'
        elif cn == 'light_environment':
            e['_light'] = preset['light']
            e['_ambient'] = preset['ambient']
        elif cn == 'shadow_control':
            e['angles'] = preset['shadowdir']
        elif cn == 'func_smokevolume':
            e['density'] = preset['smoke']
        elif cn == 'point_viewcontrol':
            e['fov'] = '75'                 # 判据要求 FOV 75，三机位一致

    if fog is None:
        raise SystemExit('源图里没找到 env_fog_controller，先核对 VMF')

    # 2) 把雾写进 keyvalue：建图即生效，运行期不需要任何 SetXxx 输入
    fog['targetname'] = 'fog_master'
    for k in ('fogstart', 'fogend', 'fogmaxdensity', 'fogcolor', 'fogcolor2', 'fogdir'):
        fog[k] = preset[k]
    fog['fogenable'] = '1'
    for out in list(fog.outputs):
        fog.outputs.remove(out)             # 雾控制器自己不出输出

    # 3) 重搭一条最小链：加载后 8 秒开始，三机位各 1 张 jpeg，全程只有 Enable/Disable/jpeg 三个命令
    def relay(name, outs):
        e = vmf.create_ent('logic_relay', targetname=name, spawnflags='0')
        for (inp, targ, param, delay) in outs:
            e.outputs.append(Output('OnTrigger', targ, inp, param, delay=delay))
        return e

    cmd_echo = lambda name, delay: ('Command', 'p0_cmd', 'echo %s' % name, delay)

    auto = vmf.create_ent('logic_auto')
    auto.outputs.append(Output('OnMapSpawn', 'p0_cmd', 'Command', 'sv_cheats 1', delay=0.0))
    auto.outputs.append(Output('OnMapSpawn', 'rel_start', 'Trigger', '', delay=8.0))

    relay('rel_start', [
        cmd_echo('%s_PING' % tag, 0.0),
        ('Trigger', 'rel_h', '', 0.5),
    ])
    relay('rel_h', [
        ('Command', 'p0_cmd', 'ent_fire camH Enable', 0.0),
        ('Trigger', 'rel_h_shot', '', 2.0),
    ])
    relay('rel_h_shot', [
        ('Command', 'p0_cmd', 'jpeg', 0.0),
        ('Trigger', 'rel_h_off', '', 1.0),
    ])
    relay('rel_h_off', [
        ('Command', 'p0_cmd', 'ent_fire camH Disable', 0.0),
        cmd_echo('%s_SHOT_H' % tag, 0.0),
        ('Trigger', 'rel_up', '', 1.0),
    ])
    relay('rel_up', [
        ('Command', 'p0_cmd', 'ent_fire camUp Enable', 0.0),
        ('Trigger', 'rel_up_shot', '', 2.0),
    ])
    relay('rel_up_shot', [
        ('Command', 'p0_cmd', 'jpeg', 0.0),
        ('Trigger', 'rel_up_off', '', 1.0),
    ])
    relay('rel_up_off', [
        ('Command', 'p0_cmd', 'ent_fire camUp Disable', 0.0),
        cmd_echo('%s_SHOT_UP' % tag, 0.0),
        ('Trigger', 'rel_door', '', 1.0),
    ])
    relay('rel_door', [
        ('Command', 'p0_cmd', 'ent_fire camDoor Enable', 0.0),
        ('Trigger', 'rel_door_shot', '', 2.0),
    ])
    relay('rel_door_shot', [
        ('Command', 'p0_cmd', 'jpeg', 0.0),
        ('Trigger', 'rel_door_off', '', 1.0),
    ])
    relay('rel_door_off', [
        ('Command', 'p0_cmd', 'ent_fire camDoor Disable', 0.0),
        cmd_echo('%s_SHOT_DOOR' % tag, 0.0),
        cmd_echo('%s_DONE' % tag, 0.0),
    ])

    # 4) 世界名换成档位名，避免两张图在引擎里共用缓存
    w = vmf.spawn
    w['message'] = 'r521_light%s' % tag
    w['skyname'] = w['skyname'] or 'sky_l4d_night02_hdr'

    out_path = BASE / ('r521_light%s.vmf' % tag)
    vmf.write(out_path, inc_version=False) if hasattr(vmf, 'write') else out_path.write_text(vmf.export(), encoding='utf-8')
    return out_path


def main():
    res = []
    for tag in ('A', 'B'):
        p = build(tag)
        size = p.stat().st_size
        # 回读校验：雾只有一个、继电器 12 个、标记齐全
        vmf = _VMF.parse(Keyvalues.parse(p.read_text(encoding='utf-8', errors='replace'),
                                         flags={'allow_escapes': False}))
        fogs = [e for e in vmf.entities if e['classname'] == 'env_fog_controller']
        rels = [e for e in vmf.entities if e['classname'] == 'logic_relay']
        marks = [o.params for e in vmf.entities for o in e.outputs if 'echo' in str(o.params)]
        res.append({
            'tag': tag, 'path': str(p), 'bytes': size,
            'fog_controllers': len(fogs), 'relays': len(rels),
            'fog': {k: fogs[0][k] for k in ('fogstart', 'fogend', 'fogmaxdensity', 'fogcolor')} if fogs else {},
            'markers': [m.replace('echo ', '') for m in marks],
        })
        print('已写', p, size, 'B', '雾控制器', len(fogs), '继电器', len(rels), '标记', len(marks))
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
