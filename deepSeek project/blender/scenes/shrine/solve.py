"""用参考图的测量点反解「相机 + 构件位置」（不需要渲染，纯几何求解）。

思路：
    已知若干 3D 特征点（由布局参数表达）与它们在参考图上的归一化坐标，
    用坐标下降法最小化重投影误差，得到相机参数与构件位置。

用法：
    tools\\blender.cmd -b --factory-startup --python scenes\\shrine\\solve.py

求解结果需手工写回 blockout.py 的常量（脚本会打印可直接粘贴的数值）。
"""
import math
import sys

# ---- 固定量（不参与求解）--------------------------------------------
AED_Y0, AED_Y1 = -0.4, 5.0
PLATFORM_Z = 1.55
ENTAB_Z0, ENTAB_Z1 = 5.35, 6.15
ARC_SPRING = 6.45
ARC_R = 2.4
NICHE_YS = (1.15, 3.75)
NICHE_MID_Z = PLATFORM_Z + 1.8
SENSOR_W = 36.0
ASPECT = 16.0 / 9.0
SENSOR_H = SENSOR_W / ASPECT

# ---- 待求参数及其初值 / 步长 -----------------------------------------
# (初值, 步长, 下界, 上界) —— 加物理边界，避免解出相机钻地或柱子跑到身后
PARAMS = {
    "cam_x": (-4.0, 1.5, -9.0, 1.0),
    "cam_y": (1.0, 1.0, -3.0, 4.5),
    "cam_z": (1.78, 0.25, 1.45, 2.20),
    "yaw": (8.0, 2.0, -6.0, 26.0),
    "pitch": (9.0, 2.0, 1.0, 22.0),
    "lens": (18.0, 1.5, 14.0, 26.0),
    "aed_x": (11.0, 2.0, 5.0, 20.0),
    "arc_x1": (4.0, 2.0, -3.0, 12.0),
    "arc_x2": (10.0, 2.0, 5.0, 20.0),
    "arc_y": (-3.6, 1.5, -7.0, -1.0),
    "fg_x": (0.5, 1.5, -4.0, 6.0),
    "fg_y": (4.0, 1.0, 1.2, 9.0),
}

# ---- 测量点：(3D 点由参数生成, 参考图归一化坐标 u, v) -----------------
LANDMARKS = [
    # 神殿立面檐部上沿：远端（画面左）与近端（画面右）
    (lambda p: (p["aed_x"], AED_Y1, ENTAB_Z1), 0.135, 0.325, "檐部上沿-远端"),
    (lambda p: (p["aed_x"], AED_Y0, ENTAB_Z1), 0.400, 0.360, "檐部上沿-近端"),
    # 两个壁龛中心与其下沿（平台面）
    # 注意：+Y 在画面左侧，所以 y 大的壁龛对应画面 x 小的点
    (lambda p: (p["aed_x"] - 0.6, NICHE_YS[1], NICHE_MID_Z), 0.185, 0.500, "壁龛A中心(y大)"),
    (lambda p: (p["aed_x"] - 0.6, NICHE_YS[0], NICHE_MID_Z), 0.265, 0.525, "壁龛B中心(y小)"),
    (lambda p: (p["aed_x"] - 0.6, NICHE_YS[1], PLATFORM_Z), 0.185, 0.615, "壁龛A下沿"),
    # 拱廊两柱的柱础与柱头
    # 同一 Y 线上，x 小（更近）的柱子在画面更右
    (lambda p: (p["arc_x2"], p["arc_y"], 0.30), 0.470, 0.900, "柱-远柱础"),
    (lambda p: (p["arc_x1"], p["arc_y"], 0.30), 0.635, 0.870, "柱-近柱础"),
    (lambda p: (p["arc_x1"], p["arc_y"], ARC_SPRING), 0.635, 0.390, "柱-近柱头"),
    # 拱顶（半径由柱距推导）
    (lambda p: ((p["arc_x1"] + p["arc_x2"]) / 2.0, p["arc_y"],
                ARC_SPRING + (p["arc_x2"] - p["arc_x1"]) / 2.0), 0.750, 0.130, "拱顶"),
    # 左缘近景巨柱（取柱身中部一点作参考）
    (lambda p: (p["fg_x"], p["fg_y"], 5.0), 0.050, 0.500, "近景巨柱"),
]


def project(p, point):
    cam = (p["cam_x"], p["cam_y"], p["cam_z"])
    yaw = math.radians(p["yaw"])
    pitch = math.radians(p["pitch"])
    f = (math.cos(yaw) * math.cos(pitch), math.sin(yaw) * math.cos(pitch), math.sin(pitch))
    # right = normalize(f x up_world)
    r = (f[1] * 1.0 - f[2] * 0.0, f[2] * 0.0 - f[0] * 1.0, 0.0)
    norm = math.hypot(r[0], r[1], r[2])
    if norm < 1e-9:
        return None
    r = (r[0] / norm, r[1] / norm, r[2] / norm)
    u = (r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0])

    v = (point[0] - cam[0], point[1] - cam[1], point[2] - cam[2])
    z_c = v[0] * f[0] + v[1] * f[1] + v[2] * f[2]
    if z_c <= 0.05:
        return None
    x_c = v[0] * r[0] + v[1] * r[1] + v[2] * r[2]
    y_c = v[0] * u[0] + v[1] * u[1] + v[2] * u[2]

    tan_h = (SENSOR_W / 2.0) / p["lens"]
    tan_v = (SENSOR_H / 2.0) / p["lens"]
    su = 0.5 + (x_c / z_c) / (2.0 * tan_h)
    sv = 0.5 - (y_c / z_c) / (2.0 * tan_v)
    return su, sv


def cost(p):
    total = 0.0
    for make_point, tu, tv, _name in LANDMARKS:
        proj = project(p, make_point(p))
        if proj is None:
            return float("inf")
        total += (proj[0] - tu) ** 2 + (proj[1] - tv) ** 2
    return total


def main() -> int:
    p = {k: v[0] for k, v in PARAMS.items()}
    steps = {k: v[1] for k, v in PARAMS.items()}
    print("COST_START %.5f" % cost(p))

    for iteration in range(60):
        improved = False
        for key in PARAMS:
            for sign in (+1.0, -1.0):
                trial = dict(p)
                lo, hi = PARAMS[key][2], PARAMS[key][3]
                trial[key] = min(hi, max(lo, p[key] + sign * steps[key]))
                if cost(trial) < cost(p) - 1e-9:
                    p = trial
                    improved = True
        if not improved:
            for key in steps:
                steps[key] *= 0.5
            if max(steps.values()) < 1e-4:
                break

    print("COST_FINAL %.5f" % cost(p))
    print("PARAMS:")
    for key in PARAMS:
        print("    %-8s = %.3f" % (key, p[key]))

    print("RESIDUALS:")
    worst = 0.0
    for make_point, tu, tv, name in LANDMARKS:
        proj = project(p, make_point(p))
        if proj is None:
            print("  %-14s 投影失败" % name)
            continue
        du, dv = proj[0] - tu, proj[1] - tv
        err = math.hypot(du, dv)
        worst = max(worst, err)
        print("  %-14s 目标(%.3f,%.3f) 实际(%.3f,%.3f) 误差 %.3f" % (name, tu, tv, proj[0], proj[1], err))
    print("WORST_ERR %.3f" % worst)
    return 0


if __name__ == "__main__":
    sys.exit(main())
