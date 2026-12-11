"""Package the study and verify the video and archive against the saved files."""
import hashlib
import json
import re
import struct
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]


def atoms(data, start=0, end=None):
    end = len(data) if end is None else end
    while start + 8 <= end:
        size, name = struct.unpack_from(">I4s", data, start)
        header = 8
        if size == 1:
            size = struct.unpack_from(">Q", data, start + 8)[0]
            header = 16
        if size == 0:
            size = end - start
        if size < header or start + size > end:
            raise ValueError(f"Invalid MP4 atom: {name!r}")
        yield name, start + header, start + size
        start += size


def children(data, bounds=None):
    return {name: (start, end) for name, start, end in atoms(data, *(bounds or ()))}


def video_report(path):
    data = path.read_bytes()
    top = children(data)
    track = children(data, children(data, top[b"moov"])[b"trak"])
    media = children(data, track[b"mdia"])
    header = media[b"mdhd"][0]
    if data[header] == 1:
        scale, duration = struct.unpack_from(">IQ", data, header + 20)
    else:
        scale, duration = struct.unpack_from(">II", data, header + 12)
    samples = children(data, children(data, media[b"minf"])[b"stbl"])
    codec = data[samples[b"stsd"][0] + 12:samples[b"stsd"][0] + 16]
    assert codec == b"avc1", codec
    offset = samples[b"stsz"][0]
    frames = struct.unpack_from(">I", data, offset + 8)[0]
    assert frames == 70 and abs(frames / (duration / scale) - 24) < .01
    assert top[b"mdat"][1] > top[b"mdat"][0]
    return {"file": str(path.relative_to(ROOT).as_posix()), "codec": "H.264",
            "frames": frames, "fps": 24, "seconds": duration / scale, "bytes": len(data)}


links = re.findall(r'(?:href|src|poster)="([^"]+)"', (ROOT / "index.html").read_text(encoding="utf-8"))
assert all((ROOT / link).is_file() for link in links)
clip = video_report(ROOT / "renders/expression_preview.mp4")
files = [ROOT / name for name in (
    "README.md", "index.html", "work_state.md", "asset_inventory.json", "expression_targets.json",
    "validation_cycles.json", "validation_realtime.json", "expressions_cycles.blend",
    "expressions_realtime.blend", "blendshapeTest.fbx", "checkpoints/face_probe.json")]
for pattern in ("source/*.py", "references/*.jpg", "renders/*.png", "renders/*.mp4",
                "checkpoints/pose_review_v1/*.png", "research/*.html", "research/*.svg"):
    files.extend(sorted(ROOT.glob(pattern)))
expected = {}
archive = ROOT / "blendShapeTest_delivery.zip"
with ZipFile(archive, "w", compression=ZIP_DEFLATED, compresslevel=2) as bundle:
    for path in files:
        name = "blendShapeTest/" + path.relative_to(ROOT).as_posix()
        with path.open("rb") as stream:
            expected[name] = hashlib.file_digest(stream, "sha256").hexdigest()
        bundle.write(path, name)
with ZipFile(archive) as bundle:
    assert set(bundle.namelist()) == set(expected)
    for name, sha in expected.items():
        with bundle.open(name) as stream:
            assert hashlib.file_digest(stream, "sha256").hexdigest() == sha, name
for tag in ("cycles", "realtime"):
    report = json.loads((ROOT / f"validation_{tag}.json").read_text(encoding="utf-8"))
    assert expected[f"blendShapeTest/{report['file']}"] == report["sha256"]
result = {"archive": archive.name, "verified_entries": len(expected),
          "video": clip, "html_local_links_checked": len(links)}
(ROOT / "delivery_check.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
print(json.dumps(result), flush=True)
