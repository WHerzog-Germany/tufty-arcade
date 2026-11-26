# Runs bit_jumper on the computer: title, level overviews, and a simple bot
# playing all three levels.   python3 tools/jumper_sim.py <out_dir>
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import badge_sim as bs
from png import write_png

OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/jumper"
os.makedirs(OUT, exist_ok=True)
APP = os.path.join(os.path.dirname(__file__), "..", "apps", "bit_jumper", "__init__.py")
update, g = bs.load_app(APP, "bit_jumper")
T = 8

bs.frame(update, 40); bs.snap(OUT, "01_title")
bs.frame(update, 500); bs.snap(OUT, "02_scores")

# level overviews: render the whole level strip
for lv in range(3):
    gm = g["Game"](); gm.level = lv; gm.load(); gm.state = "play"; gm.t = 1
    lw = gm.lw * T
    strip = bytearray(lw * 120 * 4)
    for cam in list(range(0, lw - 160, 160)) + [lw - 160]:
        gm.cam = cam; gm.draw()
        for y in range(120):
            row = bs.screen.buf[y * 640:(y + 1) * 640]
            strip[(y * lw + cam) * 4:(y * lw + cam + 160) * 4] = row
    write_png(os.path.join(OUT, "level%d.png" % (lv + 1)), lw, 120, strip)

# bot
bs.frame(update, 1, ["+"]); bs.frame(update, 1)
gm = g["game"]
bs.snap(OUT, "03_intro")


def bot_keys(gm):
    keys = {"R", "B"}
    if gm.state != "play":
        return keys
    px, py = gm.px, gm.py
    feet_row = int(py + 10) // T
    ahead = [int(px + 6 + d) // T for d in (2, 6, 10)]
    jump = False
    for tx in ahead[:2]:                       # wall
        for ty in range(int(py) // T, int(py + 9) // T + 1):
            if gm.solid(tx, ty):
                jump = True
    for tx in ahead:                           # gap or spikes
        t = gm.tile(tx, feet_row)
        if not g["SOLID"][t] and gm.on_ground:
            if not any(p.x - 8 < tx * T < p.x + p.w for p in gm.plats):
                jump = True
        if gm.tile(tx, feet_row - 1) == g["SPIKE"]:
            jump = True
            # gap soon after the spikes: no sprint, or we overshoot
            if any(not g["SOLID"][gm.tile(tx + d, feet_row)] for d in range(1, 8)):
                keys.discard("B")
    # gap with a moving platform: wait at the edge until it comes close
    gap = any(not g["SOLID"][gm.tile(tx, feet_row)] for tx in ahead)
    if gm.on_ground and gm.plat is None and gap:
        near = [p for p in gm.plats if -8 < p.x + p.w - (px + 6) and p.x - (px + 6) < 12 * T]
        if near:
            p = min(near, key=lambda p: abs(p.x - px))
            dx = p.x - (px + 6)
            dy = p.y - (py + 10)
            close = dx < 36 and p.x + p.w > px + 14 and -26 < dy < 20
            if not close:
                keys.discard("R")
                keys.discard("B")
                if gm.vx > 0.2:
                    keys.add("L")       # brake
                jump = False
                bot_keys.last_a = False
                return keys
            jump = True
    # riding a platform: get off when solid ground is within reach
    if gm.plat is not None:
        p = gm.plat
        land = False
        for d in range(1, 7):
            tx = int(px + 6) // T + d
            top = next((r for r in range(2, 15) if g["SOLID"][gm.tile(tx, r)]), None)
            if top is not None and top * T >= py + 10 - 8 and top * T <= py + 10 + 40:
                land = True
                break
        if not land:
            keys.discard("R")
            keys.discard("B")
            if px < p.x + 2:
                keys.add("R")
            bot_keys.last_a = False
            return keys
        jump = True
    for e in gm.enemies:                       # enemies
        if e.state == "alive" and 0 < e.x - px < 30 and abs(e.y - py) < 20:
            jump = True
    if (jump and gm.on_ground and not bot_keys.last_a) or (not gm.on_ground and gm.vy < 0 and bot_keys.last_a):
        keys.add("A")
    bot_keys.last_a = "A" in keys
    return keys


bot_keys.last_a = False


GOD = "god" in sys.argv
stats = []
lv_seen = 0
deaths = {0: 0, 1: 0, 2: 0}
maxx = {0: 0, 1: 0, 2: 0}
shots = 0
for i in range(60 * 60 * 3):
    if g["mode"] != "game":
        break
    gm = g["game"]
    if gm.state == "dying" and gm.timer == 109:
        deaths[gm.level] += 1
        print("  death level", gm.level + 1, "at x", int(gm.px // T), "time", gm.time)
    if gm.state == "play":
        maxx[gm.level] = max(maxx[gm.level], int(gm.px // T))
    if gm.level != lv_seen:
        print("level", lv_seen + 1, "cleared; score", gm.score)
        lv_seen = gm.level
    if i in (400, 1500) or (gm.state == "clear" and gm.tally == 2 and shots < 1):
        bs.snap(OUT, "04_play_%d" % i); shots += gm.state == "clear"
    if GOD and gm.state == "play":
        gm.inv = 2              # enemies and spikes can't hurt; pits still kill
    bs.frame(update, 1, list(bot_keys(gm)))
gm = g["game"]
print("end mode", g["mode"], "state", gm.state, "level", gm.level + 1, "won", gm.won,
      "score", gm.score, "lives", gm.lives, "coins", gm.coins)
print("deaths", deaths, "max x", maxx, "widths", [L["width"] for L in g["LEVELS"]])
bs.snap(OUT, "05_end")


# run through all three levels by moving the player close to each goal flag
print("--- teleport run")
update, g = bs.load_app(APP, "bit_jumper", seed=2)
bs.frame(update, 3); bs.frame(update, 1, ["+"]); bs.frame(update, 1)
seen = set()
for i in range(20000):
    gm = g["game"]
    if g["mode"] != "game":
        break
    if gm.state == "play" and gm.level not in seen:
        seen.add(gm.level)
        gx = gm.L["goal"] - 4
        gm.px = float(gx * T); gm.py = float(gm.ground_below(gx) * T - 10); gm.vx = 0
        gm.cam = max(0, min(gm.px - 56, gm.lw * T - 160)); gm.dormant = []; gm.enemies = []
        print(" level", gm.level + 1, "-> near goal, score", gm.score)
    if gm.state == "clear" and gm.tally == 1 and ("clear%d" % gm.level) not in seen:
        seen.add("clear%d" % gm.level); bs.snap(OUT, "06_clear_l%d" % (gm.level + 1))
    if gm.state == "intro" and ("intro%d" % gm.level) not in seen:
        seen.add("intro%d" % gm.level); bs.snap(OUT, "07_intro_l%d" % (gm.level + 1))
    if gm.state == "win" and "win" not in seen:
        seen.add("win"); bs.frame(update, 60); bs.snap(OUT, "08_win")
        print(" win: score", gm.score, "lives", gm.lives)
    bs.frame(update, 1, ["R"])
print(" mode after win:", g["mode"])
if g["mode"] == "entry":
    bs.frame(update, 1, ["+"]); bs.frame(update, 20)
print(" saved", bs.saved.get("bit_jumper"))
bs.snap(OUT, "09_scores_after")
