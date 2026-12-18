import numpy as np
from PIL import Image
from .files import picture, save_png


def apply_mask_fix(base, candidate, mask, out):
    original, edited = picture(base), picture(candidate)
    region = picture(mask).convert("L")
    if not original.size == edited.size == region.size:
        raise ValueError("Base, candidato e máscara devem ter as mesmas dimensões")
    result = Image.composite(edited, original, region)
    before, after = np.asarray(original), np.asarray(result)
    visible = (before[:, :, 3] > 0) | (after[:, :, 3] > 0)
    if not ((before != after).any(axis=2) & visible).any():
        raise ValueError("A correção não alterou pixels dentro da máscara")
    return save_png(result, out)
