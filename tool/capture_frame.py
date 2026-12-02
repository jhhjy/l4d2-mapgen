import sys
import time
import dxcam
from PIL import Image

left, top, right, bottom = map(int, sys.argv[1:5])
out = sys.argv[5]
cam = dxcam.create()
time.sleep(0.15)
img = cam.grab()
if img is None:
    raise SystemExit("dxcam returned None")
Image.fromarray(img).crop((left, top, right, bottom)).save(out)
