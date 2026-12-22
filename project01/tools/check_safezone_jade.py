"""Read-only checks for ProjectMonster02/map3. Run with an explicit project path."""
import argparse
import hashlib
import json
import random
from pathlib import Path


def read(path):
    return json.loads(path.read_bytes())


def child(node, name):
    return next(c for c in node["children"] if c["name"] == name)


def walk(node):
    yield node
    for c in node["children"]:
        yield from walk(c)


def check_vault_alignment(project, game):
    """Verify the fixed camp, editor registrations and all five troop icon routes."""
    package = Path(__file__).resolve().parents[1] / "assets/art/packages/safezone-vault-aligned-v04"
    receipts = read(package / "y3-icons.json")
    registry = read(project / "editor_table/resicon.json")
    assert len({a["id"] for a in receipts.values()}) == len(receipts) == 12
    for key, record in receipts.items():
        uid = record["id"]
        original = package / record["file"]
        native = project / "custom/OriginalRes/icon" / (key + ".package")
        assert f"ui/{uid}" in registry and read(native / "meta.json")["id"] == uid
        assert read(project / "editor_table/editoricon" / f"{uid}.json")["res_name"] == original.name
        assert original.read_bytes() == (native / original.name).read_bytes()
        assert hashlib.sha256(original.read_bytes()).hexdigest() == record["sha256"]

    def at(n, path):
        for part in path.split("/"):
            n = child(n, part)
        return n

    def actions(obj):
        if isinstance(obj, dict):
            if "action_type" in obj and obj.get("enable", True):
                yield obj
            for part in obj.values():
                yield from actions(part)
        if isinstance(obj, list):
            for part in obj:
                yield from actions(part)

    ui = at(read(game / "ui/安全区主界面.json"), "安全区主界面")
    styles = read(game / "tables/安全区界面风格配置表.json")["table_data"]["data"][2:]
    assert [i[0] for i in styles if int(i[3]) or int(i[4])] == ["6"]
    assert all(int(n) == 1 for n in styles[5][3:5])
    assert not at(ui, "风格外观模板/皮肤6/界面风格 ▾").get("visible", True)
    funcs = game / "global_trigger/function/new/UI"
    init = read(funcs / "初始化安全区界面风格.json")["action"]
    assert "GET_PLAYER_SAVE_DATA_INT_VALUE" not in str(init)
    assert init[0]["args_list"][1]["args_list"][0]["args_list"][1]["args_list"] == [6]
    detail = at(ui, "主界面切页/切页伙伴内容/副界面切页/副切页1内容/伙伴详细信息面板")
    clip = child(detail, "身份肖像裁切")
    portrait = child(clip, "所选武将半身像")
    assert clip["clip_enabled"] and clip["size"]["items"] == [468, 748]
    assert portrait["pos_data"]["items"][1] + portrait["size"]["items"][1] / 2 == 748
    roster = at(ui, "主界面切页/切页伙伴内容/副界面切页/副切页1内容/grid_view")
    outer = read(game / "ui/prefab/伙伴元素.json")["data"]
    assert outer["size"] == child(outer, "伙伴元素")["size"] == roster["grid_size"]
    assert roster["size"]["items"] == [374 + 8, 120 * 5 + 10 * 4 + 8]
    profiles = read(package / "portrait-layout.json")
    assert {n["unit"] for n in profiles.values()} == {
        r[1] for r in read(game / "tables/仆从列表.json")["table_data"]["data"][2:]
    }
    by_unit = {}
    for branch in actions(read(funcs / "刷新安全区武将选择.json")["action"]):
        if branch["action_type"] != "IF_THEN_ELSE":
            continue
        cond, body = branch["args_list"][:2]
        seq = body["args_list"]
        if len(seq) != 2 or seq[0]["action_type"] != "SET_UI_COMP_SIZE":
            continue
        if seq[0]["args_list"][1]["args_list"] != [portrait["uid"]]:
            continue
        assert seq[1]["action_type"] == "SET_UI_COMP_POSITION_NO_TRANS"
        assert seq[1]["args_list"][1]["args_list"] == [portrait["uid"]]
        unit = cond["args_list"][0]["args_list"][2]["args_list"][0]
        assert unit not in by_unit
        by_unit[unit] = [p["args_list"][0] for n in seq for p in n["args_list"][2:]]
    for name, profile in profiles.items():
        w, h, x, y = by_unit[profile["unit"]]
        assert [w, h, x, y] == [profile[k] for k in ("width", "height", "x", "y")], name
        assert abs(w * 1156 / 512 - h) <= .5
        assert x - w / 2 <= 0 and x + w / 2 >= 468 and y - h / 2 <= 0 and y + h / 2 >= 748
    for tag, folder in [("主", "套装区域/上部区域"), ("子", "上部区域")]:
        key = f"兵种养成{tag}项"
        row = at(read(game / f"ui/prefab/{key}.json")["data"], f"{key}/{folder}")
        for prop in ("size", "pos_data", "anchor"):
            assert child(row, "激活bt")[prop] == child(row, "培养生效特效定位")[prop]
    fx = [a for a in actions(read(game / "global_trigger/trigger/UI/安全区主界面.json"))
          if a["action_type"] == "SET_UI_COMP_POSITION_NO_TRANS" and "升星特效-序列帧" in str(a)]
    assert len(fx) == 3
    for action in fx:
        for expr, dim in zip(action["args_list"][2:], ["WIDTH", "HEIGHT"]):
            value, op, divisor = expr["args_list"]
            assert value["sub_type"] == "GET_UI_COMP_" + dim
            assert op["args_list"] == ["/"] and divisor["args_list"] == [2]
    grades = read(funcs / "应用安全区武将品质外观.json")["action"][0]["args_list"][1]["args_list"]
    expected = ["n_bronze", "r_jade", "sr_indigo", "ssr_violet", "ur_amber", "sur_vermilion", "tur_blackgold"]
    branches = [n for n in grades if n["action_type"] == "IF_THEN_ELSE"]
    for i, grade in enumerate(expected, 1):
        cond, body = branches[i - 1]["args_list"][:2]
        assert cond["args_list"][0]["args_list"][2]["args_list"] == [i]
        assert any(a["action_type"] == "SET_VARIABLE" and "品质背景贴图" in str(a["args_list"][0])
                   and a["args_list"][1]["args_list"] == [receipts["bg_" + grade]["id"]] for a in actions(body))
    assert any(a["action_type"] == "SET_UI_COMP_IMAGE_NEW" and
               a["args_list"][1]["args_list"] == [child(detail, "立绘底色")["uid"]] and
               "品质背景贴图" in str(a["args_list"][2]) for a in actions(grades))
    prefab = at(read(game / "ui/prefab/伙伴元素.json")["data"], "伙伴元素/兵种")
    for name, key, unit, item in [
        ("刀兵", "dao", 134270627, 134282146), ("弓兵", "bow", 134281982, 134251897),
        ("枪兵", "spear", 134278489, 134277239), ("盾兵", "shield", 134236300, 134256197),
        ("骑兵", "horse", 134278285, 134251038)
    ]:
        icon = receipts["troop_" + key]["id"]
        assert read(game / f"editor_table/editorunit/{unit}.json")["icon"] == icon
        assert read(game / f"editor_table/editoritem/{item}.json")["icon"] == icon
        assert at(ui, f"武将说明与收益弹窗/说明内容/属性加成/选择{name}/军徽{name}")["image"] == icon
        flag = child(prefab, name)
        assert flag["bg_image_normal"] == flag["check_image_normal"] == icon
    print("Verified fixed camp, 7 quality backgrounds, 27 portrait sizes and 5 troop icon routes.")


def check_ui(project, game):
    assets = Path(__file__).resolve().parents[1] / "assets/art/packages"
    files = ["安全区主界面", "newToolTips", "prefab/伙伴元素", "prefab/兵种养成主项",
             "prefab/兵种养成子项", "prefab/关卡难度按钮", "prefab/单位属性条目"]
    docs = [read(game / "ui" / (name + ".json")) for name in files]
    registered = read(project / "editor_table/resicon.json")
    sizes = {}
    for package in ("safezone-jade-snow-camp-v01", "safezone-jade-interiors-v01"):
        folder = assets / package
        manifest = read(folder / "manifest.json")
        receipt = read(folder / "y3-icons.json")
        assert manifest.keys() == receipt.keys()
        for name, asset in manifest.items():
            uid = receipt[name]["id"]
            source = folder / asset["file"]
            native = project / "custom/OriginalRes/icon" / (name + ".package")
            assert read(native / "meta.json")["id"] == uid
            record = read(project / "editor_table/editoricon" / f"{uid}.json")
            assert record["res_name"] == source.name and f"ui/{uid}" in registered
            assert source.read_bytes() == (native / source.name).read_bytes()
            assert hashlib.sha256(source.read_bytes()).hexdigest() == asset["sha256"] == receipt[name]["sha256"]
            assert uid not in sizes
            sizes[uid] = tuple(map(int, record["size"].upper().split("X")))
            assert sizes[uid] == tuple(asset["size"])
    used = set()
    for doc in docs:
        for n in walk(doc.get("data", doc)):
            for prefix in ("", "normal_", "press_", "suspend_", "disabled_"):
                uid = n.get(prefix + "picture" if prefix else "image")
                if uid not in sizes:
                    continue
                used.add(uid)
                if not n.get("is_scale9_enable"):
                    continue
                w, h = n["size"]["items"]
                l, t, r, b = n[prefix + "cap_insets"]["items"]
                assert l + r < min(w, sizes[uid][0]) and t + b < min(h, sizes[uid][1]), n["name"]
    assert used == sizes.keys(), sizes.keys() - used
    root = child(docs[0], "安全区主界面")
    tabs = child(child(child(root, "主界面切页"), "切页伙伴内容"), "副界面切页")
    for index, label in enumerate(("副切页2按钮", "副切页1按钮")):
        assert child(tabs, label)["normal_picture"] == tabs["btn_image"][index]
    details = child(child(tabs, "副切页1内容"), "伙伴详细信息面板")
    effect, button = (child(details, k) for k in ("培养生效特效定位", "升星操作"))
    assert effect["pos_data"] == button["pos_data"] and effect["size"] == button["size"]
    for name in ("des", "textContent"):
        assert child(child(docs[1], "tips_node"), name)["size_change_according_children"]
    print(f"Verified {len(docs)} UI files and {len(used)} registered icons.")


def candidates(branch, pool, rank, excluded, rng):
    """Interpret the hero branch only. Unsupported expressions fail explicitly."""
    env = {"单位类型": 0, "品质": rank, "当前可用最高品质": 0, "去重数组-单位类型": excluded,
           "去重后单位类型-数组": {}, "查询表": pool, "指定抽取类型-字符": "伙伴"}

    def evaluate(node):
        if not isinstance(node, dict):
            return node
        if "items" in node:
            return env[node["items"][1]]
        if node.get("enable") is False:
            return None
        op = node.get("action_type", node.get("condition_type", node.get("sub_type")))
        args = node.get("args_list", [])
        if op == "IF_THEN_ELSE":
            index = 1 if all(evaluate(c) for c in args[0]["args_list"]) else 2
            for action in args[index]["args_list"]:
                evaluate(action)
            return None
        if op == "SET_VARIABLE":
            dest = args[0]["args_list"]
            key = dest[0]["items"][1]
            if len(dest) == 1:
                env[key] = evaluate(args[1])
            else:
                env[key][evaluate(dest[1])] = evaluate(args[1])
            return None
        if op == "TRAVERSE_TABLE_NEW":
            for row in evaluate(args[0]):
                env["row"] = row
                for action in args[1]["args_list"]:
                    evaluate(action)
            return None
        if op == "ITER_TABLE_KEY_INT":
            return env["row"]
        a = [evaluate(v) for v in args]
        if op in (1, 2, 6, "VARIABLE"):
            return a[0] if len(a) == 1 else a[0][a[1]]
        if op in ("GET_INTEGER_TABLE_VAR_ND", "GET_UNIT_NAME_TABLE_VAR_ND"):
            return a[0][a[1]][a[2]]
        if op in ("FLOAT_COMPARE", "STRING_COMPARE"):
            x, cmp, y = a
            return {"==": x == y, ">": x > y, "<": x < y}[cmp]
        if op == "DICT_HAS_VALUE":
            return a[1] in a[0]
        if op == "BOOL_NOT":
            return not a[0]
        if op == "LEN_OF_VAR":
            return len(a[0])
        if op == "INT_PLUS_ONE":
            return a[0] + 1
        if op == "RANDOM_INT":
            return rng.randint(*a)
        raise ValueError(f"Unsupported Y3 operation {op}")

    evaluate(branch)
    return env["单位类型"], set(env["去重后单位类型-数组"].values())


def check_draws(game):
    def rows(table):
        data = read(game / "tables" / (table + ".json"))["table_data"]["data"]
        return [dict(zip(data[0], r)) for r in data[2:] if r[0]]

    heroes = rows("仆从列表")
    pool = {int(r["key"]): {"单位类型": r["单位类型"], "仆从品质": int(r["仆从品质"])} for r in heroes}
    assert len(pool) == len(heroes) == len({r["单位类型"] for r in heroes}) >= 10
    for row in heroes:
        for col, kind in (("单位类型", "editorunit"), ("对应升星材料物品", "editoritem")):
            assert (game / "editor_table" / kind / f"{row[col]}.json").is_file(), row
    weights = [r for r in rows("局外抽取池品质权重表") if r["key"].startswith("伙伴池子")]
    ranks = sorted({i for r in weights for i in range(1, 11) if int(r[f"权重品质{i}"] or 0)})
    assert ranks and all(any(int(r[f"权重品质{i}"] or 0) > 0 for i in ranks) for r in weights)
    func = game / "global_trigger/function/业务逻辑/参数回调/返回【局外抽取结果】根据品质随机获得.json"
    branch = read(func)["action"][2]
    rng = random.Random(3001)

    def check(rank, used, data=pool):
        left = {r["单位类型"]: r["仆从品质"] for r in data.values() if r["单位类型"] not in used}
        target = rank if rank in left.values() else max(left.values(), default=None)
        expected = {unit for unit, value in left.items() if value == target}
        picked, actual = candidates(branch, data, rank, used, rng)
        assert actual == expected and (picked in actual if actual else picked == 0), (rank, used)
        return picked

    # Empty rank, exhausted rank, no candidates, and a newly populated rank.
    cases = [[], [r["单位类型"] for r in heroes]]
    cases.extend([[r["单位类型"] for r in pool.values() if r["仆从品质"] == rank]
                  for rank in sorted({r["仆从品质"] for r in pool.values()})])
    for rank in ranks:
        for used in cases:
            check(rank, used)
        check(rank, [], {**pool, -1: {"单位类型": -1, "仆从品质": 4}})
    sequences = [[rank] * 10 for rank in ranks] + [[rng.choice(ranks) for _ in range(10)] for _ in range(100)]
    for sequence in sequences:
        used = []
        for rank in sequence:
            used.append(check(rank, used))
        assert len(set(used)) == 10
    print(f"Checked {len(weights)} weight rows, {len(ranks)*(len(cases)+1)} boundary cases, "
          f"{len(sequences)} ten-draw sequences. No currency or save operations simulated.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    project = parser.parse_args().project
    game = project / "maps/map3"
    check_ui(project, game)
    check_vault_alignment(project, game)
    check_draws(game)
