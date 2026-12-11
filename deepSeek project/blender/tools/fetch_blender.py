"""带断点续传与校验的 Blender 安装包下载脚本。

用法:
    python fetch_blender.py <url> <dest> [expected_sha256]

设计说明:
- 本机 schannel（curl / Invoke-WebRequest）在当前执行沙箱下无法完成 TLS 握手，
  因此统一使用 OpenSSL 实现的 urllib 下载。
- 断点续传：已存在 .part 文件时用 Range 请求继续，校验通过后原子改名。
"""
import hashlib
import os
import sys
import urllib.request

CHUNK = 1 << 20  # 1 MiB


def sha256_of(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(8 << 20), b""):
            h.update(block)
    return h.hexdigest()


def download(url: str, dest: str) -> None:
    part = dest + ".part"
    os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)

    have = os.path.getsize(part) if os.path.exists(part) else 0
    req = urllib.request.Request(url, headers={"User-Agent": "curl/8"})
    if have:
        req.add_header("Range", f"bytes={have}-")
    try:
        resp = urllib.request.urlopen(req, timeout=60)
    except urllib.error.HTTPError as exc:
        if exc.code == 416 and have:
            print(f"[resume] 服务器报告区间已满足，直接校验 {have} 字节", flush=True)
            return
        raise

    total = resp.headers.get("Content-Length")
    total = int(total) + have if total is not None else None
    mode = "ab" if have and resp.status == 206 else "wb"
    if mode == "wb":
        have = 0
        total = int(resp.headers["Content-Length"]) if resp.headers.get("Content-Length") else None

    print(f"[start] mode={mode} have={have} total={total}", flush=True)
    got = have
    last_report = 0
    with open(part, mode) as f:
        while True:
            block = resp.read(CHUNK)
            if not block:
                break
            f.write(block)
            got += len(block)
            if got - last_report >= (32 << 20):
                last_report = got
                pct = f"{got * 100 / total:.1f}%" if total else "?"
                print(f"[progress] {got}/{total} {pct}", flush=True)
    print(f"[done] {got} bytes", flush=True)


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    url, dest = sys.argv[1], sys.argv[2]
    expected = sys.argv[3].lower() if len(sys.argv) > 3 else None

    download(url, dest)
    part = dest + ".part"
    actual = sha256_of(part)
    print(f"[sha256] {actual}", flush=True)
    if expected and actual != expected:
        print(f"[FAIL] 哈希不匹配，期望 {expected}；保留 .part 供排查", flush=True)
        return 1
    os.replace(part, dest)
    print(f"[ok] {dest} ({os.path.getsize(dest)} bytes)", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
