from srctools import vpk, vtf
p=r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk"
v=vpk.VPK(p)
for name,out in [("materials/nature/rockwater.vtf",r"reports\walk_run\tex_rockwater.png"),("materials/nature/cavewallsa.vtf",r"reports\walk_run\tex_cavewallsa.png"),("materials/stone/stone_floor_05.vtf",r"reports\walk_run\tex_stone05.png")]:
    try:
        data=v[name].read()
        import io
        t=vtf.VTF.read(io.BytesIO(data))
        im=t.get().to_PIL()
        im.thumbnail((512,512))
        im.save(out)
        print("ok",name,t.width,t.height)
    except Exception as e: print("ERR",name,e)
