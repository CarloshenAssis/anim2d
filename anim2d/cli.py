import argparse
import json
import shutil
import subprocess
import sys

from . import services
from .cutout import cutout_character
from .inbetween_ai import DEFAULT_MODEL, generate_inbetweens, import_manual
from .mask_fix import apply_mask_fix
from .qc import run_qc
from .renderer import render_preview


def parser():
    p = argparse.ArgumentParser(prog="anim2d", description="Animação por camadas e revisão de quadros")
    group = p.add_subparsers(dest="command", required=True)
    def command(name, help_text, function):
        sub = group.add_parser(name, help=help_text)
        sub.add_argument("--json", action="store_true", help="saída JSON")
        sub.set_defaults(function=function)
        return sub
    for name, help_text, func in (("init", "criar projeto", services.init),
                                  ("plan", "compilar X-sheet", services.plan_xsheet),
                                  ("validate", "validar projeto", services.validate_project)):
        command(name, help_text, func).add_argument("project")
    cut = command("cutout", "recortar personagem", cutout_character)
    cut.add_argument("source")
    cut.add_argument("--method", choices=["auto", "alpha", "threshold", "chroma", "rembg"], default="auto")
    cut.add_argument("--model", help="modelo U2Net ONNX local")
    cut.add_argument("--color", default="#00ff00")
    cut.add_argument("--tolerance", type=int, default=30)
    gen = command("generate", "preparar ou gerar desenhos", generate_inbetweens)
    gen.add_argument("--provider", choices=["manual", "mock", "gemini"], default="manual")
    gen.add_argument("--prompt", action="append", dest="prompts")
    gen.add_argument("--ref", action="append", dest="references", default=[])
    gen.add_argument("--max-images", type=int, default=10)
    gen.add_argument("--model", default=DEFAULT_MODEL)
    gen.add_argument("--dry-run", action="store_true")
    gen.add_argument("--import-manual", metavar="PACOTE")
    render = command("render", "compor sequência", render_preview)
    render.add_argument("project")
    render.add_argument("--format", action="append", dest="formats", choices=["png", "mp4", "gif", "spritesheet"])
    qc = command("qc", "comparar quadros", run_qc)
    qc.add_argument("project", nargs="?")
    qc.add_argument("--frames")
    qc.add_argument("--mask")
    qc.add_argument("--limits", type=json.loads, help="objeto JSON com tolerâncias")
    qc.add_argument("--video", action="store_true")
    fix = command("fix", "recompor alteração local", apply_mask_fix)
    for opt in ("base", "candidate", "mask"):
        fix.add_argument("--"+opt, required=True)
    for sub in (gen, cut, fix, render, qc):
        sub.add_argument("--out", required=True)
    command("doctor", "localizar ferramentas de vídeo", lambda: {k: shutil.which(k) for k in ("ffmpeg", "ffprobe")})
    return p


def main():
    args = vars(parser().parse_args())
    fmt = args.pop("json")
    name = args.pop("command")
    func = args.pop("function")
    try:
        if name == "generate":
            bundle = args.pop("import_manual")
            if bundle:
                if args["dry_run"] or args["prompts"]:
                    raise ValueError("Importação não aceita prompts ou dry-run")
                func, args = import_manual, dict(bundle=bundle, out=args["out"], max_images=args["max_images"])
            elif not args["prompts"]:
                raise ValueError("Informe ao menos um --prompt")
        if name == "render" and not args["formats"]:
            args["formats"] = ["png"]
        result = func(**args)
    except (ValueError, OSError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False) if fmt else f"Erro: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=None if fmt else 2))
    return 0
