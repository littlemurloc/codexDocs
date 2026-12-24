"""Gan Ning: use the existing cast, powder consumption and arrival events."""
import io
import json
import time
import uuid
from copy import deepcopy
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile

import y3_dev_hero_preset as dev
import y3_sunce_atlas as atlas
import y3_sunce_vfx as v
from y3_diaochan_show import curve, dc, fields, require

PNG = Path(__file__).resolve().parents[1]/"assets/art/characters/ganning/ganning-powder-atlas.png"
HERO = 134232125
ICON = 134288101
GUID = str(uuid.uuid5(uuid.NAMESPACE_URL, f"CodexGanNing/Texture/{ICON}"))
BURST, CANNON, PIERCE, SPARK, GONG, DOUBLE, CUT, BREAK = range(134288111, 134288119)
SPECS = {
    BURST: ("锦帆枪火", .50), CANNON: ("震胆轰鸣", .72), PIERCE: ("夺将穿锋", .60),
    SPARK: ("连铳迸星", .48), GONG: ("震胆铜环", .81), DOUBLE: ("震胆双环", 1.02),
    CUT: ("斩旗裂帛", .92), BREAK: ("斩旗破阵", 1.16),
}
SKILLS = {
    134235613: ("技能01", BURST, SPARK, SPARK),
    134244603: ("技能04", CANNON, GONG, DOUBLE),
    134266021: ("技能03", PIERCE, CUT, BREAK),
}
CAST = "893440004"
FLAG = "甘宁_满膛表现"
PIN = "开发版_首将单位类型"
PICK = dev.FIRST_PICK.relative_to(dev.FIRST_PICK.parents[5]).as_posix()


def compose(key, layer, ring, blade):
    def stamp(name, cell, size, life, *, delay=0, pos=(0, 0, 0), scale=(1, 1),
              angle=0, spin=0, alpha=1, lane=False):
        require(delay+life+v.fx.WINDOW < SPECS[key][1], name)
        p = ring(name, (1, 1, 1), .3*size, size, life, delay, spin)
        fields(p["InitRotation"], MinValue=angle, MaxValue=angle)
        prop, sprite = p["Property"], p["TypeDataSprite"]
        fields(prop, Translation=pos, DepthTest="false")
        for k, val in dict(atlas.PARAM, DiffuseTexture=GUID).items():
            prop.find(f".//Item[@key='{k}']").text = val
        fields(sprite, Facing="Y" if lane else "Camera", Scale=scale)
        patch = sprite.find("Patch")
        del patch[4:]
        patch.set("count", "4")
        row, col = divmod(cell, 2)
        u, t = col*.5+.002, row*.5+.002
        for node, (x, y) in zip(patch, [(-1, 1), (1, 1), (1, -1), (-1, -1)]):
            xy = (-y, x) if lane else (x, y)
            node.text = str((*xy, u+.248*(1+x), t+.248*(1-y)))
        nodes = p["SizeByLife"].find(".//Nodes")
        for i in (2, 3):
            nodes.append(deepcopy(nodes[-1]))
            nodes[-1].set("index", str(i))
        nodes.set("count", "4")
        curve(p["SizeByLife"], [0, .16, .55, 1], [size*f for f in (.32, .82, .96, 1)])
        curve(p["ColorByLife"], [0, .09, .53, 1],
              [(1, 1, 1, alpha*f) for f in (.74, 1, .85, 0)])

    if key == BURST:
        stamp("Snap", 0, 1.12, .25, pos=(0, 1.12, 1.05))
        stamp("Trace", 3, 1.32, .14, pos=(0, 1.12, 1.94), scale=(.63, 1.35), lane=True)
    elif key == CANNON:
        stamp("Powder", 0, 1.97, .46, pos=(0, 1.08, 1.35))
        stamp("Kick", 0, 1.39, .26, pos=(0, 1.08, 1.01), angle=2.8)
        stamp("Recoil", 1, 1.54, .44, delay=.06, pos=(0, 1.08, 1.24), alpha=.65)
    elif key == PIERCE:
        stamp("Point", 0, 1.18, .22, pos=(0, 1.16, 1.12), scale=(.61, 1.15))
        stamp("Lance", 3, 1.8, .32, pos=(0, 1.16, 2.65), scale=(.88, 1.61), lane=True)
    elif key == SPARK:
        stamp("Spark", 0, .83, .24, angle=2.15, spin=1.3)
        stamp("Streak", 3, .95, .21, scale=(1.18, .62), angle=.65)
    elif key in (GONG, DOUBLE):
        stamp("Core", 0, 1.29, .26, angle=1.4)
        stamp("Brass", 1, 2.08, .61, spin=.51)
        if key == DOUBLE:
            stamp("Echo", 1, 1.51, .63, delay=.16, spin=-.87, angle=1.8)
    else:
        stamp("Banner", 2, 2.22, .73, scale=(1.12, 1))
        stamp("Edge", 3, 1.87, .28, scale=(1.36, 1), angle=.76)
        if key == BREAK:
            stamp("Rend", 2, 2.42, .76, delay=.16, pos=(0, .26, 0), angle=.24)
            stamp("Embers", 0, 1.08, .41, delay=.19, angle=2.36)


def particle(key, raw):
    return v.fx.effect_xml(key, raw, compose=compose, follow=key >= SPARK)


def package(root, files, key, texture, *, title=None, build=particle):
    part = {}
    record = v.fx.package(root, key, v.fx.HALO, title or SPECS[key][0], part,
                          namespace="GanNing", hero="甘宁", build=build)
    effect = ET.fromstring(record)
    rel = atlas.location("Effect", effect.findtext("GUID"))+"/resource"
    guid = str(uuid.uuid5(uuid.NAMESPACE_URL, f"CodexGanNing/Material/{key}"))
    mat, xml = atlas.material(root, part[rel], guid, key)
    fields(mat, Name=f"GanNing_{key}_mat")
    dep, = effect.findall("Deps")
    dep.text = guid
    part[rel+".meta"] = ET.tostring(effect)
    base = atlas.location("Material", guid)
    part[base+"/resource.xml"] = xml
    part[base+"/resource.meta"] = ET.tostring(mat)
    editor = part[f"editor_table/editoreffect/{key}.json"]
    editor["deps_info"]["deps"] = [{"__tuple__": True, "items": ["editor_icon", ICON]}]
    path, = [r for r in part if r.endswith(".zip")]
    with ZipFile(io.BytesIO(part[path])) as src:
        desc = json.loads(src.read("describe.json"))
        index = ET.fromstring(src.read("repo/resource.repository"))
    desc[str(key)]["editor_effect"]["deps_info"]["deps"] = [["editor_icon", ICON]]
    index.find("Items")[:] = [texture, mat, effect]
    out = io.BytesIO()
    with ZipFile(out, "w", ZIP_DEFLATED) as dest:
        dest.writestr("describe.json", json.dumps(desc, indent=4))
        dest.writestr("repo/resource.repository", atlas.serialize(index))
        for data, prefix in [(files, atlas.location("Texture", GUID)+"/"), (part, v.fx.REPO+"/")]:
            for name, value in data.items():
                if name.startswith(prefix):
                    dest.writestr("repo/"+name.removeprefix(v.fx.REPO+"/"), value)
    part[path] = out.getvalue()
    require(not any(r in files or (root/r).exists() for r in part), f"collision {key}")
    files.update(part)
    return [mat, effect]


def cue(template, key, scale, target=None):
    node = deepcopy(template)
    node["element_id"] = 0
    node["args_list"][0]["args_list"] = [key]
    if target is not None:
        node["args_list"][1] = deepcopy(target)
        node["op_arg_enable"][0] = node["op_arg_enable"][2] = False
    node["op_arg"][1 if target is not None else 3]["args_list"] = [SPECS[key][1]]
    for index in (7, 8, 9):
        node["op_arg"][index] = dc.arg(100000, 1, scale)
        node["op_arg_enable"][index] = True
    return node


def patch_skill(doc, key, point):
    motion, muzzle, hit, enhanced = SKILLS[key]
    out = deepcopy(doc)
    cast = out["trigger_dict"][CAST]
    animation, = v.actions(cast, "PLAY_ANIMATION")
    require(v.motion_arg(out)["args_list"] == ["技能01" if muzzle == BURST else "技能04"], "motion")
    v.motion_arg(out)["args_list"] = [motion]
    lookup, = [n["args_list"][1] for n in v.actions(out, "SET_VARIABLE")
               if "actName" in str(n["args_list"][0])]
    animation["args_list"][1] = deepcopy(lookup)

    # Snapshot the actual consume branch, including the finisher's HP gate.
    values, lengths, order = cast["var_data"]
    local = out["local_variable"][CAST]
    require(FLAG not in order and FLAG not in local["variable_length_dict"], FLAG)
    for data, lens in [(values, lengths), (local["variable_dict"], local["variable_length_dict"])]:
        data.setdefault("BOOLEAN", {})[FLAG] = False
        lens[FLAG] = 0
    order.append(FLAG)
    ref = {"__tuple__": True, "items": ["BOOLEAN", FLAG, "local"]}

    def assign(value):
        return dc.action("SET_VARIABLE", 0, dc.arg(100030, 1, ref), dc.arg(100001, 1, value))

    def choose(normal, full):
        test = dc.check("BOOL_COMPARE", dc.arg(100001, "VARIABLE", ref),
                        dc.arg(100035, 1, "=="), dc.arg(100001, 1, True))
        return dc.branch([test], [full], [normal])

    consume, = v.actions(cast, "SET_BUFF_STACK")
    cast["action"].insert(0, assign(False))
    v.insert(cast, consume, assign(True))
    old, = v.actions(cast, v.ATTACH)
    require(old["args_list"][0]["args_list"] == [104824], "expected old flash")
    mover, = v.actions(cast, "CREATE_CHASING_MOVER")
    damage, = v.actions(mover, "APPLY_DAMAGE")
    target = damage["args_list"][2]
    require(target["sub_type"] == "TARGET_UNIT_IN_ABILITY", "arrival target")
    launch = deepcopy(point)
    owner = old["args_list"][1]
    require(launch["args_list"][1]["args_list"] == [owner], "caster")
    direction = launch["op_arg"][0]
    require(direction["sub_type"] == "GET_POINTS_ANGLE", "direction")
    direction["args_list"][1]["args_list"] = [deepcopy(mover["args_list"][1])]
    fire = choose(cue(launch, muzzle, 1.0), cue(launch, muzzle, 1.23))
    path, = [path for path, n in v.walk(cast) if n is old]
    seq = cast
    for segment in path[:-1]:
        seq = seq[segment]
    require(seq[path[-1]+1] is mover, "launch order")
    seq[path[-1]] = dc.valid_unit(owner, [dc.valid_unit(mover["args_list"][1], [fire])])
    impact = choose(cue(old, hit, 1.0, target), cue(old, enhanced, 1.24, target))
    v.insert(mover, damage, dc.valid_unit(target, [impact]))
    ids = iter(range(key*1000000+940000, key*1000000+941000))
    for _, n in v.walk(cast):
        if n.get("element_id") == 0:
            n["element_id"] = next(ids)
    return out


def pick_bytes(doc):
    return json.dumps(doc, indent=4, ensure_ascii=False, separators=(", ", ": ")).replace("\n", "\r\n").encode()


def pin_first(doc):
    out = deepcopy(doc)
    cfg = out["sub_trigger"]["1124561667"]["var_data"][0]
    require(cfg["BOOLEAN"][dev.PIN_SWITCH] is False and PIN in cfg["UNIT_NAME"], "unexpected dev preset")
    cfg["BOOLEAN"][dev.PIN_SWITCH] = True
    cfg["UNIT_NAME"][PIN] = HERO
    return out


def build(root, *, pin=False):
    files = {}
    texture = atlas.register(root, files, time.time(), png=PNG, icon_id=ICON, atlas=GUID)
    records = [texture]
    for key in SPECS:
        records.extend(package(root, files, key, texture))
    raw = (root/v.fx.INDEX).read_bytes()
    require(all(n.findtext("GUID").encode() not in raw for n in records), "GUID collision")
    v.register_effects(root, files, SPECS, [ET.tostring(n) for n in records])
    point = v.actions(dc.read_json(root/v.MAP/"ability/134283926.json"), v.POINT)[0]
    for key in SKILLS:
        rel = f"{v.MAP}/ability/{key}.json"
        doc = dc.read_json(root/rel)
        require(atlas.dump(doc, True) == (root/rel).read_bytes(), rel)
        files[rel] = patch_skill(doc, key, point)
    if pin:
        doc = dc.read_json(root/PICK)
        require(pick_bytes(doc) == (root/PICK).read_bytes(), PICK)
        files[PICK] = pick_bytes(pin_first(doc))
    return {k: data if isinstance(data, bytes) else atlas.dump(data, k.startswith("maps/"))
            for k, data in files.items()}
