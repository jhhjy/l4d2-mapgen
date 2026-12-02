from srctools.filesys import VPKFileSystem
from srctools.mdl import Model
fs=VPKFileSystem(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk")
paths=[
"models/props_debris/concrete_debris128pile001a.mdl",
"models/props_debris/concrete_debris128pile001b.mdl",
"models/props_debris/concrete_debris256barricade001a.mdl",
"models/props_debris/concrete_debris256pile001a.mdl",
"models/props_debris/concrete_chunk01c.mdl",
"models/props_debris/concrete_chunk02a.mdl",
"models/props_debris/concrete_chunk07a.mdl",
"models/props_debris/concrete_chunk09a.mdl",
"models/props_urban/guardrail001_128.mdl",
"models/props_urban/guardrail001_256.mdl",
"models/props_urban/guardrail001_512.mdl",
"models/props_vehicles/cara_95sedan_wrecked.mdl",
"models/props_vehicles/flatnose_truck_wrecked.mdl",
"models/props_foliage/old_tree01.mdl",
"models/props_foliage/wheat_field_s01.mdl",
"models/props_urban/telephone_pole001.mdl",
"models/props_fairgrounds/barn_truss_01.mdl",
"models/props_vehicles/tractor01.mdl",
"models/props/de_inferno/hay_bail_stack.mdl",
"models/props_de_prodigy/tirestack3.mdl",
]
for p in paths:
 try:
  m=Model(fs,fs[p])
  mn=m.hull_min; mx=m.hull_max
  print(f"{p}|min=({mn.x:.0f},{mn.y:.0f},{mn.z:.0f})|max=({mx.x:.0f},{mx.y:.0f},{mx.z:.0f})|dims=({mx.x-mn.x:.0f},{mx.y-mn.y:.0f},{mx.z-mn.z:.0f})|verts={m.total_verts}")
 except Exception as e:
  print("ERR",p,e)
