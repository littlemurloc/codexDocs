"""Sun Ce: build independent tide particles and patch visual cues only."""
import ast
import json
import math
from copy import deepcopy
from xml.etree import ElementTree as ET

import y3_diaochan_show as fx
from y3_diaochan_show import curve, fields, require
from y3_hero_repair_p1_shared import walk

SKILLS = range(134283924, 134283930)
SLASH, RUSH, WALL, ARMOR, CROSS, RETURN, FOAM, CAST = range(134288031, 134288039)
JET = 134288040
WATER_RUSH, WATER_HIT = 103333, 101102
WATER_LIFE = {WATER_RUSH: 1.35, WATER_HIT: .82}
MOTIONS = {SLASH: "技能02", WALL: "技能04", CROSS: "技能01"}
# Template, name, cleanup deadline, particle budget per instance.
SPECS = {
    SLASH: (fx.HALO, "破浪弧刃", 1.35, 4),
    RUSH: (fx.WIND, "踏潮冲锋", .68, 8),
    WALL: (fx.HALO, "横江叠浪", 1.38, 3),
    ARMOR: (fx.HALO, "潮甲合拢", .98, 4),
    CROSS: (fx.HALO, "霸王裂潮", 2.1, 4),
    RETURN: (fx.WIND, "回潮归心", .8, 5),
    FOAM: (fx.WIND, "碎浪飞沫", .5, 4),
    CAST: (fx.WIND, "扬潮挥刃", .9, 5),
    JET: (fx.WIND, "霸王冲霄", 1.92, 13),
}
SEA, JADE, WHITE, GOLD = (.025, .28, 1), (.04, .89, .88), (.73, .98, 1), (1, .62, .12)
POINT, ATTACH = "CREATE_SFX_ON_POINT_NEW", "CREATE_SFX_ON_UNIT_3"
MAP = "maps/map3"
CLOUD = ("maps/EntryMap/cloudresdependence.json", f"{MAP}/cloudresdependence.json")
FOLDERS = ("custom/folder_info/custom_effect_folder_info.py",
           "custom/folder_info/custom_res_effect_folder_info.py")


def compose(key, layer, ring, blade):
    def crest(label, rgb, angle, spin, start, end, life, delay, stretch=(1, 1)):
        parts = ring(label, rgb, start, end, life, delay, spin)
        blade(parts, angle, crescent=True)
        fields(parts["TypeDataSprite"], Scale=stretch)

    if key == SLASH:
        # Two inward cuts cross as the hands meet in ability_2.
        for i, sign in enumerate((-1, 1)):
            for j, color in enumerate((JADE, WHITE)):
                crest(f"Shear{i}_{j}", color, sign*1.83, -sign*3.1,
                      2.08-.21*j, .24, .39, .09+.07*j, (1.17, .83))
    elif key == WALL:
        for i, color in enumerate((SEA, JADE, WHITE)):
            crest(f"Breaker{i}", color, 0, 0, .55, 2.42, .49, .1+.1*i, (1.55, .48))
    elif key == ARMOR:
        for i in range(3):
            crest(f"Guard{i}", JADE, i*math.tau/3, -1.9, 2.1, .87, .6, 0)
        ring("Lock", WHITE, 1.05, .6, .32, .5, 1.5)
    elif key == CROSS:
        ring("DrawIn", GOLD, 1.56, .24, .31, 0, -2)
        ring("Impact", WHITE, .18, 1.72, .22, .29, 1)
        ring("Shock", GOLD, .28, 2.85, .49, .32, 1.6)
        ring("Undertow", SEA, .54, 2.7, .56, .46, -.9)
    elif key == JET:
        # Velocity-facing sprites rise out of the horizontal ground layer.
        for i in range(SPECS[key][3]):
            angle = i*math.tau/8
            radius = 3.9 if i < 8 else .62
            origin = (0, .14, 0)
            velocity = (radius*math.cos(angle), 2.45 if i < 8 else 7.4, radius*math.sin(angle))
            delay = .31+.024*(i % 4)
            life, color, size = .56, SEA if i < 8 else GOLD, 1.66 if i < 8 else 2.12
            p = layer("spark3", f"Plume{i}", life, 1, delay)
            fields(p["InitPosition"], Center=origin, MinRadius=0, MaxRadius=.08)
            fields(p["InitVelocity"], MinValue=velocity, MaxValue=velocity)
            fields(p["InitSize"], MinValue=size, MaxValue=size)
            fields(p["TypeDataSprite"], Scale=(.75, 1.32))
            curve(p["ColorByLife"], [0, .08, .32, .72, 1],
                  [(*WHITE, .8), (*WHITE, 1), (*color, 1), (*color, .72), (*color, 0)])
    else:
        # Velocity-facing foam. Inward trajectories meet at the chest only on refund.
        count = SPECS[key][3]
        for i in range(count):
            angle = math.tau*i/count
            x, z = round(math.cos(angle), 4), round(math.sin(angle), 4)
            delay = 0
            if key == RUSH:
                radius, speed, lift, size, life = .34, 2.6, -1.5, 1.42, .38
                delay = .12*(i % 2)
            elif key == RETURN:
                radius, speed, lift, size, life = 1.54, -2.9, .4, 1.06, .55
            elif key == CAST:
                radius, speed, lift, size, life = .42, 2.45, 1.9, 1.18, .37
            else:
                radius, speed, lift, size, life = .1, 3.6, 1.55, 1.04, .32
            p = layer("spark3", f"Spray{i}", life, 1, delay)
            velocity = (x*speed, lift, z*speed)
            fields(p["InitPosition"], Center=(x*radius, 0, z*radius), MinRadius=0, MaxRadius=.04)
            fields(p["InitVelocity"], MinValue=velocity, MaxValue=velocity)
            fields(p["InitSize"], MinValue=size, MaxValue=size)
            mid = GOLD if key == RETURN else JADE
            curve(p["ColorByLife"], [0, .12, .48, .79, 1],
                  [(*WHITE, .72), (*WHITE, 1), (*mid, 1), (*mid, .62), (*SEA, 0)])


def particle(key, raw):
    return fx.effect_xml(key, raw, compose=compose, follow=key not in (*MOTIONS, JET))


def actions(doc, kind):
    return [n for _, n in walk(doc) if n.get("action_type") == kind and n["enable"]]


def insert(doc, anchor, effect, *, after=False):
    path, = [path for path, n in walk(doc) if n is anchor]
    seq = doc
    for segment in path[:-1]:
        seq = seq[segment]
    seq.insert(path[-1]+int(after), effect)


def visual_only(doc):
    # Remove just free-standing effect instructions, never operands of damage actions.
    clean = deepcopy(doc)
    for t in clean["trigger_dict"].values():
        for item in [t["action"]] + [n["args_list"] for _, n in walk(t) if n.get("arg_type") == 100022]:
            item[:] = [v for v in item if not isinstance(v, dict) or v.get("action_type") not in (POINT, ATTACH)]
    return clean


def skill(doc, index, template):
    out = deepcopy(doc)
    triggers = out["trigger_dict"]
    active = index % 2 == 0
    t = triggers["893440004" if active else "1051000836"]
    require(t["enabled"] if active else 1051000836 in triggers["1959489540"]["action"], "unregistered")
    owner = template["args_list"][1]
    require(owner["sub_type"] == "ABILITY_OWNER", "caster template")
    seq = iter(range(SKILLS[index]*1000000+910001, SKILLS[index]*1000000+910010))

    def attach(key, unit=owner, scale=1.0):
        node = deepcopy(template)
        node["element_id"] = next(seq)
        node["args_list"][0]["args_list"] = [key]
        node["args_list"][1] = deepcopy(unit)
        node["op_arg"][1]["args_list"] = [SPECS[key][2]]
        for v in node["op_arg"][7:10]:
            v["args_list"] = [scale]
        return node

    if active:
        key = (SLASH, WALL, CROSS)[index//2]
        point, = actions(t, POINT)
        require(point["args_list"][0]["args_list"] == [101796], "unexpected impact")
        point["args_list"][0]["args_list"] = [key]
        for slot, arg_type, value in ((3, 100000, SPECS[key][2]), (4, 100001, True),
                                      (7, 100000, 1.0), (8, 100000, 1.0), (9, 100000, 1.0)):
            point["op_arg_enable"][slot] = True
            point["op_arg"][slot] = dict(arg_type=arg_type, args_list=[value], sub_type=1)
        animation, = actions(t, "PLAY_ANIMATION")
        insert(t, animation, attach(CAST, scale=.9), after=True)
    elif index == 1:
        mover, = actions(t, "CREATE_STRAIGHT_MOVER")
        arrival, = actions(mover["args_list"][5], ATTACH)
        require(arrival["args_list"][0]["args_list"] == [103720], "unexpected impact")
        owner_ref = mover["args_list"][0]
        require(owner_ref == arrival["args_list"][1], "mover actor")
        arrival.update(attach(FOAM, owner_ref))
        insert(t, mover, attach(RUSH, owner_ref))
    elif index == 3:
        buff, = actions(t, "ADD_MODIFIER")
        insert(t, buff, attach(ARMOR, buff["args_list"][0]), after=True)
    else:
        refund, = actions(t, "ADD_BUFF_STACK")
        insert(t, refund, attach(RETURN), after=True)
    if index in (1, 2):
        for hit in actions(t, "APPLY_DAMAGE"):
            target = hit["args_list"][2]
            if target["sub_type"] == "FOR_EACH_SELECTED_UNIT" or index == 1:
                insert(t, hit, attach(FOAM, target, .78))
    require(visual_only(out) == visual_only(doc), "non-visual change")
    return restyle(out) if active else out


def motion_arg(doc):
    setter, = [n for n in actions(doc, "SET_VARIABLE") if "actName" in str(n["args_list"][0])]
    lookup = setter["args_list"][1]
    require(lookup["sub_type"] == "ad78a5894ddd11f1b6c7c38ad8301641", "motion lookup")
    return lookup["args_list"][1]


def restyle(doc):
    """Upgrade just the visuals of a V1 active. The damage subtree stays intact."""
    out = deepcopy(doc)
    t = out["trigger_dict"]["893440004"]
    point, = actions(t, POINT)
    swing, = [a for a in actions(t, ATTACH) if a["args_list"][0]["args_list"] == [CAST]]
    key, = point["args_list"][0]["args_list"]
    require(motion_arg(out)["args_list"] == ["技能02"], "unexpected previous motion")
    motion_arg(out)["args_list"] = [MOTIONS[key]]
    point["op_arg"][3]["args_list"] = [SPECS[key][2]]
    if key == SLASH:
        swing["args_list"][2]["args_list"] = ["hand1"]
        second = deepcopy(swing)
        second["element_id"] += 100
        second["args_list"][2]["args_list"] = ["hand2"]
        insert(t, swing, second, after=True)
    else:
        # Keep the target point, including the original directional argument for the lane.
        spray = WATER_RUSH if key == WALL else JET
        path, = [path for path, n in walk(t) if n is swing]
        seq = t
        for segment in path[:-1]:
            seq = seq[segment]
        seq.pop(path[-1])
        plume = deepcopy(point)
        plume["element_id"] = swing["element_id"]
        plume["args_list"][0]["args_list"] = [spray]
        plume["op_arg"][3]["args_list"] = [WATER_LIFE[spray] if spray in WATER_LIFE else SPECS[spray][2]]
        insert(t, point, plume, after=True)
    normalized = visual_only(out)
    motion_arg(normalized)["args_list"] = ["技能02"]
    require(normalized == visual_only(doc), "non-visual change")
    return guard_cast(out, key)


def guard_cast(doc, key):
    """Resolve animation on use. Unit casts also revalidate between order and impact."""
    dc = fx.dc
    out = deepcopy(doc)
    cast = out["trigger_dict"]["893440004"]
    animation, = actions(cast, "PLAY_ANIMATION")
    lookup, = [n["args_list"][1] for n in actions(out, "SET_VARIABLE")
               if "actName" in str(n["args_list"][0])]
    require(motion_arg(out)["args_list"] == [MOTIONS[key]], "wrong motion")
    animation["args_list"][1] = deepcopy(lookup)
    if key == WALL:
        return out

    owner = dc.arg(100006, "ABILITY_OWNER")
    target = dc.arg(100006, 11, dc.actor("目标单位"))
    none = dc.arg(100006, "NONE_UNIT")
    event = dc.arg(100006, "GET_ABILITY_TARGET_UNIT_FROM_EVENT")
    obtain = out["trigger_dict"]["1959489540"]
    scan, = actions(obtain, "PICK_UNIT_DO_ACTION")
    selected = dc.arg(100006, "FOR_EACH_SELECTED_UNIT")
    # Do not reuse a departed captain when this tick finds no eligible units.
    insert(obtain, scan, dc.assign("目标单位", none))
    body = scan["args_list"][1]["args_list"]
    body[:] = [dc.valid_unit(selected, body, enemy_of=owner)]
    command, = actions(obtain, "UNIT_RELEASE_COMMAND")
    require(command["args_list"][1]["op_arg"][2] == target, "not unit-targeted")
    # Prefer the cast event. Only automated casts may fall back to their saved order.
    prefix, manual, *effects = cast["action"]
    require(manual["action_type"] == "IF_THEN_ELSE" and "自动施法" in str(manual["args_list"][0]), "unexpected manual branch")
    manual["args_list"][1]["args_list"] = [dc.assign("目标单位", none)]
    resolve = dc.branch([dc.check("TYPE_IS_EXIST", event)],
                        [dc.assign("目标单位", event)], [manual])
    valid = dc.valid_unit(target, effects, enemy_of=owner)
    cast["action"] = [prefix, dc.valid_unit(owner, [resolve, valid])]
    first = SKILLS[0 if key == SLASH else 4]*1000000+920000
    ids = iter(range(first, first+1000))
    for _, n in walk(out):
        if n.get("element_id") == 0:
            n["element_id"] = next(ids)
    return out


def folder_info(raw):
    return ast.literal_eval(raw.decode("utf8").split("data = ", 1)[1])


def register(root, files, keys):
    records = [fx.package(root, k, *SPECS[k][:2], files, namespace="SunCe", hero="孙策", build=particle)
               for k in keys]
    require(not any((root / path).exists() for path in files), "Sun Ce resources already exist")
    register_effects(root, files, keys, records)


def register_effects(root, files, keys, records):
    raw = (root / fx.INDEX).read_bytes()
    require(raw.count(b"</Items>") == 1, "repository")
    eol = b"\r\n" if b"\r\n" in raw else b"\n"
    files[fx.INDEX] = raw.replace(b"</Items>", eol.join(records)+eol+b"</Items>")
    for offset, rel in zip((0, 10), FOLDERS):
        raw = (root / rel).read_bytes()
        tree = folder_info(raw)
        folder, = [f[2] for f in tree["f"] if f[3] == "伙伴技能"]
        mapping = tree["d"]
        last = max(n for f, n in mapping.values() if f == folder)
        for n, k in enumerate(keys, last+1):
            require(k+offset not in mapping, "folder collision")
            mapping[k+offset] = (folder, n)
        head, body = raw.split(b"data = ", 1)
        require(repr(folder_info(raw)).encode() == body.rstrip(), "unexpected folder format")
        files[rel] = head+b"data = "+repr(tree).encode()+body[len(body.rstrip()):]
    for rel in CLOUD:
        doc = json.loads(files[rel]) if rel in files else fx.dc.read_json(root / rel)
        ids = doc["editor_effect"]["items"]
        require(set(keys).isdisjoint(ids), "already registered")
        ids.extend(keys)
        files[rel] = doc


def build(root):
    files = {}
    register(root, files, SPECS)
    ref = fx.dc.read_json(root / f"{MAP}/ability/134287011.json")
    template, = [n for n in actions(ref, ATTACH) if n["args_list"][0]["args_list"] == [fx.CAST]]
    for i, k in enumerate(SKILLS):
        rel = f"{MAP}/ability/{k}.json"
        files[rel] = skill(fx.dc.read_json(root / rel), i, template)
    return files


def verify(root):
    fx.verify_packages(root, SPECS)
    for offset, rel in zip((0, 10), FOLDERS):
        tree = folder_info((root / rel).read_bytes())
        folder, = [f[2] for f in tree["f"] if f[3] == "伙伴技能"]
        require(all(tree["d"][key+offset][0] == folder for key in SPECS), rel)
    for rel in CLOUD:
        ids = fx.dc.read_json(root / rel)["editor_effect"]["items"]
        require(all(ids.count(k) == 1 for k in SPECS), rel)
        require(all(ids.count(k) == 1 for k in WATER_LIFE), rel)
    for key, (_, title, lifetime, budget) in SPECS.items():
        info, raw = fx.inspect_effect(root, key, False)
        require(info["name"] == "孙策_"+title, title)
        entity = ET.fromstring(raw).find("Entity")
        require(entity.findtext("Property/FollowEntity") == ("false" if key in (*MOTIONS, JET)
                                                             else "true"), "follow")
        count = 0
        for i, emitter in enumerate(entity.find("Emitters")):
            require(int(emitter.get("index")) == i and emitter.findtext("Root/Entity/Enable") == "true", title)
            source = emitter.find(".//Entity[@type='TwParticleElementSource']")
            life = emitter.find(".//Entity[@type='ParticleElementInitLife']")
            end = float(source.findtext("EmissionDelay"))+fx.WINDOW+float(life.findtext(".//MaxValue"))
            cap = int(emitter.findtext(".//MaxParticles"))
            require(0 < int(source.findtext("EmissionBurst")) <= cap and end < lifetime, title)
            count += cap
        require(count == budget, title)
    expected = [[CAST, CAST, SLASH], [RUSH, FOAM, FOAM, FOAM], [WATER_RUSH, WALL, WATER_HIT, WATER_HIT],
                [ARMOR], [CROSS, JET], [RETURN]]
    for i, k in enumerate(SKILLS):
        doc = fx.dc.read_json(root / f"{MAP}/ability/{k}.json")
        elements = [n["element_id"] for _, n in walk(doc) if "element_id" in n]
        require(len(elements) == len(set(elements)), "duplicate element")
        require(all(t["valid"] for t in doc["trigger_dict"].values()), "invalid trigger")
        if not i % 2:
            require(motion_arg(doc)["args_list"] == [MOTIONS[(SLASH, WALL, CROSS)[i//2]]], "motion")
        used = []
        for _, n in walk(doc):
            kind = n.get("action_type")
            if kind not in (POINT, ATTACH) or not n["enable"]:
                continue
            key = n["args_list"][0]["args_list"][0]
            used.append(key)
            life, auto = (3, 4) if kind == POINT else (1, 3)
            require(all(n["op_arg_enable"][x] for x in (life, auto, 7, 8, 9)), "inactive option")
            duration = WATER_LIFE[key] if key in WATER_LIFE else SPECS[key][2]
            require(n["op_arg"][life]["args_list"] == [duration] and
                    n["op_arg"][auto]["args_list"] == [True], "cleanup")
            if kind == ATTACH:
                socket = ("hand1" if len(used) == 1 else "hand2") if key == CAST else "chest"
                require(n["args_list"][2]["args_list"] == [socket] and n["op_arg_enable"][11], "socket")
        require(used == expected[i], f"{k}: {used}")
