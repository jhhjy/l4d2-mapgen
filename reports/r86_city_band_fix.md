# R86 城市楼底白横带归因与修正

## 一句话结论

楼底那条刺眼白横带**不是 `city_facade_office`，而是 `city_facade_concrete`**。R86 把这张混凝土底图压到 0.46，实测平均亮度 **33.2**；纯 addon 实拍里横带像素从 **119 级降到 80 级**，白贴纸感消失，变成有雨痕的水泥中灰。四包已重打并安装，源包与已装包 SHA256 全部一致。

## 归因过程

R85 曾按 BSP 射线和 `mat_crosshair` 把横带判给 `city_facade_office`，但 office 从 0.45 压到 0.28、甚至改成 Unlit 都不动横带，说明这个归因是错的。

R86 做了两组材质替换试验，每组都重打天空包再实拍：

| 试验 | 改动 | 实拍结果 | 结论 |
|---|---|---|---|
| A | `city_facade_office.vmt` 临时换 `UnlitGeneric` + `city_crosswalk` | 高楼上部、窗间墙变成横向条纹，楼底横带仍是白的 | office 控制上部立面，不控制底部横带 |
| B | `city_facade_concrete.vmt` 临时换 `UnlitGeneric` + `city_crosswalk` | 楼底横带变成深色横条，上部立面不变 | **横带真正绑定 `city_facade_concrete`** |

A 的截图是 `reports/r86_office_probe.png`，B 的截图是 `reports/r86_concrete_probe.png`。B 是这次修正的直接证据。

## 最终改动

`tool/make_r83_all.py` 新增 `city_facade_concrete` 分支：

```python
elif name == "city_facade_concrete":
    # R86：用 BSP 射线 + 换材质实拍确认，楼底那条刺眼白横带
    # 不是 city_facade_office，而是 city_facade_concrete；
    # 旧 lightmap 把中灰混凝土顶成纯白，这里压到 0.46 并补雨痕。
    img = ImageEnhance.Brightness(img).enhance(0.46)
    img = ImageEnhance.Contrast(img).enhance(1.05)
    img = gen.add_grime(img, 0.05, 9, 13)
```

生成日志 `reports/r86_make.log` 记录：

```
city_facade_concrete   base=33.2 n=yes
city_facade_office     base=9.5  n=yes
city_wall_brick        base=40.3 n=yes
```

office 和 concrete 的 VMT 都已恢复成正常的 `LightmappedGeneric`，测试用的 Unlit/crosswalk 没有留在正式包里。12 张门牌、59 个 coord2map 材质和 57 张法线仍是 R85 的正式版本，这轮只改 concrete 的底图与强度。

## 实拍验收

- `reports/r86_city_wall.png`：loose + addon 同时存在时的高位实拍。
- `reports/r86_vpk_city_final.png`：临时移走 loose `materials/coord2map` 后的纯 addon 复拍，确认 VPK 里就是新 concrete，不是又读了旧 loose。
- `reports/r86_band_compare.png`：R85/R86 横带局部对比，标注均为实测像素值。
- `reports/r86_city_compare.png`：两张整楼对比。

横带亮度实测（裁剪区域 x=600–1240、y=585–615，转灰度后取平均）：

| 版本 | 横带平均亮度 |
|---|---:|
| R85 | 119.0 |
| R86 | 80.0 |

## 四包与哈希

本轮四包全部重打，因为 `zz_theme_sky.vpk` 字母序最后加载，会覆盖三套战役包里的同名材质；只重打战役包会被旧天空包盖回去。

| 包 | 体积 | 条目 | SHA256 | 源/已装一致 |
|---|---:|---:|---|---|
| `island_campaign.vpk` | 89,899,943 B | 189 | `7F516EE67804B3CA691B73DAD57A14E4E1C6048D088736E7EA21E357C59ECFC2` | 是 |
| `wheat_campaign.vpk` | 107,593,966 B | 201 | `426C09389E8415A03AF3AE44E2BC7B30C3CA3C33FA552FE505F1CA9666D023D7` | 是 |
| `maze_campaign.vpk` | 91,635,087 B | 199 | `B547ED441DE9FEA0C5CF8194D7FF9A91D9E84117502F7DB8D337CFA80A8275A3` | 是 |
| `zz_theme_sky.vpk` | 87,261,453 B | 229 | `9CBA5FA254D8B126C5CF457D0AED1E169DA6F242EED51018B32A537E6670EFD3` | 是 |

校验记录在 `reports/r86_pack_hashes.txt`，重打日志在 `reports/r86_pack.log` 和 `reports/r86_sky_pack.log`。天空包本轮复制 178 个材质文件，保留 229 条目。

## 尚未闭环

1. **门牌 01–12 还没有逐张游戏内近拍**，目前只有材质级对比 `r85_door_plate_compare.png`。
2. **地铁地板彩虹仍未复现**；`metro_floor` 去/留 `$bumpmap` 无差异，倾向旧 HDR 编译产物，需要单独重烘 `metro_c1/c2/c3` 才能继续追。
3. **城市 c2/c3 没有逐张高位实拍**；concrete 是共享材质，理论上同步生效，但没有像 c1 这样单独验收。
