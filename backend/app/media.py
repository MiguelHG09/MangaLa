"""
Subida segura de imágenes (avatar, banner, portada, Panel Clip, páginas de capítulo).

Todo archivo que suba un usuario pasa por aquí antes de guardarse en el volumen /app/media:
- Lee por partes y corta en cuanto pasa del límite (413), sin cargar archivos enormes en memoria.
- Rechaza PDF y cualquier formato que no sea JPG, PNG o WebP (lo decide el contenido, no la extensión).
- Protege contra "bombas de descompresión" (imágenes pequeñas que se expanden a gigas en memoria).
- Respeta la orientación de la cámara, reescala y vuelve a codificar en WebP: así se descartan los
  metadatos EXIF (GPS, modelo del teléfono) y cualquier contenido extra escondido en el archivo.
- Guarda con un nombre aleatorio en /media/<tipo>/ y devuelve la URL pública (/media/...).

Uso en un router:

    from ..media import read_upload, save_image

    raw = await read_upload(file, "panel_clip")
    saved = save_image(raw, "panel_clip")          # saved.url → "/media/panel_clip/5f2c….webp"
    clip.image_url = saved.url
"""
import hashlib
import uuid
import warnings
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import Dict, Optional

from fastapi import UploadFile, status
from PIL import Image, ImageOps, UnidentifiedImageError

from .validation import bad

MEDIA_DIR = Path(__file__).resolve().parent.parent / "media"
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
MAX_PIXELS = 40_000_000  # ~40 megapíxeles: más que cualquier página real de manga
CHUNK = 256 * 1024
MB = 1024 * 1024


@dataclass(frozen=True)
class Preset:
    max_bytes: int
    max_side: int  # lado más largo después de reescalar
    square: bool = False  # recorta al centro en cuadrado (avatares)
    quality: int = 82
    fit_width: bool = False  # tiras verticales (webtoon): max_side limita solo el ancho, el alto queda libre


PRESETS: Dict[str, Preset] = {
    "avatar": Preset(max_bytes=5 * MB, max_side=512, square=True),
    "banner": Preset(max_bytes=8 * MB, max_side=1600, quality=80),
    "cover": Preset(max_bytes=8 * MB, max_side=1200),
    "panel_clip": Preset(max_bytes=8 * MB, max_side=1920),
    "page": Preset(max_bytes=15 * MB, max_side=2400, quality=85),
    "strip": Preset(max_bytes=15 * MB, max_side=1600, quality=85, fit_width=True),  # páginas de webtoon
}
WEBP_MAX_SIDE = 16383  # límite del formato WebP


@dataclass(frozen=True)
class SavedImage:
    url: str
    width: int
    height: int
    size_bytes: int
    sha256: str  # huella del archivo ORIGINAL (sirve como sello de autoría)


def _preset(kind: str) -> Preset:
    if kind not in PRESETS:
        raise ValueError(f"Tipo de imagen desconocido: {kind}")
    return PRESETS[kind]


async def read_upload(upload: UploadFile, kind: str) -> bytes:
    """Lee el archivo subido por partes; 413 si pasa del límite del tipo de imagen."""
    limit = _preset(kind).max_bytes
    data = bytearray()
    while True:
        chunk = await upload.read(CHUNK)
        if not chunk:
            break
        data.extend(chunk)
        if len(data) > limit:
            bad(f"La imagen pesa más de {limit // MB} MB.", status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)
    if not data:
        bad("El archivo está vacío.")
    return bytes(data)


def save_image(raw: bytes, kind: str) -> SavedImage:
    """Valida, limpia y guarda la imagen como WebP. Responde 400/413 con un mensaje claro si no sirve."""
    preset = _preset(kind)
    if len(raw) > preset.max_bytes:
        bad(f"La imagen pesa más de {preset.max_bytes // MB} MB.", status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)
    if raw[:5] == b"%PDF-":
        bad("No se aceptan PDF: sube imágenes JPG, PNG o WebP.")

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            probe = Image.open(BytesIO(raw))  # solo lee el encabezado: todavía no descomprime
            if probe.format not in ALLOWED_FORMATS:
                bad("Formato no permitido: sube imágenes JPG, PNG o WebP.")
            width, height = probe.size
            if width * height > MAX_PIXELS:
                bad("La imagen tiene demasiados píxeles: redúcela a menos de 40 megapíxeles.")
            probe.verify()  # detecta archivos truncados o manipulados
            img = Image.open(BytesIO(raw))
            img.load()
    except (UnidentifiedImageError, Image.DecompressionBombError, Image.DecompressionBombWarning, OSError, SyntaxError):
        bad("El archivo no es una imagen válida.")

    img = ImageOps.exif_transpose(img)
    has_alpha = img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info)
    img = img.convert("RGBA" if has_alpha else "RGB")
    if preset.square:
        img = ImageOps.fit(img, (preset.max_side, preset.max_side), method=Image.LANCZOS)
    elif preset.fit_width:
        if img.width > preset.max_side:
            img = img.resize((preset.max_side, max(1, round(img.height * preset.max_side / img.width))), Image.LANCZOS)
        if img.height > WEBP_MAX_SIDE:
            bad(f"La tira mide más de {WEBP_MAX_SIDE} px de alto: córtala en varias páginas.")
    else:
        img.thumbnail((preset.max_side, preset.max_side), Image.LANCZOS)

    folder = MEDIA_DIR / kind
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}.webp"
    out = BytesIO()
    img.save(out, "WEBP", quality=preset.quality, method=4)  # sin exif=: no se copian metadatos
    data = out.getvalue()
    (folder / name).write_bytes(data)
    return SavedImage(
        url=f"/media/{kind}/{name}",
        width=img.width,
        height=img.height,
        size_bytes=len(data),
        sha256=hashlib.sha256(raw).hexdigest(),
    )


def delete_uploaded(url: Optional[str]) -> None:
    """Borra una imagen subida antes (al reemplazar un avatar, por ejemplo). Ignora rutas ajenas."""
    if not url or not url.startswith("/media/"):
        return
    parts = url[len("/media/"):].split("/")
    if len(parts) != 2 or parts[0] not in PRESETS:
        return  # solo borra lo que subió este módulo (no las imágenes de la semilla)
    path = (MEDIA_DIR / parts[0] / parts[1]).resolve()
    if MEDIA_DIR.resolve() in path.parents and path.suffix == ".webp":
        path.unlink(missing_ok=True)
