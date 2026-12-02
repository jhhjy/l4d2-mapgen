import re, collections
p=r"maps\_beauty_probe_wheat7_20261124\wheat_beauty7_20261124.vmf"
t=open(p,encoding="utf-8",errors="ignore").read()
c=collections.Counter(re.findall(r'"model" "([^"]+)"',t))
for k,v in c.most_common(30): print(v,k)
