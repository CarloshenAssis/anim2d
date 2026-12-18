import json
from fractions import Fraction
from pathlib import Path
import shutil
import subprocess

from PIL import Image
import pytest
import yaml

from anim2d.consistency import contacts
from anim2d.files import picture
from anim2d.layers import transform
from anim2d.motion import easing, sample, shake
from anim2d.qc import run_qc
from anim2d.renderer import render_preview
from anim2d.xsheet import load, validate
from anim2d.services import validate_project

FIX = Path(__file__).parent/"fixtures"


def test_storyboard():
    result = validate_project(FIX/"storyboard.json")
    assert result["frames"] == 96 and result["fps"] == [24, 1] and result["size"] == [1920, 1080]
    assert result["pending_art"] == [f"P{i:02}" for i in range(1, 10)]
    central = [p for p in result["timeline"] if p["shot"] == "S02"]
    assert central[0]["global_range"][0] == 25 and central[-1]["local"][1] == 48
    with pytest.raises(ValueError, match="pendente"):
        render_preview(FIX/"storyboard.json", ".")


@pytest.fixture
def mini(tmp_path):
    data = json.loads((FIX/"contact-mini.json").read_text())
    (tmp_path/"art").mkdir()
    for a in data["assets"].values():
        Image.new("RGBA", (20, 20), "white").save(tmp_path/a["path"])
    (tmp_path/"xsheet.yaml").write_text(yaml.safe_dump(data))
    return load(tmp_path)


def test_mini_and_injected_gap(mini):
    sheet, base = mini
    for f in range(1, 5):
        c, = contacts(sheet, f)
        assert c["distance1080"] == 0 and c["points"][0] == [960 if f < 3 else 970, 540]
    sheet["tracks"][1]["cells"][1][3] += 8
    assert [contacts(sheet, f)[0]["failed"] for f in range(1, 5)] == [False, False, True, True]


@pytest.mark.parametrize("field,value", [(0, 2), (1, 0), (1, 3), (2, "missing"), (4, float("nan"))])
def test_invalid_cell(mini, field, value):
    sheet, base = mini
    sheet["tracks"][1]["cells"][0][field] = value
    with pytest.raises(ValueError):
        validate(sheet, base)


@pytest.mark.parametrize("extension,content", [("json", '{"version":1,"version":2}'), ("yaml", "a: 1\na: 2\n")])
def test_duplicate(tmp_path, extension, content):
    path = tmp_path/f"xsheet.{extension}"
    path.write_text(content)
    with pytest.raises(ValueError, match="duplicada"):
        load(path)


@pytest.fixture
def project(tmp_path):
    Image.new("RGBA", (33, 25), "black").save(tmp_path/"bg.png")
    Image.new("RGBA", (4, 4), (255, 255, 255, 128)).save(tmp_path/"actor.png")
    sheet = dict(version=1, frames=3, fps=[24, 1], size=[33, 25],
                 assets=dict(bg=dict(path="bg.png"), actor=dict(path="actor.png")),
                 tracks=[dict(id="actor", z=1, cells=[[1, 3, "actor", 2, 2]],
                              keys=[dict(frame=3, x=8)]),
                         dict(id="bg", locked=True, parallax=.3, z=0, cells=[[1, 3, "bg", 0, 0]])])
    (tmp_path/"xsheet.json").write_text(json.dumps(sheet))
    return tmp_path


def test_render_and_qc(project):
    out = project/"renders"
    directory = Path(render_preview(project, out, ["gif", "spritesheet"])["output"])
    assert Path(render_preview(project, out)["output"]) != directory
    frames = [picture(p) for p in sorted(directory.glob("frame_*.png"))]
    assert [f.getpixel((0, 0)) for f in frames] == [(0, 0, 0, 255)]*3
    assert frames[0].getpixel((2, 2)) == (188, 188, 188, 255)
    assert frames[-1].getpixel((2, 2)) == (0, 0, 0, 255)
    assert len(json.loads((directory/"atlas.json").read_text())["rects"]) == 3
    result = run_qc(project/"qc", project=project, limits={"displacement_px": 3})
    assert result["boiling_frames"] == [] and result["flagged_frames"] == [2, 3]


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="FFmpeg ausente")
def test_mp4(project):
    result = render_preview(project, project/"renders", ["mp4"])
    path = Path(result["output"])/"preview.mp4"
    assert path.stat().st_size > 0
    if shutil.which("ffprobe"):
        data = subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json", path])
        stream = json.loads(data)["streams"][0]
        assert (stream["pix_fmt"], stream["width"], stream["height"]) == ("yuv420p", 34, 26)
        assert Fraction(stream["avg_frame_rate"]) == 24 and int(stream["nb_frames"]) == 3


@pytest.mark.parametrize("curve,mid", [("linear", .5), ("ease_in", .25), ("ease_out", .75),
                                      ("ease_in_out", .5), ("overshoot", 1.0876975)])
def test_curves(curve, mid):
    assert [easing(t, curve) for t in (0, 1)] == [0, 1]
    assert easing(.5, curve) == pytest.approx(mid)


def test_arc_breakdown_and_camera():
    keys = [dict(frame=3, x=8, arc=10), dict(frame=5, x=12)]
    assert sample(keys, 2, dict(x=0, y=0)) == dict(x=4, y=-10)
    assert sample(keys, 3, dict(x=0, y=0)) == dict(x=8, y=0)
    s = dict(start=2, end=3, amplitude=3, seed=9)
    assert shake(2, s) == shake(2, s) != shake(3, s)
    assert shake(4, s) == (0, 0)
    track = dict(cells=[[1, 3, None, 20, 10]], pivot=[1, 1], parallax=.5,
                 keys=[dict(frame=1, rotation=90, scale=2)])
    matrix, _ = transform(track, 2, dict(keys=[dict(frame=1, x=4, zoom=2)]))
    assert matrix @ [2, 1, 1] == pytest.approx([38, 26, 1])


def test_board_events_retimed():
    from anim2d.xsheet import compile_board
    board = json.loads((FIX/"storyboard.json").read_text())
    assert compile_board(board)["events"]["contact"] == 40
    board["shots"][0]["panels"][1]["duration"] += 6
    result = compile_board(board)
    assert result["frames"] == 102
    assert result["events"] == dict(contact=46, contact_end=58, touch_sfx=46, music_test=40)


def test_bezier():
    keys = [dict(frame=3, x=8, controls=[[0, 8], [8, 8]])]
    assert sample(keys, 2, dict(x=0, y=0)) == dict(x=4, y=6)
    assert sample(keys, 3, dict(x=0, y=0)) == dict(x=8, y=0)


def test_plate_pin_detects_one_pixel(project):
    import hashlib
    path = project/"xsheet.json"
    sheet = json.loads(path.read_text())
    image = picture(project/"bg.png")
    sheet["assets"]["bg"]["rgba_sha256"] = hashlib.sha256(image.tobytes()).hexdigest()
    path.write_text(json.dumps(sheet))
    validate_project(project)
    image.putpixel((18, 12), (1, 0, 0, 255))
    image.save(project/"bg.png")
    with pytest.raises(ValueError, match="Pixels alterados"):
        validate_project(project)


def test_frames_order_and_boiling(tmp_path):
    frames = tmp_path/"frames"
    frames.mkdir()
    for i, color in [(1, "black"), (2, "black"), (10, "white")]:
        Image.new("RGB", (10, 10), color).save(frames/f"{i}.png")
    result = run_qc(tmp_path/"qc", frames=frames)
    assert result["boiling_frames"] == [3]
    report = json.loads((Path(result["output"])/"qc.json").read_text())
    assert [row["file"] for row in report["frames"]] == ["1.png", "2.png", "10.png"]
