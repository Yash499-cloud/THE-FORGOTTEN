"""Generate THE FORGOTTEN upgrade texture atlases (Pillow only).

Outputs to textures/upgraded/:
  T_UI_Atlas.png      1024x1024, 4x4 atlas of NOVA TOYS signs, posters and clue labels
  T_Stain_Atlas.png    512x512,  2x2 RGBA atlas of grime, water, rust and oil decals
  T_ColorTrim_D.png    512x512,  4x4 painted colour swatches for trim strips and panels

Run: ~/.colab-venv/bin/python tools/make_upgrade_textures.py
"""
import os, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "textures", "upgraded")
os.makedirs(OUT, exist_ok=True)
rng = random.Random(1977)


def font(size):
    try:
        return ImageFont.load_default(size=size)
    except Exception:
        return ImageFont.load_default()


def fit_text(d, box, text, size, fill, max_size=None):
    x0, y0, x1, y1 = box
    size = max_size or size
    while size > 8:
        f = font(size)
        bb = d.multiline_textbbox((0, 0), text, font=f, spacing=4, align="center")
        if bb[2] - bb[0] <= (x1 - x0) and bb[3] - bb[1] <= (y1 - y0):
            break
        size -= 1
    bb = d.multiline_textbbox((0, 0), text, font=f, spacing=4, align="center")
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    d.multiline_text(((x0 + x1 - tw) / 2, (y0 + y1 - th) / 2), text, font=f, fill=fill,
                     spacing=4, align="center")


def band(d, y, h, color):
    d.rectangle([0, y, 256, y + h], fill=color)


# 4x4 atlas cells, row-major from top-left. Keep names in sync with upgrade_assets.UI_CELLS.
UI = [
    # (cell index, type, title, sub, bg, ink, accent)
    (0, "logo", "NOVA", "TOYS", (28, 52, 86), (244, 232, 196), (224, 78, 56)),
    (1, "sign", "EXIT", "EVACUATION ROUTE", (12, 80, 52), (238, 244, 232), (160, 214, 150)),
    (2, "sign", "WARNING", "DO NOT ENTER", (198, 154, 26), (24, 24, 22), (24, 24, 22)),
    (3, "sign", "RESTRICTED", "AUTHORIZED STAFF ONLY", (112, 24, 24), (246, 232, 220), (246, 232, 220)),
    (4, "sign", "ACCESS", "COLOUR-CODED PANEL", (34, 46, 66), (238, 226, 190), (84, 160, 210)),
    (5, "sign", "FUSE PANEL", "MAIN RECEPTION BUS", (62, 66, 68), (246, 220, 100), (246, 220, 100)),
    (6, "poster", "NOVA TOYS", "SHIFT SCHEDULE\nA  B  C  D\n06  14  22  OFF", (210, 202, 180), (40, 46, 52), (176, 58, 44)),
    (7, "sign", "EVACUATION", "ASSEMBLE AT LOT A", (34, 92, 60), (236, 244, 232), (236, 244, 232)),
    (8, "poster", "TOY SAFETY", "SMALL PARTS\nKEEP AWAY FROM\nCHILDREN UNDER 3", (218, 180, 58), (44, 34, 24), (184, 46, 38)),
    (9, "sign", "ASSEMBLY", "SEQUENCE: 1 - 2 - 3", (36, 60, 92), (242, 232, 200), (230, 126, 48)),
    (10, "sign", "PACKING", "MATCH SYMBOL TO BOX", (168, 98, 36), (250, 240, 214), (60, 116, 170)),
    (11, "sign", "VALVE MAP", "GREEN  ORANGE  RED", (24, 82, 88), (232, 244, 238), (230, 142, 50)),
    (12, "sign", "POWER", "SWITCH ORDER", (34, 52, 92), (232, 236, 244), (220, 72, 58)),
    (13, "sign", "EXPERIMENT 07", "SUBJECT MATCH REQUIRED", (42, 72, 86), (226, 240, 242), (114, 204, 220)),
    (14, "sign", "MEMORY ARCHIVE", "BACKUP  -  LEVEL 4", (26, 48, 72), (216, 236, 248), (112, 190, 238)),
    (15, "poster", "EMPLOYEE NOTICE", "ALL STAFF REPORT\nTO RECEPTION\n- MANAGEMENT", (204, 198, 178), (40, 40, 44), (172, 56, 48)),
]


def make_ui_atlas():
    S = 1024
    im = Image.new("RGB", (S, S), (22, 24, 28))
    d = ImageDraw.Draw(im)
    for cell, kind, title, sub, bg, ink, acc in UI:
        c, r = cell % 4, cell // 4
        x, y = c * 256, r * 256
        d.rectangle([x, y, x + 255, y + 255], fill=bg)
        # paper / paint wear
        for _ in range(28):
            px, py = x + rng.randint(2, 250), y + rng.randint(2, 250)
            w = rng.randint(2, 26)
            col = tuple(max(0, min(255, v + rng.randint(-18, 18))) for v in bg)
            d.rectangle([px, py, px + w, py + rng.randint(1, 4)], fill=col)
        # border
        d.rectangle([x + 7, y + 7, x + 248, y + 248], outline=ink, width=4)
        if kind == "logo":
            d.rectangle([x + 18, y + 18, x + 238, y + 238], outline=acc, width=8)
            fit_text(d, (x + 26, y + 44, x + 230, y + 140), title, 84, ink)
            fit_text(d, (x + 26, y + 146, x + 230, y + 214), sub, 54, acc)
            d.rectangle([x + 58, y + 220, x + 198, y + 230], fill=acc)
        elif kind == "poster":
            d.rectangle([x + 18, y + 18, x + 238, y + 62], fill=acc)
            fit_text(d, (x + 24, y + 22, x + 232, y + 58), title, 28, (248, 244, 230))
            fit_text(d, (x + 22, y + 74, x + 234, y + 228), sub, 34, ink)
        else:
            band_col = (20, 20, 20) if title == "WARNING" else acc
            d.rectangle([x + 7, y + 172, x + 248, y + 248], fill=band_col)
            fit_text(d, (x + 16, y + 20, x + 240, y + 112), title, 52, ink)
            fit_text(d, (x + 16, y + 120, x + 240, y + 166), sub, 20, ink)
            fit_text(d, (x + 14, y + 178, x + 242, y + 242), sub if title != "WARNING" else "CAUTION", 18,
                     (238, 232, 210) if title in ("WARNING", "WARNING") else bg)
    im.save(os.path.join(OUT, "T_UI_Atlas.png"), optimize=True)


def make_stain_atlas():
    S = 512
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    px = im.load()
    random.seed(7)
    def blob(cx, cy, rx, ry, col, amax, noise=0.35):
        for yy in range(max(0, cy - ry), min(S, cy + ry)):
            for xx in range(max(0, cx - rx), min(S, cx + rx)):
                nx, ny = (xx - cx) / max(1, rx), (yy - cy) / max(1, ry)
                d = math.sqrt(nx * nx + ny * ny)
                wob = 0.16 * math.sin(xx * 0.11 + yy * 0.07) + 0.10 * math.sin(xx * 0.27 - yy * 0.19)
                if d < 0.92 + wob:
                    a = int(max(0.0, min(1.0, (0.98 - d) * 2.2)) * amax)
                    r, g, b, old = px[xx, yy]
                    na = a + old * (255 - a) // 255
                    if na > 0:
                        px[xx, yy] = ((col[0] * a + r * old * (255 - a) // 255) // max(1, na),
                                      (col[1] * a + g * old * (255 - a) // 255) // max(1, na),
                                      (col[2] * a + b * old * (255 - a) // 255) // max(1, na), na)
    # cell 0: damp concrete
    blob(70, 70, 52, 42, (28, 32, 34), 170); blob(110, 90, 42, 36, (44, 50, 48), 130)
    # cell 1: water stain
    blob(330, 70, 58, 48, (32, 58, 64), 170); blob(300, 46, 32, 30, (70, 104, 108), 110)
    # cell 2: rust streak
    for i in range(16):
        blob(70 + rng.randint(-40, 40), 300 + rng.randint(-30, 40), rng.randint(8, 22), rng.randint(26, 54),
             (120, 58, 26), rng.randint(90, 180))
    # cell 3: oil spill
    blob(330, 330, 60, 38, (12, 12, 14), 205); blob(300, 310, 28, 24, (26, 24, 22), 130)
    im = im.filter(ImageFilter.GaussianBlur(1.2))
    im.save(os.path.join(OUT, "T_Stain_Atlas.png"), optimize=True)


SWATCHES = [
    ("company_blue", (52, 86, 116)), ("rust_orange", (162, 82, 38)), ("dirty_teal", (38, 102, 104)),
    ("faded_yellow", (196, 164, 54)), ("toy_red", (158, 54, 46)), ("toy_blue", (60, 106, 148)),
    ("toy_green", (70, 128, 84)), ("emergency_red", (142, 26, 24)), ("cold_white", (190, 196, 192)),
    ("hospital_green", (118, 152, 132)), ("dark_grey", (62, 66, 70)), ("cream", (184, 174, 150)),
    ("black_steel", (38, 42, 46)), ("concrete_dirty", (112, 108, 100)), ("warning_yellow", (204, 160, 32)),
    ("wet_floor", (48, 64, 64)),
]


def make_color_trim():
    S = 512
    im = Image.new("RGB", (S, S))
    d = ImageDraw.Draw(im)
    random.seed(11)
    cell = 128
    for i, (name, col) in enumerate(SWATCHES):
        c, r = i % 4, i // 4
        x, y = c * cell, r * cell
        d.rectangle([x, y, x + cell - 1, y + cell - 1], fill=col)
        d.rectangle([x, y, x + cell - 1, y + 9], fill=tuple(min(255, v + 26) for v in col))
        d.rectangle([x, y + cell - 10, x + cell - 1, y + cell - 1], fill=tuple(max(0, v - 24) for v in col))
        for _ in range(70):
            px, py = x + rng.randint(0, cell - 1), y + rng.randint(10, cell - 11)
            length = rng.randint(1, 8)
            delta = rng.randint(-14, 14)
            col2 = tuple(max(0, min(255, v + delta)) for v in col)
            d.line([px, py, px + length, py + rng.choice([-1, 0, 0, 1])], fill=col2, width=1)
        # paint chips show grey concrete
        for _ in range(5):
            px, py = x + rng.randint(4, cell - 14), y + rng.randint(12, cell - 14)
            w, h = rng.randint(3, 12), rng.randint(2, 6)
            d.rectangle([px, py, px + w, py + h], fill=(116, 114, 108))
    im.save(os.path.join(OUT, "T_ColorTrim_D.png"), optimize=True)


if __name__ == "__main__":
    make_ui_atlas()
    make_stain_atlas()
    make_color_trim()
    for f in sorted(os.listdir(OUT)):
        print("wrote textures/upgraded/" + f, os.path.getsize(os.path.join(OUT, f)))
