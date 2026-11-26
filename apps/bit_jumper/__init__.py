# Bit Jumper - an 80s arcade style jump & run. Bit, a small robot, runs and
# jumps through three side-scrolling levels to the checkered goal flag:
#   1 MEADOW  (day)     small gaps, slow blobs
#   2 SUNSET  (dusk)    wider gaps, spikes, spiky beetles, moving platforms
#   3 CASTLE  (night)   long jumps, bats, lifts, spike strips
#
# QwSTPad:  LEFT / RIGHT  run       A (or X)  jump, hold for higher jumps
#           B (or Y) held  sprint   +  start / pause   -  (paused) quit,
#                                                      (title) leave the app
# Without a pad: badge A = left, C = right, B = jump, DOWN = sprint, UP = +.
#
# Stomp blobs and bats from above; spiky beetles must be jumped over. Bump
# blocks from below: [*] blocks hold coins, a battery (shield, survives one
# hit) or a heart (extra life). Bricks break. 100 coins = extra life. One
# checkpoint flag per level. The pad's four LEDs show the lives left.
# Top five scores with initials are kept in /state/bit_jumper.json.
# After 5 minutes without input, or when the battery runs low, the badge goes
# to sleep (powersave.py); A/B/C/UP/DOWN wake it.

APP_DIR = "/system/apps/bit_jumper"

import sys
import os

os.chdir(APP_DIR)
sys.path.insert(0, APP_DIR)

import math
import random
from badgeware import State
import powersave

badge.mode(LORES | VSYNC)
screen.antialias = image.OFF

W = screen.width            # 160
H = screen.height           # 120
T = 8                       # tile size
ROWS = 15
HUD_H = 9

# ---- colours --------------------------------------------------------------------

BLACK = (0, 0, 0)
WHITE = (240, 240, 240)
RED = (255, 60, 60)
YELLOW = (255, 230, 60)
CYAN = (60, 210, 255)
GREEN = (70, 220, 90)
ORANGE = (255, 140, 40)
GREY = (130, 130, 150)
MAGENTA = (255, 60, 190)

_colors = {}


def col(rgb):
    c = _colors.get(rgb)
    if c is None:
        c = _colors[rgb] = color.rgb(*rgb)
    return c


def make_sprite(rows, pal, flip=False):
    # rows of palette characters, "." = transparent
    if flip:
        rows = ["".join(reversed(r)) for r in rows]
    w, h = len(rows[0]), len(rows)
    img = image(w, h)
    for y, row in enumerate(rows):
        x = 0
        while x < w:
            ch = row[x]
            if ch == ".":
                x += 1
                continue
            start = x
            while x < w and row[x] == ch:
                x += 1
            img.pen = col(pal[ch])
            img.rectangle(start, y, x - start, 1)
    return img

# ---- 5x7 font (same as Astro Alien) -----------------------------------------------

FONT = {
    "0": (14, 17, 19, 21, 25, 17, 14), "1": (4, 12, 4, 4, 4, 4, 14),
    "2": (14, 17, 1, 2, 4, 8, 31), "3": (31, 2, 4, 2, 1, 17, 14),
    "4": (2, 6, 10, 18, 31, 2, 2), "5": (31, 16, 30, 1, 1, 17, 14),
    "6": (6, 8, 16, 30, 17, 17, 14), "7": (31, 1, 2, 4, 8, 8, 8),
    "8": (14, 17, 17, 14, 17, 17, 14), "9": (14, 17, 17, 15, 1, 2, 12),
    "A": (14, 17, 17, 17, 31, 17, 17), "B": (30, 17, 17, 30, 17, 17, 30),
    "C": (14, 17, 16, 16, 16, 17, 14), "D": (28, 18, 17, 17, 17, 18, 28),
    "E": (31, 16, 16, 30, 16, 16, 31), "F": (31, 16, 16, 30, 16, 16, 16),
    "G": (14, 17, 16, 23, 17, 17, 15), "H": (17, 17, 17, 31, 17, 17, 17),
    "I": (14, 4, 4, 4, 4, 4, 14), "J": (7, 2, 2, 2, 2, 18, 12),
    "K": (17, 18, 20, 24, 20, 18, 17), "L": (16, 16, 16, 16, 16, 16, 31),
    "M": (17, 27, 21, 21, 17, 17, 17), "N": (17, 17, 25, 21, 19, 17, 17),
    "O": (14, 17, 17, 17, 17, 17, 14), "P": (30, 17, 17, 30, 16, 16, 16),
    "Q": (14, 17, 17, 17, 21, 18, 13), "R": (30, 17, 17, 30, 20, 18, 17),
    "S": (15, 16, 16, 14, 1, 1, 30), "T": (31, 4, 4, 4, 4, 4, 4),
    "U": (17, 17, 17, 17, 17, 17, 14), "V": (17, 17, 17, 17, 17, 10, 4),
    "W": (17, 17, 17, 21, 21, 21, 10), "X": (17, 17, 10, 4, 10, 17, 17),
    "Y": (17, 17, 17, 10, 4, 4, 4), "Z": (31, 1, 2, 4, 8, 16, 31),
    "-": (0, 0, 0, 31, 0, 0, 0), "=": (0, 0, 31, 0, 31, 0, 0),
    "?": (14, 17, 1, 2, 4, 0, 4), "!": (4, 4, 4, 4, 4, 0, 4),
    ".": (0, 0, 0, 0, 0, 12, 12), ":": (0, 12, 12, 0, 12, 12, 0),
    "<": (2, 4, 8, 16, 8, 4, 2), ">": (8, 4, 2, 1, 2, 4, 8),
    "*": (0, 4, 21, 14, 21, 4, 0), "+": (0, 4, 4, 31, 4, 4, 0),
    "/": (0, 1, 2, 4, 8, 16, 0), "_": (0, 0, 0, 0, 0, 0, 31),
    "x": (0, 0, 17, 10, 4, 10, 17),
}

_glyphs = {}


def glyph(ch, rgb, s):
    key = (ch, rgb, s)
    g = _glyphs.get(key)
    if g is None:
        bits = FONT.get(ch, FONT["?"])
        rows = []
        for b in bits:
            row = "".join("#" * s if b & (16 >> x) else "." * s for x in range(5))
            rows += [row] * s
        g = _glyphs[key] = make_sprite(rows, {"#": rgb})
    return g


def text(s, x, y, rgb=WHITE, sc=1, target=None):
    target = target or screen
    x, y = int(x), int(y)
    for ch in s:
        if ch != " ":
            target.blit(glyph(ch, rgb, sc), vec2(x, y))
        x += 6 * sc


def text_w(s, sc=1):
    return len(s) * 6 * sc - sc


def ctext(s, y, rgb=WHITE, sc=1):
    text(s, (W - text_w(s, sc)) // 2, y, rgb, sc)


def blit(img, x, y):
    screen.blit(img, vec2(int(x), int(y)))


def rect(rgb, x, y, w, h):
    screen.pen = col(rgb)
    screen.rectangle(int(x), int(y), int(w), int(h))

# ---- sprites (own designs) ------------------------------------------------------

HERO_PAL = {"W": (235, 235, 245), "C": (60, 210, 255), "K": (20, 20, 40),
            "R": (255, 60, 60), "O": (255, 140, 40), "G": (140, 140, 165)}
SHIELD_PAL = dict(HERO_PAL, W=(255, 225, 70), G=(220, 160, 40))
_HEAD = ["...R....",
         "...G....",
         ".WWWWWW.",
         ".WCCCCW.",
         ".WCCKCKW"[:8],
         ".WWWWWW."]
HERO_ROWS = {
    "stand": _HEAD + ["OGWWWWGO", "..WWWW..", "..G..G..", ".OO..OO."],
    "walk1": _HEAD + ["OGWWWWGO", "..WWWW..", ".G....G.", "OO....OO"],
    "walk2": _HEAD + ["OGWWWWGO", "..WWWW..", "...GG...", "..OOOO.."],
    "jump": ["...R....", "...G....", "OWWWWWWO", ".WCCCCW.", ".WCCKCKW", ".WWWWWW.",
             ".GWWWWG.", "..WWWW..", ".G....G.", "O......O"],
    "dead": ["...R....", "...G....", ".WWWWWW.", ".WRCCRCW", ".WCRRCRW", ".WWWWWW.",
             "OGWWWWGO", "..WWWW..", ".G....G.", "O......O"],
}


def hero_set(pal):
    s = {}
    for name, rows in HERO_ROWS.items():
        s[name] = (make_sprite(rows, pal), make_sprite(rows, pal, True))   # right, left
    return s


HERO = hero_set(HERO_PAL)
HERO_SHIELD = hero_set(SHIELD_PAL)

BLOB_PAL = {"G": (90, 225, 100), "D": (30, 120, 50), "W": WHITE, "K": (10, 30, 10)}
BLOB = [make_sprite(r, BLOB_PAL) for r in (
    ["........", "..GGGG..", ".GGGGGG.", "GWKGGWKG", "GGGGGGGG", "GDGGGGDG", "GGGGGGGG", ".GG..GG."],
    ["........", "........", ".GGGGGG.", "GWKGGWKG", "GGGGGGGG", "GDGGGGDG", "GGGGGGGG", "GGGGGGGG"])]
BLOB_FLAT = make_sprite(["........"] * 6 + [".GGGGGG.", "GDWKWKDG"], BLOB_PAL)

SPIKY_PAL = {"R": (225, 60, 60), "Y": (255, 230, 60), "K": (30, 10, 10), "W": WHITE}
SPIKY = [make_sprite(r, SPIKY_PAL) for r in (
    [".Y.Y.Y..", "YRYRYRY.", ".RRRRRR.", "RRRRRRRR", "RWKRRWKR", "RRRRRRRR", "RRRRRRRR", ".K.KK.K."],
    ["..Y.Y.Y.", ".YRYRYRY", ".RRRRRR.", "RRRRRRRR", "RWKRRWKR", "RRRRRRRR", "RRRRRRRR", "K.K..K.K"])]

BAT_PAL = {"P": (175, 95, 255), "Y": (255, 230, 60)}
BAT = [make_sprite(r, BAT_PAL) for r in (
    ["P......P", "PP.PP.PP", ".PYPPYP.", "..PPPP..", "...PP...", "........"],
    ["........", "...PP...", ".PYPPYP.", "PPPPPPPP", "P..PP..P", "........"])]
BAT_FALL = make_sprite(["........", "...PP...", ".PPPPPP.", "PP.PP.PP", "P......P", "........"], BAT_PAL)

COIN_PAL = {"Y": (255, 210, 40), "L": (255, 250, 190), "D": (190, 120, 10)}
COIN = [make_sprite(r, COIN_PAL) for r in (
    [".YYYY.", "YLYYDY", "YLYYDY", "YLYYDY", "YLYYDY", "YLYYDY", "YLYYDY", ".YYYY."],
    ["..YY..", ".YLDY.", ".YLDY.", ".YLDY.", ".YLDY.", ".YLDY.", ".YLDY.", "..YY.."],
    ["..Y...", "..L...", "..L...", "..L...", "..L...", "..L...", "..L...", "..Y..."])]
COIN_SEQ = (0, 1, 2, 1)
COIN_HUD = make_sprite([".YY.", "YLDY", "YLDY", "YLDY", "YLDY", ".YY."], COIN_PAL)
HEART = make_sprite([".RR.RR.", "RRRRRRR", "RRRRRRR", ".RRRRR.", "..RRR..", "...R..."], {"R": RED})
BATTERY = make_sprite(["..GG..", ".YYYY.", ".YWYY.", ".YWYY.", ".YYYY.", ".YYYY.", ".YYYY.", ".YYYY."],
                      {"G": GREY, "Y": YELLOW, "W": WHITE})
MOON = make_sprite(["...MMM....", ".MMMM.....", ".MMM......", "MMM.......", "MMM.......",
                    "MMM.......", "MMMM......", ".MMMM...M.", ".MMMMMMMM.", "...MMMM..."],
                   {"M": (240, 235, 200)})
CLOUD = make_sprite(["....WWWW........", "..WWWWWWWW..WW..", ".WWWWWWWWWWWWWW.",
                     "WWWWWWWWWWWWWWWW", "WWWWWWWWWWWWWWWW", ".WWWWWWWWWWWWWW."],
                    {"W": (245, 245, 255)})

# ---- tiles ------------------------------------------------------------------------

EMPTY, GROUND, BRICK, QCOIN, QSHIELD, QHEART, USED, STONE, SPIKE, PLAT, COINT, FILL = range(12)
DYNAMIC = (BRICK, QCOIN, QSHIELD, QHEART, USED, COINT)
CHUNK = 4                   # columns per pre-rendered chunk
SOLID = bytearray(12)
for _t in (GROUND, BRICK, QCOIN, QSHIELD, QHEART, USED, STONE, FILL):
    SOLID[_t] = 1
CODE = {"b": BRICK, "?": QCOIN, "!": QSHIELD, "h": QHEART, "X": STONE,
        "^": SPIKE, "=": PLAT, "o": COINT}

TILE_ROWS = {
    GROUND: ["GGGGGGGG", "GgGGgGGg", "gBgBBgBg", "BBBBBBBB", "BbBBBBbB", "BBBBBBBB", "BBBbBBBB", "BBBBBBBB"],
    FILL: ["BBBBBBBB", "BbBBBBBB", "BBBBBbBB", "BBBBBBBB", "BBbBBBBB", "BBBBBBbB", "BBBBBBBB", "BbBBBBBB"],
    BRICK: ["OOOOOOOD", "OOOOOOOD", "DDDDDDDD", "OOODOOOO", "OOODOOOO", "DDDDDDDD", "OOOOOOOD", "OOOOOOOD"],
    QCOIN: ["LLLLLLLD", "LTTTTTTD", "LTTYTTTD", "LTYYYTTD", "LTTYTTTD", "LTTTTTTD", "LTTTTTTD", "DDDDDDDD"],
    USED: ["MMMMMMMN", "MNMMMMNN", "MMMMMMMN", "MMMMMMMN", "MMMMMMMN", "MMMMMMMN", "MNMMMMNN", "NNNNNNNN"],
    STONE: ["LLLLLLLD", "LSSSSSSD", "LSSSSSSD", "LSSSSSSD", "LSSSSSSD", "LSSSSSSD", "LSSSSSSD", "DDDDDDDD"],
    SPIKE: ["........", "........", ".W...W..", ".W...W..", "WSW.WSW.", "WSW.WSW.", "SSSSSSSS", "SSSSSSSS"],
    PLAT: ["OOOOOOOO", "ODODODOD", "DDDDDDDD", "........", "........", "........", "........", "........"],
}
# the blinking star on [*] blocks
QBLINK = ["LLLLLLLD", "LTTTTTTD", "LTTWTTTD", "LTWWWTTD", "LTTWTTTD", "LTTTTTTD", "LTTTTTTD", "DDDDDDDD"]

THEMES = (
    # day meadow
    dict(sky=(110, 170, 255), hill1=(70, 170, 90), hill2=(45, 140, 75), clouds=True, stars=False,
         G=(80, 205, 70), g=(40, 150, 50), B=(170, 100, 50), b=(120, 70, 30),
         O=(205, 95, 45), D=(95, 45, 20)),
    # sunset hills
    dict(sky=(250, 140, 100), hill1=(160, 85, 140), hill2=(120, 60, 115), clouds=True, stars=False,
         G=(195, 180, 70), g=(140, 130, 50), B=(150, 80, 60), b=(100, 50, 40),
         O=(175, 90, 90), D=(80, 40, 40)),
    # night castle
    dict(sky=(14, 16, 44), hill1=(34, 34, 78), hill2=(24, 24, 60), clouds=False, stars=True,
         G=(125, 125, 155), g=(90, 90, 120), B=(72, 72, 98), b=(50, 50, 72),
         O=(115, 85, 145), D=(52, 36, 72)),
)
BLOCK_PAL = {"L": (120, 240, 230), "T": (30, 170, 170), "D": (10, 80, 90), "Y": YELLOW, "W": WHITE,
             "M": (150, 120, 100), "N": (90, 65, 50), "S": (150, 150, 170), "O": (190, 120, 60)}
STONE_PAL = {"L": (200, 200, 215), "S": (150, 150, 170), "D": (85, 85, 105), "W": WHITE}


def make_tiles(theme):
    th = THEMES[theme]
    pal = dict(BLOCK_PAL, G=th["G"], g=th["g"], B=th["B"], b=th["b"], O=th["O"], D=th["D"])
    imgs = [None] * 12
    for code in (GROUND, FILL, BRICK):
        imgs[code] = make_sprite(TILE_ROWS[code], pal)
    imgs[QCOIN] = imgs[QSHIELD] = imgs[QHEART] = make_sprite(TILE_ROWS[QCOIN], BLOCK_PAL)
    imgs[USED] = make_sprite(TILE_ROWS[USED], BLOCK_PAL)
    imgs[STONE] = make_sprite(TILE_ROWS[STONE], STONE_PAL)
    imgs[SPIKE] = make_sprite(TILE_ROWS[SPIKE], STONE_PAL)
    imgs[PLAT] = make_sprite(TILE_ROWS[PLAT], {"O": (200, 140, 70), "D": (120, 75, 35)})
    blink = make_sprite(QBLINK, BLOCK_PAL)
    return imgs, blink


def make_band(total, hill_w, h, spacing, rgb):
    # a strip of hills that tiles seamlessly every `total` pixels
    img = image(total, h)
    img.pen = col(rgb)
    for k in range(total // spacing):
        x0 = k * spacing + (spacing - hill_w) // 2
        for y in range(h):
            d = (h - y) / h
            hw = int(hill_w / 2 * (1 - d * d) ** 0.5)
            if hw > 0:
                img.rectangle(x0 + hill_w // 2 - hw, y, hw * 2, 1)
    return img


def make_backdrop(theme):
    th = THEMES[theme]
    return (make_band(320, 64, 30, 80, th["hill2"]), make_band(280, 44, 20, 56, th["hill1"]))


def draw_stars():
    # single pixels: much cheaper than blitting a mostly empty star image
    screen.pen = col((200, 200, 230))
    for x, y in STARS[:16]:
        screen.rectangle(x, y, 1, 1)
    screen.pen = col((120, 120, 160))
    for x, y in STARS[16:]:
        screen.rectangle(x, y, 1, 1)

# ---- levels ---------------------------------------------------------------------
# ground: (x0, x1[, top row])   tiles: (x, row, "string")   cols: (x, height)
# stairs: (x, height, +1 up / -1 down)   enemies: (kind, x, row)
# plats: (x, row, width, axis "x"/"y", travel in tiles, speed px/tick)

LEVELS = (
    dict(name="MEADOW", theme=0, time=250, width=176, check=88, goal=168, speed=0.4,
         ground=[(0, 30), (33, 58), (61, 98), (101, 121), (124, 176)],
         tiles=[(10, 9, "b?b!b"), (12, 5, "?"), (19, 11, "ooo"), (30, 9, "ooo"), (36, 11, "oo"),
                (40, 9, "b?b"), (58, 9, "ooo"), (66, 9, "b?bb?b"), (66, 8, "oooooo"),
                (80, 11, "ooo"), (94, 9, "?"), (98, 9, "ooo"), (104, 9, "b?b"),
                (140, 9, "b?b?b"), (142, 5, "h")],
         cols=[(48, 2), (54, 3), (84, 2)],
         stairs=[(117, 4, 1), (124, 4, -1), (156, 5, 1)],
         enemies=[("blob", 22, 12), ("blob", 42, 12), ("blob", 51, 12), ("blob", 68, 8),
                  ("blob", 72, 12), ("blob", 76, 12), ("blob", 91, 12), ("blob", 108, 12),
                  ("blob", 134, 12), ("blob", 138, 12), ("blob", 146, 12)],
         plats=[]),
    dict(name="SUNSET", theme=1, time=220, width=196, check=100, goal=188, speed=0.5,
         ground=[(0, 22), (26, 50), (54, 62), (72, 100), (80, 88, 11), (104, 120), (124, 150),
                 (154, 162), (166, 196)],
         tiles=[(8, 9, "b!b?b"), (22, 10, "oooo"), (30, 9, "?b?"), (31, 5, "b"),
                (64, 8, "ooooo"), (90, 12, "^^^"), (96, 12, "^"), (106, 10, "==="),
                (111, 8, "===="), (111, 7, "oooo"), (116, 6, "==="), (116, 5, "ooo"),
                (131, 8, "b?bb"), (132, 12, "^^^^"), (141, 9, "h"), (170, 9, "b?b")],
         cols=[(40, 2), (46, 3), (128, 2), (146, 3)],
         stairs=[(178, 5, 1)],
         enemies=[("blob", 14, 12), ("spiky", 34, 12), ("spiky", 43, 12), ("spiky", 76, 12),
                  ("blob", 84, 10), ("blob", 108, 12), ("blob", 114, 12), ("blob", 125, 12),
                  ("blob", 138, 12), ("spiky", 170, 12), ("blob", 174, 12)],
         plats=[(50, 11, 2, "x", 2, 0.5), (63, 11, 3, "x", 6, 0.6)]),
    dict(name="CASTLE", theme=2, time=200, width=216, check=104, goal=208, speed=0.6,
         ground=[(0, 20), (25, 40), (50, 64, 9), (70, 98), (104, 112), (124, 150), (155, 176),
                 (181, 216)],
         tiles=[(8, 9, "b!b"), (20, 10, "ooooo"), (28, 9, "?b?"), (56, 8, "^^"), (60, 5, "?"),
                (74, 12, "^^^"), (78, 8, "bbhbb"), (84, 12, "^^^"), (88, 9, "?"),
                (106, 9, "b!b"), (130, 12, "^^"), (140, 12, "^^"), (157, 7, "bb?bbbb"),
                (158, 12, "^^^^"), (186, 9, "b?b?b")],
         cols=[(128, 2), (135, 3), (145, 4)],
         stairs=[(196, 6, 1)],
         enemies=[("blob", 12, 12), ("bat", 30, 7), ("spiky", 34, 12), ("bat", 48, 6),
                  ("blob", 52, 8), ("spiky", 61, 8), ("bat", 72, 6), ("blob", 80, 12),
                  ("spiky", 90, 12), ("bat", 100, 7), ("blob", 108, 12), ("bat", 120, 6),
                  ("blob", 137, 12), ("spiky", 147, 12), ("bat", 160, 6),
                  ("bat", 170, 8), ("blob", 185, 12), ("spiky", 190, 12), ("bat", 195, 5)],
         plats=[(44, 12, 2, "y", 5, 0.5), (64, 9, 2, "x", 4, 0.6), (99, 11, 2, "x", 3, 0.7),
                (113, 11, 2, "y", 4, 0.6), (118, 9, 2, "x", 4, 0.7), (177, 12, 2, "y", 4, 0.6)]),
)


def build_level(L):
    w = L["width"]
    g = bytearray(w * ROWS)
    for seg in L["ground"]:
        top = seg[2] if len(seg) > 2 else 13
        for x in range(seg[0], seg[1]):
            for y in range(top, ROWS):
                g[y * w + x] = GROUND
    def column(x, h):
        for y in range(13 - h, 13):
            g[y * w + x] = STONE
    for x, h in L["cols"]:
        column(x, h)
    for x, h, d in L["stairs"]:
        for i in range(h):
            column(x + i, i + 1 if d > 0 else h - i)
    for x, y, s in L["tiles"]:
        for i, ch in enumerate(s):
            if ch != " ":
                g[y * w + x + i] = CODE[ch]
    g[12 * w + L["goal"]] = STONE         # base of the goal pole
    return g

# ---- input: QwSTPad plus the badge's own buttons ----------------------------------


class Input:
    def __init__(self):
        self.drv = None
        self.next_try = 0
        self.held = set()
        self.prev = set()
        self.leds = None

    def _connect(self):
        self.drv = None
        try:
            from machine import I2C
            import qwstpad
            i2c = I2C()
            found = i2c.scan()
            for addr in (0x21, 0x25, 0x27, 0x23):
                if addr not in found:
                    continue
                if addr == 0x23:
                    try:
                        if i2c.readfrom_mem(0x23, 0x86, 1)[0] == 0x92:
                            continue        # that's an LTR-559 light sensor
                    except Exception:
                        pass
                self.drv = qwstpad.QwSTPad(i2c, addr)
                self.leds = None
                return
        except Exception:
            self.drv = None

    def poll(self, now):
        self.prev = self.held
        h = set()
        if self.drv is None and now >= self.next_try:
            self.next_try = now + 2000
            self._connect()
        if self.drv is not None:
            try:
                for k, v in self.drv.read_buttons().items():
                    if v:
                        h.add(k)
            except Exception:
                self.drv = None
        if badge.held(BUTTON_A):
            h.add("L")
        if badge.held(BUTTON_C):
            h.add("R")
        if badge.held(BUTTON_B):
            h.add("A")
        if badge.held(BUTTON_DOWN):
            h.add("B")
        if badge.held(BUTTON_UP):
            h.add("+")
        self.held = h

    def end_tick(self):
        self.prev = self.held

    def down(self, k):
        return k in self.held

    def hit(self, k):
        return k in self.held and k not in self.prev

    def jump_hit(self):
        return self.hit("A") or self.hit("X")

    def jump_down(self):
        return "A" in self.held or "X" in self.held

    def run_down(self):
        return "B" in self.held or "Y" in self.held

    def set_leds(self, mask):
        if self.drv is None or mask == self.leds:
            return
        try:
            for i in range(4):
                self.drv.set_led(i + 1, bool(mask & (1 << i)))
            self.leds = mask
        except Exception:
            self.drv = None


inp = Input()

# ---- high scores ----------------------------------------------------------------

DEFAULT_SCORES = [[30000, "BIT"], [20000, "ROB"], [15000, "JMP"], [10000, "PIX"], [5000, "ACE"]]
store = {"scores": [list(e) for e in DEFAULT_SCORES]}
try:
    State.load("bit_jumper", store)
except Exception:
    pass
try:
    scores = sorted([[int(s), str(n)[:3]] for s, n in store["scores"]], key=lambda e: -e[0])[:5]
    while len(scores) < 5:
        scores.append([0, "---"])
except Exception:
    scores = [list(e) for e in DEFAULT_SCORES]


def qualifies(score):
    return score > 0 and score > scores[-1][0]


def add_score(score, name):
    scores.append([score, name])
    scores.sort(key=lambda e: -e[0])
    del scores[5:]
    store["scores"] = scores
    try:
        State.save("bit_jumper", store)
    except Exception:
        pass
    return [i for i, e in enumerate(scores) if e[0] == score and e[1] == name][0]

# ---- the game -------------------------------------------------------------------

MAX_LIVES = 4
GRAVITY = 0.22
MAX_FALL = 4.0
WALK = 1.2
RUN = 2.0
JUMP = 4.0
JUMP_RUN_BONUS = 0.35
JUMP_CUT = -1.6
PW, PH = 6, 10              # player hitbox


class Platform:
    def __init__(self, x, row, w, axis, travel, speed):
        self.x0, self.y0 = x * T, row * T
        self.x, self.y = float(self.x0), float(self.y0)
        self.w = w * T
        self.axis = axis
        self.travel = travel * T
        self.speed = speed
        self.dir = 1 if axis == "x" else -1    # lifts start going up
        self.dx = self.dy = 0

    def update(self):
        ox, oy = self.x, self.y
        if self.axis == "x":
            self.x += self.speed * self.dir
            if self.x >= self.x0 + self.travel or self.x <= self.x0:
                self.dir = -self.dir
        else:
            self.y += self.speed * self.dir
            if self.y <= self.y0 - self.travel or self.y >= self.y0:
                self.dir = -self.dir
        self.dx, self.dy = self.x - ox, self.y - oy


class Enemy:
    def __init__(self, kind, x, row, speed):
        self.kind = kind
        self.x = float(x * T)
        self.h = 6 if kind == "bat" else 8
        self.y = float(row * T + (8 - self.h))
        self.base_y = self.y
        self.speed = speed * (1.5 if kind == "bat" else 1)
        self.vx = -self.speed
        self.vy = 0
        self.state = "alive"        # alive, flat, fall
        self.timer = 0
        self.phase = random.random() * 6


class Game:
    def __init__(self):
        self.score = 0
        self.lives = MAX_LIVES
        self.coins = 0
        self.level = 0
        self.checkpoint = False
        self.shield = False
        self.t = 0
        self.paused = False
        self.finished = False
        self.won = False
        self.hud_img = image(W, HUD_H)
        self.hud_key = None
        self.load()

    # -- level set-up --

    def load(self):
        L = self.L = LEVELS[self.level]
        self.grid = build_level(L)
        self.lw = L["width"]
        self.tiles, self.qblink = make_tiles(L["theme"])
        th = THEMES[L["theme"]]
        self.theme = th
        self.far, self.near = make_backdrop(L["theme"])
        self.cache = [self.column(x) for x in range(self.lw)]
        # tiles that never change are pre-rendered into chunks of CHUNK columns;
        # the rest (coins, bricks, bonus blocks) are drawn one by one
        self.dyn = [[e for e in c if e[1] in DYNAMIC] for c in self.cache]
        self.chunks = [self.build_chunk(i) for i in range((self.lw + CHUNK - 1) // CHUNK)]
        self.dormant = sorted([Enemy(k, x, r, L["speed"]) for k, x, r in L["enemies"]],
                              key=lambda e: e.x)
        self.enemies = []
        self.plats = [Platform(*p) for p in L["plats"]]
        self.items = []
        self.parts = []
        self.pops = []
        self.bumps = {}
        self.time = L["time"]
        self.tsub = 0
        start = L["check"] if self.checkpoint else 2
        self.px = float(start * T + 1)
        self.py = float(self.ground_below(start) * T - PH)
        self.vx = self.vy = 0.0
        self.face = 0               # 0 right, 1 left
        self.on_ground = True
        self.coyote = 0
        self.jbuf = 0
        self.inv = 0
        self.anim = 0.0
        self.plat = None
        self.flag_y = 3 * T + 2
        self.cam = max(0.0, min(self.px - 48, self.lw * T - W))
        self.state = "intro"
        self.timer = 150
        self.tally = 0

    def ground_below(self, tx):
        for ty in range(2, ROWS):
            if SOLID[self.grid[ty * self.lw + tx]]:
                return ty
        return 13

    def column(self, x):
        out = []
        g, w = self.grid, self.lw
        for y in range(ROWS):
            t = g[y * w + x]
            if t:
                if t == GROUND and y > 0 and g[(y - 1) * w + x] in (GROUND, FILL):
                    t = FILL
                    g[y * w + x] = FILL
                out.append((y, t))
        return out

    def build_chunk(self, i):
        # cropped to the rows that hold static tiles: blit cost grows with area
        cols = range(i * CHUNK, min(self.lw, (i + 1) * CHUNK))
        rows = [ty for cx in cols for ty, code in self.cache[cx] if code not in DYNAMIC]
        if not rows:
            return None, 0
        top = min(rows)
        img = image(CHUNK * T, (ROWS - top) * T)
        for cx in cols:
            for ty, code in self.cache[cx]:
                if code not in DYNAMIC:
                    img.blit(self.tiles[code], vec2((cx - i * CHUNK) * T, (ty - top) * T))
        return img, top * T

    def tile(self, tx, ty):
        if ty < 0 or ty >= ROWS:
            return EMPTY
        if tx < 0 or tx >= self.lw:
            return STONE
        return self.grid[ty * self.lw + tx]

    def set_tile(self, tx, ty, t):
        # only dynamic tiles ever change, so the chunks stay valid
        self.grid[ty * self.lw + tx] = t
        self.cache[tx] = self.column(tx)
        self.dyn[tx] = [e for e in self.cache[tx] if e[1] in DYNAMIC]

    def solid(self, tx, ty):
        return SOLID[self.tile(tx, ty)]

    # -- scoring --

    def add(self, pts, x=None, y=None):
        self.score += pts
        if x is not None:
            self.pops.append([x, y, str(pts), 40])

    def one_up(self, x, y):
        if self.lives < MAX_LIVES:
            self.lives += 1
            self.pops.append([x, y, "1UP", 50])
        else:
            self.add(1000, x, y)

    def get_coin(self, x, y):
        self.coins += 1
        self.add(10)
        if self.coins >= 100:
            self.coins = 0
            self.one_up(x, y)

    # -- one logic tick --

    def tick(self, inp):
        self.t += 1
        if inp.hit("+") and self.state == "play":
            self.paused = not self.paused
        if self.paused:
            if inp.hit("-"):
                self.finished = True
            return
        st = self.state
        if st == "intro":
            self.timer -= 1
            if self.timer <= 0:
                self.state = "play"
        elif st == "play":
            self.play(inp)
        elif st == "dying":
            self.vy = min(MAX_FALL, self.vy + 0.2)
            self.py += self.vy
            self.timer -= 1
            if self.timer <= 0:
                self.lives -= 1
                if self.lives <= 0:
                    self.state = "over"
                    self.timer = 200
                else:
                    self.shield = False
                    self.load()
        elif st == "clear":
            self.clear_tick()
        elif st in ("over", "win"):
            self.timer -= 1
            if self.timer <= 0:
                self.finished = True
        self.step_effects()

    def play(self, inp):
        self.tsub += 1
        if self.tsub >= 60:
            self.tsub = 0
            self.time -= 1
            if self.time <= 0:
                self.die()
                return
        if self.inv > 0:
            self.inv -= 1

        for p in self.plats:
            p.update()
        if self.plat is not None:
            self.px += self.plat.dx
            self.py = self.plat.y - PH

        self.move_player(inp)
        if self.state != "play":
            return
        self.touch_tiles()
        if self.state != "play":
            return
        self.update_enemies()
        if self.state != "play":
            return

        L = self.L
        if not self.checkpoint and self.px >= L["check"] * T:
            self.checkpoint = True
            self.pops.append([self.px - 10, self.py - 10, "CHECK", 60])
        if self.px + PW >= L["goal"] * T - 0.5:       # touching the pole base counts
            self.reach_goal()
        if self.py > H + 8:
            self.die()

        target = self.px - 56
        self.cam = max(self.cam, min(target, self.lw * T - W))

    def move_player(self, inp):
        left, right = inp.down("L"), inp.down("R")
        maxv = RUN if inp.run_down() else WALK
        acc = 0.08 if self.on_ground else 0.05
        if left and not right:
            self.face = 1
            self.vx -= acc * (2 if self.vx > 0 else 1)
            if self.vx < -maxv:
                self.vx = min(self.vx + acc, -maxv)
        elif right and not left:
            self.face = 0
            self.vx += acc * (2 if self.vx < 0 else 1)
            if self.vx > maxv:
                self.vx = max(self.vx - acc, maxv)
        else:
            f = 0.12 if self.on_ground else 0.02
            if self.vx > f:
                self.vx -= f
            elif self.vx < -f:
                self.vx += f
            else:
                self.vx = 0.0

        if inp.jump_hit():
            self.jbuf = 6
        elif self.jbuf > 0:
            self.jbuf -= 1
        if self.on_ground:
            self.coyote = 5
        elif self.coyote > 0:
            self.coyote -= 1
        if self.jbuf > 0 and self.coyote > 0:
            self.vy = -(JUMP + JUMP_RUN_BONUS * min(1.0, abs(self.vx) / RUN))
            self.jbuf = self.coyote = 0
            self.on_ground = False
            self.plat = None
        if not inp.jump_down() and self.vy < JUMP_CUT:
            self.vy = JUMP_CUT
        self.vy = min(MAX_FALL, self.vy + GRAVITY)

        # horizontal
        x = self.px + self.vx
        if x < self.cam:
            x = self.cam
            self.vx = 0.0
        top, bot = int(self.py) // T, int(self.py + PH - 1) // T
        if self.vx > 0:
            tx = int(x + PW - 1) // T
            for ty in range(top, bot + 1):
                if self.solid(tx, ty):
                    x = tx * T - PW
                    self.vx = 0.0
                    break
        elif self.vx < 0:
            tx = int(x) // T
            for ty in range(top, bot + 1):
                if self.solid(tx, ty):
                    x = (tx + 1) * T
                    self.vx = 0.0
                    break
        self.px = x

        # vertical
        old_bottom = self.py + PH
        y = self.py + self.vy
        l, r = int(self.px) // T, int(self.px + PW - 1) // T
        self.on_ground = False
        if self.vy >= 0:
            ty = int(y + PH) // T
            for tx in range(l, r + 1):
                t = self.tile(tx, ty)
                if SOLID[t] or (t == PLAT and old_bottom <= ty * T + 0.5):
                    y = ty * T - PH
                    self.vy = 0.0
                    self.on_ground = True
                    break
            self.plat = None
            if not self.on_ground:
                for p in self.plats:
                    if (old_bottom <= p.y + 1 and y + PH >= p.y and
                            self.px + PW > p.x and self.px < p.x + p.w):
                        y = p.y - PH
                        self.vy = 0.0
                        self.on_ground = True
                        self.plat = p
                        break
        else:
            ty = int(y) // T if y >= 0 else -1
            hit = None
            for tx in range(l, r + 1):
                if self.solid(tx, ty):
                    if hit is None or tx == int(self.px + PW // 2) // T:
                        hit = tx
            if hit is not None:
                y = (ty + 1) * T
                self.vy = 0.0
                self.bump(hit, ty)
        self.py = y
        if self.on_ground:
            self.anim += abs(self.vx) * 0.12

    def bump(self, tx, ty):
        t = self.tile(tx, ty)
        x, y = tx * T, ty * T
        if t == BRICK:
            self.set_tile(tx, ty, EMPTY)
            for dx, dy in ((-0.8, -3), (0.8, -3), (-0.6, -1.8), (0.6, -1.8)):
                self.parts.append([x + 3, y + 3, dx, dy, 60, self.theme["O"]])
            self.add(50)
        elif t in (QCOIN, QSHIELD, QHEART):
            self.set_tile(tx, ty, USED)
            if t == QCOIN:
                self.get_coin(x, y - 10)
                self.items.append(["coinpop", x + 1, y - 8, 16])
            else:
                self.items.append(["shield" if t == QSHIELD else "heart", x + 1, y, 16])
        else:
            return
        self.bumps[(tx, ty)] = 8
        # enemies standing on the bumped block get knocked out
        for e in self.enemies:
            if e.state == "alive" and e.kind != "bat" and abs(e.y + e.h - y) < 2 and x - 8 < e.x < x + 8:
                self.knock(e)

    def touch_tiles(self):
        l, r = int(self.px) // T, int(self.px + PW - 1) // T
        top, bot = int(self.py) // T, int(self.py + PH - 1) // T
        for ty in range(top, bot + 1):
            for tx in range(l, r + 1):
                t = self.tile(tx, ty)
                if t == COINT:
                    self.set_tile(tx, ty, EMPTY)
                    self.get_coin(tx * T, ty * T)
                elif t == SPIKE and self.py + PH > ty * T + 4:
                    self.hurt()
                    return
        for it in self.items:
            if it[0] in ("shield", "heart") and it[1] - 6 < self.px < it[1] + 6 and \
                    it[2] - 10 < self.py < it[2] + 8:
                if it[0] == "shield":
                    if self.shield:
                        self.add(1000, it[1], it[2] - 8)
                    self.shield = True
                else:
                    self.one_up(it[1], it[2] - 8)
                it[3] = -1          # remove

    def knock(self, e):
        e.state = "fall"
        e.vy = -2.5
        self.add(100, e.x, e.y - 8)

    def update_enemies(self):
        edge = self.cam + W + 8
        while self.dormant and self.dormant[0].x < edge:
            self.enemies.append(self.dormant.pop(0))
        keep = []
        px, py = self.px, self.py
        for e in self.enemies:
            if e.state == "alive":
                if e.kind == "bat":
                    e.x += e.vx
                    e.y = e.base_y + math.sin(self.t * 0.07 + e.phase) * 10
                else:
                    nx = e.x + e.vx
                    front = int(nx + (7 if e.vx > 0 else 0)) // T
                    row = int(e.y + 4) // T
                    below = int(e.y + e.h + 1) // T
                    t_below = self.tile(front, below)
                    if self.solid(front, row) or not (SOLID[t_below] or t_below == PLAT):
                        e.vx = -e.vx
                    else:
                        e.x = nx
                # touching the player
                if px + PW > e.x + 1 and px < e.x + 7 and py + PH > e.y + 1 and py < e.y + e.h:
                    if e.kind != "spiky" and self.vy > 0 and py + PH - self.vy <= e.y + 4:
                        if e.kind == "bat":
                            e.state = "fall"
                            e.vy = 0
                        else:
                            e.state = "flat"
                            e.timer = 25
                        self.add(100, e.x, e.y - 8)
                        self.vy = -4.2 if inp.jump_down() else -2.8
                        self.on_ground = False
                        self.plat = None
                    else:
                        self.hurt()
                        if self.state != "play":
                            return
            elif e.state == "flat":
                e.timer -= 1
                if e.timer <= 0:
                    continue
            else:
                e.vy += 0.2
                e.y += e.vy
                if e.y > H + 8:
                    continue
            if e.x < self.cam - 24:
                continue
            keep.append(e)
        self.enemies = keep

    def hurt(self):
        if self.inv > 0:
            return
        if self.shield:
            self.shield = False
            self.inv = 90
        else:
            self.die()

    def die(self):
        self.state = "dying"
        self.vy = -4.0
        self.timer = 110
        self.plat = None

    def reach_goal(self):
        L = self.L
        self.state = "clear"
        self.px = L["goal"] * T - 3
        self.vx = self.vy = 0
        self.plat = None
        h = max(0, 12 * T - (self.py + PH))
        bonus = 100 if h < 16 else 400 if h < 32 else 1000 if h < 48 else 2000
        self.add(bonus, self.px - 14, self.py - 6)
        self.timer = 0
        self.tally = 0

    def clear_tick(self):
        # slide down the pole, walk off, count the remaining time into points
        ground = 12 * T - PH
        self.timer += 1
        if self.tally == 0:
            self.py = min(ground, self.py + 1.5)
            self.flag_y = min(10 * T, self.flag_y + 1.5)
            if self.py >= ground and self.flag_y >= 10 * T:
                self.tally = 1
                self.face = 0
        elif self.tally == 1:
            self.px += 1
            self.anim += 0.12
            self.py = self.ground_below(int(self.px + 3) // T) * T - PH
            if self.px > self.L["goal"] * T + 36:
                self.tally = 2
        elif self.tally == 2:
            if self.time > 0:
                n = min(2, self.time)
                self.time -= n
                self.score += 10 * n
            else:
                self.tally = 3
                self.timer = 0
        elif self.timer > 90:
            self.level += 1
            self.checkpoint = False
            if self.level >= len(LEVELS):
                self.won = True
                self.add(self.lives * 1000)
                self.state = "win"
                self.timer = 360
            else:
                self.load()

    def step_effects(self):
        for p in self.parts:
            p[0] += p[2]
            p[1] += p[3]
            p[3] += 0.2
            p[4] -= 1
        self.parts = [p for p in self.parts if p[4] > 0 and p[1] < H]
        for it in self.items:
            if it[3] > 0:
                it[2] -= 0.5
                it[3] -= 1
                if it[0] == "coinpop" and it[3] == 0:
                    it[3] = -1
        self.items = [it for it in self.items if it[3] >= 0]
        for p in self.pops:
            p[1] -= 0.3
            p[3] -= 1
        self.pops = [p for p in self.pops if p[3] > 0]
        for k in list(self.bumps):
            self.bumps[k] -= 1
            if self.bumps[k] <= 0:
                del self.bumps[k]

    # -- drawing --

    def draw(self):
        st = self.state
        if st == "intro":
            self.draw_intro()
            return
        if st in ("over", "win") and (st == "win" or self.timer < 170):
            self.draw_end()
            return
        cam = int(self.cam)
        draw_backdrop(self.theme, cam, self.far, self.near)
        t = self.t
        coin = COIN[COIN_SEQ[(t // 8) % 4]]
        blink = (t // 20) % 4 == 0
        c0 = cam // T
        imgs = self.tiles
        for i in range(cam // (CHUNK * T), min(len(self.chunks), (cam + W) // (CHUNK * T) + 1)):
            img, y0 = self.chunks[i]
            if img is not None:
                blit(img, i * CHUNK * T - cam, y0)
        for cx in range(c0, min(self.lw, c0 + W // T + 2)):
            sx = cx * T - cam
            for ty, code in self.dyn[cx]:
                y = ty * T
                if code == COINT:
                    blit(coin, sx + 1, y)
                    continue
                if (cx, ty) in self.bumps:
                    y -= 2
                img = self.qblink if (blink and QCOIN <= code <= QHEART) else imgs[code]
                blit(img, sx, y)
        self.draw_flags(cam)
        for p in self.plats:
            for i in range(0, p.w, T):
                blit(imgs[PLAT], p.x - cam + i, p.y)
        for it in self.items:
            img = COIN[COIN_SEQ[(t // 3) % 4]] if it[0] == "coinpop" else \
                BATTERY if it[0] == "shield" else HEART
            blit(img, it[1] - cam, it[2] - (0 if it[0] == "coinpop" else 8))
        for e in self.enemies:
            x = e.x - cam
            if e.kind == "bat":
                blit(BAT_FALL if e.state == "fall" else BAT[(t // 6) % 2], x, e.y)
            elif e.state == "flat":
                blit(BLOB_FLAT, x, e.y)
            else:
                frames = SPIKY if e.kind == "spiky" else BLOB
                blit(frames[(t // 12) % 2], x, e.y)
        self.draw_player(cam)
        for p in self.parts:
            rect(p[5], p[0] - cam, p[1], 2, 2)
        for p in self.pops:
            text(p[2], p[0] - cam, p[1], WHITE)
        self.draw_hud()
        if self.paused:
            rect(BLACK, 36, 50, 88, 26)
            ctext("PAUSED", 53, YELLOW)
            ctext("+ GO  - QUIT", 65, GREY)
        if st == "clear" and self.tally >= 2:
            ctext("LEVEL CLEAR!", 40, YELLOW)
        if st == "over":
            ctext("GAME OVER", 50, RED, 2)

    def draw_player(self, cam):
        if self.inv > 0 and (self.t // 3) % 2:
            return
        s = HERO_SHIELD if self.shield else HERO
        if self.state == "dying":
            img = s["dead"][0]
        elif not self.on_ground and self.state == "play":
            img = s["jump"][self.face]
        elif abs(self.vx) > 0.1 or (self.state == "clear" and self.tally == 1):
            img = s[("walk1", "stand", "walk2", "stand")[int(self.anim) % 4]][self.face]
        else:
            img = s["stand"][self.face]
        blit(img, self.px - 1 - cam, self.py)

    def draw_flags(self, cam):
        L = self.L
        # checkpoint: small flag, red until reached
        x = L["check"] * T + 3 - cam
        if -8 < x < W:
            base = self.ground_below(L["check"]) * T
            rect(GREY, x, base - 20, 1, 20)
            rect(GREEN if self.checkpoint else RED, x + 1, base - 20, 6, 4)
        # goal: tall pole with a checkered flag
        x = L["goal"] * T + 3 - cam
        if -12 < x < W + 12:
            rect((200, 200, 210), x, 3 * T, 2, 9 * T)
            rect(YELLOW, x - 1, 3 * T - 4, 4, 4)
            fy = int(self.flag_y)
            for i in range(5):
                for j in range(4):
                    rect(WHITE if (i + j) % 2 else BLACK, x - 10 + i * 2, fy + j * 2, 2, 2)

    def draw_hud(self):
        # rendered into its own image and only redrawn when a value changes
        warn = self.time <= 30 and (self.t // 15) % 2
        key = (self.score, self.coins, self.level, self.time, warn, self.lives, self.shield)
        if key != self.hud_key:
            self.hud_key = key
            img = self.hud_img
            img.pen = col(BLACK)
            img.clear()
            text("%06d" % self.score, 2, 1, WHITE, 1, img)
            img.blit(COIN_HUD, vec2(44, 1))
            text("x%02d" % self.coins, 50, 1, YELLOW, 1, img)
            text("L%d" % (self.level + 1), 78, 1, CYAN, 1, img)
            text("T%03d" % max(0, self.time), 98, 1, RED if warn else WHITE, 1, img)
            img.blit(HEART, vec2(136, 1))
            text(str(max(0, self.lives)), 146, 1, WHITE, 1, img)
            if self.shield:
                img.pen = col(YELLOW)
                img.rectangle(154, 2, 3, 5)
        blit(self.hud_img, 0, 0)

    def draw_intro(self):
        rect(BLACK, 0, 0, W, H)
        L = self.L
        text("LEVEL %d" % (self.level + 1), (W - text_w("LEVEL 0", 2)) // 2, 30, YELLOW, 2)
        ctext(L["name"], 52, CYAN)
        blit(HERO["stand"][0], 62, 72)
        text("x %d" % self.lives, 76, 73, WHITE)
        if self.checkpoint:
            ctext("FROM CHECKPOINT", 96, GREY)

    def draw_end(self):
        rect(BLACK, 0, 0, W, H)
        if self.state == "win":
            ctext("CONGRATULATIONS!", 26, YELLOW)
            ctext("ALL 3 LEVELS CLEARED", 42, CYAN)
            ctext("LIVES BONUS %d" % (self.lives * 1000), 60, WHITE)
            s = "%06d" % self.score
            text(s, (W - text_w(s, 2)) // 2, 78, WHITE, 2)
            blit(HERO["jump"][0] if (self.t // 20) % 2 else HERO["stand"][0], 76, 100)
        else:
            s = "GAME OVER"
            n = min(len(s), (200 - self.timer) // 5)
            text(s[:n], (W - text_w(s, 2)) // 2, 52, RED, 2)


STARS = [(random.randint(0, 159), random.randint(10, 80)) for _ in range(24)]


def draw_backdrop(th, cam, far, near):
    screen.pen = col(th["sky"])
    screen.clear()
    if th["stars"]:
        draw_stars()
        blit(MOON, 124, 14)
    if th["clouds"]:
        for i in range(3):
            x = (i * 72 - cam // 5) % 216 - 24
            blit(CLOUD, x, 18 + (i % 2) * 14)
    x = -((cam // 4) % 320)
    blit(far, x, 104 - 30)
    blit(far, x + 320, 104 - 30)
    x = -((cam // 2) % 280)
    blit(near, x, 104 - 20)
    blit(near, x + 280, 104 - 20)

# ---- title, high scores, initials -------------------------------------------------


class Title:
    def __init__(self, page=0, mark=None):
        self.page = page
        self.t = 0
        self.mark = mark
        self.last = 0
        self.far, self.near = make_backdrop(0)
        tiles, _ = make_tiles(0)
        # static parts pre-rendered once: blits are cheap, many small ones are not
        self.ground = image(W + T, 16)
        for x in range(0, W + T, T):
            self.ground.blit(tiles[GROUND], vec2(x, 0))
            self.ground.blit(tiles[FILL], vec2(x, 8))
        self.logo = image(W, 46)
        text("BIT", (W - text_w("BIT", 3)) // 2, 0, YELLOW, 3, self.logo)
        text("JUMPER", (W - text_w("JUMPER", 3)) // 2, 24, MAGENTA, 3, self.logo)

    def goto(self, page, mark=None):
        self.page = page
        self.t = 0
        self.mark = mark

    def tick(self):
        self.t += 1
        if self.t > (480 if self.page == 0 else 360):
            self.goto(1 - self.page)

    def draw(self):
        t = self.t
        cam = t
        draw_backdrop(THEMES[0], cam, self.far, self.near)
        blit(self.ground, -(cam % T), 104)
        if self.page == 0:
            blit(self.logo, 0, 14)
            frame = ("walk1", "stand", "walk2", "stand")[(t // 6) % 4]
            hop = abs(math.sin(t * 0.05)) * 14 if (t // 120) % 2 else 0
            blit(HERO[frame if not hop else "jump"][0], 76, 94 - hop)
            blit(COIN[COIN_SEQ[(t // 8) % 4]], 100 - (t % 120), 80)
            if (t // 30) % 2 == 0:
                ctext("PRESS + TO START", 66, WHITE)
        else:
            rect(BLACK, 20, 8, 120, 80)
            ctext("HIGH SCORES", 14, YELLOW)
            for i, (s, name) in enumerate(scores):
                y = 28 + i * 11
                rgb = (YELLOW, CYAN, GREEN, ORANGE, MAGENTA)[i]
                if i == self.mark and (t // 15) % 2:
                    rgb = WHITE
                text(("1ST", "2ND", "3RD", "4TH", "5TH")[i], 26, y, rgb)
                text("%06d" % s, 52, y, rgb)
                text(name, 100, y, rgb)
        rect(BLACK, 0, 0, W, HUD_H)
        text("%06d" % self.last, 2, 1, WHITE)
        text("HI %06d" % scores[0][0], W - 2 - text_w("HI 000000"), 1, CYAN)
        if inp.drv is None:
            ctext("NO PAD: A< C> B JUMP", 112, WHITE)


LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ.-! "


class Entry:
    def __init__(self, score):
        self.score = score
        self.name = [0, 0, 0]
        self.pos = 0
        self.t = 0
        self.rep = 0
        self.done = None

    def tick(self, inp):
        self.t += 1
        step = 0
        for k, d in (("U", 1), ("D", -1)):
            if inp.hit(k):
                step = d
                self.rep = 20
            elif inp.down(k):
                self.rep -= 1
                if self.rep <= 0:
                    step = d
                    self.rep = 5
        if step:
            self.name[self.pos] = (self.name[self.pos] + step) % len(LETTERS)
        if inp.hit("L") and self.pos > 0:
            self.pos -= 1
        if inp.hit("R") and self.pos < 2:
            self.pos += 1
        if inp.jump_hit():
            if self.pos < 2:
                self.pos += 1
            else:
                self.save()
        if inp.hit("+"):
            self.save()

    def save(self):
        self.done = add_score(self.score, "".join(LETTERS[i] for i in self.name))

    def draw(self):
        rect(BLACK, 0, 0, W, H)
        ctext("NEW HIGH SCORE!", 12, YELLOW)
        s = "%06d" % self.score
        text(s, (W - text_w(s, 2)) // 2, 24, WHITE, 2)
        ctext("ENTER YOUR INITIALS", 46, CYAN)
        x0 = (W - (3 * 24 - 6)) // 2
        for i in range(3):
            ch = LETTERS[self.name[i]]
            x = x0 + i * 24
            rgb = YELLOW if i == self.pos else WHITE
            if ch != " ":
                text(ch, x, 60, rgb, 3)
            if i == self.pos and (self.t // 12) % 2 == 0:
                rect(YELLOW, x, 83, 15, 2)
        ctext("UP/DOWN LETTER", 92, GREY)
        ctext("A NEXT   + DONE", 106, GREY)

# ---- main loop ------------------------------------------------------------------

TICK = 50                   # one logic tick = 50/3 ms (60 per second)

mode = "title"
title = Title()
game = None
entry = None
last_ticks = None
acc = 0


def leds(now):
    if mode == "game":
        mask = (1 << max(0, min(game.lives, 4))) - 1
        if game.state == "dying" and (now // 150) % 2:
            mask = 0
    elif mode == "entry":
        mask = 15 if (now // 250) % 2 else 0
    else:
        mask = 1 << ((now // 300) % 4)
    inp.set_leds(mask)


def logic_tick():
    global mode, game, entry
    if mode == "title":
        if inp.hit("+") or inp.jump_hit():
            game = Game()
            mode = "game"
            return
        if inp.hit("-"):
            return "exit"
        title.tick()
    elif mode == "game":
        game.tick(inp)
        if game.finished:
            title.last = game.score
            if game.state in ("over", "win") and qualifies(game.score):
                entry = Entry(game.score)
                mode = "entry"
            else:
                title.goto(1 if game.state in ("over", "win") else 0)
                mode = "title"
    elif mode == "entry":
        entry.tick(inp)
        if entry.done is not None:
            title.goto(1, entry.done)
            mode = "title"


def update():
    global last_ticks, acc
    now = badge.ticks
    if last_ticks is None:
        last_ticks = now
    acc += (now - last_ticks) * 3
    last_ticks = now
    if acc > TICK * 4:
        acc = TICK * 4

    inp.poll(now)
    while acc >= TICK:
        acc -= TICK
        if logic_tick() == "exit":
            on_exit()
            return True
        inp.end_tick()

    if mode == "game":
        game.draw()
    elif mode == "entry":
        entry.draw()
    else:
        title.draw()
    leds(now)
    power.update(now, active=bool(inp.held))


def on_exit():
    inp.set_leds(0)


power = powersave.PowerSave(on_sleep=on_exit)

run(update)
