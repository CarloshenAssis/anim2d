"""Contratos de exposição e montagem editorial."""
import hashlib
import json
import math
from pathlib import Path

import yaml

from .files import inside, picture
from .motion import CURVES


def require(condition, message):
    if not condition:
        raise ValueError(message)


def mapping(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"Chave duplicada: {key}")
        result[key] = value
    return result


class Loader(yaml.SafeLoader):
    pass


Loader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
                       lambda loader, node: mapping(loader.construct_pairs(node)))


def positive(n):
    return type(n) is int and n > 0


def number(n):
    return type(n) in (int, float) and math.isfinite(n)


def point(p):
    return isinstance(p, (list, tuple)) and len(p) == 2 and all(map(number, p))


def compile_board(board):
    cells, assets, timeline, pending = [], {}, [], []
    cursor = 1
    shots, panels = set(), set()
    beats = {b["id"] for b in board.get("beats", [])}
    for shot in board["shots"]:
        sid = shot["id"]
        require(sid not in shots and shot["panels"], "Plano vazio ou duplicado")
        shots.add(sid)
        start = cursor
        for panel in shot["panels"]:
            pid, duration = panel["id"], panel["duration"]
            require(pid not in panels and positive(duration), f"Painel inválido: {pid}")
            require("beat" not in panel or panel["beat"] in beats, f"Batida ausente: {pid}")
            panels.add(pid)
            end = cursor + duration - 1
            asset = None
            if panel.get("art"):
                asset = pid
                assets[pid] = {"path": panel["art"]}
            if asset is None or panel.get("status") == "needs_art":
                pending.append(pid)
            cells.append([cursor, end, asset, 0, 0])
            timeline.append(dict(panel=pid, shot=sid, local=[cursor-start+1, end-start+1],
                                 global_range=[cursor, end]))
            cursor = end + 1
    spans = {p["panel"]: p["global_range"] for p in timeline}
    events = {}
    for event in board.get("events", []):
        eid = event["id"]
        require(eid not in events, f"Evento duplicado: {eid}")
        if "absolute" in event:
            instant = event["absolute"]
            require(positive(instant) and instant < cursor, f"Evento fora do filme: {eid}")
            events[eid] = instant
            continue
        for prefix in ("", "end_"):
            if prefix and "end_panel" not in event:
                continue
            begin, end = spans[event[prefix+"panel"]]
            offset = event[prefix+"offset"]
            require(type(offset) is int and 0 <= offset <= end-begin, f"Offset inválido: {eid}")
            events[eid + ("_end" if prefix else "")] = begin + offset
    return dict(version=board["version"], size=board["size"], fps=board["fps"], frames=cursor-1,
                assets=assets, tracks=[dict(id="panels", z=0, cells=cells)],
                timeline=timeline, events=events, pending_art=pending)


def check_keys(config, channels, frames):
    last = 0
    for k in config.get("keys", []):
        f = k["frame"]
        require(positive(f) and last < f <= frames, "Quadro de chave inválido")
        require(set(k) <= set(channels) | {"frame", "curve", "arc", "controls"}, "Canal desconhecido")
        require(k.get("curve", "linear") in CURVES, "Curva desconhecida")
        if "controls" in k:
            controls = k["controls"]
            require(len(controls) == 2 and all(map(point, controls)) and "arc" not in k,
                    "Bézier requer dois controles e exclui arc")
        for ch in set(k) - {"frame", "curve", "controls"}:
            require(number(k[ch]), f"Valor inválido: {ch}")
        require(k.get("scale", 1) > 0 and k.get("zoom", 1) > 0 and
                0 <= k.get("opacity", 1) <= 1, "Escala, zoom ou opacidade inválidos")
        last = f


def exposure(track, frame):
    return next(c for c in track["cells"] if c[0] <= frame <= c[1])


def validate(sheet, base):
    require(type(sheet["version"]) is int and sheet["version"] == 1, "Versão desconhecida")
    n = sheet["frames"]
    require(positive(n) and all(point(sheet[k]) and all(map(positive, sheet[k]))
                               for k in ("fps", "size")), "frames, fps ou size inválido")
    for name, asset in sheet["assets"].items():
        asset_path = inside(base, asset["path"])
        require(asset_path.is_file(), f"Arquivo ausente: {name}")
        if "rgba_sha256" in asset:
            digest = hashlib.sha256(picture(asset_path).tobytes()).hexdigest()
            require(digest == asset["rgba_sha256"], f"Pixels alterados no asset: {name}")
        require(all(map(point, asset.get("anchors", {}).values())), f"Âncora inválida: {name}")
    tracks = {}
    require(isinstance(sheet["tracks"], list) and sheet["tracks"], "Trilhas ausentes")
    for track in sheet["tracks"]:
        tid = track["id"]
        require(isinstance(tid, str) and tid and tid not in tracks and type(track["z"]) is int,
                "ID de trilha ou ordem z inválida")
        tracks[tid] = track
        require(point(track.get("pivot", [0, 0])) and number(track.get("parallax", 1)), "Pivô/parallax inválido")
        last_z = 0
        for key in track.get("z_keys", []):
            require(positive(key["frame"]) and last_z < key["frame"] <= n and type(key["z"]) is int,
                    "Ordem z discreta inválida")
            last_z = key["frame"]
        check_keys(track, ("x", "y", "rotation", "scale", "opacity"), n)
        last = 0
        for a, b, ref, x, y in track["cells"]:
            require(positive(a) and positive(b) and a == last + 1 and a <= b <= n,
                    f"Lacuna, sobreposição ou intervalo inválido em {tid}")
            require(ref is None or ref in sheet["assets"], f"Asset desconhecido em {tid}")
            require(point([x, y]), "Posição inválida")
            last = b
        require(last == n, f"Trilha incompleta: {tid}")
        if track.get("locked"):
            require(len({c[2] for c in track["cells"]}) == 1,
                    f"Troca de desenho na placa travada: {tid}")
    cam = sheet.get("camera", {})
    check_keys(cam, ("x", "y", "zoom"), n)
    if "shake" in cam:
        s = cam["shake"]
        require(positive(s["start"]) and positive(s["end"]) and s["start"] <= s["end"] <= n
                and number(s["amplitude"]) and s["amplitude"] >= 0, "Shake inválido")
    for c in sheet.get("constraints", []):
        a, b = c["range"]
        require(c["type"] == "contact" and positive(a) and positive(b) and a <= b <= n
                and len(c["pair"]) == 2 and number(c.get("tol1080", 3)) and c.get("tol1080", 3) >= 0,
                "Restrição de contato inválida")
        for ref in c["pair"]:
            tid, anchor = ref.rsplit(".", 1)
            require(tid in tracks, f"Trilha ausente: {tid}")
            for first, last, asset, *_ in tracks[tid]["cells"]:
                if first <= b and last >= a:
                    require(asset and anchor in sheet["assets"][asset].get("anchors", {}),
                            f"Âncora ausente: {ref}")
    return sheet


def load(project):
    path = Path(project)
    if path.is_dir():
        path = next((inside(path, p) for p in ("xsheet.json", "xsheet.yaml", "xsheet.yml", "storyboard.json")
                     if inside(path, p).is_file()), path / "xsheet.json")
    try:
        raw = path.read_text(encoding="utf-8")
        data = (json.loads(raw, object_pairs_hook=mapping) if path.suffix.lower() == ".json"
                else yaml.load(raw, Loader=Loader))
        if "shots" in data:
            data = compile_board(data)
        return validate(data, path.parent), path.parent
    except (KeyError, TypeError, AttributeError, IndexError, yaml.YAMLError) as exc:
        raise ValueError(f"Estrutura inválida em {path.name}: {exc}") from exc
