"""Version-pinned suspension for ProjectMonster02; no general map migration."""
import argparse
from contextlib import ExitStack
import ctypes
from ctypes import wintypes
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess

PROJECT = Path("D:/littl/testTempFile/ProjectMonster02")
LIVE = PROJECT / "maps/map3"
BACKUP = Path("C:/Users/littl/Documents/Y3Backups/ProjectMonster02-special-20261226-2246")
STAGE = Path(__file__).resolve().parents[1] / "tmp/special-20261226"
RECORD = Path(__file__).resolve().parents[1] / "deliverables/y3-special-suspension.json"
BEFORE = {
    "ui/安全区主界面.json": "e8e6c6cdcdef43b28657768fae5d4663e94e04fe661ae1a1558f2dd937380b83",
    "global_trigger/trigger/UI/安全区主界面.json": "801c28dfdec4f9275819933b02e9ca5d63cdda1ce5226ce0eb776088f809e845",
    "global_trigger/trigger/游戏业务/读取存档.json": "5d5eb95c3a9fb36feeb92288d9cdc86374ddc36b1f12443896400159e302a71e",
    "global_trigger/function/业务逻辑/仆从召唤功能/主角解锁特殊能力.json": "4e6ac69dfb9f246c9a74601fe50518e57d62641fd152d9f45ed24b50ba750510",
    "ability/134264096.json": "0bef2bf075d503d36d6e4930c856cb77b03bb54d36a2e7a0e18c9f7dea487741",
    "ability/134251949.json": "35c6bc0b2902451b7986a266377ec18aa3857149d5b9023d28cc763d09902fa9",
    "ability/134237798.json": "ec9d14f9edfd383d1cdf4920b6c1841a8f883ca17eb08eee8803af729bf69653",
    "ability/134277652.json": "1667085f100cf4bd3a9524efb34d986f76ed6bf9de9589faed6b87c9b0977d56",
}
UI, EVENTS, LOAD, GRANT, *SKILLS = BEFORE
HANDLERS = (39748111, 1818133008, 2101241001, 2101241002, 2101241003, 2101241004)
MAPS = ("EntryMap", "map2", "map3", "map4", "map5", "test")


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def digest(data):
    return sha256(data).hexdigest()


def guards():
    paths = ["header.project", "maps/map3/header.map", "archive/archive.json",
             "archive/archive_storage.json", "archive/init_tables/configPlayerSAbilityInfo.json"]
    for name in MAPS:
        paths.extend([f"maps/{name}/archive.json", f"maps/{name}/tables/仆从特殊能力表.json"])
    paths.extend(f"maps/map3/editor_table/abilityall/{Path(k).name}" for k in SKILLS)
    return {p: digest((PROJECT / p).read_bytes()) for p in paths}


def child(node, name):
    result, = [x for x in node["children"] if x["name"] == name]
    return result


def arg(node, *indices):
    for i in indices:
        node = node["args_list"][i]
    return node


def suspend_box(box, identity):
    require(box["element_id"] == identity and box["action_type"] == "STORAGE_BOX", identity)
    box["enable"] = False
    # Also stop each entry in case an exporter flattens the group.
    for action in arg(box, 1)["args_list"]:
        action["enable"] = False


def transform(rel, original):
    require(digest(original) == BEFORE[rel], "Unreviewed source: " + rel)
    doc = json.loads(original)

    def encode():
        escaped = rel == UI or rel in SKILLS
        text = json.dumps(doc, ensure_ascii=escaped, indent=4, separators=(", ", ": "))
        return text.replace("\n", "\r\n" if b"\r\n" in original else "\n").encode()

    require(encode() == original, "Non-lossless JSON: " + rel)
    if rel == UI:
        tabs = doc
        for name in ("安全区主界面", "主界面切页", "切页伙伴内容", "副界面切页"):
            tabs = child(tabs, name)
        button, page, second, preview = tabs["children"]
        require(tabs["item_list"].pop() == [second["uid"], preview["uid"]], "tab mapping")
        del tabs["children"][2:]
        # Content and tab control share a bottom edge but use different heights.
        for node, parent in ((button, tabs), (child(page, "武将页签高亮"), page)):
            mid = parent["size"]["items"][0] // 2
            pos = node["pos_data"]["items"]
            pos[0], pos[2] = mid, 50.0
    elif rel == EVENTS:
        group = arg(doc["action"][0], 1, 0, 1, 5, 1)["args_list"]
        require(arg(group[2], 1)["args_list"] == list(HANDLERS[:2]), "preview/activation")
        del group[2]
        for key in HANDLERS[2:]:
            doc["action"].remove(key)
        for key in HANDLERS:
            del doc["sub_trigger"][str(key)]
        reset = doc["sub_trigger"]["861835818"]
        suspend_box(arg(reset["action"][3], 1, 15), 861835818000181)
    elif rel == LOAD:
        suspend_box(arg(doc["action"][0], 1, 10), 338411653594369)
    elif rel == GRANT:
        traverse, = doc["action"]
        require(traverse["action_type"] == "TRAVERSE_TABLE_NEW", "grant loop")
        traverse["enable"] = False
    elif rel in SKILLS:
        for trigger in doc["trigger_dict"].values():
            trigger["enabled"] = False
            # ABILITY_OBTAIN registers the child via a bare integer; preserve that link.
            for action in trigger["action"]:
                if isinstance(action, dict):
                    action["enable"] = False
    return encode()


def stage():
    protected = guards()
    for rel in ("header.project", "maps/map3/header.map"):
        require(protected[rel] == digest((BACKUP / rel).read_bytes()), rel)
    candidates = {}
    for rel in BEFORE:
        raw = (BACKUP / "maps/map3" / rel).read_bytes()
        require((LIVE / rel).read_bytes() == raw, "Live drift: " + rel)
        candidates[rel] = transform(rel, raw)
    STAGE.mkdir(parents=True, exist_ok=False)
    for rel, raw in candidates.items():
        p = STAGE / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(raw)
    manifest = dict(before=BEFORE, after={k: digest(v) for k, v in candidates.items()},
                    guards=protected, backup=str(BACKUP))
    path = STAGE / "manifest.json"
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf8")
    print("Manifest SHA256:", digest(path.read_bytes()))


def idle():
    cmd = "Get-Process -ErrorAction Stop | Select-Object -ExpandProperty ProcessName"
    names = subprocess.check_output(["powershell.exe", "-NoProfile", "-Command", cmd])
    busy = re.findall(rb"(?im)^.*(?:y3|editor|^game(?:client)?\s*$|^client\s*$|war3).*", names)
    require(not busy, f"Check running processes: {busy}")


def exclusive(path):
    import msvcrt
    api = ctypes.WinDLL("kernel32", use_last_error=True)
    create = api.CreateFileW
    create.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
                       wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    create.restype = wintypes.HANDLE
    # OPEN_EXISTING, read/write, no sharing, no truncation on open.
    h = create(str(path), 0xC0000000, 0, None, 3, 0, None)
    if h == ctypes.c_void_p(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    fd = msvcrt.open_osfhandle(h, os.O_BINARY | os.O_RDWR)
    return os.fdopen(fd, "r+b")


def replace_locked(stream, payload):
    stream.seek(0)
    stream.write(payload)
    stream.truncate()
    stream.flush()
    os.fsync(stream.fileno())
    stream.seek(0)
    require(stream.read() == payload, "Readback failed")


def publish(mode, receipt):
    raw = (RECORD if mode == "restore" else STAGE / "manifest.json").read_bytes()
    require(receipt == digest(raw), "Candidate manifest changed")
    manifest = json.loads(raw)
    require(manifest["before"] == BEFORE, "Wrong release")
    idle()
    old, new = {}, {}
    for rel in BEFORE:
        original = (BACKUP / "maps/map3" / rel).read_bytes()
        candidate = transform(rel, original)
        require(digest(candidate) == manifest["after"][rel], "Candidate changed: " + rel)
        if mode == "apply":
            require((STAGE / rel).read_bytes() == candidate, "Stage drift: " + rel)
            old[rel], new[rel] = original, candidate
        else:
            old[rel], new[rel] = candidate, original
    with ExitStack() as locks:
        streams = {}
        for rel in BEFORE:
            p = LIVE / rel
            require(p.resolve() == p and p.stat().st_nlink == 1, "Linked target: " + rel)
            streams[rel] = locks.enter_context(exclusive(p))
            require(streams[rel].read() == old[rel], "Concurrent change: " + rel)
        idle()
        require(guards() == manifest["guards"], "Project, save or configuration drift")
        written = []
        try:
            for rel, stream in streams.items():
                written.append(rel)
                replace_locked(stream, new[rel])
            require(guards() == manifest["guards"], "Guard changed during write")
        except BaseException:
            for rel in reversed(written):
                replace_locked(streams[rel], old[rel])
            raise
    for rel in BEFORE:
        require((LIVE / rel).read_bytes() == new[rel], "Post-write drift: " + rel)
        print(digest(new[rel]), rel)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("stage", "apply", "restore"))
    parser.add_argument("--receipt")
    args = parser.parse_args()
    if args.mode == "stage":
        stage()
    else:
        publish(args.mode, args.receipt)
