"""裁剪并放大参考图的局部，用于结构判读。

用法：
    blender -b --factory-startup --python tools\\ref_crop.py -- \
        --in docs\\reference_temple.png --x0 0.0 --y0 0.25 --x1 0.45 --y1 0.70 \
        --scale 3 --out renders/crop_left.png

坐标用归一化 0–1（左上为原点），与 ref_grid.py 的网格一致。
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


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    src, out = arg(argv, "--in"), arg(argv, "--out")
    if not (src and out):
        print("CROP_FAIL=missing_args")
        return 2
    x0, y0 = float(arg(argv, "--x0", "0")), float(arg(argv, "--y0", "0"))
    x1, y1 = float(arg(argv, "--x1", "1")), float(arg(argv, "--y1", "1"))
    scale = int(arg(argv, "--scale", "3"))

    arr = load_rgba(src)
    h, w = arr.shape[:2]
    iy0, iy1 = int(y0 * h), int(y1 * h)
    ix0, ix1 = int(x0 * w), int(x1 * w)
    crop = arr[iy0:iy1, ix0:ix1]

    # 最近邻放大（保持像素结构，不做插值干扰判读）
    ch, cw = crop.shape[:2]
    ys = (np.arange(ch * scale) / scale).astype(np.int64).clip(0, ch - 1)
    xs = (np.arange(cw * scale) / scale).astype(np.int64).clip(0, cw - 1)
    big = crop[ys][:, xs]

    # 放大后叠加 0.05 网格，便于读局部坐标
    bh, bw = big.shape[:2]
    for i in range(1, 20):
        y = int(i / 20 * bh)
        big[max(0, y) : y + 1, :, :3] = (0.2, 0.9, 0.9) if i % 2 else (0.9, 0.8, 0.1)
        x = int(i / 20 * bw)
        big[:, max(0, x) : x + 1, :3] = (0.2, 0.9, 0.9) if i % 2 else (0.9, 0.8, 0.1)

    img = bpy.data.images.new("crop", width=bw, height=bh, alpha=True, float_buffer=False)
    img.colorspace_settings.name = "sRGB"
    img.pixels.foreach_set(np.ascontiguousarray(big, dtype=np.float32)[::-1].ravel())
    img.file_format = "PNG"
    img.filepath_raw = out
    img.save()
    size = os.path.getsize(out) if os.path.exists(out) else 0
    print("CROP_OK path=%s bytes=%d size=%dx%d" % (out, size, bw, bh))
    return 0 if size else 1


if __name__ == "__main__":
    sys.exit(main())
