"""Fronteiras de entrada e arquivos derivados."""
import json
from pathlib import Path
from tempfile import mkdtemp

from PIL import Image

FORMATS = ("PNG", "WEBP", "JPEG")


def inside(root, path):
    root = Path(root).resolve()
    path = Path(path)
    result = (root / path).resolve()
    if ".." in path.parts or not result.is_relative_to(root):
        raise ValueError("Caminho fora da raiz autorizada")
    return result


def picture(path):
    with Image.open(path, formats=FORMATS) as image:
        return image.convert("RGBA")


def write_json(path, value):
    with Path(path).open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)


def new_run(parent, prefix):
    parent = Path(parent)
    parent.mkdir(parents=True, exist_ok=True)
    return Path(mkdtemp(prefix=prefix + "-", dir=parent)).resolve()


def save_png(image, path):
    path = Path(path)
    if path.suffix.lower() != ".png":
        raise ValueError("A saída deve ser PNG")
    with path.open("xb") as stream:
        image.save(stream, format="PNG")
    return {"output": str(path)}
