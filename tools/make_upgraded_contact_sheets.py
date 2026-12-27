"""Build contact sheets + combined PZ08 preview + ZIP for the upgraded gallery.

Run with Pillow-enabled Python after previews are rendered:
  ~/.colab-venv/bin/python tools/make_upgraded_contact_sheets.py
"""
import os, json, zipfile
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPG = os.path.join(ROOT, "exports", "upgraded")
PV = os.path.join(UPG, "previews")
OUT = os.path.join(PV, "contact_sheets")
os.makedirs(OUT, exist_ok=True)
LAYOUT = json.load(open(os.path.join(ROOT, "layout", "world_layout.json")))
AREAS = {a["id"]: a for a in LAYOUT["areas"]}
CORRIDORS = {c["id"]: c for c in LAYOUT["corridors"]}
SECRETS = {s["id"]: s for s in LAYOUT["secret_rooms"]}

FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def font(size):
    try:
        return ImageFont.truetype(FONT_PATH, size)
    except Exception:
        return ImageFont.load_default()


def safe_name(s):
    return "".join(c if (c.isalnum() or c in "_") else "_" for c in s.replace(" ", "_")).strip("_")


def label_from_file(fn):
    base = os.path.splitext(os.path.basename(fn))[0]
    for suf in ("_interior",):
        if base.endswith(suf):
            base = base[: -len(suf)]
    return base.replace("_", " ")


def sheet(files, cols, thumb_w, label_h, out_name, title, pad=12, top=50, font_size=15, title_size=24):
    if not files:
        print("[warn] no files for", out_name)
        return
    thumb_h = round(thumb_w * 9 / 16)
    rows = (len(files) + cols - 1) // cols
    W = cols * thumb_w + (cols + 1) * pad
    H = top + rows * (thumb_h + label_h + pad) + pad
    canvas = Image.new("RGB", (W, H), (16, 18, 24))
    d = ImageDraw.Draw(canvas)
    d.text((pad, 10), title, fill=(235, 235, 235), font=font(title_size))
    for i, (path, label) in enumerate(files):
        im = Image.open(path).convert("RGB").resize((thumb_w, thumb_h), Image.LANCZOS)
        x = pad + (i % cols) * (thumb_w + pad)
        y = top + (i // cols) * (thumb_h + label_h + pad)
        canvas.paste(im, (x, y))
        d.text((x + 4, y + thumb_h + 5), label, fill=(215, 215, 215), font=font(font_size))
    canvas.save(os.path.join(OUT, out_name), optimize=True)
    print("wrote", out_name, canvas.size)


def find_preview(folder, prefix):
    for f in sorted(os.listdir(os.path.join(PV, folder))):
        if f.startswith(prefix) and f.endswith(".png"):
            return os.path.join(PV, folder, f)
    return None


def combine_pz08():
    """Combine the two PZ08 location panels into one labeled side-by-side preview."""
    a = find_preview("puzzles", "PZ08_A19_")
    b = find_preview("puzzles", "PZ08_A22_")
    out = os.path.join(PV, "puzzles", "PZ08_Experiment_ID_and_Archive_Access.png")
    if not (a and b):
        print("[warn] PZ08 panels missing; cannot combine")
        return out
    ims = [Image.open(p).convert("RGB").resize((800, 450), Image.LANCZOS) for p in (a, b)]
    labels = ["A19 - Experiment identification", "A22 - Memory archive access"]
    pad, top, lab_h = 14, 52, 34
    W = 2 * 800 + 3 * pad
    H = top + 450 + lab_h + pad
    canvas = Image.new("RGB", (W, H), (16, 18, 24))
    d = ImageDraw.Draw(canvas)
    d.text((pad, 12), "PZ08 - Experiment ID and Archive Access (two physical locations)", fill=(235, 235, 235), font=font(24))
    for i, (im, lab) in enumerate(zip(ims, labels)):
        x = pad + i * (800 + pad)
        canvas.paste(im, (x, top))
        d.text((x + 6, top + 450 + 7), lab, fill=(220, 220, 220), font=font(18))
    canvas.save(out, optimize=True)
    print("wrote", os.path.basename(out), canvas.size)
    return out


def main():
    # 1. area sheets per chapter
    for ch in (1, 2, 3, 4):
        files = []
        for aid, rec in AREAS.items():
            if rec["chapter"] != ch:
                continue
            fp = find_preview("areas", aid + "_")
            if fp:
                files.append((fp, f"{aid} {rec['name']}"))
        sheet(files, 3, 520, 28, f"CH{ch}_areas_contact.png",
              f"THE FORGOTTEN - Chapter {ch} upgraded areas ({len(files)})")

    # 2. all 24 areas
    files = []
    for aid, rec in AREAS.items():
        fp = find_preview("areas", aid + "_")
        if fp:
            files.append((fp, f"{aid} {rec['name']}"))
    sheet(files, 4, 440, 26, "ALL_24_areas_contact.png",
          f"THE FORGOTTEN - all {len(files)} upgraded areas (Chapter 1-4)", font_size=13, title_size=24)

    # 3. world + chapter overviews
    wf = []
    for nm, lab in (("world_overview.png", "World overview (oblique)"), ("world_topdown.png", "World top-down"),
                    ("CH1_overview.png", "Chapter 1 overview"), ("CH2_overview.png", "Chapter 2 overview"),
                    ("CH3_overview.png", "Chapter 3 overview"), ("CH4_overview.png", "Chapter 4 overview")):
        p = os.path.join(PV, "world", nm)
        if os.path.exists(p):
            wf.append((p, lab))
    sheet(wf, 2, 720, 30, "WORLD_contact.png", "THE FORGOTTEN - upgraded world and chapter overviews", font_size=17)

    # 4. corridors (in layout order)
    files = []
    for cid, rec in CORRIDORS.items():
        fp = find_preview("corridors", cid + "_")
        if fp:
            files.append((fp, f"{cid} {rec['name']}"))
    sheet(files, 4, 390, 24, "CORRIDORS_24_contact.png",
          f"THE FORGOTTEN - all {len(files)} upgraded corridor interiors", font_size=12, title_size=22)

    # 5. secrets
    files = []
    for sid, rec in SECRETS.items():
        fp = find_preview("secrets", sid + "_")
        if fp:
            files.append((fp, f"{sid} {rec['name']} ({rec.get('parent_area', '')})"))
    sheet(files, 3, 520, 28, "SECRETS_6_contact.png",
          f"THE FORGOTTEN - all {len(files)} upgraded secret rooms", font_size=15, title_size=24)

    # 6. puzzles (PZ08 combined as one panel)
    pz08 = combine_pz08()
    files = []
    for pid in [f"PZ{i:02d}" for i in range(1, 9)]:
        if pid == "PZ08":
            if os.path.exists(pz08):
                files.append((pz08, "PZ08 Experiment ID and Archive Access (A19 + A22)"))
            continue
        fp = find_preview("puzzles", pid + "_")
        if fp:
            files.append((fp, label_from_file(fp).replace("PZ0", "PZ0")))
    sheet(files, 4, 440, 30, "PUZZLES_8_contact.png",
          f"THE FORGOTTEN - {len(files)} physical puzzle setups (art only, no logic)", font_size=13, title_size=24)

    # 7. ZIP with all previews + sheets
    zpath = os.path.join(UPG, "THE_FORGOTTEN_upgraded_previews.zip")
    count = 0
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for base, _dirs, fs in os.walk(PV):
            for f in sorted(fs):
                if f.lower().endswith(".png"):
                    full = os.path.join(base, f)
                    z.write(full, os.path.relpath(full, PV))
                    count += 1
    with zipfile.ZipFile(zpath) as z:
        bad = z.testzip()
    print("zip", zpath, "files", count, "bytes", os.path.getsize(zpath), "testzip", bad)


if __name__ == "__main__":
    main()
