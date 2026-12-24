import sys
from PIL import Image

def clean(src, dst, thresh=242):
    im = Image.open(src).convert("L")
    w, h = im.size
    px = im.load()
    out = Image.new("L", (w, h), 255)
    po = out.load()
    for y in range(h):
        for x in range(w):
            v = px[x, y]
            if v >= thresh:
                po[x, y] = 255
            else:
                # keep dark lines dark, but brighten antialias halo slightly
                nv = int((v / thresh) * 255)
                po[x, y] = min(nv, 255)
    out = out.convert("RGB")
    out.save(dst, dpi=(200, 200))
    print("wrote", dst, out.size)

if __name__ == "__main__":
    clean(sys.argv[1], sys.argv[2])
