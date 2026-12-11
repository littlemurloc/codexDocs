"""共享布局框架：blockout.py 与 solve.py 都读同一份 layout.json。

设计要点：每个体量都有自己的局部坐标系（origin + yaw），几何在局部建，
再整体旋转平移。这样「朝向」也能被求解器优化，而不是写死正对镜头。
"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
LAYOUT_PATH = os.path.join(HERE, "layout.json")

DEFAULT = {
    "camera": {"loc": [-9.0, -2.0, 1.45], "target": [11.0, -3.0, 5.4], "lens": 24.0},
    "aedicula": {
        "loc": [5.0, 2.3, 0.0],
        "yaw": 0.0,
        "width": 5.4,
        "depth": 1.6,
        "platform_z": 1.55,
        "entab_z": [5.35, 6.15],
        "pediment_top": 7.45,
        "niche_off": [-1.30, 1.30],
        "niche_w": 2.05,
        "niche_h": 3.55,
    },
    "arcade": {
        "loc": [5.75, -6.2, 0.0],
        "yaw": 0.0,
        "bay": 4.4,
        "spring": 6.45,
        "col_r": 0.46,
        "offset": 0.0,
    },
    # 转角后的第二段拱廊：从转角柱向画面右侧延伸（横跨视线）
    "arcade_b": {
        "loc": [5.75, -6.2, 0.0],
        "yaw": 90.0,
        "bay": 5.6,
        "spring": 6.45,
        "col_r": 0.52,
        "offset": 0.0,
    },
    "fg_column": {"loc": [6.0, 7.1, 0.0], "r": 0.62, "h": 9.5},
    "rubble": {"loc": [3.6, 1.7, 0.0], "radius": 1.7},
}


def load():
    if os.path.exists(LAYOUT_PATH):
        with open(LAYOUT_PATH, encoding="utf-8") as f:
            data = json.load(f)
        # 补全缺失键（向后兼容）
        def merge(dst, src):
            for k, v in src.items():
                if k not in dst:
                    dst[k] = v
                elif isinstance(v, dict):
                    merge(dst[k], v)
        merge(data, DEFAULT)
        return data
    return json.loads(json.dumps(DEFAULT))


def save(data):
    with open(LAYOUT_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def local_to_world(block, lx, ly, lz):
    """把体量局部坐标 (lx, ly, lz) 变换到世界坐标。"""
    ox, oy, oz = block["loc"]
    yaw = math.radians(block.get("yaw", 0.0))
    c, s = math.cos(yaw), math.sin(yaw)
    wx = ox + lx * c - ly * s
    wy = oy + lx * s + ly * c
    wz = oz + lz
    return wx, wy, wz
