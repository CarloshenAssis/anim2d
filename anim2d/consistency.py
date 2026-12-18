"""Métricas adjacentes e restrições geométricas em coordenadas da cena."""
import math
import numpy as np
from PIL import Image

from .layers import transform
from .xsheet import exposure

LIMITS = dict(area_pct=25., background_pct=2., displacement_px=32., palette_pct=10., silhouette_pct=15.)


def compare(previous, current, mask=None, limits=None, threshold=12):
    if previous.size != current.size:
        raise ValueError("Dimensões diferentes entre quadros")
    a, b = (np.asarray(im.convert("RGBA")) for im in (previous, current))
    delta = abs(a.astype("int16") - b).max(axis=2).astype("uint8")
    h, w = delta.shape
    changed = delta > threshold
    if mask is None:
        # Bordas laterais são uma amostra aproximada do ambiente em imagens achatadas.
        margin = max(1, w // 10)
        bg = np.concatenate((changed[:, :margin], changed[:, -margin:]), axis=1)
    else:
        region = np.asarray(mask.convert("L")) > 0
        if region.shape != delta.shape or not region.any():
            raise ValueError("Máscara de cenário vazia ou com tamanho incompatível")
        bg = delta[region] > 0
    silhouettes = [v[:, :, 3] >= 128 for v in (a, b)]
    centers = []
    for s in silhouettes:
        if s.any():
            centers.append((np.average(np.arange(w), weights=s.sum(axis=0)),
                            np.average(np.arange(h), weights=s.sum(axis=1))))
    # Distância de variação total dos histogramas RGB marginais (16 caixas/canal).
    def palette(v):
        samples = v[::4, ::4]
        rgb = samples[samples[:, :, 3] >= 128, :3]
        return np.array([np.bincount(ch//16, minlength=16) for ch in rgb.T]) / max(1, len(rgb))
    values = dict(area_pct=float(changed.mean()*100), background_pct=float(bg.mean()*100),
                  palette_pct=float(abs(palette(a)-palette(b)).sum()/6*100),
                  silhouette_pct=float((silhouettes[0] ^ silhouettes[1]).mean()*100),
                  displacement_px=math.dist(*centers) if len(centers) == 2 else None)
    budget = {**LIMITS, **({"background_pct": 0} if mask is not None else {}), **(limits or {})}
    if set(budget) != set(LIMITS) or not all(math.isfinite(v) and v >= 0 for v in budget.values()):
        raise ValueError("Limite desconhecido ou inválido")
    failures = [k for k, v in values.items() if v is not None and v > budget[k]]
    return dict(metrics=values, limits=budget, failures=failures), Image.fromarray(delta)


def contacts(sheet, frame):
    tracks = {tr["id"]: tr for tr in sheet["tracks"]}
    result = []
    for c in sheet.get("constraints", []):
        if not c["range"][0] <= frame <= c["range"][1]:
            continue
        points = []
        for name in c["pair"]:
            tid, anchor = name.rsplit(".", 1)
            track = tracks[tid]
            asset = sheet["assets"][exposure(track, frame)[2]]
            matrix, _ = transform(track, frame)
            points.append((matrix @ [*asset["anchors"][anchor], 1])[:2].tolist())
        distance = math.dist(*points) * 1080/sheet["size"][1]
        limit = c.get("tol1080", 3)
        result.append(dict(pair=c["pair"], points=points, distance1080=distance,
                           tol1080=limit, failed=distance > limit))
    return result


def track_displacements(sheet, frame):
    """Maior deslocamento de âncoras homólogas ou da origem local, antes da câmera."""
    result = {}
    for tr in sheet["tracks"]:
        samples = []
        for f in (frame-1, frame):
            asset = exposure(tr, f)[2]
            if asset is None:
                break
            matrix, _ = transform(tr, f)
            anchors = sheet["assets"][asset].get("anchors", {})
            samples.append({k: (matrix @ [*v, 1])[:2] for k, v in {"": (0, 0), **anchors}.items()})
        if len(samples) == 2:
            a, b = samples
            result[tr["id"]] = max(math.dist(a[k], b[k]) for k in a.keys() & b.keys())
    return result
