"""Reusable particle authoring routines and read-only release checks for Diaochan."""
import hashlib
import io
import json
import math
import time
import uuid
import xml.etree.ElementTree as ET
from copy import deepcopy
from zipfile import ZipFile, ZIP_DEFLATED

import y3_diaochan as dc
from y3_diaochan_fx import build_silk, inspect_effect
from y3_hero_repair_p1_shared import walk

REPO = "custom/CustomImportRepo.local"
WIND, HALO = 134231434, 134268537
SILK, CAST, PIN, GUARD, DANCE, BREAK, RIPPLE = range(134287031, 134287038)
SOURCES = {
    SILK: (dc.RED_LINE, "离心双丝"),
    CAST: (WIND, "拂袖起势"),
    PIN: (WIND, "绯花点印"),
    GUARD: (HALO, "闭月护环"),
    DANCE: (WIND, "倾城花舞"),
    BREAK: (WIND, "断弦迸金"),
    RIPPLE: (HALO, "倾城涟漪"),
}
RED, ROSE, GOLD = (1, .016, .075), (1, .085, .37), (1, .57, .095)
INDEX = REPO + "/resource.repository"


def require(ok, message):
    if not ok:
        raise ValueError(message)


ATTACHED = (CAST, PIN, BREAK)
WIDTHS = {"Silk_Red": .28, "Silk_Gold": .10}
# Same finite emission window as the local attack-down effect's lizi_3 sprite.
RATE, WINDOW = 80.0, .100000001


def fields(entity, **values):
    for key, value in values.items():
        target = entity.find(".//" + key)
        require(target is not None, f"missing {key}")
        target.text = str(value)


def curve(part, times, values):
    nodes = part.find(".//Nodes")
    require(len(times) == len(nodes) == len(values), "unexpected keyframes")
    for node, t, value in zip(nodes, times, values):
        fields(node, Time=t, Value=value)


def effect_xml(key, raw, *, compose=None, follow=None):
    """Keep each source's material and texture references with its emitters."""
    root = ET.fromstring(build_silk(raw) if key == SILK else raw)
    events = root.find("Entity/Property/Events")
    events[:] = []
    events.set("count", "0")
    emitters = root.find("Entity/Emitters")
    if key == SILK:
        # The first particle must also be visible during short caster-to-target casts.
        for element in emitters:
            fields(element.find(".//Entity[@type='TwParticleElementSource']"), EmissionBurst=1)
            width = WIDTHS[element.findtext("Root/Entity/Name")]
            fields(element.find(".//Entity[@type='ParticleElementInitSize']"), MinValue=width, MaxValue=width)
            fields(element.find(".//Entity[@type='ParticleElementProperty']"), DepthTest="false")
        return ET.tostring(root, encoding="utf-8", xml_declaration=True)

    if follow is not None or key in ATTACHED:
        root.find("Entity/Property/FollowEntity").text = "false" if follow is False else "true"
    templates = {e.findtext("Root/Entity/Name"): e for e in emitters}
    emitters[:] = []
    def layer(template, name, life, count, delay=0):
        el = deepcopy(templates[template])
        el.set("index", str(len(emitters)))
        emitters.append(el)
        entity = el.find("Root/Entity")
        entity.find("Name").text = name
        parts = {n.get("type").replace("ParticleElement", ""): n
                 for n in entity.findall("Elements/Element/Root/Entity")}
        fields(parts["TwSource"], EmissionBurst=count, EmissionRate=RATE,
               EmissionDuration=WINDOW, EmissionDelay=delay)
        fields(parts["Property"], MaxParticles=count, LODGroup="Low", Local="true")
        fields(parts["InitLife"], MinValue=life, MaxValue=life)
        return parts

    def ring(name, rgb, start, end, life, delay, spin):
        parts = layer("ring01", name, life, 1, delay)
        fields(parts["InitRotationRate"], MinValue=spin, MaxValue=spin)
        fields(parts["TypeDataSprite"], Scale="(1, 1)")
        curve(parts["SizeByLife"], [0, 1], [start, end])
        curve(parts["ColorByLife"], [0, .12, .46, 1],
              [(*rgb, .25), (*rgb, 1), (*rgb, .82), (*rgb, 0)])
        return parts

    def blade(parts, angle, crescent=False):
        # The native Y-facing sprite is an ordered convex patch (x,y,u,v).
        # Crop the upper arc for moons; taper a complete ring into a radial petal.
        fields(parts["InitRotation"], MinValue=angle, MaxValue=angle)
        patch = parts["TypeDataSprite"].find("Patch")
        require(len(patch) == 8, "unexpected ring sprite")
        if crescent:
            shape = [(-.35, 1), (.35, 1), (.77, .79), (.96, .5),
                     (1, .28), (-1, .28), (-.96, .5), (-.77, .79)]
            for node, (x, y) in zip(patch, shape):
                node.text = str((x, y, (x+1)/2, (1-y)/2))
        else:
            shape = [(0, 1), (.22, .81), (.28, .6), (.19, .34),
                     (0, .09), (-.19, .34), (-.28, .6), (-.22, .81)]
            for i, (node, (x, y)) in enumerate(zip(patch, shape)):
                theta = math.tau*i/8
                node.text = str((x, y, round(.5+.5*math.sin(theta), 5),
                                 round(.5-.5*math.cos(theta), 5)))

    def petals(name, count, radius, size, color, life, spin, delay=0, center=(0, .4, 0)):
        parts = layer("feather01", name, life, count, delay)
        fields(parts["TwOrbitor"], AugularSpeed=spin)
        fields(parts["InitPosition"], Center=center, MinRadius=radius*.64, MaxRadius=radius)
        fields(parts["InitSize"], MinValue=size*.8, MaxValue=size)
        fields(parts["InitRotationRate"], MinValue=-4, MaxValue=4)
        curve(parts["SizeByLife"], [0, 1], [.55, .18])
        curve(parts["ColorByLife"], [0, 1], [(*color, 1), (*ROSE, .7)])
        curve(parts["AlphaByLife"], [0, .09, .19, .6, 1], [.32, .95, 1, .74, 0])

    def flare(count, life):
        parts = layer("spark3", "GoldenPollen", life, count)
        fields(parts["InitVelocity"], MinValue="(0, 1, 0)", MaxValue="(0, 4, 0)")
        fields(parts["InitSize"], MinValue=.7, MaxValue=1.1)

    if compose is not None:
        compose(key, layer, ring, blade)
    elif key == GUARD:
        ring("MoonEdge", GOLD, 3.35, 3.5, 1.32, 0, .65)
        for i in range(2):
            moon = ring(f"Crescent{i}", (1, .78, .34), 3.1, 1.12, 1.05, .03, -2.75)
            blade(moon, math.pi*i, crescent=True)
        for i in range(5):
            petal = ring(f"Gather{i}", ROSE, 2.84, .38, .78, .08+.042*i, 1.15)
            blade(petal, math.tau*i/5)
        ring("MoonSeal", GOLD, 1.15, .56, .54, .75, -.9)
    elif key == RIPPLE:
        ring("BloomEdge", RED, 3.35, 3.5, 1.10, 0, -1.2)
        for i in range(6):
            petal = ring(f"BloomPetal{i}", ROSE if i%2 else RED, .68, 3.35,
                         .86, .035*i, -.64)
            blade(petal, math.tau*i/6)
        ring("BloomWave", GOLD, .45, 3.45, .54, .04, 2.2)
        ring("AfterWave", (1, .36, .13), 1.15, 3.38, .64, .43, -1.4)
    elif key == CAST:
        petals("Sleeve", 6, .42, 1.45, ROSE, .62, 5.5, center=(.78, .64, 0))
        petals("SilkFlakes", 4, .26, 1.15, GOLD, .52, -5, center=(-.76, .85, 0))
        flare(4, .36)
    elif key == PIN:
        petals("Knot", 4, .62, 1.32, RED, .55, -4.8)
        flare(3, .36)
    elif key == BREAK:
        # Six short, velocity-facing shards share the old 16-particle cap per endpoint.
        for i in range(6):
            shard = layer("spark3", f"Snap{i}", .34, 1)
            angle = math.tau*i/6 + .18
            velocity = (round(5.2*math.cos(angle), 4), 1.2, round(5.2*math.sin(angle), 4))
            fields(shard["InitVelocity"], MinValue=velocity, MaxValue=velocity)
            fields(shard["InitPosition"], Center=(0, 0, 0), MinRadius=0, MaxRadius=.08)
            fields(shard["InitSize"], MinValue=1.25, MaxValue=1.25)
            curve(shard["ColorByLife"], [0, .08, .25, .62, 1],
                  [(1, .75, .25, .8), (1, .94, .64, 1), (*GOLD, 1), (*RED, .62), (*RED, 0)])
        petals("Sever", 7, 1.38, 1.55, GOLD, .67, -6, .07)
        flare(3, .45)
    elif key == DANCE:
        # Six separate origins keep the flower readable even on a crowded back line.
        for i in range(6):
            angle = math.tau*i/6
            center = (round(1.95*math.cos(angle), 4), .35, round(1.95*math.sin(angle), 4))
            petals(f"Corolla{i}", 3, .32, 1.68, ROSE if i%2 else RED, 1.14, 1.6, .035*i, center)
        petals("InnerWhorl", 10, 1.18, 1.58, GOLD, .96, -3.8)
        flare(6, .58)
    else:
        raise ValueError(key)
    emitters.set("count", str(len(emitters)))
    ET.indent(root, space="\t")
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def package(project, key, source, title, files, *, namespace="Diaochan", hero="貂蝉", build=effect_xml):
    """Assign a fresh effect/model pair, sharing only the immutable source material."""
    model = key + 10
    guid = str(uuid.uuid5(uuid.NAMESPACE_URL, f"Codex{namespace}/Effect/{key}/v2"))
    info, original = inspect_effect(project, source, key == SILK)
    data = build(key, original)
    item = ET.parse(project / (info["runtime"] + ".meta")).getroot()
    require(item.findtext("GUID") == info["guid"], "unexpected effect record")
    require(not list(ET.fromstring(data).iter("MeshPath")), "unexpected particle mesh")
    meshes = {e.text for e in ET.fromstring(original).iter("MeshPath")}
    for ref in item.findall("Deps"):
        if ref.text in meshes:
            item.remove(ref)
    name = f"{namespace}_{key}"
    fields(item, GUID=guid, Name=name)
    record = ET.tostring(item, encoding="utf-8")
    path = "Effect/" + guid[:2] + "/{" + guid + "}/resource"
    files[f"{REPO}/{path}"] = data
    files[f"{REPO}/{path}.meta"] = record
    archive, = (project / "custom/OriginalRes/effect").rglob(f"editor_effect{source}.zip")
    target = hero + "_" + title
    directory = f"custom/OriginalRes/effect/伙伴技能/{target}.package"
    filename = f"editor_effect{key}.zip"
    meta = dc.read_json(archive.with_name("meta.json"))
    meta.update(id=key, md5_file_list=[filename], source_path=filename, modification_time=2*time.time())
    files[f"{directory}/meta.json"] = meta
    out = io.BytesIO()
    with ZipFile(archive) as src, ZipFile(out, "w", ZIP_DEFLATED) as dest:
        desc = json.loads(src.read("describe.json"))
        group = desc.pop(str(source))
        desc[str(key)] = group
        desc["import_export_folder_info"] = "/code_explorer_custom_root_folder_name/伙伴技能"
        attrs = dict(key=key, name=target, model_id=model, uid=f"editor_effect_{key}",
                     md5=hashlib.md5(data).hexdigest(), describe=title)
        binding = dict(name=name, model_id=model, effect_path=item.findtext("Package") + "/" + name)
        old_model = group["model"]["model_id"]
        group["editor_effect"].update(attrs)
        deps = group["editor_effect"]["deps_info"]["deps"]
        deps[:] = [entry for entry in deps if entry[0] != "editor_model"]
        group["model"].update(binding)
        for kind, old, new, updates in (
            ("editoreffect", source, key, attrs),
            ("model", old_model, model, binding),
            ("reseffect", old_model, model, dict(key=model, default_editor_id=key, name=target,
                                                describe=title, uid=f"res_effect{model}")),
        ):
            doc = dc.read_json(project / f"editor_table/{kind}/{old}.json")
            doc.update(updates)
            if kind == "editoreffect":
                deps = doc["deps_info"]["deps"]
                deps[:] = [entry for entry in deps if entry["items"][0] != "editor_model"]
            files[f"editor_table/{kind}/{new}.json"] = doc
        repo = ET.fromstring(src.read("repo/resource.repository"))
        items = repo.find("Items")
        previous, = [el for el in items if el.findtext("GUID") == info["guid"]]
        items.remove(previous)
        items.append(item)
        for entry in src.namelist():
            if not entry.startswith("repo/Effect/") and entry not in ("describe.json", "repo/resource.repository"):
                dest.writestr(entry, src.read(entry))
        dest.writestr("describe.json", json.dumps(desc, indent=4))
        dest.writestr("repo/resource.repository", ET.tostring(repo, encoding="utf-8", xml_declaration=True))
        dest.writestr("repo/" + path, data)
        dest.writestr("repo/" + path + ".meta", record)
    files[f"{directory}/{filename}"] = out.getvalue()
    return record


def verify_packages(root, sources):
    import collections
    records = ET.parse(root / INDEX).find("Items")
    guids = collections.Counter(el.findtext("GUID") for el in records)
    paths = collections.Counter((el.findtext("Package"), el.findtext("Name")) for el in records)
    for key in sources:
        info, xml = inspect_effect(root, key, key == SILK)
        if key != SILK:
            require(dc.read_json(root / f"editor_table/editoreffect/{key}.json")["md5"] ==
                    hashlib.md5(xml).hexdigest(), "sprite digest")
            for emitter in ET.fromstring(xml).find("Entity/Emitters"):
                src = emitter.find(".//Entity[@type='TwParticleElementSource']")
                require(float(src.findtext("EmissionRate")) == RATE and
                        float(src.findtext("EmissionDuration")) == WINDOW, "inactive sprite source")
        require(guids[info["guid"]] == 1, "particle GUID")
        record, = [el for el in records if el.findtext("GUID") == info["guid"]]
        pair = (record.findtext("Package"), record.findtext("Name"))
        require(paths[pair] == 1 and all(guids[n.text] == 1 for n in record.findall("Deps")), "material")
        model = dc.read_json(root / f"editor_table/model/{key+10}.json")
        require(model["effect_path"] == "/".join(pair), "runtime path")
        require(dc.read_json(root / f"editor_table/editoreffect/{key}.json")["model_id"] == key+10, "model")
        require(dc.read_json(root / f"editor_table/reseffect/{key+10}.json")["default_editor_id"] == key, "alias")
        for node in ET.fromstring(xml).iter():
            if "count" in node.attrib and node.get("ordered") == "true":
                require(len(node) == int(node.get("count")), f"array size: {key}/{node.tag}")


def verify(root):
    verify_packages(root, SOURCES)
    seen, used = set(), set()
    for key in (*dc.SKILLS[::2], dc.THREAD):
        folder = "modifier" if key == dc.THREAD else "ability"
        doc = dc.read_json(root / dc.MAP / f"{folder}/{key}.json")
        require(all(t["valid"] for t in doc["trigger_dict"].values()), "invalid trigger")
        for _, n in walk(doc):
            if "element_id" in n:
                require(n["element_id"] not in seen, "duplicate element")
                seen.add(n["element_id"])
            if n.get("arg_type") in (100066, 100191) and n.get("sub_type") == 1:
                used.add(n["args_list"][0])
    require(set(SOURCES) <= used and dc.IMPACT not in used, "unbound effect")
    for level in ("EntryMap", "map3"):
        deps = dc.read_json(root / f"maps/{level}/cloudresdependence.json")
        require(used <= set(deps["editor_effect"]["items"]), f"missing dependencies: {level}")
