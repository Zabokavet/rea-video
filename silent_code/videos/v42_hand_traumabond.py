from engine import *
from hand_lib import *

TITLE = 'Video 2 - Trauma Bond'
OUTDIR = os.path.join(ROOT, "out_handpen")
HOOK = "YOU DON'T MISS THEM"
NARRATION = """Why do you miss the person who hurt you? It is not weakness. It is a trauma
bond. Here is how it is built: pain, then relief. Cruelty, then tenderness.
The same hand that wounds you becomes the only hand that comforts you — and
your heart learns to call that love. It is not love. It is a cycle. And cycles
are not broken by one more chance. They are broken by distance, by silence,
by time your heart calls cruelty and your future calls rescue. You do not
miss them. You miss the relief. There is a difference — and it will save you."""
TTS_FIX = {}
POST = {'title': 'Trauma Bond: Why You Miss the Person Who Hurt You', 'description': 'Missing them does not mean it was love. A trauma bond is built with pain, then relief — cruelty, then tenderness — until your heart calls the cycle love. Here is how it forms, and how it breaks. #TraumaBond #Narcissist #Healing #TheSilentCode', 'caption': 'Trauma Bond: Why You Miss the Person Who Hurt You 🪢 #TraumaBond #Narcissist #Healing #TheSilentCode', 'pinned': 'Did you miss them — or did you miss the relief? 👇', 'playlist': 'Respect & Boundaries'}
MUSIC = dict(kind="pad+piano", root=98.0, prog=[0, -4, 3, -2], qual=["m", "M", "M", "M"], bar=8, step=1.0, pat=[0, 2, 1, 3], vol=0.08)
BEATS = make_beats(NARRATION, TTS_FIX)


class Style(HandPen):
    pass
