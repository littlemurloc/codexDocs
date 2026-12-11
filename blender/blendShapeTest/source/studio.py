"""Shared lighting, cameras and render settings for the expression proof of concept."""
import math
from pathlib import Path
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "renders"
OUT.mkdir(exist_ok=True)


def point(obj, at):
    obj.rotation_euler = (Vector(at) - obj.location).to_track_quat("-Z", "Y").to_euler()


def camera(name, loc, at, scale):
    data = bpy.data.cameras.new(name)
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = loc
    point(obj, at)
    data.type = "ORTHO"
    data.ortho_scale = scale
    data.clip_start = 0.01
    return obj


def light(name, loc, at, power, color, size):
    data = bpy.data.lights.new(name, "AREA")
    data.energy, data.color, data.size = power, color, size
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = loc
    point(obj, at)


def configure(width=640, height=640, samples=16):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.view_settings.view_transform = "AgX"
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.world = scene.world or bpy.data.worlds.new("Studio")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.09, 0.13, 0.19, 1)
    bg.inputs["Strength"].default_value = 0.55
    return scene


def still(scene, filename, cam, frame=None):
    if frame is not None:
        scene.frame_set(frame)
    scene.camera = cam
    scene.render.filepath = str(OUT / filename)
    bpy.ops.render.render(write_still=True)


def baseline():
    scene = configure(480, 480, 10)
    center = (0, 0, 0.55)
    for i in range(4):
        a = math.radians(i * 90)
        front = Vector((math.sin(a), -math.cos(a), 0))
        right = Vector((math.cos(a), math.sin(a), 0))
        cam = camera(f"Axis {i}", Vector(center) + 3 * front, center, 1.20)
        for obj in list(scene.objects):
            if obj.type == "LIGHT":
                bpy.data.objects.remove(obj, do_unlink=True)
        light("Key", Vector(center) + 2 * front - right + Vector((0, 0, 1.3)), center, 180, (1, .87, .76), 2)
        light("Fill", Vector(center) + 1.2 * front + right, center, 65, (.76, .85, 1), 1.35)
        still(scene, f"01_axis_{i}.png", cam)


if __name__ == "__main__":
    baseline()
