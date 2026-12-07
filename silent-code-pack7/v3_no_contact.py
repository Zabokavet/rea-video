"""Video 3 — No Contact: the first 30 days. Skin: phone face-up on a wooden table, calendar pages flipping;
early the phone keeps lighting up, later it stays dark and the morning light warms."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from common import *

S = 1.5
BW, BH = int(W * S), int(H * S)
PCX, PCY, PW, PH = int(BW * 0.43), int(BH * 0.6), 640, 1320          # phone
SX0, SY0, SX1, SY1 = PCX - PW // 2 + 30, PCY - PH // 2 + 30, PCX + PW // 2 - 30, PCY + PH // 2 - 30
CCX, CCY, CWD, CHT = int(BW * 0.75), int(BH * 0.2), 520, 560          # calendar


class V3(Video):
    hook = "30 DAYS OF SILENCE"; hook_accent = ("SILENCE",); accent = GOLD; grain = 6.0

    def __init__(self, d, words):
        super().__init__(d, words)
        self.fs = {k: font("Montserrat.ttf", s, v) for k, s, v in
                   [("time", 170, "Light"), ("date", 40, "Medium"), ("app", 34, "SemiBold"), ("msg", 46, "Medium"),
                    ("call", 64, "SemiBold"), ("small", 34, "Regular")]}
        self.daynum = font("Anton-Regular.ttf", 300); self.dayl = font("Montserrat.ttf", 64, "Bold")
        self.base, self.window = self.art()
        self.phone_glow = glow_sprite(520, (90, 140, 255), core=0.01)
        ts = self.ts
        # calendar: list of (time, day)
        cal = [(0, 1)]
        def riffle(t, a, b, step=0.09):
            for k, dd in enumerate(range(a + 1, b + 1)):
                cal.append((t + k * step, dd))
        cal += [(ts("to three:"), 2), (ts("three:"), 3)]
        riffle(ts("Week one:") - 0.3, 3, 7, 0.1)
        riffle(ts("Day fourteen:") - 0.4, 7, 14, 0.07)
        riffle(ts("Day thirty:") - 0.9, 14, 30, 0.055)
        self.cal = cal
        self.cal_pages = {}
        # phone events: (t_on, t_off, kind, payload)
        ev = [(ts("A random text."), "msg", ("MESSAGES", "Unknown", "hey. you up?")),
              (ts("A fake emergency."), "msg", ("MESSAGES", "Unknown", "I need you. it's urgent. please call me")),
              (ts("'I left something"), "msg", ("MESSAGES", "Unknown", "I left something at your place.")),
              (ts("The calls come"), "call", ("Unknown number",)),
              (ts("unknown numbers."), "call", ("No Caller ID",)),
              (ts("A friend suddenly"), "msg", ("MESSAGES", "Sam", "hey... random question. how are you doing these days?"))]
        self.events = []; msgs = []
        for k, (t0, kind, p) in enumerate(ev):
            t1 = min(ev[k + 1][0] - 0.05, t0 + 3.4) if k + 1 < len(ev) else ts("That is not love.") + 1.2
            stack = msgs[-2:] if kind == "msg" and p[1] != "Sam" else []
            self.events.append((t0, t1, kind, self.screen(kind, p, stack)))
            if kind == "msg":
                msgs.append(p)
        self.t30 = ts("Day thirty:")
        self.t_free = ts("freedom")
        e = self.speech_end
        ph = (PCX, PCY - 160, BW * 0.56)
        calv = (CCX - 80, CCY + 260, BW * 0.5)
        wide = (BW / 2, BH * 0.5, BW * 0.98)
        self.cam = Camera([
            (0.0, wide, (BW / 2, BH * 0.48, BW * 0.86)),
            (ts("Days one"), calv, (CCX - 60, CCY + 280, BW * 0.44)),
            (ts("They are waiting"), (PCX, PCY, BW * 0.8), (PCX, PCY - 60, BW * 0.7)),
            (ts("Week one:"), calv, (CCX - 60, CCY + 280, BW * 0.45)),
            (ts("A random text.") - 0.15, ph, (PCX, PCY - 180, BW * 0.5)),
            (ts("Day fourteen:"), calv, (CCX - 60, CCY + 280, BW * 0.45)),
            (ts("The calls come") - 0.15, ph, (PCX + 10, PCY - 150, BW * 0.54)),
            (ts("That is not love."), (PCX + 60, PCY - 200, BW * 0.9), (PCX + 40, PCY - 220, BW * 0.8)),
            (ts("Day thirty:"), calv, (CCX - 70, CCY + 290, BW * 0.42)),
            (ts("The urge"), wide, (BW / 2, BH * 0.5, BW * 0.88)),
            (ts("And for the first"), (PCX, PCY - 40, BW * 0.7), (PCX, PCY - 80, BW * 0.6)),
            (ts("No contact is not"), (BW / 2, BH * 0.45, BW * 0.95), (BW * 0.55, BH * 0.42, BW * 0.75)),
        ], e)

    # ---------------------------------------------------------------- art
    def art(self):
        w, h = BW, BH
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        n = smooth_noise(w, h, 260, seed=31)
        fine = smooth_noise(w, h, 5, seed=32, octaves=2)
        planks = (np.floor(x / 410) % 2)
        g = np.sin(x * 0.045 + n * 5 + np.sin(y * 0.002 + planks) * 1.5 + planks * 2) * 0.5 + 0.5
        k = 0.62 + 0.25 * g + 0.18 * fine - 0.05 * planks
        a = np.array([118, 84, 52], np.float32)[None, None, :] * k[..., None]
        seam = (np.abs((x % 410) - 1) < 3)
        a[seam] *= 0.35
        img = to_img(a)
        d = ImageDraw.Draw(img)
        # shadows
        sh = Image.new("L", (w, h), 0); sd = ImageDraw.Draw(sh)
        sd.rounded_rectangle([PCX - PW / 2 + 25, PCY - PH / 2 + 40, PCX + PW / 2 + 35, PCY + PH / 2 + 50], 90, fill=210)
        sd.rectangle([CCX - CWD / 2 + 20, CCY - CHT / 2 + 40, CCX + CWD / 2 + 30, CCY + CHT / 2 + 50], fill=170)
        img = Image.composite(Image.new("RGB", (w, h), (12, 8, 5)), img, sh.filter(ImageFilter.GaussianBlur(26)))
        d = ImageDraw.Draw(img)
        # phone body
        d.rounded_rectangle([PCX - PW / 2, PCY - PH / 2, PCX + PW / 2, PCY + PH / 2], 92, fill=(14, 14, 16), outline=(70, 70, 76), width=6)
        d.rounded_rectangle([SX0, SY0, SX1, SY1], 66, fill=(6, 7, 9))
        d.rounded_rectangle([PCX - 70, SY0 + 26, PCX + 70, SY0 + 64], 19, fill=(0, 0, 0))
        # dark screen reflection
        refl = Image.new("L", (w, h), 0)
        ImageDraw.Draw(refl).polygon([(SX0, SY0 + 200), (SX0 + 260, SY0), (SX0 + 420, SY0), (SX0, SY0 + 520)], fill=26)
        mask = Image.new("L", (w, h), 0); ImageDraw.Draw(mask).rounded_rectangle([SX0, SY0, SX1, SY1], 66, fill=255)
        from PIL import ImageChops
        img = Image.composite(Image.new("RGB", (w, h), (120, 130, 150)), img, ImageChops.multiply(refl.filter(ImageFilter.GaussianBlur(20)), mask))
        # calendar stand (block under the pages)
        d = ImageDraw.Draw(img)
        d.rectangle([CCX - CWD / 2 - 10, CCY - CHT / 2 - 10, CCX + CWD / 2 + 10, CCY + CHT / 2 + 14], fill=(40, 38, 36))
        d.rectangle([CCX - CWD / 2 + 30, CCY - CHT / 2 - 30, CCX + CWD / 2 - 30, CCY - CHT / 2 + 20], fill=(30, 30, 32))
        for k in range(9):
            xx = CCX - CWD / 2 + 70 + k * (CWD - 140) / 8
            d.ellipse([xx - 10, CCY - CHT / 2 - 18, xx + 10, CCY - CHT / 2 + 8], fill=(150, 150, 155))
        # morning window light (separate layer, base coords): two slanted panes
        win = np.zeros((h, w), np.float32)
        lm = Image.new("L", (w, h), 0); ld = ImageDraw.Draw(lm)
        for ox in (0, 520):
            ld.polygon([(-200 + ox, h * 0.05), (260 + ox, h * 0.05), (980 + ox, h * 0.95), (520 + ox, h * 0.95)], fill=255)
        lm = lm.filter(ImageFilter.GaussianBlur(60))
        win = np.asarray(lm, np.float32) / 255 * 0.8 + radial(w, h, w * 0.3, h * 0.4, w * 1.2, h * 0.9, 1.3) * 0.35
        return img, Image.fromarray((np.clip(win, 0, 1) * 255).astype(np.uint8))

    def page(self, day):
        if day not in self.cal_pages:
            p = Image.new("RGBA", (CWD, CHT), (238, 234, 226, 255)); d = ImageDraw.Draw(p)
            d.rectangle([0, 0, CWD, 120], fill=(178, 34, 34, 255))
            tw = self.dayl.getlength("DAY"); d.text(((CWD - tw) / 2, 22), "DAY", font=self.dayl, fill=(255, 255, 255, 255))
            s = str(day); tw = self.daynum.getlength(s)
            d.text(((CWD - tw) / 2, 140), s, font=self.daynum, fill=(28, 28, 30, 255))
            d.line([(0, CHT - 2), (CWD, CHT - 2)], fill=(200, 196, 188, 255), width=4)
            self.cal_pages[day] = p
        return self.cal_pages[day]

    def screen(self, kind, p, stack):
        sw, sh = SX1 - SX0, SY1 - SY0
        im = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
        bg = np.zeros((sh, sw, 3), np.float32)
        yy = np.linspace(0, 1, sh)[:, None, None]
        bg[:] = np.array([16, 26, 60], np.float32) * (1 - yy) + np.array([50, 22, 70], np.float32) * yy
        bgi = Image.fromarray(bg.astype(np.uint8)).convert("RGBA")
        m = Image.new("L", (sw, sh), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, sw - 1, sh - 1], 66, fill=255)
        im.paste(bgi, (0, 0), m)
        d = ImageDraw.Draw(im)
        f = self.fs
        if kind == "msg":
            d.text(((sw - f["date"].getlength("Sunday, 2:47 AM")) / 2, 130), "Sunday, 2:47 AM", font=f["date"], fill=(230, 230, 240, 255))
            d.text(((sw - f["time"].getlength("2:47")) / 2, 170), "2:47", font=f["time"], fill=(240, 240, 248, 255))
            cards = stack + [p]
            y = 460
            for app, who, msg in cards:
                lines, cur = [], ""
                for wd in msg.split():
                    if f["msg"].getlength(cur + " " + wd) > sw - 120 and cur:
                        lines.append(cur); cur = wd
                    else:
                        cur = (cur + " " + wd).strip()
                lines.append(cur)
                hgt = 124 + 56 * len(lines)
                d.rounded_rectangle([24, y, sw - 24, y + hgt], 34, fill=(235, 235, 242, 215))
                d.rounded_rectangle([46, y + 22, 86, y + 62], 10, fill=(60, 200, 90, 255))
                d.text((100, y + 24), app, font=f["app"], fill=(70, 70, 80, 255))
                d.text((sw - 110, y + 24), "now", font=f["app"], fill=(110, 110, 120, 255))
                d.text((48, y + 66), who, font=f["msg"], fill=(15, 15, 20, 255))
                for li, ln in enumerate(lines):
                    d.text((48, y + 124 + li * 56 - 6), ln, font=f["msg"], fill=(40, 40, 48, 255))
                y += hgt + 18
        else:
            who = p[0]
            d.text(((sw - f["call"].getlength(who)) / 2, 260), who, font=f["call"], fill=(245, 245, 250, 255))
            d.text(((sw - f["small"].getlength("incoming call")) / 2, 350), "incoming call", font=f["small"], fill=(200, 200, 215, 255))
            d.ellipse([sw / 2 - 90, 520 - 90, sw / 2 + 90, 520 + 90], fill=(70, 70, 90, 255))
            d.text((sw / 2 - 28, 470), "?", font=f["call"], fill=(230, 230, 240, 255))
            for cx, col in ((140, (230, 60, 60, 255)), (sw - 140, (60, 200, 90, 255))):
                d.ellipse([cx - 64, sh - 260, cx + 64, sh - 132], fill=col)
        return im

    # ---------------------------------------------------------------- frame
    def scene(self, t, fi):
        (cx, cy, vw), _ = self.cam.at(t)
        on = [e for e in self.events if e[0] <= t < e[1]]
        buzz = 0
        if on:
            dt = t - on[0][0]
            if dt < 0.7 or (on[0][2] == "call" and (dt % 1.4) < 0.6):
                buzz = 5 * math.sin(t * 160)
        # calendar state
        past = [c for c in self.cal if c[0] <= t]
        cur_day, t_flip = past[-1][1], past[-1][0]
        prev_day = past[-2][1] if len(past) > 1 else None

        def dyn(im, x0, y0):
            # calendar
            pg = self.page(cur_day)
            px, py = CCX - CWD / 2 - x0, CCY - CHT / 2 - y0
            im.alpha_composite(pg, (int(px), int(py)))
            u = (t - t_flip) / 0.22
            if prev_day is not None and u < 1:
                old = self.page(prev_day)
                hh = max(int(CHT * (1 - ease(u))), 1)
                o = old.resize((CWD, hh))
                o = Image.blend(o, Image.new("RGBA", o.size, (60, 60, 60, 255)), 0.35 * ease(u))
                im.alpha_composite(o, (int(px), int(py)))
            # phone screen
            if on:
                t0, t1, kind, scr = on[0]
                a = min(1, (t - t0) / 0.12, (t1 - t) / 0.25)
                paste_center(im, self.phone_glow, PCX - x0 + buzz, PCY - y0, 0.45 * a)
                tmp = scr
                if a < 1:
                    tmp = scr.copy(); tmp.putalpha(scr.getchannel("A").point(lambda v: int(v * a)))
                im.alpha_composite(tmp, (int(SX0 - x0 + buzz), int(SY0 - y0)))
        img = view(self.base, cx, cy, vw, dyn)
        # grade: cold night -> warm morning after day thirty
        warm = ease((t - self.t30) / max(self.t_free - self.t30, 1))
        a = np.asarray(img, np.float32)
        night = np.array([0.42, 0.5, 0.72], np.float32); morn = np.array([0.8, 0.74, 0.66], np.float32)
        a = a * (night * (1 - warm) + morn * warm)
        if warm > 0:
            wl = np.asarray(view(self.window, cx, cy, vw), np.float32)[..., None] / 255
            a = a + a * wl * np.array([1.0, 0.72, 0.38], np.float32) * 0.9 * warm + wl * np.array([45, 30, 12], np.float32) * warm
        if on:   # phone light spills on everything a bit
            a = a * 1.0 + np.array([4, 8, 22], np.float32)
        return to_img(a)

    def audio(self):
        n = int(self.duration * SRA)
        bed = norm(a_lowpass(a_noise(self.duration, 51), 200)[:n], db(-36))
        # night drone that resolves into a warm major pad after day thirty
        tt = np.arange(n) / SRA
        warm = np.clip((tt - self.t30) / 4, 0, 1)
        dark = a_tone(self.duration, [49, 58.27, 73.4], [1, .6, .4], detune=0.3)[:n]
        bright = a_tone(self.duration, [130.8, 164.8, 196, 261.6], [.7, .5, .45, .25], detune=0.5)[:n]
        bed += dark * db(-33) * (1 - warm) + bright * db(-36) * warm
        for t0, t1, kind, _ in self.events:
            reps = [0.0] if kind == "msg" else [0.0, 1.4]
            for r in reps:
                if t0 + r > t1:
                    continue
                bz = a_tone(0.5, [170, 340], [1, .4]) * (0.5 + 0.5 * np.sign(np.sin(np.arange(int(0.5 * SRA)) / SRA * 2 * np.pi * 18)))
                a_put(bed, t0 + r, norm(a_lowpass(bz * a_env(len(bz), 0.01, 0.05), 900), db(-21)))
            if kind == "msg":
                ding = a_tone(0.4, [1318.5, 1975.5], [1, .4]) * np.exp(-np.arange(int(0.4 * SRA)) / SRA * 9)
                a_put(bed, t0 + 0.05, ding, db(-30))
        for tc, _ in self.cal[1:]:
            fl = a_bandpass(a_noise(0.08, int(tc * 100)), 1500, 6000) * a_env(int(0.08 * SRA), 0.003, 0.05)
            a_put(bed, tc, norm(fl, db(-30)))
        return bed
