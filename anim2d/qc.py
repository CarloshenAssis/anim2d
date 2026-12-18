"""Revisão de sequência, com métricas na resolução original."""
import math
import re
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageDraw

from .consistency import compare, contacts, track_displacements
from .files import inside, new_run, picture, write_json
from .layers import compose
from .renderer import gif, mp4, render_preview
from .xsheet import load


def run_qc(out, frames=None, project=None, mask=None, limits=None, video=False):
    if bool(project) == bool(frames):
        raise ValueError("Informe um projeto ou uma pasta de quadros")
    sheet = None
    fps = Fraction(24)
    dest = Path(out)
    dest.mkdir(parents=True, exist_ok=True)
    if any(dest.iterdir()):
        dest = new_run(dest, "qc")
    if project:
        sheet, base = load(project)
        fps = Fraction(*sheet["fps"])
        frames = render_preview(project, dest/"renders")["output"]
    def natural(path):
        return [int(s) if i % 2 else s.lower() for i, s in enumerate(re.split(r"(\d+)", path.name))]
    paths = sorted((inside(frames, p.name) for p in Path(frames).iterdir()
                    if p.suffix.lower() in (".png", ".webp", ".jpg", ".jpeg") and p.is_file()), key=natural)
    if not paths:
        raise ValueError("Pasta sem quadros")
    diffs, onions = dest/"diff", dest/"onion"
    diffs.mkdir()
    onions.mkdir()
    thumbs, rows = [], []
    region = picture(mask) if mask else None
    locked = [tr for tr in sheet["tracks"] if tr.get("locked")] if sheet else []
    moving = [tr for tr in sheet["tracks"] if not tr.get("locked")] if sheet else []
    plate_cache, overlay_cache = {}, {}
    previous = None
    for i, path in enumerate(paths, 1):
        im = picture(path)
        row = dict(frame=i, file=path.name, failures=[])
        if previous is not None:
            stats, diff = compare(previous, im, region, limits)
            row.update(stats)
            if sheet:
                shifts = track_displacements(sheet, i)
                row["track_displacements_px"] = shifts
                value = max(shifts.values(), default=None)
                row["metrics"]["displacement_px"] = value
                if "displacement_px" in row["failures"]:
                    row["failures"].remove("displacement_px")
                if value is not None and value > row["limits"]["displacement_px"]:
                    row["failures"].append("displacement_px")
            diff.save(diffs/f"{i:06}.png")
            onion = Image.blend(previous, im, .5)
            onion.thumbnail((640, 480))
            onion.save(onions/f"{i:06}.png")
        if locked and region is None:
            expected = np.asarray(compose({**sheet, "tracks": locked}, base, i, plate_cache))
            overlay = np.asarray(compose({**sheet, "tracks": moving}, base, i, overlay_cache))
            visible = (expected[:, :, 3] > 0) & (overlay[:, :, 3] == 0)
            if "background_pct" in row["failures"]:
                row["failures"].remove("background_pct")
            row["visible_plate_pixels"] = int(visible.sum())
            if "metrics" in row:
                value = None
                if visible.any():
                    value = float((np.asarray(im)[visible] != expected[visible]).any(axis=1).mean()*100)
                row["metrics"]["background_pct"] = value
                limit = (limits or {}).get("background_pct", 0)
                row["limits"]["background_pct"] = limit
                if value is not None and value > limit:
                    row["failures"].append("background_pct")
        if sheet:
            row["contacts"] = contacts(sheet, i)
            if any(c["failed"] for c in row["contacts"]):
                row["failures"].append("contact")
        row["boiling"] = "background_pct" in row["failures"]
        rows.append(row)
        previous = im
        thumb = im.convert("RGB")
        thumb.thumbnail((320, 180))
        thumbs.append(thumb)
    cols = min(4, len(thumbs))
    w, h = thumbs[0].size
    contact = Image.new("RGB", (cols*w, math.ceil(len(thumbs)/cols)*(h+20)), "#222222")
    draw = ImageDraw.Draw(contact)
    for i, thumb in enumerate(thumbs):
        x, y = i%cols*w, i//cols*(h+20)
        contact.paste(thumb, (x, y))
        draw.text((x+2, y+h+2), str(i+1), fill="white")
    contact.save(dest/"contact.png")
    gif(thumbs, fps, dest/"preview.gif")
    if video:
        with TemporaryDirectory(dir=dest) as temporary:
            video_dir = Path(temporary)
            for i, im in enumerate(thumbs, 1):
                im.save(video_dir/f"frame_{i:06}.png")
            mp4(video_dir, fps)
            (video_dir/"preview.mp4").rename(dest/"preview.mp4")
    boiling = [r["frame"] for r in rows if r["boiling"]]
    mode = "máscara explícita" if mask else "estimativa pelas bordas laterais (10% de cada lado)"
    if locked and region is None:
        mode = "placas travadas visíveis, recompostas na câmera do quadro"
    report = dict(background_region=mode, boiling_frames=boiling, frames=rows)
    write_json(dest/"qc.json", report)
    lines = ["# Revisão quadro a quadro", "", "Cenário — " + mode,
             "", "Suspeita de fervura nos quadros " + (", ".join(map(str, boiling)) or "nenhum"),
             "", "| Quadro | Área alterada % | Cenário alterado % | Alertas |", "|---|---:|---:|---|"]
    for r in rows:
        m = r.get("metrics")
        bg = f"{m['background_pct']:.3f}" if m and m['background_pct'] is not None else "—"
        values = f"{m['area_pct']:.3f} | {bg}" if m else "— | —"
        lines.append(f"| {r['frame']} | {values} | {', '.join(r['failures']) or '—'} |")
    (dest/"qc.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
    return dict(output=str(dest.resolve()), frames=len(paths), boiling_frames=boiling,
                flagged_frames=[r["frame"] for r in rows if r["failures"]])
