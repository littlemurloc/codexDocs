"""把 3D 线框投影到参考图上，用于核对「墙在哪、朝哪」。

不渲染，只投影：改一次 spec 约 2 秒，用来把墙的角点调到和参考图的轮廓贴合。

用法：
    tools\\blender.cmd -b scenes\\ruin\\ruin.blend --python tools\\wire_overlay.py -- \
        --ref docs\\reference_ruin.png --spec scenes\\ruin\\room_spec.json --out renders\\wire_v1.png

spec 格式（点坐标是 (d, r, z)：d 沿视线向前，r 向右，z 向上，单位米）：
{
  "points": {"A": [9.2, 0.6, 0.0], ...},
  "lines": [["A", "B"], ...],
  "labels": true
}
也接受点直接用世界坐标：{"world": {"A": [x, y, z]}}
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector


def arg(argv, name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


def cam_frame(yaw_deg):
    """(d, r) -> 世界 XY。d 沿视线水平方向，r 向右，与渲染相机一致。"""
    yaw = math.radians(yaw_deg)
    d = np.array([math.cos(yaw), math.sin(yaw)], dtype=np.float64)
    r = np.array([math.sin(yaw), -math.cos(yaw)], dtype=np.float64)
    return d, r


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ref_path = arg(argv, "--ref")
    spec_path = arg(argv, "--spec")
    out_path = arg(argv, "--out")
    if not (ref_path and spec_path and out_path):
        print("WIRE_FAIL 需要 --ref --spec --out")
        return 2

    scene = bpy.context.scene
    cam = scene.camera
    if cam is None:
        print("WIRE_FAIL 场景没有相机")
        return 2
    yaw_deg = float(arg(argv, "--yaw", "0"))
    d_ax, r_ax = cam_frame(yaw_deg)
    origin_xy = np.array(cam.location[:2], dtype=np.float64)

    spec = json.load(open(spec_path, encoding="utf-8"))
    pts = {}
    for name, val in spec.get("points", {}).items():
        dd, rr, zz = float(val[0]), float(val[1]), float(val[2])
        world = origin_xy + d_ax * dd + r_ax * rr
        pts[name] = np.array([world[0], world[1], zz], dtype=np.float64)
    for name, val in spec.get("world", {}).items():
        pts[name] = np.array([float(v) for v in val], dtype=np.float64)

    img = bpy.data.images.load(ref_path, check_existing=False)
    W, H = img.size
    buf = np.empty(W * H * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    rgba = buf.reshape(H, W, 4)[::-1]  # 转成从上到下的图像坐标

    def px(p):
        co = world_to_camera_view(scene, cam, Vector((float(p[0]), float(p[1]), float(p[2]))))
        return co.x * W, (1.0 - co.y) * H

    def draw_line(a, b, color):
        x0, y0 = a
        x1, y1 = b
        n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
        for i in range(n + 1):
            t = i / n
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t
            xi, yi = int(round(x)), int(round(y))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    X, Y = xi + dx, yi + dy
                    if 0 <= X < W and 0 <= Y < H:
                        rgba[Y, X, 0:3] = color
                        rgba[Y, X, 3] = 1.0

    RED = (1.0, 0.05, 0.05)
    CYAN = (0.0, 1.0, 1.0)
    YELL = (1.0, 0.9, 0.0)
    GREEN = (0.1, 1.0, 0.2)

    colors = {}
    for item in spec.get("lines", []):
        a, b = item[0], item[1]
        tint = item[2] if len(item) > 2 else "red"
        col = {"red": RED, "cyan": CYAN, "yellow": YELL, "green": GREEN}.get(tint, RED)
        if a not in pts or b not in pts:
            print("WIRE 跳过未知点 %s-%s" % (a, b))
            continue
        pa, pb = px(pts[a]), px(pts[b])
        draw_line(pa, pb, col)
        colors[a] = colors.get(a, 0) + 1
        colors[b] = colors.get(b, 0) + 1

    # 角点上打小十字
    for name, p in pts.items():
        x, y = px(p)
        for k in range(-4, 5):
            for (X, Y) in ((int(x) + k, int(y)), (int(x), int(y) + k)):
                if 0 <= X < W and 0 <= Y < H:
                    rgba[Y, X, 0:3] = GREEN
                    rgba[Y, X, 3] = 1.0
        print("  点 %-8s 屏幕 (%.0f, %.0f)  世界 (%.2f, %.2f, %.2f)"
              % (name, x, y, p[0], p[1], p[2]))

    out = np.ascontiguousarray(rgba[::-1, :, :4], dtype=np.float32)
    res = bpy.data.images.new("wire_out", W, H, alpha=True)
    res.pixels.foreach_set(out.ravel())
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    res.filepath_raw = out_path
    res.file_format = "PNG"
    res.save()
    print("WIRE_OK %s" % out_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
