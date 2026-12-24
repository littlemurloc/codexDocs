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
    assert roster["grid_size"]["items"] == [374, 140]
    assert roster["size"]["items"] == [374 + 8, 140 * 5 + 10 * 4 + 8]
    row = child(outer, "伙伴元素")
    selected = child(row, "整行选中框")
    assert selected["size"] == row["size"] == child(row, "详情bt")["size"]
    assert selected["image"] == 134221605
    assert row["children"].index(selected) < row["children"].index(child(row, "信息"))
    assert child(child(row, "头像裁切"), "头像")["size"]["items"] == [108, 108]
    for i in range(6):
        slot = child(detail, f"{i+1}星技能入口")
        assert slot["pos_data"]["items"][:2] == [647+260*(i//2), 447-210*(i%2)]
        assert child(slot, "技能图标")["size"]["items"] == [100, 100]
    recruit = at(ui, "主界面切页/切页伙伴内容/副界面切页/副切页1内容/右侧区域/抽装备区域")
    assert child(recruit, "装备单抽bt")["normal_picture"] == 134221605
    assert child(recruit, "装备十抽bt")["normal_picture"] == 134233071
    assert child(row, "bg")["image"] == 134236635
    assert child(child(detail, "bg"), "升星纸匣")["image"] == 134259297
    for i in range(1, 7):
        slot = child(detail, f"{i}星技能入口")
        frame = child(slot, f"武将技能金框{i}")
        assert frame["image"] == 134233839 and not frame["swallow_touches"]
        assert frame["pos_data"] == child(slot, "技能图标")["pos_data"]
        assert slot["children"].index(frame) > slot["children"].index(child(slot, "技能图标"))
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


def check_training(project, game):
    package = Path(__file__).resolve().parents[1] / "assets/art/packages/safezone-troop-gallery-v01"
    icons = read(package / "y3-icons.json")
    registry = read(project / "editor_table/resicon.json")
    page = read(game / "ui/安全区主界面.json")
    for name in "安全区主界面/主界面切页/切页主角内容/副界面切页/副切页4内容".split("/"):
        page = child(page, name)
    picture = child(child(page, "bg"), "兵种战场插画")
    actions = read(game / "global_trigger/function/new/UI/刷新安全区兵种选择.json")["action"]
    selected = {}
    for op in actions:
        if op["action_type"] != "IF_THEN_ELSE":
            continue
        test, yes, no = op["args_list"][:3]
        for action in yes["args_list"]:
            if action["action_type"] != "SET_UI_COMP_IMAGE_NEW":
                continue
            _, target, icon = action["args_list"]
            if target["args_list"] != [picture["uid"]]:
                continue
            source, compare, index = test["args_list"][0]["args_list"]
            assert source["args_list"][1]["args_list"] == ["安全区内页_兵种编号"]
            assert compare["args_list"] == ["=="]
            key = index["args_list"][0]
            assert key not in selected
            selected[key] = icon["args_list"][0]
            left = child(page, str(key))
            for branch, active in [(yes, True), (no, False)]:
                assert any(t["action_type"] == "SET_UI_COMP_VISIBLE"
                           and t["args_list"][1]["args_list"] == [active]
                           and t["args_list"][2]["args_list"] == [child(left, "兵种选中框")["uid"]]
                           for t in branch["args_list"])
    assert set(selected) == set(range(1, 6)) and len(set(selected.values())) == 5
    for i, name in enumerate(("dao", "bow", "spear", "shield", "horse"), 1):
        key = "troop_scene_" + name
        uid = selected[i]
        assert icons[key]["id"] == uid and f"ui/{uid}" in registry
        folder = project / "custom/OriginalRes/icon" / (key + ".package")
        assert read(folder / "meta.json")["id"] == uid
        source = (package / "art" / (key + ".png")).read_bytes()
        assert source == (folder / (key + ".png")).read_bytes()
        assert hashlib.sha256(source).hexdigest() == icons[key]["sha256"]
    assert picture["size"]["items"] == [806, 310] and picture["image"] == selected[1]
    outer = child(child(page, "左侧区域"), "grid_view")
    main = read(game / "ui/prefab/兵种养成主项.json")["data"]
    sub = read(game / "ui/prefab/兵种养成子项.json")["data"]
    inner = child(child(main, "兵种养成主项"), "grid_view_2")
    for grid, doc, rows in [(outer, main, 1), (inner, sub, 3)]:
        assert grid["grid_count"]["items"] == [0, 1]
        assert grid["grid_size"] == doc["size"] == doc["children"][0]["size"]
        w, h = grid["size"]["items"]
        cw, ch = grid["grid_size"]["items"]
        assert grid["grid_margin"] == [4]*4 and cw+8 <= w
        assert rows*ch + (rows-1)*grid["grid_space"]["items"][1] + 8 <= h
    footer = child(child(page, "右侧区域"), "抽装备区域")
    single, ten = (child(footer, k) for k in ("食物单抽bt", "食物十抽bt"))
    assert single["normal_picture"] == 134221605 and ten["normal_picture"] == 134221947
    assert single["pos_data"]["items"][1] == ten["pos_data"]["items"][1]
    assert footer["pos_data"]["items"][1] < 120
    print("Verified 5 training banners, active states, both prefab grids and supply buttons.")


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


def check_snow_pages(project, game):
    """Check live UI routes in addition to the source image receipts."""
    folder = Path(__file__).resolve().parents[1] / "assets/art/packages/safezone-snow-scenes-v01"
    receipts = read(folder / "y3-icons.json")
    manifest = read(folder / "manifest.json")
    registered = read(project / "editor_table/resicon.json")
    assert manifest.keys() == receipts.keys()
    icons = {}
    for name, asset in manifest.items():
        uid = receipts[name]["id"]
        native = project / "custom/OriginalRes/icon" / (name + ".package")
        source = folder / asset["file"]
        assert read(native / "meta.json")["id"] == uid and f"ui/{uid}" in registered
        assert source.read_bytes() == (native / source.name).read_bytes()
        assert hashlib.sha256(source.read_bytes()).hexdigest() == receipts[name]["sha256"] == asset["sha256"]
        icons[name.removeprefix("sz_snow_")] = uid
    assert len(set(icons.values())) == 9

    def at(node, path):
        for part in path.split("/"):
            node = child(node, part)
        return node

    def fits(grid, rows):
        for axis, count in enumerate([grid["grid_count"]["items"][1], rows]):
            extent = count * grid["grid_size"]["items"][axis] + (count - 1) * grid["grid_space"]["items"][axis]
            assert extent <= grid["size"]["items"][axis], (grid["name"], extent)

    safezone = read(game / "ui/安全区主界面.json")
    root = child(safezone, "安全区主界面")
    page = at(root, "主界面切页/切页伙伴内容/副界面切页/副切页2内容")
    trigger = read(game / "global_trigger/trigger/UI/安全区主界面.json")
    handlers = trigger["sub_trigger"]
    rows = read(game / "tables/仆从特殊能力表.json")["table_data"]["data"][2:]
    rows = {int(row[0]): row for row in rows if row[0]}
    assert set(rows) == {1, 2, 3, 4}
    for index, art in enumerate(("storm", "falcon", "beam", "siege"), 1):
        assert rows[index][4] == icons[art]
        name = f"奇策{index}"
        button = child(page, name)
        handler = handlers[str(2101241000 + index)]
        assert handler["trigger_id"] in trigger["action"]
        assert handler["event"][0]["args_list"][0]["args_list"] == [button["event_list"][0]["name"]]
        select, refresh = handler["action"]
        assert select["action_type"] == "SET_ENTITY_KV" and select["args_list"][2]["args_list"] == [index]
        assert refresh["action_type"] == "TRIGGER_UI_EVENT" and refresh["args_list"][2]["args_list"] == ["副切页2按钮_0"]
        ability = read(game / "editor_table/abilityall" / f"{rows[index][1]}.json")
        assert child(button, name + "图标")["image"] == ability["ability_icon"]
    assert child(page, "grid_view")["grid_size"] == read(game / "ui/prefab/特殊能力.json")["data"]["size"]
    chapter = at(root, "主界面切页/切页游戏内容/大地图")
    refresh = read(game / "global_trigger/function/业务逻辑/UI刷新&表现处理/动态刷新界面-关卡选择界面.json")
    for index, name in ((1, "pass"), (2, "river"), (4, "gate"), (5, "camp")):
        assert str(icons[name]) in str(refresh["action"])
        assert at(chapter, f"backGround/maps/map{index}/img/关隘小景{index}0/关隘小景{index}0画面")["image"] == icons[name]
    levels = at(chapter, "游戏难度选择/左侧内容/关卡选择列表")
    assert at(chapter, "游戏难度选择/确定bt")["normal_picture"] == 134233071
    assert at(chapter, "游戏难度选择/右侧内容/通关奖励/通关奖励纸匣")["image"] == 134259297
    assert at(chapter, "游戏难度选择/右侧内容/首通奖励纸匣")["image"] == 134259297
    level = at(read(game / "ui/prefab/关卡难度按钮.json")["data"], "选项/难度选择")
    assert child(level, "常态bg")["image"] == 134236635
    assert child(level, "选中底板")["image"] == 134221605
    assert not at(level, "lock/锁定灰玉")["swallow_touches"]
    assert levels["grid_size"] == read(game / "ui/prefab/关卡难度按钮.json")["data"]["size"]
    fits(levels, 3)
    draws = read(game / "ui/prefab/获取道具提示面板.json")["data"]
    grid = at(draws, "获取道具提示面板/image_11/grid_view")
    assert grid["grid_count"]["items"][1] == 5
    assert grid["grid_size"] == read(game / "ui/prefab/营地奖励条目.json")["data"]["size"]
    fits(grid, 2)
    board = read(game / "ui/动态白板(勿删).json")
    fits(at(board, "挂机总奖励提示面板/下次奖励列表"), 1)
    fits(at(board, "本次挂机奖励弹窗/本次奖励列表"), 1)
    scene = child(board, "安全区抽取演出")
    skip = child(scene, "点击跳过")
    assert skip["swallow_touches"] and skip["event_list"][0]["name"] == "安全区抽取演出_跳过"
    assert all(skip[state + "_picture"] == 999 for state in ("normal", "press", "suspend", "disabled"))
    player = read(game / "global_trigger/function/new/UI/播放安全区抽取演出.json")

    def branch(action, which):
        return action["args_list"][which]["args_list"]

    start = branch(player["action"][0], 2)
    registry = read(game / "uianim.json")
    vault_fx = next(a for a in safezone["anim_data"].values() if a["anim_name"] == "军藏宝库_开箱浮金")
    for mode, (group, name) in enumerate((("武将招募", "安全区_武将招募落印"),
                                           ("练兵补给", "安全区_军需开箱")), 1):
        layer = child(scene, group)
        assert child(layer, "演出场景")["image"] == (134232055 if mode == 1 else 134273940)
        calls = branch(start[8], mode)
        sequences = {n["uid"]: n for n in layer["children"] if n["type"] == 38}
        effects = [op for op in calls if op["action_type"] == "PLAY_UI_COMP_SEQUENCE"]
        assert len(effects) == len(sequences) == 9
        assert {op["args_list"][1]["args_list"][0] for op in effects} == set(sequences)
        for op in effects:
            node = sequences[op["args_list"][1]["args_list"][0]]
            assert op["op_arg"][0]["args_list"] == [False]
            assert (project / "editor_table/editorsequence" / f"{node['fx_id']}.json").is_file()
        play = calls[-1]
        assert play["action_type"] == "PLAY_UI_COMP_ANIM_NEW"
        guid = play["args_list"][1]["args_list"][0]
        anim = board["anim_data"][guid]
        assert board["ui_anims"].count(guid) == 1
        assert registry[guid] == anim and anim["group"] == board["uid"]
        assert anim["max_frame"] == vault_fx["max_frame"] and anim["f_rt"] == vault_fx["f_rt"]
        assert anim["anim_name"] == name and not anim["lp"]
        assert play["op_arg"][1]["args_list"] == [anim["max_frame"]]
        assert {track["name"] for track in anim["dt"]} == {n["uid"] for n in layer["children"]}
        names = {n["uid"]: n["name"] for n in layer["children"]}
        visible = next(t for t in anim["dt"] if names[t["name"]] == "亮相")
        assert next(c for c in visible["dt"] if c["tp"] == 5)["dt"]["14"]["val"]
        prize = child(layer, "亮相")
        for key in (("1415479820", "1549697549") if mode == 1 else ("1784578599", "1331593768")):
            actions = str(handlers[key]["action"])
            assert ("仆从品质" if mode == 1 else "兵种培养品质") in actions
            assert all(child(prize, part)["uid"] in actions for part in ("亮相图", "亮相名", "亮相图标"))
            assert actions.count(player["func_id"]) == 1
        fade_end = 0
        for track in anim["dt"]:
            opacity = next(c["dt"] for c in track["dt"] if c["tp"] == 4)
            frames = sorted(map(int, opacity))
            assert frames[0] == 0 and frames[-1] <= anim["max_frame"]
            assert opacity[str(frames[-1])]["val"] == 0
            fade_end = max(fade_end, next(i for i in frames if all(
                opacity[str(k)]["val"] == 0 for k in frames if k >= i)))
        timing = start[3] if mode == 1 else branch(start[5], 1)[0]
        for count in (1, 2):
            speed, delay = [op["args_list"][1]["args_list"][0] for op in branch(timing, count)]
            assert fade_end <= delay * speed * anim["f_rt"] < anim["max_frame"]
    print("Verified 9 registered images (8 active, 1 reserve), 4 ability events, chapter routes, reward grids and both reveal timelines.")


def check_progress_and_reveals(game):
    """Execute only the current preselection and award presentation ECA subsets."""
    handlers = read(game / "global_trigger/trigger/UI/安全区主界面.json")["sub_trigger"]
    entry = handlers["341737983"]["action"]
    refresh = read(game / "global_trigger/function/业务逻辑/UI刷新&表现处理/动态刷新界面-关卡选择界面.json")
    scene = child(read(game / "ui/动态白板(勿删).json"), "安全区抽取演出")

    def evaluate(node):
        if "items" in node:
            return node["items"][1]
        assert node.get("enable", True)
        op = node.get("action_type", node.get("condition_type", node.get("sub_type")))
        args = node.get("args_list", [])
        if op == 1:
            return evaluate(args[0]) if isinstance(args[0], dict) else args[0]
        if op in (6, 2, "VARIABLE"):
            return env[evaluate(args[0])]
        if op == "SET_VARIABLE":
            env[evaluate(args[0])] = evaluate(args[1])
        elif op == "IF_THEN_ELSE":
            side = 1 if all(map(evaluate, args[0]["args_list"])) else 2
            for action in args[side]["args_list"]:
                evaluate(action)
        elif op in ("STRING_COMPARE", "BOOL_COMPARE", "FLOAT_COMPARE"):
            x, sign, y = map(evaluate, args)
            return {"==": x == y, "<": x < y, ">": x > y, "<=": x <= y}[sign]
        elif op in ("INT_TO_STR", "STR_TO_INT"):
            return (str if op == "INT_TO_STR" else int)(evaluate(args[0]))
        elif op == "TRAVERSE_TABLE_NEW":
            for key in evaluate(args[0]):
                env["key"] = key
                for action in args[1]["args_list"]:
                    evaluate(action)
        elif op == "ITER_TABLE_KEY_INT":
            return env["key"]
        elif op in ("GET_STRING_TABLE_VAR_ND", "GET_BOOLEAN_TABLE_VAR_ND"):
            table, key, field = map(evaluate, args)
            return table[key][field]
        elif op == "SEND_CUSTOM_EVENT":
            assert evaluate(args[0]) == 1835202906 and args[2]["sub_type"] == "TRIGGER_PLAYER"
            env["events"].append(evaluate(args[1]))
        elif op in ("GET_INTEGER_TABLE_VAR_ND", "GET_ITEM_NAME_TABLE_VAR_ND"):
            tid, key, field = map(evaluate, args)
            assert tid == table_id
            return int(data[key][field])
        elif op in ("GET_ICON_BY_ITEM_TYPE", "GET_ITEM_CONF_NAME"):
            return op, evaluate(args[0])
        elif op in ("SET_UI_COMP_VISIBLE", "SET_UI_COMP_TEXT", "SET_UI_COMP_IMAGE_NEW",
                    "SET_UI_COMP_SEQUENCE", "SET_UI_IMAGE_COLOR_HEX"):
            assert args[0]["sub_type"] == "TRIGGER_PLAYER"
            target, value = (2, 1) if op == "SET_UI_COMP_VISIBLE" else (1, 2)
            env[targets[evaluate(args[target])]] = evaluate(args[value])
        else:
            raise AssertionError(op)

    def select_stage(progress, manual=None):
        env.clear()
        env.update({"玩家关卡信息-表": progress, "最高通关难度": 17, "events": []})
        for action in entry[2:]:
            evaluate(action)
        assert len(env["events"]) <= 1
        if not manual and not env["events"]:
            return None
        chapter = manual or env["events"][0]
        env.update({"关卡编号": chapter, "本章展示难度上限": 20})
        for action in refresh["action"][3:5]:
            evaluate(action)
        return int(chapter), env["最高通关难度"]

    env = {}
    rows = read(game / "tables/关卡介绍奖励表.json")["table_data"]["data"][2:]
    base = {int(r[0]): {"关卡": r[1], "挑战难度": r[2], "是否解锁": r[4] == "true"} for r in rows if r[0]}
    assert select_stage(base) == (1, 1)
    assert select_stage(base, "5") == (5, 1)
    assert select_stage({}) is None
    cases = [
        ({1: [1, 2, 3]}, (1, 3)), ({1: [1, 2, 3], 2: [1]}, (2, 1)),
        ({1: [1, 4, 7], 2: [], 5: [1, 10]}, (1, 7)), ({4: [1, 2, 9], 5: [11], 2: [20]}, (4, 9)),
        ({1: range(1, 21)}, (1, 20)), ({3: [1], 5: [1, 19], 6: [20]}, None),
        ({1: [1, 15], 2: [1, 11], 4: [1, 20]}, (4, 20)),
    ]
    rng = random.Random(601)
    for allowed, expected in cases:
        for _ in range(10):
            order = list(base)
            rng.shuffle(order)
            progress = {i: dict(base[i], 是否解锁=int(base[i]["挑战难度"]) in
                                allowed.get(int(base[i]["关卡"]), [])) for i in order}
            assert select_stage(progress) == expected

    rng = random.Random(3303)
    badges = [134276163, 134248017, 134217930, 134219724, 134261822]
    wheels = [134258838, 134237848, 134238845, 134253917, 134222391]
    corners = [134265726, 134251923, 134250153, 134273081, 134281494]
    samples_checked = 0
    for group, table, table_id, quality, keys in (
        ("武将招募", "仆从列表", "7db9ce05-ebe6-47f0-8332-c9c5a24fa1d3", "仆从品质", ("1415479820", "1549697549")),
        ("练兵补给", "队伍小兵清单", "1647ec51-03f9-42d2-99cc-f1ecf8b8299a", "兵种培养品质", ("1784578599", "1331593768")),
    ):
        targets = {n["uid"]: n["name"] for n in walk(child(scene, group))}
        rows = read(game / "tables" / (table + ".json"))["table_data"]["data"]
        data = {int(r[0]): dict(zip(rows[0], r)) for r in rows[2:] if r[0]}
        for row in data.values():
            assert 1 <= int(row[quality]) <= len(badges)
            assert read(game / "editor_table/editoritem" / f"{row['对应升星材料物品']}.json")["icon"]
        for count, key in zip((1, 10), keys):
            draw, = (a for a in handlers[key]["action"] if a["action_type"] == "IF_THEN_ELSE")
            success = draw["args_list"][1]["args_list"]
            loop = next((a for a in success if a["action_type"] == "FOR_INT_DO_ACTION_NEW"), None)
            body = loop["args_list"][3]["args_list"] if loop else success
            pick, = (a for a in body if a["action_type"] == "IF_THEN_ELSE" and "亮相行号" in str(a))
            samples = [[i] * count for i in data]
            if count == 10:
                samples += [rng.choices(list(data), k=10) for _ in range(100)]
            for sample in samples:
                env.clear()
                for action in success[:2]:
                    evaluate(action)
                for i in sample:
                    env["randomIndex"] = i
                    evaluate(pick)
                for action in success[-4:-1]:
                    evaluate(action)
                best = max(sample, key=lambda i: int(data[i][quality]))
                item = data[best]["对应升星材料物品"]
                level = int(data[best][quality]) - 1
                assert env["亮相行号"] == best
                assert env["亮相图"] == ("GET_ICON_BY_ITEM_TYPE", item)
                assert env["亮相名"] == ("GET_ITEM_CONF_NAME", item)
                assert env["亮相图标"] == badges[level] and env["品阶光轮"] == wheels[level]
                assert env["金焰轮"] == (level == 4)
                assert all(env[f"亮相图角{idx}"] == corners[level] for idx in range(4))
                samples_checked += 1
    print(f"Verified {3 + 10 * len(cases)} stage selections and {samples_checked} reveal samples.")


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
    check_training(project, game)
    check_snow_pages(project, game)
    check_progress_and_reveals(game)
    check_draws(game)
