# Runs on the badge: loads bit_jumper without its loop, measures frame times
# on the title and in each level (camera scrolling through), dumps frames.
import builtins, binascii, sys, time
cap = {}
builtins.run = lambda fn: cap.setdefault("u", fn)
g = {"__name__": "bit_jumper"}
exec(open("/system/apps/bit_jumper/__init__.py").read(), g)
u = cap["u"]


def dump(name):
    raw = screen.raw
    print("FRAME", name)
    for i in range(0, len(raw), 3072):
        sys.stdout.write(binascii.b2a_base64(raw[i:i + 3072]))
    print("END")


def frames(n, fn):
    t0 = time.ticks_us(); worst = 0
    for i in range(n):
        t = time.ticks_us()
        badge.poll(); fn(i)
        worst = max(worst, time.ticks_diff(time.ticks_us(), t))
    return time.ticks_diff(time.ticks_us(), t0) / n / 1000, worst / 1000


print("title  avg %.1f ms worst %.1f ms" % frames(60, lambda i: u()))
for lv in range(3):
    gm = g["Game"](); gm.level = lv; gm.load(); gm.state = "play"
    g["game"] = gm; g["mode"] = "game"
    def step(i):
        gm.cam = min(i * 2.0, gm.lw * 8 - 160)
        gm.px = gm.cam + 60
        gm.py = 20
        gm.vy = 0
        u()
    print("level%d avg %.1f ms worst %.1f ms  enemies %d" % ((lv + 1,) + frames(240, step) + (len(gm.enemies),)))
    dump("level%d" % (lv + 1))
import gc; gc.collect(); print("free", gc.mem_free())
