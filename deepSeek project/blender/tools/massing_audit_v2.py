"""白模占位审计 v2：逐构件单独渲染，用 alpha 通道量屏幕矩形。

为什么重写：v1 用"每构件唯一颜色 + 颜色掩膜"，受抗锯齿与同基名合并影响，
个别构件（ceiling_band / aisle_back / fg_column）的掩膜跨越整幅画面，读数不可信。
v2 改为**逐构件隔离渲染**：每次只显示一个构件的全部对象，film_transparent 开启，
用 alpha>0.5 求包围盒。每张 480×270 约 1 秒，25 个构件约 30 秒，读数无二义性。

用法：
    tools\\blender.cmd -b scenes\\shrine\\massing.blend --python tools\\massing_audit_v2.py -- \
        --res 480x270 --work renders/audit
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


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    res = arg(argv, "--res", "480x270")
    rx, ry = (int(v) for v in res.lower().split("x"))
    project_root = os.path.dirname(HERE)
    work = arg(argv, "--work", "renders/audit")
    if not os.path.isabs(work):
        # Blender 里相对路径会解析到 C:\，必须显式拼到项目根目录
        work = os.path.join(project_root, work)
    os.makedirs(work, exist_ok=True)

    import massing

    targets = {p[0]: (p[1], p[2], p[3], p[4]) for p in massing.PRIMS}

    def base_of(name):
        best = None
        for key in targets:
            if name == key or name.startswith(key + "_"):
                if best is None or len(key) > len(best):
                    best = key
        return best

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = 4
    scene.cycles.use_denoising = False
    scene.render.resolution_x = rx
    scene.render.resolution_y = ry
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"

    for ob in [o for o in bpy.data.objects if o.type == "LIGHT"]:
        ob.hide_render = True

    groups = {}
    for ob in [o for o in bpy.data.objects if o.type == "MESH"]:
        base = base_of(ob.name)
        if base:
            groups.setdefault(base, []).append(ob)
    all_meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    ground = [o for o in all_meshes if o.name == "Ground"]
    for g in ground:
        g.hide_render = True

    results = []
    for base, objs in sorted(groups.items()):
        for ob in all_meshes:
            ob.hide_render = True
        for ob in objs:
            ob.hide_render = False
        path = os.path.join(work, "iso_%s.png" % base)
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)

        img = bpy.data.images.load(path, check_existing=False)
        w, h = img.size
        buf = np.empty(w * h * 4, dtype=np.float32)
        img.pixels.foreach_get(buf)
        alpha = buf.reshape(h, w, 4)[::-1, :, 3]
        bpy.data.images.remove(img)

        mask = alpha > 0.5
        if mask.sum() < 20:
            results.append({"prim": base, "status": "missing"})
            continue
        ys, xs = np.where(mask)
        u0, u1 = xs.min() / w, (xs.max() + 1) / w
        v0, v1 = ys.min() / h, (ys.max() + 1) / h
        tgt = targets[base]
        cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
        tu, tv = (tgt[0] + tgt[2]) / 2, (tgt[1] + tgt[3]) / 2
        err = float(np.hypot(cu - tu, cv - tv))
        inter = max(0.0, min(u1, tgt[2]) - max(u0, tgt[0])) * max(0.0, min(v1, tgt[3]) - max(v0, tgt[1]))
        area_got = (u1 - u0) * (v1 - v0)
        area_tgt = (tgt[2] - tgt[0]) * (tgt[3] - tgt[1])
        iou = inter / (area_got + area_tgt - inter + 1e-9)
        results.append({"prim": base, "center_err": round(err, 4), "iou": round(float(iou), 3),
                        "got": [round(v, 3) for v in (u0, v0, u1, v1)],
                        "tgt": [round(v, 3) for v in tgt],
                        "size_err": [round((u1 - u0) - (tgt[2] - tgt[0]), 3),
                                     round((v1 - v0) - (tgt[3] - tgt[1]), 3)]})

    rows = sorted(results, key=lambda r: r.get("center_err", 9))
    print("AUDIT2_TABLE")
    for r in rows:
        if "center_err" in r:
            print("  %-16s err=%.4f iou=%.3f size_err=%s" % (r["prim"], r["center_err"], r["iou"], r["size_err"]))
        else:
            print("  %-16s MISSING" % r["prim"])

    errs = [r["center_err"] for r in rows if "center_err" in r]
    ious = [r["iou"] for r in rows if "center_err" in r]
    over = [r["prim"] for r in rows if r.get("center_err", 0) > 0.05]
    print("AUDIT2_SUMMARY n=%d mean_err=%.4f max_err=%.4f mean_iou=%.3f over_005=%d"
          % (len(errs), float(np.mean(errs)), float(np.max(errs)), float(np.mean(ious)), len(over)))
    print("AUDIT2_OVER %s" % ",".join(over))

    # 输出每项的残差（tgt - got），供自校正使用
    deltas = {}
    for r in rows:
        if "center_err" not in r:
            continue
        g, t = r["got"], r["tgt"]
        deltas[r["prim"]] = [round(t[i] - g[i], 4) for i in range(4)]
    out_json = os.path.join(work, "deltas.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(deltas, f, ensure_ascii=False, indent=2)
    print("AUDIT2_DELTAS %s" % out_json)
    return 0


if __name__ == "__main__":
    sys.exit(main())
