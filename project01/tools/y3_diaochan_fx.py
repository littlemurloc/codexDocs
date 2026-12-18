"""Inspect existing Y3 effects and derive unregistered particle source, never a live repository."""

import hashlib
import json
import xml.etree.ElementTree as ET
from copy import deepcopy
from zipfile import ZipFile


def inspect_effect(project, key, beam):
    root = project / "custom"
    archive, = (root / "OriginalRes/effect").rglob(f"editor_effect{key}.zip")
    meta = json.loads(archive.with_name("meta.json").read_bytes())
    if meta["id"] != key or meta["source_path"] != archive.name or meta["res_type"] != "effect":
        raise ValueError(f"package metadata mismatch: {key}")
    with ZipFile(archive) as z:
        group = json.loads(z.read("describe.json"))[str(key)]
        editor, model = group["editor_effect"], group["model"]
        if editor["key"] != key or editor["model_id"] != model["model_id"] or model["is_beam_effect"] != beam:
            raise ValueError(f"wrong effect binding: {key}")
        path, = [n for n in z.namelist() if n.startswith("repo/Effect/") and n.endswith("/resource")]
        item = ET.fromstring(z.read(path+".meta"))
        if (item.findtext("Package") + "/" + item.findtext("Name") != model["effect_path"]
                or item.findtext("Type") != "ParticleSystem"):
            raise ValueError(f"effect path mismatch: {key}")
        raw = z.read(path)
    active = root / "CustomImportRepo.local" / path.removeprefix("repo/")
    if raw != active.read_bytes():
        raise ValueError(f"runtime resource differs: {key}")
    return {"name": editor["name"], "beam": beam, "guid": item.findtext("GUID"),
            "runtime": active.relative_to(project).as_posix(), "sha256": hashlib.sha256(raw).hexdigest()}, raw


def build_silk(raw):
    """Two ribbons keep the original beam target and material. No copied GUID registration."""
    root = ET.fromstring(raw)
    emitters = root.find("./Entity/Emitters")
    base, = [e for e in emitters if e.findtext("./Root/Entity/Name") == "line01"]
    emitters[:] = []
    layers = [
        ("Silk_Red", "0.115", "0.5", "4.0", "0.38", "(1, 0.012, 0.085, 0.86)"),
        ("Silk_Gold", "0.038", "0.5", "2.0", "0.12", "(1, 0.53, 0.12, 0.95)"),
    ]
    for index, (name, width, life, rate, ripple, color) in enumerate(layers):
        element = deepcopy(base)
        element.set("index", str(index))
        emitter = element.find("./Root/Entity")
        emitter.find("Name").text = name
        emitter.find("Enable").text = "true"
        parts = {n.get("type"): n for n in emitter.iter("Entity")}
        if parts["ParticleElementTarget"].findtext("TargetParameter") != "Target":
            raise ValueError("beam target not exposed")
        for kind, value in (("ParticleElementInitSize", width), ("ParticleElementInitLife", life)):
            for field in ("MinValue", "MaxValue"):
                parts[kind].find(".//"+field).text = value
        parts["ParticleElementColorByLife"].find("./ColorCurve/Nodes/Element/Value").text = color
        parts["ParticleElementProperty"].find("MaxParticles").text = str(2-index)
        parts["TwParticleElementSource"].find("EmissionRate").text = rate
        beam = parts["ParticleElementTypeDataBeam"]
        beam.find("RadialVariation").text = ripple
        beam.find("AxialVariation").text = "0.08"
        beam.find("SubdivisionCount").text = "12"
        emitters.append(element)
    emitters.set("count", str(len(emitters)))
    ET.indent(root, space="\t")
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)
