"""Contact sheet: one frame from the middle of every shot (plus end card). sheet.py N WORKDIR OUT.png"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
import video
n, D, out = int(sys.argv[1]), sys.argv[2], sys.argv[3]
v = video.load(n, D)
ts = [(sa + sb) / 2 for sa, sb, k, cam in v.shots] + [v.total - 0.5]
ims = [v.frame(int(t * video.FPS)).resize((270, 480)) for t in ts]
o = Image.new("RGB", (270 * len(ims), 480))
for i, im in enumerate(ims): o.paste(im, (i * 270, 0))
o.save(out); print(n, "shots", len(ts))
