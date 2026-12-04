from engine import *
from hand_lib import *

TITLE = 'Video 1 - Love Bombing'
OUTDIR = os.path.join(ROOT, "out_handpen")
HOOK = "TOO PERFECT? IT'S A TRAP"
NARRATION = """Nobody warns you about the love that arrives too fast. The constant texts.
The gifts. You're perfect. I've never felt this. It feels like a fairytale —
because it is one. It is called love bombing, and it is not the beginning of
love. It is the hook. Real love grows. Love bombing floods — because a person
who floods you with feelings can later drain you with silence, and you will
chase the flood. Watch the speed. Love that is real in month three looks the
same in month one: steady. If it feels too perfect to be true, slow down.
Time is the test they cannot fake."""
TTS_FIX = {}
POST = {'title': 'Love Bombing: When "Perfect" Is the Trap', 'description': 'Constant texts, big gifts, "you\'re perfect" in week one — that is not love arriving, it is love bombing setting the hook. Learn the signs of love bombing and why real love never needs to rush. #LoveBombing #Narcissist #RedFlags #TheSilentCode', 'caption': 'Love Bombing: When "Perfect" Is the Trap 💣❤️ #LoveBombing #Narcissist #RedFlags #TheSilentCode', 'pinned': 'Have you ever been love bombed — and when did you realise it? 👇', 'playlist': 'Human Nature & Dark Psychology'}
MUSIC = dict(kind="pad+piano", root=98.0, prog=[0, -4, 3, -2], qual=["m", "M", "M", "M"], bar=8, step=1.0, pat=[0, 2, 1, 3], vol=0.08)
BEATS = make_beats(NARRATION, TTS_FIX)


class Style(HandPen):
    pass
