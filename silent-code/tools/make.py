"""usage: make.py N WORKDIR still t1 t2 ... | make.py N WORKDIR chunk a b out.mp4"""
import sys, json, os
sys.path.insert(0, os.path.dirname(__file__))
from engine import Video
from videos import WORLDS
n = int(sys.argv[1]); D = sys.argv[2]
pack = json.load(open(os.path.join(os.path.dirname(__file__), "..", "pack.json")))[n - 1]
Wc, specs = WORLDS[n]
v = Video(D, pack, Wc(), specs, pack["end"], pack["hook"])
if sys.argv[3] == "still":
    for t in sys.argv[4:]: v.frame(int(float(t) * 30)).save(f"{D}/still_{t}.png")
elif sys.argv[3] == "info":
    for a, b, sp, item, sent in v.scenes: print(f"{a:5.1f}-{b:5.1f} {b-a:4.1f}s sent{sent} item{item} {sp}")
else:
    v.render(int(sys.argv[4]), int(sys.argv[5]), sys.argv[6])
