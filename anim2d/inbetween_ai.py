"""Uma rodada por chamada. Um desenho por prompt, sem retentativas implícitas."""
import base64
import hashlib
import io
import json
import os
import re
import shutil
import urllib.error
import urllib.request
from pathlib import Path

from PIL import Image

from .files import inside, new_run, picture, write_json

DEFAULT_MODEL = "gemini-2.5-flash-image"


def mock(prompt, refs, model):
    digest = hashlib.sha256(prompt.encode())
    for ref in refs:
        digest.update(ref.read_bytes())
    return Image.new("RGBA", (64, 64), tuple(digest.digest()[:3]) + (255,))


def gemini(prompt, refs, model):
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise ValueError("Defina GEMINI_API_KEY no ambiente do processo")
    if not re.fullmatch(r"[a-zA-Z0-9._-]+", model):
        raise ValueError("Nome de modelo inválido")
    parts = [{"text": prompt}]
    for ref in refs:
        data = io.BytesIO()
        picture(ref).save(data, format="PNG")
        parts.append({"inlineData": {"mimeType": "image/png", "data": base64.b64encode(data.getvalue()).decode()}})
    payload = {"contents": [{"parts": parts}], "generationConfig": {"candidateCount": 1, "responseModalities": ["TEXT", "IMAGE"]}}
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    request = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                     headers={"Content-Type": "application/json"})
    request.add_unredirected_header("X-goog-api-key", key)
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            body = json.load(response)
    except urllib.error.HTTPError as exc:
        raise ValueError(f"Gemini HTTP {exc.code} para {model}. Confira acesso, quota e modelo.") from None
    except (urllib.error.URLError, TimeoutError):
        raise ValueError("Falha de conexão com Gemini. Verifique a rodada antes de reenviar.") from None
    for candidate in body.get("candidates", []):
        for part in candidate.get("content", {}).get("parts", []):
            inline = part.get("inlineData", {})
            if inline.get("mimeType", "").startswith("image/"):
                return picture(io.BytesIO(base64.b64decode(inline["data"], validate=True)))
    raise ValueError("Gemini respondeu sem imagem")


PROVIDERS = {"mock": mock, "gemini": gemini}


def generate_inbetweens(prompts, out, provider="manual", references=(), max_images=10,
                        dry_run=True, model=DEFAULT_MODEL):
    if type(max_images) is not int or max_images < 1 or not 1 <= len(prompts) <= max_images:
        raise ValueError("Número de desenhos fora do limite max_images")
    if not all(isinstance(p, str) and p.strip() for p in prompts):
        raise ValueError("Prompt de pose vazio")
    if provider not in PROVIDERS and provider != "manual":
        raise ValueError("Provedor desconhecido")
    refs = list(map(Path, references))
    for ref in refs:
        picture(ref)
    plan = dict(provider=provider, count=len(prompts), max_images=max_images, dry_run=dry_run,
                model=model if provider == "gemini" else None, references=[r.name for r in refs])
    if dry_run:
        return plan
    dest = new_run(out, provider)
    (dest/"candidates").mkdir()
    if provider == "manual":
        (dest/"references").mkdir()
        plan["references"] = []
        for i, ref in enumerate(refs, 1):
            rel = Path("references")/f"{i:02}-{ref.name}"
            shutil.copyfile(ref, dest/rel)
            plan["references"].append(rel.as_posix())
    items = []
    for i, prompt in enumerate(prompts, 1):
        name = f"drawing_{i:04}"
        items.append(dict(id=name, prompt=prompt, file=f"candidates/{name}.png"))
    write_json(dest/"manifest.json", {**plan, "items": items})
    for item in items:
        if provider == "manual":
            (dest/(item["id"]+".txt")).write_text(item["prompt"]+"\n", encoding="utf-8")
        else:
            try:
                image = PROVIDERS[provider](item["prompt"], refs, model)
                image.save(dest/item["file"])
            except (OSError, ValueError) as exc:
                raise ValueError(f"Rodada {dest}, desenho {item['id']}: {exc}") from exc
    return {**plan, "output": str(dest)}


def import_manual(bundle, out, max_images=10):
    manifest = json.loads(inside(bundle, "manifest.json").read_text(encoding="utf-8"))
    items = manifest["items"]
    if manifest["provider"] != "manual" or not 1 <= len(items) <= max_images:
        raise ValueError("Manifesto ou limite de importação inválido")
    images = []
    for item in items:
        with Image.open(inside(bundle, item["file"]), formats=("PNG",)) as im:
            images.append(im.convert("RGBA"))
    dest = new_run(out, "import")
    for i, im in enumerate(images, 1):
        im.save(dest/f"drawing_{i:04}.png")
    return dict(output=str(dest), count=len(images), status="waiting_review")
