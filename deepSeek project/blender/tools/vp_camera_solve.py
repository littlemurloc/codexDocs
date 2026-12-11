"""单视图相机反解（基于三正交灭点）——理论依据见 docs/METHOD_单视图测量.md

核心公式（Ghosh et al. 2020, arXiv:2003.10664；内在参数来自 Willson & Shafer 1994）：
    1) 三个互相正交方向的灭点 v1,v2,v3（齐次坐标）
    2) 零偏斜、方形像素假设下，主点 p 是灭点三角形的**垂心**
    3) f² = -(p - v1)·(p - v2)（任取一对即可，三对求平均更稳）
    4) r_i ∝ K⁻¹ v_i，再对 R 做 SVD 正交化（保证 RᵀR=I, det=1）
    5) 平移由一个已知长度的物体确定（尺度只由它决定）

用法：
    # 自检：合成一台已知相机，算灭点再反解，验证公式实现是否自洽
    <blender-python> tools/vp_camera_solve.py --selftest

    # 实测：给三个灭点像素坐标 + 画面宽高
    <blender-python> tools/vp_camera_solve.py --vps "1200,300  -800,420  500,-2600" --width 1684 --height 952
"""
import argparse
import math

import numpy as np


def orthocenter(a, b, c):
    """三点垂心（主点）。零偏斜 + 方形像素假设下成立。"""
    a, b, c = np.array(a, float), np.array(b, float), np.array(c, float)
    # 用两条高线求交
    ab = b - a
    ac = c - a
    bc = c - b
    # 从 a 出发的高：方向垂直于 bc
    d1 = np.array([-bc[1], bc[0]])
    # 从 b 出发的高：方向垂直于 ac
    d2 = np.array([-ac[1], ac[0]])
    # a + t d1 = b + s d2
    M = np.array([[d1[0], -d2[0]], [d1[1], -d2[1]]])
    rhs = b - a
    try:
        t, s = np.linalg.solve(M, rhs)
    except np.linalg.LinAlgError:
        return None
    return a + t * d1


def solve_intrinsics(vps_xy, width, height, principal_center=True):
    """由三正交灭点求主点与焦距（像素单位）。"""
    v1, v2, v3 = (np.array(v, float) for v in vps_xy)
    if principal_center:
        p = np.array([width / 2.0, height / 2.0])
    else:
        p = orthocenter(v1, v2, v3)
        if p is None:
            return None, None

    f2_est = []
    for a, b in ((v1, v2), (v2, v3), (v1, v3)):
        f2 = -np.dot(p - a, p - b)
        if f2 > 0:
            f2_est.append(f2)
    if not f2_est:
        return p, None
    f2 = float(np.median(f2_est))
    return p, math.sqrt(f2)


def rotation_from_vps(vps_xy, p, f, yaw_hint=0.0, pitch_hint=0.0):
    """r_i ∝ K⁻¹ v_i，然后 SVD 正交化。K = [[f,0,px],[0,f,py],[0,0,1]]。"""
    K_inv = np.array([[1.0 / f, 0.0, -p[0] / f],
                      [0.0, 1.0 / f, -p[1] / f],
                      [0.0, 0.0, 1.0]])
    cols = []
    for v in vps_xy:
        h = np.array([v[0], v[1], 1.0])
        d = K_inv @ h
        n = np.linalg.norm(d)
        if n < 1e-12:
            return None
        cols.append(d / n)
    R0 = np.stack(cols, axis=1)  # 列 = R·e_i = 世界轴在相机坐标下的方向

    # 灭点方向有正负二义性：枚举 8 种符号组合，取「det=+1 且相机不上下颠倒」的解
    best = None
    for s1 in (1.0, -1.0):
        for s2 in (1.0, -1.0):
            for s3 in (1.0, -1.0):
                R = R0 @ np.diag([s1, s2, s3])
                if np.linalg.det(R) < 0:
                    continue
                U, _, Vt = np.linalg.svd(R)
                R = U @ Vt
                if np.linalg.det(R) < 0:
                    continue
                # 用「粗先验」消除逐轴符号与 180° 二义性：
                # 灭点只给方向，正负无法从几何确定，必须借外部提示（与 fSpy 的做法一致）
                fw = R[2, :]
                yaw = math.degrees(math.atan2(fw[1], fw[0]))
                pitch = math.degrees(math.asin(max(-1.0, min(1.0, fw[2]))))
                dy = abs((yaw - yaw_hint + 180.0) % 360.0 - 180.0)
                dp = abs(pitch - pitch_hint)
                score = -(dy + dp)
                if best is None or score > best[0]:
                    best = (score, R)
    return None if best is None else best[1]


def camera_angles(R):
    """由世界→相机的 R 反解 yaw/pitch（度）。

    R 的行 = 相机基在世界中的分量：row1=right, row2=up, row3=forward（+Z 朝场景）。
    本项目约定 forward = (cos yaw cos pitch, sin yaw cos pitch, sin pitch)。
    """
    fwd = R[2, :]
    pitch = math.degrees(math.asin(max(-1.0, min(1.0, fwd[2]))))
    yaw = math.degrees(math.atan2(fwd[1], fwd[0]))
    return yaw, pitch


def linalg_selftest():
    """合成一台已知相机 → 解析求三灭点 → 反解，检查 f 与 R 的还原误差。"""
    W, H = 1684, 952
    f_true = 1.2 * W                      # 大致 24mm/36mm 画幅
    yaw_t, pitch_t = math.radians(-12.0), math.radians(8.0)

    # 用与本项目投影代码一致的约定构造真值旋转：
    #   forward = (cos yaw cos pitch, sin yaw cos pitch, sin pitch)
    #   right   = normalize(forward × worldZ)
    #   up      = right × forward
    #   R(world→camera) 的行 = [right; up; forward]（相机 +Z 朝向场景）
    fwd = np.array([math.cos(yaw_t) * math.cos(pitch_t),
                    math.sin(yaw_t) * math.cos(pitch_t),
                    math.sin(pitch_t)])
    rgt = -np.cross(fwd, np.array([0.0, 0.0, 1.0]))
    rgt = rgt / np.linalg.norm(rgt)
    upv = np.cross(fwd, rgt)
    R_cw = np.stack([rgt, upv, fwd], axis=0)
    assert np.linalg.det(R_cw) > 0, "真值应为右手旋转"

    p = np.array([W / 2.0, H / 2.0])
    K = np.array([[f_true, 0, p[0]], [0, f_true, p[1]], [0, 0, 1]])
    vps = []
    for axis in (np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), np.array([0, 0, 1.0])):
        d_cam = R_cw @ axis
        if d_cam[2] > -1e-6 and d_cam[2] < 1e-6:
            return False, "退化方向"
        proj = K @ d_cam
        vps.append((proj[0] / proj[2], proj[1] / proj[2]))

    p_est, f_est = solve_intrinsics(vps, W, H, principal_center=False)
    R_est = rotation_from_vps(vps, p_est, f_est,
                              yaw_hint=math.degrees(yaw_t), pitch_hint=math.degrees(pitch_t))

    # 符号二义性：枚举 4 种 det=+1 的列符号组合，取与真值最接近者
    best_err, best_R = 1e9, None
    for s1 in (1.0, -1.0):
        for s2 in (1.0, -1.0):
            for s3 in (1.0, -1.0):
                Rc = R_est @ np.diag([s1, s2, s3])
                if np.linalg.det(Rc) < 0:
                    continue
                err = float(np.abs(Rc - R_cw).max())
                if err < best_err:
                    best_err, best_R = err, Rc
    yaw_e, pitch_e = camera_angles(best_R)

    f_err = abs(f_est - f_true) / f_true
    ang_err = max(abs(yaw_e - math.degrees(yaw_t)), abs(pitch_e - math.degrees(pitch_t)))
    print("SELFTEST")
    print("  vps = %s" % [(round(u, 1), round(v, 1)) for u, v in vps])
    print("  f_true=%.2f f_est=%.2f rel_err=%.4f%%" % (f_true, f_est, f_err * 100))
    print("  principal est=%s (center=%s)" % (np.round(p_est, 2), p))
    print("  yaw_true=%.3f pitch_true=%.3f | yaw_est=%.3f pitch_est=%.3f | max_ang_err=%.4f deg"
          % (math.degrees(yaw_t), math.degrees(pitch_t), yaw_e, pitch_e, ang_err))
    ok = f_err < 0.02 and ang_err < 0.5 and best_err < 1e-3
    print("  matrix_max_err=%.2e (列符号已对齐)" % best_err)
    print("  R_est(列符号对齐后)=")
    for row in best_R:
        print("    [% .3f % .3f % .3f]" % tuple(row))
    print("  R_true=")
    for row in R_cw:
        print("    [% .3f % .3f % .3f]" % tuple(row))
    print("  err_transpose=%.3f" % float(np.abs(R_cw.T - best_R).max()))
    print("SELFTEST_%s" % ("OK" if ok else "FAIL"))
    return ok, ""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--vps", type=str, default=None,
                    help='三个正交灭点像素坐标，格式 "u1,v1 u2,v2 u3,v3"')
    ap.add_argument("--width", type=int, default=1684)
    ap.add_argument("--height", type=int, default=952)
    ap.add_argument("--principal-center", action="store_true",
                    help="主点固定在画面中心（多数渲染图成立，更稳）")
    args = ap.parse_args()

    if args.selftest:
        ok, _ = linalg_selftest()
        return 0 if ok else 1

    if not args.vps:
        ap.print_help()
        return 2

    vps = [tuple(float(x) for x in pair.split(",")) for pair in args.vps.split()]
    p, f = solve_intrinsics(vps, args.width, args.height, args.principal_center)
    if f is None:
        print("SOLVE_FAIL 灭点组合不构成有效正交三方向")
        return 1
    R = rotation_from_vps(vps, p, f)
    yaw, pitch = camera_angles(R)
    lens_mm = f / args.width * 36.0
    print("SOLVE_OK")
    print("  principal = (%.2f, %.2f)" % (p[0], p[1]))
    print("  focal_px  = %.2f  (≈ %.2f mm @36mm 画幅)" % (f, lens_mm))
    print("  yaw = %.2f deg, pitch = %.2f deg" % (yaw, pitch))
    print("  R =")
    for row in R:
        print("    [% .5f % .5f % .5f]" % tuple(row))
    print("  BLENDER_CAMERA lens_mm=%.2f" % lens_mm)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
