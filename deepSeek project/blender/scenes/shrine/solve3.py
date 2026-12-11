"""反解 v3：相机 + 体量位置 + 体量朝向 + 立面宽度，直接读写 layout.json。

相对 v2 的修正：
- 立面的局部坐标系改为「正面 -X、宽度沿 Y」，与 blockout3.py 一致
  （v2 里龛开在 -Y 侧，旋转后朝向错误）
- 立面朝向加先验边界 ±20°（参考图中立面几乎正对镜头）
- 增加立面宽度作为变量
- 输出「是否撞边界」的诊断，撞边界说明模型结构不够，而不是解对了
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

PARAMS = {
    "cam_x": (-9.0, 1.5, -18.0, -1.0),
    "cam_y": (-2.0, 1.0, -9.0, 5.0),
    "cam_z": (1.50, 0.20, 1.10, 2.10),
    "cam_yaw": (-3.0, 2.0, -30.0, 20.0),
    "cam_pitch": (11.0, 2.0, 2.0, 20.0),
    "lens": (24.0, 1.5, 14.0, 32.0),
    "aed_x": (5.0, 1.5, 0.0, 18.0),
    "aed_y": (2.3, 1.2, -4.0, 9.0),
    "aed_yaw": (0.0, 4.0, -20.0, 20.0),
    "aed_w": (6.0, 1.0, 4.0, 12.0),
    "arc_x": (5.75, 1.5, -2.0, 16.0),
    "arc_y": (-6.2, 1.2, -14.0, -1.0),
    "arc_yaw": (0.0, 5.0, -60.0, 60.0),
    "arc_bay": (4.4, 1.0, 2.5, 9.0),
    "arcb_x": (5.75, 1.5, -2.0, 16.0),
    "arcb_y": (-6.2, 1.2, -14.0, 0.0),
    "arcb_yaw": (90.0, 6.0, 45.0, 135.0),
    "arcb_bay": (5.6, 1.2, 3.0, 11.0),
    "fg_x": (6.0, 1.5, -2.0, 14.0),
    "fg_y": (7.1, 1.0, 2.0, 14.0),
}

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
    "apex_b": (0.880, 0.120),
    "fg_col": (0.040, 0.500),
}


def blocks(p):
    L = F.load()
    a = dict(L["aedicula"])
    a["loc"] = [p["aed_x"], p["aed_y"], 0.0]
    a["yaw"] = p["aed_yaw"]
    a["width"] = p["aed_w"]
    ar = dict(L["arcade"])
    ar["loc"] = [p["arc_x"], p["arc_y"], 0.0]
    ar["yaw"] = p["arc_yaw"]
    ar["bay"] = p["arc_bay"]
    arb = dict(L["arcade_b"])
    arb["loc"] = [p["arcb_x"], p["arcb_y"], 0.0]
    arb["yaw"] = p["arcb_yaw"]
    arb["bay"] = p["arcb_bay"]
    return L, a, ar, arb


def build_points(p):
    L, a, ar, arb = blocks(p)
    w, d = a["width"], a["depth"]
    pz, ez0, ez1 = a["platform_z"], a["entab_z"][0], a["entab_z"][1]
    nh = a["niche_h"]
    offs = a["niche_off"]
    bay, spring = ar["bay"], ar["spring"]
    bb, bs = arb["bay"], arb["spring"]

    return {
        "entab_far": F.local_to_world(a, -d / 2.0, w / 2.0, ez1),
        "entab_near": F.local_to_world(a, -d / 2.0, -w / 2.0, ez1),
        "niche_left": F.local_to_world(a, -d / 2.0, offs[1], pz + nh / 2.0),
        "niche_right": F.local_to_world(a, -d / 2.0, offs[0], pz + nh / 2.0),
        "niche_sill": F.local_to_world(a, -d / 2.0, offs[1], pz),
        "col_near_base": F.local_to_world(ar, 0.0, 0.0, 0.3),
        "col_near_cap": F.local_to_world(ar, 0.0, 0.0, spring),
        "col_mid_base": F.local_to_world(ar, bay, 0.0, 0.3),
        "arch_apex": F.local_to_world(ar, -bay / 2.0, 0.0, spring + bay / 2.0),
        "apex_b": F.local_to_world(arb, bb / 2.0, 0.0, bs + bb / 2.0),
        "fg_col": (p["fg_x"], p["fg_y"], 5.0),
    }


def project(p, point):
    yaw = math.radians(p["cam_yaw"])
    pitch = math.radians(p["cam_pitch"])
    f = (math.cos(yaw) * math.cos(pitch), math.sin(yaw) * math.cos(pitch), math.sin(pitch))
    r = (f[1], -f[0], 0.0)
    n = math.hypot(r[0], r[1])
    if n < 1e-9:
        return None
    r = (r[0] / n, r[1] / n, 0.0)
    u = (r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0])
    cam = (p["cam_x"], p["cam_y"], p["cam_z"])
    v = (point[0] - cam[0], point[1] - cam[1], point[2] - cam[2])
    z_c = v[0] * f[0] + v[1] * f[1] + v[2] * f[2]
    if z_c <= 0.2:
        return None
    x_c = v[0] * r[0] + v[1] * r[1] + v[2] * r[2]
    y_c = v[0] * u[0] + v[1] * u[1] + v[2] * u[2]
    th = (SENSOR_W / 2.0) / p["lens"]
    tv = (SENSOR_H / 2.0) / p["lens"]
    return 0.5 + (x_c / z_c) / (2 * th), 0.5 - (y_c / z_c) / (2 * tv)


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

    for _ in range(90):
        improved = False
        for key in PARAMS:
            for sign in (1.0, -1.0):
                lo, hi = PARAMS[key][2], PARAMS[key][3]
                trial = dict(p)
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

    # 边界诊断
    at_bound = [k for k, v in PARAMS.items() if abs(p[k] - v[2]) < 1e-3 or abs(p[k] - v[3]) < 1e-3]

    L, a, ar, arb = blocks(p)
    L["camera"]["loc"] = [round(p["cam_x"], 3), round(p["cam_y"], 3), round(p["cam_z"], 3)]
    L["camera"]["lens"] = round(p["lens"], 2)
    L["camera"]["target"] = [
        round(p["cam_x"] + 20 * math.cos(math.radians(p["cam_yaw"])) * math.cos(math.radians(p["cam_pitch"])), 3),
        round(p["cam_y"] + 20 * math.sin(math.radians(p["cam_yaw"])) * math.cos(math.radians(p["cam_pitch"])), 3),
        round(p["cam_z"] + 20 * math.sin(math.radians(p["cam_pitch"])), 3),
    ]
    L["aedicula"]["loc"] = [round(p["aed_x"], 3), round(p["aed_y"], 3), 0.0]
    L["aedicula"]["yaw"] = round(p["aed_yaw"], 2)
    L["aedicula"]["width"] = round(p["aed_w"], 3)
    L["arcade"]["loc"] = [round(p["arc_x"], 3), round(p["arc_y"], 3), 0.0]
    L["arcade"]["yaw"] = round(p["arc_yaw"], 2)
    L["arcade"]["bay"] = round(p["arc_bay"], 3)
    L["arcade_b"]["loc"] = [round(p["arcb_x"], 3), round(p["arcb_y"], 3), 0.0]
    L["arcade_b"]["yaw"] = round(p["arcb_yaw"], 2)
    L["arcade_b"]["bay"] = round(p["arcb_bay"], 3)
    L["fg_column"]["loc"] = [round(p["fg_x"], 3), round(p["fg_y"], 3), 0.0]
    F.save(L)

    pts = build_points(p)
    worst = 0.0
    print("COST_FINAL %.5f" % best)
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
    print("AT_BOUND %s" % (",".join(at_bound) if at_bound else "none"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
