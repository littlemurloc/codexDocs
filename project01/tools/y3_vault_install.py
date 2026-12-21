"""Install reviewed vault tables without reintroducing retired level rewards."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
from datetime import datetime
from y3_vault_tables import BASE, DEFAULT, TARGET, build, require

PROJECT = Path("D:/littl/testTempFile/ProjectMonster02")
PACKAGE = BASE / "assets/art/packages/safezone-vault-jade-v01"


def bind_art(tables, project=PROJECT, package=PACKAGE):
    """Generate the engine image columns from the verified receipt, never row order."""
    art = json.loads((package / "manifest.json").read_bytes())
    receipt = json.loads((package / "y3-icons.json").read_bytes())
    require(len(art) == 86 and set(receipt) == set(art), "资源未导入完整")
    ids = set()
    for key, spec in art.items():
        item = receipt[key]
        icon = item["id"]
        require(type(icon) is int and icon > 0 and icon not in ids, key)
        ids.add(icon)
        require(key == "vault_" + spec["id"].lower() and spec["file"] == f"png/{key}.png", key)
        source = project / "custom/OriginalRes/icon" / (key + ".package")
        meta = json.loads((source / "meta.json").read_bytes())
        entry = json.loads((project / f"editor_table/editoricon/{icon}.json").read_bytes())
        require(entry["key"] == meta["id"] == icon, key)
        require(entry["res_name"] == meta["source_path"] == key + ".png", key)
        require(entry["size"].upper() == f'{spec["width"]}X{spec["height"]}', key)
        for png in [package / spec["file"], source / (key + ".png")]:
            require(hashlib.sha256(png.read_bytes()).hexdigest() == spec["sha256"] == item["sha256"], png)
    return image_columns(tables, art, receipt)


def image_columns(tables, art, receipt):
    data = copy.deepcopy(tables)
    used = set()

    def lookup(code, name):
        key = "vault_" + code.lower()
        require(key not in used and art[key]["name"] == name, (key, name))
        used.add(key)
        return receipt[key]["id"]

    for title in ("藏品", "遗物", "宝箱池"):
        fields, types, *rows = data["军藏_" + title]["table_data"]["data"]
        cols = ["宝箱图标", "宝箱插画"] if title == "宝箱池" else ["展示图标"]
        fields.extend(cols)
        types.extend(["image"] * len(cols))
        for row in rows:
            code, name = row[:2]
            if title == "宝箱池":
                row.extend([lookup("chest"+code, name+"宝箱"), lookup("scene"+code, name+"宝箱插画")])
            else:
                row.append(lookup(code, name))
    require(set(art) - used == {"vault_ticket", "vault_spirit", "vault_points", "vault_ding"}, "图标绑定遗漏")
    return data


def entries(groups):
    for node in groups:
        if "group" in node:
            yield from entries(node["group"])
        elif "items" in node:
            yield node["items"]


def runtime_tables(project, tables):
    if "军藏_通关发券" not in tables:
        return tables
    migrated = []
    for level in ("map3", "EntryMap"):
        path = project / "maps" / level / "tables" / "关卡介绍奖励表.json"
        migrated.append(path.exists() and "高难累计奖励" in json.loads(path.read_bytes())["table_data"]["data"][0])
    require(migrated[0] == migrated[1], "两张地图关卡奖励表迁移状态不一致")
    return {k: t for k, t in tables.items() if k != "军藏_通关发券"} if migrated[0] else tables


def plan(project, tables, original_tables=None):
    tables = runtime_tables(project, tables)
    changes = {}
    for level in ("map3", "EntryMap"):
        root = project / "maps" / level
        index = root / "editor/tableeditorgroupinfo.json"
        original = index.read_bytes()
        groups = json.loads(original)
        dest = next(g["group"] for g in groups if g.get("name") == "new") if level == "map3" else groups
        old = list(entries(groups))
        files = list((root / "tables").glob("*.json"))
        existing = [(json.loads(p.read_bytes()).get("tid"), p.stem) for p in files]
        for name, spec in tables.items():
            target = root / "tables" / (name + ".json")
            pair = [spec["tid"], name]
            for registry in (old, existing):
                conflicts = [list(x) for x in registry if x[0] == pair[0] or x[1] == name]
                require(not conflicts or conflicts == [pair], (level, name, conflicts))
            before = target.read_bytes() if target.exists() else None
            if before is None or json.loads(before) != spec:
                if before is not None:
                    require(original_tables and json.loads(before) == original_tables[name],
                            f"本地配表已修改 {target}")
                changes[target] = (before, (json.dumps(spec, ensure_ascii=False, indent=4)+"\n").encode())
            if pair not in old:
                dest.append({"__tuple__": True, "items": pair})
        if groups != json.loads(original):
            def encode(data):
                native = level == "map3"
                raw = json.dumps(data, ensure_ascii=native, indent=1 if native else 2,
                                 separators=(", " if native else ",", ": "))
                if original.endswith(b"\n"):
                    raw += "\n"
                return raw.replace("\n", "\r\n" if b"\r\n" in original else "\n").encode()
            require(encode(json.loads(original)) == original, f"未知目录格式 {index}")
            changes[index] = (original, encode(groups))
    return changes


def publish(changes):
    def guard():
        require(not list((PROJECT / "lock").glob("*.lock")), "请先保存并关闭 Y3")
    guard()
    backup = BASE / "tmp/vault-backups" / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup.mkdir(parents=True, exist_ok=False)
    for p, (before, after) in changes.items():
        require(p.resolve().is_relative_to(PROJECT.resolve() / "maps"), p)
        if before is not None:
            copy = backup / p.relative_to(PROJECT)
            copy.parent.mkdir(parents=True, exist_ok=True)
            copy.write_bytes(before)
    print("备份", backup)
    for p, (before, after) in changes.items():
        guard()
        if before is None:
            with p.open("xb") as f:
                f.write(after)
        else:
            require(p.read_bytes() == before, f"文件有并行改动 {p}")
            stage = p.with_suffix(".vault.tmp")
            with stage.open("xb") as f:
                f.write(after)
            stage.replace(p)
        require(p.read_bytes() == after, p)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--install", action="store_true")
    parser.add_argument("--bind-art", action="store_true", help="用已核实的 Y3 图标生成展示列")
    args = parser.parse_args()
    tables = build(DEFAULT)
    require(len(tables) == 9, "需要9张表")
    for name, spec in tables.items():
        require(json.loads((TARGET / (name + ".json")).read_bytes()) == spec, name)
    original = tables
    if args.bind_art:
        tables = bind_art(original)
    tables = runtime_tables(PROJECT, tables)
    changes = plan(PROJECT, tables, original)
    print(len(tables), "张表", sum(len(t["table_data"]["data"])-2 for t in tables.values()),
          "行，待写入文件数", len(changes))
    if changes and args.install:
        publish(changes)
        require(not plan(PROJECT, tables), "回读不一致")
        print("map3 和 EntryMap 配表及注册均已回读")
