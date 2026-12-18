"""Read-only integration checks against the installed map3 ECA, not engine verification."""

import json
import operator
import os
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import y3_diaochan as dc
from y3_hero_repair_p1_shared import walk

import y3_diaochan_show as show

PROJECT = Path(os.environ.get("Y3_PROJECT", "D:/littl/testTempFile/ProjectMonster02"))


def events(eca):
    return {t["event"][0]["event_type"]: t["action"] for t in eca["trigger_dict"].values()}


class Battle:
    """Interpret the emitted skill nodes. Engine callbacks are simulated."""

    def __init__(self, data, thread=None, passive=None):
        self.events = events(data)
        self.units = {}
        self.add("self", 0, team=0)
        self.vars, self.kv = {}, {"thread": {}, "self": {}, "passive": {}}
        self.core = self.link = None
        self.stacks = 1
        self.losing_core = None
        self.listeners = {}
        self.deaths, self.fx, self.beam = {}, [], None
        self.hp, self.buffs, self.skills = {}, {}, {}
        self.contributions = {}
        self.ranges = {"thread": 600}
        self.refunds = 0
        self.normal = True
        self.current = self.target = self.order = None
        self.phase, self.cd, self.free = 2, 0, True
        if thread:
            self.triggers = thread["trigger_dict"]
            self.mod_events = events(thread)
            self.core = object()
            self.skills[dc.SKILLS[1]] = "passive"
            self.skill = "passive"
            self.run(events(passive)["ABILITY_OBTAIN"])
        self.skill = "thread"
        self.hits = []
        self.after_hit = lambda: None
        self.run(self.events["ABILITY_OBTAIN"])

    def add(self, name, pos, *tags, team=1, alive=True):
        self.units[name] = (pos, tags, team, alive)

    def value(self, node):
        args, op = node["args_list"], node["sub_type"]
        if op == 1:
            return args[0]
        if op == 4:
            return self.vars[args[0]["items"][1]]
        if op == "CREATE_LINK_SFX_FROM_UNIT_TO_UNIT":
            assert self.beam is None
            self.beam = object()
            self.fx.append(("tie", *map(self.value, args)))
            return self.beam
        if op == 11:
            return self.vars[args[0]["items"][1]]
        if op == 6:
            assert args[0]["items"][1] == "当前游戏进程阶段"
            return self.phase
        if op in ("GET_FLOAT_KV", "GET_UNIT_ENTITY_KV", "GET_UNIT_GROUP_KV", "GET_MODIFIER_ENTITY_KV"):
            return self.kv[self.value(args[0])][self.value(args[1])]
        if op == "UNIT_HAS_TAG":
            return self.value(args[1]) in self.units[self.value(args[0])][1]
        if op == "GET_ABILITY_BY_AID":
            owner, kind, key = map(self.value, args)
            assert owner == "self" and kind == 2 and key in dc.SKILLS[1::2]
            return self.skills.get(key)
        if op == "GET_LAST_MODIFIER_INSTANCE":
            owner, key = map(self.value, args)
            if key in (dc.CORE, dc.THREAD):
                assert owner == "self"
                return {dc.CORE: self.core, dc.THREAD: self.link}[key]
            return self.buffs.get((owner, key))
        if op == "RELATED_ABILITY":
            return self.value(args[0])[0]
        if op == "GET_HP_CUR":
            return self.hp.get(self.value(args[0]), (100, 100))[0]
        if op == "GET_BUFF_TIME":
            assert self.value(args[0]) is self.link
            return self.remaining
        if op == "VARIABLE":
            return args[0]["items"][1]
        if op == "GET_UNIT_ATTR":
            if self.value(args[2]) == "hp_max":
                return self.hp.get(self.value(args[0]), (100, 100))[1]
            assert self.value(args[2]) == "attack_phy"
            return 100
        if op == "GET_ABILITY_FLOAT_ATTR":
            assert self.value(args[1]) == "ability_cast_range"
            return self.ranges[self.value(args[0])]
        if op == "UNIT_ENTITY_POINT":
            return self.units[self.value(args[0])][0]
        if op == "CONST_CIRCULAR_SHAPE":
            return self.value(args[0])
        if op == "GET_POINTS_DIS":
            return abs(self.value(args[0])-self.value(args[1]))
        if op == "ARITHMETIC_OPERATION":
            a, sign, b = map(self.value, args)
            return {"+": operator.add, "-": operator.sub, "*": operator.mul, "/": operator.truediv}[sign](a, b)
        return {"CUR_ABILITY": self.skill, "ABILITY_OWNER": "self", "NONE_UNIT": None,
                "MODIFIER_OWNER": "self", "CUR_MODIFIER": self.losing_core or self.link,
                "GET_ABILITY_TARGET_UNIT_FROM_EVENT": self.target, "FOR_EACH_SELECTED_UNIT": self.current,
                "GET_BOOLEAN_KV": True, "ABILITY_CD_LEFT_TIME": self.cd,
                "97642c3d802a5935a73289745a266ac8": self.free,
                "ad78a5894ddd11f1b6c7c38ad8301641": "技能01"}[op]

    def condition(self, node):
        op, args = node["condition_type"], node["args_list"]
        if op == "OR":
            return any(self.condition(c) for c in args[0]["args_list"])
        if op == "GET_IS_NORMAL_HIT_FROM_EVENT":
            return self.normal
        a = self.value(args[0])
        if op == "BOOL_NOT":
            return not a
        if op == "HAS_KV_ANY":
            return self.value(args[1]) in self.kv[a]
        if op == "TYPE_IS_EXIST":
            return a is not None
        if op == "IS_UNIT_ALIVE":
            return self.units[a][3]
        if op == "UNIT_HAS_TAG":
            return self.value(args[1]) in self.units[a][1]
        if op == "IS_ENEMY":
            return self.units[a][2] != self.units[self.value(args[1])][2]
        if op == "IS_ALLY":
            return self.units[a][2] == self.units[self.value(args[1])][2]
        if op in ("BOOL_COMPARE", "UNIT_COMPARE", "FLOAT_COMPARE", "MODIFIER_COMPARE"):
            sign, b = map(self.value, args[1:])
            return {"==": operator.eq, "!=": operator.ne, "<": operator.lt, ">=": operator.ge,
                    ">": operator.gt, "<=": operator.le}[sign](a, b)
        raise AssertionError(op)

    def run(self, actions):
        for node in actions:
            if isinstance(node, int):
                t = self.triggers[str(node)]
                dest, registration = t["sub_trigger_owner_set_var_action"]["args_list"]
                assert registration["sub_type"] == "REG_MODIFIER_TRIGGER"
                assert self.value(registration["args_list"][0]) == node
                src, event = map(self.value, t["event"][0]["args_list"])
                table = {"ET_UNIT_HURT_OTHER": self.listeners, "ET_UNIT_DIE": self.deaths}[event]
                assert src and self.value(dest) not in table
                table[self.value(dest)] = (src, t)
                continue
            if not node["enable"]:
                continue
            op, args = node["action_type"], node["args_list"]
            if op == "IF_THEN_ELSE":
                yes = all(self.condition(c) for c in args[0]["args_list"])
                self.run(args[1 if yes else 2]["args_list"])
            elif op == "SET_ENTITY_KV":
                self.kv[self.value(args[0])][self.value(args[1])] = self.value(args[2])
            elif op == "ADD_MODIFIER":
                assert all(node["op_arg_enable"][:3])
                unit, key = map(self.value, args)
                caster, ability, duration = map(self.value, node["op_arg"][:3])
                assert caster == "self" and ability and duration > 0
                if key != dc.THREAD:
                    self.buffs[unit, key] = (ability, duration)
                    continue
                assert unit == "self" and self.link is None
                self.remaining = self.value(node["op_arg"][2])
                self.link = object()
                self.kv[self.link] = {}
                self.run(self.mod_events["OBTAIN_MODIFIER"])
            elif op == "REMOVE_BUFF_INS":
                assert self.value(args[0]) is self.link
                self.expire()
            elif op == "UNREG_TRIGGER":
                handle = self.value(args[0])
                table = self.deaths if handle in self.deaths else self.listeners
                del table[handle]
            elif op == "REMOVE_LINK_SFX":
                assert self.beam and self.value(args[0]) is self.beam
                self.beam = None
                self.fx.append(("cut",))
            elif op == "CREATE_LINK_SFX_FROM_UNIT_TO_UNIT1":
                assert node["op_arg_enable"][0]
                self.fx.append(("pulse", *map(self.value, args), self.value(node["op_arg"][0])))
            elif op == "CREATE_SFX_ON_UNIT_3":
                self.fx.append(("badge", *map(self.value, args[:2])))
            elif op == "CREATE_SFX_ON_POINT_NEW":
                self.fx.append(("flash", *map(self.value, args), self.value(node["op_arg"][7])))
            elif op == "ADD_MODIFIER_OWNER_ATTR":
                buff, key, attr, amount = map(self.value, args)
                assert attr == "ATTR_ALL_RATIO"
                self.contributions[buff] = (key, amount)
            elif op == "CLEAR_MODIFIER_OWNER_ATTR":
                del self.contributions[self.value(args[0])]
            elif op in ("SET_BUFF_STACK", "ADD_BUFF_STACK"):
                core, value = map(self.value, args)
                assert core is self.core and core is not None
                self.stacks = value if op == "SET_BUFF_STACK" else self.stacks + value
                assert 1 <= self.stacks <= 5
            elif op == "SET_VARIABLE":
                self.vars[args[0]["args_list"][0]["items"][1]] = self.value(args[1])
            elif op == "RUN_LOOP_TIMER":
                self.timer = args[3]["args_list"]
            elif op == "PICK_UNIT_DO_ACTION":
                group = args[0]
                if group["sub_type"] == "GET_UNIT_GROUP_KV":
                    members = self.value(group)
                else:
                    assert group["op_arg_enable"][0]
                    camp = {"PLAYER_ENEMY": 1, "OWNER_PLAYER": 0}[group["op_arg"][0]["sub_type"]]
                    center, radius = map(self.value, group["args_list"])
                    members = [name for name, (pos, _, team, _) in self.units.items()
                               if team == camp and abs(pos-center) <= radius]
                prev = self.current
                for self.current in members:
                    self.run(args[1]["args_list"])
                self.current = prev
            elif op == "UNIT_RELEASE_COMMAND":
                assert args[1]["op_arg_enable"][2]
                self.order = self.value(args[1]["op_arg"][2])
            elif op == "APPLY_DAMAGE":
                assert self.value(args[0]) == "self"
                assert self.value(args[3]) == 1
                self.hits.append((self.value(args[2]), self.value(args[4])))
                self.after_hit()
            elif op == "DELETE_TIMER":
                self.timer = None
            elif op == "IMMEDIATELY_CLEAR_CD":
                self.refunds += 1
            elif op != "PLAY_ANIMATION":
                raise AssertionError(op)

    def cast(self):
        self.order = None
        self.run(self.timer)
        if self.order is not None:
            self.target = self.order
            self.run(self.events["ABILITY_SP_END"])
        return self.hits

    def expire(self):
        lost, self.losing_core = self.losing_core, None
        self.run(self.mod_events["LOSS_MODIFIER"])
        del self.kv[self.link]
        self.link = None
        self.losing_core = lost

    def attack(self, src, normal=True):
        self.normal = normal
        for unit, trigger in list(self.listeners.values()):
            if src == unit and all(self.condition(c) for c in trigger["condition"]):
                self.run(trigger["action"])


@unittest.skipUnless((PROJECT / dc.ARCHIVE).exists(), "set Y3_PROJECT to ProjectMonster02")
class Candidate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ids = {dc.HERO, dc.MATERIAL, dc.CORE, dc.THREAD, dc.WEAK, dc.HASTE, dc.CHARM, *dc.SKILLS}
        cls.files = {}
        for folder in ("editor_table/*", "unit", "ability", "modifier"):
            for path in (PROJECT / dc.MAP).glob(folder + "/1342870*.json"):
                if int(path.stem) in ids:
                    cls.files[path.relative_to(PROJECT).as_posix()] = dc.read_json(path)

    def get(self, path):
        rel = dc.MAP + path + ".json"
        return self.files[rel] if rel in self.files else dc.read_json(PROJECT / rel)

    def table(self, name):
        return self.get("tables/" + name)["table_data"]["data"]

    def setUp(self):
        self.b = Battle(self.get(f"ability/{dc.SKILLS[0]}"))

    def test_map_registration(self):
        tables = ("单位列表", "单位台词表", "仆从列表", "单位技能配置表", "角色类型对应动作模组表",
                  "仆从升星属性提升表", "仆从升星消耗表", "技能作用描述表", "技能特有循环机制表")
        for name in tables:
            def rows(doc):
                return [r for r in doc["table_data"]["data"][2:]
                        if any(k in r for k in (dc.HERO, *dc.SKILLS))]
            main = self.get("tables/" + name)
            chapter = dc.read_json(PROJECT / "maps/EntryMap/tables" / (name + ".json"))
            self.assertEqual(main["tid"], chapter["tid"])
            self.assertEqual(len(rows(main)), 6 if name == "技能作用描述表" else 1)
            self.assertEqual(rows(main), rows(chapter), name)

    def test_identity(self):
        unit = self.get(f"editor_table/editorunit/{dc.HERO}")
        self.assertEqual((unit["model"], unit["attack_range"]), (200805, 6))
        self.assertIn("群雄", unit["tags"]["items"])
        self.assertEqual(unit["kv"]["队伍小兵类型"]["value"], dc.ARCHER)
        self.assertEqual(unit["kv"]["默认普攻类型"]["value"], dc.RANGED)
        row, = [r for r in dc.read_json(PROJECT / dc.ARCHIVE)["table_data"]["data"] if r[1] == dc.HERO]
        self.assertEqual(row[:4], [dc.ID, dc.HERO, "3", "弓兵"])
        self.assertEqual(row[0], next(r[0] for r in self.table("仆从列表") if r[1] == dc.HERO))
        item = self.get(f"editor_table/editoritem/{dc.MATERIAL}")
        icons = [unit["icon"], item["icon"], unit["kv"]["头像"]["value"]]
        self.assertEqual(icons, [134287021, 134287022, 134287023])
        refs = dc.read_json(PROJECT / "editor_table/resicon.json")
        for icon in icons:
            self.assertEqual(refs[f"ui/{icon}"]["default_editor_id"], icon)
        for name in ("单位列表", "单位台词表", "仆从列表", "单位技能配置表", "角色类型对应动作模组表",
                     "仆从升星属性提升表", "仆从升星消耗表"):
            self.assertEqual(sum(dc.HERO in row for row in self.table(name)), 1, name)

    def test_bindings(self):
        self.assertEqual(next(r[2:10] for r in self.table("单位技能配置表") if r[1] == dc.HERO),
                         [134287011, 134287013, 134287015, dc.EMPTY, 134287012, 134287014, 134287016, dc.EMPTY])
        self.assertEqual([r[2] for r in self.table("技能特有循环机制表") if r[1] == dc.CORE], [dc.SKILLS[1]])
        for i, key in enumerate(dc.SKILLS):
            obj = self.get(f"editor_table/abilityall/{key}")
            row, = [r for r in self.table("技能作用描述表") if r[1] == key]
            self.assertEqual(row[2], "被动" if i % 2 else "主动")
            self.assertEqual(row[3:14], [self.get("zhlanguage")[str(obj["desc"])]] * 11)
            if not i % 2:
                self.assertEqual(float(obj["cold_down_time"]["items"][0]), (8, 12, 16)[i//2])
                self.assertEqual(float(obj["ability_cast_range"]["items"][0]), (6, 9, 8)[i//2])
                self.assertEqual(float(obj["ability_damage_range"]["items"][0]), (4.5, 3.5, 3.5)[i//2])
                self.assertEqual(obj["filter_condition_camp"], (5, 10, 5)[i//2])
            subs = events(self.get(f"ability/{key}"))
            levels = subs["ABILITY_LEVEL_CHANGED"][0]["args_list"][1]["args_list"]
            for actions in [subs["ABILITY_OBTAIN"]] + [l["args_list"][1]["args_list"] for l in levels]:
                values = {a["args_list"][1]["args_list"][0]: a["args_list"][2]["args_list"][0]
                          for a in actions if a["action_type"] == "SET_ENTITY_KV"}
                self.assertEqual(values, dc.DESIGN[i].kv)
                self.assertEqual(values, {k: v["value"] for k, v in obj["kv"].items()})

    def test_no_template_residue(self):
        ids = set()
        for path, doc in self.files.items():
            self.assertNotRegex(json.dumps(doc, ensure_ascii=False), "大乔|134230459|13428404[0-7]|凝露|治疗|134250358|134245189|134277113")
            for _, n in walk(doc):
                if "element_id" in n:
                    self.assertNotIn(n["element_id"], ids)
                    ids.add(n["element_id"])
                if "trigger_id" in n:
                    self.assertEqual(n["group_id"], doc["trigger_group_info"][0]["key"])

    def test_priority_distance_and_exclusion(self):
        self.b.add("soldier", 29)
        self.b.add("far", 530, "仆从伙伴")
        self.b.add("near", 300, "阵型队长")
        self.b.add("elite", 500, "JY单位")
        self.assertEqual(self.b.cast(), [("near", 120), ("elite", 120)])

    def test_only_soldiers(self):
        self.b.add("one", 50)
        self.b.add("two", 500)
        self.assertEqual(self.b.cast(), [("one", 120), ("two", 120)])

    def test_solo_and_ranges(self):
        self.b.add("boss", 600, "阵型队长")
        self.b.add("out", 1051)
        self.assertEqual(self.b.cast(), [("boss", 120)])

    def test_dead_and_allies(self):
        self.b.add("down", 10, "仆从伙伴", "已死亡")
        self.b.add("corpse", 5, alive=False)
        self.b.add("ally", 20, team=0)
        self.b.add("live", 200)
        self.assertEqual(self.b.cast(), [("live", 120)])

    def test_phase_change_on_primary_hit(self):
        self.b.add("one", 25)
        self.b.add("two", 50)
        self.b.after_hit = lambda: setattr(self.b, "phase", 1)
        self.assertEqual(self.b.cast(), [("one", 120)])

    def test_no_stale_order_and_cleanup(self):
        self.b.add("one", 25)
        self.b.run(self.b.timer)
        self.b.add("one", 625)
        self.assertEqual(self.b.cast(), [])
        self.assertIsNone(self.b.vars["目标单位"])
        self.b.run(self.b.events["ABILITY_LOSE"])
        self.assertIsNone(self.b.timer)

    def test_cooldown_and_action_guards(self):
        self.b.add("enemy", 200)
        self.b.cd = 2
        self.assertEqual(self.b.cast(), [])
        self.b.cd = 0
        self.b.free = False
        self.assertEqual(self.b.cast(), [])

    def linked(self, solo=False):
        b = Battle(self.get(f"ability/{dc.SKILLS[0]}"), self.get(f"modifier/{dc.THREAD}"),
                   self.get(f"ability/{dc.SKILLS[1]}"))
        b.add("A", 100)
        if not solo:
            b.add("B", 200)
        b.cast()
        self.assertEqual(b.remaining, 6)
        self.assertEqual(len(b.listeners), 1 if solo else 2)
        b.hits.clear()
        return b

    def test_two_ends_one_cap(self):
        b = self.linked()
        b.attack("A", normal=False)
        b.attack("outsider")
        self.assertFalse(b.hits)
        b.attack("A")
        b.attack("A")
        b.attack("B")
        b.remaining = 5.51
        b.attack("B")
        self.assertEqual(b.stacks - 1, 2)
        self.assertEqual(b.hits, [("B", 60), ("A", 60)])
        b.remaining = 5.5
        b.attack("A")
        b.attack("B")
        self.assertIsNone(b.link)
        self.assertFalse(b.listeners)
        self.assertEqual(b.stacks - 1, 0)
        b.attack("A")
        self.assertEqual(b.hits, [("B", 60), ("A", 60)]*2)

    def test_solo_expiry(self):
        b = self.linked(solo=True)
        b.attack("A")
        b.expire()
        self.assertEqual(b.stacks - 1, 0)
        b.attack("A")
        self.assertFalse(b.listeners)
        self.assertEqual(b.hits, [("A", 60)])

    def test_survivor_inherits_budget(self):
        b = self.linked()
        b.attack("A")
        b.add("B", 200, "已死亡")
        b.attack("B")
        for time in [5, 4, 3, 2]:
            b.remaining = time
            b.attack("A")
        self.assertEqual(b.hits, [("B", 60)]+[("A", 60)]*3)
        self.assertFalse(b.listeners)

    def test_replacement_ignores_stale_peer(self):
        b = self.linked()
        b.add("B", 850)
        b.cast()
        b.hits.clear()
        b.attack("B")
        b.attack("A")
        self.assertEqual(b.hits, [("A", 60)])
        self.assertEqual(len(b.listeners), 1)

    def test_phase_caster_and_core_guards(self):
        b = self.linked()
        b.phase = 1
        b.attack("A")
        b.phase = 2
        b.add("self", 0, "已死亡", team=0)
        b.attack("B")
        b.add("self", 0, team=0)
        b.core = object()
        b.attack("A")
        self.assertFalse(b.hits)

    def test_core_loss_order(self):
        loss = events(self.get(f"modifier/{dc.CORE}"))["LOSS_MODIFIER"]
        for removed in (True, False):
            b = self.linked()
            b.losing_core = object()
            b.run(loss)
            self.assertEqual(len(b.listeners), 2)
            b.losing_core = b.core
            if removed:
                b.core = None
            b.run(loss)
            self.assertIsNone(b.link)
            self.assertFalse(b.listeners)

    def test_stack_ui(self):
        core = self.get(f"editor_table/modifierall/{dc.CORE}")
        self.assertEqual(core["layer_max"], dc.DESIGN[1].kv["反噬上限"]+1)
        callback, = events(self.get(f"modifier/{dc.CORE}"))["MODIFIER_LAYER_CHANGE"]
        self.assertTrue(callback["enable"])
        self.assertEqual(callback["args_list"][0]["sub_type"], "4dfeaa39752111f1851e19023354d96d")

    def test_lose_ability(self):
        b = self.linked()
        b.run(b.events["ABILITY_LOSE"])
        self.assertIsNone(b.link)
        self.assertFalse(b.listeners)
        self.assertIsNone(b.timer)

    def test_primary_defeated_during_cast(self):
        b = self.linked()
        b.after_hit = lambda: b.add("A", 100, "已死亡")
        b.cast()
        b.hits.clear()
        b.attack("A")
        b.attack("B")
        self.assertEqual(b.hits, [("B", 60)])
        self.assertEqual(len(b.listeners), 1)

    def test_cleanup_during_backlash(self):
        b = self.linked()
        b.after_hit = b.expire
        b.attack("A")
        self.assertEqual(b.hits, [("B", 60)])
        self.assertFalse(b.listeners)

    def unlock(self, b, star):
        key = dc.SKILLS[star-1]
        b.skill = b.skills[key] = key
        b.kv[key] = {}
        b.ranges[key] = float(self.get(f"editor_table/abilityall/{key}")["ability_cast_range"]["items"][0])*100
        b.events = events(self.get(f"ability/{key}"))
        b.run(b.events["ABILITY_OBTAIN"])

    def test_regular_archer_not_elite(self):
        self.b.add("archer", 1, "JY单位", "弓兵")
        self.b.add("captain", 350, "JY单位", "弓兵", "阵型队长")
        self.assertEqual(self.b.cast(), [("captain", 120), ("archer", 120)])

    def test_protect_lowest_ratio(self):
        b = self.b
        self.unlock(b, 3)
        b.add("leader", 900, "仆从伙伴", team=0)
        b.add("dead", 800, "仆从伙伴", "已死亡", team=0)
        b.add("minion", 900, team=0)
        b.hp.update(leader=(300, 1000), dead=(1, 100), minion=(1, 100), self=(40, 100))
        b.add("soldier", 905)
        b.add("immune", 990, "阵型队长")
        b.add("boss", 1250, "BOSS")
        b.add("enemy", 1100, "仆从伙伴")
        b.buffs["immune", dc.CONTROL_IMMUNITY] = (1, 1)
        b.cast()
        self.assertEqual(b.order, "leader")
        self.assertEqual(set(b.buffs), {("immune", dc.CONTROL_IMMUNITY), ("immune", dc.WEAK),
          ("boss", dc.WEAK), ("enemy", dc.WEAK), ("enemy", dc.DISARM)})
        self.assertEqual(b.buffs["enemy", dc.DISARM][1], 1.5)
        self.assertEqual(b.buffs["boss", dc.WEAK][1], 4)
        self.assertFalse(b.hits)

    def test_protect_boundary_and_recheck(self):
        b = self.b
        self.unlock(b, 3)
        b.hp["self"] = (49, 100)
        b.cast()
        self.assertIsNone(b.order)
        b.add("enemy", 350)
        b.hp["self"] = (50, 100)
        b.cast()
        self.assertIsNone(b.order)
        b.hp["self"] = (49, 100)
        b.run(b.timer)
        self.assertEqual(b.order, "self")
        b.target = b.order
        b.hp["self"] = (51, 100)
        b.run(b.events["ABILITY_SP_END"])
        self.assertEqual(b.refunds, 1)
        self.assertFalse(b.buffs)

    def test_squad_archers(self):
        b = self.linked()
        self.unlock(b, 4)
        for name, tag in [("a", "弓兵"), ("b", "刀兵"), ("c", "弓兵")]:
            b.add(name, 80, tag, team=0)
        b.add("d", 55, "弓兵", "已死亡", team=0)
        b.add("e", 12, "弓兵", "召唤物", team=0)
        b.kv["self"]["带领小队"] = ["a", "b", "d", "e"]
        b.attack("A")
        b.attack("B")
        self.assertEqual(b.buffs, {(x, dc.HASTE): (dc.SKILLS[3], 3) for x in ("self", "a")})

    def test_dance_density_and_amplification(self):
        b = self.linked()
        self.unlock(b, 5)
        for i in range(5):
            b.add(str(i), 500+i, "仆从伙伴")
        b.cast()
        self.assertEqual(b.order, "B")
        self.assertEqual(b.hits, [(u, 180) for u in ("B", "A", "0", "1", "2")])
        self.assertEqual(b.remaining, 6)
        self.assertEqual(b.stacks, 1)
        b.attack("A")
        self.assertAlmostEqual(b.hits[-1][1], 90)
        self.assertEqual(b.buffs["B", dc.CHARM][1], 6)

    def test_dance_tie_expired_and_range(self):
        b = self.linked()
        self.unlock(b, 5)
        b.run(b.timer)
        self.assertEqual(b.order, "A")
        b.target = b.order
        b.expire()
        b.run(b.events["ABILITY_SP_END"])
        self.assertEqual(b.refunds, 1)
        self.assertEqual(b.cast(), [])
        b = self.linked(solo=True)
        self.unlock(b, 5)
        b.add("A", 801)
        self.assertEqual(b.cast(), [])
        b.add("A", 800)
        self.assertEqual(b.cast(), [("A", 180)])

    def test_fourth_is_only_burst(self):
        b = self.linked()
        self.unlock(b, 6)
        for i in range(6):
            b.add(str(i), 120+i)
        b.attack("A")
        b.attack("B")
        b.remaining = 5
        b.attack("A")
        self.assertEqual(len(b.hits), 3)
        b.attack("B")
        self.assertEqual(b.hits[3:6], [("A", 60), ("A", 150), ("B", 150)])
        self.assertEqual(len(set(b.hits[6:])), 4)
        self.assertEqual([v for _, v in b.hits[6:]], [80]*4)
        self.assertFalse(b.listeners)

    def test_fourth_lethal_stops_burst_on_dead_endpoint(self):
        b = self.linked()
        self.unlock(b, 6)
        b.attack("A")
        b.attack("B")
        b.remaining = 5
        b.attack("A")
        b.after_hit = lambda: b.add("A", 100, "已死亡")
        b.attack("B")
        self.assertEqual(b.hits[3:], [("A", 60), ("B", 150)])

    def test_buff_attributes_and_cleanup(self):
        b = self.b
        for star, key, expected in ((3, dc.WEAK, ("attack_phy", -20)), (4, dc.HASTE, ("attack_speed", 20))):
            self.unlock(b, star)
            b.link = (b.skill, 3)
            callbacks = events(self.get(f"modifier/{key}"))
            b.run(callbacks["OBTAIN_MODIFIER"])
            self.assertEqual(b.contributions[b.link], expected)
            b.run(callbacks["LOSS_MODIFIER"])
            self.assertFalse(b.contributions)

    def test_command_out_of_reach_before_cast(self):
        b = self.b
        b.add("A", 599)
        b.run(b.timer)
        b.target = b.order
        b.add("A", 601)
        b.run(b.events["ABILITY_SP_END"])
        self.assertFalse(b.hits)
        self.assertEqual(b.refunds, 1)

    def test_enhanced_does_not_amplify_shatter(self):
        b = self.linked(solo=True)
        self.unlock(b, 5)
        b.cast()
        self.unlock(b, 6)
        for i in range(4):
            b.remaining = 6-i
            b.attack("A")
        self.assertEqual([(u, round(amount)) for u, amount in b.hits],
                         [("A", 180)]+[("A", 90)]*4+[("A", 150)])

    def test_lost_link_never_bursts(self):
        b = self.linked()
        self.unlock(b, 6)
        b.attack("A")
        b.attack("B")
        b.remaining = 5
        b.attack("A")
        b.expire()
        self.assertEqual(len(b.hits), 3)

    def test_actor_references_registered(self):
        for path, doc in self.files.items():
            if "trigger_dict" not in doc:
                continue
            for _, n in walk(doc):
                if n.get("__tuple__") and len(n["items"]) == 3 and n["items"][2] == "actor":
                    kind, name, _ = n["items"]
                    self.assertIn(name, doc["variable_dict"][kind], path)
                    self.assertIn(name, doc["variable_length_dict"], path)

    def test_haste_cover_matches_native_squad_buff(self):
        haste = self.get(f"editor_table/modifierall/{dc.HASTE}")
        native = dc.read_json(PROJECT / dc.MAP / "editor_table/modifierall/134284057.json")
        for key in ("layer_max", "modifier_cover_type", "layer_change_of_cover",
                    "same_origin_cover", "time_change_of_cover"):
            self.assertEqual(haste[key], native[key])

    def test_dance_wave_change_first_hit(self):
        b = self.linked()
        self.unlock(b, 5)
        b.after_hit = lambda: setattr(b, "phase", 1)
        self.assertEqual(b.cast(), [("A", 180)])
        self.assertEqual(set(b.buffs), {("A", dc.CHARM)})

    def test_protect_no_debuff_and_no_dead_captain(self):
        b = self.b
        self.unlock(b, 3)
        b.add("ally", 200, "阵型队长", team=0)
        b.hp["ally"] = (45, 100)
        b.add("enemy", 201, "免疫减益")
        b.cast()
        self.assertEqual(b.order, "ally")
        self.assertFalse(b.buffs)
        b.add("ally", 200, "阵型队长", "已死亡", team=0)
        b.cast()
        self.assertIsNone(b.order)

    def test_shatter_wave_change_during_fourth(self):
        b = self.linked()
        self.unlock(b, 6)
        b.attack("A")
        b.attack("B")
        b.remaining = 5
        b.attack("A")
        b.after_hit = lambda: setattr(b, "phase", 1)
        b.attack("B")
        self.assertEqual(len(b.hits), 4)
        self.assertFalse(b.listeners)

    def test_line_direction_and_expiry(self):
        b = self.linked()
        self.assertEqual(b.fx[-1], ("tie", show.SILK, "A", "chest", "B", "chest"))
        b.fx.clear()
        b.attack("A")
        b.attack("A")
        b.attack("B")
        self.assertEqual([x for x in b.fx if x[0] == "pulse"], [
            ("pulse", dc.GOLD_PULSE, "A", "chest", "B", "chest", .38),
            ("pulse", dc.GOLD_PULSE, "B", "chest", "A", "chest", .38)])
        b.expire()
        self.assertEqual(b.fx.count(("cut",)), 1)
        self.assertFalse(b.deaths)
        self.assertIsNone(b.beam)

    def test_endpoint_death_releases_once(self):
        b = self.linked()
        self.assertEqual(len(b.deaths), 2)
        b.add("B", 200, alive=False)
        b.run(b.deaths["副端阵亡"][1]["action"])
        self.assertIsNone(b.beam)
        b.attack("A")
        self.assertEqual(b.hits, [("A", 60)])
        b.expire()
        self.assertEqual(b.fx.count(("cut",)), 1)
        self.assertFalse(b.deaths)

    def test_solo_no_persistent_beam(self):
        b = self.linked(solo=True)
        b.attack("A")
        b.expire()
        self.assertEqual([x[0] for x in b.fx], ["pulse", "badge", "badge"])
        self.assertFalse(b.deaths)

    def test_haste_once_not_per_soldier(self):
        b = self.linked()
        self.unlock(b, 4)
        b.kv["self"]["带领小队"] = [str(i) for i in range(20)]
        for name in b.kv["self"]["带领小队"]:
            b.add(name, 50, "弓兵", team=0)
        b.attack("A")
        b.attack("B")
        self.assertEqual(len(b.buffs), 21)
        self.assertEqual([x for x in b.fx if x[0] == "badge" and x[1] != show.PIN],
                         [("badge", dc.STATUS_FX[dc.HASTE], "self")])

    def test_burst_visual_order(self):
        b = self.linked()
        self.unlock(b, 6)
        b.attack("A")
        b.attack("B")
        b.remaining = 5
        b.attack("A")
        b.fx.clear()
        b.attack("B")
        self.assertEqual([x[0] for x in b.fx], ["pulse", "badge", "cut", "badge", "badge"])
        self.assertFalse(b.deaths)

    def test_visual_replacement_and_fake_death(self):
        b = self.linked()
        old = b.beam
        b.cast()
        self.assertIsNotNone(b.beam)
        self.assertIsNot(old, b.beam)
        b.add("B", 200, "已死亡")
        b.attack("A")
        self.assertIsNone(b.beam)
        self.assertEqual(b.fx.count(("cut",)), 2)
        self.assertEqual(b.hits[-1], ("A", 60))
        b.expire()
        self.assertFalse(b.deaths)
        self.assertEqual(b.fx.count(("cut",)), 2)

    def test_protection_and_charm_feedback(self):
        b = self.b
        self.unlock(b, 3)
        b.add("ally", 300, "仆从伙伴", team=0)
        b.hp["ally"] = (25, 100)
        b.add("boss", 350, "BOSS")
        b.cast()
        self.assertEqual(b.fx[0][2:5], ("self", "chest", "ally"))
        self.assertIn(("badge", dc.STATUS_FX[dc.WEAK], "boss"), b.fx)
        b = self.linked()
        self.unlock(b, 5)
        b.add("immune", 120, "免疫减益")
        b.cast()
        self.assertEqual([x for x in b.fx if x[0] == "badge" and x[1] != show.PIN],
                         [("badge", dc.STATUS_FX[dc.CHARM], u) for u in ("A", "B")])

    def test_registered_effects_and_limits(self):
        used = set()
        for path, doc in self.files.items():
            if "trigger_dict" not in doc:
                continue
            for _, node in walk(doc):
                kind = node.get("action_type") or node.get("sub_type")
                if kind in ("CREATE_LINK_SFX_FROM_UNIT_TO_UNIT1", "CREATE_SFX_ON_POINT_NEW", "CREATE_SFX_ON_UNIT_3"):
                    index = {"CREATE_LINK_SFX_FROM_UNIT_TO_UNIT1": 0, "CREATE_SFX_ON_POINT_NEW": 3,
                             "CREATE_SFX_ON_UNIT_3": 1}[kind]
                    self.assertTrue(node["op_arg_enable"][index])
                    self.assertTrue(0 < node["op_arg"][index]["args_list"][0] <= 1.46)
                if node.get("arg_type") in (100066, 100191) and kind == 1:
                    used.add(node["args_list"][0])
        self.assertEqual(used, {*show.SOURCES, dc.GOLD_PULSE, *dc.STATUS_FX.values()})
        for key in used:
            record, _ = show.inspect_effect(PROJECT, key, key in (show.SILK, dc.GOLD_PULSE))
            self.assertTrue(record["guid"])

    def test_silk_source_has_only_two_beams(self):
        _, raw = show.inspect_effect(PROJECT, dc.RED_LINE, True)
        source = ET.fromstring(raw)
        original, = [e for e in source.findall("./Entity/Emitters/Element/Root/Entity")
                     if e.findtext("Name") == "line01"]
        draft = ET.fromstring(show.inspect_effect(PROJECT, show.SILK, True)[1])
        emitters = draft.findall("./Entity/Emitters/Element/Root/Entity")
        self.assertEqual([e.findtext("Name") for e in emitters], ["Silk_Red", "Silk_Gold"])
        self.assertEqual(sum(int(e.findtext(".//MaxParticles")) for e in emitters), 3)
        for e in emitters:
            self.assertEqual(e.findtext(".//TargetParameter"), "Target")
            self.assertIsNotNone(e.find(".//Entity[@type='ParticleElementTypeDataBeam']"))
            self.assertEqual([a.text for a in e.iter("Item")], [a.text for a in original.iter("Item")])
