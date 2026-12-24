import sys, os
from PIL import Image

def crop(path, out, box=None, scale=2.0):
    im = Image.open(path).convert("RGB")
    if box:
        im = im.crop(box)
    w, h = im.size
    im = im.resize((int(w*scale), int(h*scale)), Image.LANCZOS)
    im.save(out)
    print(out, im.size)

if __name__ == "__main__":
    src = sys.argv[1]; out = sys.argv[2]
    if len(sys.argv) > 3 and sys.argv[3] != "none":
        box = tuple(int(v) for v in sys.argv[3].split(","))
    else:
        box = None
    scale = float(sys.argv[4]) if len(sys.argv) > 4 else 2.0
    crop(src, out, box, scale)
