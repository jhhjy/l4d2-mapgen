import re,collections
p=r"maps\_beauty_probe_wheat11_20261124\wheat_beauty11_20261124.vmf"
t=open(p,encoding="utf-8",errors="ignore").read()
for k,v in collections.Counter(re.findall(r'"model" "([^"]+)"',t)).most_common(8): print(v,k)
