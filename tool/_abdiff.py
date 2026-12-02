from PIL import Image, ImageChops, ImageStat
import numpy as np
for tag in ['a','b']:
 base=np.asarray(Image.open(f'reports/walk_run/quality_c1_base_{tag}.png').convert('RGB')).astype(np.float32)
 new=np.asarray(Image.open(f'reports/walk_run/quality_c1_probe_{tag}.png').convert('RGB')).astype(np.float32)
 diff=np.abs(base-new)
 print(tag,'mean_abs',diff.mean(),'mean_base',base.mean(),'mean_new',new.mean(),'max',diff.max())
 # luminance
 lb=base.mean(2); ln=new.mean(2)
 print('  lum',lb.mean(),ln.mean(),'contrast',lb.std(),ln.std())
