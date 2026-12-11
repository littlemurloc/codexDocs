"""演示：怎样在图上"定三个灭点"。

做两件事：
1. 用 Blender 搭一个**已知相机参数**的方盒房间，渲染一张图（作为"参考图"）；
2. 把这间房的三组平行棱边延长，求交点（= 灭点），在图上画出来并标注像素坐标。

因为相机参数是我们自己设的，所以可以直接验证：把求出的灭点喂给
tools/vp_camera_solve.py，能不能把焦距和姿态反解回来。

用法：
    tools\\blender.cmd -b --factory-startup --python scenes\\vp_demo\\make_demo.py
输出：
    renders/vp_demo_base.png     干净渲染
    renders/vp_demo_annotated.png 标注了线组与灭点的版本
    env/vp_demo.json             真值相机 + 三组线端点 + 灭点
"""
import json
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(os.path.dirname(HERE))

W, H = 800, 450
SENSOR = 36.0
LENS_MM = 24.0
YAW_DEG, PITCH_DEG = -18.0, 7.0
CAM_LOC = Vector((-3.0, 0.0, 1.6))

BASE_PNG = os.path.join(PROJECT_ROOT, "renders", "vp_demo_base.png")
ANN_PNG = os.path.join(PROJECT_ROOT, "renders", "vp_demo_annotated.png")
JSON_OUT = os.path.join(PROJECT_ROOT, "env", "vp_demo.json")


# ---------------------------------------------------------------- 场景
def build_room():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    coll = scene.collection
    mat = bpy.data.materials.new("M")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.62, 0.62, 0.62, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.9

    def box(name, center, size):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mat)
        ob = bpy.data.objects.new(name, me)
        ob.location = center
        coll.objects.link(ob)
        return ob

    # 一个 12 × 9 × 6 米的房间：地面 + 四面墙 + 天花
    box("Floor", (6.0, 0.0, -0.1), (12.0, 9.0, 0.2))
    box("Ceiling", (6.0, 0.0, 6.1), (12.0, 9.0, 0.2))
    box("WallBack", (12.1, 0.0, 3.0), (0.2, 9.0, 6.0))     # 远端墙（垂直于走廊）
    box("WallLeft", (6.0, 4.6, 3.0), (12.0, 0.2, 6.0))     # +Y 侧墙
    box("WallRight", (6.0, -4.6, 3.0), (12.0, 0.2, 6.0))   # -Y 侧墙
    # 两根柱子，提供竖直棱边
    for i, y in enumerate((3.2, -3.2)):
        box("Column_%d" % i, (8.0, y, 3.0), (0.9, 0.9, 6.0))

    # 室内补光，否则全黑看不出棱边
    lamp_data = bpy.data.lights.new("Lamp", type="AREA")
    lamp_data.energy = 900.0
    lamp_data.size = 6.0
    lamp = bpy.data.objects.new("Lamp", lamp_data)
    lamp.location = (5.0, 0.0, 5.4)
    coll.objects.link(lamp)
    lamp.rotation_euler = Euler((0.0, 0.0, 0.0))

    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", type="SUN"))
    sun.data.energy = 4.0
    sun.rotation_euler = Euler((math.radians(55.0), 0.0, math.radians(35.0)))
    coll.objects.link(sun)

    world = bpy.data.worlds.new("W")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.55
    scene.world = world

    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = LENS_MM
    cam_data.sensor_width = SENSOR
    cam = bpy.data.objects.new("Cam", cam_data)
    coll.objects.link(cam)
    cam.location = CAM_LOC

    fwd = Vector((math.cos(math.radians(YAW_DEG)) * math.cos(math.radians(PITCH_DEG)),
                  math.sin(math.radians(YAW_DEG)) * math.cos(math.radians(PITCH_DEG)),
                  math.sin(math.radians(PITCH_DEG))))
    target = CAM_LOC + fwd * 12.0
    empty = bpy.data.objects.new("Target", None)
    empty.location = target
    coll.objects.link(empty)
    con = cam.constraints.new("TRACK_TO")
    con.target = empty
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"
    scene.camera = cam

    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = 24
    scene.render.resolution_x = W
    scene.render.resolution_y = H
    scene.view_settings.view_transform = "Standard"
    scene.render.filepath = BASE_PNG


# ---------------------------------------------------------------- 投影与画线
def project(pts):
    """世界点 → 像素。右手基（right = -(forward × worldZ)）。"""
    fwd = Vector((math.cos(math.radians(YAW_DEG)) * math.cos(math.radians(PITCH_DEG)),
                  math.sin(math.radians(YAW_DEG)) * math.cos(math.radians(PITCH_DEG)),
                  math.sin(math.radians(PITCH_DEG))))
    right = fwd.cross(Vector((0.0, 0.0, 1.0)))
    right.normalize()
    up = fwd.cross(right).normalized()
    f_px = LENS_MM / SENSOR * W

    out = []
    for p in pts:
        d = Vector(p) - CAM_LOC
        z = d.dot(fwd)
        x = d.dot(right)
        y = d.dot(up)
        out.append((W / 2.0 + f_px * x / z, H / 2.0 - f_px * y / z))
    return out


def line_pixels(img, p0, p1, color, thick=2):
    h, w = img.shape[:2]
    x0, y0 = p0
    x1, y1 = p1
    n = int(max(abs(x1 - x0), abs(y1 - y0))) * 2 + 1
    for k in range(n + 1):
        t = k / n
        x = x0 + (x1 - x0) * t
        y = y0 + (y1 - y0) * t
        xi, yi = int(round(x)), int(round(y))
        if 0 <= xi < w and 0 <= yi < h:
            x_lo, x_hi = max(0, xi - thick // 2), min(w, xi - thick // 2 + thick)
            y_lo, y_hi = max(0, yi - thick // 2), min(h, yi - thick // 2 + thick)
            img[y_lo:y_hi, x_lo:x_hi, :3] = color


def dot(img, p, color, r=5):
    h, w = img.shape[:2]
    xi, yi = int(round(p[0])), int(round(p[1]))
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r:
                x, y = xi + dx, yi + dy
                if 0 <= x < w and 0 <= y < h:
                    img[y, x, :3] = color


def load_png(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    bpy.data.images.remove(img)
    return buf.reshape(h, w, 4)[::-1].copy()


def save_png(arr, path):
    h, w = arr.shape[:2]
    img = bpy.data.images.new("out", width=w, height=h, alpha=True, float_buffer=False)
    img.colorspace_settings.name = "sRGB"
    img.pixels.foreach_set(np.ascontiguousarray(arr, dtype=np.float32)[::-1].ravel())
    img.file_format = "PNG"
    img.filepath_raw = path
    img.save()
    bpy.data.images.remove(img)


def intersect(l1, l2):
    (x1, y1), (x2, y2) = l1
    (x3, y3), (x4, y4) = l2
    den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    if abs(den) < 1e-9:
        return None
    a = x1 * y2 - y1 * x2
    b = x3 * y4 - y3 * x4
    return ((a * (x3 - x4) - (x1 - x2) * b) / den,
            (a * (y3 - y4) - (y1 - y2) * b) / den)


def main() -> int:
    build_room()
    os.makedirs(os.path.dirname(BASE_PNG), exist_ok=True)
    bpy.ops.render.render(write_still=True)

    # 三组"现实中平行"的棱边（各两条）。这些都是场景里看得见的线。
    # 方向 A：沿走廊（世界 X）
    lines_A = [
        [(1.0, 4.5, 0.0), (11.9, 4.5, 0.0)],      # 左墙与地面交线
        [(1.0, -4.5, 0.0), (11.9, -4.5, 0.0)],    # 右墙与地面交线
    ]
    # 方向 B：横穿走廊（世界 Y）
    lines_B = [
        [(11.9, -4.5, 0.0), (11.9, 4.5, 0.0)],    # 远端墙与地面交线
        [(11.9, -4.5, 6.0), (11.9, 4.5, 6.0)],    # 远端墙与天花交线
    ]
    # 方向 C：竖直（世界 Z）
    lines_C = [
        [(8.0, 3.65, 0.0), (8.0, 3.65, 6.0)],     # 左柱近边
        [(8.0, -3.65, 0.0), (8.0, -3.65, 6.0)],   # 右柱近边
    ]

    groups = []
    for name, color, lines in (
        ("A 走廊方向", (1.0, 0.25, 0.25), lines_A),
        ("B 横向", (0.25, 1.0, 0.35), lines_B),
        ("C 竖直", (0.30, 0.55, 1.0), lines_C),
    ):
        segs = [project(ln) for ln in lines]
        vp = intersect(segs[0], segs[1])
        groups.append({"name": name, "color": color, "segs": segs, "vp": vp})

    img = load_png(BASE_PNG)

    # 画线（延长到画面外，用于找交点）
    for g in groups:
        (p0, p1), (p2, p3) = g["segs"]
        for a, b in ((p0, p1), (p2, p3)):
            dx, dy = b[0] - a[0], b[1] - a[1]
            n = math.hypot(dx, dy)
            if n < 1e-6:
                continue
            ext = 6000.0 / n
            line_pixels(img, (a[0] - dx * ext, a[1] - dy * ext),
                        (a[0] + dx * ext, a[1] + dy * ext), g["color"], 2)

    # 画灭点（在画面内才画）
    for g in groups:
        if g["vp"] is None:
            continue
        u, v = g["vp"]
        if -W <= u <= 2 * W and -H <= v <= 2 * H:
            dot(img, (u, v), (1.0, 1.0, 0.1), 7)

    save_png(img, ANN_PNG)

    payload = {
        "camera": {"loc": list(CAM_LOC), "lens_mm": LENS_MM, "sensor": SENSOR,
                   "yaw_deg": YAW_DEG, "pitch_deg": PITCH_DEG, "width": W, "height": H},
        "groups": [{"name": g["name"], "lines": g["segs"], "vp": g["vp"]} for g in groups],
    }
    with open(JSON_OUT, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    print("DEMO_OK base=%s ann=%s json=%s" % (BASE_PNG, ANN_PNG, JSON_OUT))
    for g in groups:
        vp = g["vp"]
        print("  %-10s vp=(%s)" % (g["name"], "inf" if vp is None else "%.1f, %.1f" % vp))
    return 0


if __name__ == "__main__":
    sys.exit(main())
