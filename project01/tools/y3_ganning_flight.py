"""Upgrade the installed Gan Ning V1. Only visuals use the per-projectile snapshot."""
import hashlib
import io
import json
from copy import deepcopy
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile

import y3_ganning_vfx as g
from y3_ganning_vfx import atlas, dc, v, require, fields, curve

TRAIL = 134288119
BULLET = 134288131
TID = -2013428813
SHARED = 134278550
AMMO = {134235613: BULLET, 134244603: 134270615, 134266021: 134228277}
TARGET, POWER = "甘宁_单发目标", "甘宁_单发满膛"
READY = "甘宁_单发目标有效"
LOG = "[甘宁表现/v2]"
FOLDER = "maps/map3/editor/folderinfo/folderinfo_projectile_all.json"
# Emitter name -> life seconds, size multiplier. Keep the bright front short.
TIMING = {
    "Snap": (.45, 1.45), "Trace": (.35, 1.18), "Powder": (.85, 1.34),
    "Kick": (.38, 1.37), "Recoil": (.74, 1.42), "Point": (.44, 1.38),
    "Lance": (.51, 1.22), "Spark": (.43, 1.56), "Streak": (.35, 1.55),
    "Core": (.43, 1.45), "Brass": (1.20, 1.46), "Echo": (1.22, 1.53),
    "Banner": (1.50, 1.44), "Edge": (.55, 1.55), "Rend": (1.42, 1.44),
    "Embers": (.68, 1.5),
}
LIMIT = dict(zip(range(g.BURST, g.BREAK+1), (.68, 1.08, .74, .66, 1.43, 1.62, 1.73, 1.84)))


def layers(xml):
    for el in xml.find("Entity/Emitters"):
        entity = el.find("Root/Entity")
        yield entity.findtext("Name"), {n.get("type").replace("ParticleElement", ""): n
                                          for n in entity.findall("Elements/Element/Root/Entity")}


def retime(raw, key):
    doc = ET.fromstring(raw)
    for name, parts in layers(doc):
        life, gain = TIMING[name]
        delay = float(parts["TwSource"].findtext("EmissionDelay"))
        require(life+delay+v.fx.WINDOW < LIMIT[key], name)
        fields(parts["InitLife"], MinValue=life, MaxValue=life)
        size = float(parts["SizeByLife"].findall(".//Nodes/Element/Value")[-1].text)*gain
        curve(parts["SizeByLife"], [0, .09, .58, 1], [size*k for k in (.42, .85, .94, 1)])
        curve(parts["ColorByLife"], [0, .08, .63, 1], [(1, 1, 1, a) for a in (.78, 1, .85, 0)])
    return atlas.serialize(doc)


def flight_xml(key, raw):
    # Use the same forward-facing Y patch as the flash, centered on the mover.
    doc = ET.fromstring(g.particle(g.BURST, raw))
    emitters = doc.find("Entity/Emitters")
    del emitters[0]
    emitters.set("count", "1")
    emitters[0].set("index", "0")
    doc.find("Entity/Property/FollowEntity").text = "true"
    name, parts = next(layers(doc))
    require(name == "Trace", name)
    fields(parts["Property"], Translation=(0, 0, 0))
    fields(parts["InitLife"], MinValue=1.12, MaxValue=1.12)
    fields(parts["TypeDataSprite"], Scale=(1.05, 1.37))
    curve(parts["SizeByLife"], [0, .06, .9, 1], [1.04, 1.24, 1.24, 1.16])
    curve(parts["ColorByLife"], [0, .05, .9, 1], [(1, 1, 1, a) for a in (.9, 1, 1, .85)])
    return atlas.serialize(doc)


def update_effect(root, files, key):
    info, raw = v.fx.inspect_effect(root, key, False)
    rel = info["runtime"]
    require(raw == g.particle(key, v.fx.inspect_effect(root, v.fx.HALO, False)[1]), f"not V1: {key}")
    files[rel] = xml = retime(raw, key)
    md5 = hashlib.md5(xml).hexdigest()
    table = f"editor_table/editoreffect/{key}.json"
    doc = dc.read_json(root/table)
    require(doc["md5"] == hashlib.md5(raw).hexdigest(), table)
    doc["md5"] = md5
    files[table] = atlas.dump(doc)
    path, = (root/"custom/OriginalRes/effect").rglob(f"editor_effect{key}.zip")
    out = io.BytesIO()
    with ZipFile(path) as src, ZipFile(out, "w", ZIP_DEFLATED) as dest:
        for entry in src.namelist():
            data = src.read(entry)
            if entry == "describe.json":
                desc = json.loads(data)
                desc[str(key)]["editor_effect"]["md5"] = md5
                data = json.dumps(desc, indent=4)
            if entry == "repo/"+rel.removeprefix(v.fx.REPO+"/"):
                data = xml
            dest.writestr(entry, data)
    files[path.relative_to(root).as_posix()] = out.getvalue()


def register_trail(root, files):
    texture = atlas.location("Texture", g.GUID)
    part = {texture+"/"+k: (root/texture/k).read_bytes() for k in ("resource.meta", "texture")}
    record = ET.fromstring(part[texture+"/resource.meta"])
    extra = g.package(root, part, TRAIL, record, title="锦帆金曳", build=flight_xml)
    require(all(n.findtext("GUID").encode() not in (root/v.fx.INDEX).read_bytes() for n in extra),
            "duplicate material or effect")
    files.update({k: atlas.dump(data) if isinstance(data, dict) else data for k, data in part.items()
                  if not k.startswith(texture+"/")})
    v.register_effects(root, files, [TRAIL], [ET.tostring(n) for n in extra])
    for rel in v.CLOUD:
        files[rel] = atlas.dump(files[rel], b"\r\n" in (root/rel).read_bytes())


def projectile(key):
    return f"maps/map3/editor_table/projectileall/{key}.json"


def bind_shots(root, files):
    require(not (root/projectile(BULLET)).exists(), "projectile collision")
    for key, scale in zip(AMMO.values(), (1.02, 1.44, 1.29)):
        data = dc.read_json(root/projectile(SHARED if key == BULLET else key))
        if key == BULLET:
            data.update(key=BULLET, _ref_=BULLET, uid=str(BULLET), name=TID)
        for field in ("effect_friend", "effect_foes"):
            effect = data[field]
            items = effect["items"] if isinstance(effect, dict) else effect
            require(items[0] in (102764, 105496, 101618), "unexpected projectile art")
            items[0] = TRAIL
            stretch = items[3]["items"] if isinstance(items[3], dict) else items[3]
            stretch[:] = [scale]*3
        data.update(sfx_loop=True, effect_destroy_way_is_immediately=True)
        files[projectile(key)] = atlas.dump(data)

    folder = dc.read_json(root/FOLDER)
    entries = folder["d"]
    parent = entries[str(SHARED)]["items"][0]
    last = max(e["items"][1] for e in entries.values() if e["items"][0] == parent)
    require(str(BULLET) not in entries, "duplicate projectile")
    entries[str(BULLET)] = {"__tuple__": True, "items": [parent, last+1]}
    files[FOLDER] = json.dumps(folder, indent=1, separators=(", ", ": ")).replace("\n", "\r\n").encode()
    for name, value in [("zhlanguage", "甘宁_锦帆连铳曳光弹"),
                        ("tidindexinfo", dict(editor_type="projectile_all", index_type="object_editor",
                                              item_key=BULLET, prop_key="name"))]:
        rel = f"maps/map3/{name}.json"
        doc = dc.read_json(root/rel)
        require(str(TID) not in doc and atlas.dump(doc) == (root/rel).read_bytes(), rel)
        doc[str(TID)] = value
        files[rel] = atlas.dump(doc)


def patch(doc, key, *, diagnostic):
    out = deepcopy(doc)
    cast = out["trigger_dict"][g.CAST]
    mover, = v.actions(cast, "CREATE_CHASING_MOVER")
    path, = [path for path, n in v.walk(cast) if n is mover]
    seq = cast
    for part in path[:-1]:
        seq = seq[part]
    create, launch = seq[path[-1]-2:path[-1]]
    handle, aim = mover["args_list"][:2]
    require(create["args_list"][0] == handle, "projectile handle")
    ammo = create["args_list"][1]["args_list"][0]
    require(ammo["args_list"] == [SHARED if key == 134235613 else AMMO[key]], "unexpected shot")
    ammo["args_list"] = [AMMO[key]]
    callback = mover["args_list"][5]["args_list"]
    impact = callback[1]
    require(callback[2]["action_type"] == "APPLY_DAMAGE" and len(v.actions(impact, v.ATTACH)) == 2,
            "arrival shape")

    def log(label):
        if not diagnostic:
            return []
        return [dc.action("PRINT_MESSAGE_ACTION_TO_DIALOG", 0, dc.arg(100175, 1, 3),
                          dc.arg(100003, 1, f"{LOG} {key} {label}"))]

    def literal(name):
        return dc.arg(100003, 1, name)

    def save(name, value):
        return dc.action("SET_ENTITY_KV", 0, deepcopy(handle), literal(name), deepcopy(value))

    full, normal = v.actions(impact, v.ATTACH)
    condition, = [n for _, n in v.walk(impact) if n.get("condition_type") == "BOOL_COMPARE"]
    power = condition["args_list"][0]
    require(g.FLAG in str(power), "not the powder flag")
    current = dc.arg(100077, "GET_MOVER_OWNER_PROJECTILE")
    target = dc.arg(100006, "GET_UNIT_ENTITY_KV", current, literal(TARGET))
    saved_power = dc.arg(100001, "GET_BOOLEAN_KV", current, literal(POWER))

    # Do not use the skill's changing target or a timer-local handle at arrival.
    def show(cue, mode):
        node = deepcopy(cue)
        node["args_list"][1] = deepcopy(target)
        node["op_arg"][1]["args_list"] = [LIMIT[node["args_list"][0]["args_list"][0]]]
        return [node, *log("命中特效已调用/"+mode)]

    choose = dc.branch([dc.check("BOOL_COMPARE", saved_power, dc.arg(100035, 1, "=="),
                                 dc.arg(100001, 1, True))], show(full, "强化"), show(normal, "普通"))
    valid = dc.valid_unit(target, [choose], log("跳过/目标失效或阵亡"))
    ready = dc.arg(100001, "GET_BOOLEAN_KV", current, literal(READY))
    recorded = dc.branch([dc.check("BOOL_COMPARE", ready, dc.arg(100035, 1, "=="),
                                   dc.arg(100001, 1, True))], [valid], log("跳过/未锁定"))
    has_data = dc.branch([dc.check("HAS_KV_ANY", current, literal(k)) for k in (READY, TARGET, POWER)],
                         [recorded], log("跳过/缺少单发记录"))
    callback[1:2] = [*log("弹道到达"), dc.branch([dc.check("TYPE_IS_EXIST", current)],
                                              [has_data], log("跳过/无弹体"))]
    fire, = [n for _, n in v.walk(launch) if n.get("action_type") == "IF_THEN_ELSE"
             and g.FLAG in str(n["args_list"][0])]
    for cue in v.actions(fire, v.POINT):
        cue["op_arg"][3]["args_list"] = [LIMIT[cue["args_list"][0]["args_list"][0]]]
    for branch, mode in zip(fire["args_list"][1:3], ("强化", "普通")):
        branch["args_list"].extend(log("枪火已调用/"+mode))
    # Store a sentinel first, so a pooled projectile can never retain the last target.
    store = [save(READY, dc.arg(100001, 1, False)), save(POWER, power),
             dc.branch([dc.check("TYPE_IS_EXIST", aim)],
                       [save(TARGET, aim), save(READY, dc.arg(100001, 1, True))], log("无发射目标"))]
    seq.insert(path[-1]-1, dc.branch([dc.check("TYPE_IS_EXIST", handle)],
                                     [*store, *log("弹体已创建")], log("创建失败")))
    cast["action"][1:1] = log("施法出手")
    start = key*1000000+950000
    ids = iter(range(start, start+1000))
    for _, n in v.walk(cast):
        if n.get("element_id") == 0:
            n["element_id"] = next(ids)
    return out


def build(root, *, diagnostic=False):
    files = {}
    register_trail(root, files)
    bind_shots(root, files)
    for key in g.SPECS:
        update_effect(root, files, key)
    for key in g.SKILLS:
        rel = f"maps/map3/ability/{key}.json"
        doc = dc.read_json(root/rel)
        require(atlas.dump(doc, True) == (root/rel).read_bytes(), rel)
        files[rel] = atlas.dump(patch(doc, key, diagnostic=diagnostic), True)
    return files
