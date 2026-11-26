# Renders the README screenshots into screenshots/ (320 x 240, the Tufty's
# real resolution) using the simulator.   python3 tools/make_screenshots.py
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import badge_sim as bs

ROOT = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(ROOT, "screenshots")
os.makedirs(OUT, exist_ok=True)


def shot(name):
    bs.snap(OUT, name, scale=2)
    print("wrote screenshots/%s.png" % name)


# ---- Astro Alien
bs.saved.clear()
update, g = bs.load_app(os.path.join(ROOT, "apps", "astro_alien", "__init__.py"), "astro_alien")
bs.frame(update, 60)
shot("astro_alien_title")
g["attract"].goto(1)
bs.frame(update, 300)
shot("astro_alien_table")
bs.frame(update, 3); bs.frame(update, 1, ["+"]); bs.frame(update, 1)
bs.frame(update, 100)
for i in range(420):
    keys = ["A"] if i % 12 < 2 else []
    keys.append("L" if (i // 120) % 2 else "R")
    bs.frame(update, 1, keys)
    if i == 330:
        shot("astro_alien_play")

# ---- Bit Jumper
update, g = bs.load_app(os.path.join(ROOT, "apps", "bit_jumper", "__init__.py"), "bit_jumper")
bs.frame(update, 40)
shot("bit_jumper_title")
for lv, cam, px in ((0, 40, 110), (1, 520, 590), (2, 1180, 1250)):
    gm = g["Game"]()
    gm.level = lv
    gm.load()
    gm.state = "play"
    gm.cam = float(cam)
    gm.px = float(px)
    gm.py = 40.0
    gm.on_ground = False
    gm.t = 30
    gm.update_enemies()
    for _ in range(40):
        for p in gm.plats:
            p.update()
        gm.t += 1
        gm.update_enemies()
    gm.draw()
    shot("bit_jumper_level%d" % (lv + 1))
