import importlib
from pathlib import Path
from common import load_words
from scripts_text import VIDEOS

MODS = {1: ("v1_reactive_abuse", "V1"), 2: ("v2_fake_apology", "V2"), 3: ("v3_no_contact", "V3"),
        4: ("v4_covert_narcissist", "V4"), 5: ("v5_special_day", "V5")}


def load(n, work):
    d = Path(work) / VIDEOS[n]["slug"]
    m, c = MODS[n]
    return getattr(importlib.import_module(m), c)(d, load_words(d))
