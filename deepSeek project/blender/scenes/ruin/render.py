"""渲染 ruin 场景：只读 .blend，按参数覆盖输出。

用法：
    blender -b scenes\\ruin\\ruin.blend --python scenes\\ruin\\render.py -- \
        --out D:\\...\\renders\\ruin_v4.png --samples 96 --width 1384 --height 784
"""
import sys

import bpy


def arg(argv, name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = arg(argv, "--out")
    if not out:
        print("RENDER_FAIL 缺少 --out")
        return 2
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = int(arg(argv, "--samples", "96"))
    scene.cycles.use_denoising = True
    scene.render.resolution_x = int(arg(argv, "--width", "1384"))
    scene.render.resolution_y = int(arg(argv, "--height", "784"))
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print("RENDER_OK %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
