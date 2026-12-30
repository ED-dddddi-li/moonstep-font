import math
from shapely.geometry import LineString, Point, Polygon, MultiPolygon, box
from shapely.ops import unary_union
from shapely import affinity
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString

W = 80
HW = W / 2
QS = 24

def arc_pts(cx, cy, rx, ry, a0, a1, n=None):
    # degrees, CCW if a1>a0, CW if a1<a0
    span = abs(a1 - a0)
    n = n or max(12, int(span / 3))
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]

def bez(p0, p1, p2, p3, n=48):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        out.append((u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))
    return out

def path(*segs):
    pts = []
    for s in segs:
        if pts and s and abs(pts[-1][0] - s[0][0]) < 1e-6 and abs(pts[-1][1] - s[0][1]) < 1e-6:
            pts.extend(s[1:])
        else:
            pts.extend(s)
    return pts

def stroke(pts, cap='round', join='round', w=W):
    ls = LineString(pts)
    return ls.buffer(w / 2, cap_style=cap, join_style=join, quad_segs=QS)

def ring(cx, cy, rx, ry, w=W):
    pts = arc_pts(cx, cy, rx, ry, 0, 360, 144)
    return stroke(pts + [pts[0]], w=w)

def dot(cx, cy, r=HW + 2):
    return Point(cx, cy).buffer(r, quad_segs=QS)

def U(*gs):
    return unary_union(list(gs))

def crescent(cx, cy, R, dx, r2):
    outer = Point(cx, cy).buffer(R, quad_segs=48)
    inner = Point(cx + dx, cy).buffer(r2, quad_segs=48)
    return outer.difference(inner)

G = {}   # name -> (geometry, lsb, rsb)
SB = 42

def add(name, geom, lsb=SB, rsb=SB):
    G[name] = (geom, lsb, rsb)

# ---------- vertical metrics ----------
# cap: skeleton 40..660 ; x: 40..480 ; asc: up to 720 ; desc: down to -160
CB, CT = 40, 660      # cap skeleton bottom/top
XB, XT = 40, 480      # x skeleton
AT = 720              # ascender skeleton top (ink 760)
DB = -160             # descender skeleton bottom (ink -200)

# ================= UPPERCASE =================
# H
add('H', U(stroke([(40, CB), (40, CT)]), stroke([(400, CB), (400, CT)]), stroke([(40, 350), (400, 350)])), 48, 48)
# I
add('I', stroke([(40, CB), (40, CT)]), 54, 54)
# L
add('L', U(stroke([(40, CB), (40, CT)]), stroke([(40, CB), (350, CB)], cap='flat')), 48, 28)
# E
add('E', U(stroke([(40, CB), (40, CT)]), stroke([(40, CT), (360, CT)], cap='flat'),
           stroke([(40, 360), (320, 360)], cap='flat'), stroke([(40, CB), (360, CB)], cap='flat')), 48, 36)
# F
add('F', U(stroke([(40, CB), (40, CT)]), stroke([(40, CT), (360, CT)], cap='flat'),
           stroke([(40, 360), (320, 360)], cap='flat')), 48, 28)
# T
add('T', U(stroke([(200, CB), (200, CT)]), stroke([(10, CT), (390, CT)], cap='flat')), 22, 22)
# N
add('N', U(stroke([(40, CB), (40, CT)]), stroke([(40, CT), (410, CB)]), stroke([(410, CB), (410, CT)])), 48, 48)
# M
add('M', U(stroke([(40, CB), (40, CT)]), stroke([(40, CT), (260, 120)]), stroke([(260, 120), (480, CT)]), stroke([(480, CT), (480, CB)])), 48, 48)
# V
add('V', stroke([(30, CT), (220, CB), (410, CT)]), 18, 18)
# W
add('W', stroke([(30, CT), (160, CB), (290, 560), (420, CB), (550, CT)]), 18, 18)
# A
add('A', U(stroke([(20, CB), (220, CT), (420, CB)]), stroke([(95, 230), (345, 230)], cap='flat')), 18, 18)
# X
add('X', U(stroke([(30, CB), (390, CT)]), stroke([(30, CT), (390, CB)])), 22, 22)
# Y
add('Y', U(stroke([(20, CT), (210, 330)]), stroke([(400, CT), (210, 330)]), stroke([(210, 330), (210, CB)])), 18, 18)
# K
add('K', U(stroke([(40, CB), (40, CT)]), stroke([(380, CT), (40, 300)]), stroke([(150, 390), (390, CB)])), 48, 28)
# Z
add('Z', U(stroke([(30, CT), (380, CT)], cap='flat'), stroke([(380, CT), (30, CB)]), stroke([(30, CB), (380, CB)], cap='flat')), 28, 28)
# O
add('O', ring(250, 350, 210, 310), 34, 34)
# C
add('C', stroke(arc_pts(250, 350, 210, 310, 48, 312)), 34, 28)
# G: clean geometric arc meeting the right vertical spur cleanly
g_arc = arc_pts(250, 350, 210, 310, 48, 355)
g_end = g_arc[-1]
add('G', U(stroke(g_arc),
           stroke([(460, 340), (460, CB)]),
           stroke([(275, 340), (460, 340)], cap='flat')), 34, 42)
# Q
add('Q', U(ring(250, 350, 210, 310), stroke([(330, 130), (470, -40)])), 34, 34)
# D
add('D', U(stroke([(40, CB), (40, CT)]), stroke([(40, CT), (190, CT)], cap='flat'), stroke([(40, CB), (190, CB)], cap='flat'),
           stroke(arc_pts(190, 350, 230, 310, -90, 90))), 48, 34)
# P
add('P', U(stroke([(40, CB), (40, CT)]), stroke([(40, CT), (180, CT)], cap='flat'), stroke([(40, 300), (180, 300)], cap='flat'),
           stroke(arc_pts(180, 480, 210, 180, -90, 90))), 48, 30)
# R
add('R', U(stroke([(40, CB), (40, CT)]), stroke([(40, CT), (180, CT)], cap='flat'), stroke([(40, 310), (180, 310)], cap='flat'),
           stroke(arc_pts(180, 485, 205, 175, -90, 90)), stroke([(190, 310), (400, CB)])), 48, 30)
# B
add('B', U(stroke([(40, CB), (40, CT)]),
           stroke([(40, CT), (170, CT)], cap='flat'), stroke(arc_pts(170, 510, 190, 150, -90, 90)), stroke([(170, 360), (40, 360)], cap='flat'),
           stroke([(40, CB), (180, CB)], cap='flat'), stroke(arc_pts(180, 200, 210, 160, -90, 90)), stroke([(180, 360), (40, 360)], cap='flat')), 48, 34)
# U
add('U', stroke(path([(40, CT), (40, 250)], arc_pts(230, 250, 190, 210, 180, 360), [(420, CT)])), 46, 46)
# J
add('J', stroke(path([(330, CT), (330, 220)], arc_pts(190, 220, 140, 180, 0, -180))), 26, 46)
# S: C1-continuous geometric monoline S-curve (no backtracking or spine kink)
S_pts = path(
    bez((355, 578), (325, 636), (275, 660), (215, 660)),
    bez((215, 660), (122, 660), (55, 604), (55, 520)),
    bez((55, 520), (55, 435), (130, 390), (215, 360)),
    bez((215, 360), (305, 328), (385, 285), (385, 200)),
    bez((385, 200), (385, 105), (310, 40), (210, 40)),
    bez((210, 40), (135, 40), (80, 74), (50, 130)),
)
add('S', stroke(S_pts), 34, 34)

# ================= LOWERCASE =================
add('o', ring(250, 260, 210, 220), 32, 32)
add('c', stroke(arc_pts(245, 260, 205, 220, 48, 312)), 32, 26)
# e: continuous path so crossbar meets right bowl cleanly at 0 deg (y=260), zero notch
e_pts = path([(40, 260), (450, 260)], arc_pts(245, 260, 205, 220, 0, 326))
add('e', stroke(e_pts, cap='round', join='round'), 32, 28)
# n
add('n', U(stroke([(40, XB), (40, XT)]), stroke(path([(40, 330)], arc_pts(210, 330, 170, 150, 180, 0), [(380, XB)]))), 42, 42)
# m
add('m', U(stroke([(40, XB), (40, XT)]),
           stroke(path([(40, 330)], arc_pts(185, 330, 145, 150, 180, 0), [(330, XB)])),
           stroke(path([(330, 330)], arc_pts(475, 330, 145, 150, 180, 0), [(620, XB)]))), 42, 42)
# h
add('h', U(stroke([(40, XB), (40, AT)]), stroke(path([(40, 330)], arc_pts(210, 330, 170, 150, 180, 0), [(380, XB)]))), 42, 42)
# u
add('u', U(stroke(path([(40, XT), (40, 190)], arc_pts(210, 190, 170, 150, 180, 360), [(380, XT)])), stroke([(380, XT), (380, XB)])), 42, 42)
# r
add('r', U(stroke([(40, XB), (40, XT)]), stroke(path([(40, 310)], arc_pts(190, 310, 150, 170, 180, 35)))), 42, 16)
# b
add('b', U(stroke([(40, XB), (40, AT)]), ring(240, 260, 200, 220)), 42, 32)
# d
add('d', U(ring(240, 260, 200, 220), stroke([(440, XB), (440, AT)])), 32, 42)
# p
add('p', U(stroke([(40, DB), (40, XT)]), ring(240, 260, 200, 220)), 42, 32)
# q
add('q', U(ring(240, 260, 200, 220), stroke([(440, DB), (440, XT)])), 32, 42)
# g single story
add('g', U(ring(240, 260, 200, 220), stroke(path([(440, XT), (440, -40)], arc_pts(260, -40, 180, 120, 0, -180)))), 32, 42)
# l
add('l', stroke([(40, XB), (40, AT)]), 48, 48)
# i
add('i', U(stroke([(40, XB), (40, XT)]), dot(40, 640)), 48, 48)
# j
add('j', U(stroke(path([(150, XT), (150, -60)], arc_pts(40, -60, 110, 100, 0, -180))), dot(150, 640)), 22, 36)
# t
add('t', U(stroke(path([(120, 680), (120, 170)], arc_pts(240, 170, 120, 130, 180, 300))), stroke([(20, XT), (250, XT)], cap='flat')), 20, 24)
# f
add('f', U(stroke(path([(110, CB), (110, 600)], arc_pts(230, 600, 120, 120, 180, 35))), stroke([(20, XT), (240, XT)], cap='flat')), 20, 16)
# k
add('k', U(stroke([(40, XB), (40, AT)]), stroke([(330, XT), (40, 200)]), stroke([(130, 280), (340, XB)])), 42, 26)
# s: C1-continuous geometric monoline s-curve
s_pts = path(
    bez((300, 418), (275, 462), (235, 480), (185, 480)),
    bez((185, 480), (108, 480), (55, 438), (55, 376)),
    bez((55, 376), (55, 314), (120, 289), (188, 265)),
    bez((188, 265), (260, 240), (325, 214), (325, 150)),
    bez((325, 150), (325, 84), (264, 40), (182, 40)),
    bez((182, 40), (120, 40), (75, 65), (48, 108)),
)
add('s', stroke(s_pts), 30, 30)
# v
add('v', stroke([(20, XT), (180, XB), (340, XT)]), 16, 16)
# w
add('w', stroke([(20, XT), (130, XB), (240, 400), (350, XB), (460, XT)]), 16, 16)
# x
add('x', U(stroke([(20, XB), (330, XT)]), stroke([(20, XT), (330, XB)])), 20, 20)
# y
add('y', U(stroke([(20, XT), (190, XB)]), stroke([(360, XT), (120, DB)])), 16, 16)
# z
add('z', U(stroke([(20, XT), (320, XT)], cap='flat'), stroke([(320, XT), (20, XB)]), stroke([(20, XB), (320, XB)], cap='flat')), 26, 26)

# lowercase a (double story), then tilt forward 8 degrees (deliberate quirk #1)
a_bowl = ring(200, 180, 160, 140)
a_stem = stroke([(360, XB), (360, XT)])
a_arch = stroke(path([(64, 392)], bez((64, 392), (80, 492), (300, 520), (360, 480))))
a_geom = U(a_bowl, a_stem, a_arch)
a_geom = affinity.rotate(a_geom, -8, origin=(210, 0))
a_geom = affinity.translate(a_geom, 0, -a_geom.bounds[1] - 8)
add('a', a_geom, 30, 34)

# ================= DIGITS =================
# 0 with crescent moon inside (deliberate quirk #2)
zero = ring(250, 350, 200, 310)
moon = crescent(235, 350, 118, 62, 104)
moon = affinity.rotate(moon, 25, origin=(235, 350))
add('zero', U(zero, moon), 34, 34)
# 1
add('one', U(stroke([(200, CB), (200, CT)]), stroke([(70, 540), (200, CT)]), stroke([(80, CB), (320, CB)], cap='flat')), 36, 36)
# 2
two_top = arc_pts(200, 500, 165, 160, 160, -30)
add('two', U(stroke(two_top + [(40, CB)]), stroke([(40, CB), (370, CB)], cap='flat')), 32, 32)
# 3: aligned mid junction at (190, 350)
three = path(arc_pts(190, 505, 155, 155, 145, -90), arc_pts(190, 195, 170, 155, 90, -145))
add('three', stroke(three), 32, 32)
# 4 (closed)
add('four', U(stroke([(300, 660), (40, 230), (400, 230)], cap='flat', join='mitre'), stroke([(300, 660), (300, 40)])), 24, 28)
# 5
five = U(stroke([(330, CT), (80, CT), (60, 380)], cap='flat'),
         stroke(path([(60, 380)], arc_pts(190, 215, 170, 175, 120, -140))))
add('five', five, 34, 34)
# 6: stem joins bowl tangentially at leftmost point (40, 210) with vertical tangent
six_bowl = ring(215, 210, 175, 170)
six_stem = stroke(bez((40, 210), (40, 490), (140, 660), (335, 660)))
add('six', U(six_bowl, six_stem), 34, 34)
# 7
add('seven', U(stroke([(30, CT), (370, CT)], cap='flat'), stroke([(370, CT), (140, CB)])), 28, 28)
# 8
add('eight', U(ring(210, 512, 150, 148), ring(210, 198, 172, 158)), 34, 34)
# 9: exact 180-deg rotation of 6 around vertical center y=350
nine = affinity.rotate(G['six'][0], 180, origin=(215, 350))
add('nine', nine, 34, 34)

# ================= PUNCTUATION =================
add('space', None, 0, 0)
add('period', dot(40, 42, 46), 44, 44)
add('comma', U(dot(46, 42, 46), stroke([(60, 20), (20, -120)], w=70)), 42, 42)
add('exclam', U(stroke([(40, 190), (40, CT)]), dot(40, 42, 46)), 52, 52)
q_arc = arc_pts(170, 510, 140, 150, 170, -60)
add('question', U(stroke(path(q_arc, bez(q_arc[-1], (240, 380), (170, 330), (170, 220)))), dot(170, 42, 46)), 34, 34)
add('hyphen', stroke([(20, 270), (220, 270)], cap='flat'), 36, 36)
add('underscore', stroke([(0, -120), (360, -120)], cap='flat'), 0, 0)
add('colon', U(dot(40, 42, 46), dot(40, 400, 46)), 48, 48)
add('semicolon', U(dot(46, 400, 46), dot(46, 42, 46), stroke([(60, 20), (20, -120)], w=70)), 46, 46)
add('quotesingle', stroke([(40, 520), (40, CT)], w=70), 44, 44)
add('quotedbl', U(stroke([(40, 520), (40, CT)], w=70), stroke([(150, 520), (150, CT)], w=70)), 44, 44)
add('parenleft', stroke(arc_pts(230, 330, 170, 430, 130, 230)), 36, 10)
add('parenright', stroke(arc_pts(20, 330, 170, 430, -50, 50)), 10, 36)
add('slash', stroke([(20, -60), (260, 740)]), 24, 24)
# @ : outer ring open + inner a-like
at_outer = stroke(arc_pts(300, 300, 270, 280, -20, 300))
at_inner = ring(300, 300, 110, 120, w=64)
at_tail = stroke([(410, 300), (410, 200)], w=64)
add('at', U(at_outer, at_inner, at_tail), 34, 34)
add('numbersign', U(stroke([(110, CB), (170, CT)]), stroke([(270, CB), (330, CT)]),
                    stroke([(30, 240), (420, 240)], cap='flat'), stroke([(50, 460), (440, 460)], cap='flat')), 26, 26)
# $ inherits clean S
add('dollar', U(G['S'][0], stroke([(215, -40), (215, 740)], w=64)), 34, 34)
add('percent', U(stroke([(40, CB), (420, CT)]), ring(110, 540, 72, 72, w=52), ring(350, 160, 72, 72, w=52)), 26, 26)
# &: clean continuous figure-8 geometric ampersand
amp_pts = path(
    bez((395, 255), (355, 105), (285, 40), (195, 40)),
    bez((195, 40), (98, 40), (40, 105), (40, 198)),
    bez((40, 198), (40, 288), (112, 336), (188, 386)),
    bez((188, 386), (266, 436), (316, 476), (316, 535)),
    bez((316, 535), (316, 610), (268, 660), (204, 660)),
    bez((204, 660), (140, 660), (96, 610), (96, 536)),
    bez((96, 536), (96, 456), (222, 266), (405, 40)),
)
add('ampersand', stroke(amp_pts), 30, 26)
add('plus', U(stroke([(30, 350), (370, 350)], cap='flat'), stroke([(200, 180), (200, 520)], cap='flat')), 34, 34)
add('equal', U(stroke([(30, 260), (370, 260)], cap='flat'), stroke([(30, 440), (370, 440)], cap='flat')), 34, 34)

# .notdef
nd = box(60, 0, 440, 700).difference(box(120, 60, 380, 640))
add('.notdef', nd, 60, 60)

# ---------- build font ----------
def contours_of(geom):
    if geom is None:
        return []
    geom = geom.buffer(0)
    polys = list(geom.geoms) if geom.geom_type == 'MultiPolygon' else [geom]
    conts = []
    for p in polys:
        if p.is_empty:
            continue
        ext = list(p.exterior.coords)[:-1]
        conts.append(('outer', ext))
        for it in p.interiors:
            conts.append(('hole', list(it.coords)[:-1]))
    return conts

def area(pts):
    a = 0
    for i in range(len(pts)):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % len(pts)]
        a += x1 * y2 - x2 * y1
    return a / 2

def to_glyph(geom, dx):
    pen = TTGlyphPen(None)
    for kind, pts in contours_of(geom):
        pts = [(int(round(x + dx)), int(round(y))) for x, y in pts]
        clean = []
        for p in pts:
            if not clean or clean[-1] != p:
                clean.append(p)
        if len(clean) > 1 and clean[0] == clean[-1]:
            clean.pop()
        if len(clean) < 3 or abs(area(clean)) < 800:
            continue
        ar = area(clean)
        # outer clockwise => negative area; hole CCW => positive
        if kind == 'outer' and ar > 0:
            clean.reverse()
        if kind == 'hole' and ar < 0:
            clean.reverse()
        pen.moveTo(clean[0])
        for p in clean[1:]:
            pen.lineTo(p)
        pen.closePath()
    return pen.glyph()

CHARMAP = {}
for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
    CHARMAP[c] = c
for c in "abcdefghijklmnopqrstuvwxyz":
    CHARMAP[c] = c
for d, n in zip("0123456789", ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]):
    CHARMAP[d] = n
CHARMAP[' '] = 'space'
for ch, n in {'.': 'period', ',': 'comma', '!': 'exclam', '?': 'question', '-': 'hyphen', '_': 'underscore',
              ':': 'colon', ';': 'semicolon', "'": 'quotesingle', '"': 'quotedbl', '(': 'parenleft', ')': 'parenright',
              '/': 'slash', '@': 'at', '#': 'numbersign', '$': 'dollar', '%': 'percent', '&': 'ampersand',
              '+': 'plus', '=': 'equal'}.items():
    CHARMAP[ch] = n

order = ['.notdef'] + sorted(set(CHARMAP.values()), key=lambda s: (s != 'space', s))
glyphs = {}
metrics = {}
for name in order:
    geom, lsb, rsb = G[name]
    if geom is None:
        glyphs[name] = TTGlyphPen(None).glyph()
        metrics[name] = (260 if name == 'space' else 500, 0)
        continue
    geom = geom.simplify(0.5, preserve_topology=True)
    minx, miny, maxx, maxy = geom.bounds
    dx = lsb - minx
    glyphs[name] = to_glyph(geom, dx)
    adv = int(round(maxx - minx + lsb + rsb))
    metrics[name] = (adv, int(round(lsb)))

# ---------- optical kerning pairs ----------
KERN_PAIRS = {
    # Uppercase - Uppercase
    ('A', 'V'): -55, ('A', 'W'): -45, ('A', 'Y'): -60, ('A', 'T'): -50,
    ('V', 'A'): -55, ('W', 'A'): -45, ('Y', 'A'): -60, ('T', 'A'): -50,
    ('F', 'A'): -45, ('L', 'T'): -45, ('L', 'V'): -50, ('L', 'W'): -40, ('L', 'Y'): -55,
    ('P', 'A'): -45, ('K', 'O'): -20, ('T', 'O'): -25, ('V', 'O'): -25, ('W', 'O'): -20, ('Y', 'O'): -25,
    # Uppercase - Lowercase
    ('T', 'a'): -40, ('T', 'e'): -45, ('T', 'o'): -45, ('T', 'r'): -35, ('T', 'u'): -35, ('T', 'y'): -35,
    ('V', 'a'): -35, ('V', 'e'): -35, ('V', 'o'): -35, ('V', 'r'): -25,
    ('W', 'a'): -30, ('W', 'e'): -30, ('W', 'o'): -30, ('W', 'r'): -20,
    ('Y', 'a'): -40, ('Y', 'e'): -45, ('Y', 'o'): -45, ('Y', 'u'): -35,
    ('P', 'a'): -30, ('P', 'e'): -25, ('P', 'o'): -25,
    ('F', 'a'): -30, ('F', 'e'): -25, ('F', 'o'): -25,
    ('M', 'o'): -15, ('K', 'e'): -20, ('K', 'o'): -20,
    # Lowercase - Lowercase
    ('f', 'a'): -18, ('f', 'e'): -18, ('f', 'o'): -18, ('f', 'i'): -10,
    ('r', 'a'): -16, ('r', 'e'): -16, ('r', 'o'): -16, ('r', 'c'): -14, ('r', 'd'): -14, ('r', 'g'): -14, ('r', 'q'): -14,
    ('v', 'a'): -20, ('v', 'e'): -18, ('v', 'o'): -18,
    ('w', 'a'): -18, ('w', 'e'): -16, ('w', 'o'): -16,
    ('y', 'a'): -20, ('y', 'e'): -18, ('y', 'o'): -18,
    ('a', 'v'): -18, ('a', 'w'): -16, ('a', 'y'): -18, ('a', 't'): -12,
    ('e', 'v'): -16, ('e', 'w'): -14, ('e', 'y'): -16, ('e', 'x'): -14,
    ('o', 'v'): -18, ('o', 'w'): -16, ('o', 'y'): -18, ('o', 'x'): -16,
    ('t', 'e'): -12, ('t', 'o'): -12, ('t', 'a'): -12,
    ('j', 'u'): -16, ('s', 't'): -10, ('o', 'n'): -8,
    # Punctuation
    ('r', 'period'): -45, ('r', 'comma'): -45,
    ('v', 'period'): -40, ('v', 'comma'): -40,
    ('w', 'period'): -35, ('w', 'comma'): -35,
    ('y', 'period'): -40, ('y', 'comma'): -40,
    ('f', 'period'): -30, ('f', 'comma'): -30,
    ('P', 'period'): -55, ('P', 'comma'): -55,
    ('F', 'period'): -55, ('F', 'comma'): -55,
    ('T', 'period'): -50, ('T', 'comma'): -50,
    ('V', 'period'): -55, ('V', 'comma'): -55,
    ('W', 'period'): -45, ('W', 'comma'): -45,
    ('Y', 'period'): -55, ('Y', 'comma'): -55,
    ('s', 'period'): -20, ('s', 'comma'): -20,
    # Digits
    ('seven', 'four'): -35, ('seven', 'six'): -20, ('one', 'seven'): -18,
}

fb = FontBuilder(1000, isTTF=True)
fb.setupGlyphOrder(order)
fb.setupCharacterMap({ord(ch): n for ch, n in CHARMAP.items()})
fb.setupGlyf(glyphs)
fb.setupHorizontalMetrics(metrics)
fb.setupHorizontalHeader(ascent=800, descent=-200, lineGap=0)
fb.setupOS2(sTypoAscender=800, sTypoDescender=-200, sTypoLineGap=0,
            usWinAscent=800, usWinDescent=200, sxHeight=520, sCapHeight=700,
            fsType=0, usWeightClass=400, achVendID='GRKB')
nameStrings = dict(
    familyName='Moonstep', styleName='Regular',
    uniqueFontIdentifier='1.100;GRKB;Moonstep-Regular',
    fullName='Moonstep Regular', psName='Moonstep-Regular',
    version='Version 1.100',
    copyright='Copyright 2026 The Moonstep Project Authors. Designed from scratch by Grok Bot.',
    licenseDescription='This Font Software is licensed under the SIL Open Font License, Version 1.1.',
    licenseInfoURL='https://openfontlicense.org',
    description='Moonstep is a geometric monoline display sans with two deliberate quirks: a lowercase a that leans 8 degrees forward, and a digit 0 with a crescent moon inside.',
)
fb.setupNameTable(nameStrings)
fb.setupPost(keepGlyphNames=True)
fb.setupHead(unitsPerEm=1000)

# Build OpenType GPOS kern feature + legacy kern table
fea_lines = ["feature kern {"]
for (g1, g2), val in sorted(KERN_PAIRS.items()):
    fea_lines.append(f"  pos {g1} {g2} {val};")
fea_lines.append("} kern;")
addOpenTypeFeaturesFromString(fb.font, "\n".join(fea_lines))

# Also write legacy TrueType 'kern' table (format 0) for apps that read kern directly
from fontTools.ttLib import newTable
from fontTools.ttLib.tables._k_e_r_n import KernTable_format_0
kern_table = newTable('kern')
kern_table.version = 0
subtable = KernTable_format_0()
subtable.coverage = 1
subtable.format = 0
subtable.version = 0
subtable.kernTable = dict(KERN_PAIRS)
kern_table.kernTables = [subtable]
fb.font['kern'] = kern_table

out = '/workspace/custom-font/Moonstep-Regular.ttf'
fb.save(out)
print('saved v1.1', len(order), 'glyphs,', len(KERN_PAIRS), 'kerning pairs')
