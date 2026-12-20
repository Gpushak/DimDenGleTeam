"""Печатная этикетка 60 × 80 мм при 254 dpi."""
from pathlib import Path
import io
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont

from qrutil import qr_payload, qr_png_bytes


def _font(size):
    for name in ("DejaVuSans.ttf", "arial.ttf", "Arial.ttf", "LiberationSans-Regular.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    raise RuntimeError("Установите шрифт DejaVu Sans для печати")


def render_label(item_id: int, title: str, kind: str = "item") -> Image.Image:
    payload = qr_payload(kind, item_id)
    prefix = {"item": "Позиция", "type": "Тип", "box": "Контейнер"}[kind]
    image = Image.new("RGB", (600, 800), "white")
    draw = ImageDraw.Draw(image)
    font = _font(32)
    title = " ".join(title.split())[:128]
    lines = [""]
    for char in title:
        if font.getlength(lines[-1] + char) > 550:
            if len(lines) == 2:
                lines[-1] = lines[-1][:-2] + "…"
                break
            lines.append("")
        lines[-1] += char
    for index, line in enumerate(lines):
        draw.text((300, 50 + index * 40), line, font=font, fill="black", anchor="mm")
    code = Image.open(io.BytesIO(qr_png_bytes(payload)))
    code = code.resize((540, 540), Image.Resampling.NEAREST)
    image.paste(code, (30, 130))
    draw.text((300, 700), f"{prefix}  /  № {item_id}", font=font, fill="black", anchor="mm")
    draw.text((300, 752), payload, font=_font(24), fill="black", anchor="mm")
    return image


def save_label(image, path):
    if Path(path).suffix.lower() == ".pdf":
        image.save(path, "PDF", resolution=254)
    else:
        image.save(path, "PNG", dpi=(254, 254))


def print_label(image):
    """Отправляем один PDF в очередь принтера по умолчанию через CUPS."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "label.pdf"
        save_label(image, path)
        result = subprocess.run(["lp", str(path)], capture_output=True, text=True, timeout=15)
        if result.returncode:
            raise RuntimeError(result.stderr.strip() or "Ошибка печати CUPS")
        return result.stdout.strip()
