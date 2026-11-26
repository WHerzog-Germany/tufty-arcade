import sys, base64, os
sys.path.insert(0, os.path.dirname(__file__))
from png import write_png
out = sys.argv[1]
name, buf = None, []
for line in sys.stdin:
    line = line.strip()
    if line.startswith("FRAME"):
        name, buf = line.split()[1], []
    elif line == "END":
        data = b"".join(buf) if buf is not None else b""
        size = {320 * 240 * 4: (320, 240), 160 * 120 * 4: (160, 120)}.get(len(data))
        if size:
            write_png(os.path.join(out, f"frame_{name}.png"), size[0], size[1], data)
            print("frame", name)
        else:
            print("frame", name, "garbled, skipped")
        name = None
    elif name is not None and line and buf is not None:
        try:
            buf.append(base64.b64decode(line))
        except ValueError:
            buf = None  # serial output got mangled; drop the whole frame
    else:
        print(line)
