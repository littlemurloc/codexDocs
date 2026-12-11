"""单视图测量：像素坐标 → 三维坐标（相机高度作为唯一尺度锚点）。

理论（Criminisi 单视图测量）：
    已标定相机（f、主点、姿态）+ 一个已知长度（这里取相机离地高度 h），
    即可把任意像素反投影到三维，并用「竖直约束」量出物体高度。

坐标系约定（与 tools/vp_camera_solve.py、scenes/vp_demo 完全一致）：
    forward = (cos yaw cos pitch, sin yaw cos pitch, sin pitch)
    right   = normalize(forward × worldZ)      # 屏幕右方向（Blender 一致）
    up      = right × forward
    像素：u = px + f * (d·right)/(d·forward)，v = py − f * (d·up)/(d·forward)
    世界：Z 向上，相机在 (0,0,h)，地面为 Z=0

用法：
    # 自检（用已知真值的演示房间）
    python tools\\single_view_measure.py --selftest

    # 实测
    python tools\\single_view_measure.py --f 1519.54 --px 779 --py 466 \
        --yaw 40.62 --pitch -16.97 --height 1.6 --floor 989,811 732,839
"""
import argparse
import math


def basis(yaw_deg, pitch_deg):
    yaw, pitch = math.radians(yaw_deg), math.radians(pitch_deg)
    fwd = (math.cos(yaw) * math.cos(pitch), math.sin(yaw) * math.cos(pitch), math.sin(pitch))
    # right = fwd × worldZ
    r = (fwd[1] * 1.0 - fwd[2] * 0.0, fwd[2] * 0.0 - fwd[0] * 1.0, 0.0)
    n = math.hypot(r[0], r[1], r[2]) or 1.0
    right = (r[0] / n, r[1] / n, r[2] / n)
    up = cross(right, fwd)
    return fwd, right, up


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def norm(a):
    n = math.sqrt(dot(a, a)) or 1.0
    return (a[0] / n, a[1] / n, a[2] / n)


class Cam:
    def __init__(self, f, px, py, yaw_deg, pitch_deg, height):
        self.f, self.px, self.py = f, px, py
        self.yaw, self.pitch = yaw_deg, pitch_deg
        self.h = height
        self.fwd, self.right, self.up = basis(yaw_deg, pitch_deg)

    # 像素 → 单位方向（世界）
    def ray(self, u, v):
        a = (u - self.px) / self.f
        b = -(v - self.py) / self.f
        d = (self.right[0] * a + self.up[0] * b + self.fwd[0],
             self.right[1] * a + self.up[1] * b + self.fwd[1],
             self.right[2] * a + self.up[2] * b + self.fwd[2])
        return norm(d)

    # 地面点（世界 Z=0，相机在 (0,0,h)）
    def floor(self, u, v):
        d = self.ray(u, v)
        if d[2] >= -1e-6:
            return None  # 射线不向下，不可能与地面相交
        t = -self.h / d[2]
        p = (t * d[0], t * d[1], t * d[2] + self.h)
        return p

    # 竖直高度：已知地面点 g，和一个在同一竖直线上的像素
    def height_above(self, g, u, v):
        d = self.ray(u, v)
        # 求 s 使 |g + s*ez - (C + t d)| 最小（C 为相机位置）
        cam = (0.0, 0.0, self.h)
        # 解两未知 t、s 的最小二乘
        w = (g[0] - cam[0], g[1] - cam[1], g[2] - cam[2])
        A11 = dot(d, d); A12 = -d[2]
        A21 = -d[2];     A22 = 1.0
        b1 = dot(d, w);  b2 = -w[2]
        det = A11 * A22 - A12 * A21
        if abs(det) < 1e-12:
            return None
        t = (b1 * A22 - A12 * b2) / det
        s = (A11 * b2 - A21 * b1) / det
        return s

    # 正投影（用于自检）
    def project(self, p):
        v = (p[0], p[1], p[2] - self.h)
        z = dot(v, self.fwd)
        if abs(z) < 1e-9:
            return None
        return (self.px + self.f * dot(v, self.right) / z,
                self.py - self.f * dot(v, self.up) / z)


def selftest():
    # 演示房间的真值（scenes/vp_demo/make_demo.py）：相机 (-3,0,1.6)、yaw -18、pitch 7、f=533.397、W=800
    W, H, f = 800, 450, 533.397
    px, py = W / 2.0, H / 2.0
    cam_world = (-3.0, 0.0, 1.6)
    yaw, pitch = -18.0, 7.0

    cam = Cam(f, px, py, yaw, pitch, cam_world[2])

    # 真值点（世界坐标），换算成"以相机为原点"的测量预期
    tests = [(1.0, 4.5, 0.0), (1.0, -4.5, 0.0), (11.9, 4.5, 0.0), (8.0, 3.65, 0.0)]
    ok = True
    print("SELFTEST 地面反投影")
    for p in tests:
        # Cam 假定相机在 (0,0,h)：先把世界点平移到相机为原点的坐标系
        qc = (p[0] - cam_world[0], p[1] - cam_world[1], p[2])
        uv = cam.project(qc)
        if uv is None:
            print("  投影失败", p); ok = False; continue
        q = cam.floor(uv[0], uv[1])
        exp = qc
        if q is None:
            print("  反投影失败", p); ok = False; continue
        err = math.dist(q, exp)
        flag = "OK" if err < 1e-6 else "FAIL"
        if err >= 1e-6:
            ok = False
        print("  world=(%.1f,%.1f,%.1f) -> pixel=(%.1f,%.1f) -> back=(%.2f,%.2f,%.2f) err=%.2e %s"
              % (p[0], p[1], p[2], uv[0], uv[1], q[0], q[1], q[2], err, flag))

    print("SELFTEST 竖直测高")
    # 用同一根柱子：地面点 + 顶点(高度 6.0)
    g_world = (8.0 - cam_world[0], 3.65 - cam_world[1], 0.0)
    top_world = (8.0 - cam_world[0], 3.65 - cam_world[1], 6.0)
    uv_g = cam.project(g_world)
    uv_t = cam.project(top_world)
    g = cam.floor(uv_g[0], uv_g[1])
    h = cam.height_above(g, uv_t[0], uv_t[1])
    flag = "OK" if h is not None and abs(h - 6.0) < 1e-6 else "FAIL"
    if flag == "FAIL":
        ok = False
    print("  真值高度 6.00 m -> 测得 %.6f m  %s" % (h if h is not None else float("nan"), flag))
    print("SELFTEST_%s" % ("OK" if ok else "FAIL"))
    return ok


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--f", type=float)
    ap.add_argument("--px", type=float)
    ap.add_argument("--py", type=float)
    ap.add_argument("--yaw", type=float)
    ap.add_argument("--pitch", type=float)
    ap.add_argument("--height", type=float, default=1.6)
    ap.add_argument("--floor", nargs="*", default=[], help="u,v 地面点")
    args = ap.parse_args()

    if args.selftest:
        return 0 if selftest() else 1

    if args.f is None:
        ap.print_help()
        return 2

    cam = Cam(args.f, args.px, args.py, args.yaw, args.pitch, args.height)
    print("相机: f=%.1f px  principal=(%.0f,%.0f)  yaw=%.2f pitch=%.2f  h=%.2f m"
          % (args.f, args.px, args.py, args.yaw, args.pitch, args.height))
    for spec in args.floor:
        u, v = (float(x) for x in spec.split(","))
        p = cam.floor(u, v)
        if p is None:
            print("  (%6.0f,%6.0f)  射线不与地面相交" % (u, v))
            continue
        dist = math.hypot(p[0], p[1])
        print("  (%6.0f,%6.0f)  地面点 = (%.2f, %.2f, 0.00) m   水平距离 %.2f m" % (u, v, p[0], p[1], dist))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
