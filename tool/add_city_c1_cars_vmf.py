# 给 skyscraper_c1.vmf 追加两台纯视觉废弃车（prop_dynamic，solid=0）。
# 目的：补主广场中景密度，不挡路线、不改碰撞几何、不触发 vbsp 重算。
# 重复运行保护：检测到同名 targetname 就直接退出，不重复插入。
import os
import shutil

from srctools import vmf

WS = r'C:\Users\<user>\Documents\agent-workspace\default-workspace'
VMF_PATH = os.path.join(WS, 'maps', 'campaign', 'skyscraper_c1.vmf')
BACKUP_DIR = os.path.join(WS, 'maps', 'campaign', '_city_car_install_backup_20261122')
BACKUP_PATH = os.path.join(BACKUP_DIR, 'skyscraper_c1.before-cars.vmf')

# 两台车都用游戏里已经存在的模型，避免新增 VPK 资源。
CARS = [
    {
        'id': '18466',
        'targetname': 'c1_abandoned_taxi',
        'model': 'models/props_vehicles/taxi_city.mdl',
        'origin': '-1900 -1900 579',
        'angles': '0 58 0',
    },
    {
        'id': '18467',
        'targetname': 'c1_abandoned_sedan',
        'model': 'models/props_vehicles/cara_95sedan_wrecked.mdl',
        'origin': '2000 1800 575',
        'angles': '0 225 0',
    },
]

if not os.path.exists(VMF_PATH):
    raise SystemExit('找不到 VMF：' + VMF_PATH)

# 先解析一遍，确认文件本身可读，并检查是否已经加过。
doc = vmf.VMF.parse(VMF_PATH)
existing = {ent.get('targetname', '') for ent in doc.entities}
for car in CARS:
    if car['targetname'] in existing:
        print('已存在，跳过：' + car['targetname'])
        raise SystemExit(0)

os.makedirs(BACKUP_DIR, exist_ok=True)
if not os.path.exists(BACKUP_PATH):
    shutil.copy2(VMF_PATH, BACKUP_PATH)
    print('备份 VMF -> ' + BACKUP_PATH)


def make_block(car):
    """生成一个 Hammer 可读的 entity 文本块，字段顺序与现有 prop_dynamic 一致。"""
    keys = [
        ('id', car['id']),
        ('classname', 'prop_dynamic'),
        ('targetname', car['targetname']),
        ('model', car['model']),
        ('origin', car['origin']),
        ('angles', car['angles']),
        ('modelscale', '1.0'),
        ('solid', '0'),
        ('skin', '0'),
        ('fademaxdist', '2000'),
    ]
    lines = ['entity', '{']
    for key, value in keys:
        lines.append('\t"%s" "%s"' % (key, value))
    lines.append('}')
    return '\n'.join(lines)


text = open(VMF_PATH, 'r', encoding='utf-8').read()
if '\ncameras\n{' not in text:
    raise SystemExit('VMF 结构异常：找不到 cameras 块')

block = '\n'.join(make_block(car) for car in CARS)
# 插在 cameras 之前、最后一个 entity 之后，保持 Hammer 的顶层块顺序。
text = text.replace('\ncameras\n{', '\n' + block + '\ncameras\n{', 1)
open(VMF_PATH, 'w', encoding='utf-8', newline='').write(text)

# 重新解析验证：实体数 +2，字段和落点都能读出来。
new_doc = vmf.VMF.parse(VMF_PATH)
cars = [e for e in new_doc.entities if e.get('targetname', '').startswith('c1_abandoned')]
print('VMF 实体数：%d -> %d' % (len(doc.entities), len(new_doc.entities)))
for ent in cars:
    print(ent.get('targetname', ''), ent.get('origin', ''), ent.get('angles', ''))
