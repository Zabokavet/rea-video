from engine import *
from hand_lib import *

TITLE = 'Video 4 - Seneca'
OUTDIR = os.path.join(ROOT, "out_handpen")
HOOK = "IT'S ONLY IN YOUR HEAD"
NARRATION = """Seneca wrote this nearly two thousand years ago: we suffer more often in
imagination than in reality. Look at your own life. The conversation you
rehearsed a hundred times — it lasted two minutes. The disaster you prepared
for — it never came. Your mind is a theatre that plays tragedies that never
open. Here is the Stoic rule: suffer the thing once, when it is real — not a
hundred times before it arrives. Ask one question: is this happening now, or
only in my head? Most of your pain lives in the second one. Close the theatre."""
TTS_FIX = {}
POST = {'title': 'Seneca: You Suffer More in Your Head Than in Reality', 'description': '"We suffer more often in imagination than in reality." Seneca\'s rule for anxiety: suffer the thing once, when it is real — not a hundred times before it arrives. #Seneca #Stoicism #Overthinking #TheSilentCode', 'caption': 'Seneca: You Suffer More in Your Head Than in Reality 🎭 #Seneca #Stoicism #Overthinking #TheSilentCode', 'pinned': 'What is the thing your mind keeps rehearsing that never actually happened? 👇', 'playlist': 'Stoic Discipline & Quiet Power'}
GAP = 0.6
MUSIC = dict(kind="pad+piano", root=98.0, prog=[0, -4, 3, -2], qual=["m", "M", "M", "M"], bar=8, step=1.0, pat=[0, 2, 1, 3], vol=0.08)
BEATS = make_beats(NARRATION, TTS_FIX)


class Style(HandPen):
    pass
