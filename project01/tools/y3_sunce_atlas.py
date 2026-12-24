"""Upgrade Sun Ce's three V2 point effects, preserving their IDs and cast events."""
import hashlib
import io
import json
import struct
import time
import uuid
from copy import deepcopy
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image

import y3_sunce_vfx as v
from y3_diaochan_show import REPO, INDEX, fields, require, curve

PNG = Path(__file__).resolve().parents[1] / "assets/art/characters/sunce/sunce-tide-atlas.png"
ICON = 134288051
PATH = f"ui/{ICON}"
SOURCE_TEXTURE = "ce0d9817-82fa-41f1-8996-bd4bfa4196d2"
SOURCE_MAT = "d40b4529-6945-49b9-992e-71a09e7df18e"
ATLAS = str(uuid.uuid5(uuid.NAMESPACE_URL, f"CodexSunCe/Texture/{ICON}"))
PARAM = dict(HDRScale="1.15", BloomScale="0.55", Soft="false",
             ModulateColor="(1, 1, 1, 1)", DiffuseTexture=ATLAS)
ICON_DIRS = ("custom/folder_info/custom_icon_folder_info.py",
             "custom/folder_info/custom_res_icon_folder_info.py")


def location(kind, guid):
    return f"{REPO}/{kind}/{guid[:2]}/{{{guid}}}"


def serialize(node):
    return ET.tostring(node, encoding="utf-8", xml_declaration=True)


def packed_texture(root, png=PNG):
    # Preserve the original RGBA pixels. ZZZ4 accepts a literal-only LZ4 block.
    with Image.open(png) as src:
        require(src.mode == "RGBA" and src.size == (1254, 1254), "atlas format")
        w, h = src.size
        rgba = src.tobytes()
    header = bytearray((root/location("Texture", SOURCE_TEXTURE)/"texture").read_bytes()[:56])
    require(header[:8] == bytes.fromhex("0202020101030100"), "wrong texture template")
    runs, tail = divmod(len(rgba)-15, 255)
    body = b"ZZZ4"+struct.pack("<I", len(rgba))+b"\xf0"+b"\xff"*runs+bytes([tail])+rgba
    struct.pack_into("<HH", header, 12, w, h)
    struct.pack_into("<I", header, 32, len(body)+24)
    struct.pack_into("<IHHHHI", header, 40, len(body)+16, w, h, 0, w*4, len(rgba))
    return bytes(header)+body


def compose(key, layer, ring, blade):
    def stamp(name, cell, height, stretch, start, end, delay, life, *,
              flip=False, ground=False, anchor=0, opacity=1):
        p = ring(name, (1, 1, 1), start, end, life, delay, 0)
        fields(p["InitRotation"], MinValue=0, MaxValue=0)
        prop, sprite = p["Property"], p["TypeDataSprite"]
        fields(prop, Translation=(0, height, 0), DepthTest="false")
        for k, value in PARAM.items():
            prop.find(f".//Item[@key='{k}']").text = value
        fields(sprite, Facing="Y" if ground else "Camera", Scale=stretch)
        patch = sprite.find("Patch")
        del patch[4:]
        patch.set("count", "4")
        # Inset the UV rectangle. Mirroring the second cut keeps the X readable.
        row, col = divmod(cell, 2)
        u0, u1 = col*.5+.002, col*.5+.498
        t, b = row*.5+.002, row*.5+.498
        if flip:
            u0, u1 = u1, u0
        corners = [(-1, 1, u0, t), (1, 1, u1, t), (1, -1, u1, b), (-1, -1, u0, b)]
        for node, (x, y, u, w) in zip(patch, corners):
            # The lane grows along local +Z (top of a Y-facing patch).
            node.text = str((-y, x+anchor, u, w) if ground else (x, y, u, w))
        curve(p["ColorByLife"], [0, .1, .55, 1],
              [(1, 1, 1, a*opacity) for a in (.35, 1, .9, 0)])

    if key == v.SLASH:
        for i in range(2):
            delay = .055+.105*i
            stamp(f"Cut{i}", 0, 1.18, (1, 1), .54, 1.57, delay, .43, flip=bool(i))
            stamp(f"Edge{i}", 0, 1.18, (1, 1), .69, 1.38, delay+.065, .19,
                  flip=bool(i), opacity=.56)
    elif key == v.WALL:
        stamp("Wake", 1, .13, (1.32, 3.5), .18, 1.22, .02, .78, ground=True, anchor=.55)
        stamp("Breaker", 1, .35, (1.75, 3.5), .24, 1.32, .125, .68, ground=True, anchor=.55)
        stamp("Foam", 1, .62, (1.48, 3.35), .32, 1.35, .245, .54,
              ground=True, anchor=.55, opacity=.75)
    elif key == v.CROSS:
        ring("DrawIn", v.GOLD, 1.56, .24, .31, 0, -2)
        ring("Shock", v.GOLD, .28, 2.85, .49, .32, 1.6)
        stamp("Split", 3, 1.25, (1.4, 1), .42, 2.18, .25, .76)
        stamp("Tiger", 2, 2.69, (1, 1), .83, 1.65, .32, .74)
    else:
        raise ValueError(key)


def material(root, effect, guid, key):
    """Match each submaterial name and shader inputs to its particle emitter."""
    src = root/location("Material", SOURCE_MAT)
    doc = ET.parse(src/"resource.xml").getroot()
    layers = doc.find(".//Layers")
    template, = [l for l in layers if l.findtext("LayerName") == "ring01_submat"]
    layers[:] = []
    deps = set()
    for emitter in ET.fromstring(effect).find("Entity/Emitters"):
        layer = deepcopy(template)
        layer.set("index", str(len(layers)))
        fields(layer, LayerName=emitter.findtext("Root/Entity/Name")+"_submat")
        props = {n.get("key"): n.text for n in emitter.findall(".//MaterialInfo/*/Item")}
        for param in layer.find("Parameters"):
            fields(param, Value=props[param.findtext("Name")])
        deps.add(props["DiffuseTexture"])
        layers.append(layer)
    layers.set("count", str(len(layers)))
    meta = ET.parse(src/"resource.meta").getroot()
    fields(meta, GUID=guid, Name="SunCe_"+str(key)+"_mat")
    for n in meta.findall("Deps"):
        meta.remove(n)
    for dep in sorted(deps):
        node = ET.Element("Deps")
        node.text = dep
        meta.insert(list(meta).index(meta.find("Name")), node)
    return meta, serialize(doc)


def dump(doc, crlf=False):
    data = json.dumps(doc, indent=4, separators=(", ", ": ")).encode()
    return data.replace(b"\n", b"\r\n") if crlf else data


def register(root, files, now, *, png=PNG, icon_id=ICON, atlas=ATLAS):
    path = f"ui/{icon_id}"
    data = png.read_bytes()
    md5 = hashlib.md5(data).hexdigest()
    item = ET.parse(root/location("Texture", SOURCE_TEXTURE)/"resource.meta").getroot()
    fields(item, GUID=atlas, Name=icon_id, SourcePath=png.as_posix(), MD5=md5, CreationTime=int(now))
    base = location("Texture", atlas)
    files[base+"/texture"] = packed_texture(root, png)
    files[base+"/resource.meta"] = ET.tostring(item)
    src = f"custom/OriginalRes/icon/{png.stem}.package/"
    files[src+png.name] = data
    files[src+"meta.json"] = json.dumps(dict(id=icon_id, md5_file_list=[png.name],
        modification_time=2*now, ori_res_type="ori", res_type="icon", source_path=png.name,
        version=1), indent=4).replace("\n", "\r\n").encode()
    icon = v.fx.dc.read_json(root/"editor_table/editoricon/134287021.json")
    icon.update(key=icon_id, name=png.stem, md5=md5, path=path, res_name=png.name, size="1254X1254",
                uid=str(icon_id), import_export_folder_info="/code_explorer_custom_root_folder_name")
    files[f"editor_table/editoricon/{icon_id}.json"] = dump(icon)
    require(not any((root/k).exists() for k in files), "texture collision")
    for rel in ("editor_table/resicon.json", *v.CLOUD):
        raw = (root/rel).read_bytes()
        doc = json.loads(raw)
        crlf = b"\r\n" in raw
        require(dump(doc, crlf) == raw, rel)
        if rel in v.CLOUD:
            ids = doc["editor_icon"]["items"]
            require(icon_id not in ids, rel)
            ids.append(icon_id)
        else:
            require(path not in doc, rel)
            doc[path] = dict(default_editor_id=icon_id, describe="", key=path, name=png.stem,
                             path=path, uid="res_icon_"+path)
        files[rel] = dump(doc, crlf)
    for key, rel in zip((icon_id, path), ICON_DIRS):
        raw = (root/rel).read_bytes()
        tree = v.folder_info(raw)
        d = tree["d"]
        prefix, body = raw.split(b"data = ", 1)
        require(key not in d and repr(tree).encode() == body.rstrip(), rel)
        folder = 2147483647
        d[key] = (folder, 1+max((n for f, n in d.values() if f == folder), default=-1))
        files[rel] = prefix+b"data = "+repr(tree).encode()+body[len(body.rstrip()):]
    return item


def archive(root, files, key, records, resources, md5):
    path, = (root/"custom/OriginalRes/effect").rglob(f"editor_effect{key}.zip")
    out = io.BytesIO()
    with ZipFile(path) as source, ZipFile(out, "w", ZIP_DEFLATED) as dest:
        desc = json.loads(source.read("describe.json"))
        effect = desc[str(key)]["editor_effect"]
        effect["md5"] = md5
        effect["deps_info"]["deps"].append(["editor_icon", ICON])
        index = ET.fromstring(source.read("repo/resource.repository"))
        index.find("Items")[:] = records
        dest.writestr("describe.json", json.dumps(desc, indent=4))
        dest.writestr("repo/resource.repository", serialize(index))
        for rel in resources:
            dest.writestr("repo/"+rel.removeprefix(REPO+"/"), files[rel])
    files[path.relative_to(root).as_posix()] = out.getvalue()


def build(root, now=None):
    files = {}
    texture = register(root, files, now or time.time())
    original = (root/INDEX).read_bytes()
    extra = [texture]
    raw = v.fx.inspect_effect(root, v.fx.HALO, False)[1]
    for key in v.MOTIONS:
        info, old = v.fx.inspect_effect(root, key, False)
        require(ET.tostring(ET.fromstring(old)) == ET.tostring(ET.fromstring(v.particle(key, raw))),
                f"unexpected v2 particle {key}")
        xml = v.fx.effect_xml(key, raw, compose=compose, follow=False)
        rel = info["runtime"]
        item = ET.parse(root/(rel+".meta")).getroot()
        dep, = item.findall("Deps")
        require(dep.text == SOURCE_MAT and item.findtext("GUID") == info["guid"], rel)
        guid = str(uuid.uuid5(uuid.NAMESPACE_URL, f"CodexSunCe/Material/{key}/tide"))
        dep.text = guid
        mat, mx = material(root, xml, guid, key)
        extra.append(mat)
        base = location("Material", guid)
        require(not (root/base).exists(), base)
        files[base+"/resource.xml"] = mx
        files[base+"/resource.meta"] = ET.tostring(mat)
        files[rel] = xml
        files[rel+".meta"] = ET.tostring(item)
        start = original.rindex(b"<Item>", 0, original.index(f"<GUID>{info['guid']}</GUID>".encode()))
        end = original.index(b"</Item>", start)+7
        record = original[start:end]
        require(record.count(SOURCE_MAT.encode()) == 1, rel)
        original = original[:start]+record.replace(SOURCE_MAT.encode(), guid.encode())+original[end:]
        editor = f"editor_table/editoreffect/{key}.json"
        doc = v.fx.dc.read_json(root/editor)
        doc["md5"] = hashlib.md5(xml).hexdigest()
        doc["deps_info"]["deps"].append({"__tuple__": True, "items": ["editor_icon", ICON]})
        files[editor] = dump(doc)
        resources = [k for k in files if k.startswith((base+"/", rel, location("Texture", ATLAS)+"/"))]
        require(len(resources) == 6, rel)
        archive(root, files, key, [texture, mat, item], resources, doc["md5"])
    require(original.count(b"</Items>") == 1, INDEX)
    for item in extra:
        require(item.findtext("GUID").encode() not in (root/INDEX).read_bytes(), "GUID collision")
    files[INDEX] = original.replace(b"</Items>", b"".join(ET.tostring(n)+b"\n" for n in extra)+b"</Items>")
    return files
