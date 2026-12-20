import os, shutil, sys
from PIL import Image, ImageDraw

def draw(size, tile=True, scale=1.0, bg=(0, 0, 0), fg=(255, 255, 255)):
    k = 4
    S = size * k
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if tile:
        d.rounded_rectangle((0, 0, S - 1, S - 1), radius=S * 0.23, fill=bg + (255,))
        w = S * 0.04
        d.rounded_rectangle((w, w, S - 1 - w, S - 1 - w), radius=S * 0.2, outline=fg + (255,), width=int(S * 0.025))
    c = S / 2
    r = S * 0.29 * scale
    lw = int(S * 0.055 * scale)
    d.ellipse((c - r, c - r, c + r, c + r), outline=fg + (255,), width=lw)
    u = S / 48 * scale
    pts = [(c + (16.5 - 24) * u, c + (24.5 - 24) * u), (c + (22 - 24) * u, c + (30 - 24) * u), (c + (32 - 24) * u, c + (19 - 24) * u)]
    cw = int(S * 0.075 * scale)
    d.line(pts, fill=fg + (255,), width=cw, joint="curve")
    for p in (pts[0], pts[-1]):
        d.ellipse((p[0] - cw / 2, p[1] - cw / 2, p[0] + cw / 2, p[1] + cw / 2), fill=fg + (255,))
    return img.resize((size, size), Image.LANCZOS)

def circle(im):
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).ellipse((0, 0, im.size[0] - 1, im.size[1] - 1), fill=255)
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.paste(im, (0, 0), m)
    return out

if len(sys.argv) > 1 and sys.argv[1] == "preview":
    draw(512, True).save("icon.png")
    print("icon.png written")
    sys.exit(0)

res = os.environ.get("RES", "android/app/src/main/res")
for dn, s in {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}.items():
    folder = os.path.join(res, "mipmap-" + dn)
    os.makedirs(folder, exist_ok=True)
    draw(s, True).save(os.path.join(folder, "ic_launcher.png"))
    base = Image.new("RGBA", (s, s), (0, 0, 0, 255))
    base.alpha_composite(draw(s, False, 1.0))
    circle(base).save(os.path.join(folder, "ic_launcher_round.png"))
    draw(s * 108 // 48, False, 0.78).save(os.path.join(folder, "ic_launcher_foreground.png"))
xml = ('<?xml version="1.0" encoding="utf-8"?>\n<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
       '  <background android:drawable="@color/ic_launcher_background"/>\n  <foreground android:drawable="@mipmap/ic_launcher_foreground"/>\n</adaptive-icon>\n')
v26 = os.path.join(res, "mipmap-anydpi-v26")
shutil.rmtree(v26, ignore_errors=True)
os.makedirs(v26, exist_ok=True)
for n in ("ic_launcher.xml", "ic_launcher_round.xml"):
    open(os.path.join(v26, n), "w").write(xml)
os.makedirs(os.path.join(res, "values"), exist_ok=True)
open(os.path.join(res, "values", "ic_launcher_background.xml"), "w").write(
    '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n  <color name="ic_launcher_background">#000000</color>\n</resources>\n')
print("icons written")
