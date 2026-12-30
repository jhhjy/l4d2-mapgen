#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R695：audit_render_entities.py 补齐 5 项规则后的单元测试（纯内存实体，不读 VPK）。

覆盖：
  1. prop_door_rotating 并入门分支 + env_sun/门的混合模式/ renderamt 规则；
  2. func_precipitation preciptype 0..8 分型 info、越界 warning、minSpeed/maxSpeed 限制；
  3. renderamt>100 按 byte 截断后的值换算密度（255→2.55、256→0）；
  4. 未归类分支 alpha==0 + 混合模式升级 error，常见 env_*/prop_* 白名单降级 info；
  5. func_precipitation preciptype 0/1 追加 RUNTIME 实机验证提示。

运行：python tool/test_audit_render_entities.py
"""
from __future__ import annotations

import unittest

from audit_render_entities import audit_entity, simulate_rgba


def make_ent(cls: str, pairs: list[tuple[str, str]]) -> dict:
    """按给定键序构造 BSP 实体字典（键统一小写并保留 __order__）。"""
    ent = {'classname': cls, '__order__': []}
    for key, value in pairs:
        kl = key.lower()
        ent[kl] = str(value)
        ent['__order__'].append(kl)
    return ent


def has_msg(messages: list[str], needle: str) -> bool:
    """判断消息列表中是否有包含指定子串的条目。"""
    return any(needle in m for m in messages)


class TestSimulateRgba(unittest.TestCase):
    """键序模拟：rendercolor 3 分量后置 renderamt 才安全。"""

    def test_three_comp_then_renderamt_is_safe(self):
        ent = make_ent('func_precipitation', [('rendercolor', '180 200 230'), ('renderamt', '140')])
        rgba, comp, _ = simulate_rgba(ent)
        self.assertEqual(comp, 3)
        self.assertEqual(rgba[3], 140)

    def test_renderamt_before_three_comp_clears_alpha(self):
        ent = make_ent('func_precipitation', [('renderamt', '140'), ('rendercolor', '180 200 230')])
        rgba, comp, _ = simulate_rgba(ent)
        self.assertEqual(comp, 3)
        self.assertEqual(rgba[3], 0)

    def test_renderamt_byte_truncation(self):
        ent = make_ent('func_precipitation', [('rendercolor', '180 200 230 0'), ('renderamt', '256')])
        rgba, _, _ = simulate_rgba(ent)
        self.assertEqual(rgba[3], 0)  # 256 截成 byte 0


class TestDoorsAndSun(unittest.TestCase):
    """规则 1：prop_door_rotating 基类并入 + env_sun/门混合类检查。"""

    def test_prop_door_rotating_three_comp_info(self):
        ent = make_ent('prop_door_rotating', [('rendercolor', '255 255 255')])
        e, w, i = audit_entity(ent)
        self.assertEqual(e, [])
        self.assertEqual(w, [])
        self.assertTrue(has_msg(i, 'Normal 模式 3 分量色'))

    def test_prop_door_rotating_blend_alpha_zero_error(self):
        ent = make_ent('prop_door_rotating', [('rendercolor', '255 255 255 0'), ('renderamt', '0'), ('rendermode', '5')])
        e, w, i = audit_entity(ent)
        self.assertTrue(has_msg(e, '完全透明不可见'))
        self.assertTrue(has_msg(w, 'rendermode=5'))

    def test_prop_door_rotating_renderamt_warning(self):
        ent = make_ent('prop_door_rotating', [('rendercolor', '255 255 255 128'), ('renderamt', '128')])
        e, w, i = audit_entity(ent)
        self.assertEqual(e, [])
        self.assertTrue(has_msg(w, '带 renderamt'))

    def test_checkpoint_door_three_comp_still_info(self):
        ent = make_ent('prop_door_rotating_checkpoint', [('rendercolor', '255 255 255')])
        e, w, i = audit_entity(ent)
        self.assertEqual(e, [])
        self.assertEqual(w, [])
        self.assertTrue(has_msg(i, 'Normal 模式 3 分量色'))

    def test_env_sun_three_comp_info(self):
        ent = make_ent('env_sun', [('rendercolor', '255 214 166')])
        e, w, i = audit_entity(ent)
        self.assertEqual(e, [])
        self.assertEqual(w, [])
        self.assertTrue(has_msg(i, '只读 RGB'))

    def test_env_sun_blend_zero_error_and_renderamt_warning(self):
        ent = make_ent('env_sun', [('rendercolor', '255 214 166 0'), ('renderamt', '0'), ('rendermode', '2')])
        e, w, i = audit_entity(ent)
        self.assertTrue(has_msg(e, 'env_sun 混合模式 rm=2 且 alpha=0'))
        self.assertTrue(has_msg(w, '带 renderamt'))
        self.assertTrue(has_msg(w, 'rendermode=2'))


class TestPrecipitationTypes(unittest.TestCase):
    """规则 2/3/5：preciptype 分型、byte 密度、RUNTIME 提示。"""

    def test_rain_full_comp_outputs_runtime_and_byte_density(self):
        ent = make_ent('func_precipitation', [
            ('rendercolor', '180 200 230 140'), ('renderamt', '140'), ('preciptype', '0')])
        e, w, i = audit_entity(ent)
        self.assertEqual(e, [])
        self.assertEqual(w, [])
        self.assertTrue(has_msg(i, 'renderamt(byte)=140>100'))
        self.assertTrue(has_msg(i, '密度 1.40'))
        self.assertTrue(has_msg(i, 'RUNTIME:'))

    def test_renderamt_255_reports_byte_density_2_55(self):
        ent = make_ent('func_precipitation', [
            ('rendercolor', '180 200 230 255'), ('renderamt', '255'), ('preciptype', '0')])
        e, w, i = audit_entity(ent)
        self.assertEqual(e, [])
        self.assertTrue(has_msg(i, 'renderamt(byte)=255>100'))
        self.assertTrue(has_msg(i, '密度 2.55'))

    def test_renderamt_256_wraps_to_zero_error(self):
        ent = make_ent('func_precipitation', [
            ('rendercolor', '180 200 230 0'), ('renderamt', '256'), ('preciptype', '0')])
        e, w, i = audit_entity(ent)
        self.assertTrue(has_msg(e, '最终 alpha=0'))
        self.assertTrue(has_msg(w, '原值 256 超出 byte，按 0 截断'))

    def test_preciptype_9_is_off_by_one_warning(self):
        ent = make_ent('func_precipitation', [
            ('rendercolor', '180 200 230 140'), ('renderamt', '140'), ('preciptype', '9')])
        e, w, i = audit_entity(ent)
        self.assertEqual(e, [])
        self.assertTrue(has_msg(w, 'off-by-one 特例'))
        self.assertFalse(has_msg(i, 'RUNTIME:'))

    def test_preciptype_out_of_range_other_warning(self):
        ent = make_ent('func_precipitation', [
            ('rendercolor', '180 200 230 140'), ('renderamt', '140'), ('preciptype', '10')])
        e, w, i = audit_entity(ent)
        self.assertEqual(e, [])
        self.assertTrue(has_msg(w, 'preciptype=10 超出 0..8'))

    def test_preciptype_3_snowfall_info_reads_rgb(self):
        ent = make_ent('func_precipitation', [
            ('rendercolor', '255 255 255 90'), ('renderamt', '90'), ('preciptype', '3'),
            ('minSpeed', '40'), ('maxSpeed', '80')])
        e, w, i = audit_entity(ent)
        self.assertEqual(e, [])
        self.assertEqual(w, [])
        self.assertTrue(has_msg(i, 'Snowfall'))
        self.assertTrue(has_msg(i, '唯一读取 rendercolor RGB'))
        self.assertFalse(has_msg(i, 'RUNTIME:'))

    def test_preciptype_6_particle_info_and_speed_warning(self):
        ent = make_ent('func_precipitation', [
            ('rendercolor', '47 47 47 120'), ('renderamt', '120'), ('preciptype', '6'),
            ('minSpeed', '40')])
        e, w, i = audit_entity(ent)
        self.assertEqual(e, [])
        self.assertTrue(has_msg(i, '粒子型'))
        self.assertTrue(has_msg(w, 'minspeed 仅 Snowfall'))

    def test_invalid_density_and_three_comp_warnings_unchanged(self):
        ent = make_ent('func_precipitation', [
            ('rendercolor', '180 200 230'), ('renderamt', '140'), ('density', '60')])
        e, w, i = audit_entity(ent)
        self.assertEqual(e, [])
        self.assertTrue(has_msg(w, '无效键 density'))
        self.assertTrue(has_msg(w, 'rendercolor 3 分量'))


class TestUnclassified(unittest.TestCase):
    """规则 4：未归类混合模式 alpha=0 升级 error，常见渲染类白名单降级 info。"""

    def test_unclassified_blend_zero_error(self):
        ent = make_ent('logic_relay', [
            ('rendercolor', '255 255 255 0'), ('renderamt', '0'), ('rendermode', '5')])
        e, w, i = audit_entity(ent)
        self.assertTrue(has_msg(e, '未归类 logic_relay 混合模式 rm=5 且 alpha=0'))

    def test_unclassified_normal_warning(self):
        ent = make_ent('logic_relay', [
            ('rendercolor', '255 255 255 200'), ('renderamt', '200')])
        e, w, i = audit_entity(ent)
        self.assertEqual(e, [])
        self.assertTrue(has_msg(w, '未归类的渲染色实体 logic_relay'))

    def test_whitelist_downgrades_to_info(self):
        ent = make_ent('prop_dynamic', [
            ('rendercolor', '255 255 255 200'), ('renderamt', '200'), ('rendermode', '5')])
        e, w, i = audit_entity(ent)
        self.assertEqual(e, [])
        self.assertEqual(w, [])
        self.assertTrue(has_msg(i, '白名单降级 info'))

    def test_whitelist_still_errors_when_blend_alpha_zero(self):
        ent = make_ent('env_fog_controller', [
            ('rendercolor', '255 255 255 0'), ('renderamt', '0'), ('rendermode', '2')])
        e, w, i = audit_entity(ent)
        self.assertTrue(has_msg(e, '未归类 env_fog_controller 混合模式 rm=2 且 alpha=0'))


class TestSpriteRegression(unittest.TestCase):
    """原有 env_sprite 规则回归：4 分量一致 + rm=5 effA 检查。"""

    def test_sprite_rm5_ok(self):
        ent = make_ent('env_sprite', [
            ('rendercolor', '255 180 120 64'), ('renderamt', '64'), ('rendermode', '5')])
        e, w, i = audit_entity(ent)
        self.assertEqual(e, [])
        self.assertEqual(w, [])  # effA=16 不低于 16 阈值

    def test_sprite_rm5_low_eff_warning(self):
        ent = make_ent('env_sprite', [
            ('rendercolor', '255 180 120 32'), ('renderamt', '32'), ('rendermode', '5')])
        e, w, i = audit_entity(ent)
        self.assertEqual(e, [])
        self.assertTrue(has_msg(w, '有效 alpha 过低'))


if __name__ == '__main__':
    unittest.main(verbosity=2)
