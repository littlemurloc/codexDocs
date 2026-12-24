"""Retune the installed Sun Ce hybrid effects. Keep cast events and hit tests intact."""
import ast
import hashlib
import io
import json
from copy import deepcopy
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import y3_sunce_vfx as v
from y3_diaochan_show import curve, fields, require

# Deadline and scale live in ECA; the actual visible interval lives inside the sprite.
SCALE = {v.SLASH: 1.55, v.CAST: 1.24, v.WALL: 1., v.WATER_RUSH: 1.32,
         v.WATER_HIT: 1.3, v.CROSS: 1.44, v.JET: 1.24}
# delay, visible time, time to peak (fraction), start/peak/settle/end
KEYS = {
    "Cut0": (.055, .91, .21, (.38, 1.77, 1.61, 1.85)),
    "Cut1": (.16, .97, .21, (.38, 1.77, 1.61, 1.85)),
    "Edge0": (.12, .36, .32, (.64, 1.6, 1.78, 2.18)),
    "Edge1": (.225, .36, .32, (.64, 1.6, 1.78, 2.18)),
    "Breaker": (.08, 1.04, .25, (.68, 1., 1.12, 1.18)),
    "DrawIn": (0, .31, .45, (2.23, 1.92, 1.38, .24)),
    "Shock": (.32, 1.17, .33, (.28, 2.68, 3.34, 3.88)),
    "Split": (.25, 1.16, .23, (.42, 2.38, 2.04, 2.46)),
    "Tiger": (.32, 1.53, .18, (.6, 2.12, 1.92, 2.22)),
}


def tune_sprite(name, parts):
    delay, life, peak, values = KEYS[name]
    nodes = parts["SizeByLife"].find(".//Nodes")
    require(len(nodes) == 2, "expected original size ramp")
    for i in (2, 3):
        node = deepcopy(nodes[-1])
        node.set("index", str(i))
        nodes.append(node)
    nodes.set("count", "4")
    curve(parts["SizeByLife"], [0, peak, .68, 1], values)
    color = parts["ColorByLife"]
    rgb = [ast.literal_eval(n.text)[:3] for n in color.iter("Value")]
    alpha = (.3, 1., .89, 0)
    if name.startswith("Edge"):
        alpha = (.2, .78, .42, 0)
    if name == "Breaker":
        alpha = (.18, .98, .77, 0)
        # Widen the crest, not its travel. Keep the front at the sector's far edge.
        fields(parts["TypeDataSprite"], Scale=(3.05, 1.45))
        velocity = (0, 0, 4.96)
        fields(parts["InitVelocity"], MinValue=velocity, MaxValue=velocity)
    if name == "Split":
        alpha = (.25, .94, .58, 0)
        fields(parts["Property"], Translation=(0, 1.5, 0))
    if name == "Tiger":
        fields(parts["Property"], Translation=(0, 3., 0))
    curve(color, [0, .11, .66, 1], [(*c, a) for c, a in zip(rgb, alpha)])
    return delay, life


def tune_spray(key, i, parts):
    if key == v.CAST:
        delay, life = .026*i, .56
        size = 1.32
    elif i < 8:
        delay, life, size = .31+.024*(i % 4), .88, 2.03
    else:
        # Stagger the gold after-spray behind the radial blue shock.
        delay, life, size = .36+.082*(i-8), 1.02, 2.36
        velocity = parts["InitVelocity"]
        x, _, z = ast.literal_eval(velocity.findtext(".//MinValue"))
        rise = (round(2*x, 4), 4.5+.36*(i % 3), round(2*z, 4))
        fields(velocity, MinValue=rise, MaxValue=rise)
    fields(parts["InitSize"], MinValue=size, MaxValue=size)
    return delay, life


def tune(key, raw):
    doc = ET.fromstring(raw)
    for i, e in enumerate(doc.find("Entity/Emitters")):
        parts = {n.get("type").replace("ParticleElement", ""): n
                 for n in e.findall("Root/Entity/Elements/Element/Root/Entity")}
        if key in (v.CAST, v.JET):
            delay, life = tune_spray(key, i, parts)
        else:
            delay, life = tune_sprite(e.findtext("Root/Entity/Name"), parts)
        fields(parts["TwSource"], EmissionDelay=round(delay, 4))
        fields(parts["InitLife"], MinValue=life, MaxValue=life)
        require(delay + life + v.fx.WINDOW < v.SPECS[key][2], "cleanup before fade")
    return ET.tostring(doc, encoding="utf-8", xml_declaration=True)


def timing(doc):
    out = deepcopy(doc)
    for kind, index in ((v.POINT, 3), (v.ATTACH, 1)):
        for action in v.actions(out, kind):
            key, = action["args_list"][0]["args_list"]
            scale = SCALE[key]
            if key == v.WATER_HIT and action["args_list"][1]["sub_type"] == "FOR_EACH_SELECTED_UNIT":
                scale = 1.05
            duration = v.WATER_LIFE[key] if key in v.WATER_LIFE else v.SPECS[key][2]
            for slot, value in ((index, duration), (7, scale), (8, scale), (9, scale)):
                arg = action["op_arg"][slot]
                require(action["op_arg_enable"][slot] and arg["sub_type"] == 1, "dynamic option")
                arg["args_list"] = [value]
    require(v.visual_only(doc) == v.visual_only(out), "gameplay changed")
    return out


def build(root):
    files = {}

    def replace(rel, update):
        raw = (root/rel).read_bytes()
        doc = json.loads(raw)
        def dump(obj):
            data = json.dumps(obj, indent=4, separators=(", ", ": ")).encode()
            return data.replace(b"\n", b"\r\n") if b"\r\n" in raw else data
        require(dump(doc) == raw, rel)
        files[rel] = dump(update(doc))

    for k in v.SKILLS[::2]:
        replace(f"{v.MAP}/ability/{k}.json", timing)
    for key in (v.CAST, v.SLASH, v.WALL, v.JET, v.CROSS):
        info, raw = v.fx.inspect_effect(root, key, False)
        xml = tune(key, raw)
        files[info["runtime"]] = xml
        md5 = hashlib.md5(xml).hexdigest()
        replace(f"editor_table/editoreffect/{key}.json", lambda d: dict(d, md5=md5))
        archive, = (root/"custom/OriginalRes/effect").rglob(f"editor_effect{key}.zip")
        buf = io.BytesIO()
        with ZipFile(archive) as src, ZipFile(buf, "w") as dest:
            for entry in src.infolist():
                data = src.read(entry)
                if entry.filename == "describe.json":
                    desc = json.loads(data)
                    desc[str(key)]["editor_effect"]["md5"] = md5
                    data = json.dumps(desc, indent=4).encode()
                elif entry.filename == "repo/"+info["runtime"].removeprefix(v.fx.REPO+"/"):
                    data = xml
                dest.writestr(entry, data)
        files[archive.relative_to(root).as_posix()] = buf.getvalue()
    return files
