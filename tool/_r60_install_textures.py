from pathlib import Path
import shutil
ROOT=Path.cwd()
# 备份第58/59轮地面贴图
src=ROOT/"tool/generated/materials/wheat/ground_drygrass.vtf"
bak=ROOT/"tool/generated/materials/wheat/ground_drygrass.vtf.bak-r59"
if not bak.exists(): shutil.copy2(src,bak)
shutil.copy2(ROOT/"tool/generated/r60/C_s060_b110/materials/wheat/ground_drygrass.vtf",src)
print("ground updated",src.stat().st_size)
# 生成 assets 覆盖用 VMT/VTF
out=ROOT/"tool/generated/r60/assets/materials/models/props_foliage"; out.mkdir(parents=True,exist_ok=True)
orig=ROOT/"references/r60_materials/wheatfield01.vmt"
text=orig.read_text(encoding="utf-8",errors="ignore")
text=text.replace('$color2 "[1.12 1.06 0.86]"','$color2 "[1.15 1.12 1.03]"')
if '$color2 "[1.15 1.12 1.03]"' not in text: raise SystemExit("VMT color2 未替换")
(out/"wheatfield01.vmt").write_text(text,encoding="utf-8")
shutil.copy2(ROOT/"tool/generated/r60/C_s060_b110/materials/models/props_foliage/wheatfield01.vtf",out/"wheatfield01.vtf")
print("vmt", (out/"wheatfield01.vmt").stat().st_size, "vtf",(out/"wheatfield01.vtf").stat().st_size)
print((out/"wheatfield01.vmt").read_text(encoding="utf-8"))
