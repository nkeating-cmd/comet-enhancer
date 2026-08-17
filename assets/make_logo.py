"""Generate the Comet Enhancer logo: comet sweeping up-right with a sparkle,
violet glass aesthetic. Draws at 1024px with Pillow, downscales to PNG sizes,
and packs a multi-size app.ico. Re-run any time: py assets/make_logo.py
"""
import math
import os

from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
S = 1024
ACCENT = (124, 107, 246)        # #7c6bf6
ACCENT_LIGHT = (179, 166, 255)  # #b3a6ff
WHITE = (255, 255, 255)
BG_TOP = (24, 20, 44)
BG_BOT = (10, 8, 18)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(img)

# --- rounded-square glass backdrop with vertical gradient ---
R = 220                                   # corner radius
mask = Image.new("L", (S, S), 0)
ImageDraw.Draw(mask).rounded_rectangle([8, 8, S - 8, S - 8], radius=R, fill=255)
grad = Image.new("RGBA", (S, S))
gd = ImageDraw.Draw(grad)
for y in range(S):
    gd.line([(0, y), (S, y)], fill=lerp(BG_TOP, BG_BOT, y / S) + (255,))
img.paste(grad, (0, 0), mask)

# subtle inner glow top-left (the "specular" glass edge)
glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
ImageDraw.Draw(glow).rounded_rectangle([8, 8, S - 8, S - 8], radius=R,
                                       outline=(255, 255, 255, 70), width=6)
img.alpha_composite(glow)

# --- comet: head upper-right, long flared tail streaming to lower-left ---------
head = (700, 280)
tail_dir = math.atan2(620, -430)           # direction the tail streams (down-left)

# 1) tail body: a flared cone of translucent violet, brightest at the head.
tail = Image.new("RGBA", (S, S), (0, 0, 0, 0))
td = ImageDraw.Draw(tail)
N = 170
for i in range(N):
    t = i / (N - 1)
    dist = 70 + 680 * t
    # slight curve: tail bows downward as it trails
    bend = 90 * t * t
    cx = head[0] + dist * math.cos(tail_dir)
    cy = head[1] + dist * math.sin(tail_dir) + bend - 40 * t
    r = 26 + 150 * t                        # FLARES as it trails (comet-like)
    alpha = int(200 * (1 - t) ** 1.9 + 8)
    col = lerp(ACCENT_LIGHT, ACCENT, min(1.0, 0.25 + t))
    td.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col + (alpha,))
tail = tail.filter(ImageFilter.GaussianBlur(10))
img.alpha_composite(tail)

# 2) particle streaks inside the tail (what reads "comet" at a glance)
streaks = Image.new("RGBA", (S, S), (0, 0, 0, 0))
sd = ImageDraw.Draw(streaks)
for off, ln, w, a in [(-46, 560, 13, 200), (0, 700, 17, 230), (52, 470, 11, 170), (-90, 330, 8, 130), (96, 300, 8, 120)]:
    px = head[0] + off * math.cos(tail_dir + math.pi / 2)
    py = head[1] + off * math.sin(tail_dir + math.pi / 2)
    ex = px + ln * math.cos(tail_dir)
    ey = py + ln * math.sin(tail_dir) + 60 * (ln / 700) ** 2
    sd.line([px, py, ex, ey], fill=(236, 232, 255, a), width=w)
streaks = streaks.filter(ImageFilter.GaussianBlur(7))
img.alpha_composite(streaks)

# 3) head: blazing core + coma halo
halo = Image.new("RGBA", (S, S), (0, 0, 0, 0))
hd = ImageDraw.Draw(halo)
for r, col, a in [(230, ACCENT, 70), (175, ACCENT, 130), (135, ACCENT_LIGHT, 200)]:
    hd.ellipse([head[0] - r, head[1] - r, head[0] + r, head[1] + r], fill=col + (a,))
halo = halo.filter(ImageFilter.GaussianBlur(22))
img.alpha_composite(halo)
d = ImageDraw.Draw(img)
core_r = 104
d.ellipse([head[0] - core_r, head[1] - core_r, head[0] + core_r, head[1] + core_r],
          fill=ACCENT_LIGHT + (255,))
d.ellipse([head[0] - core_r + 16, head[1] - core_r + 16,
           head[0] + core_r - 30, head[1] + core_r - 30], fill=(244, 241, 255, 255))
# tiny highlight for sphericity
d.ellipse([head[0] - 58, head[1] - 62, head[0] - 6, head[1] - 14], fill=WHITE + (255,))

# 4) enhance sparkle, clear of the head
def star(draw, cx, cy, rr, col):
    pts = []
    for k in range(8):
        ang = k * math.pi / 4 - math.pi / 2
        rad = rr if k % 2 == 0 else rr * 0.30
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    draw.polygon(pts, fill=col)


star(d, 880, 130, 74, WHITE + (255,))
star(d, 800, 64, 34, ACCENT_LIGHT + (220,))

# --- exports ---
out_png = os.path.join(HERE, "logo-1024.png")
img.save(out_png)
sizes = [16, 24, 32, 48, 64, 128, 256]
for s in sizes:
    img.resize((s, s), Image.LANCZOS).save(os.path.join(HERE, "logo-%d.png" % s))
img.resize((256, 256), Image.LANCZOS).save(
    os.path.join(HERE, "app.ico"), format="ICO",
    sizes=[(s, s) for s in sizes])
# Copy into ui/ - pywebview's internal server roots at ui/, so the header <img>
# cannot reach ../assets (404 = broken-image icon, found by Nic in v0.3.0).
ui_dir = os.path.join(os.path.dirname(HERE), "ui")
img.resize((128, 128), Image.LANCZOS).save(os.path.join(ui_dir, "logo.png"))
print("logo written:", HERE, "+ ui/logo.png")
print("ico sizes:", sizes)
