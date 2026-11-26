# Runs on the badge via `mpremote run`: loads astro_alien without its main
# loop, measures frame times in each mode, checks the pad and dumps frames.
import builtins, binascii, sys, time

captured = {}
builtins.run = lambda fn: captured.setdefault("update", fn)
g = {"__name__": "astro_alien"}
exec(open("/system/apps/astro_alien/__init__.py").read(), g)
update = captured["update"]
print("screen", screen.width, screen.height, "pad", g["inp"].drv)

# a freshly made image should be transparent
probe = image(2, 2)
print("probe raw", bytes(memoryview(probe))[:8] if hasattr(probe, "__buffer__") or True else "")


def dump(name):
    raw = screen.raw
    print("FRAME", name)
    for i in range(0, len(raw), 3072):
        sys.stdout.write(binascii.b2a_base64(raw[i:i + 3072]))
    print("END")


def frames(n):
    t0 = time.ticks_us()
    worst = 0
    for _ in range(n):
        t = time.ticks_us()
        badge.poll()
        update()
        worst = max(worst, time.ticks_diff(time.ticks_us(), t))
    avg = time.ticks_diff(time.ticks_us(), t0) / n / 1000
    return avg, worst / 1000


print("title  avg %.1f ms worst %.1f ms" % frames(60))
dump("title")
a = g["attract"]
a.goto(3)
print("demo   avg %.1f ms worst %.1f ms" % frames(120))
dump("demo")
g["game"] = g["Game"]()
g["mode"] = "game"
g["game"].state = "play"
print("game   avg %.1f ms worst %.1f ms" % frames(120))
dump("game")
print("leds", g["inp"].leds, "held", g["inp"].held)
g["on_exit"]()
