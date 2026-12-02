from srctools.vtf import VTF
with open("references/r60_materials/wheatfield01.vtf","rb") as f:
 vtf=VTF.read(f)
fr=vtf.get(mipmap=0)
print(type(fr),dir(fr))
for a in dir(fr):
 if not a.startswith("_"):
  try: print(a,repr(getattr(fr,a))[:200])
  except Exception as e: print(a,e)
