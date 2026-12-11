"""参考图与渲染图的叠加 / 差分工具：把「像不像」变成「差在哪、差多少」。

用法：
    blender -b --factory-startup --python tools\\overlay_diff.py -- \
        --ref docs\\reference_temple.png --shot renders\\temple_final_1080p.png \
        --out renders/overlay --width 1400

产出（同一前缀）：
    <out>_blend.png   50/50 叠加，看轮廓是否重合
    <out>_diff.png    差分热图（红=参考更亮，蓝=渲染更亮），看明暗结构错位
    <out>_stack.png   上下排列，带 0.1 网格，便于读归一化坐标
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


def resize(arr, new_w, new_h):
    h, w = arr.shape[:2]
    ys = (np.arange(new_h) * (h / new_h)).astype(np.int64).clip(0, h - 1)
    xs = (np.arange(new_w) * (w / new_w)).astype(np.int64).clip(0, w - 1)
    return arr[ys][:, xs]


def save(arr, path):
    # Blender 的 foreach_set 只吃 float32，numpy 运算后可能是 float64
    arr = np.ascontiguousarray(arr, dtype=np.float32)
    h, w = arr.shape[:2]
    img = bpy.data.images.new("tmp", width=w, height=h, alpha=True, float_buffer=False)
    img.colorspace_settings.name = "sRGB"
    img.pixels.foreach_set(arr[::-1].ravel())
    img.file_format = "PNG"
    img.filepath_raw = path
    img.save()
    bpy.data.images.remove(img)
    return os.path.getsize(path) if os.path.exists(path) else 0


def grid(arr, step=0.1):
    h, w = arr.shape[:2]
    for i in range(1, int(1 / step)):
        frac = i * step
        thick = 3 if abs(frac - 0.5) < 1e-6 else 1
        color = (1.0, 0.85, 0.15) if thick == 3 else (0.25, 0.95, 0.95)
        y = int(frac * h)
        arr[max(0, y - thick // 2) : y + thick // 2 + 1, :, :3] = color
        x = int(frac * w)
        arr[:, max(0, x - thick // 2) : x + thick // 2 + 1, :3] = color
    return arr


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ref_path, shot_path = arg(argv, "--ref"), arg(argv, "--shot")
    prefix = arg(argv, "--out", "renders/overlay")
    width = int(arg(argv, "--width", "1400"))
    if not (ref_path and shot_path):
        print("OVERLAY_FAIL=missing_args")
        return 2

    ref = load_rgba(ref_path)
    shot = load_rgba(shot_path)

    ref_h = int(round(ref.shape[0] * width / ref.shape[1]))
    shot_h = int(round(shot.shape[0] * width / shot.shape[1]))
    ref = resize(ref, width, ref_h)
    shot = resize(shot, width, shot_h)
    # 取公共高度，保证逐像素可比
    h = min(ref_h, shot_h)
    a = ref[:h, :width, :3].copy()
    b = shot[:h, :width, :3].copy()

    blend = np.clip(a * 0.5 + b * 0.5, 0.0, 1.0)
    blend = np.concatenate([blend, np.ones((h, width, 1))], axis=2)
    grid(blend)
    n1 = save(blend, prefix + "_blend.png")

    diff = b - a                       # 蓝=渲染更亮，红=参考更亮
    heat = np.zeros_like(a)
    heat[..., 0] = np.clip(-diff.mean(axis=2) * 3.0 + 0.10, 0.0, 1.0)   # 红：参考更亮
    heat[..., 2] = np.clip(diff.mean(axis=2) * 3.0 + 0.10, 0.0, 1.0)    # 蓝：渲染更亮
    heat = np.clip(heat, 0.0, 1.0)
    diff_rgba = np.concatenate([heat, np.ones((h, width, 1))], axis=2)
    n2 = save(diff_rgba, prefix + "_diff.png")

    gap = 10
    stack = np.zeros((h * 2 + gap, width, 4), dtype=np.float32)
    stack[..., 3] = 1.0
    stack[..., :3] = 0.07
    stack[0:h, :, :3] = grid(np.concatenate([a, np.ones((h, width, 1))], axis=2))[..., :3]
    stack[h + gap : h + gap + h, :, :3] = grid(np.concatenate([b, np.ones((h, width, 1))], axis=2))[..., :3]
    n3 = save(stack, prefix + "_stack.png")

    mean_abs = float(np.abs(diff).mean())
    print("OVERLAY_OK blend=%d diff=%d stack=%d mean_abs_diff=%.4f" % (n1, n2, n3, mean_abs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
