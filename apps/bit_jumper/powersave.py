# Power saving for apps that would otherwise run until the battery is flat.
#
# - Auto sleep: after IDLE_MS without a button press the badge goes into the
#   real power-off sleep (powman.sleep). A/B/C/UP/DOWN wake it; it then boots
#   into the menu.
# - Battery protection: on battery below LOW_V a warning is shown, then the
#   badge sleeps instead of running down to the ~2.5 V cut-off.
# On USB neither happens (the battery charges, and sleeping would get in the
# way of mpremote).
#
# Each game ships its own copy of this file next to its __init__.py.
#
# Use in an app:
#     ps = powersave.PowerSave(on_sleep=cleanup)
#     def update():
#         ...draw the app...
#         ps.update(badge.ticks, active=extra_input_seen)   # last, after drawing

import time
import badgeware
from machine import Pin

IDLE_MS = 5 * 60 * 1000     # auto sleep after 5 minutes without input
LOW_V = 3.2                 # battery protection threshold (under load)
CHECK_MS = 5000             # battery check interval
LOW_COUNT = 3               # consecutive low readings needed (ADC is noisy)
WARN_IDLE_MS = 4000         # notice shown before auto sleep
WARN_BATTERY_MS = 6000      # notice shown before battery protection sleep

BUTTONS = (BUTTON_A, BUTTON_B, BUTTON_C, BUTTON_UP, BUTTON_DOWN)


class PowerSave:
    def __init__(self, idle_ms=IDLE_MS, on_sleep=None):
        self.idle_ms = idle_ms
        self.on_sleep = on_sleep
        self.last_input = None
        self.next_check = 0
        self.low = 0
        self.reason = None          # None, "idle" or "battery"
        self.sleep_at = 0

    def any_button(self):
        for b in BUTTONS:
            if badge.held(b):
                return True
        return False

    def update(self, now, active=False):
        # Call once per frame after drawing. Draws the notice when a sleep is
        # coming and finally puts the badge to sleep (does not return then).
        active = active or self.any_button()
        if self.last_input is None or active:
            self.last_input = now
        try:
            usb = badge.usb_connected()
        except Exception:
            usb = True

        if self.reason == "idle" and (active or usb):
            self.reason = None          # someone is there again
        if self.reason == "battery" and usb:
            self.reason = None          # plugged in for charging

        if self.reason is None and not usb:
            if now >= self.next_check:
                self.next_check = now + CHECK_MS
                try:
                    v = badge.battery_voltage()
                except Exception:
                    v = 5.0
                self.low = self.low + 1 if v < LOW_V else 0
                if self.low >= LOW_COUNT:
                    self.reason = "battery"
                    self.sleep_at = now + WARN_BATTERY_MS
            if self.reason is None and now - self.last_input >= self.idle_ms:
                self.reason = "idle"
                self.sleep_at = now + WARN_IDLE_MS

        if self.reason is None:
            return False
        self.draw()
        if now >= self.sleep_at:
            self.sleep()
        return True

    def draw(self):
        if self.reason == "battery":
            lines = ("AKKU FAST LEER", "Bitte laden.", "Gehe schlafen...")
            fg, bg = color.rgb(255, 80, 60), color.rgb(40, 0, 0)
        else:
            lines = ("Schlafmodus", "Wecken: A B C", "AUF oder AB")
            fg, bg = color.rgb(120, 200, 255), color.rgb(0, 10, 30)
        screen.font = font.sins
        w = screen.width
        bw, bh = min(w - 8, 140), 46
        x, y = (w - bw) // 2, (screen.height - bh) // 2
        screen.pen = bg
        screen.rectangle(x, y, bw, bh)
        screen.pen = fg
        screen.rectangle(x, y, bw, 1)
        screen.rectangle(x, y + bh - 1, bw, 1)
        screen.rectangle(x, y, 1, bh)
        screen.rectangle(x + bw - 1, y, 1, bh)
        for i, line in enumerate(lines):
            tw, _ = screen.measure_text(line)
            screen.pen = fg if i == 0 else color.rgb(230, 230, 230)
            screen.text(line, (w - tw) // 2, y + 6 + i * 13)

    def sleep(self):
        if self.on_sleep:
            try:
                self.on_sleep()
            except Exception:
                pass
        # The firmware arms the button wake-up only if the shared button
        # interrupt line is idle (high); with a button still held it silently
        # gives up and only RESET would wake the badge. So wait for release.
        line = Pin(Pin.board.BUTTON_INT)
        t0 = time.ticks_ms()
        while line.value() == 0 and time.ticks_diff(time.ticks_ms(), t0) < 10000:
            time.sleep_ms(10)
        time.sleep_ms(50)
        badgeware.set_brightness(0)
        import powman
        powman.sleep()
