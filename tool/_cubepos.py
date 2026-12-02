import re, pathlib
for m,path in [('metro_c1','maps/campaign/metro_c1.vmf'),('metro_c2','maps/campaign/metro_c2.vmf'),('metro_c3','maps/campaign/metro_c3.vmf')]:
 t=pathlib.Path(path).read_text(encoding='utf-8',errors='ignore')
 print('\n',m)
 for b in re.findall(r'entity\s*\{[^{}]*\}',t,re.S):
  if '"classname" "env_cubemap"' in b:
   print(re.sub(r'\s+',' ',b)[:180])
