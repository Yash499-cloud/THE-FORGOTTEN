"""Build contact sheets for the world, corridor and secret-room gallery views."""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FP = os.path.join(ROOT, "exports", "final_previews")
OUT = os.path.join(FP, "contact_sheets")
os.makedirs(OUT, exist_ok=True)

FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
def font(size):
    try:
        return ImageFont.truetype(FONT_PATH, size)
    except Exception:
        return ImageFont.load_default()


def sheet(files, cols, thumb_w, label_h, out_name, title):
    thumb_h = round(thumb_w * 9 / 16)
    rows = (len(files) + cols - 1) // cols
    pad = 12
    top = 46
    W = cols * thumb_w + (cols + 1) * pad
    H = top + rows * (thumb_h + label_h + pad) + pad
    canvas = Image.new("RGB", (W, H), (16, 18, 24))
    d = ImageDraw.Draw(canvas)
    d.text((pad, 10), title, fill=(235, 235, 235), font=font(22))
    for i, (path, label) in enumerate(files):
        im = Image.open(path).convert("RGB").resize((thumb_w, thumb_h), Image.LANCZOS)
        x = pad + (i % cols) * (thumb_w + pad)
        y = top + (i // cols) * (thumb_h + label_h + pad)
        canvas.paste(im, (x, y))
        d.text((x + 4, y + thumb_h + 5), label, fill=(210, 210, 210), font=font(15))
    canvas.save(os.path.join(OUT, out_name), optimize=True)
    print("wrote", out_name, canvas.size)


def collect(folder, order=None):
    files = sorted(f for f in os.listdir(os.path.join(FP, folder)) if f.lower().endswith(".png"))
    if order:
        rank = {v: i for i, v in enumerate(order)}
        files.sort(key=lambda f: (rank.get(f.split("_")[0], 999), f))
    return [(os.path.join(FP, folder, f), os.path.splitext(f)[0]) for f in files]


def main():
    world_files = collect("world")
    world_files.sort(key=lambda p: (0 if "world_" in os.path.basename(p[0]) else 1, os.path.basename(p[0])))
    sheet(world_files, 2, 720, 30, "WORLD_contact.png", "THE FORGOTTEN - world and chapter overviews")

    corr_files = collect("connectors")
    order = [f"C{i:02d}" for i in range(1, 24)] + ["ELEV", "PELEV", "C18"]
    def ckey(item):
        base = os.path.basename(item[0])
        for i, cid in enumerate(order):
            if f"_{cid}_" in base:
                return i
        return 999
    corr_files.sort(key=ckey)
    corr = [(p, os.path.basename(p).replace("_interior.png", "")) for p, _ in corr_files
            if "interior" in os.path.basename(p)]
    sheet(corr, 4, 390, 26, "CORRIDORS_contact.png", "THE FORGOTTEN - all 24 corridor interiors")

    sec_files = collect("secrets", order=[f"S{i:02d}" for i in range(1, 7)])
    sheet([(p, os.path.splitext(os.path.basename(p))[0]) for p, _ in sec_files],
          3, 520, 26, "SECRETS_contact.png", "THE FORGOTTEN - all 6 secret rooms")


if __name__ == "__main__":
    main()
