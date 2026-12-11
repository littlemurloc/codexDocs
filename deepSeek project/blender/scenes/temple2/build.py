"""废弃神殿中庭 —— 单镜头氛围场景构建脚本（可重复更新型）。

运行：
    tools\\blender.cmd -b --factory-startup --python scenes\\temple\\build.py

产物：
    scenes\\temple\\temple.blend

设计约束（见 docs\\BRIEF_temple.md）：
- 单位米；大厅约 26 × 10 × 11.5
- 右侧连续拱廊（6 柱 5 bay），左侧墙体带暖橙门洞壁龛
- 前景中央碎石堆 + 倒塌石柱 + 台阶；沙地地面
- 紫粉环境 + 左侧暖光 + 顶部冷光 + 体积雾

脚本会先清空场景（read_factory_settings），因此属于「完整重建」，重复运行安全。
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Euler, Vector, noise

# ---------------------------------------------------------------- 常量
SEED = 20261105
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BLEND_PATH = os.path.join(PROJECT_ROOT, "scenes", "temple", "temple.blend")

HALL_X0 = -8.0
HALL_LEN = 26.0
# 注意：相机看向 +X 时，屏幕右侧 = -Y。所以拱廊放在 -Y，侧龛放在 +Y。
WALL_Y = 5.0           # 侧龛所在的墙（画面左侧）
ARCADE_Y = -8.0        # 拱廊背后的墙（留出拱下暗部纵深）
COLUMN_Y = -4.65       # 柱子轴线
HEIGHT = 11.5
COL_XS = [2.4, 6.6, 10.8, 15.0, 19.2, 23.4]
BAY = 4.2

PEDESTAL_H = 1.1
SHAFT_H = 4.6
CAPITAL_H = 0.38
SPRING_Z = PEDESTAL_H + SHAFT_H + CAPITAL_H     # 6.08
ARCH_OPEN_R = BAY / 2.0                          # 拱净跨半径
ARCH_TRIM = 0.42                                 # 拱券厚度
ARCH_OUT_R = ARCH_OPEN_R + ARCH_TRIM             # 拱背半径（= 上部墙的挖洞半径）
ARCH_TOP = SPRING_Z + ARCH_OPEN_R                # 拱顶净高

# 侧龛（参考图左侧带山花的门洞）：一段横墙 + 后面小礼拜堂
CHAPEL_X = 9.4          # 横墙所在的 X
CHAPEL_BACK_X = 12.6    # 礼拜堂后墙
CHAPEL_Y_OUT = 5.0      # 靠墙侧
CHAPEL_Y_IN = 1.3       # 朝向大厅的内侧
CHAPEL_CY = (CHAPEL_Y_OUT + CHAPEL_Y_IN) / 2.0
CHAPEL_OPEN_R = 1.35
CHAPEL_SPRING = 3.0


# ---------------------------------------------------------------- 基础工具
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    return scene


def collection(name):
    coll = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(coll)
    return coll


def link(obj, coll):
    coll.objects.link(obj)
    return obj


def mesh_object(name, bm, coll, mat=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if mat:
        me.materials.append(mat)
    obj = bpy.data.objects.new(name, me)
    return link(obj, coll)


def add_box(name, loc, size, mat, coll, rot=(0.0, 0.0, 0.0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    obj = mesh_object(name, bm, coll, mat)
    obj.location = loc
    obj.rotation_euler = Euler(rot)
    return obj


def add_cylinder(name, loc, radius, depth, mat, coll, segments=24, rot=(0.0, 0.0, 0.0), taper=1.0):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius,
        radius2=radius * taper,
        depth=depth,
    )
    obj = mesh_object(name, bm, coll, mat)
    obj.location = loc
    obj.rotation_euler = Euler(rot)
    return obj


def extrude_loop(name, loop_xz, y0, y1, mat, coll, loc=(0.0, 0.0, 0.0)):
    """把闭合的 XZ 折线沿 Y 挤出成实心棱柱。"""
    bm = bmesh.new()
    front = [bm.verts.new((x, y0, z)) for x, z in loop_xz]
    back = [bm.verts.new((x, y1, z)) for x, z in loop_xz]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    n = len(loop_xz)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front[i], front[j], back[j], back[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = mesh_object(name, bm, coll, mat)
    obj.location = loc
    return obj


def extrude_loop_x(name, loop_yz, x0, x1, mat, coll, loc=(0.0, 0.0, 0.0)):
    """把闭合的 YZ 折线沿 X 挤出（用于与 X 轴垂直的墙）。"""
    bm = bmesh.new()
    front = [bm.verts.new((x0, y, z)) for y, z in loop_yz]
    back = [bm.verts.new((x1, y, z)) for y, z in loop_yz]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    n = len(loop_yz)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front[i], front[j], back[j], back[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = mesh_object(name, bm, coll, mat)
    obj.location = loc
    return obj


def arch_ring_loop(radius, thickness, segments=24):
    pts = []
    for i in range(segments + 1):
        a = math.pi * i / segments
        pts.append((math.cos(a) * radius, math.sin(a) * radius))
    inner = radius - thickness
    for i in range(segments, -1, -1):
        a = math.pi * i / segments
        pts.append((math.cos(a) * inner, math.sin(a) * inner))
    return pts


def half_disc_loop(radius, segments=24):
    """上半圆封闭轮廓，用于从墙体挖出真拱洞。"""
    return [
        (math.cos(math.pi * i / segments) * radius, math.sin(math.pi * i / segments) * radius)
        for i in range(segments + 1)
    ]


def opening_loop(radius, spring, segments=24):
    """拱形开口轮廓：矩形 + 半圆顶（用于布尔挖洞）。"""
    pts = [(-radius, 0.0)]
    for i in range(segments + 1):
        a = math.pi - math.pi * i / segments
        pts.append((math.cos(a) * radius, spring + math.sin(a) * radius))
    pts.append((radius, 0.0))
    return pts


def boolean_difference(target, cutter):
    mod = target.modifiers.new("cut", "BOOLEAN")
    mod.object = cutter
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    bpy.context.view_layer.objects.active = target
    target.select_set(True)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter, do_unlink=True)


# ---------------------------------------------------------------- 材质
def principled(name, color, roughness=0.8, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def stone_material(name, dark, light, roughness=0.78, scale=5.0, bump=0.18):
    """带颜色变化和微凹凸的石材，保持手绘感而非照片贴图感。"""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = roughness

    coord = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (scale, scale, scale)
    links.new(coord.outputs["Object"], mapping.inputs["Vector"])

    n1 = nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 3.0
    n1.inputs["Detail"].default_value = 6.0
    n1.inputs["Roughness"].default_value = 0.65
    links.new(mapping.outputs["Vector"], n1.inputs["Vector"])

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.32
    ramp.color_ramp.elements[0].color = (*dark, 1.0)
    ramp.color_ramp.elements[1].position = 0.68
    ramp.color_ramp.elements[1].color = (*light, 1.0)
    links.new(n1.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    if bump > 0.0:
        n2 = nodes.new("ShaderNodeTexNoise")
        n2.inputs["Scale"].default_value = 14.0
        n2.inputs["Detail"].default_value = 8.0
        links.new(mapping.outputs["Vector"], n2.inputs["Vector"])
        bump_node = nodes.new("ShaderNodeBump")
        bump_node.inputs["Strength"].default_value = bump
        bump_node.inputs["Distance"].default_value = 0.08
        links.new(n2.outputs["Fac"], bump_node.inputs["Height"])
        links.new(bump_node.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def box_uv(obj, scale=0.35):
    """按面法线主轴向做盒式投影，生成 UV（几何没有手工展开，这是最省事的方案）。"""
    me = obj.data
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    layer = me.uv_layers.active.data
    for poly in me.polygons:
        n = poly.normal
        axis = 0 if abs(n.x) >= abs(n.y) and abs(n.x) >= abs(n.z) else (1 if abs(n.y) >= abs(n.z) else 2)
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if axis == 0:
                u, v = co.y, co.z
            elif axis == 1:
                u, v = co.x, co.z
            else:
                u, v = co.x, co.y
            layer[li].uv = (u * scale, v * scale)


def textured_material(name, diffuse, rough, normal, uv_scale=1.0, tint=(1.0, 1.0, 1.0)):
    """用 Poly Haven 的 CC0 PBR 贴图建材质；缺图时返回 None 由调用方回退。"""
    for path in (diffuse, rough, normal):
        if path and not os.path.exists(path):
            print("TEX_MISSING %s" % path)
            return None

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Metallic"].default_value = 0.0

    coord = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (uv_scale, uv_scale, uv_scale)
    links.new(coord.outputs["UV"], mapping.inputs["Vector"])

    def load_image(path, colorspace):
        img = bpy.data.images.load(path, check_existing=True)
        img.colorspace_settings.name = colorspace
        return img

    if diffuse:
        n = nodes.new("ShaderNodeTexImage")
        n.image = load_image(diffuse, "sRGB")
        n.interpolation = "Smart"
        links.new(mapping.outputs["Vector"], n.inputs["Vector"])
        if tint != (1.0, 1.0, 1.0):
            mix = nodes.new("ShaderNodeMixRGB")
            mix.blend_type = "MULTIPLY"
            mix.inputs["Fac"].default_value = 1.0
            mix.inputs["Color2"].default_value = (*tint, 1.0)
            links.new(n.outputs["Color"], mix.inputs["Color1"])
            links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
        else:
            links.new(n.outputs["Color"], bsdf.inputs["Base Color"])

    if rough:
        n = nodes.new("ShaderNodeTexImage")
        n.image = load_image(rough, "Non-Color")
        n.interpolation = "Smart"
        links.new(mapping.outputs["Vector"], n.inputs["Vector"])
        links.new(n.outputs["Color"], bsdf.inputs["Roughness"])

    if normal:
        n = nodes.new("ShaderNodeTexImage")
        n.image = load_image(normal, "Non-Color")
        n.interpolation = "Smart"
        links.new(mapping.outputs["Vector"], n.inputs["Vector"])
        nmap = nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = 0.85
        links.new(n.outputs["Color"], nmap.inputs["Color"])
        links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def emission_material(name, color, strength):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    for node in list(nt.nodes):
        if node.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(node)
    out = nt.nodes["Material Output"]
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1.0)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def fog_material(name, color, density, anisotropy=0.35):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    for node in list(nt.nodes):
        if node.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(node)
    out = nt.nodes["Material Output"]
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (*color, 1.0)
    vol.inputs["Density"].default_value = density
    vol.inputs["Anisotropy"].default_value = anisotropy
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


# ---------------------------------------------------------------- 几何
def build_floor(coll, mat_sand):
    nx, ny = 76, 30
    dx, dy = (HALL_LEN - HALL_X0) / nx, 10.0 / ny
    bm = bmesh.new()
    grid = []
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            x = HALL_X0 + i * dx
            y = -5.0 + j * dy
            n = noise.noise(Vector((x * 0.35, y * 0.35, 0.0)))
            n2 = noise.noise(Vector((x * 1.4, y * 1.4, 5.0)))
            z = n * 0.10 + n2 * 0.025
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    for j in range(ny):
        for i in range(nx):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_object("Sand_Floor", bm, coll, mat_sand)


def build_shell(coll, mat_stone, mat_dark, mat_ceiling=None):
    mat_ceil = mat_ceiling or mat_dark
    # 侧龛所在的长墙（画面左侧）
    add_box("Wall_Left", (HALL_LEN / 2.0, WALL_Y, HEIGHT / 2.0), (HALL_LEN, 0.6, HEIGHT), mat_stone, coll)

    # 横墙 + 拱形开口（正对相机的侧龛）
    chapel_wall = add_box(
        "Wall_Chapel",
        (CHAPEL_X, CHAPEL_CY, HEIGHT / 2.0),
        (0.6, CHAPEL_Y_OUT - CHAPEL_Y_IN, HEIGHT),
        mat_stone,
        coll,
    )
    cutter = extrude_loop_x(
        "cut_chapel",
        opening_loop(CHAPEL_OPEN_R, CHAPEL_SPRING),
        CHAPEL_X - 1.0,
        CHAPEL_X + 1.0,
        mat_stone,
        coll,
        loc=(0.0, CHAPEL_CY, 0.0),
    )
    boolean_difference(chapel_wall, cutter)

    # 小礼拜堂内部：后墙 + 内侧墙
    add_box(
        "Chapel_Back",
        (CHAPEL_BACK_X, CHAPEL_CY, HEIGHT / 2.0),
        (0.5, CHAPEL_Y_OUT - CHAPEL_Y_IN, HEIGHT),
        mat_stone,
        coll,
    )
    add_box(
        "Chapel_Side",
        ((CHAPEL_X + CHAPEL_BACK_X) / 2.0, CHAPEL_Y_IN, 2.6),
        (CHAPEL_BACK_X - CHAPEL_X, 0.4, 5.2),
        mat_stone,
        coll,
    )

    # 拱廊背后的墙（画面右侧）
    add_box("Wall_Right", (HALL_LEN / 2.0, ARCADE_Y, HEIGHT / 2.0), (HALL_LEN, 0.6, HEIGHT), mat_stone, coll)

    # 端墙
    add_box("Wall_End", (HALL_LEN, 0.0, HEIGHT / 2.0), (0.6, 10.0, HEIGHT), mat_stone, coll)
    add_box("Wall_Start", (HALL_X0, 0.0, HEIGHT / 2.0), (0.6, 10.0, HEIGHT), mat_dark, coll)

    # 顶棚 + 梁（暗示拱顶，不做真实穹顶）；顶棚用暖红暗色
    build_coffered_ceiling(coll, mat_ceil, HALL_X0 + 0.4, HALL_LEN - 0.4, -4.6, 4.6, HEIGHT - 0.15)
    # 藻井已提供顶部分格，不再叠旧梁

    # 檐口与壁柱：打散大面墙的单调
    build_molding("Cornice_Left", CORNICE_PROFILE, HALL_X0, HALL_LEN, WALL_Y - 0.30, 5.60, -1.0, mat_stone, coll)
    # 拱廊檐口去掉：会横切拱券剪影
    build_molding("Base_Left", BASE_PROFILE, HALL_X0, HALL_LEN, WALL_Y - 0.30, 0.0, -1.0, mat_stone, coll)
    for i in range(7):
        x = 1.8 + i * 3.6
        add_box("Pilaster_%d" % i, (x, WALL_Y - 0.34, 2.7), (0.55, 0.45, 5.4), mat_stone, coll)
        add_box("PilasterCap_%d" % i, (x, WALL_Y - 0.36, 5.6), (0.72, 0.5, 0.3), mat_stone, coll)


def build_arcade(coll, mat_stone, mat_dark):
    for idx, x in enumerate(COL_XS):
        # 基座
        add_box("Pedestal_%d" % idx, (x, COLUMN_Y, PEDESTAL_H / 2.0), (1.05, 1.05, PEDESTAL_H), mat_stone, coll)
        # 柱身（轻微收分）
        add_cylinder(
            "Column_%d" % idx,
            (x, COLUMN_Y, PEDESTAL_H + SHAFT_H / 2.0),
            0.32,
            SHAFT_H,
            mat_stone,
            coll,
            segments=24,
            taper=0.93,
        )
        # 柱头（雕饰版）
        build_capital(x, COLUMN_Y, SPRING_Z - CAPITAL_H, mat_stone, coll, idx)

    # 拱券 + 上部墙体（墙的下缘按拱背曲线挖出，避免出现"尖角"缺口）
    for idx in range(len(COL_XS) - 1):
        cx = (COL_XS[idx] + COL_XS[idx + 1]) / 2.0
        extrude_loop(
            "ArchRing_%d" % idx,
            arch_ring_loop(ARCH_OUT_R, ARCH_TRIM),
            COLUMN_Y - 0.34,
            COLUMN_Y + 0.34,
            mat_stone,
            coll,
            loc=(cx, 0.0, SPRING_Z),
        )
        build_arch_moldings(cx, mat_stone, coll, idx)

        panel = add_box(
            "Spandrel_%d" % idx,
            (cx, ARCADE_Y, (SPRING_Z + HEIGHT) / 2.0),
            (BAY, 0.5, HEIGHT - SPRING_Z),
            mat_stone,
            coll,
        )
        cutter = extrude_loop(
            "cut_arch_%d" % idx,
            half_disc_loop(ARCH_OUT_R),
            ARCADE_Y - 0.6,
            ARCADE_Y + 0.6,
            mat_stone,
            coll,
            loc=(cx, 0.0, SPRING_Z),
        )
        boolean_difference(panel, cutter)


    # 侧龛门框：壁柱 + 门楣 + 山花（朝 -X 面对相机）
    fx = CHAPEL_X - 0.32
    for i, side in enumerate((-1, 1)):
        add_box(
            "DoorPilaster_%d" % i,
            (fx, CHAPEL_CY + side * 1.78, 2.1),
            (0.42, 0.46, 4.2),
            mat_stone,
            coll,
        )
    add_box("DoorLintel", (fx - 0.05, CHAPEL_CY, 4.5), (0.5, 4.3, 0.55), mat_stone, coll)
    add_box("DoorPediment", (fx - 0.1, CHAPEL_CY, 5.35), (0.62, 4.7, 1.15), mat_stone, coll)
    add_box("DoorStep", (CHAPEL_X - 0.75, CHAPEL_CY, 0.14), (0.9, 4.3, 0.28), mat_stone, coll)


def build_props(coll, mat_stone, mat_dark, mat_sand):
    """前景碎石堆、倒塌石柱、台阶、散落石板。"""
    rnd = random.Random(SEED)

    # 台阶（通往侧龛前的小平台）
    steps = 6
    for i in range(steps):
        add_box(
            "Step_%d" % i,
            (6.7 + i * 0.32, 2.55, 0.13 + i * 0.26),
            (0.42, 2.8, 0.26),
            mat_stone,
            coll,
        )
    add_box("Altar_Slab", (8.45, 2.55, 1.66), (0.7, 2.9, 0.16), mat_stone, coll)

    # 倒塌石柱（斜靠在台阶上，朝画面中心倒）
    add_cylinder(
        "FallenColumn",
        (6.4, 1.5, 1.05),
        0.33,
        5.0,
        mat_stone,
        coll,
        segments=20,
        rot=(math.radians(14.0), math.radians(58.0), 0.0),
    )
    add_box("FallenCapital", (5.05, 1.0, 0.62), (0.85, 0.85, 0.42), mat_stone, coll, rot=(0.1, 0.35, 0.2))
    add_cylinder("BrokenDrum", (4.5, 0.4, 0.32), 0.33, 0.9, mat_stone, coll, segments=18, rot=(0.5, 0.9, 0.2))

    # 碎石：按体积分档，越大越少（避免均匀随机撒）
    rock_specs = [
        ((6.5, 1.0, 0.52), (0.95, 0.8, 0.6), 0.9),
        ((5.8, 0.2, 0.44), (0.8, 0.65, 0.5), 1.6),
        ((7.1, 1.75, 0.36), (0.8, 0.6, 0.45), 2.2),
        ((8.2, 2.2, 0.3), (0.6, 0.55, 0.38), 3.1),
        ((5.1, 1.9, 0.32), (0.65, 0.55, 0.38), 4.4),
        ((9.1, 1.5, 0.26), (0.55, 0.5, 0.32), 5.2),
        ((9.9, 0.5, 0.22), (0.46, 0.44, 0.28), 6.0),
        ((5.5, -0.45, 0.24), (0.5, 0.46, 0.3), 7.3),
        ((4.1, 2.1, 0.27), (0.52, 0.48, 0.32), 8.1),
        ((11.1, 1.0, 0.2), (0.4, 0.36, 0.24), 9.4),
        ((9.5, 3.2, 0.22), (0.45, 0.4, 0.26), 10.2),
    ]
    for i, (loc, scl, s) in enumerate(rock_specs):
        add_rock("Rubble_%02d" % i, loc, scl, mat_stone, coll, seed=int(s * 100) + SEED)

    # 细小碎块
    for i in range(30):
        x = rnd.uniform(1.4, 10.5)
        y = rnd.uniform(-1.4, 3.4)
        sc = rnd.uniform(0.05, 0.16)
        add_rock(
            "Pebble_%02d" % i,
            (x, y, sc * 0.5),
            (sc, sc * 0.85, sc * 0.7),
            mat_stone,
            coll,
            seed=int(x * 1000 + y * 77) + SEED,
            subdiv=1,
        )

    # 散落的石板与木板
    add_box("Slab_0", (7.4, 3.0, 0.12), (2.2, 1.1, 0.16), mat_stone, coll, rot=(0.0, 0.0, 0.35))
    add_box("Slab_1", (9.6, 3.3, 0.1), (1.6, 0.9, 0.14), mat_stone, coll, rot=(0.05, 0.0, -0.5))
    add_box("Plank_0", (8.3, 3.5, 0.2), (2.4, 0.28, 0.08), mat_dark, coll, rot=(0.0, 0.0, 0.9))

    # 画面右侧远处（拱廊下）的碎石堆
    for i, (loc, scl) in enumerate(
        [
            ((18.5, -3.4, 0.5), (1.1, 0.9, 0.7)),
            ((19.6, -2.2, 0.38), (0.8, 0.7, 0.5)),
            ((17.4, -4.1, 0.3), (0.7, 0.6, 0.45)),
        ]
    ):
        add_rock("RubbleFar_%d" % i, loc, scl, mat_stone, coll, seed=SEED + 100 + i)

    # 地面沙脊与散落碎屑：打破大面空地的单调
    for i in range(14):
        x = rnd.uniform(0.0, 13.0)
        y = rnd.uniform(-4.0, 4.2)
        add_box(
            "Drift_%02d" % i,
            (x, y, 0.03),
            (rnd.uniform(1.2, 3.6), rnd.uniform(0.5, 1.4), 0.06),
            mat_sand,
            coll,
            rot=(0.0, 0.0, rnd.uniform(0.0, 3.14)),
        )
    for i in range(10):
        x = rnd.uniform(1.0, 12.0)
        y = rnd.uniform(-3.6, 3.8)
        add_box(
            "Debris_%02d" % i,
            (x, y, 0.05),
            (rnd.uniform(0.4, 1.1), rnd.uniform(0.06, 0.16), 0.05),
            mat_dark,
            coll,
            rot=(0.0, 0.0, rnd.uniform(0.0, 3.14)),
        )


def add_rock(name, loc, scale, mat, coll, seed=0, subdiv=2):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    offset = Vector((seed * 0.013, seed * 0.027, seed * 0.041))
    for v in bm.verts:
        d = noise.noise(v.co * 1.7 + offset)
        v.co += v.co.normalized() * d * 0.28
        v.co.x *= scale[0]
        v.co.y *= scale[1]
        v.co.z *= scale[2]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = mesh_object(name, bm, coll, mat)
    obj.location = loc
    obj.rotation_euler = Euler((seed * 0.7, seed * 1.3, seed * 2.1))
    return obj


# ---------------------------------------------------------------- 灯光 / 相机 / 雾
def aim_at(obj, point):
    """把物体（灯/相机）旋转到看向某点：比手算欧拉角可靠得多。"""
    direction = Vector(point) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def build_lights(coll, mat_light):
    def area(name, loc, size, energy, color, target=None, shape="SQUARE", size_y=None):
        data = bpy.data.lights.new(name, type="AREA")
        data.energy = energy
        data.color = color
        data.shape = shape
        data.size = size
        if size_y is not None:
            data.size_y = size_y
        obj = link(bpy.data.objects.new(name, data), coll)
        obj.location = loc
        if target is not None:
            aim_at(obj, target)
        return obj

    def spot(name, loc, energy, color, target, angle_deg, blend=0.5, soft=0.6):
        data = bpy.data.lights.new(name, type="SPOT")
        data.energy = energy
        data.color = color
        data.spot_size = math.radians(angle_deg)
        data.spot_blend = blend
        data.shadow_soft_size = soft
        obj = link(bpy.data.objects.new(name, data), coll)
        obj.location = loc
        aim_at(obj, target)
        return obj

    # 侧龛暖光：从龛内朝大厅方向打（画面左侧的主暖源）
    area(
        "L_DoorWarm",
        (CHAPEL_BACK_X - 1.2, CHAPEL_CY, 2.7),
        2.2,
        320.0,
        (1.0, 0.34, 0.08),
        target=(CHAPEL_X - 1.0, CHAPEL_CY - 0.6, 1.6),
    )
    # 顶部冷紫主光（大面积、低强度，负责整体紫调与地面亮度）
    area("L_Moon", (5.0, 0.5, HEIGHT - 0.8), 8.0, 620.0, (0.42, 0.38, 1.0), target=(10.0, -1.0, 0.0))
    # 远处蓝光（画面右侧纵深）
    area("L_FarBlue", (24.5, -5.5, 4.0), 5.0, 1500.0, (0.30, 0.52, 1.0), target=(6.0, -4.0, 1.2))
    # 环境补光（极低，只为保住暗部可读性）
    area("L_Fill", (6.0, 3.6, 2.4), 6.0, 25.0, (0.75, 0.55, 0.9), target=(8.0, 0.0, 0.6))
    # 地面附近的粉色反弹（参考图下半部的暖粉）
    pink = bpy.data.lights.new("P_BouncePink", type="POINT")
    pink.energy = 170.0
    pink.color = (1.0, 0.52, 0.62)
    pink.shadow_soft_size = 2.0
    p_obj = link(bpy.data.objects.new("P_BouncePink", pink), coll)
    p_obj.location = (6.5, 0.8, 0.9)
    # 侧龛透出的体积光（穿雾形成光束）
    spot(
        "S_PortalShaft",
        (CHAPEL_BACK_X - 1.0, CHAPEL_CY, 2.4),
        6000.0,
        (1.0, 0.52, 0.20),
        (CHAPEL_X - 6.0, CHAPEL_CY - 3.0, 2.2),
        56.0,
        blend=0.45,
        soft=0.8,
    )
    # 顶部漏下的冷光柱（参考图上方的散射光）
    spot(
        "S_CeilingShaft",
        (4.5, 1.5, HEIGHT - 0.2),
        6000.0,
        (0.55, 0.55, 1.0),
        (9.0, -0.5, 0.0),
        70.0,
        blend=0.8,
        soft=1.2,
    )
    area("L_AmbientMagenta", (2.0, 1.5, 6.0), 12.0, 200.0, (0.92, 0.42, 1.0), target=(10.0, -2.0, 2.0))
    # 远端纵深冷光（参考图右侧远处透出的蓝光）
    area("L_DeepBlue", (24.0, -5.0, 3.2), 8.0, 1500.0, (0.22, 0.52, 1.0), target=(4.0, -1.0, 2.2))
    # 天花的极弱暖补光，让藻井有体积
    area("L_Ceiling", (9.0, 0.0, HEIGHT - 0.9), 14.0, 220.0, (1.0, 0.55, 0.35), target=(9.0, 0.0, HEIGHT - 3.0))
    # 拱廊暗部的冷蓝补光（只抬暗部层次，不照亮拱间墙）
    area("L_RecessBlue", (5.0, -7.6, 2.2), 7.0, 240.0, (0.24, 0.58, 1.0), target=(24.0, -7.4, 2.6))
    # 内龛实体：不再用发光板（那会把门洞烧成白块），改由暖光照明实体
    add_box("Chapel_AltarBlock", (CHAPEL_BACK_X - 1.1, CHAPEL_CY, 0.5), (1.8, 2.2, 1.0), mat_light, coll)
    add_box("Chapel_StepLow", (CHAPEL_X + 1.2, CHAPEL_CY, 0.15), (2.4, 2.6, 0.3), mat_light, coll)
    # 顶部漏下的冷光柱（参考图上方的散射光）
    spot(
        "S_CeilingShaftA",
        (3.0, 1.0, HEIGHT - 0.2),
        5000.0,
        (0.58, 0.55, 1.0),
        (8.0, -1.0, 0.0),
        66.0,
        blend=0.85,
        soft=1.2,
    )
    spot(
        "S_CeilingShaftB",
        (9.0, -2.0, HEIGHT - 0.2),
        3800.0,
        (0.52, 0.58, 1.0),
        (15.0, -3.0, 0.0),
        60.0,
        blend=0.85,
        soft=1.2,
    )

    # 拱脚白灯
    lamp_mat = emission_material("M_ArchLamp", (1.0, 0.96, 0.92), 60.0)
    for idx in range(len(COL_XS) - 1):
        cx = (COL_XS[idx] + COL_XS[idx + 1]) / 2.0
        for side in (-1, 1):
            loc = (cx + side * ARCH_OPEN_R * 0.98, COLUMN_Y + 0.42, SPRING_Z + 0.06)
            bulb = bpy.data.meshes.new("bulb")
            bm = bmesh.new()
            bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.055)
            bm.to_mesh(bulb)
            bm.free()
            bulb.materials.append(lamp_mat)
            ob = link(bpy.data.objects.new("Bulb_%d_%d" % (idx, (side + 1) // 2), bulb), coll)
            ob.location = loc
            light_data = bpy.data.lights.new("P_Arch_%d_%d" % (idx, (side + 1) // 2), type="POINT")
            light_data.energy = 12.0
            light_data.color = (1.0, 0.94, 0.88)
            light_data.shadow_soft_size = 0.1
            pl = link(bpy.data.objects.new("PtArch_%d_%d" % (idx, (side + 1) // 2), light_data), coll)
            pl.location = loc


def build_camera(coll):
    cam_data = bpy.data.cameras.new("CAM_Main")
    cam_data.lens = 18.0
    cam_data.sensor_width = 36.0
    cam = link(bpy.data.objects.new("CAM_Main", cam_data), coll)
    # 机位经 cam_sweep.py 六组候选实测选定（d2）：门龛落点 ≈0.20，主拱 ≈0.55
    cam.location = (-5.0, 2.2, 1.72)

    target = link(bpy.data.objects.new("CAM_Target", None), coll)
    target.location = (9.5, -4.2, 4.75)

    con = cam.constraints.new("TRACK_TO")
    con.target = target
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"
    bpy.context.scene.camera = cam

    # 检查用视角（后续验收多视角）
    check_data = bpy.data.cameras.new("CAM_Check")
    check_data.lens = 24.0
    check = link(bpy.data.objects.new("CAM_Check", check_data), coll)
    check.location = (9.0, 3.2, 2.4)
    t2 = link(bpy.data.objects.new("CAM_CheckTarget", None), coll)
    t2.location = (14.0, -4.0, 4.0)
    con2 = check.constraints.new("TRACK_TO")
    con2.target = t2
    con2.track_axis = "TRACK_NEGATIVE_Z"
    con2.up_axis = "UP_Y"
    return cam, check


def build_fog(coll, mat_fog):
    fog = add_box("FogVolume", (HALL_LEN / 2.0, 0.0, HEIGHT / 2.0), (HALL_LEN - 0.6, 9.4, HEIGHT - 0.4), None, coll)
    fog.data.materials.append(mat_fog)
    fog.visible_shadow = False
    return fog


# ---------------------------------------------------------------- 渲染设置 / 合成
def configure_render(scene):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = 64
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.cycles.volume_bounces = 1
    scene.cycles.transparent_max_bounces = 4
    scene.render.resolution_x = 960
    scene.render.resolution_y = 540
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = -0.30
    try:
        scene.view_settings.look = "AgX - Punchy"
        print("LOOK_SET ok=%r" % scene.view_settings.look)
    except Exception as exc:
        print("LOOK_SET_FAIL %s" % exc)

    world = bpy.data.worlds.new("W_NightTemple")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.135, 0.060, 0.160, 1.0)
    bg.inputs["Strength"].default_value = 1.0
    scene.world = world

    # 合成：轻微辉光（5.x 里合成器是节点组，scene.node_tree 已移除）
    scene.use_nodes = True
    tree = bpy.data.node_groups.new("TempleComp", "CompositorNodeTree")
    scene.compositing_node_group = tree
    try:
        tree.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    except Exception:
        pass

    rl = tree.nodes.new("CompositorNodeRLayers")
    glare = tree.nodes.new("CompositorNodeGlare")
    out = tree.nodes.new("NodeGroupOutput")

    # 5.x 的 Glare 节点把参数改成 socket（Type/Quality/Threshold/Strength/Size）
    for socket_name, value in (
        ("Type", "Fog Glow"),
        ("Quality", "High"),
        ("Threshold", 1.1),
        ("Strength", 0.35),
        ("Size", 0.6),
    ):
        try:
            glare.inputs[socket_name].default_value = value
        except Exception as exc:
            print("GLARE_SET_FAIL %s=%r (%s)" % (socket_name, value, exc))
    try:
        print("GLARE type_now=%r inputs=%s" % (glare.inputs["Type"].default_value, [i.name for i in glare.inputs][:8]))
    except Exception:
        pass

    tree.links.new(rl.outputs["Image"], glare.inputs["Image"])
    tree.links.new(glare.outputs["Image"], out.inputs[0])




# ---------------------------------------------------------------- 雕饰（程序化）
def add_leaf(name, coll, mat, length=0.28, width=0.11, curl=0.30, nu=6, nv=3):
    """生成一片茛苕叶：网格面 + 卷曲 + Solidify 给厚度。"""
    bm = bmesh.new()
    grid = {}
    for i in range(nu + 1):
        u = i / nu
        w = width * (math.sin(math.pi * min(1.0, u * 1.15)) ** 0.55)
        for j in range(nv + 1):
            t = j / nv
            v = (t - 0.5) * 2.0 * w
            z = -curl * u * u + 0.055 * (abs(t - 0.5) * 2.0) ** 2
            grid[(i, j)] = bm.verts.new((u * length, v, z))
    for i in range(nu):
        for j in range(nv):
            bm.faces.new((grid[(i, j)], grid[(i + 1, j)], grid[(i + 1, j + 1)], grid[(i, j + 1)]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = mesh_object(name, bm, coll, mat)
    sol = obj.modifiers.new("solidify", "SOLIDIFY")
    sol.thickness = 0.012
    sol.offset = 0.0
    return obj


def build_capital(x, y, z, mat, coll, idx):
    """简化科林斯柱头：颈环 + 钟形 + 两圈茛苕叶 + 倒角顶板 + 涡卷球。"""
    add_cylinder("CapNeck_%d" % idx, (x, y, z + 0.05), 0.355, 0.10, mat, coll)
    add_cylinder("CapBell_%d" % idx, (x, y, z + 0.17), 0.34, 0.18, mat, coll, segments=20, taper=1.20)

    abacus = add_box("CapAbacus_%d" % idx, (x, y, z + 0.355), (0.96, 0.96, 0.13), mat, coll)
    bev = abacus.modifiers.new("bevel", "BEVEL")
    bev.width = 0.022
    bev.segments = 2

    for ring, (radius, dz, length, tilt) in enumerate(
        ((0.315, 0.06, 0.24, -0.30), (0.335, 0.18, 0.27, -0.62))
    ):
        count = 8 + ring * 2
        offset = math.pi / count if ring else 0.0
        for k in range(count):
            ang = 2.0 * math.pi * k / count + offset
            leaf = add_leaf("CapLeaf_%d_%d_%d" % (idx, ring, k), coll, mat, length=length)
            leaf.location = (x + radius * math.cos(ang), y + radius * math.sin(ang), z + dz)
            leaf.rotation_euler = Euler((0.0, tilt, ang))

    # 四角涡卷（用小球近似，远看成立即可）
    for sx in (-1, 1):
        for sy in (-1, 1):
            add_cylinder(
                "CapVolute_%d_%d_%d" % (idx, sx, sy),
                (x + sx * 0.44, y + sy * 0.44, z + 0.30),
                0.075,
                0.10,
                mat,
                coll,
                segments=12,
                rot=(math.radians(90), 0, 0),
            )


def build_molding(name, profile, x0, x1, base_y, base_z, sign, mat, coll):
    """把 2D 线脚轮廓 (protrude, dz) 沿 X 挤出成水平线脚。sign 决定凸出方向。"""
    loop = [(base_y + sign * p, base_z + dz) for p, dz in profile]
    return extrude_loop_x(name, loop, x0, x1, mat, coll)


CORNICE_PROFILE = [
    (0.00, 0.00),
    (0.05, 0.00),
    (0.05, 0.13),
    (0.14, 0.155),
    (0.165, 0.29),
    (0.30, 0.335),
    (0.30, 0.45),
    (0.12, 0.50),
    (0.12, 0.57),
    (0.00, 0.61),
]

BASE_PROFILE = [
    (0.00, 0.00),
    (0.14, 0.00),
    (0.14, 0.07),
    (0.20, 0.10),
    (0.20, 0.17),
    (0.10, 0.22),
    (0.10, 0.28),
    (0.00, 0.28),
]


def build_coffered_ceiling(coll, mat, x0, x1, y0, y1, z, nx=9, ny=5, inset=0.16, depth=0.26):
    """藻井顶棚：细分网格 → 逐面内插 → 内面向上凹进 → Solidify。"""
    bm = bmesh.new()
    dx = (x1 - x0) / nx
    dy = (y1 - y0) / ny
    grid = []
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            row.append(bm.verts.new((x0 + i * dx, y0 + j * dy, z)))
        grid.append(row)
    faces = []
    for j in range(ny):
        for i in range(nx):
            faces.append(bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i])))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.inset_individual(bm, faces=faces, thickness=inset, depth=0.0)
    for face in faces:
        for vert in face.verts:
            vert.co.z += depth

    obj = mesh_object("Ceiling_Coffers", bm, coll, mat)
    sol = obj.modifiers.new("solidify", "SOLIDIFY")
    sol.thickness = 0.10
    sol.offset = 1.0
    return obj


def build_arch_moldings(cx, mat, coll, idx):
    """拱券叠层线脚：在主拱环外侧再叠两道递减的拱带。"""
    steps = (
        (0.66, 0.10, 0.30, 0.34),
        (0.78, 0.07, 0.22, 0.30),
    )
    for k, (inner_delta, thickness, y_half, _unused) in enumerate(steps):
        extrude_loop(
            "ArchMold_%d_%d" % (idx, k),
            arch_ring_loop(ARCH_OUT_R + inner_delta, thickness),
            COLUMN_Y - y_half,
            COLUMN_Y + y_half,
            mat,
            coll,
            loc=(cx, 0.0, SPRING_Z),
        )

    # 拱心石
    add_box(
        "Keystone_%d" % idx,
        (cx, COLUMN_Y - 0.30, SPRING_Z + ARCH_OPEN_R + 0.30),
        (0.30, 0.55, 0.55),
        mat,
        coll,
        rot=(0.0, 0.0, math.radians(24)),
    )


# ---------------------------------------------------------------- 主流程
def main() -> int:
    scene = reset_scene()

    # 外部 CC0 PBR 贴图（Poly Haven），缺失时自动回退到程序化材质
    tex = os.path.join(PROJECT_ROOT, "assets", "textures")

    def tex_path(asset, suffix):
        return os.path.join(tex, asset, suffix + ".jpg")

    mat_wall_tex = textured_material(
        "M_WallPlaster",
        tex_path("plaster_stone_wall_02", "diffuse"),
        tex_path("plaster_stone_wall_02", "rough"),
        tex_path("plaster_stone_wall_02", "normal"),
        uv_scale=1.0,
        tint=(0.95, 0.92, 0.90),
    )
    mat_column_tex = textured_material(
        "M_ColumnStone",
        tex_path("old_sandstone_02", "diffuse"),
        tex_path("old_sandstone_02", "rough"),
        tex_path("old_sandstone_02", "normal"),
        uv_scale=1.0,
        tint=(0.95, 0.92, 0.88),
    )
    mat_sand_tex = textured_material(
        "M_SandTex",
        tex_path("coast_sand_02", "diffuse"),
        tex_path("coast_sand_02", "rough"),
        tex_path("coast_sand_02", "normal"),
        uv_scale=0.32,
        tint=(0.95, 0.90, 0.84),
    )

    mat_stone = mat_wall_tex or stone_material("M_Stone", (0.26, 0.23, 0.22), (0.58, 0.53, 0.49), scale=4.0)
    mat_warm_stone = mat_column_tex or stone_material(
        "M_StoneWarm", (0.30, 0.24, 0.20), (0.66, 0.53, 0.42), scale=3.0
    )
    mat_sand = mat_sand_tex or stone_material(
        "M_Sand", (0.36, 0.31, 0.27), (0.66, 0.58, 0.50), roughness=0.94, scale=8.0, bump=0.1
    )
    mat_stone_light = mat_wall_tex or stone_material("M_Stone", (0.30, 0.27, 0.24), (0.62, 0.57, 0.52), scale=4.0)
    mat_dark = stone_material("M_Dark", (0.015, 0.012, 0.020), (0.06, 0.05, 0.06), roughness=0.95, scale=2.0, bump=0.05)
    # 顶棚单独一套暖红暗色，呼应参考图上方的红色檐下
    mat_ceiling = stone_material("M_Ceiling", (0.09, 0.040, 0.035), (0.38, 0.150, 0.120), roughness=0.9, scale=2.0, bump=0.05)
    mat_fog = fog_material("M_Fog", (0.60, 0.50, 0.88), 0.032, anisotropy=0.55)
    print(
        "TEXTURES wall=%s column=%s sand=%s"
        % (bool(mat_wall_tex), bool(mat_column_tex), bool(mat_sand_tex))
    )

    c_arch = collection("architecture")
    c_arcade = collection("arcade")
    c_props = collection("props")
    c_light = collection("lights")
    c_cam = collection("cameras")
    c_fx = collection("fx")

    build_floor(c_arcade, mat_sand)
    build_shell(c_arch, mat_stone, mat_dark, mat_ceiling)
    build_arcade(c_arcade, mat_stone, mat_dark)
    build_props(c_props, mat_warm_stone, mat_dark, mat_sand)
    build_lights(c_light, mat_stone_light)
    build_camera(c_cam)
    build_fog(c_fx, mat_fog)
    configure_render(scene)

    # 贴图材质需要 UV：给所有网格生成盒式投影
    for obj in [o for o in bpy.data.objects if o.type == "MESH"]:
        box_uv(obj, scale=1.0)

    os.makedirs(os.path.dirname(BLEND_PATH), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)

    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    lights = [o for o in bpy.data.objects if o.type == "LIGHT"]
    tris = sum(len(o.data.loop_triangles) if o.data.loop_triangles else len(o.data.polygons) * 2 for o in meshes)
    print(
        "BUILD_OK objects=%d meshes=%d lights=%d approx_tris=%d blend=%s"
        % (len(bpy.data.objects), len(meshes), len(lights), tris, BLEND_PATH)
    )
    return 0




# ======================================================================
# temple2 布局覆盖：按二维占位表重建（取代上面的 build_shell / build_props /
# build_lights / build_camera）。原实现保留在上方，便于对照与回退。
# ======================================================================

BLEND_PATH = os.path.join(PROJECT_ROOT, "scenes", "temple2", "temple2.blend")

# --- 新布局参数（依据占位表）----------------------------------------
PLATFORM_Y0 = 2.00          # 平台前缘（朝大厅一侧）
PLATFORM_Z = 1.25           # 平台高度
FACADE_Y = WALL_Y - 0.30    # 立面内表面
PILASTER_XS = [-6.5, -3.0, 0.5, 4.0, 7.5]
LOWER_NICHE_XS = [-4.75, -1.25, 2.25, 5.75]
UPPER_NICHE_XS = [-4.75, -1.25, 2.25, 5.75]
CORNICE_Z_LOW = 4.95        # 下层檐口
CORNICE_Z_HIGH = 8.85       # 上层檐口


def _niche(name, cx, sill, half_w, spring_h, depth, mat, coll, arch_ratio=1.0):
    """在左墙上挖一个拱形壁龛，并在其后放一个暗腔 + 暖光板。"""
    wall = None
    for obj in coll.objects:
        if obj.name == "Wall_Left":
            wall = obj
            break
    loop = opening_loop(half_w, sill + spring_h)
    # 把开口整体抬到 sill 高度
    loop = [(x, z + sill) for x, z in loop]
    cutter = extrude_loop(name + "_cut", loop, WALL_Y - 0.45, WALL_Y + 0.45, mat, coll)
    if wall is not None:
        boolean_difference(wall, cutter)
    else:
        bpy.data.objects.remove(cutter, do_unlink=True)
    return None


def build_shell(coll, mat_stone, mat_dark, mat_ceiling=None):
    mat_ceil = mat_ceiling or mat_dark

    # ---- 左侧长墙（两层立面）----
    wall = add_box("Wall_Left", (HALL_LEN / 2.0, WALL_Y, HEIGHT / 2.0), (HALL_LEN, 0.6, HEIGHT), mat_stone, coll)
    bpy.context.view_layer.objects.active = wall

    # 下层壁龛（拱形开口 + 后方暖光腔）
    for i, cx in enumerate(LOWER_NICHE_XS):
        loop = [(x, z + PLATFORM_Z) for x, z in opening_loop(1.05, 1.75)]
        cutter = extrude_loop("NicheCutLow_%d" % i, loop, WALL_Y - 0.45, WALL_Y + 0.45, mat_stone, coll,
                              loc=(cx, 0.0, 0.0))
        boolean_difference(wall, cutter)
        # 龛后暗腔
        add_box("NicheCavityLow_%d" % i, (cx, WALL_Y + 0.55, PLATFORM_Z + 1.5), (2.1, 1.1, 3.6), mat_dark, coll)

    # 上层壁龛
    for i, cx in enumerate(UPPER_NICHE_XS):
        loop = [(x, z + 5.55) for x, z in opening_loop(0.72, 1.55)]
        cutter = extrude_loop("NicheCutUp_%d" % i, loop, WALL_Y - 0.45, WALL_Y + 0.45, mat_stone, coll,
                              loc=(cx, 0.0, 0.0))
        boolean_difference(wall, cutter)
        add_box("NicheCavityUp_%d" % i, (cx, WALL_Y + 0.55, 6.9), (1.5, 1.1, 2.6), mat_dark, coll)

    # 壁柱（两层贯通）
    for i, x in enumerate(PILASTER_XS):
        add_box("FacadePilaster_%d" % i, (x, FACADE_Y + 0.12, (PLATFORM_Z + CORNICE_Z_HIGH) / 2.0),
                (0.62, 0.34, CORNICE_Z_HIGH - PLATFORM_Z), mat_stone, coll)
        add_box("PilasterBase_%d" % i, (x, FACADE_Y + 0.10, PLATFORM_Z + 0.15), (0.78, 0.42, 0.30), mat_stone, coll)
        add_box("PilasterCapital_%d" % i, (x, FACADE_Y + 0.10, CORNICE_Z_HIGH - 0.20), (0.82, 0.46, 0.32),
                mat_stone, coll)

    # 两层檐口 + 平台踢脚
    build_molding("CorniceLow", CORNICE_PROFILE, HALL_X0, HALL_LEN, FACADE_Y, CORNICE_Z_LOW, -1.0, mat_stone, coll)
    build_molding("CorniceHigh", CORNICE_PROFILE, HALL_X0, HALL_LEN, FACADE_Y, CORNICE_Z_HIGH, -1.0, mat_stone, coll)
    build_molding("BaseLeft", BASE_PROFILE, HALL_X0, HALL_LEN, FACADE_Y, PLATFORM_Z, -1.0, mat_stone, coll)

    # ---- 抬高平台 + 栏杆 ----
    add_box("Platform", (0.0, (PLATFORM_Y0 + WALL_Y) / 2.0, PLATFORM_Z / 2.0),
            (HALL_LEN + 8.0, WALL_Y - PLATFORM_Y0, PLATFORM_Z), mat_stone, coll)
    add_box("PlatformFace", (0.0, PLATFORM_Y0 - 0.12, PLATFORM_Z / 2.0),
            (HALL_LEN + 8.0, 0.26, PLATFORM_Z + 0.06), mat_stone, coll)

    for i in range(19):
        x = -8.0 + i * 1.0
        add_box("Baluster_%d" % i, (x, PLATFORM_Y0 + 0.10, PLATFORM_Z + 0.42),
                (0.16, 0.16, 0.84), mat_stone, coll)
    add_box("BalustradeRail", (0.0, PLATFORM_Y0 + 0.10, PLATFORM_Z + 0.92),
            (HALL_LEN + 8.0, 0.34, 0.16), mat_stone, coll)

    # ---- 右侧拱廊背墙 / 端墙 ----
    add_box("Wall_Right", (HALL_LEN / 2.0, ARCADE_Y, HEIGHT / 2.0), (HALL_LEN, 0.6, HEIGHT), mat_stone, coll)
    add_box("Wall_End", (HALL_LEN, 0.0, HEIGHT / 2.0), (0.6, 14.0, HEIGHT), mat_stone, coll)
    add_box("Wall_Start", (HALL_X0, 0.0, HEIGHT / 2.0), (0.6, 14.0, HEIGHT), mat_dark, coll)

    # ---- 藻井顶棚 ----
    build_coffered_ceiling(coll, mat_ceil, HALL_X0 + 0.4, HALL_LEN - 0.4, -4.6, 4.4, HEIGHT - 0.15)


def build_props(coll, mat_stone, mat_dark, mat_sand):
    """碎石堆 + 斜躺柱段 + 破碎台阶（参考图：倒塌柱压在小台阶与碎石上）。"""
    rnd = random.Random(SEED)

    # 碎石堆主体（沿平台前缘铺开）
    mound = [
        ((3.2, 1.9, 0.55), (1.25, 1.0, 0.70), 0.9),
        ((4.3, 1.5, 0.48), (1.05, 0.9, 0.62), 1.6),
        ((2.4, 1.2, 0.40), (0.85, 0.75, 0.52), 2.2),
        ((5.1, 2.3, 0.42), (0.9, 0.8, 0.55), 3.1),
        ((3.9, 0.7, 0.34), (0.75, 0.65, 0.42), 4.4),
        ((5.9, 1.3, 0.30), (0.62, 0.58, 0.38), 5.2),
        ((2.0, 2.4, 0.34), (0.7, 0.6, 0.44), 6.0),
        ((6.6, 2.6, 0.26), (0.52, 0.5, 0.32), 7.3),
        ((1.4, 0.9, 0.26), (0.55, 0.48, 0.34), 8.1),
        ((7.4, 1.8, 0.22), (0.44, 0.4, 0.26), 9.4),
    ]
    for i, (loc, scl, s) in enumerate(mound):
        add_rock("Rubble_%02d" % i, loc, scl, mat_stone, coll, seed=int(s * 100) + SEED)

    # 破碎台阶（压在碎石上，朝平台方向）
    for i in range(4):
        add_box("Step_%d" % i, (3.15 + i * 0.30, 1.55, 0.62 + i * 0.30), (0.34, 1.5, 0.30), mat_stone, coll,
                rot=(0.0, -0.12 + i * 0.03, 0.0))

    # 斜躺柱段（从碎石顶斜搭到平台边）
    add_cylinder("FallenColumn", (3.9, 2.0, 1.45), 0.30, 4.4, mat_stone, coll, segments=20,
                 rot=(math.radians(-62.0), math.radians(18.0), math.radians(12.0)))
    add_box("FallenCapital", (2.15, 2.35, 1.05), (0.72, 0.72, 0.34), mat_stone, coll, rot=(0.2, 0.5, 0.35))
    add_cylinder("BrokenDrum", (5.2, 0.9, 0.30), 0.30, 0.8, mat_stone, coll, segments=18, rot=(0.6, 0.9, 0.2))

    # 细碎与散落物
    for i in range(34):
        x = rnd.uniform(0.5, 9.5)
        y = rnd.uniform(-3.0, 3.2)
        sc = rnd.uniform(0.05, 0.16)
        add_rock("Pebble_%02d" % i, (x, y, sc * 0.5), (sc, sc * 0.85, sc * 0.7), mat_stone, coll,
                 seed=int(x * 1000 + y * 77) + SEED, subdiv=1)

    for i in range(14):
        x = rnd.uniform(-2.0, 12.0)
        y = rnd.uniform(-3.4, 2.4)
        sc = rnd.uniform(0.25, 0.55)
        add_rock("Drift_%02d" % i, (x, y, 0.02), (sc * 2.2, sc * 1.6, 0.10), mat_sand, coll,
                 seed=int(x * 31 + y * 17) + SEED, subdiv=1)


def build_lights(coll, mat_light):
    def area(name, loc, size, energy, color, target=None):
        data = bpy.data.lights.new(name, type="AREA")
        data.energy = energy
        data.color = color
        data.size = size
        obj = link(bpy.data.objects.new(name, data), coll)
        obj.location = loc
        if target is not None:
            aim_at(obj, target)
        return obj

    # 壁龛暖光：每个龛内一盏，形成参考图的暖橙色矩形
    for i, cx in enumerate(LOWER_NICHE_XS):
        area("L_NicheLow_%d" % i, (cx, WALL_Y + 0.75, PLATFORM_Z + 1.7), 1.8, 380.0, (1.0, 0.45, 0.14),
             target=(cx, FACADE_Y - 0.4, PLATFORM_Z + 1.2))
    for i, cx in enumerate(UPPER_NICHE_XS):
        area("L_NicheUp_%d" % i, (cx, WALL_Y + 0.75, 6.95), 1.3, 160.0, (1.0, 0.50, 0.20),
             target=(cx, FACADE_Y - 0.4, 6.8))

    # 主光：顶部冷紫
    area("L_Moon", (2.0, -1.0, HEIGHT - 0.9), 9.0, 1500.0, (0.44, 0.40, 1.0), target=(10.0, -1.5, 0.0))
    # 洋红环境（提暗部饱和）
    area("L_AmbientMagenta", (0.0, 1.0, 6.5), 14.0, 420.0, (0.92, 0.44, 1.0), target=(10.0, -2.0, 2.0))
    # 拱廊掠射冷蓝 + 远端纵深
    area("L_RecessBlue", (4.0, ARCADE_Y + 0.45, 2.2), 7.0, 280.0, (0.24, 0.58, 1.0), target=(24.0, ARCADE_Y + 0.6, 2.8))
    area("L_DeepBlue", (24.0, -5.0, 3.4), 8.0, 1500.0, (0.22, 0.52, 1.0), target=(2.0, -1.0, 2.2))
    # 天花极弱暖补光（让藻井有体积）
    area("L_Ceiling", (6.0, 0.0, HEIGHT - 0.9), 14.0, 220.0, (1.0, 0.55, 0.35), target=(6.0, 0.0, HEIGHT - 3.0))

    # 拱脚白灯
    lamp_mat = emission_material("M_ArchLamp", (1.0, 0.96, 0.92), 60.0)
    for idx in range(len(COL_XS) - 1):
        cx = (COL_XS[idx] + COL_XS[idx + 1]) / 2.0
        for side in (-1, 1):
            loc = (cx + side * ARCH_OPEN_R * 0.98, COLUMN_Y + 0.42, SPRING_Z + 0.06)
            bulb = bpy.data.meshes.new("bulb")
            bm = bmesh.new()
            bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.055)
            bm.to_mesh(bulb)
            bm.free()
            bulb.materials.append(lamp_mat)
            ob = link(bpy.data.objects.new("Bulb_%d_%d" % (idx, (side + 1) // 2), bulb), coll)
            ob.location = loc
            ld = bpy.data.lights.new("P_Arch_%d_%d" % (idx, (side + 1) // 2), type="POINT")
            ld.energy = 12.0
            ld.color = (1.0, 0.94, 0.88)
            ld.shadow_soft_size = 0.1
            pl = link(bpy.data.objects.new("PtArch_%d_%d" % (idx, (side + 1) // 2), ld), coll)
            pl.location = loc


def build_camera(coll):
    cam_data = bpy.data.cameras.new("CAM_Main")
    cam_data.lens = 18.0
    cam_data.sensor_width = 36.0
    cam = link(bpy.data.objects.new("CAM_Main", cam_data), coll)
    # 站在平台前缘之外的大厅里
    cam.location = (-5.6, -1.35, 1.95)

    target = link(bpy.data.objects.new("CAM_Target", None), coll)
    target.location = (9.0, 0.9, 4.35)

    con = cam.constraints.new("TRACK_TO")
    con.target = target
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"
    bpy.context.scene.camera = cam

    check_data = bpy.data.cameras.new("CAM_Check")
    check_data.lens = 24.0
    check = link(bpy.data.objects.new("CAM_Check", check_data), coll)
    check.location = (2.0, -2.0, 2.4)
    t2 = link(bpy.data.objects.new("CAM_CheckTarget", None), coll)
    t2.location = (8.0, 3.0, 3.0)
    con2 = check.constraints.new("TRACK_TO")
    con2.target = t2
    con2.track_axis = "TRACK_NEGATIVE_Z"
    con2.up_axis = "UP_Y"
    return cam, check



if __name__ == "__main__":
    sys.exit(main())
