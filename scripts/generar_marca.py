"""Genera los logos e íconos de MangaLa a partir de la carpeta MangaLaIcons.

Uso: python scripts/generar_marca.py <carpeta_iconos> <repo>
Necesita Pillow y numpy (pip install pillow numpy).
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

SRC, REPO = sys.argv[1], sys.argv[2]
PUB = os.path.join(REPO, "public")
BRAND = os.path.join(PUB, "brand")
MOB = os.path.join(REPO, "mobile", "assets")
os.makedirs(BRAND, exist_ok=True)
os.makedirs(os.path.join(MOB, "brand"), exist_ok=True)

CACAO = (44, 29, 22)
AMBER = (229, 158, 54)
CREAM = (245, 229, 203)


def load(name):
    return Image.open(os.path.join(SRC, name)).convert("RGB")


def bg_color(im):
    a = np.asarray(im).astype(float)
    corners = np.concatenate([a[:40, :40].reshape(-1, 3), a[-40:, -40:].reshape(-1, 3),
                              a[:40, -40:].reshape(-1, 3), a[-40:, :40].reshape(-1, 3)])
    return corners.mean(axis=0)


def content_bbox(im, thresh=60):
    a = np.asarray(im).astype(float)
    d = np.linalg.norm(a - bg_color(im), axis=2)
    ys, xs = np.where(d > thresh)
    return xs.min(), ys.min(), xs.max(), ys.max()


def square_crop(im, pad_ratio):
    x0, y0, x1, y1 = content_bbox(im)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    side = max(x1 - x0, y1 - y0) * (1 + pad_ratio)
    box = (int(cx - side / 2), int(cy - side / 2), int(cx + side / 2), int(cy + side / 2))
    return im.crop(box)


def rounded(im, radius_ratio):
    im = im.convert("RGBA")
    w, h = im.size
    mask = Image.new("L", (w * 4, h * 4), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w * 4 - 1, h * 4 - 1), radius=int(w * 4 * radius_ratio), fill=255)
    im.putalpha(mask.resize((w, h), Image.LANCZOS))
    return im


def transparent_face(im):
    """Cara crema sobre fondo transparente (para el ícono adaptable de Android)."""
    a = np.asarray(im).astype(float)
    bg = bg_color(im)
    d = np.linalg.norm(a - bg, axis=2)
    # Los ojos y manchas cacao quedan dentro de la cara: rellenamos la silueta.
    solid = d > 90
    from PIL import ImageFilter
    sil = Image.fromarray((solid * 255).astype("uint8"))
    # Relleno de huecos: inundamos el fondo desde las esquinas y lo invertimos.
    flood = sil.copy()
    ImageDraw.floodfill(flood, (0, 0), 128)
    f = np.asarray(flood)
    mask = np.where(f == 128, 0, 255).astype("uint8")
    mask = Image.fromarray(mask).filter(ImageFilter.GaussianBlur(1.2))
    out = im.convert("RGBA")
    out.putalpha(mask)
    return out


# ---------- Marca (cara de Balam, 5.jpg) ----------
face = load("5.jpg")
mark = square_crop(face, 0.16)
mark_tile = mark.resize((512, 512), Image.LANCZOS)
mark_tile.resize((256, 256), Image.LANCZOS).save(os.path.join(BRAND, "balam.webp"), quality=90, method=6)

# Favicon: recorte más justo y esquinas redondeadas.
fav = square_crop(face, 0.06).resize((384, 384), Image.LANCZOS)
fav_r = rounded(fav, 0.22)
fav_r.resize((96, 96), Image.LANCZOS).save(os.path.join(PUB, "favicon.png"), optimize=True)
fav_r.resize((32, 32), Image.LANCZOS).save(os.path.join(PUB, "favicon-32.png"), optimize=True)
square_crop(face, 0.14).resize((180, 180), Image.LANCZOS).save(os.path.join(PUB, "apple-touch-icon.png"), optimize=True)

# ---------- Logotipo (2.jpg) sin fondo, en dos tonos ----------
word = load("2.jpg")
x0, y0, x1, y1 = content_bbox(word, thresh=70)
pad = 24
word = word.crop((x0 - pad, y0 - pad, x1 + pad, y1 + pad))
a = np.asarray(word).astype(float)
bg = bg_color(load("2.jpg"))
amber_src = np.array([229, 158, 54], float)
cream_src = np.array([245, 228, 200], float)
v = a - bg
amber_dir = amber_src - bg
cream_dir = cream_src - bg
norm = np.linalg.norm(v, axis=2) + 1e-6
cos_a = (v @ amber_dir) / (norm * np.linalg.norm(amber_dir))
cos_c = (v @ cream_dir) / (norm * np.linalg.norm(cream_dir))
# Ámbar o crema según la dirección del color respecto al fondo (sirve también en los bordes suavizados).
is_amber = cos_a > cos_c
target_len = np.where(is_amber, np.linalg.norm(amber_dir), np.linalg.norm(cream_dir))
alpha = np.clip(np.linalg.norm(v, axis=2) / target_len, 0, 1)
alpha[alpha < 0.08] = 0


def wordmark(letter_rgb):
    rgb = np.where(is_amber[..., None], np.array(AMBER, float), np.array(letter_rgb, float))
    out = np.dstack([rgb, alpha * 255]).astype("uint8")
    im = Image.fromarray(out, "RGBA")
    h = 120
    w = round(im.width * h / im.height)
    return im.resize((w, h), Image.LANCZOS)


wordmark(CACAO).save(os.path.join(BRAND, "mangala-logo.webp"), quality=92, method=6, lossless=False)
wordmark(CREAM).save(os.path.join(BRAND, "mangala-logo-crema.webp"), quality=92, method=6, lossless=False)
print("wordmark aspect", wordmark(CACAO).size)

# ---------- Imagen para compartir (1.jpg) 1200x630 ----------
lock = load("1.jpg")
canvas = Image.new("RGB", (1200, 630), tuple(int(c) for c in bg_color(lock)))
lw = 1100
lh = round(lock.height * lw / lock.width)
canvas.paste(lock.resize((lw, lh), Image.LANCZOS), ((1200 - lw) // 2, (630 - lh) // 2))
canvas.save(os.path.join(BRAND, "mangala-og.jpg"), quality=86, optimize=True, progressive=True)

# ---------- App móvil ----------
icon = square_crop(face, 0.30).resize((1024, 1024), Image.LANCZOS)
icon.quantize(colors=128, method=Image.Quantize.MEDIANCUT).save(os.path.join(MOB, "icon.png"), optimize=True)
print("bg 5.jpg", "#%02X%02X%02X" % tuple(int(round(c)) for c in bg_color(face)))
# Ícono adaptable de Android: la cara cabe en la zona segura (66 %).
fg_face = transparent_face(square_crop(face, 0.06))
fg = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
inner = 600
fg.paste(fg_face.resize((inner, inner), Image.LANCZOS), ((1024 - inner) // 2, (1024 - inner) // 2), fg_face.resize((inner, inner), Image.LANCZOS))
fg.quantize(colors=128, method=Image.Quantize.FASTOCTREE).save(os.path.join(MOB, "adaptive-icon.png"), optimize=True)
rounded(square_crop(face, 0.10).resize((256, 256), Image.LANCZOS), 0.22).save(
    os.path.join(MOB, "brand", "balam-mark.png"), optimize=True)
fav_r.resize((48, 48), Image.LANCZOS).save(os.path.join(MOB, "favicon.png"), optimize=True)

for root, _, files in os.walk(BRAND):
    for f in files:
        p = os.path.join(root, f)
        print(p, Image.open(p).size, os.path.getsize(p))
for p in ["favicon.png", "favicon-32.png", "apple-touch-icon.png"]:
    print(p, os.path.getsize(os.path.join(PUB, p)))
for root, _, files in os.walk(MOB):
    for f in files:
        p = os.path.join(root, f)
        print(p, Image.open(p).size, os.path.getsize(p))
