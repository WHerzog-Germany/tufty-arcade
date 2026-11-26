# Fake badgeware API for running the arcade games on the computer.
# load_app(path) runs an app file without its main loop and returns
# (update, globals); frame() advances, snap() writes a PNG.
import builtins, os, sys, types, random
sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "apps", "bit_jumper"))
from png import write_png

HERE = os.path.dirname(os.path.abspath(__file__))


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


saved = {}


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



def load_app(path, name, seed=1):
    src = open(path).read().replace("os.chdir(APP_DIR)", "")
    g = {"__name__": name}
    random.seed(seed)
    captured.clear()
    exec(compile(src, path, "exec"), g)
    return captured["update"], g


def frame(update, n=1, keys=()):
    for _ in range(n):
        pad_held.clear()
        pad_held.update(keys)
        badge.ticks += 17
        r = update()
        if r:
            return r


def snap(out, name, scale=3):
    w, h = screen.width, screen.height
    data = bytearray()
    for y in range(h * scale):
        row = screen.buf[(y // scale) * w * 4:((y // scale) + 1) * w * 4]
        for x in range(w * scale):
            i = (x // scale) * 4
            data += bytes((row[i], row[i + 1], row[i + 2], 255))
    write_png(os.path.join(out, name + ".png"), w * scale, h * scale, data)
