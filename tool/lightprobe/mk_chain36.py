# -*- coding: utf-8 -*-
# =============================================================================
# mk_chain36.py —— 把 36 点位写成一条 pvc 定时链，注入已烘光的 BSP（不重跑 vbsp/vrad）
#
# 判据（裁定 50/51）：36 点位，一次进图串行 `pvc_<维度>_<序号>`：Enable -> 等 2 帧 -> 截图 -> Disable。
# 本脚本只负责把 36 个 pvc + 1 个 logic_auto（36 条 output）写进实体块；
# output 必须写在 connections{ } 子块（裸键会被 vbsp 折叠，早前已 4 发 A/B 证实）。
#
# 时间线：pvc_WARM 45s 开（顶掉出生状态，不计分），第 i 站 60 + 12*i 秒开、开后 10s 关。
# 用法：python mk_chain36.py --base <lit.bsp> --plan <shotplan.json> --dst <out.bsp>
# =============================================================================
import argparse
import json
import os
import sys

from srctools.bsp import BSP
from srctools import vmf

FIRST = 60.0     # 第一站开始时间（WARM 45s 之后）
STEP = 12.0      # 站间隔（判据给 12–15s/点）
ON = 10.0        # 每站持续开启时长，留 2s 空档


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', required=True)
    ap.add_argument('--plan', required=True)
    ap.add_argument('--dst', required=True)
    # 2026-12-14 新增：某些站之后要留更长空档。
    # 实测证据（b1 批）：每个点位的「前」如果紧接在上一个点位的「下」后面 2s 开，
    # 抓到的却是纯天空帧（D2/D3/D4/D5/D6 五个点位的「前」全中招，只有 D1_01 的
    # 「前」跟在 WARM 后面正常）。单点复核（只有 WARM + 一个「前」）图像正常，
    # 说明是相邻 pvc 抢占/释放的状态残留，不是机位或 pitch 算错。
    # 处理：在指定方向的站后多留 extra 秒空档，让上一台 pvc 彻底释放。
    ap.add_argument('--on', type=float, default=ON)
    # 2026-12-15：--no-disable 只下发 Enable，不发 Disable。
    # 依据：b1 批里每个点位的第一张（「前」）恰好紧跟在上一台 pvc 的 Disable 之后，
    # 抓到的却是玩家视角/天空帧；把 Disable 去掉后视角一路"接力"切换，不会再退回玩家。
    ap.add_argument('--no-disable', action='store_true')
    ap.add_argument('--markers', action='store_true')  # 每站打 MARK 行供拍摄脚本同步
    ap.add_argument('--step', type=float, default=STEP)  # 站间隔可调（时序校验用长间隔）
    ap.add_argument('--extra-gap-dir', default='下')
    ap.add_argument('--extra-gap-sec', type=float, default=8.0)
    a = ap.parse_args()

    plan = json.load(open(a.plan, encoding='utf-8'))
    cams = plan['cameras']
    bsp = BSP(a.base)
    f = bsp.ents

    for ent in list(f.iter_ents()):
        tn = ent.get('targetname', '')
        if tn.startswith('pvc_') or tn == 'vf_auto':
            f.remove_ent(ent)

    # 空跑相机：占住"进图后出生状态"的时段，保证第 1 站不会被顶回玩家视角
    x0, y0, z0 = cams[0]['origin']
    warm = f.create_ent('point_viewcontrol_multiplayer', targetname='pvc_WARM',
                        origin='%d %d %d' % (x0, y0, z0),
                        angles='%s %s 0' % (cams[0]['pitch'], cams[0]['yaw']),
                        fov=str(int(cams[0]['fov'])), spawnflags='2')

    markcmd = f.create_ent('point_servercommand', targetname='markcmd', origin='0 0 0')

    auto = f.create_ent('logic_auto', origin='0 0 0')
    auto.add_out(vmf.Output('OnMapSpawn', warm, 'Enable', '', 45.0))
    auto.add_out(vmf.Output('OnMapSpawn', warm, 'Disable', '', FIRST - 1.0))
    # 【R603-e5】主代理裁定：c3 54 实拍两次卡在第 13/15 站，证据为 console.log 被重开、
    #   MARK 序列从 main_street 重新开始、出现幸存者 "Damage Taken" 98 秒杀 → 团灭触发
    #   地图重载、VScript 时间表重置。命令行 +director_stop 在进图前执行不可靠，改为
    #   地图内 OnMapSpawn 延时命令：先开 sv_cheats，再停 Director 并给幸存者无敌，
    #   从根上阻止团灭重载（仅 --markers 拍摄链注入，不影响普通构建/烘焙）。
    if a.markers:
        auto.add_out(vmf.Output('OnMapSpawn', markcmd, 'Command', 'sv_cheats 1', 0.4))
        auto.add_out(vmf.Output('OnMapSpawn', markcmd, 'Command', 'director_stop', 1.0))
        auto.add_out(vmf.Output('OnMapSpawn', markcmd, 'Command', 'god 1', 2.0))

    sched = []
    t = FIRST
    for i, c in enumerate(cams):
        x, y, z = c['origin']
        t_on = t
        # wide 档统一用「前」向；mid/macro 档再换 dirs 字段
        ang = c['dirs']['前'] if 'dirs' in c else c['angles']
        ent = f.create_ent('point_viewcontrol_multiplayer', targetname=c['pvc'],
                           origin='%d %d %d' % (x, y, z),
                           angles='%s %s 0' % (ang[0], ang[1]),
                           fov=str(int(c['fov'])), spawnflags='2')
        on = a.on
        auto.add_out(vmf.Output('OnMapSpawn', ent, 'Enable', '', t_on))
        if a.markers:
            auto.add_out(vmf.Output('OnMapSpawn', markcmd, 'Command', 'echo MARK %s' % c['pvc'], t_on))
        if not a.no_disable:
            auto.add_out(vmf.Output('OnMapSpawn', ent, 'Disable', '', t_on + on))
        sched.append({'pvc': c['pvc'], 'tag': c.get('tag'), 'dir': c.get('dir'),
                      't_on': round(t_on, 2), 't_off': round(t_on + a.on, 2)})
        # 走到下一站：默认 STEP；若本站在 extra-gap-dir 方向上，再多留空档
        t += a.step
        if c.get('dir') and c['dir'] == a.extra_gap_dir:
            t += a.extra_gap_sec

    bsp.save(a.dst)
    # 时间表落盘：拍摄脚本按这张表的 t_on 精确取帧（不再用 60+12*i 的均匀步长）
    sched_path = a.dst + '.sched.json'
    json.dump(sched, open(sched_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('时间表 -> %s（末站 %.0fs 关）' % (sched_path, sched[-1]['t_off'] if sched else 0))
    print('注入 %d 站 + WARM，时间线 45s WARM / %.0fs 起，步长 %.0fs（%s 后 +%.0fs）-> %s（%d B）'
          % (len(cams), FIRST, a.step, a.extra_gap_dir, a.extra_gap_sec, a.dst, os.path.getsize(a.dst)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
