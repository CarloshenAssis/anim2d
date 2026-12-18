from pathlib import Path
from .files import write_json
from .xsheet import load


def plan_xsheet(project):
    return load(project)[0]


def validate_project(project):
    sheet = plan_xsheet(project)
    return {k: sheet[k] for k in ("frames", "fps", "size")} | {
        "valid": True, "pending_art": sheet.get("pending_art", []), "timeline": sheet.get("timeline", [])}


def init(project):
    root = Path(project)
    root.mkdir(parents=True, exist_ok=True)
    path = root/"xsheet.json"
    write_json(path, dict(version=1, shot="plano", fps=[24, 1], size=[1920, 1080], frames=1,
                          assets={}, tracks=[dict(id="sky", z=0, cells=[[1, 1, None, 0, 0]])]))
    return dict(output=str(path))
