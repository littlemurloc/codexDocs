"""反解「相机 + 各体量位置 + 各体量朝向」，直接读写 layout.json。

用法：
    <blender-python> scenes\\shrine\\solve2.py

变量包含每个体量的 yaw（朝向）——这是上一版最大的缺口：白模一片正对镜头的
平板，无法判断朝向是否与原图一致。
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import frame as F  # noqa: E402

SENSOR_W = 36.0
ASPECT = 16.0 / 9.0
SENSOR_H = SENSOR_W / ASPECT

# (初始, 步长, 下界, 上界)
PARAMS = {
    "cam_x": (-9.0, 1.5, -16.0, -2.0),
    "cam_y": (-2.0, 1.0, -8.0, 4.0),
    "cam_z": (1.50, 0.20, 1.40, 2.10),
    "cam_yaw": (-3.0, 2.0, -25.0, 20.0),
    "cam_pitch": (11.0, 2.0, 2.0, 20.0),
    "lens": (24.0, 1.5, 14.0, 30.0),
    "aed_x": (5.0, 1.5, 0.0, 16.0),
    "aed_y": (2.3, 1.2, -4.0, 8.0),
    "aed_yaw": (0.0, 5.0, -45.0, 45.0),
    "arc_x": (5.75, 1.5, -2.0, 14.0),
    "arc_y": (-6.2, 1.2, -12.0, -1.0),
    "arc_yaw": (0.0, 5.0, -45.0, 45.0),
    "arc_bay": (4.4, 1.0, 2.5, 8.0),
    "fg_x": (6.0, 1.5, -2.0, 12.0),
    "fg_y": (7.1, 1.0, 2.0, 12.0),
}

# 目标点（由 docs/METHOD_识图.md 的网格读数得来）
TARGETS = {
    "entab_far": (0.135, 0.325),
    "entab_near": (0.400, 0.360),
    "niche_left": (0.185, 0.500),
    "niche_right": (0.265, 0.525),
    "niche_sill": (0.185, 0.615),
    "col_near_base": (0.635, 0.870),
    "col_near_cap": (0.635, 0.390),
    "col_mid_base": (0.470, 0.900),
    "arch_apex": (0.750, 0.130),
    "fg_col": (0.040, 0.500),
}


def build_points(p):
    L = F.load()
    a = dict(L["aedicula"])
    a["loc"] = [p["aed_x"], p["aed_y"], 0.0]
    a["yaw"] = p["aed_yaw"]
    ar = dict(L["arcade"])
    ar["loc"] = [p["arc_x"], p["arc_y"], 0.0]
    ar["yaw"] = p["arc_yaw"]
    ar["bay"] = p["arc_bay"]
    fg = {"loc": [p["fg_x"], p["fg_y"], 0.0]}

    w, d = a["width"], a["depth"]
    pz, ez0, ez1 = a["platform_z"], a["entab_z"][0], a["entab_z"][1]
    nw, nh = a["niche_w"], a["niche_h"]
    bay, spring = ar["bay"], ar["spring"]

    return {
        "entab_far": F.local_to_world(a, w / 2.0, -d / 2.0, ez1),
        "entab_near": F.local_to_world(a, -w / 2.0, -d / 2.0, ez1),
        "niche_left": F.local_to_world(a, a["niche_off"][1], -d / 2.0, pz + nh / 2.0),
        "niche_right": F.local_to_world(a, a["niche_off"][0], -d / 2.0, pz + nh / 2.0),
        "niche_sill": F.local_to_world(a, a["niche_off"][1], -d / 2.0, pz),
        "col_near_base": F.local_to_world(ar, 0.0, 0.0, 0.3),
        "col_near_cap": F.local_to_world(ar, 0.0, 0.0, spring),
        "col_mid_base": F.local_to_world(ar, bay, 0.0, 0.3),
        "arch_apex": F.local_to_world(ar, -bay / 2.0, 0.0, spring + bay / 2.0),
        "fg_col": (fg["loc"][0], fg["loc"][1], 5.0),
    }


def project(p, point):
    yaw = math.radians(p["cam_yaw"])
    pitch = math.radians(p["cam_pitch"])
    f = (math.cos(yaw) * math.cos(pitch), math.sin(yaw) * math.cos(pitch), math.sin(pitch))
    r = (f[1], -f[0], 0.0)
    norm = math.hypot(r[0], r[1])
    r = (r[0] / norm, r[1] / norm, 0.0)
    u = (r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0])

    cam = (p["cam_x"], p["cam_y"], p["cam_z"])
    v = (point[0] - cam[0], point[1] - cam[1], point[2] - cam[2])
    z_c = sum(v[i] * f[i] for i in range(3))
    if z_c <= 0.2:
        return None
    x_c = sum(v[i] * r[i] for i in range(3))
    y_c = sum(v[i] * u[i] for i in range(3))
    tan_h = (SENSOR_W / 2.0) / p["lens"]
    tan_v = (SENSOR_H / 2.0) / p["lens"]
    return 0.5 + (x_c / z_c) / (2 * tan_h), 0.5 - (y_c / z_c) / (2 * tan_v)


def cost(p):
    pts = build_points(p)
    total = 0.0
    for key, (tu, tv) in TARGETS.items():
        proj = project(p, pts[key])
        if proj is None:
            return float("inf")
        total += (proj[0] - tu) ** 2 + (proj[1] - tv) ** 2
    return total


def main() -> int:
    p = {k: v[0] for k, v in PARAMS.items()}
    steps = {k: v[1] for k, v in PARAMS.items()}
    best = cost(p)
    print("COST_START %.5f" % best)

    for _ in range(80):
        improved = False
        for key in PARAMS:
            for sign in (+1.0, -1.0):
                trial = dict(p)
                lo, hi = PARAMS[key][2], PARAMS[key][3]
                trial[key] = min(hi, max(lo, p[key] + sign * steps[key]))
                c = cost(trial)
                if c < best - 1e-9:
                    p, best = trial, c
                    improved = True
        if not improved:
            for key in steps:
                steps[key] *= 0.5
            if max(steps.values()) < 1e-4:
                break

    print("COST_FINAL %.5f" % best)

    # 写回 layout.json
    L = F.load()
    L["camera"]["loc"] = [round(p["cam_x"], 3), round(p["cam_y"], 3), round(p["cam_z"], 3)]
    L["camera"]["lens"] = round(p["lens"], 2)
    L["camera"]["target"] = [
        round(p["cam_x"] + 20 * math.cos(math.radians(p["cam_yaw"])) * math.cos(math.radians(p["cam_pitch"])), 3),
        round(p["cam_y"] + 20 * math.sin(math.radians(p["cam_yaw"])) * math.cos(math.radians(p["cam_pitch"])), 3),
        round(p["cam_z"] + 20 * math.sin(math.radians(p["cam_pitch"])), 3),
    ]
    L["aedicula"]["loc"] = [round(p["aed_x"], 3), round(p["aed_y"], 3), 0.0]
    L["aedicula"]["yaw"] = round(p["aed_yaw"], 2)
    L["arcade"]["loc"] = [round(p["arc_x"], 3), round(p["arc_y"], 3), 0.0]
    L["arcade"]["yaw"] = round(p["arc_yaw"], 2)
    L["arcade"]["bay"] = round(p["arc_bay"], 3)
    L["fg_column"]["loc"] = [round(p["fg_x"], 3), round(p["fg_y"], 3), 0.0]
    F.save(L)

    pts = build_points(p)
    worst = 0.0
    print("RESIDUALS:")
    for key, (tu, tv) in TARGETS.items():
        proj = project(p, pts[key])
        if proj is None:
            print("  %-14s FAIL" % key)
            continue
        err = math.hypot(proj[0] - tu, proj[1] - tv)
        worst = max(worst, err)
        print("  %-14s target(%.3f,%.3f) got(%.3f,%.3f) err %.3f" % (key, tu, tv, proj[0], proj[1], err))
    print("WORST_ERR %.3f" % worst)
    print("SOLVED: cam=(%.2f,%.2f,%.2f) yaw=%.1f pitch=%.1f lens=%.1f" %
          (p["cam_x"], p["cam_y"], p["cam_z"], p["cam_yaw"], p["cam_pitch"], p["lens"]))
    print("SOLVED: aed=(%.2f,%.2f) yaw=%.1f | arc=(%.2f,%.2f) yaw=%.1f bay=%.2f | fg=(%.2f,%.2f)" %
          (p["aed_x"], p["aed_y"], p["aed_yaw"], p["arc_x"], p["arc_y"], p["arc_yaw"], p["arc_bay"],
           p["fg_x"], p["fg_y"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
