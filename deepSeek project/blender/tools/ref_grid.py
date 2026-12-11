"""给参考图叠加归一化网格，用于**测量**关键点坐标（而不是目测）。

用法：
    blender -b --factory-startup --python tools\\ref_grid.py -- \
        --in docs\\reference_temple.png --out renders/ref_grid.png

网格约定：
- 青色细线 = 0.05 步长
- 黄色粗线 = 0.5（画面中线）
- 红色暗线 = 三分线（1/3、2/3）
- 左上角为 (0,0)，右下角为 (1,1)

有了网格，读坐标的精度大致能到 ±0.01，而不是凭感觉说"差不多在五分之一处"。
"""
import os
import sys

import bpy
import numpy as np


def arg(argv, name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


def load_rgba(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    return buf.reshape(h, w, 4)[::-1].copy()


def draw_hline(arr, y, color, thickness):
    h = arr.shape[0]
    y0 = max(0, int(y - thickness // 2))
    y1 = min(h, y0 + thickness)
    arr[y0:y1, :, :3] = color


def draw_vline(arr, x, color, thickness):
    w = arr.shape[1]
    x0 = max(0, int(x - thickness // 2))
    x1 = min(w, x0 + thickness)
    arr[:, x0:x1, :3] = color


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    src, out = arg(argv, "--in"), arg(argv, "--out")
    if not (src and out):
        print("GRID_FAIL=missing_args")
        return 2

    arr = load_rgba(src)
    h, w = arr.shape[:2]

    minor = (0.25, 0.95, 0.95)   # 青
    major = (1.0, 0.85, 0.15)    # 黄
    third = (0.55, 0.12, 0.12)   # 暗红

    for i in range(1, 20):                      # 0.05 步长
        frac = i / 20.0
        color, thick = (minor, 1)
        if abs(frac - 0.5) < 1e-6:
            color, thick = major, 3
        elif abs(frac * 3 - round(frac * 3)) < 1e-6 and abs(frac - 0.5) > 1e-6:
            color, thick = third, 2
        draw_vline(arr, frac * w, color, thick)
        draw_hline(arr, frac * h, color, thick)

    # 角标：左上角画一个 0.05 见方的白色方块，方便确认原点方向
    arr[0 : int(0.02 * h), 0 : int(0.01 * w), :3] = (1.0, 1.0, 1.0)

    out_img = bpy.data.images.new("ref_grid", width=w, height=h, alpha=True, float_buffer=False)
    out_img.colorspace_settings.name = "sRGB"
    out_img.pixels.foreach_set(arr[::-1].ravel())
    out_img.file_format = "PNG"
    out_img.filepath_raw = out
    out_img.save()

    size = os.path.getsize(out) if os.path.exists(out) else 0
    print("GRID_OK path=%s bytes=%d size=%dx%d" % (out, size, w, h))
    return 0 if size else 1


if __name__ == "__main__":
    sys.exit(main())
