"""自动检测直线与灭点（Hough + 交点投票），不再依赖手标。

流程：
    1. 灰度 + Sobel 梯度 → 边缘掩膜
    2. 霍夫变换找直线（角度 1° 步长，rho 2px 步长），非极大抑制取前 N 条
    3. 对直线两两求交，把交点投到粗网格里，找峰值 → 候选灭点
    4. 用「到该灭点距离 < tol」的线做最小二乘精化，并统计支持线数
    5. 输出标注图：支持线按灭点着色，灭点画标记

用法：
    tools\\blender.cmd -b --factory-startup --python tools\\auto_vp.py -- \
        --in docs\\reference_temple.png --out renders/auto_vp.png [--top 140]
"""
import math
import os
import sys

import bpy
import numpy as np


def arg(argv, name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


def load_gray(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    arr = buf.reshape(h, w, 4)[::-1]
    bpy.data.images.remove(img)
    rgb = arr[:, :, :3]
    gray = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    return rgb, gray


def edges(gray):
    gy = np.zeros_like(gray)
    gx = np.zeros_like(gray)
    gy[1:-1, :] = gray[2:, :] - gray[:-2, :]
    gx[:, 1:-1] = gray[:, 2:] - gray[:, :-2]
    mag = np.sqrt(gx * gx + gy * gy)
    thr = np.percentile(mag, 92)
    mask = mag > max(thr, 1e-4)
    return mask, mag


def hough(mask, n_theta=180, rho_step=2.0):
    h, w = mask.shape
    ys, xs = np.nonzero(mask)
    # 抽样以控制内存与时间
    if len(xs) > 60000:
        idx = np.random.RandomState(0).choice(len(xs), 60000, replace=False)
        xs, ys = xs[idx], ys[idx]
    diag = math.hypot(w, h)
    n_rho = int(2 * diag / rho_step) + 1
    acc = np.zeros((n_theta, n_rho), dtype=np.int32)
    thetas = np.deg2rad(np.arange(n_theta))
    cos_t, sin_t = np.cos(thetas), np.sin(thetas)
    rho0 = diag
    for ti in range(n_theta):
        rho = xs * cos_t[ti] + ys * sin_t[ti] + rho0
        idx = (rho / rho_step).astype(np.int32)
        np.add.at(acc[ti], idx, 1)
    return acc, thetas, rho0, rho_step, (w, h)


def peaks(acc, nms_theta=6, nms_rho=12, top=140, min_votes=40):
    a = acc.copy()
    out = []
    for _ in range(top):
        idx = int(np.argmax(a))
        ti, ri = np.unravel_index(idx, a.shape)
        votes = int(a[ti, ri])
        if votes < min_votes:
            break
        out.append((ti, ri, votes))
        t0, t1 = max(0, ti - nms_theta), min(a.shape[0], ti + nms_theta + 1)
        r0, r1 = max(0, ri - nms_rho), min(a.shape[1], ri + nms_rho + 1)
        a[t0:t1, r0:r1] = 0
    return out


def line_from_peak(ti, ri, thetas, rho0, rho_step):
    theta = thetas[ti]
    rho = ri * rho_step - rho0
    return theta, rho


def intersect(l1, l2):
    (t1, r1), (t2, r2) = l1, l2
    c1, s1 = math.cos(t1), math.sin(t1)
    c2, s2 = math.cos(t2), math.sin(t2)
    det = c1 * s2 - s1 * c2
    if abs(det) < 1e-6:
        return None
    return ((r1 * s2 - r2 * s1) / det, (c1 * r2 - c2 * r1) / det)


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    src = arg(argv, "--in")
    out = arg(argv, "--out", "renders/auto_vp.png")
    top = int(arg(argv, "--top", "140"))

    rgb, gray = load_gray(src)
    h, w = gray.shape
    mask, mag = edges(gray)
    acc, thetas, rho0, rho_step, _ = hough(mask)
    pk = peaks(acc, top=top)
    lines = [line_from_peak(t, r, thetas, rho0, rho_step) for t, r, v in pk]
    votes = [v for _, _, v in pk]
    print("LINES %d (votes top=%d)" % (len(lines), votes[0] if votes else 0))

    # 交点投票：把两两交点投到粗网格
    xs_all, ys_all = [], []
    pairs = [(i, j) for i in range(len(lines)) for j in range(i + 1, len(lines))]
    spread = 3.0
    gx_n, gy_n = 240, 240
    gx0, gx1 = -spread * w, (1 + spread) * w
    gy0, gy1 = -spread * h, (1 + spread) * h
    grid = np.zeros((gy_n, gx_n), dtype=np.float32)
    inter_list = []
    for i, j in pairs:
        # 只考虑夹角足够大的线对，交点才稳定
        dt = abs(((lines[i][0] - lines[j][0] + math.pi / 2) % math.pi) - math.pi / 2)
        if dt < math.radians(8):
            continue
        pt = intersect(lines[i], lines[j])
        if pt is None:
            continue
        x, y = pt
        if not (gx0 <= x <= gx1 and gy0 <= y <= gy1):
            continue
        wgt = min(votes[i], votes[j]) / 100.0
        cx = int((x - gx0) / (gx1 - gx0) * gx_n)
        cy = int((y - gy0) / (gy1 - gy0) * gy_n)
        grid[min(gy_n - 1, cy), min(gx_n - 1, cx)] += wgt
        inter_list.append((x, y, wgt))

    # 峰值 → 候选灭点
    cand = []
    g2 = grid.copy()
    for _ in range(6):
        idx = int(np.argmax(g2))
        cy, cx = np.unravel_index(idx, g2.shape)
        sc = float(g2[cy, cx])
        if sc <= 0:
            break
        x = gx0 + (cx + 0.5) / gx_n * (gx1 - gx0)
        y = gy0 + (cy + 0.5) / gy_n * (gy1 - gy0)
        cand.append((x, y, sc))
        r0, r1 = max(0, cy - 8), min(gy_n, cy + 9)
        c0, c1 = max(0, cx - 8), min(gx_n, cx + 9)
        g2[r0:r1, c0:c1] = 0
    print("VP_CANDIDATES")
    for x, y, sc in cand:
        print("  (%.0f, %.0f) score=%.1f" % (x, y, sc))

    # 保存标注图：支持线按最近候选灭点着色
    img = rgb.copy()
    colors = [(1.0, 0.25, 0.25), (0.25, 1.0, 0.35), (0.35, 0.55, 1.0),
              (1.0, 0.85, 0.2), (1.0, 0.4, 1.0), (0.4, 1.0, 1.0)]

    def draw_line(theta, rho, color, thick=1):
        c, s = math.cos(theta), math.sin(theta)
        pts = []
        for t in range(0, 400):
            d = -2000 + t * 10.0
            x = rho * c - d * s
            y = rho * s + d * c
            pts.append((x, y))
        for (x, y) in pts:
            xi, yi = int(round(x)), int(round(y))
            if 0 <= xi < w and 0 <= yi < h:
                img[max(0, yi - thick):yi + thick + 1, max(0, xi - thick):xi + thick + 1, :3] = color

    for i, (theta, rho) in enumerate(lines):
        best, bd = None, 1e18
        for ci, (cx, cy, _) in enumerate(cand):
            c, s = math.cos(theta), math.sin(theta)
            d = abs(cx * c + cy * s - rho)
            if d < bd:
                bd, best = d, ci
        if bd < 60:
            draw_line(theta, rho, colors[best % len(colors)], 1)

    for ci, (cx, cy, _) in enumerate(cand[:3]):
        xi, yi = int(round(cx)), int(round(cy))
        rr = 9
        for dy in range(-rr, rr + 1):
            for dx in range(-rr, rr + 1):
                if dx * dx + dy * dy <= rr * rr:
                    x2, y2 = xi + dx, yi + dy
                    if 0 <= x2 < w and 0 <= y2 < h:
                        img[y2, x2, :3] = colors[ci % len(colors)]

    rgba = np.concatenate([img, np.ones((h, w, 1), dtype=np.float32)], axis=2)
    res = bpy.data.images.new("vp", width=w, height=h, alpha=True, float_buffer=False)
    res.colorspace_settings.name = "sRGB"
    res.pixels.foreach_set(np.ascontiguousarray(rgba, dtype=np.float32)[::-1].ravel())
    res.file_format = "PNG"
    res.filepath_raw = out
    res.save()
    print("AUTO_VP_OK %s lines=%d candidates=%d" % (out, len(lines), len(cand)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
