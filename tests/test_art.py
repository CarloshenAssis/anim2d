import io
import base64
import json
from pathlib import Path
import urllib.error

import numpy as np
from PIL import Image
import pytest

from anim2d import inbetween_ai as ai
from anim2d.consistency import compare
from anim2d.cutout import cutout_character
from anim2d.files import picture
from anim2d.mask_fix import apply_mask_fix


def test_mask(tmp_path):
    a, b, mask, out = [tmp_path/(s+".png") for s in ("base", "edit", "mask", "out")]
    original = np.random.default_rng(4).integers(0, 256, size=(8, 7, 4), dtype="uint8")
    Image.fromarray(original).save(a)
    Image.new("RGBA", (7, 8), "red").save(b)
    region = Image.new("L", (7, 8))
    region.putpixel((2, 2), 255)
    region.save(mask)
    apply_mask_fix(a, b, mask, out)
    delta = (original != np.asarray(picture(out))).any(axis=2)
    assert delta.sum() == 1 and delta[2, 2]
    with pytest.raises(ValueError, match="não alterou"):
        apply_mask_fix(a, a, mask, tmp_path/"noop.png")


def test_cutout_and_pixel_diff(tmp_path):
    img = Image.new("RGBA", (10, 10), "#00ff00")
    img.putpixel((4, 4), (4, 6, 9, 255))
    base, out = tmp_path/"src.png", tmp_path/"cut.png"
    img.save(base)
    cutout_character(base, out)
    assert picture(out).getchannel("A").getbbox() == (4, 4, 5, 5)
    edit = img.copy()
    edit.putpixel((0, 0), (1, 255, 0, 255))
    stats, diff = compare(img, edit, Image.new("L", img.size, 255))
    assert stats["failures"] == ["background_pct"] and diff.getpixel((0, 0)) == 1


def test_manual_and_mock(tmp_path):
    ref = tmp_path/"ref.png"
    Image.new("RGB", (32, 32), "plum").save(ref)
    result = ai.generate_inbetweens(["pose A", "pose B"], tmp_path, references=[ref], dry_run=False)
    bundle = Path(result["output"])
    manifest = json.loads((bundle/"manifest.json").read_text())
    assert (bundle/manifest["references"][0]).read_bytes() == ref.read_bytes()
    for entry in manifest["items"]:
        assert (bundle/(entry["id"]+".txt")).read_text().strip() == entry["prompt"]
        picture(ref).save(bundle/entry["file"])
    imported = Path(ai.import_manual(bundle, tmp_path)["output"])
    assert len(list(imported.glob("*.png"))) == 2
    assert np.array_equal(np.asarray(picture(imported/"drawing_0001.png")), np.asarray(picture(ref)))
    imgs = []
    for _ in range(2):
        run = ai.generate_inbetweens(["pose A"], tmp_path, "mock", [ref], dry_run=False)
        imgs.append((Path(run["output"])/"candidates/drawing_0001.png").read_bytes())
    assert imgs[0] == imgs[1]


def test_gemini(tmp_path, monkeypatch):
    ref = tmp_path/"ref.png"
    Image.new("RGB", (3, 4), "yellow").save(ref)
    calls = []
    monkeypatch.setenv("GEMINI_API_KEY", "dummy-test-value")
    def reply(request, timeout):
        calls.append(request)
        assert "dummy-test-value" not in request.full_url
        assert request.get_header("X-goog-api-key") == "dummy-test-value"
        parts = json.loads(request.data)["contents"][0]["parts"]
        assert len(parts) == 3 and parts[0]["text"] == "pose"
        data = {"inlineData": {"mimeType": "image/png", "data": base64.b64encode(ref.read_bytes()).decode()}}
        return io.BytesIO(json.dumps({"candidates": [{"content": {"parts": [data]}}]}).encode())
    monkeypatch.setattr(ai.urllib.request, "urlopen", reply)
    for maximum in (0, -1, None, True, 10):
        with pytest.raises(ValueError, match="max_images"):
            ai.generate_inbetweens(["x"]*11, tmp_path, "gemini", max_images=maximum, dry_run=False)
    assert ai.generate_inbetweens(["pose"], tmp_path, "gemini")["count"] == 1 and not calls
    result = ai.generate_inbetweens(["pose"], tmp_path, "gemini", [ref, ref], dry_run=False)
    assert picture(Path(result["output"])/"candidates/drawing_0001.png").size == (3, 4)
    assert len(calls) == 1
    def limited(*args, **kwargs):
        raise urllib.error.HTTPError("url", 429, "quota", {}, None)
    monkeypatch.setattr(ai.urllib.request, "urlopen", limited)
    with pytest.raises(ValueError, match="HTTP 429"):
        ai.generate_inbetweens(["pose"], tmp_path, "gemini", dry_run=False)


def test_cutout_auto_without_rembg(tmp_path, monkeypatch):
    from anim2d import cutout
    monkeypatch.setattr(cutout, "find_spec", lambda name: None)
    src, out, local = (tmp_path/name for name in ("src.png", "out.png", "local.onnx"))
    local.touch()
    Image.new("RGB", (3, 3), (0, 255, 0)).save(src)
    cutout_character(src, out, model=local)
    assert picture(out).getchannel("A").getextrema() == (0, 0)
