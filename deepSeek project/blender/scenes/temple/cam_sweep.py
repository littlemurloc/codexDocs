"""相机扫描：同一场景批量试多个机位，出小图供人工/agent 对照选位。

用法：
    blender -b scenes\\temple\\temple.blend --python scenes\\temple\\cam_sweep.py -- \
        --out-dir renders\\cam_test --res 384x216 --samples 16

关键做法：每次只改相机与目标点（一个变量），其余保持不动，符合「一次验证一个假设」。
"""
import json
import os
import sys

import bpy
from mathutils import Vector

# 候选机位：(名称, 相机位置, 目标点, 焦距)
CANDIDATES = [
    ("c1_baseline", (-5.0, 2.2, 1.72), (11.0, -0.6, 5.2), 18.0),
    ("c2_shift_left_aim", (-5.0, 2.2, 1.72), (9.0, -3.2, 4.9), 18.0),
    ("c3_center_room", (0.0, -0.8, 1.70), (11.5, 1.5, 4.6), 18.0),
    ("c4_near_arcade", (-3.0, -1.6, 1.75), (10.0, 2.4, 4.8), 20.0),
    ("c5_wide", (-6.0, 1.0, 1.80), (10.0, -1.0, 4.6), 16.0),
    ("c6_tight_left", (-4.0, 3.2, 1.70), (10.5, 0.0, 4.8), 20.0),
    ("d1_more_right", (-5.0, 2.2, 1.72), (9.5, -4.2, 4.4), 18.0),
    ("d2_more_floor", (-5.0, 2.2, 1.72), (9.5, -4.2, 3.9), 18.0),
    ("d3_wider_back", (-6.0, 2.0, 1.65), (9.0, -4.0, 4.2), 17.0),
]


def arg(argv, name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    out_dir = arg(argv, "--out-dir", "renders/cam_test")
    res = arg(argv, "--res", "384x216")
    rx, ry = (int(v) for v in res.lower().split("x"))
    samples = int(arg(argv, "--samples", "16"))
    only = arg(argv, "--only")

    os.makedirs(out_dir, exist_ok=True)
    scene = bpy.context.scene
    cam = bpy.data.objects.get("CAM_Main")
    target = bpy.data.objects.get("CAM_Target")
    if cam is None or target is None:
        print("SWEEP_FAIL=missing_camera")
        return 2

    scene.camera = cam
    scene.render.resolution_x = rx
    scene.render.resolution_y = ry
    scene.render.resolution_percentage = 100
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True

    results = []
    for name, loc, tgt, lens in CANDIDATES:
        if only and only not in name:
            continue
        cam.location = loc
        target.location = tgt
        cam.data.lens = lens
        path = os.path.join(out_dir, name + ".png")
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        size = os.path.getsize(path) if os.path.exists(path) else 0
        results.append({"name": name, "cam": loc, "target": tgt, "lens": lens, "path": path, "bytes": size})
        print("SWEEP %-18s bytes=%d" % (name, size))

    print("SWEEP_JSON=" + json.dumps(results, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
