"""Adaptador stdio. A raiz é escolhida pelo operador ao iniciar o processo."""
import argparse
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from . import cutout, inbetween_ai, mask_fix, qc, renderer, services
from .files import inside


def create_server(root):
    root = Path(root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Raiz deve ser um diretório")
    server = FastMCP("anim2d")

    def path(value):
        return inside(root, value)

    @server.tool()
    def plan_xsheet(project: str) -> dict:
        """Compilar folha com intervalos e pendências de arte."""
        return services.plan_xsheet(path(project))

    @server.tool()
    def validate_project(project: str) -> dict:
        """Validar trilhas, células, arquivos e âncoras."""
        return services.validate_project(path(project))

    @server.tool()
    def cutout_character(source: str, out: str, method: str = "auto", color: str = "#00ff00",
                         tolerance: int = 30, model: str | None = None) -> dict:
        """Exportar personagem recortado para novo PNG."""
        return cutout.cutout_character(path(source), path(out), method, color, tolerance,
                                       path(model) if model else None)

    @server.tool()
    def generate_inbetweens(prompts: list[str], out: str, provider: str = "manual",
                            references: list[str] | None = None, max_images: int = 10,
                            dry_run: bool = True, model: str = inbetween_ai.DEFAULT_MODEL) -> dict:
        """Planejar uma rodada limitada. O modo gemini envia referências se dry_run=false."""
        return inbetween_ai.generate_inbetweens(prompts, path(out), provider,
                                                [path(r) for r in references or []], max_images, dry_run, model)

    @server.tool()
    def render_preview(project: str, out: str, formats: list[str] | None = None) -> dict:
        """Compor uma prévia em diretório novo."""
        return renderer.render_preview(path(project), path(out), formats or ["png"])

    @server.tool()
    def run_qc(out: str, project: str | None = None, frames: str | None = None,
               mask: str | None = None, limits: dict[str, float] | None = None, video: bool = False) -> dict:
        """Medir mudanças entre quadros e testar contatos de projeto."""
        return qc.run_qc(path(out), path(frames) if frames else None, path(project) if project else None,
                         path(mask) if mask else None, limits, video)

    @server.tool()
    def apply_mask_fix(base: str, candidate: str, mask: str, out: str) -> dict:
        """Criar versão local com exterior idêntico ao original."""
        return mask_fix.apply_mask_fix(path(base), path(candidate), path(mask), path(out))

    return server


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    create_server(parser.parse_args().root).run(transport="stdio")
