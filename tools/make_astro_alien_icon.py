# Generates astro_alien/icon.png: one magenta eye-alien over a green cannon.
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from png import write_png

W = H = 24
px = [[(0, 0, 0, 0)] * W for _ in range(H)]
EYE = ["..####..", ".######.", "##..####", "##..####", ".######.", "..#..#..", ".#....#."]
CANNON = [".....#.....", "....###....", ".#..###..#.", ".#########.", "###########"]
for y, row in enumerate(EYE):
    for x, c in enumerate(row):
        if c == "#":
            for dy in range(2):
                for dx in range(2):
                    px[1 + y * 2 + dy][4 + x * 2 + dx] = (255, 60, 190, 255)
for y, row in enumerate(CANNON):
    for x, c in enumerate(row):
        if c == "#":
            px[18 + y][6 + x] = (60, 255, 90, 255)
px[16][11] = (240, 240, 240, 255)
px[15][11] = (240, 240, 240, 255)
out = os.path.join(os.path.dirname(__file__), "..", "apps", "astro_alien", "icon.png")
write_png(out, W, H, [c for row in px for p in row for c in p])
print("wrote", os.path.abspath(out))
