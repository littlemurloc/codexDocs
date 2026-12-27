"""Build only the first chapter's Y3 sound resources. Never install or edit gameplay.

Run from the workspace with Python 3.11+, numpy and FFmpeg (libmp3lame).
The output directory may also contain another publisher's unrelated files.
"""

import ast
import base64
import csv
import hashlib
import io
import json
import re
import shutil
import subprocess
import uuid
import wave
from contextlib import contextmanager
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
PROJECT = Path("D:/littl/testTempFile/ProjectMonster02")
SOURCE = ROOT / "exports/sanguo-audio-full"
OUTPUT = ROOT / "tmp/audio-deploy"
INDEX = "editor_table/ressound.json"
FOLDERS = ("custom/folder_info/custom_sound_folder_info.py",
           "custom/folder_info/custom_res_sound_folder_info.py")
DEPENDENCIES = tuple(f"maps/{m}/cloudresdependence.json" for m in ("EntryMap", "map3"))
SHARED = (INDEX, *FOLDERS, *DEPENDENCIES)
FOLDER = "Sanguo_Ch01"
FOLDER_ID = base64.b64encode(uuid.uuid5(uuid.NAMESPACE_URL, FOLDER).bytes).decode().rstrip("=")
ROOT_NAME = "code_explorer_custom_root_folder_name"

# Never derive IDs from CSV order. The three reserved calls have no files or IDs.
CODES = [f"M{i:02}" for i in range(1, 6)] + ["J01", "J02"] + [
    f"S{i:02}" for i in range(1, 143) if i not in (98, 99, 100)
]
IDS = {code: 134300000 + i for i, code in enumerate(CODES)}


def read_catalog(source):
    rows = {}
    with (source / "音频索引.csv").open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            code = row["编号"]
            directory = "se" if code.startswith("S") else "music"
            if code not in IDS or code in rows or row["文件"] != f"{directory}/{code}.wav":
                raise ValueError(f"Unexpected/duplicate code or path: {row}")
            if not re.fullmatch(r"[\w-]+", row["名称"]):
                raise ValueError(f"Invalid resource name: {row}")
            rows[code] = row
    if missing := IDS.keys() - rows.keys():
        raise ValueError(f"Missing audio: {sorted(missing)}")
    return rows


def check_wave(data, row):
    with wave.open(io.BytesIO(data)) as wav:
        frames = wav.getnframes()
        if (wav.getframerate(), wav.getnchannels(), wav.getsampwidth()) != (48000, 2, 2):
            raise ValueError(f"Expected 48 kHz stereo PCM16: {row['文件']}")
        pcm = wav.readframes(frames)
    if not frames or len(pcm) != frames * 4 or not abs(frames / 48000 - float(row["时长秒"])) <= 0.0001:
        raise ValueError(f"Truncated or incorrect duration: {row['文件']}")
    samples = np.frombuffer(pcm, dtype="<i2")
    peak = max(-int(samples.min()), int(samples.max()))
    if not peak or not abs(20 * np.log10(peak / 32768) - float(row["峰值dBFS"])) <= 0.02:
        raise ValueError(f"Silent or incorrect peak: {row['文件']}")
    return frames


def encode_music(data, frames, dest):
    ffmpeg = shutil.which("ffmpeg") or shutil.which("static_ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg with libmp3lame is required for the five long tracks")
    cmd = [ffmpeg, "-nostdin", "-v", "error", "-xerror"]
    # A seekable file lets the encoder write gapless delay/padding metadata.
    subprocess.run([*cmd, "-i", "pipe:0", "-map_metadata", "-1", "-c:a", "libmp3lame",
                    "-b:a", "256k", "-write_xing", "1", "-n", str(dest)], input=data, check=True)
    pcm = subprocess.check_output([*cmd, "-i", str(dest), "-f", "s16le", "pipe:1"])
    if len(pcm) != frames * 4 or not any(pcm):
        raise ValueError(f"MP3 decode length or silence: {dest.name}")
    return dest.read_bytes()


def y3_json(doc, *, meta=False, crlf=True):
    text = json.dumps(doc, indent=4, sort_keys=True, separators=("," if meta else ", ", ": "))
    return (text.replace("\n", "\r\n") if crlf else text).encode()


def add_folder(raw, key_type):
    # Only parse the literal, never import Python from a target project.
    prefix, sep, literal = raw.decode().partition("data = ")
    info = ast.literal_eval(literal)
    root, *children = info["f"]
    if root != ("", 0, 2147483647, ROOT_NAME):
        raise ValueError("Unknown Y3 folder root")
    if any(fid == FOLDER_ID or name == FOLDER for _, _, fid, name in children):
        raise ValueError(f"Existing folder: {FOLDER}")
    parent = f"/{root[2]}"
    used = [i for path, i, _, _ in children if path == parent]
    used.extend(i for fid, i in info["d"].values() if fid == root[2])
    info["f"].append((parent, max(used, default=-1) + 1, FOLDER_ID, FOLDER))
    if set(map(int, info["d"])).intersection(IDS.values()):
        raise ValueError("Occupied ID in sound folder")
    info["d"].update({key_type(key): (FOLDER_ID, i) for i, key in enumerate(IDS.values())})
    return (prefix + sep + repr(info)).encode()


def check_ids(project, ids=IDS):
    reserved = set(ids.values())
    for base in [project / "editor_table", *project.glob("maps/*/editor_table"), project / "custom/sound"]:
        for f in base.rglob("*"):
            if f.stem.isdecimal() and int(f.stem) in reserved:
                raise ValueError(f"Occupied ID: {f}")
    for f in (project / "custom/OriginalRes/sound").rglob("meta.json"):
        if int(json.loads(f.read_bytes())["id"]) in reserved:
            raise ValueError(f"Occupied package ID: {f}")
    for f in project.glob("maps/*/cloudresdependence.json"):
        sounds = json.loads(f.read_bytes())["editor_sound"]["items"]
        if reserved.intersection(map(int, sounds)):
            raise ValueError(f"Occupied dependency: {f}")


def build(project, source, scratch):
    rows = read_catalog(source)
    check_ids(project)
    originals = {path: (project / path).read_bytes() for path in SHARED}
    index = json.loads(originals[INDEX])
    if set(map(int, index)).intersection(IDS.values()):
        raise ValueError("Occupied ID in ressound")
    files = {path: add_folder(originals[path], kind) for path, kind in zip(FOLDERS, (int, str))}
    for path in DEPENDENCIES:
        doc = json.loads(originals[path])
        sounds = doc["editor_sound"]
        if sounds["__tuple__"] is not True or set(sounds["items"]).intersection(IDS.values()):
            raise ValueError(f"Unexpected dependencies: {path}")
        sounds["items"].extend(IDS.values())
        sounds["items"].sort()
        files[path] = y3_json(doc)

    for code, key in IDS.items():
        row = rows[code]
        src = source / row["文件"]
        data = src.read_bytes()
        frames = check_wave(data, row)
        fmt = "mp3" if code.startswith("M") else "wav"
        if fmt == "mp3":
            data = encode_music(data, frames, scratch / f"{code}.mp3")
        name = f"{code}_{row['名称']}"
        filename = f"{name}.{fmt}"
        package = f"custom/OriginalRes/sound/{FOLDER}/{name}.package"
        files[f"custom/sound/{key}.{fmt}"] = files[f"{package}/{filename}"] = data
        files[f"{package}/meta.json"] = y3_json(dict(
            id=key, md5_file_list=[filename], modification_time=2 * src.stat().st_mtime,
            ori_res_type="ori", res_type="sound", source_path=filename, version=1,
        ), meta=True)
        common = dict(Format=fmt, SoundPath=str(key), describe="", name=name)
        index[str(key)] = dict(common, key=str(key), default_editor_id=key, uid=f"res_sound_{key}")
        files[f"editor_table/editorsound/{key}.json"] = y3_json(dict(
            common, IsCustom=True, custom_editor_type="custom_editor_sound",
            import_export_folder_info=f"/{ROOT_NAME}/{FOLDER}", key=key, uid=key,
            md5=hashlib.md5(data).hexdigest(), res_name=filename, res_type="editor_sound",
            source="code_Source_Import", sub_type="sound", version=1,
        ))
    files[INDEX] = y3_json(index, crlf=False)
    before = dict.fromkeys(files)
    for path in files:
        target = project / path
        if path in originals:
            if target.read_bytes() != originals[path]:
                raise ValueError(f"Project changed while building: {path}")
            before[path] = hashlib.sha256(originals[path]).hexdigest()
        elif target.exists():
            raise FileExistsError(target)
    return files, before


@contextmanager
def scratch_directory(parent):
    # Inherit workspace ACLs. On Windows, tempfile's private ACL can exclude the sandbox.
    parent = parent.resolve()
    if not parent.is_relative_to(ROOT):
        raise ValueError("Scratch directory must stay in the workspace")
    scratch = parent / f"audio-build-{uuid.uuid4().hex}"
    scratch.mkdir(parents=True)
    try:
        yield scratch
    finally:
        if scratch.resolve() == scratch:
            shutil.rmtree(scratch)


def stage(project=PROJECT, source=SOURCE, output=OUTPUT):
    output = output.resolve()
    if not output.is_relative_to(ROOT) or any(output.is_relative_to(p.resolve()) for p in (project, source)):
        raise ValueError("Output must be in the workspace, outside project and source")
    with scratch_directory(output) as scratch:
        files, before = build(project, source, scratch)
    targets = {output / "stage" / path: data for path, data in files.items()}
    for filename, doc in (("ids.json", IDS), ("assets_before.json", before)):
        targets[output / filename] = (json.dumps(doc, indent=2) + "\n").encode()
    pending = {}
    for dest, data in targets.items():
        if dest.resolve() != dest:
            raise ValueError(f"Redirected output path: {dest}")
        if dest.exists():
            if dest.read_bytes() != data:
                raise FileExistsError(f"Different candidate already exists: {dest}")
        else:
            pending[dest] = data
    for dest, data in pending.items():
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("xb") as out:
            out.write(data)
    size = sum(len(data) for path, data in files.items() if path.startswith("custom/sound/"))
    print(f"{len(IDS)} sounds, {size:,} runtime bytes, {len(files)} staged files in {output}")


if __name__ == "__main__":
    stage()
