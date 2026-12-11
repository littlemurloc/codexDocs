"""生成 scenes/temple2/build.py：复用 temple 的工具与材质代码，替换布局函数。

做法：拷贝 temple/build.py，然后在 `if __name__` 之前插入一组同名函数覆盖
（build_shell / build_props / build_lights / build_camera），并把 BLEND_PATH 指向 temple2。
因为 main() 在调用时才查全局名，覆盖生效；原函数的代码保留在文件里便于对照。

布局依据：docs/METHOD_识图.md 第 3 节的二维占位表（网格读数 ±0.01）。
"""
import io
import os

SRC = os.path.join("scenes", "temple", "build.py")
DST = os.path.join("scenes", "temple2", "build.py")

OVERRIDE = '''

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


'''


def main() -> int:
    with io.open(SRC, encoding="utf-8") as f:
        src = f.read()
    marker = 'if __name__ == "__main__":'
    assert marker in src, "找不到 __main__ 块"
    out = src.replace(marker, OVERRIDE + "\n" + marker, 1)
    os.makedirs(os.path.dirname(DST), exist_ok=True)
    with io.open(DST, "w", encoding="utf-8") as f:
        f.write(out)
    print("GEN_OK %s bytes=%d" % (DST, len(out)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
