import re,glob,os
p=r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2"
for f in ['left4dead2\\bin\\server.dll','bin\\engine.dll','left4dead2\\bin\\client.dll']:
    fp=os.path.join(p,f)
    if not os.path.exists(fp): continue
    b=open(fp,'rb').read()
    print('===',f,'===')
    for s in re.findall(rb'[\x20-\x7e]{4,}',b):
        t=s.decode('ascii','ignore')
        if 'sb_add' in t.lower() or ('bot' in t.lower() and len(t)<80):
            print(t)
