# Host test for shared/powersave.py with faked hardware.
import builtins, sys, types, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "apps", "bit_jumper"))

state = {"held": set(), "usb": False, "v": 3.8, "int": 1, "slept": 0, "bright": None, "drawn": 0}


class Badge:
    def held(self, b): return b in state["held"]
    def usb_connected(self): return state["usb"]
    def battery_voltage(self): return state["v"]


class Scr:
    width, height = 160, 120
    pen = font = None
    def rectangle(self, *a): pass
    def measure_text(self, t): return (len(t) * 5, 8)
    def text(self, *a): state["drawn"] += 1


class Pin:
    board = types.SimpleNamespace(BUTTON_INT=15)
    def __init__(self, n): pass
    def value(self):
        v = state["int"]; state["int"] = 1   # released after first poll
        return v


class Sleep(Exception):
    pass


def do_sleep():
    state["slept"] += 1
    raise Sleep()


for k, v in dict(badge=Badge(), screen=Scr(), color=types.SimpleNamespace(rgb=lambda *a: a),
                 font=types.SimpleNamespace(sins=None), BUTTON_A="a", BUTTON_B="b",
                 BUTTON_C="c", BUTTON_UP="up", BUTTON_DOWN="down").items():
    setattr(builtins, k, v)
sys.modules["badgeware"] = types.SimpleNamespace(set_brightness=lambda v: state.update(bright=v))
sys.modules["machine"] = types.SimpleNamespace(Pin=Pin)
sys.modules["powman"] = types.SimpleNamespace(sleep=do_sleep)
import time as _t
_t.ticks_ms = lambda: 0
_t.ticks_diff = lambda a, b: a - b
_t.sleep_ms = lambda ms: None
import powersave


def run(ps, start, end, step=100, **kw):
    t = start
    try:
        while t < end:
            ps.update(t, **kw)
            t += step
    except Sleep:
        return t
    return None


cleaned = []
# 1: idle -> notice after 5 min, sleep 4 s later, on_sleep called, buttons waited for
ps = powersave.PowerSave(on_sleep=lambda: cleaned.append(1))
state["int"] = 0
t = run(ps, 0, 400000)
print("idle sleep at", t, "ms (expect ~304000)", "cleanup", cleaned, "brightness", state["bright"])
assert 303900 <= t <= 304200 and cleaned == [1] and state["bright"] == 0

# 2: button during notice cancels
ps = powersave.PowerSave()
run(ps, 0, 301000)
assert ps.reason == "idle"
state["held"] = {"a"}; ps.update(301100); state["held"] = set()
assert ps.reason is None
t = run(ps, 301200, 700000)
print("after press, sleep at", t, "(expect ~605300)")
assert 605000 < t < 606000

# 3: pad activity keeps it awake
ps = powersave.PowerSave()
assert run(ps, 0, 900000, active=True) is None
print("active input: no sleep ok")

# 4: USB: never sleeps, even with low battery
state["usb"] = True; state["v"] = 3.0
ps = powersave.PowerSave()
assert run(ps, 0, 900000) is None
print("usb: no sleep ok")

# 5: low battery on battery power -> 3 low readings, notice 6 s, sleep
state["usb"] = False; state["v"] = 3.15
ps = powersave.PowerSave()
t = run(ps, 0, 100000, active=True)
print("battery sleep at", t, "ms (expect ~16000)")
assert 15000 <= t <= 17000

# 6: one noisy low reading does not trigger
seq = iter([3.1, 3.6, 3.1, 3.6] * 100)
Badge.battery_voltage = lambda self: next(seq)
ps = powersave.PowerSave()
assert run(ps, 0, 200000, active=True) is None
print("noisy reading: no sleep ok")
print("sleeps total", state["slept"], "notices drawn", state["drawn"] > 0)
print("ALL OK")
