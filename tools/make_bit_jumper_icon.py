# Generates bit_jumper/icon.png: Bit the robot jumping, doubled in size.
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from png import write_png

PAL = {"W": (235, 235, 245), "C": (60, 210, 255), "K": (20, 20, 40), "R": (255, 60, 60),
       "O": (255, 140, 40), "G": (140, 140, 165)}
JUMP = ["...R....", "...G....", "OWWWWWWO", ".WCCCCW.", ".WCCKCKW", ".WWWWWW.",
        ".GWWWWG.", "..WWWW..", ".G....G.", "O......O"]
W = H = 24
px = [[(0, 0, 0, 0)] * W for _ in range(H)]
for y, row in enumerate(JUMP):
    for x, c in enumerate(row):
        if c != ".":
            for dy in range(2):
                for dx in range(2):
                    px[1 + y * 2 + dy][4 + x * 2 + dx] = PAL[c] + (255,)
for x in range(2, 22):                     # a strip of grass below
    px[22][x] = (80, 205, 70, 255)
    px[23][x] = (170, 100, 50, 255)
out = os.path.join(os.path.dirname(__file__), "..", "apps", "bit_jumper", "icon.png")
write_png(out, W, H, [c for row in px for p in row for c in p])
print("wrote", os.path.abspath(out))
