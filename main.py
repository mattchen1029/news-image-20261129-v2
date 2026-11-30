#!/usr/bin/env python3
"""Sunday 29 November 2026 world news in one image (1024x1024 PNG).

Drawn from scratch with the Python standard library only: no network,
no file reads, deterministic output (two runs are byte-identical).
Layout: newspaper front page - masthead, 3 illustrated headlines,
9 secondary stories, a BY THE NUMBERS strip, a UTC timeline,
40 one-line briefs, sources footer. 52 stories, 7 regions.
"""
import os
import struct
import zlib

W, H = 1024, 1024

# ---- palette ---------------------------------------------------------
CREAM = (246, 239, 220)
PAPER = (253, 249, 236)
NAVY = (22, 41, 79)
NAVY_D = (15, 29, 58)
RED = (176, 30, 36)
GOLD = (198, 158, 31)
GOLD_L = (232, 196, 82)
INK = (26, 26, 26)
MUTED = (96, 88, 72)
SKY = (191, 217, 232)
SKY_D = (168, 200, 222)
SEA = (28, 56, 94)
SEA_D = (18, 38, 66)
WHITE = (255, 255, 255)
BLACK = (10, 10, 10)
GREEN = (46, 125, 62)
GREEN_L = (126, 184, 110)
TEAL = (18, 110, 108)
ORANGE = (232, 120, 28)
YELLOW = (244, 196, 48)
GREY = (120, 120, 118)
GREY_L = (200, 200, 196)
BROWN = (122, 82, 42)
BLUE = (52, 96, 168)
PURPLE = (104, 72, 148)

# ---- 5x7 bitmap font (own design, all caps) -------------------------
# Each glyph: 7 rows of 5 chars, '#' = ink.
F = {}
def _g(ch, rows):
    F[ch] = rows

_g('A', [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"])
_g('B', ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."])
_g('C', [".####", "#....", "#....", "#....", "#....", "#....", ".####"])
_g('D', ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."])
_g('E', ["#####", "#....", "#....", "####.", "#....", "#....", "#####"])
_g('F', ["#####", "#....", "#....", "####.", "#....", "#....", "#...."])
_g('G', [".####", "#....", "#....", "#..##", "#...#", "#...#", ".###."])
_g('H', ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"])
_g('I', [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."])
_g('J', ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."])
_g('K', ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"])
_g('L', ["#....", "#....", "#....", "#....", "#....", "#....", "#####"])
_g('M', ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"])
_g('N', ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"])
_g('O', [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."])
_g('P', ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."])
_g('Q', [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"])
_g('R', ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"])
_g('S', [".####", "#....", "#....", ".###.", "....#", "....#", "####."])
_g('T', ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."])
_g('U', ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."])
_g('V', ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."])
_g('W', ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"])
_g('X', ["#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"])
_g('Y', ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."])
_g('Z', ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"])
_g('0', [".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."])
_g('1', ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."])
_g('2', [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"])
_g('3', ["####.", "....#", "....#", ".###.", "....#", "....#", "####."])
_g('4', ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."])
_g('5', ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."])
_g('6', [".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."])
_g('7', ["#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."])
_g('8', [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."])
_g('9', [".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."])
_g(' ', [".....", ".....", ".....", ".....", ".....", ".....", "....."])
_g('.', [".....", ".....", ".....", ".....", ".....", ".....", ".##.."])
_g(',', [".....", ".....", ".....", ".....", ".....", ".##..", ".#..."])
_g(':', [".....", "..#..", ".....", ".....", ".....", "..#..", "....."])
_g(';', [".....", "..#..", ".....", ".....", ".....", "..#..", ".#..."])
_g('-', [".....", ".....", ".....", ".###.", ".....", ".....", "....."])
_g("'", [".....", "..#..", "..#..", ".....", ".....", ".....", "....."])
_g('"', [".....", ".#.#.", ".#.#.", ".....", ".....", ".....", "....."])
_g('(', ["...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."])
_g(')', [".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."])
_g('/', ["....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."])
_g('%', ["##..#", "##.#.", "...#.", "..#..", ".#...", "#.#.#", "#..##"])
_g('&', [".##..", "#..#.", "#..#.", ".#...", "#.#.#", "#..#.", ".##.#"])
_g('+', [".....", "..#..", "..#..", ".###.", "..#..", "..#..", "....."])
_g('=', [".....", ".....", ".###.", ".....", ".###.", ".....", "....."])
_g('?', [".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."])
_g('!', ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."])
_g('$', ["..#..", ".####", "#.#.#", ".###.", "..#.#", "####.", "..#.."])
_g('·', [".....", ".....", ".....", "..#..", ".....", ".....", "....."])

def _norm(ch):
    if ch == '’':
        return "'"
    if ch == '—':
        return '-'
    if ch.isalpha():
        ch = ch.upper()
    return ch if ch in F else ' '

def text_w(s, sc):
    return max(0, len(s) * 6 * sc - sc)

def wrap_text(s, sc, maxw):
    words = s.split(' ')
    lines, cur = [], ''
    for w in words:
        trial = w if not cur else cur + ' ' + w
        if text_w(trial, sc) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines

# ---- canvas ----------------------------------------------------------
class CV:
    def __init__(self):
        self.px = bytearray(W * H * 3)
        self.rect(0, 0, W, H, CREAM)

    def set(self, x, y, c):
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(W, x + w), min(H, y + h)
        for yy in range(y0, y1):
            base = (yy * W + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = c

    def hline(self, x0, x1, y, c):
        for x in range(max(0, x0), min(W, x1 + 1)):
            self.set(x, y, c)

    def vline(self, x, y0, y1, c):
        for y in range(max(0, y0), min(H, y1 + 1)):
            self.set(x, y, c)

    def line(self, x0, y0, x1, y1, c):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        x, y = x0, y0
        while True:
            self.set(x, y, c)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def circle(self, cx, cy, r, c):
        for dy in range(-r, r + 1):
            dx = int((r * r - dy * dy) ** 0.5)
            self.hline(cx - dx, cx + dx, cy + dy, c)

    def ring(self, cx, cy, r, c):
        for a in range(0, 360, 2):
            import math
            x = int(cx + r * math.cos(math.radians(a)))
            y = int(cy + r * math.sin(math.radians(a)))
            self.set(x, y, c)

    def tri(self, p1, p2, p3, c):
        pts = sorted([p1, p2, p3], key=lambda p: p[1])
        (x1, y1), (x2, y2), (x3, y3) = pts
        if y1 == y3:
            return
        def edge(xa, ya, xb, yb, y):
            if yb == ya:
                return xa
            return xa + (xb - xa) * (y - ya) / (yb - ya)
        for y in range(max(0, y1), min(H, y3 + 1)):
            if y < y2:
                xa = edge(x1, y1, x2, y2, y)
                xb = edge(x1, y1, x3, y3, y)
            else:
                xa = edge(x2, y2, x3, y3, y)
                xb = edge(x1, y1, x3, y3, y)
            self.hline(int(min(xa, xb)), int(max(xa, xb)), y, c)

    def text(self, s, x, y, sc, c):
        cx = x
        for raw in s:
            ch = _norm(raw)
            g = F[ch]
            for r in range(7):
                row = g[r]
                for col in range(5):
                    if row[col] == '#':
                        self.rect(cx + col * sc, y + r * sc, sc, sc, c)
            cx += 6 * sc
        return cx - x

    def para(self, s, x, y, sc, maxw, leading, maxlines, c):
        lines = wrap_text(s, sc, maxw)
        assert len(lines) <= maxlines, (
            'para overflow (%d>%d): %r' % (len(lines), maxlines, s))
        for i, ln in enumerate(lines):
            self.text(ln, x, y + i * leading, sc, c)
        return len(lines)

# ---- content ---------------------------------------------------------
# 52 stories, 7 regions: Europe, Middle East, Asia, Africa,
# North America, South America, Oceania.
N_STORIES = 52

HEADLINES = [
    dict(tag='EUROPE · ELECTIONS',
         title=['SPAIN SWINGS RIGHT', 'SANCHEZ CONCEDES'],
         body="PP WINS 132 SEATS, VOX 52: A 184-SEAT MAJORITY ENDS "
              "8 YEARS OF SANCHEZ.",
         art='spain'),
    dict(tag='MIDDLE EAST · CONFLICT',
         title=['TWO TANKERS HIT', 'MINES IN HORMUZ'],
         body="IRAN'S GUARDS SAY TWO TANKERS STRUCK MINES; ONE WITH "
              "2M BARRELS CAUGHT FIRE.",
         art='hormuz'),
    dict(tag='EUROPE · WAR IN UKRAINE',
         title=['ZELENSKYY OFFERS', 'A CEASEFIRE'],
         body="KYIV IS READY TO HALT FIGHTING ALONG THE CURRENT FRONT "
              "LINE, CALLING IT A 'VERY BIG COMPROMISE'.",
         art='kyiv'),
]

SECONDARY = [
    dict(tag='MIDDLE EAST · SAUDI ARABIA', icon='crescent',
         title='PAKISTAN SENDS TROOPS TO SAUDI ARABIA',
         body="DEPLOYMENT FOLLOWS HOUTHI MISSILE ATTACKS ON RIYADH AS "
              "THE COALITION'S MILITARY RESPONSE GETS UNDER WAY."),
    dict(tag='MIDDLE EAST · GAZA', icon='gavel',
         title='ISRAEL WEIGHS GAZA FORCE',
         body='CABINET TO DISCUSS A GAZA FORCE AND NEW HOMES IN RAFAH.'),
    dict(tag='ASIA · JUSTICE', icon='scales',
         title='DUTERTE TRIAL OPENS MONDAY',
         body='EX-PRESIDENT, 81, FACES ICC CHARGES OVER DRUG-WAR '
              'KILLINGS AS THE LANDMARK TRIAL OPENS.'),
    dict(tag='ASIA · CONFLICT', icon='warning',
         title='MYANMAR STRIKES KILL 60+',
         body='FOUR AIRSTRIKES IN THREE DAYS; A WEDDING VENUE AND A '
              'MARKET HIT.'),
    dict(tag='LATIN AMERICA · WEATHER', icon='waves',
         title='EL NINO FLOODS KILL 34 IN ECUADOR',
         body='RIVERS OVERFLOW IN ECUADOR AND PERU; HUNDREDS FLEE '
              'THEIR HOMES.'),
    dict(tag='EUROPE · WEATHER', icon='storm',
         title='STORM ARGOS BATTERS GREECE',
         body='RED WARNING IN EIGHT REGIONS; WINDS TO 10 BEAUFORT, '
              'SNOW AND FLOODS.'),
    dict(tag='ASIA · DISASTER', icon='quake',
         title='KAMCHATKA QUAKE, MAGNITUDE 6.2',
         body='DEEP QUAKE 72KM FROM PETROPAVLOVSK; FELT AT INTENSITY '
              '3. USGS PUT IT AT 6.7.'),
    dict(tag='MIDDLE EAST · SPORT', icon='f1',
         title='ANTONELLI WINS IN QATAR',
         body="CHAMPION ANTONELLI WINS BY 31.5S AFTER DEBRIS RUINS "
              "POLE-SITTER RUSSELL'S RACE; PIASTRI THIRD."),
    dict(tag='NORTH AMERICA · BUSINESS', icon='bank',
         title='BIGGEST US BANK FAILURE SINCE 2024',
         body="UNITED FIDELITY'S 22 BRANCHES SHUT AND TAKEN OVER BY "
              'FIRST CITIZENS BANK.'),
]

NUMBERS = [
    ('186', 'PP AND VOX SEATS, A MAJORITY'),
    ('31.5S', "ANTONELLI'S WINNING MARGIN"),
    ('1,017', 'DRONES RUSSIA SAYS IT DOWNED'),
    ('34', "DEAD IN ECUADOR'S FLOODS"),
]

TIMELINE = [
    ('06:52 UTC', 'UN CHIEF CONDEMNS GAZA CLINIC STRIKE'),
    ('09:04 UTC', 'RUSSIA SAYS 1,000+ DRONES DOWNED'),
    ('12:00 UTC', 'MERSEYSIDE DERBY KICKS OFF'),
    ('16:00 UTC', 'QATAR GP LIGHTS OUT AT LUSAIL'),
]

BRIEFS = [
    'WEST BANK - SOLDIER KILLS MAN; SETTLERS BURN 30 CARS.',
    'NETANYAHU - UNITY TALKS OPEN; ROTATION OFFER ON TABLE.',
    'GAZA - TWO PALESTINIANS KILLED DESPITE CEASEFIRE.',
    'SAUDI COALITION - MILITARY RESPONSE TO HOUTHIS UNDER WAY.',
    'YEMEN - GUNMEN BRIEFLY HIJACK CARGO SHIP, THEN LEAVE.',
    'LIBYA - MELONI WARNS ZELENSKYY AFTER SHIP IS SUNK.',
    'UKRAINE - SANCTIONS 148 TIED TO RUSSIAN DEFENCE.',
    'ESTONIA - KOIDULA SHUT; LAST RUSSIA BUS LINK ENDS DEC 1.',
    'GEORGIA - TENS OF THOUSANDS RALLY FOR THE EU PATH.',
    'ALBANIA - TIRANA PROTESTS TURN VIOLENT; 30 HURT.',
    'SWITZERLAND - VOTE ON EASING ARMS EXPORTS TO 36 STATES.',
    'FALKLANDS - TRIBUNAL REJECTS BID TO HALT OIL DRILLING.',
    'TAIWAN - DPP GAINS; BEIJING SAYS REUNIFICATION IS SURE.',
    'VICTORIA - COALITION WINS; WILSON FIRST WOMAN PREMIER.',
    'INCHEON - TWO VESSELS COLLIDE; RESCUE UNDER WAY.',
    'HONG KONG - WAREHOUSE FIRE; CITYWIDE CHECKS ORDERED.',
    'INDONESIA - BOY RESCUED FROM 30M BOREHOLE.',
    'LAOS - LEAVES UN LEAST-DEVELOPED COUNTRY LIST.',
    'BANGLADESH - VIOLENCE IN GOPALGANJ AS RIVALS CLASH.',
    'HONDURAS - BUS CRASH KILLS AT LEAST NINE, 28 HURT.',
    'MEXICO - UN RAPPORTEUR ARRIVES AFTER COSTA RICA BARS HER.',
    'TRUMP - LEAVES MAR-A-LAGO; SIGNS FLORIDA FLOOD AID.',
    'WASHINGTON - TRUMP SAYS SEC TO PUSH SUPER INTELLIGENCE.',
    'US AIR FORCE - CLOUD HACKED; MILITARY SAYS IT IS SECURED.',
    'BINANCE - HACK BLAMED ON NORTH KOREA; $6.3BN TAKEN.',
    'CAMILLA - QUEEN WRITES OPEN LETTER ON JOY OF READING.',
    'KENSINGTON - PRINCESS OF WALES SPEAKS ON CANCER RECOVERY.',
    'LONGLEAT - FIRST HIPPO BORN AT PARK IN 40+ YEARS.',
    'DUBLIN - COMEDIAN PJ GALLAGHER DIES AT 51.',
    'LOS ANGELES - BEACH BOYS CO-FOUNDER MIKE LOVE DIES AT 85.',
    'SAMSUNG - TO SHOW FIRST HUMANOID ROBOT AT CES.',
    'JAPAN - BIRTHS RISE FOR FIRST TIME IN 11 YEARS.',
    'SOUTH KOREA - R&D SPENDING UP 6% IN 2025.',
    'ADELAIDE - FEENEY WINS FIRST SUPERCARS TITLE.',
    'FOOTBALL - EVERTON 1-1 LIVERPOOL; BOURNEMOUTH WIN 11TH STRAIGHT.',
    'UGANDA - FIRST MRNA EBOLA VACCINE TRIAL IN AFRICA BEGINS.',
    'PERU - MILITARY HELICOPTER CRASH KILLS EIGHT IN VRAEM.',
    'PHILIPPINES - CHALLENGES CHINESE VESSEL OVER ILLEGAL SURVEY.',
    'GREECE - TWO DEAD MIGRANTS FOUND, 41 RESCUED NEAR CRETE.',
    'REAL MADRID - LOSE 2-1 AT HOME TO ALAVES IN LA LIGA.',
]

# ---- headline art (flat vector scenes, own drawing) ------------------
def art_spain(cv, x, y, w, h):
    cv.rect(x, y, w, h, SKY)
    cv.circle(x + w - 34, y + 22, 13, YELLOW)
    # Spanish flag bands, top left
    cv.rect(x + 10, y + 10, 86, 10, RED)
    cv.rect(x + 10, y + 20, 86, 12, YELLOW)
    cv.rect(x + 10, y + 32, 86, 10, RED)
    # ballot box
    cv.rect(x + 118, y + 44, 66, 40, NAVY)
    cv.rect(x + 112, y + 38, 78, 8, NAVY_D)
    cv.rect(x + 138, y + 38, 26, 4, BLACK)
    cv.rect(x + 128, y + 12, 30, 28, WHITE)
    cv.line(x + 133, y + 26, x + 139, y + 33, RED)
    cv.line(x + 139, y + 33, x + 152, y + 17, RED)
    # rising bar chart: PP, PSOE, Vox
    base = y + h - 8
    cv.rect(x + 208, base - 56, 20, 56, BLUE)
    cv.rect(x + 234, base - 44, 20, 44, RED)
    cv.rect(x + 260, base - 30, 20, 30, GREEN)
    cv.line(x + 202, base - 60, x + 286, base - 60, INK)
    cv.rect(x, y + h - 3, w, 3, GOLD)

def art_hormuz(cv, x, y, w, h):
    cv.rect(x, y, w, h, NAVY_D)
    cv.circle(x + w - 40, y + 20, 12, (232, 228, 200))
    cv.rect(x, y + 58, w, h - 58, SEA)
    # tanker 1 (left, burning)
    cv.rect(x + 16, y + 48, 120, 16, (52, 52, 54))
    cv.rect(x + 118, y + 34, 16, 14, (52, 52, 54))
    cv.tri((x + 40, y + 48), (x + 54, y + 20), (x + 68, y + 48), ORANGE)
    cv.tri((x + 50, y + 48), (x + 58, y + 30), (x + 66, y + 48), YELLOW)
    cv.circle(x + 52, y + 16, 7, GREY)
    cv.circle(x + 62, y + 10, 5, GREY_L)
    # tanker 2 (right)
    cv.rect(x + 176, y + 52, 110, 14, (70, 70, 74))
    cv.rect(x + 252, y + 40, 14, 12, (70, 70, 74))
    cv.tri((x + 210, y + 52), (x + 220, y + 34), (x + 230, y + 52), ORANGE)
    # waves
    for wx in range(x + 8, x + w - 8, 26):
        cv.line(wx, y + 72, wx + 12, y + 72, (140, 180, 210))
        cv.line(wx + 6, y + 80, wx + 18, y + 80, (140, 180, 210))
    cv.rect(x, y + h - 3, w, 3, GOLD)

def art_kyiv(cv, x, y, w, h):
    cv.rect(x, y, w, h, SKY)
    cv.circle(x + 30, y + 22, 12, YELLOW)
    cv.circle(x + 250, y + 18, 9, WHITE)
    cv.circle(x + 266, y + 24, 12, WHITE)
    cv.circle(x + 284, y + 18, 9, WHITE)
    # hills
    cv.tri((x, y + h), (x + 120, y + 52), (x + 250, y + h), GREEN_L)
    cv.tri((x + 180, y + h), (x + 280, y + 60), (x + w, y + h), GREEN)
    # dashed front line
    for dx in range(x + 8, x + w - 8, 18):
        cv.hline(dx, dx + 9, y + 66, NAVY)
    # dove: body, head, raised wing, tail fan, beak
    cv.circle(x + 150, y + 36, 14, WHITE)
    cv.circle(x + 166, y + 26, 7, WHITE)
    cv.tri((x + 171, y + 24), (x + 180, y + 27), (x + 171, y + 30), ORANGE)
    cv.tri((x + 140, y + 34), (x + 150, y + 10), (x + 158, y + 32),
           (178, 198, 216))
    cv.tri((x + 136, y + 40), (x + 120, y + 42), (x + 136, y + 46), WHITE)
    cv.tri((x + 138, y + 44), (x + 124, y + 52), (x + 140, y + 48), WHITE)
    # olive branch
    cv.line(x + 196, y + 44, x + 226, y + 56, GREEN)
    cv.circle(x + 204, y + 48, 4, GREEN)
    cv.circle(x + 214, y + 52, 4, GREEN)
    cv.circle(x + 224, y + 56, 4, GREEN)
    cv.rect(x, y + h - 3, w, 3, GOLD)

ART = {'spain': art_spain, 'hormuz': art_hormuz, 'kyiv': art_kyiv}

# ---- secondary icons (46x46 tiles, own drawing) ----------------------
def icon_tile(cv, x, y, bg):
    cv.rect(x, y, 46, 46, bg)
    cv.rect(x, y, 46, 46, NAVY)  # border via inner fill trick: redraw below
    cv.rect(x + 1, y + 1, 44, 44, bg)

def icon_crescent(cv, x, y):
    icon_tile(cv, x, y, TEAL)
    cv.circle(x + 22, y + 23, 13, GOLD_L)
    cv.circle(x + 27, y + 20, 11, TEAL)

def icon_gavel(cv, x, y):
    icon_tile(cv, x, y, BROWN)
    # diagonal head: staircase of blocks
    for i in range(5):
        cv.rect(x + 20 + i * 3, y + 8 + i * 3, 7, 7, (232, 220, 190))
    cv.line(x + 12, y + 36, x + 30, y + 16, (232, 220, 190))
    cv.line(x + 13, y + 37, x + 31, y + 17, (232, 220, 190))
    cv.rect(x + 8, y + 36, 12, 4, (232, 220, 190))

def icon_scales(cv, x, y):
    icon_tile(cv, x, y, PURPLE)
    cv.vline(x + 23, y + 8, y + 36, WHITE)
    cv.hline(x + 10, x + 36, y + 10, WHITE)
    cv.tri((x + 8, y + 22), (x + 16, y + 22), (x + 12, y + 12), WHITE)
    cv.tri((x + 30, y + 22), (x + 38, y + 22), (x + 34, y + 12), WHITE)
    cv.hline(x + 14, x + 32, y + 38, WHITE)

def icon_warning(cv, x, y):
    icon_tile(cv, x, y, YELLOW)
    cv.tri((x + 23, y + 7), (x + 40, y + 38), (x + 6, y + 38), RED)
    cv.text('!', x + 20, y + 16, 2, WHITE)

def icon_waves(cv, x, y):
    icon_tile(cv, x, y, BLUE)
    for wy in (14, 22, 30):
        for wx in range(x + 7, x + 39, 12):
            cv.line(wx, y + wy, wx + 6, y + wy, WHITE)
            cv.line(wx + 3, y + wy + 3, wx + 9, y + wy + 3, WHITE)

def icon_storm(cv, x, y):
    icon_tile(cv, x, y, GREY)
    cv.circle(x + 16, y + 18, 8, WHITE)
    cv.circle(x + 26, y + 14, 9, WHITE)
    cv.circle(x + 32, y + 20, 7, WHITE)
    cv.line(x + 22, y + 26, x + 17, y + 34, YELLOW)
    cv.line(x + 17, y + 34, x + 23, y + 34, YELLOW)
    cv.line(x + 23, y + 34, x + 18, y + 42, YELLOW)

def icon_quake(cv, x, y):
    icon_tile(cv, x, y, (90, 60, 40))
    cv.tri((x + 23, y + 8), (x + 40, y + 38), (x + 6, y + 38), BROWN)
    cv.tri((x + 23, y + 8), (x + 29, y + 18), (x + 17, y + 18), WHITE)
    cv.line(x + 12, y + 40, x + 18, y + 34, RED)
    cv.line(x + 18, y + 34, x + 24, y + 40, RED)

def icon_f1(cv, x, y):
    icon_tile(cv, x, y, RED)
    cv.rect(x + 6, y + 18, 3, 10, WHITE)   # rear wing
    cv.rect(x + 10, y + 24, 26, 6, WHITE)  # low body
    cv.rect(x + 28, y + 18, 6, 6, WHITE)   # driver helmet
    cv.rect(x + 36, y + 26, 4, 4, WHITE)   # nose
    cv.circle(x + 14, y + 32, 5, BLACK)
    cv.circle(x + 32, y + 32, 5, BLACK)
    cv.circle(x + 14, y + 32, 2, GREY_L)
    cv.circle(x + 32, y + 32, 2, GREY_L)

def icon_bank(cv, x, y):
    icon_tile(cv, x, y, NAVY)
    cv.tri((x + 23, y + 7), (x + 40, y + 17), (x + 6, y + 17), GOLD_L)
    for cx in (12, 20, 28):
        cv.rect(x + cx, y + 20, 4, 14, WHITE)
    cv.rect(x + 8, y + 36, 30, 3, WHITE)

ICONS = {'crescent': icon_crescent, 'gavel': icon_gavel,
         'scales': icon_scales, 'warning': icon_warning,
         'waves': icon_waves, 'storm': icon_storm,
         'quake': icon_quake, 'f1': icon_f1, 'bank': icon_bank}

# ---- draw ------------------------------------------------------------
def draw(cv):
    # masthead
    cv.rect(0, 0, W, 100, NAVY)
    cv.text('THE WORLD TODAY', 24, 12, 2, GOLD_L)
    cv.text('SUNDAY 29 NOVEMBER 2026', 24, 40, 4, WHITE)
    cv.text('52 STORIES', 824, 12, 3, GOLD_L)
    cv.text('7 REGIONS · ONE PAGE', 772, 44, 2, GOLD_L)
    cv.text('EVERY STORY ON THIS PAGE HAPPENED, OR WAS FIRST REPORTED, '
            'ON THIS DAY.', 24, 80, 1, (200, 205, 220))
    cv.rect(0, 100, W, 3, GOLD)

    # headlines
    cols = [24, 352, 680]
    for i, hd in enumerate(HEADLINES):
        x = cols[i]
        ART[hd['art']](cv, x, 108, 320, 92)
        cv.text(hd['tag'], x, 206, 1, RED)
        ty = 224
        for ln in hd['title']:
            cv.text(ln, x, ty, 3, INK)
            ty += 25
        cv.para(hd['body'], x, 276, 2, 320, 16, 4, INK)
        cv.rect(x, 348, 320, 2, NAVY)

    # secondary: 3 rows x 3 cols
    for r in range(3):
        for c in range(3):
            s = SECONDARY[r * 3 + c]
            x = cols[c]
            y = 360 + r * 74
            ICONS[s['icon']](cv, x, y)
            tx = x + 56
            cv.text(s['tag'], tx, y + 1, 1, RED)
            cv.para(s['title'], tx, y + 12, 2, 264, 15, 2, INK)
            cv.para(s['body'], tx, y + 44, 1, 264, 9, 3, MUTED)

    # by the numbers
    cv.rect(24, 584, 976, 2, RED)
    cv.text('BY THE', 24, 594, 2, RED)
    cv.text('NUMBERS', 24, 612, 2, RED)
    for i, (num, cap) in enumerate(NUMBERS):
        x = 160 + i * 210
        cv.text(num, x, 592, 3, NAVY)
        cv.para(cap, x, 620, 1, 200, 9, 2, MUTED)

    # UTC timeline
    cv.rect(24, 640, 976, 2, NAVY)
    cv.text('THE DAY', 24, 650, 2, NAVY)
    cv.text('IN UTC', 24, 668, 2, NAVY)
    for i, (t, txt) in enumerate(TIMELINE):
        x = 160 + i * 210
        cv.text(t, x, 650, 2, RED)
        cv.para(txt, x, 672, 1, 200, 9, 2, INK)

    # briefs
    cv.rect(24, 696, 976, 3, RED)
    cv.text('ALSO ON SUNDAY 29 NOVEMBER - 40 MORE STORIES', 24, 706, 2, NAVY)
    for i, b in enumerate(BRIEFS):
        col = 0 if i < 20 else 1
        row = i if i < 20 else i - 20
        x = 24 if col == 0 else 524
        y = 734 + row * 13
        cv.text('%d. %s' % (13 + i, b), x, y, 1, INK)

    # footer
    cv.rect(24, 998, 976, 2, NAVY)
    cv.text('SOURCES: REUTERS, AP, AL JAZEERA, BBC, CNN, FT, UN, YONHAP, '
            'AAP, GUARDIAN. ORIGINAL DRAWINGS.', 24, 1006, 1, MUTED)
    cv.text('ALL STORIES HAPPENED OR WERE FIRST REPORTED ON SUNDAY '
            '29 NOVEMBER 2026. DISPUTED CLAIMS ARE ATTRIBUTED.',
            24, 1016, 1, MUTED)

def check_fits():
    assert len(HEADLINES) == 3 and len(SECONDARY) == 9
    assert len(NUMBERS) == 4 and len(TIMELINE) == 4
    assert len(BRIEFS) == 40, 'briefs: %d' % len(BRIEFS)
    assert 3 + 9 + 40 == N_STORIES == 52
    for hd in HEADLINES:
        for ln in hd['title']:
            assert text_w(ln, 3) <= 328, 'headline title too wide: %r' % ln
        assert len(wrap_text(hd['body'], 2, 320)) <= 4, hd['body']
    for s in SECONDARY:
        assert text_w(s['tag'], 1) <= 264, s['tag']
        assert len(wrap_text(s['title'], 2, 264)) <= 2, s['title']
        assert len(wrap_text(s['body'], 1, 264)) <= 3, s['body']
    for num, cap in NUMBERS:
        assert text_w(num, 3) <= 200, num
        assert len(wrap_text(cap, 1, 200)) <= 2, cap
    for t, txt in TIMELINE:
        assert len(wrap_text(txt, 1, 200)) <= 2, txt
    for b in BRIEFS:
        assert text_w(b, 1) + text_w('52. ', 1) <= 492, 'brief too long: %r' % b
    assert text_w('SUNDAY 29 NOVEMBER 2026', 4) <= 700
    assert text_w('ALSO ON SUNDAY 29 NOVEMBER - 40 MORE STORIES', 2) <= 976

# ---- PNG writer (stdlib only, deterministic) -------------------------
def _chunk(typ, data):
    out = struct.pack('>I', len(data)) + typ + data
    out += struct.pack('>I', zlib.crc32(typ + data) & 0xFFFFFFFF)
    return out

def png_bytes(cv):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += cv.px[y * W * 3:(y + 1) * W * 3]
    ihdr = struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0)
    return (b'\x89PNG\r\n\x1a\n' + _chunk(b'IHDR', ihdr)
            + _chunk(b'IDAT', zlib.compress(bytes(raw), 9))
            + _chunk(b'IEND', b''))

def main():
    check_fits()
    cv = CV()
    draw(cv)
    data = png_bytes(cv)
    outdir = os.environ.get('MAKEFUN_OUTPUT_DIR', '.')
    path = os.path.join(outdir, 'entry.png')
    with open(path, 'wb') as f:
        f.write(data)
    import hashlib
    print('wrote %s %d bytes sha256=%s'
          % (path, len(data), hashlib.sha256(data).hexdigest()))

if __name__ == '__main__':
    main()
