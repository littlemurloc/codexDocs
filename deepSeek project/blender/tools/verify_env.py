"""环境验证脚本：在目标 Blender 版本上采集可复现的环境事实，并做一次最小渲染烟雾测试。

用法:
    blender -b --factory-startup --python verify_env.py -- [--render <out.png>]

只读取信息 + 可选渲染一张 256x256 的烟雾测试图；不修改用户配置、不写 .blend。
输出为一行以 ENV_JSON= 前缀的 JSON，便于机器解析与写入工作记录。
"""
import json
import os
import sys

import bpy


def enum_ids(rna_prop) -> list:
    try:
        return [item.identifier for item in rna_prop.enum_items]
    except Exception:
        return []


def cycles_devices() -> list:
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.get_devices()
        return [
            {
                "name": d.name,
                "type": d.type,
                "use": bool(d.use),
            }
            for d in prefs.devices
        ]
    except Exception as exc:  # cycles 未启用或接口变化
        return [{"error": repr(exc)}]


def color_management() -> dict:
    scene = bpy.context.scene
    vs = scene.view_settings
    return {
        "view_transform": vs.view_transform,
        "look": vs.look,
        # 5.x 中 display_device 挂在 scene.display_settings 上，
        # 而不是 ColorManagedViewSettings（4.2 的老写法会 AttributeError）
        "display_device": scene.display_settings.display_device,
        "options_transform": enum_ids(
            bpy.types.ColorManagedViewSettings.bl_rna.properties["view_transform"]
        ),
    }


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    render_path = None
    if "--render" in argv:
        render_path = argv[argv.index("--render") + 1]
    forced_engine = argv[argv.index("--engine") + 1] if "--engine" in argv else None

    import platform

    info = {
        "blender_version": bpy.app.version_string,
        "blender_version_tuple": list(bpy.app.version),
        "build_hash": bpy.app.build_hash.decode() if isinstance(bpy.app.build_hash, bytes) else bpy.app.build_hash,
        "build_platform": bpy.app.build_platform.decode() if isinstance(bpy.app.build_platform, bytes) else bpy.app.build_platform,
        "build_type": bpy.app.build_options.build_type if hasattr(bpy.app.build_options, "build_type") else None,
        "python": platform.python_version(),
        "os": platform.platform(),
        "exe": bpy.app.binary_path,
        "resource_paths": {
            "user": bpy.utils.resource_path("USER"),
            "config": bpy.utils.resource_path("LOCAL"),
            "system": bpy.utils.resource_path("SYSTEM"),
        },
        "engines": enum_ids(bpy.types.RenderSettings.bl_rna.properties["engine"]),
        "cycles_devices": cycles_devices(),
        "color_management": color_management(),
        "extensions_repos": [r.module for r in bpy.context.preferences.extensions.repos]
        if hasattr(bpy.context.preferences, "extensions")
        else [],
    }

    if render_path:
        scene = bpy.context.scene
        # 工厂启动场景自带相机与立方体；补一盏灯，用最低成本确认渲染链路
        if not any(o.type == "LIGHT" for o in scene.objects):
            light_data = bpy.data.lights.new("SmokeLight", type="AREA")
            light_data.energy = 500.0
            light = bpy.data.objects.new("SmokeLight", light_data)
            light.location = (3.0, -3.0, 4.0)
            scene.collection.objects.link(light)

        # 注意：engine 的动态枚举在 5.x 中不会列出 CYCLES（只列静态 BLENDER_EEVEE），
        # 因此这里用显式 --engine 覆盖，而不是靠枚举猜测。
        if forced_engine:
            engine = forced_engine
        elif "CYCLES" in info["engines"]:
            engine = "CYCLES"
        else:
            engine = info["engines"][0]
        scene.render.engine = engine
        scene.render.resolution_x = 256
        scene.render.resolution_y = 256
        scene.render.resolution_percentage = 100
        scene.render.image_settings.file_format = "PNG"
        if engine == "CYCLES":
            scene.cycles.samples = 16
            scene.cycles.device = "GPU"
        else:
            scene.eevee.taa_render_samples = 8
        os.makedirs(os.path.dirname(render_path) or ".", exist_ok=True)
        scene.render.filepath = render_path

        import time

        started = time.time()
        bpy.ops.render.render(write_still=True)
        info["smoke_render"] = {
            "engine": engine,
            "path": render_path,
            "bytes": os.path.getsize(render_path) if os.path.exists(render_path) else 0,
            "seconds": round(time.time() - started, 2),
        }

    print("ENV_JSON=" + json.dumps(info, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
