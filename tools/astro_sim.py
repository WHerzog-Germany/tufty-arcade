# Host-side simulator for astro_alien: fakes the small part of the badgeware
# API the game uses, runs scripted input and writes frames as PNG.
#   python3 tools/astro_sim.py <out_dir>
import builtins, os, sys, types, random
sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "apps", "astro_alien"))
from png import write_png

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(HERE, "..", "apps", "astro_alien", "__init__.py")
OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/astro"
os.makedirs(OUT, exist_ok=True)


class vec2:
    def __init__(self, x, y):
        self.x, self.y = x, y


class _Color:
    def __init__(self, r, g, b, a=255):
        self.v = (r, g, b, a)


class color:
    rgb = staticmethod(lambda r, g, b, a=255: _Color(r, g, b, a))


class image:
    OFF = 0
    X4 = 4

    def __init__(self, w, h):
        self.width, self.height = w, h
        self.buf = bytearray(w * h * 4)
        self.pen = _Color(0, 0, 0)
        self.antialias = 0

    def clear(self):
        self.rectangle(0, 0, self.width, self.height)

    def rectangle(self, x, y, w, h):
        assert all(isinstance(v, int) for v in (x, y, w, h)), (x, y, w, h)
        r, g, b, a = self.pen.v
        for yy in range(max(0, y), min(self.height, y + h)):
            for xx in range(max(0, x), min(self.width, x + w)):
                i = (yy * self.width + xx) * 4
                self.buf[i:i + 4] = bytes((r, g, b, a))

    def blit(self, src, pos):
        x0, y0 = pos.x, pos.y
        assert isinstance(x0, int) and isinstance(y0, int)
        for yy in range(src.height):
            ty = y0 + yy
            if not 0 <= ty < self.height:
                continue
            for xx in range(src.width):
                tx = x0 + xx
                if not 0 <= tx < self.width:
                    continue
                i = (yy * src.width + xx) * 4
                if src.buf[i + 3]:
                    j = (ty * self.width + tx) * 4
                    self.buf[j:j + 4] = src.buf[i:i + 4]


screen = image(160, 120)
held = set()


class Badge:
    ticks = 0

    def mode(self, m):
        pass

    def held(self, b):
        return b in held

    def usb_connected(self):
        return True             # on USB powersave never sleeps

    def battery_voltage(self):
        return 4.0


badge = Badge()


class Pad:
    def __init__(self, *a):
        self.leds = [0] * 4

    def read_buttons(self):
        return {k: (k in pad_held) for k in "UDLRABXY+-"}

    def set_led(self, n, v):
        self.leds[n - 1] = int(v)


pad_held = set()


class I2C:
    def scan(self):
        return [0x21]


saved = {"astro_alien": {"scores": [[300, "AAA"], [200, "BBB"], [100, "CCC"], [50, "DDD"], [10, "EEE"]]}}


class State:
    @staticmethod
    def load(name, d):
        d.update(saved.get(name, {}))

    @staticmethod
    def save(name, d):
        import json
        saved[name] = json.loads(json.dumps(d))


sys.modules["badgeware"] = types.SimpleNamespace(State=State, set_brightness=lambda v: None)
sys.modules["machine"] = types.SimpleNamespace(I2C=I2C, Pin=object)
sys.modules["qwstpad"] = types.SimpleNamespace(QwSTPad=Pad)

captured = {}
for k, v in dict(vec2=vec2, color=color, image=image, screen=screen, badge=badge,
                 LORES=1, VSYNC=2, BUTTON_A="a", BUTTON_B="b", BUTTON_C="c",
                 BUTTON_UP="up", BUTTON_DOWN="down",
                 run=lambda fn: captured.setdefault("update", fn)).items():
    setattr(builtins, k, v)

src = open(APP).read().replace("os.chdir(APP_DIR)", "")
g = {"__name__": "astro_alien"}
random.seed(1)
exec(compile(src, APP, "exec"), g)
update = captured["update"]


def frame(n=1, keys=()):
    for _ in range(n):
        pad_held.clear()
        pad_held.update(keys)
        badge.ticks += 17
        r = update()
        if r:
            return r


def snap(name):
    scale = 3
    w, h = screen.width, screen.height
    out = bytearray()
    for y in range(h * scale):
        row = screen.buf[(y // scale) * w * 4:((y // scale) + 1) * w * 4]
        for x in range(w * scale):
            i = (x // scale) * 4
            out += bytes((row[i], row[i + 1], row[i + 2], 255))
    write_png(os.path.join(OUT, name + ".png"), w * scale, h * scale, out)
    print("snap", name, "mode", g["mode"])


frame(60); snap("01_title")
frame(420); snap("02_table")
frame(360); snap("03_scores")
frame(700); snap("04_demo")
print("demo page", g["attract"].page)
frame(1, ["+"]); frame(1)
snap("05_ready")
frame(100)
# play: sweep while firing
for i in range(900):
    keys = ["A"] if i % 12 < 2 else []
    keys.append("L" if (i // 120) % 2 else "R")
    frame(1, keys)
    if i == 300:
        snap("06_play")
gm = g["game"]
print("score", gm.score, "alive", gm.count, "lives", gm.lives, "state", gm.state, "wave", gm.wave)
snap("07_play_later")
frame(1, ["+"]); frame(1); snap("08_paused"); frame(1, ["+"]); frame(1)
# let the aliens win
for i in range(8000):
    frame(1)
    if g["mode"] != "game":
        break
    if gm.state == "dying" and i % 50 == 0:
        snap("09_dying")
print("mode after game", g["mode"], "score", gm.score)
snap("10_after")
if g["mode"] == "entry":
    frame(1, ["U"]); frame(1); frame(1, ["U"]); frame(1); frame(1, ["A"]); frame(1)
    frame(30, ["D"]); snap("11_entry")
    frame(1, ["+"]); frame(30)
    snap("12_scores_new")
    print(saved)
print("leds", g["inp"].drv.leds)
print("exit ->", frame(1, ["-"]), frame(1))
