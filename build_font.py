
import math
from shapely.geometry import LineString, Point, Polygon, MultiPolygon, box
from shapely.ops import unary_union
from shapely import affinity
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen

W = 80
HW = W/2
QS = 24

def arc_pts(cx, cy, rx, ry, a0, a1, n=None):
    # degrees, CCW if a1>a0, CW if a1<a0
    span = abs(a1-a0)
    n = n or max(8, int(span/4))
    return [(cx + rx*math.cos(math.radians(a0 + (a1-a0)*i/n)),
             cy + ry*math.sin(math.radians(a0 + (a1-a0)*i/n))) for i in range(n+1)]

def bez(p0, p1, p2, p3, n=40):
    out = []
    for i in range(n+1):
        t = i/n; u = 1-t
        out.append((u**3*p0[0] + 3*u*u*t*p1[0] + 3*u*t*t*p2[0] + t**3*p3[0],
                    u**3*p0[1] + 3*u*u*t*p1[1] + 3*u*t*t*p2[1] + t**3*p3[1]))
    return out

def path(*segs):
    pts = []
    for s in segs:
        if pts and s and abs(pts[-1][0]-s[0][0])<1e-6 and abs(pts[-1][1]-s[0][1])<1e-6:
            pts.extend(s[1:])
        else:
            pts.extend(s)
    return pts

def stroke(pts, cap='round', join='round', w=W):
    ls = LineString(pts)
    return ls.buffer(w/2, cap_style=cap, join_style=join, quad_segs=QS)

def ring(cx, cy, rx, ry, w=W):
    pts = arc_pts(cx, cy, rx, ry, 0, 360, 120)
    return stroke(pts + [pts[0]], w=w)

def dot(cx, cy, r=HW+2):
    return Point(cx, cy).buffer(r, quad_segs=QS)

def U(*gs):
    return unary_union(list(gs))

def crescent(cx, cy, R, dx, r2):
    outer = Point(cx, cy).buffer(R, quad_segs=48)
    inner = Point(cx+dx, cy).buffer(r2, quad_segs=48)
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
add('H', U(stroke([(40,CB),(40,CT)]), stroke([(400,CB),(400,CT)]), stroke([(40,350),(400,350)])))
# I
add('I', stroke([(40,CB),(40,CT)]), 60, 60)
# L
add('L', U(stroke([(40,CB),(40,CT)]), stroke([(40,CB),(350,CB)], cap='flat')))
# E
add('E', U(stroke([(40,CB),(40,CT)]), stroke([(40,CT),(360,CT)], cap='flat'),
           stroke([(40,360),(320,360)], cap='flat'), stroke([(40,CB),(360,CB)], cap='flat')))
# F
add('F', U(stroke([(40,CB),(40,CT)]), stroke([(40,CT),(360,CT)], cap='flat'),
           stroke([(40,360),(320,360)], cap='flat')))
# T
add('T', U(stroke([(200,CB),(200,CT)]), stroke([(10,CT),(390,CT)], cap='flat')), 30, 30)
# N
add('N', U(stroke([(40,CB),(40,CT)]), stroke([(40,CT),(410,CB)]), stroke([(410,CB),(410,CT)])))
# M
add('M', U(stroke([(40,CB),(40,CT)]), stroke([(40,CT),(260,120)]), stroke([(260,120),(480,CT)]), stroke([(480,CT),(480,CB)])))
# V
add('V', stroke([(30,CT),(220,CB),(410,CT)]), 24, 24)
# W
add('W', stroke([(30,CT),(160,CB),(290,560),(420,CB),(550,CT)]), 24, 24)
# A
add('A', U(stroke([(20,CB),(220,CT),(420,CB)]), stroke([(95,230),(345,230)], cap='flat')), 24, 24)
# X
add('X', U(stroke([(30,CB),(390,CT)]), stroke([(30,CT),(390,CB)])), 28, 28)
# Y
add('Y', U(stroke([(20,CT),(210,330)]), stroke([(400,CT),(210,330)]), stroke([(210,330),(210,CB)])), 24, 24)
# K
add('K', U(stroke([(40,CB),(40,CT)]), stroke([(380,CT),(40,300)]), stroke([(150,390),(390,CB)])))
# Z
add('Z', U(stroke([(30,CT),(380,CT)], cap='flat'), stroke([(380,CT),(30,CB)]), stroke([(30,CB),(380,CB)], cap='flat')), 30, 30)
# O
add('O', ring(250, 350, 210, 310), 36, 36)
# C
add('C', stroke(arc_pts(250, 350, 210, 310, 50, 310)), 36, 30)
# G
add('G', U(stroke(arc_pts(250, 350, 210, 310, 50, 335)), stroke([(460,40),(460,340)], cap='flat'), stroke([(460,340),(270,340)], cap='flat')), 36, 36)
# Q
add('Q', U(ring(250, 350, 210, 310), stroke([(330,130),(470,-40)])), 36, 36)
# D
add('D', U(stroke([(40,CB),(40,CT)]), stroke([(40,CT),(190,CT)], cap='flat'), stroke([(40,CB),(190,CB)], cap='flat'),
           stroke(arc_pts(190, 350, 230, 310, -90, 90))), 42, 36)
# P
add('P', U(stroke([(40,CB),(40,CT)]), stroke([(40,CT),(180,CT)], cap='flat'), stroke([(40,300),(180,300)], cap='flat'),
           stroke(arc_pts(180, 480, 210, 180, -90, 90))))
# R
add('R', U(stroke([(40,CB),(40,CT)]), stroke([(40,CT),(180,CT)], cap='flat'), stroke([(40,310),(180,310)], cap='flat'),
           stroke(arc_pts(180, 485, 205, 175, -90, 90)), stroke([(190,310),(400,CB)])))
# B
add('B', U(stroke([(40,CB),(40,CT)]),
           stroke([(40,CT),(170,CT)], cap='flat'), stroke(arc_pts(170, 510, 190, 150, -90, 90)), stroke([(170,360),(40,360)], cap='flat'),
           stroke([(40,CB),(180,CB)], cap='flat'), stroke(arc_pts(180, 200, 210, 160, -90, 90)), stroke([(180,360),(40,360)], cap='flat')))
# U
add('U', stroke(path([(40,CT),(40,250)], arc_pts(230, 250, 190, 210, 180, 360), [(420,CT)])))
# J
add('J', stroke(path([(330,CT),(330,220)], arc_pts(190, 220, 140, 180, 0, -180))))
# S
s_top = arc_pts(205, 505, 165, 155, 40, 270)
s_mid = bez(s_top[-1], (40, 380), (370, 330), (370, 195))
s_bot = arc_pts(205, 195, 165, 155, 90, -140)
add('S', stroke(path(s_top, s_mid, s_bot)), 36, 36)

# ================= LOWERCASE =================
xr = 220  # o radius x
add('o', ring(250, 260, 210, 220), 36, 36)
add('c', stroke(arc_pts(245, 260, 205, 220, 50, 310)), 36, 30)
add('e', U(stroke(arc_pts(245, 260, 205, 220, 18, 330)), stroke([(40,275),(450,275)], cap='flat')), 36, 34)
# n
add('n', U(stroke([(40,XB),(40,XT)]), stroke(path([(40,330)], arc_pts(210,330,170,150,180,0), [(380,XB)]))))
# m
add('m', U(stroke([(40,XB),(40,XT)]),
           stroke(path([(40,330)], arc_pts(185,330,145,150,180,0), [(330,XB)])),
           stroke(path([(330,330)], arc_pts(475,330,145,150,180,0), [(620,XB)]))))
# h
add('h', U(stroke([(40,XB),(40,AT)]), stroke(path([(40,330)], arc_pts(210,330,170,150,180,0), [(380,XB)]))))
# u
add('u', U(stroke(path([(40,XT),(40,190)], arc_pts(210,190,170,150,180,360), [(380,XT)])), stroke([(380,XT),(380,XB)])))
# r
add('r', U(stroke([(40,XB),(40,XT)]), stroke(path([(40,310)], arc_pts(190,310,150,170,180,30)))))
# b
add('b', U(stroke([(40,DB+160),(40,AT)]), ring(240, 260, 200, 220)))
# fix b: stem from baseline to ascender
G['b'] = (U(stroke([(40,XB),(40,AT)]), ring(240, 260, 200, 220)), 42, 36)
# d
add('d', U(ring(240, 260, 200, 220), stroke([(440,XB),(440,AT)])), 36, 42)
# p
add('p', U(stroke([(40,DB),(40,XT)]), ring(240, 260, 200, 220)), 42, 36)
# q
add('q', U(ring(240, 260, 200, 220), stroke([(440,DB),(440,XT)])), 36, 42)
# g single story
add('g', U(ring(240, 260, 200, 220), stroke(path([(440,XT),(440,-40)], arc_pts(260,-40,180,120,0,-180)))), 36, 42)
# l
add('l', stroke([(40,XB),(40,AT)]), 56, 56)
# i
add('i', U(stroke([(40,XB),(40,XT)]), dot(40, 640)), 56, 56)
# j
add('j', U(stroke(path([(150,XT),(150,-60)], arc_pts(40,-60,110,100,0,-180))), dot(150, 640)), 30, 56)
# t
add('t', U(stroke(path([(120,680),(120,170)], arc_pts(240,170,120,130,180,300))), stroke([(20,XT),(250,XT)], cap='flat')), 24, 30)
# f
add('f', U(stroke(path([(110,CB),(110,600)], arc_pts(230,600,120,120,180,30))), stroke([(20,XT),(240,XT)], cap='flat')), 24, 20)
# k
add('k', U(stroke([(40,XB),(40,AT)]), stroke([(330,XT),(40,200)]), stroke([(130,280),(340,XB)])))
# s
ss_top = arc_pts(175, 375, 135, 105, 40, 270)
ss_mid = bez(ss_top[-1], (40, 290), (310, 240), (310, 145))
ss_bot = arc_pts(175, 145, 135, 105, 90, -140)
add('s', stroke(path(ss_top, ss_mid, ss_bot)), 34, 34)
# v
add('v', stroke([(20,XT),(180,XB),(340,XT)]), 22, 22)
# w
add('w', stroke([(20,XT),(130,XB),(240,400),(350,XB),(460,XT)]), 22, 22)
# x
add('x', U(stroke([(20,XB),(330,XT)]), stroke([(20,XT),(330,XB)])), 26, 26)
# y
add('y', U(stroke([(20,XT),(190,XB)]), stroke([(360,XT),(120,DB)])), 22, 22)
# z
add('z', U(stroke([(20,XT),(320,XT)], cap='flat'), stroke([(320,XT),(20,XB)]), stroke([(20,XB),(320,XB)], cap='flat')), 30, 30)

# lowercase a (double story), then tilt forward 8 degrees
a_bowl = ring(200, 180, 160, 140)
a_stem = stroke([(360,XB),(360,XT)])
a_arch = stroke(path([(64,392)], bez((64,392),(80,492),(300,520),(360,480))))
a_geom = U(a_bowl, a_stem, a_arch)
a_geom = affinity.rotate(a_geom, -8, origin=(210, 0))
a_geom = affinity.translate(a_geom, 0, -a_geom.bounds[1] - 8)
add('a', a_geom, 36, 40)

# ================= DIGITS =================
# 0 with crescent moon inside
zero = ring(250, 350, 200, 310)
moon = crescent(235, 350, 118, 62, 104)
# orient crescent opening to upper right: rotate
moon = affinity.rotate(moon, 25, origin=(235, 350))
add('zero', U(zero, moon), 36, 36)
# 1
add('one', U(stroke([(200,CB),(200,CT)]), stroke([(70,540),(200,CT)]), stroke([(80,CB),(320,CB)], cap='flat')), 40, 40)
# 2
two_top = arc_pts(200, 500, 165, 160, 160, -30)
two = path(two_top, [(40,CB)], [(370,CB)])
add('two', U(stroke(two_top + [(40,CB)]), stroke([(40,CB),(370,CB)], cap='flat')), 34, 34)
# 3
three = path(arc_pts(190, 510, 160, 150, 150, -90), arc_pts(190, 195, 175, 155, 90, -150))
add('three', stroke(three), 34, 34)
# 4 (closed)
add('four', U(stroke([(300,660),(40,230),(400,230)], cap='flat', join='mitre'), stroke([(300,660),(300,40)])), 24, 28)
# 5
five = U(stroke([(330,CT),(80,CT),(60,380)], cap='flat'),
         stroke(path([(60,380)], arc_pts(190, 215, 170, 175, 120, -140))))
add('five', five, 36, 36)
# 6
six = U(ring(215, 215, 175, 175), stroke(path([(70,300)], bez((70,300),(80,560),(170,660),(360,660)))))
add('six', six, 36, 36)
# 7
add('seven', U(stroke([(30,CT),(370,CT)], cap='flat'), stroke([(370,CT),(140,CB)])), 30, 30)
# 8
add('eight', U(ring(210, 512, 150, 148), ring(210, 198, 172, 158)), 36, 36)
# 9
nine = affinity.rotate(G['six'][0], 180, origin=(215, 350))
add('nine', nine, 36, 36)

# ================= PUNCTUATION =================
add('space', None, 0, 0)
add('period', dot(40, 42, 46), 50, 50)
add('comma', U(dot(46, 42, 46), stroke([(60,20),(20,-120)], w=70)), 46, 46)
add('exclam', U(stroke([(40,190),(40,CT)]), dot(40, 42, 46)), 60, 60)
add('question', U(stroke(path(arc_pts(170, 510, 140, 150, 170, -60), bez(arc_pts(170, 510, 140, 150, 170, -60)[-1],(240,380),(170,330),(170,220)))), dot(170, 42, 46)), 36, 36)
add('hyphen', stroke([(20,270),(220,270)], cap='flat'), 40, 40)
add('underscore', stroke([(0,-120),(360,-120)], cap='flat'), 0, 0)
add('colon', U(dot(40, 42, 46), dot(40, 400, 46)), 56, 56)
add('semicolon', U(dot(46, 400, 46), dot(46, 42, 46), stroke([(60,20),(20,-120)], w=70)), 50, 50)
add('quotesingle', stroke([(40,520),(40,CT)], w=70), 50, 50)
add('quotedbl', U(stroke([(40,520),(40,CT)], w=70), stroke([(150,520),(150,CT)], w=70)), 50, 50)
add('parenleft', stroke(arc_pts(230, 330, 170, 430, 130, 230)), 40, 10)
add('parenright', stroke(arc_pts(20, 330, 170, 430, -50, 50)), 10, 40)
add('slash', stroke([(20,-60),(260,740)]), 24, 24)
add('at', None)  # placeholder
add('numbersign', U(stroke([(110,CB),(170,CT)]), stroke([(270,CB),(330,CT)]),
                    stroke([(30,240),(420,240)], cap='flat'), stroke([(50,460),(440,460)], cap='flat')), 26, 26)
add('dollar', U(G['S'][0], stroke([(205,-40),(205,740)], w=64)), 36, 36)
add('percent', U(stroke([(40,CB),(420,CT)]), ring(110, 540, 72, 72, w=52), ring(350, 160, 72, 72, w=52)), 26, 26)
amp_up = arc_pts(175, 530, 100, 115, -50, 250)
amp_end = amp_up[-1]
amp_ls = (70, 250)
amp_link = bez(amp_end, (amp_end[0]-10, 330), (50, 340), amp_ls)
amp_low = arc_pts(210, 185, 145, 145, 160, 400)
add('ampersand', U(stroke(path(amp_up, amp_link, [amp_ls], amp_low)), stroke([amp_low[-1], (470, 70)])), 30, 26)
add('plus', U(stroke([(30,350),(370,350)], cap='flat'), stroke([(200,180),(200,520)], cap='flat')), 36, 36)
add('equal', U(stroke([(30,260),(370,260)], cap='flat'), stroke([(30,440),(370,440)], cap='flat')), 36, 36)

# @ : outer ring open + inner a-like
at_outer = stroke(arc_pts(300, 300, 270, 280, -20, 300))
at_inner = ring(300, 300, 110, 120, w=64)
at_tail = stroke([(410,300),(410,200)], w=64)
add('at', U(at_outer, at_inner, at_tail), 36, 36)

# & : 
amp = path(arc_pts(200, 520, 100, 110, 20, 340), [(420, 40)])
amp2 = path([(330, 330)], arc_pts(190, 200, 150, 160, 60, 400))
add('ampersand', U(stroke(amp), stroke(amp2)), 30, 30)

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
        x1, y1 = pts[i]; x2, y2 = pts[(i+1) % len(pts)]
        a += x1*y2 - x2*y1
    return a/2

def to_glyph(geom, dx):
    pen = TTGlyphPen(None)
    for kind, pts in contours_of(geom):
        pts = [(int(round(x+dx)), int(round(y))) for x, y in pts]
        # dedupe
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
for d, n in zip("0123456789", ["zero","one","two","three","four","five","six","seven","eight","nine"]):
    CHARMAP[d] = n
CHARMAP[' '] = 'space'
for ch, n in {'.':'period', ',':'comma', '!':'exclam', '?':'question', '-':'hyphen', '_':'underscore',
              ':':'colon', ';':'semicolon', "'":'quotesingle', '"':'quotedbl', '(':'parenleft', ')':'parenright',
              '/':'slash', '@':'at', '#':'numbersign', '$':'dollar', '%':'percent', '&':'ampersand',
              '+':'plus', '=':'equal'}.items():
    CHARMAP[ch] = n

order = ['.notdef'] + sorted(set(CHARMAP.values()), key=lambda s: (s != 'space', s))
glyphs = {}
metrics = {}
for name in order:
    geom, lsb, rsb = G[name]
    if geom is None:
        glyphs[name] = TTGlyphPen(None).glyph()
        metrics[name] = (280 if name == 'space' else 500, 0)
        continue
    geom = geom.simplify(0.6, preserve_topology=True)
    minx, miny, maxx, maxy = geom.bounds
    dx = lsb - minx
    glyphs[name] = to_glyph(geom, dx)
    adv = int(round(maxx - minx + lsb + rsb))
    metrics[name] = (adv, int(round(lsb)))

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
    uniqueFontIdentifier='1.000;GRKB;Moonstep-Regular',
    fullName='Moonstep Regular', psName='Moonstep-Regular',
    version='Version 1.000',
    copyright='Copyright 2026 The Moonstep Project Authors. Designed from scratch by Grok Bot.',
    licenseDescription='This Font Software is licensed under the SIL Open Font License, Version 1.1.',
    licenseInfoURL='https://openfontlicense.org',
    description='Moonstep is a geometric monoline display sans with two deliberate quirks: a lowercase a that leans 8 degrees forward, and a digit 0 with a crescent moon inside.',
)
fb.setupNameTable(nameStrings)
fb.setupPost(keepGlyphNames=True)
fb.setupHead(unitsPerEm=1000)
out = '/workspace/custom-font/Moonstep-Regular.ttf'
fb.save(out)
print('saved', len(order), 'glyphs')
