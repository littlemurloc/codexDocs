"""白模审计：把每个构件渲成唯一颜色，量出实际屏幕矩形，与测量表比对。

产出：
    每个构件的中心误差（归一化）与 IoU
    汇总：平均中心误差、最大误差、平均 IoU

这是白模阶段的客观验收工具——替代"我看着像"，直接回答「占位残差多大」。

用法：
    tools\\blender.cmd -b scenes\\shrine\\massing.blend --python tools\\massing_audit.py -- \
        --out renders/audit_mass.png --res 640x360
"""
import json
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SHRINE = os.path.join(os.path.dirname(HERE), "scenes", "shrine")
sys.path.insert(0, SHRINE)


def arg(argv, name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


def color_for(idx):
    """用索引编码配色：R/G 各 16 级，避免任何颜色碰撞。"""
    a = (idx % 16 + 1) / 18.0
    b = (idx // 16 % 16 + 1) / 18.0
    return (a, b, 0.55)


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    out = arg(argv, "--out", "renders/audit_mass.png")
    res = arg(argv, "--res", "640x360")
    rx, ry = (int(v) for v in res.lower().split("x"))

    import massing  # 只取 PRIMS 表，不会执行建模

    targets = {p[0]: (p[1], p[2], p[3], p[4]) for p in massing.PRIMS}

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = 8
    scene.cycles.use_denoising = False
    scene.render.resolution_x = rx
    scene.render.resolution_y = ry
    scene.view_settings.view_transform = "Standard"
    scene.render.film_transparent = False

    world = scene.world
    if world and world.use_nodes:
        bg = world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)
            bg.inputs["Strength"].default_value = 0.0

    # 关掉灯光（只用自发光识别）
    for ob in [o for o in bpy.data.objects if o.type == "LIGHT"]:
        ob.hide_render = True

    # 每个对象分配唯一颜色；按“最长匹配前缀”归属到 PRIMS 条目
    def base_of(name):
        best = None
        for key in targets:
            if name == key or name.startswith(key + "_"):
                if best is None or len(key) > len(best):
                    best = key
        return best

    objs = []
    for i, ob in enumerate([o for o in bpy.data.objects if o.type == "MESH"], start=1):
        col = color_for(i)
        mat = bpy.data.materials.new("A_" + ob.name)
        mat.use_nodes = True
        nt = mat.node_tree
        for node in list(nt.nodes):
            if node.type != "OUTPUT_MATERIAL":
                nt.nodes.remove(node)
        out_node = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (*col, 1.0)
        em.inputs["Strength"].default_value = 1.0
        nt.links.new(em.outputs["Emission"], out_node.inputs["Surface"])
        ob.data.materials.clear()
        ob.data.materials.append(mat)
        objs.append((ob.name, base_of(ob.name), col))

    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)

    img = bpy.data.images.load(out, check_existing=False)
    w, h = img.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    arr = buf.reshape(h, w, 4)[::-1]  # 上到下
    # 图片存的是 sRGB 编码值，比色前先转回线性
    c_lin = arr[..., :3]
    arr_lin = np.where(c_lin <= 0.04045, c_lin / 12.92, ((c_lin + 0.055) / 1.055) ** 2.4)
    arr = np.concatenate([arr_lin, arr[..., 3:4]], axis=2)

    def rect_for(color):
        c = np.array(color, dtype=np.float32)
        dist = np.abs(arr[..., :3] - c).max(axis=2)
        mask = dist < 0.025
        if mask.sum() < 12:
            return None
        ys, xs = np.where(mask)
        return xs.min() / w, ys.min() / h, (xs.max() + 1) / w, (ys.max() + 1) / h, mask

    results = []
    by_base = {}
    for name, base, col in objs:
        if base not in targets:
            continue
        by_base.setdefault(base, []).append(col)

    for base, cols in by_base.items():
        got = None
        for col in cols:
            r = rect_for(col)
            if r is None:
                continue
            if got is None:
                got = r
            else:
                u0 = min(got[0], r[0]); v0 = min(got[1], r[1])
                u1 = max(got[2], r[2]); v1 = max(got[3], r[3])
                got = (u0, v0, u1, v1, None)
        tgt = targets[base]
        if got is None:
            results.append({"prim": base, "status": "missing"})
            continue
        u0, v0, u1, v1, mask = got
        cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
        tu, tv = (tgt[0] + tgt[2]) / 2, (tgt[1] + tgt[3]) / 2
        err = float(np.hypot(cu - tu, cv - tv))
        # IoU
        inter = max(0.0, min(u1, tgt[2]) - max(u0, tgt[0])) * max(0.0, min(v1, tgt[3]) - max(v0, tgt[1]))
        area_got = (u1 - u0) * (v1 - v0)
        area_tgt = (tgt[2] - tgt[0]) * (tgt[3] - tgt[1])
        iou = inter / (area_got + area_tgt - inter + 1e-9)
        results.append({"prim": base, "obj": name, "center_err": round(err, 4),
                        "iou": round(float(iou), 3), "got": [round(v, 3) for v in (u0, v0, u1, v1)],
                        "tgt": [round(v, 3) for v in tgt]})

    dedup = {}
    for r in results:
        key = r["prim"]
        if "center_err" not in r:
            dedup.setdefault(key, r)
            continue
        if key not in dedup or r["iou"] > dedup[key].get("iou", -1):
            dedup[key] = r

    rows = sorted(dedup.values(), key=lambda r: r.get("center_err", 9))
    print("AUDIT_TABLE")
    for r in rows:
        if "center_err" in r:
            print("  %-16s center_err=%.4f iou=%.3f got=%s tgt=%s"
                  % (r["prim"], r["center_err"], r["iou"], r["got"], r["tgt"]))
        else:
            print("  %-16s MISSING" % r["prim"])

    errs = [r["center_err"] for r in rows if "center_err" in r]
    ious = [r["iou"] for r in rows if "center_err" in r]
    if errs:
        print("AUDIT_SUMMARY n=%d mean_err=%.4f max_err=%.4f mean_iou=%.3f"
              % (len(errs), float(np.mean(errs)), float(np.max(errs)), float(np.mean(ious))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
