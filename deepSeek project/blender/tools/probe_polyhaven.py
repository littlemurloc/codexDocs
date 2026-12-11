"""Poly Haven 资产探测：列出候选贴图并打印文件结构，用于挑选要下载的贴图。

用法：
    <blender-python> tools\\probe_polyhaven.py [关键词...]

说明：Poly Haven 全部资产为 CC0，无需授权密钥。本脚本只读取 API，不下载贴图本体。
"""
import json
import sys
import urllib.request

API = "https://api.polyhaven.com"


def get_json(path: str):
    # Poly Haven 会拒绝空 UA 的请求（403），必须带浏览器式 User-Agent
    req = urllib.request.Request(
        API + path,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) blender-scene-agent/1.0",
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=90) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> int:
    keywords = [k.lower() for k in sys.argv[1:]] or ["stone", "plaster", "marble", "sand"]

    assets = get_json("/assets?type=textures")
    print("TEXTURE_ASSETS=%d" % len(assets))

    hits = []
    for asset_id, meta in assets.items():
        blob = " ".join(
            [asset_id]
            + list(meta.get("categories", []) or [])
            + list(meta.get("tags", []) or [])
        ).lower()
        if any(k in blob for k in keywords):
            hits.append((asset_id, meta.get("categories"), meta.get("tags", [])[:6]))

    print("MATCHES=%d" % len(hits))
    for asset_id, cats, tags in hits[:25]:
        print("CAND %-38s cats=%s tags=%s" % (asset_id, cats, tags))

    if hits:
        sample = hits[0][0]
        files = get_json("/files/" + sample)
        print("SAMPLE=%s" % sample)
        print("TOP_KEYS=%s" % list(files.keys()))
        res = list(files.keys())[0]
        print("RES_KEYS(%s)=%s" % (res, list(files[res].keys())[:6]))
        fmt = list(files[res].keys())[0]
        print("FMT_KEYS(%s)=%s" % (fmt, list(files[res][fmt].keys())))
        first = list(files[res][fmt].keys())[0]
        print("SAMPLE_URL=%s" % json.dumps(files[res][fmt][first], indent=2)[:600])
    return 0


if __name__ == "__main__":
    sys.exit(main())
