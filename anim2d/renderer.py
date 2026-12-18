import math
import shutil
import subprocess
from fractions import Fraction

from PIL import Image

from .files import new_run, picture, write_json
from .layers import compose
from .xsheet import load


def mp4(directory, fps):
    if not shutil.which("ffmpeg"):
        raise ValueError("Instale o executável FFmpeg para exportar MP4")
    # Usar uma base preta explícita ao remover transparência.
    cmd = ["ffmpeg", "-v", "error", "-nostdin", "-n", "-framerate", str(fps),
           "-start_number", "1", "-i", str(directory / "frame_%06d.png"),
           "-vf", "format=rgba,premultiply=inplace=1,pad=ceil(iw/2)*2:ceil(ih/2)*2",
           "-filter_threads", "1", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(directory/"preview.mp4")]
    subprocess.run(cmd, check=True)


def gif(images, fps, path):
    delay = [10*(round((i+1)*100/fps)-round(i*100/fps)) for i in range(len(images))]
    images[0].save(path, save_all=True, append_images=images[1:], duration=delay, loop=0, disposal=2)


def render_preview(project, out, formats=("png",)):
    sheet, base = load(project)
    if sheet.get("pending_art"):
        raise ValueError("Arte pendente: " + ", ".join(sheet["pending_art"]))
    if not set(formats) <= {"png", "mp4", "gif", "spritesheet"}:
        raise ValueError("Formato de saída desconhecido")
    directory = new_run(out, "render")
    fps = Fraction(*sheet["fps"])
    paths, cache = [], {}
    for frame in range(1, sheet["frames"] + 1):
        path = directory / f"frame_{frame:06}.png"
        compose(sheet, base, frame, cache).save(path)
        paths.append(path)
    if "mp4" in formats:
        mp4(directory, fps)
    if "gif" in formats:
        gif([picture(p) for p in paths], fps, directory/"preview.gif")
    if "spritesheet" in formats:
        w, h = sheet["size"]
        cols = math.ceil(math.sqrt(len(paths)))
        atlas = Image.new("RGBA", (cols*w, math.ceil(len(paths)/cols)*h))
        rects = []
        for i, path in enumerate(paths):
            x, y = i % cols * w, i // cols * h
            atlas.paste(picture(path), (x, y))
            rects.append([x, y, w, h])
        atlas.save(directory/"spritesheet.png")
        write_json(directory/"atlas.json", dict(fps=sheet["fps"], rects=rects))
    return dict(output=str(directory), frames=len(paths), fps=sheet["fps"])
