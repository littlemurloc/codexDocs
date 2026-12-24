"""Narrow overlay for the installed Sun Ce atlas. Never edit official emitters."""
import ast
import bisect
import hashlib
import io
import json
from copy import deepcopy
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

import y3_sunce_atlas as atlas
import y3_sunce_vfx as v
from y3_diaochan_show import fields, require, curve

SKILL = f"{v.MAP}/ability/{v.SKILLS[2]}.json"


def cast(doc):
    out = deepcopy(doc)
    trigger = out["trigger_dict"]["893440004"]
    rush, crest = v.actions(trigger, v.POINT)
    splash, = v.actions(trigger, v.ATTACH)
    primary, secondary = v.actions(trigger, "APPLY_DAMAGE")
    scan, = v.actions(trigger, "PICK_UNIT_DO_ACTION")
    origin, sector = scan["args_list"][0]["args_list"]
    direction = sector["args_list"][2]
    require(direction["sub_type"] == "GET_POINTS_ANGLE" and
            direction["args_list"] == [origin, rush["args_list"][1]], "sector changed")
    require(splash["args_list"][1] == secondary["args_list"][2] and
            splash["args_list"][0]["args_list"] == [v.FOAM], "secondary target")
    for point, old, new in ((rush, v.WALL, v.WATER_RUSH), (crest, v.WATER_RUSH, v.WALL)):
        require(point["args_list"][0]["args_list"] == [old], "unexpected effect version")
        point["args_list"][0]["args_list"] = [new]
        point["args_list"][1] = deepcopy(origin)
        point["op_arg"][0] = deepcopy(direction)
        point["op_arg"][3]["args_list"] = [v.WATER_LIFE[new] if new == v.WATER_RUSH else v.SPECS[new][2]]
    splash["args_list"][0]["args_list"] = [v.WATER_HIT]
    impact = deepcopy(splash)
    impact["element_id"] = v.SKILLS[2]*1000000+930001
    impact["args_list"][1] = deepcopy(primary["args_list"][2])
    for arg in impact["op_arg"][7:10]:
        arg["args_list"] = [1.0]
    # Both splashes execute inside the original live-target guards, before knockback.
    v.insert(out, primary, impact)
    require(v.visual_only(doc) == v.visual_only(out), "gameplay change")
    return out


def moving_crest(raw, spray):
    system = ET.fromstring(raw)
    emitters = system.find("Entity/Emitters")
    require([n.findtext("Root/Entity/Name") for n in emitters] == ["Wake", "Breaker", "Foam"],
            "unexpected atlas")
    crest = emitters[1]
    emitters[:] = [crest]
    emitters.set("count", "1")
    crest.set("index", "0")
    elements = crest.find("Root/Entity/Elements")
    sample = ET.fromstring(spray).find("Entity/Emitters")[0].find("Root/Entity/Elements")
    # Copy real Y3 distributions; keep the atlas shader and ground-facing UV patch.
    for kind in ("ParticleElementInitVelocity", "ParticleElementInitPosition"):
        node, = [e for e in sample if e.find("Root/Entity").get("type") == kind]
        elements.insert(4, deepcopy(node))
    elements.set("count", str(len(elements)))
    for i, node in enumerate(elements):
        node.set("index", str(i))
    parts = {n.get("type").replace("ParticleElement", ""): n
             for n in elements.findall("Element/Root/Entity")}
    fields(parts["InitPosition"], Center=(0, 0, .55), MinRadius=0, MaxRadius=0)
    fields(parts["InitVelocity"], MinValue=(0, 0, 8.8), MaxValue=(0, 0, 8.8))
    fields(parts["TwSource"], EmissionDelay=.08)
    fields(parts["InitLife"], MinValue=.56, MaxValue=.56)
    fields(parts["TypeDataSprite"], Scale=(1.85, 1.05))
    fields(parts["Property"], Translation=(0, .2, 0))
    curve(parts["SizeByLife"], [0, 1], [.84, 1.08])
    curve(parts["ColorByLife"], [0, .13, .62, 1],
          [(1, 1, 1, a) for a in (.08, .72, .55, 0)])
    for n in parts["TypeDataSprite"].find("Patch"):
        x, z, u, t = ast.literal_eval(n.text)
        n.text = str((x, round(z-.55, 3), u, t))
    return atlas.serialize(system)


def impact(root):
    info, raw = v.fx.inspect_effect(root, v.WALL, False)
    system = ET.fromstring(raw)
    emitters = system.find("Entity/Emitters")
    crest, = emitters
    require(crest.findtext("Root/Entity/Name") == "Breaker", "not the hybrid water crest")

    def motion(emitter, start, life, origin, velocity, scale, sizes, colors):
        parts = {n.get("type").replace("ParticleElement", ""): n
                 for n in emitter.findall("Root/Entity/Elements/Element/Root/Entity")}
        fields(parts["TwSource"], EmissionDelay=start)
        fields(parts["InitLife"], MinValue=life, MaxValue=life)
        fields(parts["InitPosition"], Center=origin)
        fields(parts["InitVelocity"], MinValue=velocity, MaxValue=velocity)
        fields(parts["TypeDataSprite"], Scale=scale)
        curve(parts["SizeByLife"], [0, .17, .61, 1], sizes)
        curve(parts["ColorByLife"], [0, .08, .57, 1], colors)
        return parts["TypeDataSprite"].find("Patch")

    # Preserve the stroke length, but put the force into the first third of a second.
    velocity = next(n for n in crest.iter("Entity") if n.get("type") == "ParticleElementInitVelocity")
    life = next(n for n in crest.iter("Entity") if n.get("type") == "ParticleElementInitLife")
    distance = ast.literal_eval(velocity.findtext(".//MaxValue"))[2] * float(life.findtext(".//MaxValue"))
    require(5.1 < distance < 5.2, "unexpected previous wave travel")
    motion(crest, 0, .32, (0, 0, .55), (0, 0, round(distance/.32, 4)),
           (3.05, 1.23), [.66, 1.03, 1.15, 1.18],
           [(1, 1, 1, .82), (1, 1, 1, 1), (.87, 1, 1, 1), (.42, .89, 1, 0)])

    # Two mirrored blade tips point inward at the leading edge, then peel outward.
    for side, label in ((-1, "Left"), (1, "Right")):
        blade = deepcopy(crest)
        blade.set("index", str(len(emitters)))
        blade.find("Root/Entity/Name").text = "Shear"+label
        patch = motion(blade, .105, .74, (side*1.05, .19, 2.25), (side*2.8, 0, 4.3),
                       (1.1, 1.75), [.19, 1.18, .8, .24],
                       [(1, 1, 1, .65), (1, 1, 1, 1), (.48, .94, 1, .55), (.13, .55, 1, 0)])
        for node in patch:
            x, z, _, _ = ast.literal_eval(node.text)
            node.text = str((x, z, .002 if x*side > 0 else .498, .002 if z > 0 else .498))
        emitters.append(blade)
    emitters.set("count", str(len(emitters)))
    return package(root, info, atlas.serialize(system))


def package(root, info, xml):
    rel = f"editor_table/editoreffect/{v.WALL}.json"
    resource = info["runtime"]
    guid = ET.parse(root/(resource+".meta")).findtext("Deps")
    mat = atlas.location("Material", guid)+"/resource.xml"
    index = ET.parse(root/v.fx.INDEX).find("Items")
    consumers = [n.findtext("GUID") for n in index if guid in [e.text for e in n.findall("Deps")]]
    require(consumers == [info["guid"]], "shared material")
    _, material = atlas.material(root, xml, guid, v.WALL)
    editor = v.fx.dc.read_json(root/rel)
    editor["md5"] = hashlib.md5(xml).hexdigest()
    files = {resource: xml, mat: material, rel: atlas.dump(editor)}
    archive, = (root/"custom/OriginalRes/effect").rglob(f"editor_effect{v.WALL}.zip")
    buf = io.BytesIO()
    with ZipFile(archive) as src, ZipFile(buf, "w", ZIP_DEFLATED) as dest:
        for name in src.namelist():
            data = src.read(name)
            if name == "describe.json":
                desc = json.loads(data)
                desc[str(v.WALL)]["editor_effect"]["md5"] = editor["md5"]
                data = json.dumps(desc, indent=4).encode()
            elif name.startswith("repo/"):
                data = files.get(v.fx.REPO+"/"+name[5:], data)
            dest.writestr(src.getinfo(name), data)
    files[archive.relative_to(root).as_posix()] = buf.getvalue()
    return files


def build(root):
    info, raw = v.fx.inspect_effect(root, v.WALL, False)
    xml = moving_crest(raw, v.fx.inspect_effect(root, v.JET, False)[1])
    files = package(root, info, xml)
    files[SKILL] = atlas.dump(cast(v.fx.dc.read_json(root/SKILL)), True)
    for path in v.CLOUD:
        doc = v.fx.dc.read_json(root/path)
        ids = doc["editor_effect"]["items"]
        require(ids == sorted(ids) and v.WATER_HIT in ids, path)
        if v.WATER_RUSH not in ids:
            bisect.insort(ids, v.WATER_RUSH)
            files[path] = atlas.dump(doc, True)
    return files
