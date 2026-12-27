"""Render a 2D plan map of the 24-area world from layout JSON (Pillow)."""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
layout = json.load(open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "layout", "world_layout.json")))
out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "..", "docs", "world_map_plan.png")

CH_COLORS = {1: (86, 140, 96), 2: (176, 124, 60), 3: (62, 118, 168), 4: (150, 78, 150)}
BG = (14, 15, 18)
PAD = 60
S = 3.2  # pixels per metre
xs, ys = [], []
for a in layout["areas"]:
    xs += [a["x0"], a["x1"]]; ys += [a["y0"], a["y1"]]
for c in layout["corridors"]:
    xs += [c["x0"], c["x1"]]; ys += [c["y0"], c["y1"]]
X0, X1, Y0, Y1 = min(xs), max(xs), min(ys), max(ys)
W = int((X1 - X0) * S + 2 * PAD)
H = int((Y1 - Y0) * S + 2 * PAD + 70)

def T(x, y):
    """world metres -> pixel (north up)."""
    return (PAD + (x - X0) * S, H - 100 - (y - Y0) * S)

img = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(img)
try:
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 17)
    small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 12)
    big = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 26)
except Exception:
    font = small = big = ImageFont.load_default()

# corridors + secret rooms
for c in layout["corridors"]:
    p0, p1 = T(c["x0"], c["y1"]), T(c["x1"], c["y0"])
    col = (70, 74, 84) if c["kind"] != "stair" else (120, 90, 60)
    if c["kind"] == "shaft":
        col = (130, 110, 60)
    d.rectangle([p0, p1], fill=col, outline=(110, 116, 130))
for s in layout["secret_rooms"]:
    p0, p1 = T(s["x0"], s["y1"]), T(s["x1"], s["y0"])
    d.rectangle([p0, p1], fill=(50, 40, 60), outline=(220, 80, 220), width=2)
# areas
for a in layout["areas"]:
    p0, p1 = T(a["x0"], a["y1"]), T(a["x1"], a["y0"])
    col = CH_COLORS[a["chapter"]]
    d.rectangle([p0, p1], fill=tuple(int(c * 0.55) for c in col), outline=col, width=3)
    cx, cy = T(*a["center_m"][:2])
    d.text((cx, cy - 16), a["id"], fill=(255, 255, 255), font=font, anchor="mm")
    # wrap name into short lines
    words = a["name"].split()
    lines, cur = [], ""
    for w in words:
        if len(cur) + len(w) + 1 > 16:
            lines.append(cur); cur = w
        else:
            cur = (cur + " " + w).strip()
    if cur: lines.append(cur)
    for i, ln in enumerate(lines):
        d.text((cx, cy + 2 + i * 14), ln, fill=(225, 228, 235), font=small, anchor="mm")
# portals (doors) as yellow dots; elevator portals cyan
for p in layout["portals"]:
    gx, gy = p["gap_m"][0], p["gap_m"][1]
    px, py = T(gx, gy)
    col = (80, 220, 255) if p["kind"] == "elevator" else ((255, 90, 255) if p["kind"] == "hidden" else (255, 220, 70))
    r = 5 if p["kind"] == "walk" else 7
    d.ellipse([px - r, py - r, px + r, py + r], fill=col, outline=(20, 20, 20))
# chapter labels + legend
legend = [
    ("Chapter 1 - The Arrival (z = 0 m)", CH_COLORS[1]),
    ("Chapter 2 - The Playground (z = 0 m)", CH_COLORS[2]),
    ("Chapter 3 - The Descent (z = -9 m / A18 -21 m)", CH_COLORS[3]),
    ("Chapter 4 - The Forgotten Truth (z = -21 m)", CH_COLORS[4]),
]
for i, (txt, col) in enumerate(legend):
    lx = PAD + i * 360
    d.rectangle([lx, H - 66, lx + 20, H - 46], fill=col)
    d.text((lx + 28, H - 66), txt, fill=(230, 232, 238), font=small)
d.text((PAD, 14), "THE FORGOTTEN - 24-area world plan (24 areas, 24 connectors, 6 secret rooms, 53 portals)", fill=(240, 240, 245), font=big)
d.text((PAD, H - 30), "yellow = walk portal   cyan = elevator portal   magenta = hidden secret door   grey = corridor   brown = stairwell   purple = secret room",
       fill=(180, 184, 196), font=small)
os.makedirs(os.path.dirname(out), exist_ok=True)
img.save(out, optimize=True)
print("plan map:", out, img.size)
