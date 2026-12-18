"""Uso: python examples/placas.py DIRETORIO_NOVO"""
import argparse
from pathlib import Path
from PIL import Image, ImageDraw
from anim2d.files import write_json


def create(root):
    root.mkdir(parents=True)
    size = (160, 90)
    sky = Image.new("RGB", size, "#ffc68c")
    sky.save(root/"ceu.png")
    hill = Image.new("RGBA", size)
    ImageDraw.Draw(hill).polygon([(0, 60), (66, 18), (130, 58), (160, 32), (160, 90), (0, 90)], fill="#606880")
    hill.save(root/"serra.png")
    ground = Image.new("RGBA", size)
    ImageDraw.Draw(ground).rectangle((0, 67, 160, 89), fill="#533f4c")
    ground.save(root/"chao.png")
    stone = Image.new("RGBA", (20, 16))
    ImageDraw.Draw(stone).polygon([(1, 10), (8, 1), (17, 4), (19, 13), (4, 15)], fill="#824b49")
    stone.save(root/"pedra.png")
    tracks = [dict(id=name, z=i, locked=True, parallax=factor, cells=[[1, 12, name, 0, 0]])
              for i, (name, factor) in enumerate([("ceu", .1), ("serra", .4), ("chao", 1)])]
    tracks.append(dict(id="pedra", z=3, cells=[[1, 12, "pedra", 22, 50]], pivot=[10, 8],
                       keys=[dict(frame=1), dict(frame=9, x=65, y=2, rotation=35, arc=28),
                             dict(frame=12, x=76, y=2, rotation=45, curve="ease_out")]))
    write_json(root/"xsheet.json", dict(version=1, fps=[24, 1], size=size, frames=12, tracks=tracks,
                                       assets={t["id"]: dict(path=t["id"]+".png") for t in tracks}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    create(parser.parse_args().directory)
