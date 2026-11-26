# Proves that every bit_jumper level can be finished: beam search over input
# sequences using the game's real physics (enemies removed, timer ignored).
#   python3 tools/jumper_solve.py [level 1-3 ...]
# Prints, per level, whether the goal flag was reached and the furthest column.
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import badge_sim as bs

APP = os.path.join(os.path.dirname(__file__), "..", "apps", "bit_jumper", "__init__.py")
update, g = bs.load_app(APP, "bit_jumper")
T = 8
STEP = 6                    # ticks per decision
BEAM = 400

ACTIONS = (
    {"R", "B"}, {"R"}, set(), {"L"},
    {"R", "B", "A"}, {"R", "A"}, {"A"}, {"L", "A"},
)


class FakeInput:
    def __init__(self):
        self.held, self.prev = set(), set()

    def down(self, k): return k in self.held
    def hit(self, k): return k in self.held and k not in self.prev
    def jump_hit(self): return self.hit("A")
    def jump_down(self): return "A" in self.held
    def run_down(self): return "B" in self.held


FIELDS = ("px", "py", "vx", "vy", "face", "on_ground", "coyote", "jbuf", "inv", "anim",
          "cam", "state", "timer", "t", "tsub", "time", "tally", "checkpoint")


def save(gm, held):
    s = {f: getattr(gm, f) for f in FIELDS}
    s["grid"] = bytes(gm.grid)
    s["cache"] = list(gm.cache)
    s["dyn"] = list(gm.dyn)
    s["plats"] = [(p.x, p.y, p.dir, p.dx, p.dy) for p in gm.plats]
    s["plat"] = gm.plats.index(gm.plat) if gm.plat is not None else None
    s["held"] = held
    return s


def load(gm, s):
    for f in FIELDS:
        setattr(gm, f, s[f])
    gm.grid[:] = s["grid"]
    gm.cache = list(s["cache"])
    gm.dyn = list(s["dyn"])
    for p, (x, y, d, dx, dy) in zip(gm.plats, s["plats"]):
        p.x, p.y, p.dir, p.dx, p.dy = x, y, d, dx, dy
    gm.plat = gm.plats[s["plat"]] if s["plat"] is not None else None
    gm.items, gm.parts, gm.pops, gm.bumps = [], [], [], {}


def solve(level):
    gm = g["Game"]()
    gm.level = level
    gm.load()
    gm.state = "play"
    gm.dormant, gm.enemies = [], []
    gm.time = 10 ** 6
    inp = FakeInput()
    g["inp"] = inp
    goal = gm.L["goal"]
    beam = [save(gm, frozenset())]
    best = 0
    for step in range(4000):
        nxt = {}
        for s in beam:
            for act in ACTIONS:
                load(gm, s)
                inp.prev = set(s["held"])
                for k in range(STEP):
                    inp.held = set(act)
                    gm.tick(inp)
                    inp.prev = set(act)
                    if gm.state != "play":
                        break
                if gm.state == "clear":
                    return True, goal, step
                if gm.state != "play":
                    continue
                key = (int(gm.px) // 2, int(gm.py) // 3, round(gm.vx * 2), round(gm.vy),
                       gm.plat is not None, tuple(int(p.x + p.y) // 4 for p in gm.plats))
                if key not in nxt:
                    nxt[key] = save(gm, frozenset(act))
        if not nxt:
            return False, best, step
        beam = sorted(nxt.values(), key=lambda s: -(s["px"] + (4 if s["on_ground"] else 0)))[:BEAM]
        best = max(best, int(beam[0]["px"]) // T)
    return False, best, step


levels = [int(a) - 1 for a in sys.argv[1:]] or [0, 1, 2]
for lv in levels:
    ok, col, steps = solve(lv)
    L = g["LEVELS"][lv]
    print("level %d %-7s %s  (furthest column %d of goal %d, %d decisions)" % (
        lv + 1, L["name"], "SOLVABLE" if ok else "STUCK", col, L["goal"], steps))
