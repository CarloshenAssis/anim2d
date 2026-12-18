from importlib.util import find_spec
from pathlib import Path
import numpy as np
from PIL import Image, ImageColor

from .files import picture, save_png


def cutout_character(source, out, method="auto", color="#00ff00", tolerance=30, model=None):
    image = picture(source)
    if not 0 <= tolerance <= 255:
        raise ValueError("tolerance deve estar entre 0 e 255")
    if method == "auto":
        method = "chroma"
        if image.getchannel("A").getextrema()[0] < 255:
            method = "alpha"
        elif model and Path(model).is_file() and find_spec("rembg") is not None:
            method = "rembg"
    if method == "rembg":
        if not model or not Path(model).is_file():
            raise ValueError("Informe um modelo U2Net ONNX local")
        try:
            from rembg import new_session, remove
        except ImportError as exc:
            raise ValueError("Instale rembg[cpu] ou escolha chroma/threshold") from exc
        session = new_session("u2net_custom", providers=["CPUExecutionProvider"], model_path=str(model))
        image = remove(image, session=session)
    elif method in ("chroma", "threshold"):
        if method == "chroma":
            rgb = np.asarray(image.convert("RGB"), dtype="int16")
            keep = abs(rgb - np.array(ImageColor.getrgb(color))).max(axis=2) > tolerance
        else:
            keep = np.asarray(image.convert("L")) > tolerance
        image.putalpha(Image.fromarray(np.asarray(image.getchannel("A")) * keep))
    elif method != "alpha":
        raise ValueError("Método de recorte desconhecido")
    return save_png(image, out)
