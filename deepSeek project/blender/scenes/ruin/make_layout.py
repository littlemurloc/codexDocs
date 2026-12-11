"""把相机标定 + 归一化锚点 → 米制布局 JSON。

输入：scenes/shrine/camera_calibrated_v2.json（v7 页面标定的结果）
     以及本文件里的归一化锚点（来自 docs/BRIEF_ruin.md 的占位表）
输出：scenes/ruin/layout_metric.json

坐标约定（与 tools/single_view_measure.py 一致）：
    世界 Z 向上，相机在 (0,0,h)，X 为大致朝向，+Y 在画面左侧。
    注意：页面报出的 pitch 与测量工具的约定相反，这里显式取负。
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from single_view_measure import Cam  # noqa: E402

CALIB = os.path.join(ROOT, "scenes", "shrine", "camera_calibrated_v2.json")
OUT = os.path.join(HERE, "layout_metric.json")

# 归一化锚点（u, v）——来自 BRIEF_ruin.md
ANCHORS = {
    "door_left":    (0.050, 0.520),
    "door_right":   (0.270, 0.520),
    "door_arch":    (0.160, 0.090),
    "door_top_l":   (0.050, 0.300),
    "door_top_r":   (0.270, 0.300),
    "col1_base":    (0.527, 0.580),
    "col1_top":     (0.527, 0.300),
    "col2_base":    (0.642, 0.580),
    "col2_top":     (0.642, 0.300),
    "arc1_base":    (0.750, 0.560),
    "arc1_top":     (0.750, 0.300),
    "arc2_base":    (0.860, 0.555),
    "arc2_top":     (0.860, 0.300),
    "lamp_base":    (0.645, 0.600),
    "lamp_head":    (0.645, 0.225),
    "crate_front":  (0.880, 0.760),
    "crate_top":    (0.880, 0.560),
    "table_base":   (0.750, 0.640),
    "monitor":      (0.900, 0.520),
    "floor_near_l": (0.030, 0.960),
    "floor_near_r": (0.970, 0.960),
    "pit_center":   (0.550, 0.760),
}


def main() -> int:
    with open(CALIB, encoding="utf-8-sig") as f:
        cal = json.load(f)
    cam_cfg = cal["camera"]
    W = cal["image"]["width"]
    H = cal["image"]["height"]
    f_px = cam_cfg["focal_px"]
    px, py = cam_cfg["principal_px"]["x"], cam_cfg["principal_px"]["y"]
    yaw = cam_cfg["yaw_deg"]
    pitch = -cam_cfg["pitch_deg"]      # 页面与测量工具的 pitch 符号相反
    height = 1.6

    cam = Cam(f_px, px, py, yaw, pitch, height)

    def P(nu, nv):
        return cam.floor(nu * W, nv * H)

    def hgt(base_key, top_key):
        b = P(*ANCHORS[base_key])
        t = ANCHORS[top_key]
        if b is None:
            return None
        return cam.height_above(b, t[0] * W, t[1] * H)

    def span_m(a_key, b_key):
        """两个地面点之间的水平距离。"""
        a = P(*ANCHORS[a_key]); b = P(*ANCHORS[b_key])
        if a is None or b is None:
            return None
        return math.dist(a[:2], b[:2])

    def width_at(key, u0, u1):
        """某深度处，屏幕横向范围对应的真实宽度。"""
        p = P(*ANCHORS[key])
        if p is None:
            return None
        depth = math.hypot(p[0], p[1])
        tan_h = (W / 2.0) / f_px
        return (u1 - u0) * 2.0 * depth * tan_h

    layout = {
        "camera": {
            "height_m": height,
            "focal_px": f_px,
            "principal": [px, py],
            "yaw_deg": yaw,
            "pitch_deg": pitch,
            "lens_mm_36": round(f_px / W * 36.0, 2),
            "image": [W, H],
        },
        "points": {},
        "sizes": {},
    }
    for k, (nu, nv) in ANCHORS.items():
        p = P(nu, nv)
        if p is not None:
            layout["points"][k] = [round(p[0], 3), round(p[1], 3), 0.0]

    layout["sizes"]["col_height"] = round(hgt("col1_base", "col1_top"), 3)
    layout["sizes"]["col_spacing"] = round(span_m("col1_base", "col2_base"), 3)
    layout["sizes"]["door_width"] = round(span_m("door_left", "door_right"), 3)
    layout["sizes"]["door_arch_height"] = round(hgt("door_left", "door_arch"), 3)
    layout["sizes"]["lamp_height"] = round(hgt("lamp_base", "lamp_head"), 3)
    layout["sizes"]["col_diameter"] = round(width_at("col1_base", 0.505, 0.550), 3)
    layout["sizes"]["crate_width"] = round(width_at("crate_front", 0.820, 1.000), 3)

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(layout, f, ensure_ascii=False, indent=2)

    print("LAYOUT_OK %s" % OUT)
    print("  相机: h=%.2f m, f=%.1f px (%.2f mm), yaw=%.2f, pitch=%.2f"
          % (height, f_px, layout["camera"]["lens_mm_36"], yaw, pitch))
    for k, v in layout["sizes"].items():
        print("  %-16s = %s m" % (k, v))
    print("  地面点:")
    for k in ("col1_base", "col2_base", "door_left", "arc1_base", "lamp_base", "crate_front"):
        if k in layout["points"]:
            p = layout["points"][k]
            print("    %-12s (%6.2f, %6.2f)  距相机 %5.2f m"
                  % (k, p[0], p[1], math.hypot(p[0], p[1])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
