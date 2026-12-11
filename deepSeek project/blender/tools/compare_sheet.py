"""把「参考图」与「当前渲染」拼成一张上下对比图，便于一眼看差距。

用法：
    <blender> -b --factory-startup --python tools\\compare_sheet.py -- \
        --ref <参考图路径> --shot <渲染图路径> --out <输出路径> [--width 1684]

实现说明：用 Blender 自带的 numpy 做最近邻缩放，再把两图竖直拼接。
不引入任何外部依赖。
"""
import os
import sys

import bpy
import numpy as np

GAP = 12          # 两张图之间的深色分隔带高度（像素）
BAR = 6           # 外边框厚度


def arg(argv, name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


def load_rgba(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    arr = buf.reshape(h, w, 4)
    # Blender 图像原点在左下，翻转成常见的上到下
    return arr[::-1].copy()


def resize_nearest(arr, new_w, new_h):
    h, w = arr.shape[:2]
    ys = (np.arange(new_h) * (h / new_h)).astype(np.int64).clip(0, h - 1)
    xs = (np.arange(new_w) * (w / new_w)).astype(np.int64).clip(0, w - 1)
    return arr[ys][:, xs]


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ref_path, shot_path, out_path = arg(argv, "--ref"), arg(argv, "--shot"), arg(argv, "--out")
    if not (ref_path and shot_path and out_path):
        print("COMPARE_FAIL=missing_args")
        return 2
    target_w = int(arg(argv, "--width", "1684"))

    ref = load_rgba(ref_path)
    shot = load_rgba(shot_path)

    ref_h = int(round(ref.shape[0] * target_w / ref.shape[1]))
    shot_h = int(round(shot.shape[0] * target_w / shot.shape[1]))
    ref = resize_nearest(ref, target_w, ref_h)
    shot = resize_nearest(shot, target_w, shot_h)

    total_h = ref_h + GAP + shot_h + BAR * 2
    total_w = target_w + BAR * 2
    canvas = np.zeros((total_h, total_w, 4), dtype=np.float32)
    canvas[..., 3] = 1.0
    canvas[..., :3] = 0.08

    canvas[BAR : BAR + ref_h, BAR : BAR + target_w] = ref
    y2 = BAR + ref_h + GAP
    canvas[y2 : y2 + shot_h, BAR : BAR + target_w] = shot

    out = bpy.data.images.new("compare", width=total_w, height=total_h, alpha=True, float_buffer=False)
    out.colorspace_settings.name = "sRGB"
    # 写回时同样需要上下翻转
    out.pixels.foreach_set(canvas[::-1].ravel())
    out.file_format = "PNG"
    out.filepath_raw = out_path
    out.save()

    size = os.path.getsize(out_path) if os.path.exists(out_path) else 0
    print("COMPARE_OK path=%s bytes=%d size=%dx%d ref=%dx%d shot=%dx%d"
          % (out_path, size, total_w, total_h, ref.shape[1], ref.shape[0], shot.shape[1], shot.shape[0]))
    return 0 if size else 1


if __name__ == "__main__":
    sys.exit(main())
