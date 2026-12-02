"""
Imágenes de ejemplo para los datos sembrados (portadas, páginas, avatares, banners y fichas del glosario).

La base de datos apunta a archivos /media/*.webp que antes nunca se creaban. Al arrancar, el backend
llama a ensure_demo_media(): genera SOLO los archivos que falten, con un estilo sencillo y marcados
como "ejemplo". Nunca sobrescribe imágenes reales subidas por los autores (W5A).

Obras de ejemplo (app/ejemplos.py): sus portadas reales viven en app/ejemplos_media/ y se copian a
/media/ejemplos/; las páginas de sus capítulos se arman con recortes de la portada de la obra.
"""
import hashlib
import shutil
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from sqlmodel import Session, select

from .database import engine
from .models import Chapter, ChapterPage, DigitalVolume, GlossaryTerm, MangalaProfile, User, Work

MEDIA_DIR = Path(__file__).resolve().parent.parent / "media"
EXAMPLES_SRC = Path(__file__).resolve().parent / "ejemplos_media"
EXAMPLES_URL = "/media/ejemplos/"
CREAM, CACAO, CACAO_SOFT = "#FBF4E8", "#2C1D16", "#735A48"

# Paleta Jade Ancestral + acentos (la imagen de cada elemento elige 2 colores de forma estable)
COLORS = ["#061816", "#133832", "#2E9E7B", "#5CC4A4", "#D99B26", "#F0B849", "#E8561E", "#2D1C15", "#6B4226", "#F6E2C9"]
PAPER = "#F6EBD3"
INK = "#142623"


def _font(size: int):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # Pillow < 10.1
        return ImageFont.load_default()


def _font_es(size: int):
    """Fuente con tildes y eñes (Zen Maru Gothic, OFL) para las páginas de las obras de ejemplo."""
    try:
        return ImageFont.truetype(str(EXAMPLES_SRC / "fuentes" / "ZenMaruGothic-Bold.ttf"), size)
    except OSError:
        return _font(size)


def _pick(seed: str, n: int = 2):
    h = int(hashlib.sha256(seed.encode()).hexdigest(), 16)
    first = COLORS[h % len(COLORS)]
    second = COLORS[(h // 7 + 3) % len(COLORS)]
    return (first, second if second != first else COLORS[(h + 5) % len(COLORS)])[:n]


def _hex(color: str):
    return tuple(int(color[i : i + 2], 16) for i in (1, 3, 5))


def _gradient(w: int, h: int, top: str, bottom: str) -> Image.Image:
    a, b = _hex(top), _hex(bottom)
    img = Image.new("RGB", (w, h))
    draw = ImageDraw.Draw(img)
    for y in range(h):
        t = y / max(1, h - 1)
        draw.line([(0, y), (w, y)], fill=tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)))
    return img


def _cover(path: Path, title: str, subtitle: str, w: int = 600, h: int = 900) -> None:
    top, bottom = _pick(title)
    img = _gradient(w, h, top, bottom)
    draw = ImageDraw.Draw(img)
    draw.ellipse([w * 0.45, h * 0.12, w * 0.95, h * 0.45], fill="#F0B849")
    draw.polygon([(0, h * 0.62), (w, h * 0.42), (w, h), (0, h)], fill="#0A1F1C")
    y = h * 0.66
    for line in textwrap.wrap(title, width=16)[:3]:
        draw.text((36, y), line, font=_font(52), fill="#F4FBF7")
        y += 62
    draw.text((36, y + 8), subtitle, font=_font(26), fill="#F0B849")
    draw.text((36, h - 52), "MangaLa · portada de ejemplo", font=_font(22), fill="#A7C4BC")
    img.save(path, "WEBP", quality=82)


def _page(path: Path, title: str, chapter: int, page: int, w: int, h: int) -> None:
    img = Image.new("RGB", (w, h), PAPER)
    draw = ImageDraw.Draw(img)
    margin, gutter = 36, 22
    tall = h > w * 1.7  # Webtoon vertical: viñetas apiladas
    rows = 4 if tall else (3 if page % 2 else 2)
    usable_h = h - margin * 2 - 70
    cell_h = (usable_h - gutter * (rows - 1)) / rows
    accent = _pick(f"{title}-{chapter}")[0]
    for r in range(rows):
        y0 = margin + r * (cell_h + gutter)
        cols = 1 if (tall or (r + page) % 3 == 0) else 2
        cell_w = (w - margin * 2 - gutter * (cols - 1)) / cols
        for c in range(cols):
            x0 = margin + c * (cell_w + gutter)
            box = [x0, y0, x0 + cell_w, y0 + cell_h]
            draw.rectangle(box, fill="#FFFDF7", outline=INK, width=4)
            cx, cy = x0 + cell_w / 2, y0 + cell_h / 2
            r_ = min(cell_w, cell_h) * 0.22
            draw.ellipse([cx - r_, cy - r_, cx + r_, cy + r_], outline=accent, width=6)
            draw.line([x0 + 14, y0 + cell_h - 18, x0 + cell_w - 14, y0 + cell_h * 0.62], fill="#A7C4BC", width=3)
    footer = f"{title} · Cap. {chapter} · Pág. {page:02d} — página de ejemplo"
    draw.text((margin, h - margin - 34), footer, font=_font(24), fill=INK)
    img.save(path, "WEBP", quality=80)


def _rng(seed: str) -> int:
    return int(hashlib.sha256(seed.encode()).hexdigest(), 16)


def _crop(art: Image.Image, box_w: float, box_h: float, seed: str) -> Image.Image:
    """Un recorte de la portada con la proporción de la viñeta (zoom y posición estables por semilla)."""
    h = _rng(seed)
    aspect = box_w / box_h
    zoom = 0.38 + (h % 1000) / 1000 * 0.5  # entre 38 % y 88 % del ancho de la portada
    cw = min(art.width, art.width * zoom)
    ch = cw / aspect
    if ch > art.height:
        ch = art.height
        cw = ch * aspect
    x = (h // 1000 % 1000) / 1000 * (art.width - cw)
    y = (h // 1000000 % 1000) / 1000 * (art.height - ch)
    return art.crop((int(x), int(y), int(x + cw), int(y + ch))).resize((max(1, int(box_w)), max(1, int(box_h))), Image.LANCZOS)


def _art_page(path: Path, art_path: Path, title: str, chapter: int, chapter_title: str, page: int, w: int, h: int) -> None:
    """Página de manga de ejemplo hecha con viñetas recortadas de la portada de la obra."""
    art = Image.open(art_path).convert("RGB")
    img = Image.new("RGB", (w, h), CREAM)
    draw = ImageDraw.Draw(img)
    margin, gutter, footer = 30, 16, 46
    if page == 1:  # portadilla del capítulo
        box = [margin, margin, w - margin, h - margin - footer - 120]
        img.paste(_crop(art, box[2] - box[0], box[3] - box[1], f"{title}-{chapter}-portadilla"), (box[0], box[1]))
        draw.rectangle(box, outline=CACAO, width=5)
        draw.text((margin, box[3] + 22), f"Capítulo {chapter}", font=_font_es(30), fill=CACAO_SOFT)
        draw.text((margin, box[3] + 60), textwrap.shorten(chapter_title, 34, placeholder="…"), font=_font_es(40), fill=CACAO)
    else:
        rows = 3 if page % 2 else 2
        usable_h = h - margin * 2 - footer
        cell_h = (usable_h - gutter * (rows - 1)) / rows
        for r in range(rows):
            y0 = margin + r * (cell_h + gutter)
            cols = 1 if (r + page) % 3 == 0 else 2
            cell_w = (w - margin * 2 - gutter * (cols - 1)) / cols
            for c in range(cols):
                x0 = margin + c * (cell_w + gutter)
                img.paste(_crop(art, cell_w, cell_h, f"{title}-{chapter}-{page}-{r}-{c}"), (int(x0), int(y0)))
                draw.rectangle([x0, y0, x0 + cell_w, y0 + cell_h], outline=CACAO, width=4)
    draw.text((margin, h - margin - 26), f"{title} · Cap. {chapter} · Pág. {page:02d} — página de ejemplo",
              font=_font_es(20), fill=CACAO_SOFT)
    img.save(path, "WEBP", quality=80)


def _copy_examples() -> int:
    """Copia (o pone al día) las portadas reales de las obras de ejemplo en /media/ejemplos/."""
    if not EXAMPLES_SRC.is_dir():
        return 0
    target = MEDIA_DIR / "ejemplos"
    target.mkdir(parents=True, exist_ok=True)
    copied = 0
    for src in sorted(EXAMPLES_SRC.glob("*.webp")):
        dst = target / src.name
        if not dst.exists() or dst.read_bytes() != src.read_bytes():
            shutil.copyfile(src, dst)
            copied += 1
    return copied


def _avatar(path: Path, label: str, size: int = 256) -> None:
    color, _ = _pick(label)
    img = Image.new("RGB", (size, size), "#0A1F1C")
    draw = ImageDraw.Draw(img)
    draw.ellipse([8, 8, size - 8, size - 8], fill=color)
    initials = "".join(part[0] for part in label.replace("_", " ").split()[:2]).upper() or "M"
    draw.text((size / 2, size / 2), initials, font=_font(96), fill="#F4FBF7", anchor="mm")
    img.save(path, "WEBP", quality=85)


def _banner(path: Path, label: str, w: int = 1200, h: int = 400) -> None:
    top, bottom = _pick(label)
    img = _gradient(w, h, top, bottom)
    ImageDraw.Draw(img).text((40, h - 70), f"MangaLa · {label}", font=_font(36), fill="#F4FBF7")
    img.save(path, "WEBP", quality=80)


def _target(url: str):
    """Ruta en disco para una URL /media/... (None si no es un archivo local de media)."""
    if not url or not url.startswith("/media/"):
        return None
    path = (MEDIA_DIR / url[len("/media/") :]).resolve()
    return path if MEDIA_DIR.resolve() in path.parents else None


def ensure_demo_media() -> int:
    """Genera las imágenes de ejemplo que falten. Devuelve cuántas creó."""
    MEDIA_DIR.mkdir(parents=True, exist_ok=True)
    created = _copy_examples()

    def make(url, builder, *args):
        nonlocal created
        path = _target(url)
        if path is None or path.exists():
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        builder(path, *args)
        created += 1

    with Session(engine) as session:
        works = {w.id: w for w in session.exec(select(Work)).all()}
        for work in works.values():
            make(work.cover_url, _cover, work.title, work.format.replace("_", " ").title())
        for volume in session.exec(select(DigitalVolume)).all():
            make(volume.cover_url, _cover, volume.title, f"Tomo {volume.volume_number}")
        for page, chapter in session.exec(
            select(ChapterPage, Chapter).where(ChapterPage.chapter_id == Chapter.id)
        ).all():
            work = works.get(chapter.work_id)
            title = work.title if work else "MangaLa"
            art = _target(work.cover_url) if work and (work.cover_url or "").startswith(EXAMPLES_URL) else None
            if art is not None and art.exists() and (page.image_webp_url or "").startswith(EXAMPLES_URL):
                make(page.image_webp_url, _art_page, art, title, chapter.chapter_number, chapter.title,
                     page.page_number, page.width_px, page.height_px)
            else:
                make(page.image_webp_url, _page, title, chapter.chapter_number, page.page_number, page.width_px, page.height_px)
        for user in session.exec(select(User)).all():
            make(user.avatar_url, _avatar, user.full_name or user.username)
            make(user.banner_url, _banner, user.username)
        for profile in session.exec(select(MangalaProfile)).all():
            make(profile.avatar_url, _avatar, profile.display_name)
            make(profile.banner_url, _banner, profile.pen_name)
        for term in session.exec(select(GlossaryTerm)).all():
            make(term.image_url, _avatar, term.term)
    return created
