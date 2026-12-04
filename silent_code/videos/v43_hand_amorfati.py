from engine import *
from hand_lib import *

TITLE = 'Video 3 - Amor Fati'
OUTDIR = os.path.join(ROOT, "out_handpen")
HOOK = 'LOVE WHAT HAPPENED'
NARRATION = """The Stoics had two words for the strongest mindset on earth: amor fati.
Love your fate. Not accept it. Not survive it. Love it. The betrayal that
taught you who people are — love it. The failure that burned your plan down —
love it, it cleared the ground. The delay that felt like punishment — love it,
it was protection you could not see yet. Amor fati does not ask what happened
to make sense. It asks what you will make of what happened. The fire does not
care why the wood arrived. It just burns brighter. Be the fire."""
TTS_FIX = {'fati': 'fahtee', 'amor': 'ahmor', 'Amor': 'Ahmor'}
POST = {'title': 'Amor Fati: Love What Happened to You', 'description': 'Not accept it. Not survive it. Love it. Amor fati — the Stoic mindset that turns betrayal, failure and delay into fuel. #AmorFati #Stoicism #Mindset #TheSilentCode', 'caption': 'Amor Fati: Love What Happened to You 🔥 #AmorFati #Stoicism #Mindset #TheSilentCode', 'pinned': 'What happened to you that you can finally call fuel instead of a wound? 👇', 'playlist': 'Stoic Discipline & Quiet Power'}
MUSIC = dict(kind="pad+piano", root=98.0, prog=[0, -4, 3, -2], qual=["m", "M", "M", "M"], bar=8, step=1.0, pat=[0, 2, 1, 3], vol=0.08)
BEATS = make_beats(NARRATION, TTS_FIX)


class Style(HandPen):
    pass
