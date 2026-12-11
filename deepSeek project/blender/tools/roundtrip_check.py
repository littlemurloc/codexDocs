"""检查点往返验证：证明「不需要常驻 GUI Blender」这条工作流成立。

两个阶段分别跑在**两个独立进程**里，模拟真实制作节奏：

    # 阶段 1：工厂启动 → 建场景 → 保存工程 → 退出
    blender -b --factory-startup --python roundtrip_check.py -- --mode make --blend out.blend

    # 阶段 2：新开进程 → 只打开保存好的 .blend → 校验 → 渲染 → 退出
    blender -b out.blend --python roundtrip_check.py -- --mode verify --blend out.blend --render out.png

阶段 2 不依赖阶段 1 的任何内存状态：脚本跑完进程就退出，一切靠 .blend 文件本身。
"""
import json
import sys

import bpy

MARK_CUBE = "RT_ProbeCube"
MARK_LIGHT = "RT_ProbeLight"


def argv_list() -> list:
    return sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []


def arg(argv: list, name: str, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


def build_scene() -> None:
    scene = bpy.context.scene
    # 清掉工厂场景里除相机以外的对象，避免误判
    for obj in [o for o in scene.objects if o.type != "CAMERA"]:
        bpy.data.objects.remove(obj, do_unlink=True)

    bpy.ops.mesh.primitive_cube_add(size=2.0, location=(0.0, 0.0, 1.0))
    cube = bpy.context.active_object
    cube.name = MARK_CUBE
    mat = bpy.data.materials.new("RT_ProbeMat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.6, 0.25, 0.1, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.6
    cube.data.materials.append(mat)

    light_data = bpy.data.lights.new(MARK_LIGHT, type="AREA")
    light_data.energy = 800.0
    light_data.size = 4.0
    light = bpy.data.objects.new(MARK_LIGHT, light_data)
    light.location = (3.5, -3.5, 5.0)
    light.rotation_euler = (0.65, 0.0, 0.8)
    scene.collection.objects.link(light)

    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = 24
    scene.render.resolution_x = 320
    scene.render.resolution_y = 320


def verify(render_path: str | None) -> dict:
    scene = bpy.context.scene
    info = {
        "file": bpy.data.filepath,
        "objects": sorted(o.name for o in scene.objects),
        "cube_present": MARK_CUBE in scene.objects,
        "light_present": MARK_LIGHT in scene.objects,
        "materials": sorted(m.name for m in bpy.data.materials),
        "engine": scene.render.engine,
        "samples": getattr(scene.cycles, "samples", None),
        "resolution": [scene.render.resolution_x, scene.render.resolution_y],
        "active_camera": scene.camera.name if scene.camera else None,
    }

    cube = scene.objects.get(MARK_CUBE)
    if cube:
        info["cube_location"] = [round(v, 3) for v in cube.location]
        info["cube_material"] = cube.data.materials[0].name if cube.data.materials else None

    if render_path:
        scene.render.image_settings.file_format = "PNG"
        scene.render.filepath = render_path
        import os
        import time

        started = time.time()
        bpy.ops.render.render(write_still=True)
        info["render"] = {
            "path": render_path,
            "bytes": os.path.getsize(render_path) if os.path.exists(render_path) else 0,
            "seconds": round(time.time() - started, 2),
        }
    return info


def main() -> int:
    argv = argv_list()
    mode = arg(argv, "--mode", "verify")
    blend = arg(argv, "--blend")
    render_path = arg(argv, "--render")

    if mode == "make":
        build_scene()
        if not bpy.ops.wm.save_as_mainfile(filepath=blend):
            print("RT_FAIL=save_failed")
            return 1
        print("RT_JSON=" + json.dumps({"mode": "make", "saved": blend}, ensure_ascii=False))
        return 0

    info = verify(render_path)
    print("RT_JSON=" + json.dumps({"mode": "verify", **info}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
