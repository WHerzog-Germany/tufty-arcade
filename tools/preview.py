# Upscale a PNG (8-bit RGBA, non-interlaced) onto a background colour for viewing.
import sys, zlib, struct, os
sys.path.insert(0, os.path.dirname(__file__))
from png import write_png

src, dst, scale = sys.argv[1], sys.argv[2], int(sys.argv[3])
bg = (240, 120, 40)
data = open(src, "rb").read()
pos, idat = 8, b""
while pos < len(data):
    ln, tag = struct.unpack(">I4s", data[pos:pos + 8])
    body = data[pos + 8:pos + 8 + ln]
    if tag == b"IHDR":
        w, h = struct.unpack(">II", body[:8])
    if tag == b"IDAT":
        idat += body
    pos += 12 + ln
raw = zlib.decompress(idat)
stride = w * 4
rows, prev = [], bytearray(stride)
for y in range(h):
    f = raw[y * (stride + 1)]
    line = bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
    for i in range(stride):
        a = line[i - 4] if i >= 4 else 0
        b = prev[i]
        c = prev[i - 4] if i >= 4 else 0
        if f == 1: line[i] = (line[i] + a) & 255
        elif f == 2: line[i] = (line[i] + b) & 255
        elif f == 3: line[i] = (line[i] + (a + b) // 2) & 255
        elif f == 4:
            p = a + b - c; pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
            line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
    rows.append(line); prev = line
out = bytearray()
for y in range(h * scale):
    line = rows[y // scale]
    for x in range(w * scale):
        r, g, b_, a = line[(x // scale) * 4:(x // scale) * 4 + 4]
        out += bytes([(r * a + bg[0] * (255 - a)) // 255, (g * a + bg[1] * (255 - a)) // 255, (b_ * a + bg[2] * (255 - a)) // 255, 255])
write_png(dst, w * scale, h * scale, out)
