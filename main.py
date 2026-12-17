"""One Image: A Friendly Robot Trying to Bake Bread.

One 1024x1024 picture, drawn by a deterministic stdlib-only program:
a tiny earnest kitchen robot dusted in flour, chef hat sliding off,
proudly holds a hilariously lopsided sourdough loaf overhead (huge
bulge, kempis burnt end, score slashes) above the caption
NAILED IT. Chosen from 3 concepts for the winner pattern: one gag
readable in one second, evidence huge, close crop, high contrast.
Revision round: loaf given a dark crust silhouette against a cream
spotlight so it stops blending into the background, flour shrunk
from eggs to dusting clusters, chef hat reduced, tremble marks
replaced with effort sweat drops.
"""
"""Tiny deterministic flat-illustration rasteriser, stdlib only.

Renders at 2x supersample with scanline polygon fills, downsamples to
1024x1024 and writes a PNG with a hand-rolled encoder. No network,
no fonts, no third-party code: every shape is authored coordinates.
"""
import math
import struct
import zlib

SS = 2
W = H = 1024
SW = SH = W * SS
px = bytearray(SW * SH * 3)


def C(hexs):
    return bytes.fromhex(hexs)


def fill_poly(pts, color):
    pts = [(x * SS, y * SS) for x, y in pts]
    ys = [p[1] for p in pts]
    y0 = max(0, int(math.floor(min(ys))))
    y1 = min(SH - 1, int(math.ceil(max(ys))))
    n = len(pts)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            x1, y1e = pts[i]
            x2, y2e = pts[(i + 1) % n]
            if (y1e <= yc < y2e) or (y2e <= yc < y1e):
                xs.append(x1 + (yc - y1e) * (x2 - x1) / (y2e - y1e))
        xs.sort()
        row = y * SW * 3
        for i in range(0, len(xs) - 1, 2):
            a = max(0, int(math.ceil(xs[i] - 0.5)))
            b = min(SW - 1, int(math.floor(xs[i + 1] - 0.5)))
            if b >= a:
                s = row + a * 3
                px[s:s + (b - a + 1) * 3] = color * (b - a + 1)


def rect(x0, y0, x1, y1, color):
    fill_poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], color)


def ellipse(cx, cy, rx, ry, color, rot=0.0, a0=0.0, a1=360.0):
    steps = max(24, int(abs(a1 - a0) / 4))
    pts = []
    cr, sr = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    for i in range(steps + 1):
        t = math.radians(a0 + (a1 - a0) * i / steps)
        x, y = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + x * cr - y * sr, cy + x * sr + y * cr))
    if abs(a1 - a0) < 359:
        pts.append((cx, cy))
    fill_poly(pts, color)


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def ring(cx, cy, r, width, color, a0=0.0, a1=360.0):
    steps = max(24, int(abs(a1 - a0) / 3))
    pts = [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / steps)),
            cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / steps)))
           for i in range(steps + 1)]
    thick_line(pts, width, color)


def thick_line(pts, width, color):
    r = width / 2.0
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        dx, dy = x2 - x1, y2 - y1
        L = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / L * r, dx / L * r
        fill_poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                   (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], color)
    for x, y in pts:
        circle(x, y, r, color)


def bez(p0, p1, p2, p3, n=28):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        out.append((u**3 * p0[0] + 3 * u * u * t * p1[0] +
                    3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] +
                    3 * u * t * t * p2[1] + t**3 * p3[1]))
    return out


def shape(segs, color):
    pts = []
    for s in segs:
        pts.extend(bez(*s)[:-1])
    fill_poly(pts, color)


def rrect(x0, y0, x1, y1, r, color, rot=0.0, cx=None, cy=None):
    pts = []
    for ccx, ccy, a0 in [(x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0),
                         (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)]:
        for i in range(9):
            t = math.radians(a0 + 90 * i / 8)
            pts.append((ccx + r * math.cos(t), ccy + r * math.sin(t)))
    if rot:
        cx = (x0 + x1) / 2 if cx is None else cx
        cy = (y0 + y1) / 2 if cy is None else cy
        cr, sr = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        pts = [(cx + (x - cx) * cr - (y - cy) * sr,
                cy + (x - cx) * sr + (y - cy) * cr) for x, y in pts]
    fill_poly(pts, color)


def star(cx, cy, r, color, rot=-90.0, inner=0.45):
    pts = []
    for i in range(10):
        t = math.radians(rot + i * 36)
        rr = r if i % 2 == 0 else r * inner
        pts.append((cx + rr * math.cos(t), cy + rr * math.sin(t)))
    fill_poly(pts, color)


def heart(cx, cy, size, color, rot=0.0, left=1.0, right=1.0, ysquash=1.0):
    pts = []
    cr, sr = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    for i in range(72):
        t = 2 * math.pi * i / 72
        x = 16 * math.sin(t) ** 3
        y = (13 * math.cos(t) - 5 * math.cos(2 * t) -
             2 * math.cos(3 * t) - math.cos(4 * t))
        x *= left if x < 0 else right
        x, y = x * size / 17.0, -y * size / 17.0 * ysquash
        pts.append((cx + x * cr - y * sr, cy + x * sr + y * cr))
    fill_poly(pts, color)


GLYPHS = {
    'A': [[(0, 1), (.35, 0), (.7, 1)], [(.16, .64), (.54, .64)]],
    'B': [[(0, 0), (0, 1)], [(0, 0), (.4, 0), (.58, .16), (.58, .34), (.4, .5), (0, .5)],
          [(0, .5), (.44, .5), (.62, .68), (.62, .84), (.44, 1), (0, 1)]],
    'C': [[(.62, .18), (.42, .02), (.18, .08), (.02, .3), (.02, .7), (.18, .92), (.42, .98), (.62, .82)]],
    'D': [[(0, 0), (0, 1)], [(0, 0), (.38, 0), (.64, .24), (.64, .76), (.38, 1), (0, 1)]],
    'E': [[(.6, 0), (0, 0), (0, 1), (.6, 1)], [(0, .5), (.48, .5)]],
    'F': [[(.6, 0), (0, 0), (0, 1)], [(0, .5), (.46, .5)]],
    'G': [[(.64, .2), (.44, .02), (.18, .08), (.02, .3), (.02, .72), (.2, .94), (.46, .98), (.66, .84), (.66, .58), (.42, .58)]],
    'H': [[(0, 0), (0, 1)], [(.66, 0), (.66, 1)], [(0, .5), (.66, .5)]],
    'I': [[(.33, 0), (.33, 1)], [(.08, 0), (.58, 0)], [(.08, 1), (.58, 1)]],
    'K': [[(0, 0), (0, 1)], [(.62, 0), (.02, .54)], [(.2, .38), (.64, 1)]],
    'L': [[(0, 0), (0, 1), (.6, 1)]],
    'M': [[(0, 1), (0, 0), (.35, .55), (.7, 0), (.7, 1)]],
    'N': [[(0, 1), (0, 0), (.68, 1), (.68, 0)]],
    'O': [[(.35, 0), (.58, .08), (.7, .3), (.7, .7), (.58, .92), (.35, 1), (.12, .92), (0, .7), (0, .3), (.12, .08), (.35, 0)]],
    'P': [[(0, 1), (0, 0), (.44, 0), (.64, .16), (.64, .38), (.44, .54), (0, .54)]],
    'R': [[(0, 1), (0, 0), (.44, 0), (.64, .16), (.64, .38), (.44, .54), (0, .54)], [(.4, .54), (.66, 1)]],
    'S': [[(.62, .16), (.42, .02), (.16, .08), (.02, .28), (.14, .46), (.52, .56), (.68, .72), (.56, .94), (.3, .98), (.06, .86)]],
    'T': [[(0, 0), (.7, 0)], [(.35, 0), (.35, 1)]],
    'U': [[(0, 0), (0, .72), (.16, .94), (.38, .98), (.56, .9), (.68, .7), (.68, 0)]],
    'V': [[(0, 0), (.35, 1), (.7, 0)]],
    'W': [[(0, 0), (.16, 1), (.35, .35), (.54, 1), (.7, 0)]],
    'Y': [[(0, 0), (.35, .48), (.7, 0)], [(.35, .48), (.35, 1)]],
    'Z': [[(0, 0), (.66, 0), (0, 1), (.66, 1)]],
    '0': [[(.35, 0), (.58, .08), (.7, .3), (.7, .7), (.58, .92), (.35, 1), (.12, .92), (0, .7), (0, .3), (.12, .08), (.35, 0)]],
    '3': [[(.08, .12), (.34, .02), (.56, .14), (.52, .38), (.3, .5)], [(.3, .5), (.56, .56), (.62, .8), (.42, .98), (.12, .9)]],
}
ADV = {' ': 0.52, 'I': 0.66, '.': 0.42, ':': 0.42, "'": 0.34}


def _adv(ch):
    return ADV.get(ch, 0.86)


def draw_glyph(ch, origin, size, color, width, rot=0.0):
    """origin = top-left of glyph box; rot degrees clockwise about origin."""
    cr, sr = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def tr(p):
        x, y = p[0] * size, p[1] * size
        return (origin[0] + x * cr - y * sr, origin[1] + x * sr + y * cr)

    if ch == '.':
        circle(*tr((0.14, 0.94)), width * 0.62, color)
        return
    if ch == ':':
        circle(*tr((0.14, 0.3)), width * 0.62, color)
        circle(*tr((0.14, 0.72)), width * 0.62, color)
        return
    if ch == "'":
        thick_line([tr((0.16, 0.02)), tr((0.1, 0.3))], width, color)
        return
    for line in GLYPHS[ch]:
        thick_line([tr(p) for p in line], width, color)


def text(s, cx, top, size, color, width=None, tracking=0.0):
    width = width or size * 0.17
    total = (sum(_adv(ch) for ch in s) + tracking * (len(s) - 1)) * size
    x = cx - total / 2
    for ch in s:
        if ch != ' ':
            draw_glyph(ch, (x, top), size, color, width)
        x += (_adv(ch) + tracking) * size
    return total


def text_arc(s, cx, cy, radius, size, color, width=None, flip=False,
             spread=None):
    """Letters along a circular arc, centred at top (or bottom if flip)."""
    width = width or size * 0.17
    total = sum(_adv(ch) for ch in s) * size
    span = spread if spread is not None else total / radius
    cursor = -span / 2
    for ch in s:
        adv = _adv(ch) * size
        mid = cursor + adv / 2 / radius
        if flip:
            ang = math.pi / 2 - mid
            rot = math.degrees(-mid)
            # glyph top points toward centre: origin offset tangentially
            gx = cx + radius * math.cos(ang)
            gy = cy + radius * math.sin(ang)
            # place so glyph box centre sits on arc, rotated to read L->R
            ox = gx - math.cos(math.radians(rot)) * 0.35 * size \
                + math.sin(math.radians(rot)) * 0.5 * size
            oy = gy - math.sin(math.radians(rot)) * 0.35 * size \
                - math.cos(math.radians(rot)) * 0.5 * size
        else:
            ang = -math.pi / 2 + mid
            rot = math.degrees(mid)
            gx = cx + radius * math.cos(ang)
            gy = cy + radius * math.sin(ang)
            ox = gx - math.cos(math.radians(rot)) * 0.35 * size \
                + math.sin(math.radians(rot)) * 0.5 * size
            oy = gy - math.sin(math.radians(rot)) * 0.35 * size \
                - math.cos(math.radians(rot)) * 0.5 * size
        if ch != ' ':
            draw_glyph(ch, (ox, oy), size, color, width, rot=rot)
        cursor += adv / radius


def save(path="/output/entry.png"):
    rows = []
    for y in range(H):
        row = bytearray(W * 3)
        r0 = (2 * y) * SW * 3
        r1 = (2 * y + 1) * SW * 3
        for x in range(W):
            i = x * 6
            o = x * 3
            row[o] = (px[r0 + i] + px[r0 + i + 3] +
                      px[r1 + i] + px[r1 + i + 3]) >> 2
            row[o + 1] = (px[r0 + i + 1] + px[r0 + i + 4] +
                          px[r1 + i + 1] + px[r1 + i + 4]) >> 2
            row[o + 2] = (px[r0 + i + 2] + px[r0 + i + 5] +
                          px[r1 + i + 2] + px[r1 + i + 5]) >> 2
        rows.append(b"\x00" + bytes(row))
    raw = b"".join(rows)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(raw, 9)) +
           chunk(b"IEND", b""))
    try:
        with open(path, "wb") as f:
            f.write(png)
    except OSError:
        with open("entry.png", "wb") as f:
            f.write(png)
    print("entry.png", W, H, len(png), "bytes")
    return png



TEAL=C('175E63'); TEAL_D=C('0E4247'); AMBER=C('F6B352'); CREAM=C('FFF3D9')
MINT=C('9AD1C8'); MINT_D=C('5FA8A0'); CORAL=C('E4572E'); INK=C('22303A')
WHITE=C('FFFBF2'); PINK=C('F49CAE'); BREAD=C('D98A3D'); BREAD_D=C('A85F22')
BREAD_L=C('F0B96A'); FLOUR=C('FFF8EA')

# kitchen: teal tiles + amber spotlight
rect(0,0,1024,1024,TEAL)
for x in range(0,1025,128):
    thick_line([(x,0),(x,1024)],5,TEAL_D)
for y in range(0,1025,128):
    thick_line([(0,y),(1024,y)],5,TEAL_D)
circle(512,470,430,CORAL)
circle(512,470,388,C('FFE3B8'))
rect(0,880,1024,1024,C('7A4A2E'))
rect(0,880,1024,904,C('96603C'))
ellipse(512,952,330,40,C('5E3822'))

# ---- giant lopsided loaf held overhead, tilted hard ----
# dark crust silhouette first so the loaf pops off the spotlight
shape([((185,395),(215,275),(360,190),(540,150)),
       ((540,150),(720,105),(875,185),(868,330)),
       ((868,330),(862,455),(725,520),(555,505)),
       ((555,505),(385,500),(225,480),(185,395))],BREAD_D)
shape([((215,385),(245,285),(375,215),(545,178)),
       ((545,178),(705,138),(840,205),(835,325)),
       ((835,325),(828,432),(710,488),(552,475)),
       ((552,475),(398,472),(255,455),(215,385))],BREAD)
shape([((290,350),(345,260),(500,215),(640,205)),
       ((640,205),(760,215),(805,285),(775,375)),
       ((775,375),(660,440),(450,435),(350,395)),
       ((350,395),(300,380),(282,368),(290,350))],BREAD_L)
# sourdough score slashes, following the tilt
for (x1,y1,x2,y2) in [(360,290,485,245),(515,245,650,222),(655,268,770,258)]:
    thick_line(bez((x1,y1),((x1+x2)//2,(y1+y2)//2-24),(x2-28,y2-6),(x2,y2)),16,FLOUR)
    thick_line(bez((x1,y1+15),((x1+x2)//2,(y1+y2)//2-6),(x2-28,y2+8),(x2,y2+15)),8,BREAD_D)
# light flour dusting on the loaf (small clusters, not eggs)
for cx,cy in [(320,395),(455,420),(715,420),(800,345)]:
    for dx,dy,r in [(0,0,15),(22,6,10),(-20,8,9)]:
        circle(cx+dx,cy+dy,r,FLOUR)
# burnt dark patch on the kempis end (the joke's evidence)
ellipse(248,428,40,26,C('6E3B12'),rot=-25)

# ---- arms straining up to the loaf (behind head) ----
thick_line(bez((415,640),(360,560),(330,500),(320,452)),34,MINT_D)
thick_line(bez((610,640),(665,560),(695,500),(705,452)),34,MINT_D)
for cx,cy in [(318,448),(708,448)]:      # mitten hands gripping loaf
    circle(cx,cy,36,MINT)
    ring(cx,cy,36,7,MINT_D)
# tremble marks
for x,y in [(262,525),(762,525)]:   # effort sweat drops
    fill_poly([(x,y-34),(x+17,y+8),(x-17,y+8)],C('4FA8C9'))
    circle(x,y+10,17,C('4FA8C9'))

# ---- robot body ----
rrect(408,640,617,845,58,MINT)
rrect(408,640,617,845,58,MINT)
ellipse(512,760,78,66,CREAM)             # belly panel
circle(512,735,17,CORAL)                 # chest light
for i,dx in enumerate((-38,0,38)):
    circle(512+dx,792,10,MINT_D)
# apron strap + pocket with flour handprint
thick_line([(430,665),(595,665)],14,CORAL)
rrect(462,800,562,862,14,WHITE)
# legs + feet, on tiptoe
thick_line([(465,845),(455,905)],30,MINT_D)
thick_line([(560,845),(575,905)],30,MINT_D)
ellipse(448,918,52,20,CORAL,rot=-8)
ellipse(585,918,52,20,CORAL,rot=8)

# ---- head ----
rrect(352,425,672,668,86,MINT)
rrect(352,425,672,668,86,MINT)
ellipse(512,548,132,102,INK)             # face screen
# proud eyes looking UP at the loaf: happy arcs + pupils high
ellipse(455,522,34,40,WHITE)
ellipse(570,522,34,40,WHITE)
circle(455,500,17,INK)
circle(570,500,17,INK)
circle(461,493,6,WHITE)
circle(576,493,6,WHITE)
# huge proud grin
thick_line(bez((452,578),(490,618),(535,618),(573,578)),14,WHITE)
ellipse(512,600,34,16,PINK)
ellipse(398,578,30,19,PINK)              # cheeks (on metal)
ellipse(627,578,30,19,PINK)
# ear dials
circle(348,548,34,CORAL); circle(348,548,16,AMBER)
circle(677,548,34,CORAL); circle(677,548,16,AMBER)
# antenna with star, bent from effort
thick_line(bez((512,425),(520,385),(545,362),(578,358)),13,MINT_D)
star(592,352,30,CORAL)
# chef hat, tilted, sliding off
circle(398,398,46,WHITE); circle(458,382,52,WHITE); circle(512,404,40,WHITE)
ellipse(452,430,104,36,WHITE,rot=-10)
thick_line(bez((358,448),(440,472),(530,462),(548,434)),9,C('D9E4E2'))

# ---- flour dusted on the robot (small clusters) ----
for cx,cy in [(402,478),(622,478),(382,642),(648,652),(448,705),(592,722)]:
    for dx,dy,r in [(0,0,16),(24,7,11),(-22,9,10),(6,-13,9)]:
        circle(cx+dx,cy+dy,r,FLOUR)
for cx,cy,r in [(300,620,10),(725,610,11),(255,725,9),(775,725,9),
                (185,520,8),(845,520,8)]:
    circle(cx,cy,r,FLOUR)
# flour handprint on cheek
circle(632,602,15,FLOUR)
for dx,dy in [(-15,-18),(-5,-24),(6,-24),(16,-16)]:
    ellipse(632+dx,602+dy,6,12,FLOUR)

# proud sparkles around the loaf
for sx, sy, sr in [(168, 250, 18), (878, 205, 15), (838, 430, 12)]:
    star(sx, sy, sr, CORAL)

# ---- caption ----
rrect(212,918,812,1002,42,INK)
text('NAILED IT.',512,934,56,AMBER)

save()
