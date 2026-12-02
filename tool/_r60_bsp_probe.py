from srctools.bsp import BSP
b=BSP('maps/wheat_c1.bsp')
for e,m in b.bmodels.items():
 if e["classname"]=="worldspawn":
  print(type(m),repr(m)[:1500]); print([x for x in dir(m) if not x.startswith('_')])
  for a in ("min","max","mins","maxs","origin"): 
   try: print(a,getattr(m,a))
   except Exception as ex: print(a,ex)
  break
