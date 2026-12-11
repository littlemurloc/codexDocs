"""废墟拱廊大厅 —— 白模（由米制布局驱动）。

读取 scenes/ruin/layout_metric.json（由 make_layout.py 从相机标定生成），
按真实米制尺寸摆放：地面 / 左门洞墙 / 中央双柱+拱 / 右拱廊 / 灯柱 / 箱堆 / 顶棚。

相机位置与朝向也来自布局文件，保证与原参考图同一视角。

运行：
    tools\\blender.cmd -b --factory-startup --python scenes\\ruin\\build.py
"""
import json
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Euler, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
LAYOUT = os.path.join(HERE, "layout_metric.json")
BLEND = os.path.join(HERE, "ruin.blend")


def load_layout():
    with open(LAYOUT, encoding="utf-8-sig") as f:
        return json.load(f)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    return scene


def mat(name, color, rough=0.85, metallic=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1.0)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metallic
    return m


def add_mesh(name, bm, material):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if material:
        me.materials.append(material)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def box(name, center, size, material, rot_z=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    ob = add_mesh(name, bm, material)
    ob.location = center
    ob.rotation_euler = Euler((0.0, 0.0, rot_z))
    return ob


def cylinder(name, center, radius, depth, material, segments=24, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments,
                          radius1=radius, radius2=radius, depth=depth)
    ob = add_mesh(name, bm, material)
    ob.location = center
    ob.rotation_euler = Euler(rot)
    return ob


def arch_band(name, center, radius, thickness, depth_, material, rot_z=0.0):
    bm = bmesh.new()
    seg = 20
    outer = [(math.cos(math.pi*i/seg)*radius, math.sin(math.pi*i/seg)*radius) for i in range(seg+1)]
    inner = [(math.cos(math.pi*i/seg)*(radius-thickness), math.sin(math.pi*i/seg)*(radius-thickness))
             for i in range(seg, -1, -1)]
    loop = outer + inner
    front = [bm.verts.new((x, -depth_/2, z)) for x, z in loop]
    back = [bm.verts.new((x, depth_/2, z)) for x, z in loop]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    n = len(loop)
    for i in range(n):
        j = (i+1) % n
        bm.faces.new((front[i], front[j], back[j], back[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = add_mesh(name, bm, material)
    ob.location = center
    ob.rotation_euler = Euler((0.0, 0.0, rot_z))
    return ob


def wall_with_arch(name, p0, p1, height, thickness, open_w, spring, material):
    """在 p0-p1 两点之间建一道墙，并在中间挖一个拱形开口。"""
    x0, y0 = p0[0], p0[1]
    x1, y1 = p1[0], p1[1]
    cx, cy = (x0+x1)/2.0, (y0+y1)/2.0
    length = math.hypot(x1-x0, y1-y0)
    ang = math.atan2(y1-y0, x1-x0)

    wall = box(name, (cx, cy, height/2.0), (length, thickness, height), material, rot_z=ang)

    cut = box(name+"_cut1", (cx, cy, spring/2.0), (open_w, thickness*1.4, spring), material, rot_z=ang)
    r = open_w/2.0
    bm = bmesh.new()
    seg = 22
    loop = [(math.cos(math.pi*i/seg)*r, math.sin(math.pi*i/seg)*r) for i in range(seg+1)]
    verts_f = [bm.verts.new((x, -thickness*0.7, z)) for x, z in loop]
    verts_b = [bm.verts.new((x, thickness*0.7, z)) for x, z in loop]
    bm.faces.new(verts_f)
    bm.faces.new(list(reversed(verts_b)))
    bm.faces.new(verts_f + list(reversed(verts_b)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    cut2 = add_mesh(name+"_cut2", bm, material)
    cut2.location = (cx, cy, spring)
    cut2.rotation_euler = Euler((0.0, 0.0, ang))

    for cutter in (cut, cut2):
        m = wall.modifiers.new("bool", "BOOLEAN")
        m.object = cutter
        m.operation = "DIFFERENCE"
        m.solver = "EXACT"
        bpy.context.view_layer.objects.active = wall
        bpy.ops.object.modifier_apply(modifier=m.name)
        bpy.data.objects.remove(cutter, do_unlink=True)
    return wall



def tile_material(name, c1, c2, grout, scale=0.55):
    """棋盘瓷砖：用 Object 坐标做 2D 格纹，砖缝用第二层噪声/网格。"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nodes, links = nt.nodes, nt.links
    b = nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.75

    coord = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.0/scale, 1.0/scale, 1.0/scale)
    links.new(coord.outputs["Object"], mapping.inputs["Vector"])

    # 棋盘：Separate XYZ -> 取 xy 的 floor 奇偶
    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(mapping.outputs["Vector"], sep.inputs["Vector"])
    fx = nodes.new("ShaderNodeMath"); fx.operation = "FLOOR"
    links.new(sep.outputs["X"], fx.inputs[0])
    fy = nodes.new("ShaderNodeMath"); fy.operation = "FLOOR"
    links.new(sep.outputs["Y"], fy.inputs[0])
    add = nodes.new("ShaderNodeMath"); add.operation = "ADD"
    links.new(fx.outputs[0], add.inputs[0]); links.new(fy.outputs[0], add.inputs[1])
    mod = nodes.new("ShaderNodeMath"); mod.operation = "FLOORED_MODULO"; mod.inputs[1].default_value = 2.0
    links.new(add.outputs[0], mod.inputs[0])

    mix = nodes.new("ShaderNodeMixRGB")
    mix.inputs["Color1"].default_value = (*c1, 1.0)
    mix.inputs["Color2"].default_value = (*c2, 1.0)
    links.new(mod.outputs[0], mix.inputs["Fac"])

    # 砖缝：用棋盘格的小数部分算到格子边缘的距离
    fracx = nodes.new("ShaderNodeMath"); fracx.operation = "FRACT"
    links.new(sep.outputs["X"], fracx.inputs[0])
    fracy = nodes.new("ShaderNodeMath"); fracy.operation = "FRACT"
    links.new(sep.outputs["Y"], fracy.inputs[0])
    
def flagstone_material(name, c1, c2, grout, scale=0.72):
    """不规则石板：Voronoi 分块 → 每块随机色调 + 深色缝隙。比棋盘更接近参考图地面。"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nodes, links = nt.nodes, nt.links
    b = nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.88

    coord = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.0/scale, 1.0/scale, 1.0/scale)
    links.new(coord.outputs["Object"], mapping.inputs["Vector"])

    vor = nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "F1"
    vor.inputs["Scale"].default_value = 1.0
    links.new(mapping.outputs["Vector"], vor.inputs["Vector"])

    sep = nodes.new("ShaderNodeSeparateColor")
    links.new(vor.outputs["Color"], sep.inputs["Color"])
    tone = nodes.new("ShaderNodeValToRGB")   # 颜色分档，避免石板色差过大
    tone.color_ramp.elements[0].position = 0.15
    tone.color_ramp.elements[1].position = 0.85
    links.new(sep.outputs["Red"], tone.inputs["Fac"])

    mix = nodes.new("ShaderNodeMixRGB")
    mix.inputs["Color1"].default_value = (*c1, 1.0)
    mix.inputs["Color2"].default_value = (*c2, 1.0)
    links.new(tone.outputs["Color"], mix.inputs["Fac"])

    # 缝隙：Voronoi 距离越小越靠边
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.17
    ramp.color_ramp.elements[1].position = 0.31
    links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
    mix2 = nodes.new("ShaderNodeMixRGB")
    mix2.inputs["Color2"].default_value = (*grout, 1.0)
    links.new(ramp.outputs["Color"], mix2.inputs["Fac"])
    links.new(mix.outputs["Color"], mix2.inputs["Color1"])
    links.new(mix2.outputs["Color"], b.inputs["Base Color"])

    # 轻微凹凸
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.25
    links.new(ramp.outputs["Color"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m

    def edge(src):
        # min(t, 1-t) 近似
        inv = nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
        links.new(src, inv.inputs[1])
        mn = nodes.new("ShaderNodeMath"); mn.operation = "MINIMUM"
        links.new(src, mn.inputs[0]); links.new(inv.outputs[0], mn.inputs[1])
        return mn.outputs[0]
    ex, ey = edge(fracx.outputs[0]), edge(fracy.outputs[0])
    mn2 = nodes.new("ShaderNodeMath"); mn2.operation = "MINIMUM"
    links.new(ex, mn2.inputs[0]); links.new(ey, mn2.inputs[1])
    lt = nodes.new("ShaderNodeMath"); lt.operation = "LESS_THAN"; lt.inputs[1].default_value = 0.06
    links.new(mn2.outputs[0], lt.inputs[0])

    mix2 = nodes.new("ShaderNodeMixRGB")
    mix2.inputs["Color2"].default_value = (*grout, 1.0)
    links.new(mix.outputs["Color"], mix2.inputs["Color1"])
    links.new(lt.outputs[0], mix2.inputs["Fac"])
    links.new(mix2.outputs["Color"], b.inputs["Base Color"])

    # 轻微凹凸
    n = nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 18.0
    links.new(mapping.outputs["Vector"], n.inputs["Vector"])
    bump = nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25
    links.new(n.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m



def wall_with_arches(name, p0, p1, height, thickness, n_open, open_w, spring, material,
                     extend=0.0):
    """p0-p1 之间建墙，均匀挖 n_open 个拱洞；extend 让墙向两端延长。"""
    x0, y0 = p0[0], p0[1]
    x1, y1 = p1[0], p1[1]
    dx, dy = x1-x0, y1-y0
    length = math.hypot(dx, dy)
    ux, uy = dx/length, dy/length
    x0 -= ux*extend; y0 -= uy*extend
    x1 += ux*extend; y1 += uy*extend
    length = math.hypot(x1-x0, y1-y0)
    cx, cy = (x0+x1)/2.0, (y0+y1)/2.0
    ang = math.atan2(y1-y0, x1-x0)

    wall = box(name, (cx, cy, height/2.0), (length, thickness, height), material, rot_z=ang)
    for i in range(n_open):
        t = (i + 0.5) / n_open
        ox = x0 + (x1-x0)*t
        oy = y0 + (y1-y0)*t
        cut = box("%s_c%d" % (name, i), (ox, oy, spring/2.0),
                  (open_w, thickness*1.5, spring), material, rot_z=ang)
        r = open_w/2.0
        bm = bmesh.new()
        seg = 20
        loop = [(math.cos(math.pi*j/seg)*r, math.sin(math.pi*j/seg)*r) for j in range(seg+1)]
        vf = [bm.verts.new((x, -thickness*0.75, z)) for x, z in loop]
        vb = [bm.verts.new((x, thickness*0.75, z)) for x, z in loop]
        bm.faces.new(vf); bm.faces.new(list(reversed(vb)))
        bm.faces.new(vf + list(reversed(vb)))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        cut2 = add_mesh("%s_ca%d" % (name, i), bm, material)
        cut2.location = (ox, oy, spring)
        cut2.rotation_euler = Euler((0.0, 0.0, ang))
        for cutter in (cut, cut2):
            m = wall.modifiers.new("b", "BOOLEAN")
            m.object = cutter
            m.operation = "DIFFERENCE"
            m.solver = "EXACT"
            bpy.context.view_layer.objects.active = wall
            bpy.ops.object.modifier_apply(modifier=m.name)
            bpy.data.objects.remove(cutter, do_unlink=True)
    return wall



def wall_openings(name, p0, p1, height, thickness, openings, material):
    """横向墙 + 指定位置的拱洞。openings=[(center_world_xy, half_width, spring)]"""
    x0, y0 = p0
    x1, y1 = p1
    length = math.hypot(x1-x0, y1-y0)
    ang = math.atan2(y1-y0, x1-x0)
    cx, cy = (x0+x1)/2.0, (y0+y1)/2.0
    wall = box(name, (cx, cy, height/2.0), (length, thickness, height), material, rot_z=ang)
    makers = []
    for i, (c, hw, spring) in enumerate(openings):
        cut = box("%s_o%d" % (name, i), (c[0], c[1], spring/2.0),
                  (hw*2.0, thickness*1.7, spring), material, rot_z=ang)
        makers.append(cut)
        bm = bmesh.new()
        seg = 24
        loop = [(math.cos(math.pi*j/seg)*hw, math.sin(math.pi*j/seg)*hw) for j in range(seg+1)]
        vf = [bm.verts.new((x, -thickness*0.85, z)) for x, z in loop]
        vb = [bm.verts.new((x, thickness*0.85, z)) for x, z in loop]
        bm.faces.new(vf)
        bm.faces.new(list(reversed(vb)))
        bm.faces.new(vf + list(reversed(vb)))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        cut2 = add_mesh("%s_oa%d" % (name, i), bm, material)
        cut2.location = (c[0], c[1], spring)
        cut2.rotation_euler = Euler((0.0, 0.0, ang))
        makers.append(cut2)
    for cutter in makers:
        m = wall.modifiers.new("b", "BOOLEAN")
        m.object = cutter
        m.operation = "DIFFERENCE"
        m.solver = "EXACT"
        bpy.context.view_layer.objects.active = wall
        bpy.ops.object.modifier_apply(modifier=m.name)
        bpy.data.objects.remove(cutter, do_unlink=True)
    return wall


def main() -> int:
    L = load_layout()
    P = {k: Vector(v) for k, v in L["points"].items()}
    S = L["sizes"]
    cam_cfg = L["camera"]

    scene = reset()
    m_floor = flagstone_material("M_FloorStone", (0.30, 0.20, 0.16), (0.46, 0.33, 0.25), (0.10, 0.07, 0.06), scale=0.72)
    m_stone = mat("M_Stone", (0.36, 0.29, 0.24), 0.85)
    m_stone_dark = mat("M_StoneDark", (0.25, 0.20, 0.18), 0.9)
    m_wood = mat("M_Wood", (0.28, 0.19, 0.12), 0.9)
    m_metal = mat("M_Metal", (0.15, 0.15, 0.17), 0.5, 0.6)

    # ---------- 地面 ----------
    box("Floor", (6.0, 6.0, -0.05), (40.0, 46.0, 0.1), m_floor)

    # ---------- 左门洞墙 ----------
    # 门洞墙：位置按标定，但整体加高（标定得到 5.8 m 拱顶，视觉上更高）
    dl, dr = P["door_left"], P["door_right"]
    door_dir = (dr - dl).normalized()
    dl2 = dl - door_dir * 1.2
    dr2 = dr + door_dir * 1.2
    wall_with_arch("Wall_Door", dl2.to_tuple(), dr2.to_tuple(),
                   height=9.5, thickness=0.8, open_w=S["door_width"]*0.85,
                   spring=3.6, material=m_stone)

    # ---------- 中央双柱 + 拱 ----------
    col_h = S["col_height"]
    col_r = S["col_diameter"]/2.0
    for i, key in enumerate(("col1_base", "col2_base")):
        b = P[key]
        cylinder("Col_%d" % i, (b.x, b.y, col_h/2.0), col_r, col_h, m_stone)
        box("ColBase_%d" % i, (b.x, b.y, 0.14), (col_r*2.8, col_r*2.8, 0.28), m_stone)
        box("ColCap_%d" % i, (b.x, b.y, col_h-0.10), (col_r*3.0, col_r*3.0, 0.20), m_stone)

    # 柱间拱
    b1, b2 = P["col1_base"], P["col2_base"]
    span = (b2 - b1).length
    mid = (b1 + b2) / 2.0
    ang = math.atan2(b2.y-b1.y, b2.x-b1.x)
    arch_band("Arch_Mid", (mid.x, mid.y, col_h), span/2.0, 0.22, 0.5, m_stone, rot_z=ang)

    # ---------- 右侧拱廊 ----------
    a1 = P["arc1_base"]
    span2 = span
    ang2 = ang
    if "arc2_base" in P:
        a2 = P["arc2_base"]
        span2 = (a2 - a1).length
        ang2 = math.atan2(a2.y-a1.y, a2.x-a1.x)
        cylinder("ColR_1", (a2.x, a2.y, col_h/2.0), col_r*1.05, col_h, m_stone)
        box("ColR1Cap", (a2.x, a2.y, col_h-0.10), (col_r*3.1, col_r*3.1, 0.20), m_stone)
    cylinder("ColR_0", (a1.x, a1.y, col_h/2.0), col_r*1.05, col_h, m_stone)
    box("ColR0Cap", (a1.x, a1.y, col_h-0.10), (col_r*3.1, col_r*3.1, 0.20), m_stone)
    mid2 = (a1 + (P.get("arc2_base") or a1)) / 2.0
    arch_band("Arch_R", (mid2.x, mid2.y, col_h), span2/2.0, 0.24, 0.55, m_stone, rot_z=ang2)

    # ---------- 灯柱 ----------
    lp = P["lamp_base"]
    lh = S["lamp_height"]
    cylinder("LampPost", (lp.x, lp.y, lh/2.0), 0.055, lh, m_metal, segments=16)
    cylinder("LampBase", (lp.x, lp.y, 0.06), 0.20, 0.12, m_metal, segments=16)
    cylinder("LampBase2", (lp.x, lp.y, 0.18), 0.13, 0.16, m_metal, segments=16)
    cylinder("LampCollar", (lp.x, lp.y, lh*0.62), 0.075, 0.06, m_metal, segments=16)
    # 锥形灯罩
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=20,
                          radius1=0.30, radius2=0.10, depth=0.22)
    sh = add_mesh("LampShade", bm, m_metal)
    sh.location = (lp.x, lp.y, lh + 0.12)
    # 发光灯芯
    m_glow = bpy.data.materials.get("M_LampGlow")
    if m_glow is None:
        m_glow = bpy.data.materials.new("M_LampGlow")
        m_glow.use_nodes = True
        gb = m_glow.node_tree.nodes["Principled BSDF"]
        gb.inputs["Base Color"].default_value = (1.0, 0.86, 0.62, 1.0)
        gb.inputs["Emission Color"].default_value = (1.0, 0.80, 0.50, 1.0)
        gb.inputs["Emission Strength"].default_value = 12.0
    cylinder("LampBulb", (lp.x, lp.y, lh - 0.02), 0.085, 0.16, m_glow, segments=16)

    # ---------- 右前景箱堆 ----------
    c = P["crate_front"]
    box("Crate_0", (c.x, c.y, 0.45), (S["crate_width"]*0.8, 0.9, 0.9), m_wood)
    box("Crate_1", (c.x-0.1, c.y+0.1, 1.15), (S["crate_width"]*0.62, 0.75, 0.5), m_wood,
        rot_z=0.12)
    box("Crate_2", (c.x+0.25, c.y-0.15, 0.35), (0.8, 0.7, 0.7), m_wood, rot_z=-0.2)
    if "monitor" in P:
        mo = P["monitor"]
        box("Monitor", (mo.x, mo.y, 0.95), (0.55, 0.10, 0.38), m_metal, rot_z=-0.35)

    # ---------- 顶棚 ----------
    box("Ceiling", (6.0, 6.0, 7.30), (40.0, 46.0, 0.2), m_stone_dark)
    for i in range(9):
        box("Rib_%d" % i, (6.0 + i*4.0, 6.0, 7.05), (0.35, 44.0, 0.25), m_stone_dark)

    # ---------- 后墙 + 巨墩（原先完全缺失，是"空场感"的根源） ----------
    # (d, r) 是相对相机的地面坐标：d 沿视线向前，r 向右；与参考图反解结果一致
    YAW = math.radians(cam_cfg["yaw_deg"])
    D_AX = Vector((math.cos(YAW), math.sin(YAW), 0.0))
    R_AX = Vector((math.sin(YAW), -math.cos(YAW), 0.0))

    def DR(d, r):
        v = D_AX * d + R_AX * r
        return (v.x, v.y)

    CEIL_Z = 7.30
    WALL_D = 10.0

    # 巨墩：后墙左端收头，向前探出 1 m
    pf0, pf1 = DR(WALL_D, -3.10), DR(WALL_D, -0.90)
    box("Pier_F", ((pf0[0]+pf1[0])/2.0, (pf0[1]+pf1[1])/2.0, CEIL_Z/2.0),
        (math.hypot(pf1[0]-pf0[0], pf1[1]-pf0[1]) + 0.9, 1.0, CEIL_Z), m_stone,
        rot_z=math.atan2(pf1[1]-pf0[1], pf1[0]-pf0[0]))
    box("Pier_F_base", ((pf0[0]+pf1[0])/2.0, (pf0[1]+pf1[1])/2.0, 0.22),
        (math.hypot(pf1[0]-pf0[0], pf1[1]-pf0[1]) + 1.2, 1.3, 0.44), m_stone,
        rot_z=math.atan2(pf1[1]-pf0[1], pf1[0]-pf0[0]))

    # 后墙：左端接巨墩，向右延伸到画面外
    fl, fr = DR(WALL_D, -3.10), DR(WALL_D, 9.20)
    wall_openings("Wall_Back", fl, fr, height=CEIL_Z, thickness=0.7, material=m_stone,
                  openings=[
                      (DR(WALL_D, 1.30), 1.85, 3.30),   # 中央双柱上方的宽拱
                      (DR(WALL_D, 5.60), 1.70, 2.90),   # 右拱廊
                  ])

    # 右侧收口墙：从后墙右端朝相机方向折回，把右边封住
    rl, rr = DR(WALL_D, 9.20), DR(2.0, 11.5)
    box("Wall_Right", ((rl[0]+rr[0])/2.0, (rl[1]+rr[1])/2.0, CEIL_Z/2.0),
        (math.hypot(rr[0]-rl[0], rr[1]-rl[1]), 0.7, CEIL_Z), m_stone,
        rot_z=math.atan2(rr[1]-rl[1], rr[0]-rl[0]))

    # 墙顶檐口
    cl, cr = DR(WALL_D - 0.45, -3.4), DR(WALL_D - 0.45, 9.5)
    box("Cornice_Back", ((cl[0]+cr[0])/2.0, (cl[1]+cr[1])/2.0, CEIL_Z-0.28),
        (math.hypot(cr[0]-cl[0], cr[1]-cl[1]), 0.30, 0.36), m_stone_dark,
        rot_z=math.atan2(cr[1]-cl[1], cr[0]-cl[0]))

    # ---------- 中央塌陷坑（参考图最抢眼的地面特征） ----------
    pit_cx, pit_cy = DR(5.6, -0.35)
    rnd = random.Random(11)
    seg = 30
    rim, inner = [], []
    for i in range(seg):
        a = 2.0*math.pi*i/seg
        rad = 2.75 * (0.70 + 0.46*rnd.random())
        x = pit_cx + math.cos(a)*rad
        y = pit_cy + math.sin(a)*rad
        rim.append((x, y))
        inner.append((pit_cx + (x-pit_cx)*0.58, pit_cy + (y-pit_cy)*0.58,
                      -1.15 + 0.25*rnd.random()))

    bm = bmesh.new()
    top = [bm.verts.new((x, y, 0.02)) for x, y in rim]
    bot = [bm.verts.new((x, y, z)) for x, y, z in inner]
    bm.faces.new(top)
    bm.faces.new(list(reversed(bot)))
    for i in range(seg):
        j = (i+1) % seg
        bm.faces.new((top[i], top[j], bot[j], bot[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    cutter = add_mesh("PitCut", bm, m_stone_dark)

    floor_obj = bpy.data.objects["Floor"]
    mod = floor_obj.modifiers.new("pit", "BOOLEAN")
    mod.object = cutter
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    bpy.context.view_layer.objects.active = floor_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter, do_unlink=True)

    # 坑缘散落的破裂石板
    for i in range(14):
        a = 2.0*math.pi*i/14.0 + rnd.uniform(-0.15, 0.15)
        rad = rnd.uniform(2.5, 3.3)
        x = pit_cx + math.cos(a)*rad
        y = pit_cy + math.sin(a)*rad
        box("Slab_%d" % i, (x, y, 0.04 + rnd.uniform(0.0, 0.12)),
            (rnd.uniform(0.5, 1.1), rnd.uniform(0.4, 0.8), 0.10), m_floor,
            rot_z=rnd.uniform(0.0, 3.14))

    # 坑底补光与碎石（否则坑是一块死黑）
    pl = bpy.data.lights.new("P_Pit", type="POINT")
    pl.energy = 45.0
    pl.color = (0.65, 0.55, 0.85)
    pl.shadow_soft_size = 0.6
    plo = bpy.data.objects.new("P_Pit", pl)
    scene.collection.objects.link(plo)
    plo.location = (pit_cx, pit_cy, 0.35)
    for i in range(9):
        a = 2.0*math.pi*i/9.0
        rad = rnd.uniform(0.3, 1.5)
        box("Rubble_%d" % i,
            (pit_cx + math.cos(a)*rad, pit_cy + math.sin(a)*rad, -1.0 + rnd.uniform(0.0, 0.25)),
            (rnd.uniform(0.25, 0.7), rnd.uniform(0.2, 0.5), rnd.uniform(0.12, 0.3)),
            m_stone_dark, rot_z=rnd.uniform(0.0, 3.14))

    # ---------- 体积雾（光线成束） ----------
    m_vol = bpy.data.materials.new("M_Haze")
    m_vol.use_nodes = True
    nt = m_vol.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    out = nt.nodes["Material Output"]
    vs = nt.nodes.new("ShaderNodeVolumeScatter")
    vs.inputs["Density"].default_value = 0.010
    vs.inputs["Anisotropy"].default_value = 0.35
    vs.inputs["Color"].default_value = (0.85, 0.88, 1.0, 1.0)
    nt.links.new(vs.outputs["Volume"], out.inputs["Volume"])
    haze = box("Haze", (6.0, 6.0, 3.4), (26.0, 26.0, 6.6), None)
    haze.data.materials.append(bpy.data.materials["M_Haze"])

    # ---------- 相机（来自标定） ----------
    f_px = cam_cfg["focal_px"]
    lens_mm = cam_cfg["lens_mm_36"]
    yaw = math.radians(cam_cfg["yaw_deg"])
    pitch = math.radians(cam_cfg["pitch_deg"])  # layout_metric 里已按渲染约定取过负
    cam_data = bpy.data.cameras.new("CAM_Main")
    cam_data.lens = lens_mm
    cam_data.sensor_width = 36.0
    cam = bpy.data.objects.new("CAM_Main", cam_data)
    scene.collection.objects.link(cam)
    cam.location = (0.0, 0.0, cam_cfg["height_m"])

    fwd = Vector((math.cos(yaw)*math.cos(pitch), math.sin(yaw)*math.cos(pitch), math.sin(pitch)))
    target = bpy.data.objects.new("CAM_Target", None)
    scene.collection.objects.link(target)
    target.location = cam.location + fwd * 20.0
    con = cam.constraints.new("TRACK_TO")
    con.target = target
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"
    scene.camera = cam

    # ---------- 灯光 ----------
    def area(name, loc, tgt, size, energy, color):
        d = bpy.data.lights.new(name, type="AREA")
        d.energy = energy
        d.color = color
        d.size = size
        ob = bpy.data.objects.new(name, d)
        scene.collection.objects.link(ob)
        ob.location = loc
        dirv = Vector(tgt) - Vector(loc)
        ob.rotation_euler = dirv.to_track_quat("-Z", "Y").to_euler()
        return ob

    dl = P["door_left"]; dr = P["door_right"]
    door_mid = (dl + dr) / 2.0
    area("L_DoorBlue", (door_mid.x, door_mid.y, 3.0), (door_mid.x - 9, door_mid.y + 3, 1.2),
         5.0, 2800.0, (0.28, 0.52, 1.0))
    area("L_Warm", (2.6, 8.4, 4.6), (7.4, 2.6, 0.0), 5.0, 620.0, (1.0, 0.70, 0.42))
    area("L_Fill", (11.0, 0.5, 3.4), (7.0, 3.2, 1.2), 6.0, 210.0, (0.55, 0.40, 0.95))
    # 灯柱自身的点光
    ld = bpy.data.lights.new("P_Lamp", type="POINT")
    ld.energy = 90.0
    ld.color = (1.0, 0.85, 0.6)
    ld.shadow_soft_size = 0.2
    lo = bpy.data.objects.new("P_Lamp", ld)
    scene.collection.objects.link(lo)
    lo.location = (lp.x, lp.y, lh + 0.15)

    # ---------- 渲染设置 ----------
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 960
    scene.render.resolution_y = 545
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = -0.05

    world = bpy.data.worlds.new("W")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.05, 0.04, 0.07, 1.0)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.12
    scene.world = world

    os.makedirs(os.path.dirname(BLEND), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    print("RUIN_OK objects=%d blend=%s" % (len(bpy.data.objects), BLEND))
    print("  柱高 %.2f m  柱距 %.2f m  柱径 %.2f m  门宽 %.2f m  灯高 %.2f m"
          % (S["col_height"], S["col_spacing"], S["col_diameter"], S["door_width"], S["lamp_height"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
