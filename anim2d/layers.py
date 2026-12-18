"""Composição em luz linear premultiplicada e transformação de âncoras."""
import numpy as np
from PIL import Image

from .files import inside, picture
from .motion import rotate_scale, sample, shake
from .xsheet import exposure

TRACK = dict(x=0, y=0, rotation=0, scale=1, opacity=1)
CAMERA = dict(x=0, y=0, zoom=1)
SRGB = np.arange(256, dtype=np.float32) / 255
LINEAR = np.where(SRGB <= .04045, SRGB / 12.92, ((SRGB + .055) / 1.055) ** 2.4)


def transform(track, frame, camera=None):
    _, _, _, x, y = exposure(track, frame)
    pose = sample(track.get("keys", []), frame, TRACK)
    cam = sample((camera or {}).get("keys", []), frame, CAMERA)
    zoom = cam["zoom"]
    if zoom <= 0 or pose["scale"] <= 0:
        raise ValueError("Interpolação produziu escala inválida")
    cos, sin = rotate_scale(pose["rotation"], pose["scale"])
    px, py = track.get("pivot", [0, 0])
    p = track.get("parallax", 1)
    sx, sy = shake(frame, (camera or {}).get("shake"))
    tx = zoom * (px - cos*px + sin*py + x + pose["x"] - cam["x"]*p) + sx
    ty = zoom * (py - sin*px - cos*py + y + pose["y"] - cam["y"]*p) + sy
    return np.array([[zoom*cos, -zoom*sin, tx], [zoom*sin, zoom*cos, ty], [0, 0, 1]]), pose["opacity"]


def compose(sheet, base, frame, cache=None):
    if cache is None:
        cache = {}
    active = {exposure(track, frame)[2] for track in sheet["tracks"]}
    for expired in cache.keys() - active:
        del cache[expired]
    w, h = sheet["size"]
    canvas = np.zeros((h, w, 4), np.float32)
    def order(track):
        return next((k["z"] for k in reversed(track.get("z_keys", [])) if k["frame"] <= frame),
                    track["z"])

    for track in sorted(sheet["tracks"], key=order):
        ref = exposure(track, frame)[2]
        if ref is None:
            continue
        if ref not in cache:
            rgba = np.asarray(picture(inside(base, sheet["assets"][ref]["path"])))
            alpha = rgba[:, :, 3:] / np.float32(255)
            cache[ref] = np.concatenate((LINEAR[rgba[:, :, :3]] * alpha, alpha), axis=2)
        src = cache[ref]
        matrix, opacity = transform(track, frame, sheet.get("camera"))
        inverse = np.linalg.inv(matrix)[:2].flatten()
        if src.shape[:2] != (h, w) or not np.array_equal(matrix, np.eye(3)):
            src = np.stack([np.asarray(Image.fromarray(src[:, :, i]).transform(
                (w, h), Image.Transform.AFFINE, inverse, Image.Resampling.BILINEAR))
                for i in range(4)], axis=2)
        src = src * np.clip(opacity, 0, 1)
        canvas *= 1 - src[:, :, 3:]
        canvas += src
    alpha = canvas[:, :, 3:]
    rgb = canvas[:, :, :3] / np.where(alpha > 0, alpha, 1)
    rgb = np.where(rgb <= .0031308, 12.92 * rgb, 1.055 * rgb ** (1/2.4) - .055)
    rgba = np.concatenate((rgb, alpha), axis=2)
    return Image.fromarray(np.rint(np.clip(rgba, 0, 1) * 255).astype("uint8"))
