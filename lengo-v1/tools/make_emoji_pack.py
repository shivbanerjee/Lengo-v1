"""
Lengo emoji pack generator — Black x Yellow(Gold) theme.
Run:  python tools/make_emoji_pack.py
Output: emoji_pack/<KEY>.png|gif (128x128) + emoji_pack/_preview.png
Bot start par scripts/upload_application_emojis.py ye files khud upload kar deta hai.
"""
import json, math, os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "emoji_pack"
S, OUTSZ = 512, 128
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
GOLD_T, GOLD_B = (255, 232, 130), (240, 160, 0)
FONT_CACHE = {}


def font(px):
    px = int(px)
    if px not in FONT_CACHE:
        try:
            FONT_CACHE[px] = ImageFont.truetype(FB, px)
        except Exception:
            FONT_CACHE[px] = ImageFont.load_default()
    return FONT_CACHE[px]


class Pen:
    def __init__(self, img, ox, k, s=1.0):
        self.d, self.ox, self.k, self.s = ImageDraw.Draw(img), ox, k, s

    def P(self, x, y):
        s = self.s
        return (self.ox + (50 + (x - 50) * s) * self.k, self.ox + (50 + (y - 50) * s) * self.k)

    def W(self, w):
        return max(1, int(w * self.k * self.s))

    def poly(self, pts, f=255):
        self.d.polygon([self.P(*p) for p in pts], fill=f)

    def ell(self, x0, y0, x1, y1, f=255, w=0):
        a, b = self.P(x0, y0), self.P(x1, y1)
        if w:
            self.d.ellipse([a, b], outline=f, width=self.W(w))
        else:
            self.d.ellipse([a, b], fill=f)

    def rr(self, x0, y0, x1, y1, r=6, f=255, w=0):
        a, b = self.P(x0, y0), self.P(x1, y1)
        rad = r * self.k * self.s
        if w:
            self.d.rounded_rectangle([a, b], radius=rad, outline=f, width=self.W(w))
        else:
            self.d.rounded_rectangle([a, b], radius=rad, fill=f)

    def line(self, pts, w=10, f=255):
        P = [self.P(*p) for p in pts]
        self.d.line(P, fill=f, width=self.W(w), joint="curve")
        r = self.W(w) / 2
        for x, y in (P[0], P[-1]):
            self.d.ellipse([x - r, y - r, x + r, y + r], fill=f)

    def arc(self, x0, y0, x1, y1, a0, a1, w=8, f=255):
        self.d.arc([self.P(x0, y0), self.P(x1, y1)], a0, a1, fill=f, width=self.W(w))

    def text(self, ch, size=70, cx=50, cy=50, f=255):
        x, y = self.P(cx, cy)
        self.d.text((x, y), ch, font=font(size * self.k * self.s), fill=f, anchor="mm")


# ───────────── drawers (unit box 0..100, white on black mask) ─────────────
def glyph(ch, size=74, dy=0):
    return lambda p, t=0: p.text(ch, size, 50, 50 + dy)


def check(p, t=0): p.line([(18, 54), (42, 76), (84, 26)], 14)
def cross(p, t=0): p.line([(24, 24), (76, 76)], 14); p.line([(76, 24), (24, 76)], 14)
def plus(p, t=0): p.line([(50, 20), (50, 80)], 14); p.line([(20, 50), (80, 50)], 14)
def minus(p, t=0): p.line([(20, 50), (80, 50)], 14)
def chev(p, t=0): p.line([(34, 16), (70, 50), (34, 84)], 16)
def dot(p, t=0): p.ell(26, 26, 74, 74)
def tri_r(p, t=0): p.poly([(26, 14), (26, 86), (86, 50)])
def tri_l(p, t=0): p.poly([(74, 14), (74, 86), (14, 50)])
def dtri_l(p, t=0): p.poly([(52, 18), (52, 82), (10, 50)]); p.poly([(90, 18), (90, 82), (48, 50)])
def dtri_r(p, t=0): p.poly([(48, 18), (48, 82), (90, 50)]); p.poly([(10, 18), (10, 82), (52, 50)])
def first(p, t=0): p.rr(10, 16, 22, 84, 3); p.poly([(88, 16), (88, 84), (30, 50)])
def last(p, t=0): p.rr(78, 16, 90, 84, 3); p.poly([(12, 16), (12, 84), (70, 50)])
def skip(p, t=0): p.rr(76, 18, 88, 82, 3); p.poly([(14, 18), (14, 82), (68, 50)])
def pause(p, t=0): p.rr(22, 16, 42, 84, 4); p.rr(58, 16, 78, 84, 4)
def stop(p, t=0): p.rr(20, 20, 80, 80, 8)
def play_circle(p, t=0): p.ell(6, 6, 94, 94, w=8); p.poly([(40, 30), (40, 70), (72, 50)])


def lock(p, t=0):
    p.ell(30, 8, 70, 60, w=10); p.rr(20, 44, 80, 90, 8)
    p.ell(44, 58, 56, 70, 0); p.rr(47, 64, 53, 80, 2, 0)


def unlock(p, t=0):
    p.ell(30, 6, 70, 58, w=10); p.d.rectangle([p.P(52, 26), p.P(72, 50)], fill=0)
    p.rr(20, 44, 80, 90, 8); p.ell(44, 58, 56, 70, 0); p.rr(47, 64, 53, 80, 2, 0)


def eye(p, t=0):
    p.ell(6, 28, 94, 72, w=8); p.ell(36, 36, 64, 64)


def eye_off(p, t=0):
    eye(p); p.line([(20, 86), (80, 14)], 17, 0); p.line([(20, 86), (80, 14)], 9)


def speaker(p, t=0, waves=True, muted=False):
    p.poly([(10, 38), (28, 38), (50, 16), (50, 84), (28, 62), (10, 62)])
    if waves:
        p.arc(40, 30, 72, 70, -50, 50, 7); p.arc(46, 16, 88, 84, -50, 50, 7)
    if muted:
        p.line([(62, 36), (88, 64)], 8); p.line([(88, 36), (62, 64)], 8)


def shield(p, t=0):
    p.poly([(50, 6), (88, 20), (88, 50), (50, 94), (12, 50), (12, 20)]); p.line([(32, 48), (46, 62), (70, 34)], 9, 0)


def shield_key(p, t=0):
    p.poly([(50, 6), (88, 20), (88, 50), (50, 94), (12, 50), (12, 20)])
    p.ell(41, 30, 59, 48, 0); p.poly([(46, 44), (54, 44), (57, 68), (43, 68)], 0)


def crown(p, t=0):
    p.poly([(10, 72), (8, 28), (30, 50), (50, 18), (70, 50), (92, 28), (90, 72)]); p.rr(10, 76, 90, 88, 4)
    p.ell(44, 44, 56, 56, 0)


def heart(p, t=0):
    p.ell(10, 16, 56, 62); p.ell(44, 16, 90, 62); p.poly([(13, 46), (87, 46), (50, 90)])


def star5(p, t=0, cx=50, cy=52, R=46, r=19):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5; rad = R if i % 2 == 0 else r
        pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    p.poly(pts)


def sparkle(p, cx, cy, r):
    q = r * .22
    p.poly([(cx, cy - r), (cx + q, cy - q), (cx + r, cy), (cx + q, cy + q), (cx, cy + r), (cx - q, cy + q), (cx - r, cy), (cx - q, cy - q)])


def spark(p, t=0): sparkle(p, 50, 50, 46)


def gear(p, t=0, rot=0):
    p.ell(22, 22, 78, 78)
    for i in range(8):
        a = math.radians(i * 45 + rot); c, s = math.cos(a), math.sin(a)
        pts = [(50 + 36 * c - 8 * s, 50 + 36 * s + 8 * c), (50 + 36 * c + 8 * s, 50 + 36 * s - 8 * c),
               (50 + 50 * c + 6 * s, 50 + 50 * s - 6 * c), (50 + 50 * c - 6 * s, 50 + 50 * s + 6 * c)]
        p.poly(pts)
    p.ell(38, 38, 62, 62, 0)


def reload_gear(p, t=0): gear(p, rot=t * 45)
def bolt(p, t=0): p.poly([(60, 6), (22, 54), (46, 54), (38, 94), (78, 42), (54, 42)])


def user(p, t=0):
    p.ell(32, 8, 68, 44); p.ell(14, 50, 86, 130); p.d.rectangle([p.P(0, 90), p.P(100, 130)], fill=0)


def users(p, t=0):
    p.ell(14, 12, 42, 40); p.ell(4, 48, 52, 110); p.d.rectangle([p.P(0, 86), p.P(100, 110)], fill=0)
    p.ell(56, 12, 84, 40); p.ell(48, 48, 96, 110)
    p.d.rectangle([p.P(0, 86), p.P(100, 110)], fill=0)
    p.ell(30, 22, 62, 54, 0); p.ell(34, 26, 58, 50)  # front overlap ring
    p.ell(22, 58, 74, 110); p.d.rectangle([p.P(0, 90), p.P(100, 110)], fill=0)


def bot(p, t=0):
    p.rr(16, 32, 84, 80, 12); p.line([(50, 32), (50, 16)], 6); p.ell(44, 8, 56, 20)
    p.ell(30, 46, 44, 60, 0); p.ell(56, 46, 70, 60, 0); p.rr(36, 66, 64, 71, 2, 0)
    p.rr(8, 46, 16, 64, 3); p.rr(84, 46, 92, 64, 3)


def clock(p, t=0):
    p.ell(8, 8, 92, 92, w=9); p.line([(50, 50), (50, 24)], 8); p.line([(50, 50), (68, 60)], 8)


def globe(p, t=0):
    p.ell(8, 8, 92, 92, w=7); p.ell(32, 8, 68, 92, w=6); p.line([(8, 50), (92, 50)], 6)
    p.arc(8, 24, 92, 76, 0, 180, 5); p.arc(8, 24, 92, 76, 180, 360, 5)


def calendar(p, t=0):
    p.rr(10, 20, 90, 90, 9, w=7); p.rr(10, 20, 90, 42, 9); p.rr(28, 8, 36, 30, 3); p.rr(64, 8, 72, 30, 3)
    for x in (24, 44, 64):
        for y in (52, 68):
            p.rr(x, y, x + 12, y + 10, 2)


def page(p, t=0):
    p.poly([(20, 6), (62, 6), (82, 26), (82, 94), (20, 94)]); p.poly([(62, 6), (62, 26), (82, 26)], 0)
    for y in (48, 62, 76):
        p.line([(32, y), (68, y)], 6, 0)


def lst(p, t=0):
    for y in (22, 50, 78):
        p.ell(10, y - 7, 24, y + 7); p.line([(36, y), (90, y)], 9)


def folder(p, t=0): p.poly([(8, 22), (38, 22), (48, 34), (92, 34), (92, 84), (8, 84)])


def chat(p, t=0):
    p.rr(8, 14, 92, 68, 16); p.poly([(26, 64), (26, 90), (52, 64)])
    for x in (30, 46, 62):
        p.ell(x, 36, x + 8, 44, 0)


def hashtag(p, t=0):
    p.line([(36, 16), (28, 84)], 9); p.line([(68, 16), (60, 84)], 9); p.line([(14, 36), (88, 36)], 9); p.line([(10, 64), (84, 64)], 9)


def trash(p, t=0):
    p.rr(12, 20, 88, 30, 3); p.rr(36, 8, 64, 22, 4); p.poly([(22, 36), (78, 36), (72, 92), (28, 92)])
    for x in (38, 50, 62):
        p.line([(x, 46), (x, 82)], 5, 0)


def link(p, t=0): p.rr(4, 34, 58, 66, 16, w=9); p.rr(42, 34, 96, 66, 16, w=9)


def tag(p, t=0):
    p.poly([(8, 50), (48, 10), (90, 10), (90, 52), (50, 92)]); p.ell(66, 22, 80, 36, 0)


def bars(p, t=0):
    p.rr(10, 52, 28, 90, 3); p.rr(40, 28, 58, 90, 3); p.rr(70, 8, 88, 90, 3)


def signal(p, t=0):
    for i, h in enumerate((22, 40, 58, 76)):
        p.rr(10 + i * 22, 90 - h, 26 + i * 22, 90, 3)


def terminal(p, t=0):
    p.rr(6, 14, 94, 86, 10, w=8); p.line([(22, 36), (40, 50), (22, 64)], 8); p.line([(48, 66), (72, 66)], 8)


def code(p, t=0): p.line([(32, 22), (8, 50), (32, 78)], 10); p.line([(68, 22), (92, 50), (68, 78)], 10); p.line([(56, 16), (44, 84)], 9)


def db(p, t=0):
    p.ell(18, 8, 82, 32); p.rr(18, 20, 82, 76, 0); p.ell(18, 64, 82, 90)
    p.arc(18, 28, 82, 52, 0, 180, 5, 0); p.arc(18, 46, 82, 70, 0, 180, 5, 0)


def cpu(p, t=0):
    p.rr(22, 22, 78, 78, 8)
    for v in (34, 50, 66):
        p.line([(v, 8), (v, 22)], 6); p.line([(v, 78), (v, 92)], 6); p.line([(8, v), (22, v)], 6); p.line([(78, v), (92, v)], 6)
    p.rr(38, 38, 62, 62, 3, 0)


def ram(p, t=0):
    p.rr(6, 26, 94, 70, 5)
    for x in (16, 34, 52, 70):
        p.rr(x, 36, x + 12, 54, 2, 0)
    for x in (14, 30, 46, 62, 78):
        p.rr(x, 70, x + 8, 84, 1)


def server(p, t=0):
    for y in (10, 38, 66):
        p.rr(10, y, 90, y + 24, 6); p.ell(20, y + 8, 28, y + 16, 0); p.line([(54, y + 12), (80, y + 12)], 5, 0)


def pencil(p, t=0):
    p.poly([(14, 86), (22, 60), (62, 20), (80, 38), (40, 78)]); p.poly([(68, 14), (74, 8), (92, 26), (86, 32)])


def image(p, t=0):
    p.rr(8, 14, 92, 86, 8, w=7); p.poly([(14, 78), (38, 46), (54, 66), (66, 52), (86, 78)]); p.ell(64, 24, 78, 38)


def ticket(p, t=0):
    p.rr(6, 26, 94, 74, 8); p.ell(-8, 38, 8, 62, 0); p.ell(92, 38, 108, 62, 0)
    for y in (32, 44, 56, 66):
        p.rr(62, y, 66, y + 6, 1, 0)


def gift(p, t=0):
    p.rr(14, 46, 86, 90, 4); p.rr(8, 32, 92, 48, 4); p.rr(45, 32, 55, 90, 0, 0)
    p.ell(24, 10, 48, 34, w=8); p.ell(52, 10, 76, 34, w=8)


def trophy(p, t=0):
    p.poly([(24, 10), (76, 10), (70, 48), (50, 64), (30, 48)]); p.ell(4, 16, 32, 44, w=7); p.ell(68, 16, 96, 44, w=7)
    p.rr(45, 62, 55, 78, 0); p.rr(28, 78, 72, 90, 4)


def rocket(p, t=0):
    p.ell(34, 6, 66, 78); p.poly([(34, 56), (14, 78), (36, 74)]); p.poly([(66, 56), (86, 78), (64, 74)])
    p.ell(42, 26, 58, 42, 0); p.poly([(40, 80), (60, 80), (50, 96)])


def hammer(p, t=0):
    p.rr(14, 10, 62, 34, 5); p.line([(40, 30), (78, 84)], 12)


def door_out(p, t=0):
    p.rr(8, 10, 50, 90, 4, w=8); p.line([(36, 50), (88, 50)], 9); p.line([(68, 30), (90, 50), (68, 70)], 9)


def door_in(p, t=0):
    p.rr(50, 10, 92, 90, 4, w=8); p.line([(12, 50), (64, 50)], 9); p.line([(44, 30), (66, 50), (44, 70)], 9)


def hourglass(p, t=0):
    p.poly([(20, 8), (80, 8), (54, 48), (80, 92), (20, 92), (46, 48)]); p.poly([(32, 18), (68, 18), (50, 40)], 0)
    p.poly([(34, 84), (66, 84), (50, 66)], 0); p.rr(14, 4, 86, 12, 3); p.rr(14, 88, 86, 96, 3)


def target(p, t=0):
    p.ell(8, 8, 92, 92, w=7); p.ell(28, 28, 72, 72, w=6); p.ell(44, 44, 56, 56)
    p.line([(50, 0), (50, 22)], 6); p.line([(50, 78), (50, 100)], 6); p.line([(0, 50), (22, 50)], 6); p.line([(78, 50), (100, 50)], 6)


def ban(p, t=0): p.ell(10, 10, 90, 90, w=11); p.line([(24, 76), (76, 24)], 11)


def envelope(p, t=0):
    p.rr(8, 22, 92, 78, 8, w=8); p.line([(14, 30), (50, 58), (86, 30)], 7)


def camera(p, t=0):
    p.rr(8, 28, 92, 82, 10); p.rr(30, 16, 56, 30, 4); p.ell(32, 40, 68, 76, 0); p.ell(40, 48, 60, 68)
    p.ell(74, 36, 84, 46, 0)


def mic(p, t=0):
    p.rr(36, 6, 64, 56, 14); p.arc(22, 30, 78, 76, 0, 180, 8); p.line([(50, 76), (50, 92)], 8); p.line([(34, 92), (66, 92)], 8)


def headphones(p, t=0):
    p.arc(12, 10, 88, 86, 180, 360, 9); p.rr(8, 48, 28, 84, 6); p.rr(72, 48, 92, 84, 6)


def funnel(p, t=0): p.poly([(8, 14), (92, 14), (60, 52), (60, 90), (40, 78), (40, 52)])


def smiley(p, t=0):
    p.ell(8, 8, 92, 92, w=8); p.ell(30, 34, 42, 48); p.ell(58, 34, 70, 48); p.arc(26, 30, 74, 74, 20, 160, 8)


def info(p, t=0):
    p.ell(8, 8, 92, 92, w=9); p.ell(44, 24, 56, 36); p.rr(44, 42, 56, 74, 3)


def warn(p, t=0):
    p.poly([(50, 8), (96, 88), (4, 88)]); p.rr(45, 34, 55, 62, 3, 0); p.ell(44, 68, 56, 80, 0)


def power(p, t=0): p.arc(14, 16, 86, 88, -60, 240, 10); p.line([(50, 8), (50, 50)], 10)


def magnifier(p, t=0): p.ell(10, 10, 66, 66, w=10); p.line([(58, 58), (90, 90)], 13)


def flask(p, t=0):
    p.poly([(38, 8), (62, 8), (62, 36), (90, 86), (10, 86), (38, 36)]); p.rr(32, 4, 68, 12, 3)
    p.poly([(26, 70), (74, 70), (80, 80), (20, 80)], 0)


def bug(p, t=0):
    p.ell(30, 24, 70, 90); p.ell(38, 8, 62, 30)
    for y in (40, 56, 72):
        p.line([(30, y), (10, y - 8)], 6); p.line([(70, y), (90, y - 8)], 6)
    p.line([(50, 34), (50, 84)], 5, 0)


def gem(p, t=0):
    p.poly([(24, 10), (76, 10), (96, 38), (50, 92), (4, 38)])
    p.line([(4, 38), (96, 38)], 5, 0); p.line([(34, 38), (50, 92)], 4, 0); p.line([(66, 38), (50, 92)], 4, 0)


def flag(p, t=0): p.line([(20, 8), (20, 94)], 9); p.poly([(24, 12), (88, 12), (70, 34), (88, 56), (24, 56)])


def swap(p, t=0):
    p.line([(10, 32), (84, 32)], 9); p.line([(66, 14), (88, 32), (66, 50)], 9)
    p.line([(90, 68), (16, 68)], 9); p.line([(34, 50), (12, 68), (34, 86)], 9)


def loop(p, t=0):
    p.arc(10, 14, 90, 86, 200, 340, 9); p.poly([(78, 10), (96, 34), (66, 34)])
    p.arc(10, 14, 90, 86, 20, 160, 9); p.poly([(22, 90), (4, 66), (34, 66)])


def shuffle(p, t=0):
    p.line([(8, 28), (34, 28), (66, 72), (88, 72)], 8); p.line([(8, 72), (34, 72), (66, 28), (88, 28)], 8)
    p.poly([(80, 56), (96, 72), (80, 88)]); p.poly([(80, 12), (96, 28), (80, 44)])


def popper(p, t=0, k=1.0):
    p.poly([(10, 92), (28, 40), (62, 74)]); p.line([(38, 36), (62, 12)], 6); p.line([(64, 56), (90, 44)], 6)
    sparkle(p, 72, 22, 14 * k); sparkle(p, 88, 62, 10 * k); sparkle(p, 44, 12, 9 * k)


def tadaa(p, t=0): popper(p, k=0.7 + 0.6 * abs(math.sin(t * math.pi * 2)))


def dice(p, t=0):
    p.rr(10, 10, 90, 90, 14, w=8)
    for x, y in ((28, 28), (66, 28), (47, 47), (28, 66), (66, 66)):
        p.ell(x - 1, y - 1, x + 11, y + 11)


def radar(p, t=0):
    p.ell(38, 38, 62, 62); p.arc(18, 18, 82, 82, -50, 50, 7); p.arc(18, 18, 82, 82, 130, 230, 7)
    p.arc(4, 4, 96, 96, -50, 50, 7); p.arc(4, 4, 96, 96, 130, 230, 7)


def hand(p, t=0):
    p.rr(26, 44, 78, 92, 14)
    for i, (x, h) in enumerate(((26, 14), (40, 6), (54, 8), (68, 16))):
        p.rr(x, h, x + 11, 56, 5)
    p.rr(6, 46, 24, 62, 7)


def text_ico(label, size=56):
    return lambda p, t=0: p.text(label, size, 50, 52)


def spinner(p, t=0):
    a = t * 360; p.arc(12, 12, 88, 88, a, a + 270, 14)


def dots_spin(p, t=0):
    for i in range(8):
        a = math.radians(i * 45 - 90); r = 5 + 5 * (((i - t * 8) % 8) / 8)
        p.ell(50 + 36 * math.cos(a) - r, 50 + 36 * math.sin(a) - r, 50 + 36 * math.cos(a) + r, 50 + 36 * math.sin(a) + r)


def eq(p, t=0):
    for i in range(5):
        h = 20 + 56 * abs(math.sin(t * math.pi * 2 + i * 1.1)); p.rr(10 + i * 17, 90 - h, 22 + i * 17, 90, 3)


def toggle_on(p, t=0): p.rr(6, 26, 94, 74, 24); p.ell(54, 32, 88, 68, 0)
def toggle_off(p, t=0): p.rr(6, 26, 94, 74, 24, w=8); p.ell(16, 36, 44, 64)
def moon(p, t=0): p.ell(14, 14, 86, 86); p.ell(34, 6, 100, 72, 0)
def ring(p, t=0): p.ell(14, 14, 86, 86, w=11)
def sword(p, t=0): p.line([(18, 82), (80, 20)], 11); p.line([(26, 50), (50, 74)], 10); p.poly([(78, 10), (92, 12), (90, 26), (72, 22)])
def radiation(p, t=0): glyph("☢", 84)(p)


# ───────────── key → (drawer, style, extra) ─────────────
def D(fn, style="badge", **kw): return (fn, style, kw)


SPK = lambda p, t=0: speaker(p)
SPK_M = lambda p, t=0: speaker(p, muted=True, waves=False)

ICONS = {
    "SUCCESS": D(check), "CONFIRM": D(check), "APPLY": D(check), "ACTIVATE": D(check), "CHECK_ICO": D(check),
    "ERROR": D(cross), "REMOVE": D(cross), "CLOSE": D(cross), "DENIED": D(ban), "BLOCK": D(ban),
    "ADD": D(plus), "ROLE_ADD": D(plus), "ROLE_REM": D(minus),
    "WARNING": D(warn, anim="blink"), "LOADING": D(spinner, anim="spin"), "LOADING_ALT": D(dots_spin, anim="spin"),
    "RELOAD": D(reload_gear, anim="spin"),
    "ONLINE": D(dot, "bare", anim="pulse"), "IDLE": D(moon, "bare"), "OFFLINE": D(ring, "bare", dim=True),
    "ENABLED": D(toggle_on), "LOAD": D(toggle_on), "DISABLED": D(toggle_off, dim=True), "UNLOAD": D(toggle_off, dim=True),
    "SHARD_OK": D(dot, "bare"), "SHARD_MID": D(dot, "bare", mid=True), "SHARD_BAD": D(ring, "bare", dim=True),
    "MODERATOR": D(sword), "TARGET": D(target), "SNIPE": D(target), "REASON": D(glyph("✎", 80)), "DM": D(envelope),
    "PROMPT": D(glyph("➤", 70)), "KICK": D(door_out), "LEAVE": D(door_out), "VM_KICK": D(door_out),
    "JOIN": D(door_in), "JOINED": D(door_in), "BAN": D(ban), "BAN_ICO": D(hammer), "VM_BAN": D(hammer),
    "MUTE": D(SPK_M), "VM_MUTE": D(SPK_M), "UNMUTE": D(SPK), "VM_UNMUTE": D(SPK),
    "LOCK": D(lock), "VM_LOCK": D(lock), "UNLOCK": D(unlock), "VM_UNLOCK": D(unlock),
    "HIDE": D(eye_off), "VM_HIDE": D(eye_off), "UNHIDE": D(eye), "VM_UNHIDE": D(eye), "PREVIEW": D(eye),
    "SLOW": D(hourglass), "NUKE": D(radiation), "CHANNEL": D(hashtag), "TEXT": D(hashtag), "PAGE": D(page),
    "ROLE": D(tag), "NAME": D(tag), "COLOUR": D(smiley), "COLOR": D(smiley),
    "PING": D(signal), "PONG": D(signal), "VM_BITRATE": D(signal), "SYSTEM": D(gear), "SETTINGS": D(gear),
    "UPTIME": D(clock), "CLOCK": D(clock), "TIMER": D(clock), "AFK": D(text_ico("Zz", 50)),
    "MEMORY": D(ram), "RAM": D(ram), "CPU": D(cpu), "LINK": D(link), "LINK_ICO": D(link), "INVITE": D(link), "INVITE_ICO": D(link),
    "INFO": D(info), "ARROW": D(chev, "bare"), "GREY_ARROW": D(chev, "bare", dim=True), "BLK_ARROW": D(chev, "bare", dark=True),
    "FIRST": D(first, "bare"), "PREV": D(tri_l, "bare"), "NEXT": D(tri_r, "bare"), "LAST": D(last, "bare"), "BACK": D(tri_l, "bare"),
    "DELETE": D(trash), "TRASH": D(trash), "MEMBERS": D(users), "USERS": D(users), "FRIENDS": D(users), "FAMILY": D(users), "VM_LIMIT": D(users),
    "HUMANS": D(user), "HUMAN": D(user), "USER": D(user), "PROFILE": D(user), "AUTHOR": D(user), "AVATAR": D(user),
    "BOTS": D(bot), "BOT_ICON": D(bot), "BOOST": D(rocket), "CROWN": D(crown), "ZCROWN": D(crown), "VIP": D(crown),
    "PREMIUM": D(crown), "OWNER": D(crown), "TROPHY": D(trophy), "STAR": D(star5), "EARLY": D(spark), "EFFECT": D(spark),
    "CALENDAR": D(calendar), "CREATED": D(calendar), "SERVER": D(server), "HOST": D(server),
    "GLOBE": D(globe), "GLOBAL": D(globe), "SUPPORT": D(globe), "SHIELD": D(shield), "SECURITY": D(shield_key),
    "AUTOMOD": D(shield), "MODERATION": D(shield), "STAFF": D(shield),
    "LIST": D(lst), "PLAN": D(lst), "QUEUE": D(lst), "LOG": D(page), "LYRICS": D(page), "EMOJI_ICO": D(smiley),
    "STICKER": D(smiley), "REACT": D(smiley), "REACTIONROLE": D(smiley), "ROLEPLAY": D(smiley),
    "VOICE": D(SPK), "STAGE": D(mic), "CATEGORY": D(folder), "ID": D(text_ico("ID", 52)),
    "PARTNERS": D(link), "PARTNER": D(link), "ZBAT": D(bolt), "SPONSOR": D(gem), "SPONSOR_BADGE": D(gem),
    "SNAP": D(camera), "GIFTBOX": D(gift), "GIFT": D(gift), "GIFT_NEW": D(gift), "GREET": D(hand), "WAVE": D(hand),
    "MUSIC": D(glyph("♫", 84)), "MUSIC_NOTE": D(glyph("♪", 84)), "MYMUSIC": D(eq, anim="eq"),
    "ZHEART": D(heart), "HEART": D(heart, anim="pulse"), "TICKET": D(ticket),
    "TADAA": D(tadaa, anim="spark"), "TADA": D(tadaa, anim="spark"),
    "PLAY": D(tri_r), "PAUSE": D(pause), "SKIP": D(skip), "NEXT_TRACK": D(skip), "BACKWARD": D(dtri_l), "STOP": D(stop),
    "LOOP": D(loop), "SHUFFLE": D(shuffle), "LIVE": D(radar, anim="pulse"), "YOUTUBE": D(play_circle), "AUTOPLAY": D(play_circle),
    "FILTER": D(funnel), "VM_RENAME": D(pencil), "EDIT_ICO": D(pencil), "VM_UNDEAFEN": D(headphones),
    "VM_TRANSFER": D(swap), "VM_CLAIM": D(flag), "REPLY": D(glyph("↩", 84)), "STATS": D(bars),
    "CODE": D(code), "TERMINAL": D(terminal), "COMMAND": D(terminal), "PYTHON": D(text_ico("Py", 54)),
    "DISCORD_ICO": D(chat), "MSG": D(chat), "DB": D(db), "SHUTDOWN": D(power), "DEV": D(glyph("⚒", 84)), "DEVELOPER": D(code),
    "TRACE": D(magnifier), "IMAGE": D(image), "BANNER": D(image), "TEST": D(flask), "FONT": D(text_ico("Aa", 56)),
    "SLOT": D(dice), "BUGHUNTER": D(bug), "DOT": D(dot, "bare"), "SHARD_OK_": None,
}
ICONS = {k: v for k, v in ICONS.items() if v}


# ───────────── rendering ─────────────
def vgrad(top, bot, size=S):
    g = Image.new("RGB", (1, size))
    for y in range(size):
        t = y / (size - 1); g.putpixel((0, y), tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3)))
    return g.resize((size, size))


def colorize(mask, top=GOLD_T, bot=GOLD_B, mult=1.0):
    g = vgrad(top, bot)
    if mult != 1.0:
        g = g.point(lambda v: int(v * mult))
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0)); img.paste(g, (0, 0), mask); return img


def render(key, t=0.0):
    fn, style, kw = ICONS[key]
    mask = Image.new("L", (S, S), 0)
    s = 1.0
    if kw.get("anim") == "pulse": s = 1 + 0.12 * math.sin(t * math.tau)
    if style == "badge":
        pen = Pen(mask, 128, 2.56, s)
    else:
        pen = Pen(mask, 36, 4.4, s)
    fn(pen, t)
    top, bot, mult = GOLD_T, GOLD_B, 1.0
    if kw.get("dim"): top, bot = (200, 160, 60), (130, 90, 10)
    if kw.get("mid"): top, bot = (240, 170, 20), (190, 110, 0)
    if kw.get("dark"): top, bot = (60, 48, 10), (30, 22, 0)
    if kw.get("anim") == "blink": mult = 0.55 + 0.45 * (0.5 + 0.5 * math.sin(t * math.tau))
    icon = colorize(mask, top, bot, mult)

    if style == "badge":
        out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        outer = Image.new("L", (S, S), 0); ImageDraw.Draw(outer).rounded_rectangle([12, 12, 500, 500], 124, fill=255)
        out.paste(vgrad((255, 214, 64), (140, 92, 0)), (0, 0), outer)
        inner = Image.new("L", (S, S), 0); ImageDraw.Draw(inner).rounded_rectangle([34, 34, 478, 478], 102, fill=255)
        out.paste(vgrad((30, 26, 10), (6, 6, 6)), (0, 0), inner)
        glow = mask.filter(ImageFilter.GaussianBlur(18)).point(lambda v: int(v * 0.35))
        out.paste(Image.new("RGBA", (S, S), (255, 190, 20, 255)), (0, 0), ImageChops.multiply(glow, inner))
        out.alpha_composite(icon)
    else:
        out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        edge = mask.filter(ImageFilter.MaxFilter(15)).filter(ImageFilter.GaussianBlur(2))
        out.paste(Image.new("RGBA", (S, S), (8, 8, 8, 255)), (0, 0), edge.point(lambda v: int(v * 0.9)))
        out.alpha_composite(icon)
    return out.resize((OUTSZ, OUTSZ), Image.LANCZOS)


def save_gif(frames, path, ms=70):
    ps = []
    for f in frames:
        a = f.split()[3]
        p = f.convert("RGB").quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        p.paste(255, a.point(lambda v: 255 if v < 110 else 0))
        ps.append(p)
    ps[0].save(path, save_all=True, append_images=ps[1:], duration=ms, loop=0, disposal=2, transparency=255, optimize=False)


def main():
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*"): old.unlink()
    defs = json.loads((ROOT / "emojis.json").read_text(encoding="utf-8"))
    keys = [k for k in defs if not k.startswith("_")]
    missing = [k for k in keys if k not in ICONS]
    if missing: print("NO ICON for:", missing)
    sheet_items = []
    for k in keys:
        if k not in ICONS: continue
        anim = ICONS[k][2].get("anim")
        if anim:
            n = 12
            frames = [render(k, i / n) for i in range(n)]
            save_gif(frames, OUT / f"{k}.gif", 80)
            sheet_items.append((k, frames[0]))
        else:
            im = render(k); im.save(OUT / f"{k}.png", optimize=True); sheet_items.append((k, im))
    # preview
    cols, cell = 14, 112
    rows = math.ceil(len(sheet_items) / cols)
    for name, bg in (("_preview_dark.png", (49, 51, 56)), ("_preview_light.png", (255, 255, 255))):
        sh = Image.new("RGB", (cols * cell, rows * (cell + 18)), bg)
        d = ImageDraw.Draw(sh)
        for i, (k, im) in enumerate(sheet_items):
            x, y = (i % cols) * cell, (i // cols) * (cell + 18)
            sh.paste(im.resize((96, 96), Image.LANCZOS), (x + 8, y + 2), im.resize((96, 96), Image.LANCZOS))
            d.text((x + 4, y + 100), k[:15], fill=(180, 180, 180) if bg[0] < 100 else (60, 60, 60), font=ImageFont.load_default())
        sh.save(OUT / name)
    print(f"Generated {len(sheet_items)} emojis -> {OUT}")


if __name__ == "__main__":
    main()
