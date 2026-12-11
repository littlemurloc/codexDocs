"""渲染脚本：打开工程 → 设参数 → 出图（路径一律绝对）。

用法：
    tools\\blender.cmd -b scenes\\temple\\temple.blend --python scenes\\temple\\render.py -- \
        --out D:\\...\\renders\\temple_v1.png --res 960x540 --samples 64 [--cam CAM_Check]
"""
import sys

import bpy


def arg(argv, name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    out = arg(argv, "--out")
    if not out:
        print("RENDER_FAIL=no_output_path")
        return 2
    res = arg(argv, "--res", "960x540")
    rx, ry = (int(v) for v in res.lower().split("x"))
    samples = int(arg(argv, "--samples", "64"))
    cam_name = arg(argv, "--cam", "CAM_Main")

    scene = bpy.context.scene
    cam = bpy.data.objects.get(cam_name)
    if cam is None:
        print("RENDER_FAIL=no_camera:%s" % cam_name)
        return 2
    scene.camera = cam

    scene.render.resolution_x = rx
    scene.render.resolution_y = ry
    scene.render.resolution_percentage = 100
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.filepath = out

    import os
    import time

    started = time.time()
    bpy.ops.render.render(write_still=True)
    size = os.path.getsize(out) if os.path.exists(out) else 0
    print("RENDER_OK path=%s bytes=%d seconds=%.1f" % (out, size, time.time() - started))
    return 0 if size else 1


if __name__ == "__main__":
    sys.exit(main())
