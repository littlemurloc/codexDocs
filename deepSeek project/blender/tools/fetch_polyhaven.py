"""从 Poly Haven 下载 CC0 贴图（带 md5 校验与许可清单）。

用法：
    <blender-python> tools\\fetch_polyhaven.py

产出：
    assets\\textures\\<id>\\<map>.jpg
    assets\\textures\\manifest.json   （含来源 URL、作者、许可）

Poly Haven 全站为 CC0，无需授权；但仍记录来源与作者，便于交付说明。
"""
import hashlib
import json
import os
import sys
import urllib.request

API = "https://api.polyhaven.com"
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_ROOT = os.path.join(PROJECT_ROOT, "assets", "textures")

# 角色 → Poly Haven 资产 id
TARGETS = {
    "wall_plaster": "plaster_stone_wall_02",
    "column_stone": "old_sandstone_02",
    "floor_sand": "coast_sand_02",
}

WANT_MAPS = ["Diffuse", "Rough", "nor_gl"]
RESOLUTION = "2k"
FORMAT = "jpg"

UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) blender-scene-agent/1.0",
    "Accept": "application/json",
}


def get_json(path):
    req = urllib.request.Request(API + path, headers=UA)
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode("utf-8"))


def download(url, dest, expect_md5=None):
    if os.path.exists(dest) and os.path.getsize(dest) > 1024:
        return "cached"
    req = urllib.request.Request(url, headers={"User-Agent": UA["User-Agent"]})
    with urllib.request.urlopen(req, timeout=300) as resp:
        data = resp.read()
    if expect_md5:
        actual = hashlib.md5(data).hexdigest()
        if actual != expect_md5:
            raise RuntimeError("md5 mismatch for %s: %s != %s" % (dest, actual, expect_md5))
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, "wb") as f:
        f.write(data)
    return "ok(%d bytes)" % len(data)


def main() -> int:
    os.makedirs(OUT_ROOT, exist_ok=True)
    manifest_path = os.path.join(OUT_ROOT, "manifest.json")
    manifest = {}
    if os.path.exists(manifest_path):
        with open(manifest_path, encoding="utf-8") as f:
            manifest = json.load(f)

    for role, asset_id in TARGETS.items():
        files = get_json("/files/" + asset_id)
        info = get_json("/info/" + asset_id)
        entry = {
            "asset_id": asset_id,
            "role": role,
            "name": info.get("name"),
            "authors": info.get("authors"),
            "categories": info.get("categories"),
            "license": "CC0 (Poly Haven)",
            "page": "https://polyhaven.com/a/" + asset_id,
            "resolution": RESOLUTION,
            "maps": {},
        }
        for map_name in WANT_MAPS:
            node = files.get(map_name, {}).get(RESOLUTION, {}).get(FORMAT)
            if not node:
                print("SKIP %s %s (no %s/%s)" % (asset_id, map_name, RESOLUTION, FORMAT))
                continue
            url = node["url"]
            # 统一命名，避免 Blender 里一堆同名文件
            suffix = {"Diffuse": "diffuse", "Rough": "rough", "nor_gl": "normal"}[map_name]
            dest = os.path.join(OUT_ROOT, asset_id, suffix + ".jpg")
            state = download(url, dest, node.get("md5"))
            entry["maps"][suffix] = {
                "path": os.path.relpath(dest, PROJECT_ROOT).replace("\\", "/"),
                "url": url,
                "md5": node.get("md5"),
                "bytes": node.get("size"),
            }
            print("%-22s %-6s %s %s" % (asset_id, suffix, state, url.rsplit("/", 1)[-1]))
        manifest[role] = entry

    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print("MANIFEST_OK %s roles=%d" % (manifest_path, len(manifest)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
