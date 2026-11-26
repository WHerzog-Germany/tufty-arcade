# Astro Alien - an 80s arcade style "fixed shooter": rows of aliens march
# sideways and step down at the screen edge, the player's cannon defends from
# behind four crumbling shields, a mystery saucer crosses the top now and then.
#
# Played with the Pimoroni QwSTPad on the Qw/ST port:
#   LEFT / RIGHT  move the cannon       A or B  fire
#   +             start / pause         -       (paused) quit to title,
#                                               (title) leave the app
# Without a pad the badge buttons work too: A = left, C = right, B = fire,
# UP = start.
# The pad's four LEDs show the lives left (4 at the start). Top five scores with initials are
# kept in /state/astro_alien.json.
# After 5 minutes without input, or when the battery runs low, the badge goes
# to sleep (powersave.py); A/B/C/UP/DOWN wake it.
#
# Everything is drawn in LORES (160 x 120, each pixel shows as 2 x 2), sprites
# and the 5x7 font are built from bit patterns at start-up.

APP_DIR = "/system/apps/astro_alien"

import sys
import os

os.chdir(APP_DIR)
sys.path.insert(0, APP_DIR)

import random
from badgeware import State
import powersave        # auto sleep after 5 min idle + battery protection

badge.mode(LORES | VSYNC)
screen.antialias = image.OFF

W = screen.width            # 160
H = screen.height           # 120

# ---- colours --------------------------------------------------------------------

BLACK = (0, 0, 0)
WHITE = (240, 240, 240)
GREEN = (60, 255, 90)
RED = (255, 50, 50)
YELLOW = (255, 230, 60)
CYAN = (60, 210, 255)
MAGENTA = (255, 60, 190)
ORANGE = (255, 140, 40)
BLUE = (110, 140, 255)
GREY = (120, 120, 140)

ROW_COLORS = (MAGENTA, CYAN, BLUE, YELLOW, ORANGE)   # top row first

_colors = {}


def col(rgb):
    c = _colors.get(rgb)
    if c is None:
        c = _colors[rgb] = color.rgb(*rgb)
    return c

# ---- sprites (own designs) ------------------------------------------------------

EYE = (
    ["..####..",
     ".######.",
     "##..####",
     "##..####",
     ".######.",
     "..#..#..",
     ".#....#."],
    ["..####..",
     ".######.",
     "####..##",
     "####..##",
     ".######.",
     "..#..#..",
     "..#..#.."],
)
BEETLE = (
    ["#.......#",
     ".#.###.#.",
     ".#######.",
     "##.###.##",
     "#########",
     "..#...#..",
     ".#.....#."],
    [".#.....#.",
     "..#####..",
     ".#######.",
     "##.###.##",
     "#########",
     ".#.....#.",
     "..#...#.."],
)
JELLY = (
    ["...###...",
     ".#######.",
     "#########",
     "##.#.#.##",
     "#########",
     ".#.#.#.#.",
     "#.#.#.#.#"],
    ["...###...",
     ".#######.",
     "#########",
     "##.#.#.##",
     "#########",
     "#.#.#.#.#",
     ".#.#.#.#."],
)
BOOM = ["#...#...#",
        ".#..#..#.",
        "...#.#...",
        "##.....##",
        "...#.#...",
        ".#..#..#.",
        "#...#...#"]
CANNON = [".....#.....",
          "....###....",
          ".#..###..#.",
          ".#########.",
          "###########",
          "##.#####.##"]
CANNON_HIT = (
    ["....#......",
     "..#...#.#..",
     "....##.....",
     ".#.####..#.",
     "..######...",
     ".########.#"],
    ["#.....#...#",
     "...#.....#.",
     ".#..##.#...",
     "...####..#.",
     "#.######...",
     ".#########."],
)
SAUCER = ["......####......",
          "...##########...",
          "..############..",
          ".##.##.##.##.##.",
          "################",
          "..###..##..###..",
          "...#........#..."]
BOMBS = (
    ([".#.", "..#", ".#.", "#..", ".#.", "..#"],        # zigzag
     [".#.", "#..", ".#.", "..#", ".#.", "#.."]),
    ([".#.", "###", ".#.", ".#.", ".#.", ".#."],        # cross
     [".#.", ".#.", ".#.", "###", ".#.", ".#."]),
)
SHIELD = ["....########....",
          "...##########...",
          "..############..",
          ".##############.",
          "################",
          "################",
          "################",
          "################",
          "#####......#####",
          "####........####",
          "####........####",
          "####........####"]
SPLAT = ["#.#.#",
         ".###.",
         "#####",
         ".###.",
         "#.#.#"]


def make_sprite(rows, rgb, s=1):
    w, h = len(rows[0]), len(rows)
    img = image(w * s, h * s)
    img.pen = col(rgb)
    for y, row in enumerate(rows):
        x = 0
        while x < w:
            if row[x] == "#":
                start = x
                while x < w and row[x] == "#":
                    x += 1
                img.rectangle(start * s, y * s, (x - start) * s, s)
            else:
                x += 1
    return img


ROW_KIND = (EYE, BEETLE, BEETLE, JELLY, JELLY)
ROW_POINTS = (30, 20, 20, 10, 10)
ROW_W = tuple(len(k[0][0]) for k in ROW_KIND)
ROW_OFF = tuple((11 - w + 1) // 2 for w in ROW_W)      # centre in the 12 px cell
ALIEN_IMG = [[make_sprite(f, ROW_COLORS[r]) for f in ROW_KIND[r]] for r in range(5)]
BOOM_IMG = [make_sprite(BOOM, c) for c in ROW_COLORS]
BOOM_RED = make_sprite(BOOM, RED)
CANNON_IMG = make_sprite(CANNON, GREEN)
CANNON_HIT_IMG = [make_sprite(f, GREEN) for f in CANNON_HIT]
SAUCER_IMG = make_sprite(SAUCER, RED)
BOMB_IMG = [[make_sprite(f, WHITE) for f in k] for k in BOMBS]

# ---- 5x7 font -------------------------------------------------------------------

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
}

_glyphs = {}


def glyph(ch, rgb, s):
    key = (ch, rgb, s)
    g = _glyphs.get(key)
    if g is None:
        bits = FONT.get(ch, FONT["?"])
        g = make_sprite(["".join("#" if b & (16 >> x) else "." for x in range(5)) for b in bits], rgb, s)
        _glyphs[key] = g
    return g


def text(s, x, y, rgb=WHITE, sc=1):
    x, y = int(x), int(y)
    for ch in s:
        if ch != " ":
            screen.blit(glyph(ch, rgb, sc), vec2(x, y))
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
                    # 0x23 may be an LTR-559 light sensor instead
                    try:
                        if i2c.readfrom_mem(0x23, 0x86, 1)[0] == 0x92:
                            continue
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
            self.next_try = now + 2000          # pad can be plugged in later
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
        if badge.held(BUTTON_UP):
            h.add("+")
            h.add("U")
        if badge.held(BUTTON_DOWN):
            h.add("D")
        self.held = h

    def end_tick(self):
        # presses count only in the first logic tick of a frame
        self.prev = self.held

    def down(self, k):
        return k in self.held

    def hit(self, k):
        return k in self.held and k not in self.prev

    def fire(self):
        return self.hit("A") or self.hit("B")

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

DEFAULT_SCORES = [[5000, "ACE"], [4000, "ZAP"], [3000, "PIX"], [2000, "CPU"], [1000, "BOB"]]
store = {"scores": [list(e) for e in DEFAULT_SCORES]}
try:
    State.load("astro_alien", store)
except Exception:
    pass
try:
    scores = sorted([[int(s), str(n)[:3]] for s, n in store["scores"]], key=lambda e: -e[0])[:5]
    while len(scores) < 5:
        scores.append([0, "---"])
except Exception:
    scores = [list(e) for e in DEFAULT_SCORES]


def hi_score():
    return scores[0][0]


def qualifies(score):
    return score > 0 and score > scores[-1][0]


def add_score(score, name):
    scores.append([score, name])
    scores.sort(key=lambda e: -e[0])
    del scores[5:]
    store["scores"] = scores
    try:
        State.save("astro_alien", store)
    except Exception:
        pass
    return [i for i, e in enumerate(scores) if e[0] == score and e[1] == name][0]

# ---- the game -------------------------------------------------------------------

HUD_Y = 1
SAUCER_Y = 10
FORM_Y = 20             # top row on wave 1
ROW_H = 9
COL_W = 12
SHIELD_Y = 84
SHIELD_X = (12, 52, 92, 132)
SW, SH = len(SHIELD[0]), len(SHIELD)
PLAYER_Y = 100
GROUND_Y = 108
BOTTOM_Y = 111
EXTRA_LIFE = 1500
MAX_LIVES = 4           # one per LED on the pad


class Shield:
    def __init__(self, x):
        self.x = x
        self.px = bytearray(1 if c == "#" else 0 for row in SHIELD for c in row)
        self.runs = None

    def hit_rect(self, x, y, w, h, from_below):
        # first solid pixel inside the rect, searched in the travel direction
        x0, x1 = max(0, x - self.x), min(SW, x + w - self.x)
        y0, y1 = max(0, y - SHIELD_Y), min(SH, y + h - SHIELD_Y)
        if x0 >= x1 or y0 >= y1:
            return None
        rows = range(y1 - 1, y0 - 1, -1) if from_below else range(y0, y1)
        for yy in rows:
            base = yy * SW
            for xx in range(x0, x1):
                if self.px[base + xx]:
                    return xx, yy
        return None

    def splat(self, cx, cy):
        for dy, row in enumerate(SPLAT):
            for dx, c in enumerate(row):
                if c == "#" or random.random() < 0.25:
                    self.clear(cx + dx - 2, cy + dy - 2)
        self.runs = None

    def clear(self, xx, yy):
        if 0 <= xx < SW and 0 <= yy < SH:
            self.px[yy * SW + xx] = 0

    def erase_rect(self, x, y, w, h):
        changed = False
        for yy in range(max(0, y - SHIELD_Y), min(SH, y + h - SHIELD_Y)):
            for xx in range(max(0, x - self.x), min(SW, x + w - self.x)):
                if self.px[yy * SW + xx]:
                    self.px[yy * SW + xx] = 0
                    changed = True
        if changed:
            self.runs = None

    def draw(self):
        if self.runs is None:
            runs = []
            for yy in range(SH):
                base = yy * SW
                xx = 0
                while xx < SW:
                    if self.px[base + xx]:
                        start = xx
                        while xx < SW and self.px[base + xx]:
                            xx += 1
                        runs.append((self.x + start, SHIELD_Y + yy, xx - start))
                    else:
                        xx += 1
            self.runs = runs
        screen.pen = col(GREEN)
        for x, y, w in self.runs:
            screen.rectangle(x, y, w, 1)


class Game:
    def __init__(self, demo=False):
        self.demo = demo
        self.score = 0
        self.lives = MAX_LIVES
        self.wave = 0
        self.extra_given = False
        self.shots = 0
        self.t = 0
        self.paused = False
        self.finished = False
        self.next_wave()

    def next_wave(self):
        self.wave += 1
        self.alive = bytearray(b"\x01" * 55)
        self.count = 55
        self.fx = (W - (10 * COL_W + 11)) // 2
        self.fy = FORM_Y + min(self.wave - 1, 4) * 4
        self.dir = 1
        self.frame = 0
        # The aliens march one at a time, bottom left to top right, like on
        # the arcade machine: each "cycle" sets a new target position
        # (fx, fy, frame); aliens before self.p in marching order are there
        # already, the rest still stand at the old one (ox, oy, oframe).
        self.ox, self.oy, self.oframe = self.fx, self.fy, self.frame
        self.p = 55
        self.budget = 0
        self.freeze = 0
        self.shields = [Shield(x) for x in SHIELD_X]
        self.reset_player()
        self.ufo = None
        self.ufo_cd = random.randint(1200, 1800)
        self.pops = []
        self.state = "ready"
        self.timer = 90

    def reset_player(self):
        self.px = (W - 11) // 2
        self.bullet = None
        self.bombs = []
        self.bomb_cd = 60

    def add(self, points):
        self.score += points
        if not self.extra_given and self.score >= EXTRA_LIFE:
            self.extra_given = True
            self.lives = min(MAX_LIVES, self.lives + 1)

    # -- formation helpers --

    def bounds(self):
        minc, maxc, maxr = 10, 0, 0
        a = self.alive
        for i in range(55):
            if a[i]:
                c, r = i % 11, i // 11
                if c < minc:
                    minc = c
                if c > maxc:
                    maxc = c
                if r > maxr:
                    maxr = r
        return minc, maxc, maxr

    def moved(self, r, c):
        return (4 - r) * 11 + c < self.p

    def alien_xy(self, r, c):
        if (4 - r) * 11 + c < self.p:
            return self.fx + c * COL_W + ROW_OFF[r], self.fy + r * ROW_H
        return self.ox + c * COL_W + ROW_OFF[r], self.oy + r * ROW_H

    def rate(self):
        # aliens moved per tick; with fewer left each one moves more often
        return min(2 + 0.25 * min(self.wave - 1, 3), self.count / 2)

    def start_cycle(self):
        self.ox, self.oy, self.oframe = self.fx, self.fy, self.frame
        minc, maxc, maxr = self.bounds()
        left = self.fx + minc * COL_W + 1
        right = self.fx + maxc * COL_W + 10
        if (self.dir > 0 and right + 2 > W - 2) or (self.dir < 0 and left - 2 < 2):
            self.fy += 4
            self.dir = -self.dir
        else:
            self.fx += 2 * self.dir
        self.frame ^= 1
        self.p = 0

    def march(self):
        if self.count == 0:
            return
        self.budget += self.rate()
        while self.budget >= 1:
            if self.p >= 55:
                self.start_cycle()
            while self.p < 55:
                k = self.p
                r, c = 4 - k // 11, k % 11
                self.p += 1
                if self.alive[r * 11 + c]:
                    self.budget -= 1
                    self.alien_arrived(r, c)
                    break
            if self.state != "play":
                return

    def alien_arrived(self, r, c):
        x, y = self.alien_xy(r, c)
        if y + 7 > SHIELD_Y:
            for s in self.shields:
                s.erase_rect(x, y, ROW_W[r], 7)
        if y + 7 >= PLAYER_Y:
            # they've landed: game over whatever lives are left
            self.lives = 1
            self.budget = 0
            self.kill_player()

    def drop_bomb(self):
        cols = [c for c in range(11) if any(self.alive[r * 11 + c] for r in range(5))]
        if not cols:
            return
        c = random.choice(cols)
        if random.random() < 0.4:
            # aim: column above the player if one is left there
            aim = (self.px + 5 - self.fx) // COL_W
            if aim in cols:
                c = aim
        r = max(r for r in range(5) if self.alive[r * 11 + c])
        x, y = self.alien_xy(r, c)
        kind = 1 if random.random() < 0.35 else 0
        speed = min(2.0, 1.0 + 0.15 * (self.wave - 1)) + (0.3 if kind else 0)
        self.bombs.append([x + ROW_W[r] // 2 - 1, y + 7, kind, speed])

    def kill_player(self):
        self.state = "dying"
        self.timer = 100
        self.bullet = None
        self.bombs = []

    # -- one logic tick (1/60 s) --

    def tick(self, inp, ai=None):
        self.t += 1
        if not self.demo and inp.hit("+") and self.state not in ("over",):
            self.paused = not self.paused
        if self.paused:
            if inp.hit("-"):
                self.finished = True
            return

        for p in self.pops:
            p[3] -= 1
        self.pops = [p for p in self.pops if p[3] > 0]

        if self.state == "ready":
            self.timer -= 1
            if self.timer <= 0:
                self.state = "play"
            return
        if self.state == "dying":
            self.timer -= 1
            if self.timer <= 0:
                self.lives -= 1
                if self.lives <= 0:
                    self.state = "over"
                    self.timer = 200
                else:
                    self.state = "play"
                    self.reset_player()
            return
        if self.state == "clear":
            self.timer -= 1
            if self.timer <= 0:
                self.next_wave()
            return
        if self.state == "over":
            self.timer -= 1
            if self.timer <= 0:
                self.finished = True
            return

        # -- play --
        left = ai.left if ai else inp.down("L")
        right = ai.right if ai else inp.down("R")
        fire = ai.fire if ai else inp.fire()
        if left and not right:
            self.px = max(2, self.px - 1)
        if right and not left:
            self.px = min(W - 13, self.px + 1)
        if fire and self.bullet is None:
            self.bullet = [self.px + 5, PLAYER_Y - 4]
            self.shots += 1

        self.move_bullet()
        self.move_bombs()
        if self.state != "play":
            return
        self.move_ufo()

        if self.freeze > 0:
            self.freeze -= 1
        else:
            self.march()
        if self.state != "play":
            return

        self.bomb_cd -= 1
        if self.bomb_cd <= 0:
            if len(self.bombs) < min(3 + self.wave // 3, 5):
                self.drop_bomb()
            self.bomb_cd = max(12, random.randint(30, 70) - self.wave * 4)

        if self.count == 0:
            self.state = "clear"
            self.timer = 90
            self.bombs = []
            self.ufo = None

    def move_bullet(self):
        b = self.bullet
        if b is None:
            return
        b[1] -= 3
        bx, by = b
        if by < SAUCER_Y - 2:
            self.bullet = None
            return
        # bombs
        for bomb in self.bombs:
            if bomb[0] <= bx < bomb[0] + 3 and by < bomb[1] + 6 and by + 4 > bomb[1]:
                self.bullet = None
                if bomb[2] == 0 or random.random() < 0.3:
                    self.bombs.remove(bomb)
                return
        # shields
        for s in self.shields:
            hit = s.hit_rect(bx, by, 1, 7, True)
            if hit:
                s.splat(hit[0], hit[1] - 1)
                self.bullet = None
                return
        # saucer
        u = self.ufo
        if u and u[0] <= bx < u[0] + 16 and by < SAUCER_Y + 7 and by + 4 > SAUCER_Y:
            pts = random.choice((50, 50, 100, 100, 100, 150, 300))
            self.add(pts)
            self.pops.append(["img", u[0] + 3, SAUCER_Y, 20, BOOM_RED])
            self.pops.append(["txt", u[0], SAUCER_Y, 80, str(pts)])
            self.ufo = None
            self.bullet = None
            return
        # aliens
        if by > max(self.fy, self.oy) + 5 * ROW_H or by + 4 < min(self.fy, self.oy):
            return
        for i in range(55):
            if not self.alive[i]:
                continue
            r = i // 11
            x, y = self.alien_xy(r, i % 11)
            if x <= bx < x + ROW_W[r] and by < y + 7 and by + 4 > y:
                self.alive[i] = 0
                self.count -= 1
                self.add(ROW_POINTS[r])
                self.pops.append(["img", x + (ROW_W[r] - 9) // 2, y, 12, BOOM_IMG[r]])
                self.freeze = 8
                self.bullet = None
                return

    def move_bombs(self):
        keep = []
        px = self.px
        for b in self.bombs:
            b[1] += b[3]
            x, y = b[0], int(b[1])
            if y + 6 >= GROUND_Y:
                continue
            hit = None
            for s in self.shields:
                hit = s.hit_rect(x, y, 3, 6, False)
                if hit:
                    s.splat(hit[0], hit[1] + 1)
                    break
            if hit:
                continue
            if x + 3 > px and x < px + 11 and y + 6 > PLAYER_Y and y < PLAYER_Y + 6:
                self.kill_player()
                return
            keep.append(b)
        self.bombs = keep

    def move_ufo(self):
        if self.ufo is None:
            self.ufo_cd -= 1
            if self.ufo_cd <= 0 and self.count >= 8:
                d = 1 if self.shots % 2 else -1
                self.ufo = [-16 if d > 0 else W, d]
                self.ufo_cd = random.randint(1200, 1800)
            return
        self.ufo[0] += 0.5 * self.ufo[1]
        if self.ufo[0] < -17 or self.ufo[0] > W + 1:
            self.ufo = None

    # -- drawing --

    def draw(self):
        if self.ufo:
            blit(SAUCER_IMG, self.ufo[0], SAUCER_Y)
        for r in range(5):
            new, old = ALIEN_IMG[r][self.frame], ALIEN_IMG[r][self.oframe]
            ny, oy = self.fy + r * ROW_H, self.oy + r * ROW_H
            nx, ox = self.fx + ROW_OFF[r], self.ox + ROW_OFF[r]
            base = r * 11
            k = (4 - r) * 11
            for c in range(11):
                if self.alive[base + c]:
                    if k + c < self.p:
                        blit(new, nx + c * COL_W, ny)
                    else:
                        blit(old, ox + c * COL_W, oy)
        for s in self.shields:
            s.draw()
        if self.state == "dying":
            blit(CANNON_HIT_IMG[(self.timer // 6) % 2], self.px, PLAYER_Y)
        elif self.state != "over":
            blit(CANNON_IMG, self.px, PLAYER_Y)
        if self.bullet:
            rect(WHITE, self.bullet[0], self.bullet[1], 1, 4)
        anim = (self.t // 5) % 2
        for b in self.bombs:
            blit(BOMB_IMG[b[2]][anim], b[0], b[1])
        for p in self.pops:
            if p[0] == "img":
                blit(p[4], p[1], p[2])
            else:
                text(p[4], p[1], p[2], RED)
        rect(GREEN, 0, GROUND_Y, W, 1)
        # bottom bar: lives and wave
        text(str(max(0, self.lives)), 2, BOTTOM_Y, WHITE)
        for i in range(min(self.lives - 1, 3)):
            blit(CANNON_IMG, 10 + i * 13, BOTTOM_Y + 1)
        if not self.demo:
            w = "WAVE " + str(self.wave)
            text(w, W - 2 - text_w(w), BOTTOM_Y, CYAN)

        if self.state == "ready" and not self.demo:
            ctext("WAVE " + str(self.wave), 66, WHITE)
            if self.wave == 1:
                ctext("GET READY", 76, YELLOW)
        elif self.state == "over":
            s = "GAME OVER"
            n = min(len(s), (200 - self.timer) // 6)
            text(s[:n], (W - text_w(s, 2)) // 2, 62, RED, 2)
        if self.paused:
            rect(BLACK, 40, 58, 80, 26)
            ctext("PAUSED", 61, YELLOW)
            ctext("+ GO  - QUIT", 73, GREY)

# ---- demo player ----------------------------------------------------------------


class Autopilot:
    def __init__(self):
        self.left = self.right = self.fire = False
        self.target = W // 2

    def think(self, g):
        self.fire = g.bullet is None and g.t % 7 == 0
        cx = g.px + 5
        # dodge the nearest bomb above us
        danger = None
        for b in g.bombs:
            if b[1] > PLAYER_Y - 40 and abs(b[0] + 1 - cx) < 9:
                danger = b
        if danger:
            go_left = danger[0] + 1 >= cx
            if (go_left and g.px < 6) or (not go_left and g.px > W - 18):
                go_left = not go_left
            self.left, self.right = go_left, not go_left
            return
        if g.t % 60 == 0:
            cols = [c for c in range(11) if any(g.alive[r * 11 + c] for r in range(5))]
            if cols:
                c = random.choice(cols)
                self.target = g.fx + c * COL_W + 5
        self.left = cx > self.target + 1
        self.right = cx < self.target - 1


# ---- title, score table, high scores and demo ("attract mode") ------------------

PAGE_TITLE, PAGE_TABLE, PAGE_SCORES, PAGE_DEMO = range(4)
PAGE_TICKS = (420, 480, 360, 1500)


class Attract:
    def __init__(self, page=PAGE_TITLE, mark=None):
        self.page = page
        self.t = 0
        self.mark = mark            # high score row to highlight
        self.demo = None
        self.pilot = None
        self.last = 0               # score of the last real game, for the HUD

    def goto(self, page, mark=None):
        self.page = page
        self.t = 0
        self.mark = mark
        if page == PAGE_DEMO:
            self.demo = Game(demo=True)
            self.demo.state = "play"
            self.pilot = Autopilot()
        else:
            self.demo = None

    def tick(self, inp):
        self.t += 1
        if self.page == PAGE_DEMO:
            g = self.demo
            self.pilot.think(g)
            lives = g.lives
            g.tick(inp, self.pilot)
            if g.lives < lives or g.state == "dying" and g.timer < 40 or g.finished or g.state == "clear":
                self.goto(PAGE_TITLE)
                return
        if self.t >= PAGE_TICKS[self.page]:
            self.goto((self.page + 1) % 4)

    def draw(self):
        t = self.t
        if self.page == PAGE_TITLE:
            text("ASTRO", (W - text_w("ASTRO", 3)) // 2, 16, CYAN, 3)
            text("ALIEN", (W - text_w("ALIEN", 3)) // 2, 42, MAGENTA, 3)
            # a little parade marching along
            off = (t // 20) % 24
            frame = (t // 20) % 2
            for i in range(6):
                r = (0, 1, 3, 1, 0, 3)[i]
                blit(ALIEN_IMG[r][frame], 20 + i * 20 + (off if off < 12 else 24 - off), 72)
            if (t // 30) % 2 == 0:
                ctext("PRESS + TO START", 88, YELLOW)
            if inp.drv is None:
                ctext("NO PAD: A< C> B FIRE", BOTTOM_Y, GREY)
            else:
                ctext("QWSTPAD READY", BOTTOM_Y, GREEN)
        elif self.page == PAGE_TABLE:
            ctext("*SCORE ADVANCE TABLE*", 18, WHITE)
            lines = (("= ? MYSTERY", SAUCER_IMG, RED, -3),
                     ("= 30 POINTS", ALIEN_IMG[0][0], MAGENTA, 0),
                     ("= 20 POINTS", ALIEN_IMG[1][0], CYAN, 0),
                     ("= 10 POINTS", ALIEN_IMG[3][0], YELLOW, 0))
            shown = max(0, t - 30) // 4
            for i, (s, img, rgb, dx) in enumerate(lines):
                y = 40 + i * 16
                if t > 20 + i * 10:
                    blit(img, 44 + dx, y)
                n = max(0, min(len(s), shown - i * len(s)))
                text(s[:n], 64, y, rgb)
        elif self.page == PAGE_SCORES:
            ctext("HIGH SCORES", 18, YELLOW)
            for i, (s, name) in enumerate(scores):
                y = 36 + i * 13
                rgb = ROW_COLORS[i]
                if i == self.mark and (t // 15) % 2:
                    rgb = WHITE
                text(("1ST", "2ND", "3RD", "4TH", "5TH")[i], 24, y, rgb)
                text("%05d" % s, 64, y, rgb)
                text(name, 112, y, rgb)
        else:
            self.demo.draw()
            if (t // 30) % 2 == 0:
                rect(BLACK, 40, BOTTOM_Y - 1, 80, 9)
                ctext("DEMO  PRESS +", BOTTOM_Y, YELLOW)


# ---- initials entry -------------------------------------------------------------

LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ.-! "


class Entry:
    def __init__(self, score):
        self.score = score
        self.name = [0, 0, 0]
        self.pos = 0
        self.t = 0
        self.rep = 0
        self.done = None            # index in the table once saved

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
        if inp.fire():
            if self.pos < 2:
                self.pos += 1
            else:
                self.save()
        if inp.hit("+"):
            self.save()

    def save(self):
        name = "".join(LETTERS[i] for i in self.name)
        self.done = add_score(self.score, name)

    def draw(self):
        ctext("NEW HIGH SCORE!", 16, YELLOW)
        s = "%05d" % self.score
        text(s, (W - text_w(s, 2)) // 2, 28, WHITE, 2)
        ctext("ENTER YOUR INITIALS", 50, CYAN)
        x0 = (W - (3 * 24 - 6)) // 2
        for i in range(3):
            ch = LETTERS[self.name[i]]
            x = x0 + i * 24
            rgb = YELLOW if i == self.pos else WHITE
            if ch != " ":
                text(ch, x, 64, rgb, 3)
            if i == self.pos and (self.t // 12) % 2 == 0:
                rect(YELLOW, x, 87, 15, 2)
        ctext("UP/DOWN LETTER", 96, GREY)
        ctext("A NEXT   + DONE", BOTTOM_Y, GREY)


# ---- main loop ------------------------------------------------------------------

TICK = 50                   # one logic tick = 50/3 ms (60 per second)

mode = "attract"
attract = Attract()
game = None
entry = None
last_ticks = None
acc = 0


def hud(score):
    text("SCORE", 2, HUD_Y, CYAN)
    text("%05d" % score, 38, HUD_Y, WHITE)
    text("HI", W - 2 - text_w("HI 00000"), HUD_Y, CYAN)
    text("%05d" % max(hi_score(), score), W - 2 - text_w("00000"), HUD_Y, WHITE)


def leds(now):
    if mode == "game":
        if game.state == "dying":
            mask = ((1 << max(0, min(game.lives, 4))) - 1) if (now // 150) % 2 else 0
        else:
            mask = (1 << max(0, min(game.lives, 4))) - 1
    elif mode == "entry":
        mask = 15 if (now // 250) % 2 else 0
    else:
        mask = 1 << ((now // 300) % 4)
    inp.set_leds(mask)


def logic_tick():
    global mode, game, entry, attract
    if mode == "attract":
        if inp.hit("+") or inp.fire():
            game = Game()
            mode = "game"
            return
        if inp.hit("-"):
            return "exit"
        attract.tick(inp)
    elif mode == "game":
        game.tick(inp)
        if game.finished:
            attract.last = game.score
            if game.state == "over" and qualifies(game.score):
                entry = Entry(game.score)
                mode = "entry"
            else:
                attract.goto(PAGE_SCORES if game.state == "over" else PAGE_TITLE)
                mode = "attract"
    elif mode == "entry":
        entry.tick(inp)
        if entry.done is not None:
            attract.goto(PAGE_SCORES, entry.done)
            mode = "attract"


def update():
    global last_ticks, acc
    now = badge.ticks
    if last_ticks is None:
        last_ticks = now
    acc += (now - last_ticks) * 3
    last_ticks = now
    if acc > TICK * 4:
        acc = TICK * 4          # don't try to catch up after a stall

    inp.poll(now)
    while acc >= TICK:
        acc -= TICK
        if logic_tick() == "exit":
            on_exit()
            return True
        inp.end_tick()

    screen.pen = col(BLACK)
    screen.clear()
    if mode == "game":
        hud(game.score)
        game.draw()
    elif mode == "entry":
        hud(entry.score)
        entry.draw()
    else:
        hud(attract.demo.score if attract.page == PAGE_DEMO else attract.last)
        attract.draw()
    leds(now)
    power.update(now, active=bool(inp.held))


def on_exit():
    inp.set_leds(0)


power = powersave.PowerSave(on_sleep=on_exit)


run(update)
