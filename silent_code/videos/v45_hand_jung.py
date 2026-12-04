from engine import *
from hand_lib import *

TITLE = 'Video 5 - Carl Jung Projection'
OUTDIR = os.path.join(ROOT, "out_handpen")
HOOK = 'THEY ACCUSE YOU OF WHAT THEY ARE'
NARRATION = """Carl Jung said: what you refuse to face in yourself, you will accuse others
of. It is called projection. Here are five signs it is happening to you.
One: they accuse you of the exact thing they are doing. Two: a small flaw in
you makes them explode. Three: when they describe you, they are describing
themselves. Four: they cannot name one thing they did wrong. Five: your calm
feels like an attack to them. Jung's warning was simple: their shadow is not
your weight. Do not carry it."""
TTS_FIX = {'Jung': 'Yoong', "Jung's": "Yoong's"}
POST = {'title': 'Carl Jung: 5 Signs Someone Is Projecting Onto You', 'description': 'What they accuse you of is usually what they are. Jung called it projection — here are the 5 signs. #CarlJung #Psychology #TheSilentCode', 'caption': 'Carl Jung: 5 Signs Someone Is Projecting Onto You 🪞 #CarlJung #Psychology #TheSilentCode', 'pinned': 'Has someone ever accused you of exactly what THEY were doing? 👇', 'playlist': 'Human Nature & Dark Psychology'}
GAP = 0.75
MUSIC = dict(kind="pad+piano", root=98.0, prog=[0, -4, 3, -2], qual=["m", "M", "M", "M"], bar=8, step=1.0, pat=[0, 2, 1, 3], vol=0.08)
BEATS = make_beats(NARRATION, TTS_FIX)


class Style(HandPen):
    pass
