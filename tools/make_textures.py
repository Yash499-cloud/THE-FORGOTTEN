"""Generate mobile-optimized tileable PBR-ish textures (512px) + trim sheet (1024x512).
Pure numpy + Pillow. Run on Colab (or any machine with numpy/Pillow)."""
import os, sys, numpy as np
from PIL import Image

OUT = sys.argv[1] if len(sys.argv) > 1 else "textures"
os.makedirs(OUT, exist_ok=True)
N = 512
rng = np.random.default_rng(7)

def fnoise(n, beta=1.6, seed=0):
    """Periodic (tileable) 1/f^beta noise in [0,1]."""
    r = np.random.default_rng(seed)
    f = np.fft.fftfreq(n)[:, None] ** 2 + np.fft.fftfreq(n)[None, :] ** 2
    f[0, 0] = 1.0
    spec = (r.normal(size=(n, n)) + 1j * r.normal(size=(n, n))) / (f ** (beta / 2.0))
    spec[0, 0] = 0
    x = np.fft.ifft2(spec).real
    x -= x.min(); x /= (x.max() + 1e-9)
    return x

def save(name, arr):
    arr = np.clip(arr, 0, 1)
    Image.fromarray((arr * 255).astype(np.uint8)).save(os.path.join(OUT, name), optimize=True)

def normal_from_height(h, strength=2.0):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength
    nz = np.ones_like(h)
    l = np.sqrt(dx * dx + dy * dy + nz * nz)
    n = np.stack([-dx / l, -dy / l, nz / l], -1) * 0.5 + 0.5
    return n

def tint(gray, c0, c1, mask=None):
    g = gray[..., None]
    col = np.array(c0)[None, None, :] * (1 - g) + np.array(c1)[None, None, :] * g
    return col

def streaks(n, seed, count=26):
    r = np.random.default_rng(seed)
    m = np.zeros((n, n))
    for _ in range(count):
        x = r.integers(0, n); y0 = r.integers(0, n); ln = r.integers(n // 6, n // 2); w = r.integers(1, 4)
        ys = (np.arange(ln) + y0) % n
        m[ys, x:x + w] = np.maximum(m[ys, x:x + w], r.uniform(0.4, 1.0))
    return m

def make_concrete():
    n1, n2, n3 = fnoise(N, 2.0, 11), fnoise(N, 1.2, 12), fnoise(N, 0.7, 13)
    h = 0.65 * n1 + 0.25 * n2 + 0.10 * n3
    alb = tint(0.35 + 0.45 * h, (0.22, 0.21, 0.20), (0.62, 0.60, 0.55))
    st = streaks(N, 14, 20)[..., None]
    alb = alb * (1 - 0.35 * st) + np.array([0.10, 0.09, 0.07]) * 0.35 * st  # water stains
    return alb, h

def make_tile():
    y, x = np.mgrid[0:N, 0:N]
    g = 64  # 8x8 tiles
    grout = ((x % g < 3) | (y % g < 3)).astype(float)
    r = np.random.default_rng(21)
    tile_id = (y // g) * 8 + (x // g)
    var = r.uniform(0.85, 1.05, 64)[tile_id]
    n = fnoise(N, 1.4, 22)
    base = (0.50 + 0.10 * n) * var
    alb = tint(base, (0.44, 0.45, 0.42), (0.78, 0.78, 0.72))
    alb = alb * (1 - grout[..., None]) + np.array([0.08, 0.08, 0.07]) * grout[..., None]
    dirt = fnoise(N, 2.2, 23)[..., None]
    alb = alb * (0.72 + 0.28 * dirt)
    return alb, (1 - grout) * 0.8 + 0.1 * n

def make_metal():
    n = fnoise(N, 1.1, 31); n2 = fnoise(N, 2.3, 32)
    y, x = np.mgrid[0:N, 0:N]
    plate = (((x // 128) + (y // 128)) % 2) * 0.06
    seam = ((x % 128 < 2) | (y % 128 < 2)).astype(float)
    h = 0.55 + 0.25 * n + plate - 0.5 * seam
    alb = tint(0.32 + 0.30 * n + 0.12 * plate, (0.16, 0.18, 0.19), (0.50, 0.53, 0.55))
    rust = np.clip((fnoise(N, 1.8, 33) - 0.58) * 4.0, 0, 1)[..., None]
    alb = alb * (1 - rust) + np.array([0.38, 0.18, 0.07]) * rust
    scr = streaks(N, 34, 14)[..., None]
    alb = alb + 0.10 * scr
    return alb, h

def make_rust():
    n = fnoise(N, 1.3, 41); n2 = fnoise(N, 2.2, 42); n3 = fnoise(N, 0.8, 43)
    h = 0.6 * n + 0.3 * n2 + 0.1 * n3
    alb = tint(h, (0.17, 0.09, 0.05), (0.55, 0.30, 0.12))
    dark = np.clip((n2 - 0.55) * 3, 0, 1)[..., None]
    alb = alb * (1 - 0.5 * dark)
    return alb, h

def make_carpet():
    n = fnoise(N, 0.6, 51); n2 = fnoise(N, 1.8, 52)
    y, x = np.mgrid[0:N, 0:N]
    weave = 0.5 + 0.25 * np.sin(x * 1.3) * np.sin(y * 1.3)
    h = 0.4 * n + 0.3 * n2 + 0.3 * weave
    alb = tint(h, (0.10, 0.11, 0.13), (0.34, 0.30, 0.34))
    stain = np.clip((fnoise(N, 2.4, 53) - 0.6) * 3, 0, 1)[..., None]
    alb = alb * (1 - 0.4 * stain)
    return alb, h

def make_rubber():
    n = fnoise(N, 0.9, 61); n2 = fnoise(N, 1.8, 62)
    dots = (np.random.default_rng(63).uniform(size=(N, N)) > 0.94).astype(float)
    h = 0.5 * n + 0.3 * n2 + 0.2 * dots
    alb = tint(h, (0.08, 0.08, 0.09), (0.24, 0.24, 0.26))
    return alb, h

def make_wet():
    n = fnoise(N, 1.6, 71); n2 = fnoise(N, 0.8, 72)
    h = 0.7 * n + 0.3 * n2
    alb = tint(h, (0.09, 0.11, 0.11), (0.30, 0.33, 0.30))
    algae = np.clip((fnoise(N, 2.0, 73) - 0.5) * 3, 0, 1)[..., None]
    alb = alb * (1 - 0.5 * algae) + np.array([0.12, 0.20, 0.10]) * 0.5 * algae
    return alb, h

def make_nature():
    n = fnoise(N, 1.7, 81); n2 = fnoise(N, 0.9, 82); n3 = fnoise(N, 2.4, 83)
    h = 0.5 * n + 0.3 * n2 + 0.2 * n3
    alb = tint(h, (0.06, 0.08, 0.05), (0.26, 0.25, 0.14))
    moss = np.clip((n3 - 0.5) * 3, 0, 1)[..., None]
    alb = alb * (1 - 0.5 * moss) + np.array([0.10, 0.19, 0.07]) * 0.5 * moss
    return alb, h

def make_hazard():
    y, x = np.mgrid[0:N, 0:N]
    s = (((x + y) // 48) % 2).astype(float)
    n = fnoise(N, 1.5, 91)
    alb = np.where(s[..., None] > 0.5, np.array([0.78, 0.60, 0.06]), np.array([0.07, 0.07, 0.07])) * (0.75 + 0.25 * n[..., None])
    wear = np.clip((fnoise(N, 1.1, 92) - 0.62) * 5, 0, 1)[..., None]
    alb = alb * (1 - 0.7 * wear) + np.array([0.28, 0.26, 0.24]) * 0.7 * wear
    return alb, 0.5 + 0.2 * n

def make_wood():
    y, x = np.mgrid[0:N, 0:N]
    grain = 0.5 + 0.5 * np.sin((x * 0.08 + fnoise(N, 2.0, 101) * 6.0) * 3.0)
    n = fnoise(N, 1.2, 102)
    h = 0.5 * grain + 0.5 * n
    alb = tint(0.25 + 0.5 * h, (0.16, 0.10, 0.06), (0.48, 0.32, 0.18))
    return alb, h

def make_water():
    n = fnoise(N, 2.1, 111); n2 = fnoise(N, 1.3, 112)
    h = 0.6 * n + 0.4 * n2
    alb = tint(h, (0.03, 0.07, 0.08), (0.10, 0.22, 0.23))
    return alb, h

def make_glass():
    n = fnoise(N, 2.2, 121); n2 = fnoise(N, 1.0, 122)
    h = 0.7 * n + 0.3 * n2
    alb = tint(0.35 + 0.5 * h, (0.22, 0.32, 0.36), (0.62, 0.76, 0.80))
    y, x = np.mgrid[0:N, 0:N]
    frame = ((x % 128 < 6) | (y % 128 < 6)).astype(float)[..., None]
    alb = alb * (1 - frame) + np.array([0.12, 0.13, 0.14]) * frame
    return alb, h

def make_emissive():
    y, x = np.mgrid[0:N, 0:N]
    grid = ((x % 64 < 4) | (y % 64 < 4)).astype(float)[..., None]
    n = fnoise(N, 2.0, 131)[..., None]
    alb = np.array([1.0, 0.74, 0.38])[None, None, :] * (0.72 + 0.28 * n)
    alb = alb * (1 - 0.85 * grid) + np.array([0.12, 0.09, 0.06]) * 0.85 * grid
    return alb, 0.5 + 0.2 * fnoise(N, 1.4, 132)

MAKERS = {"glass": make_glass, "emissive": make_emissive, "concrete": make_concrete, "tile": make_tile, "metal": make_metal, "rust": make_rust,
          "carpet": make_carpet, "rubber": make_rubber, "wet": make_wet, "nature": make_nature,
          "hazard": make_hazard, "wood": make_wood, "water": make_water}

if __name__ == "__main__":
    total = 0
    for name, fn in MAKERS.items():
        alb, h = fn()
        if name in ("glass", "emissive"):
            pass
        for suffix, data in (("_D.png", alb), ("_N.png", normal_from_height(h, 2.2))):
            fn_out = f"T_{name}{suffix}"
            save(fn_out, data)
            p = os.path.join(OUT, fn_out)
            total += os.path.getsize(p)
    # trim sheet: 1024x512 = 4 x 2 tiles of 256x256 packed from existing materials
    sheet = Image.new("RGB", (1024, 512))
    order = ["concrete", "metal", "rust", "tile", "hazard", "wood", "wet", "carpet"]
    for i, nm in enumerate(order):
        alb, _ = MAKERS[nm]()
        im = Image.fromarray((np.clip(alb, 0, 1) * 255).astype(np.uint8)).resize((256, 256), Image.LANCZOS)
        sheet.paste(im, ((i % 4) * 256, (i // 4) * 256))
    sheet.save(os.path.join(OUT, "T_TrimSheet_D.png"), optimize=True)
    total += os.path.getsize(os.path.join(OUT, "T_TrimSheet_D.png"))
    print("textures written:", len(os.listdir(OUT)), "total bytes:", total)
