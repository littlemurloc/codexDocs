"""Reopen the finished project, verify evaluated controls and render it as saved."""
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio import ROOT, OUT, still


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify(scene, engine):
    head = scene.objects["Avatar | face and hair"]
    head_keys = head.data.shape_keys.key_blocks
    assert len(head_keys) == 7
    assert scene.frame_start == 1 and scene.frame_end == 70 and scene.render.fps == 24
    assert scene.camera.name == "Front"
    images = [{"name": image.name, "size": list(image.size), "packed": bool(image.packed_file)}
              for image in bpy.data.images if image.source == "FILE" and image.users > 0]
    assert images and all(i["packed"] and i["size"][0] > 0 for i in images)
    channels = [k.name for k in list(head_keys)[1:]]
    basis = np.empty(len(head.data.vertices)*3, np.float32)
    head_keys[0].data.foreach_get("co", basis)
    targets = {}
    for name in channels:
        coordinates = np.empty_like(basis)
        head_keys[name].data.foreach_get("co", coordinates)
        delta = np.linalg.norm((coordinates - basis).reshape(-1, 3), axis=1)
        assert np.isfinite(delta).all() and float(delta.max()) > .005
        targets[name] = {"affected_vertices": int((delta > 1e-5).sum()),
                         "max_displacement_model_units": float(delta.max())}
    samples = {}
    for frame in (1, 8, 12, 19, 33, 43, 45, 47, 51, 55, 66, 70):
        scene.frame_set(frame)
        dg = bpy.context.evaluated_depsgraph_get()
        evaluated = head.evaluated_get(dg)
        weights = dict((k.name, round(k.value, 4)) for k in list(evaluated.data.shape_keys.key_blocks)[1:])
        for name in ("Mouth | Cavity", "Mouth | Upper teeth", "Mouth | Lower teeth",
                     "Tear ribbon L", "Tear ribbon R"):
            keys = scene.objects[name].evaluated_get(dg).data.shape_keys
            for k in list(keys.key_blocks)[1:]:
                source = k.name if k.name != "Cry" else "Cry Mouth"
                assert abs(k.value - weights[source]) < .00011, (frame, name, k.name, k.value)
        samples[frame] = weights
    assert max(samples[1].values()) == 0 and max(samples[70].values()) == 0
    assert samples[12]["Grin Mouth"] == 1 and samples[47]["Cry Mouth"] == 1
    assert samples[51]["Cry Mouth"] < samples[55]["Cry Mouth"]
    assert samples[47]["Cry Lids"] > .99
    return {"blender": bpy.app.version_string, "file": Path(bpy.data.filepath).name,
            "sha256": digest(Path(bpy.data.filepath)), "engine": engine,
            "images": images, "head_vertices": len(head.data.vertices), "frames": samples,
            "shape_keys": targets,
            "cameras": {cam.name: {"location": list(cam.location),
                                   "rotation": list(cam.rotation_euler),
                                   "ortho_scale": cam.data.ortho_scale}
                        for cam in scene.objects if cam.type == "CAMERA"}}


scene = bpy.context.scene
engine = scene.render.engine
tag = "cycles" if engine == "CYCLES" else "realtime"
mode = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "verify"
front, quarter = scene.objects["Front"], scene.objects["Three quarter"]

if mode == "verify":
    report = verify(scene, engine)
    mapping = [("neutral", 1, front), ("grin", 12, front), ("cry", 47, front),
               ("grin_quarter", 12, quarter), ("cry_quarter", 47, quarter),
               ("cry_early", 45, front), ("cry_recoil", 51, front)]
    if engine != "CYCLES":
        mapping = [("grin", 12, front), ("cry", 47, quarter)]
        scene.render.resolution_percentage = 75
        scene.eevee.taa_render_samples = 24
    for name, frame, cam in mapping:
        filename = f"{tag}_{name}.png"
        still(scene, filename, cam, frame)
        report.setdefault("rendered", []).append({"file": filename, "frame": frame, "camera": cam.name})
    (ROOT / f"validation_{tag}.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
elif mode == "video":
    scene.camera = front
    scene.render.resolution_x = scene.render.resolution_y = 540
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.cycles.samples = 8
    scene.eevee.taa_render_samples = 12
    scene.render.filepath = str(OUT / "expression_preview.mp4")
    scene.render.use_file_extension = False
    bpy.ops.render.render(animation=True)
else:
    raise ValueError(mode)
