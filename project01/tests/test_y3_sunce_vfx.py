"""Read-only checks of installed Sun Ce effects, not an engine playback test."""
import os
import unittest
from pathlib import Path

import y3_sunce_vfx as v
import y3_hero_cast_pacing as pacing
from test_y3_diaochan import Battle

PROJECT = Path(os.environ.get("Y3_PROJECT", "D:/littl/testTempFile/ProjectMonster02"))


class SingleCast(Battle):
    """Exercise the installed target selection and SP_END actions without a Y3 client."""

    def __init__(self, doc):
        super().__init__({"trigger_dict": {"start": {
            "event": [{"event_type": "ABILITY_OBTAIN"}], "action": []}}})
        self.auto = True
        self.vars["目标单位"] = None
        self.kv[self.skill].update({"时长": 3, "额外系数": 1.9})
        self.cast_actions = doc["trigger_dict"]["893440004"]["action"]

    def value(self, node):
        if node == pacing.battle():
            return 1
        if node["sub_type"] == "VARIABLE" and node["args_list"][0]["items"][1] == pacing.HANDLE:
            return self.vars[pacing.HANDLE]
        if node["sub_type"] == "GET_BOOLEAN_KV":
            return self.auto
        return super().value(node)

    def run(self, actions):
        for n in actions:
            if n.get("enable") and n.get("action_type") == "RUN_ONCE_TIMER":
                handle, duration, callback = n["args_list"]
                assert handle["args_list"][0]["items"][1] == pacing.HANDLE and not callback["args_list"]
                self.vars[pacing.HANDLE] = self.value(duration)
                continue
            if n.get("enable") and n.get("action_type") == "APPLY_DAMAGE":
                owner, _, target, kind, amount = n["args_list"][:5]
                assert self.value(owner) == "self" and self.value(kind) == 0
                self.hits.append((self.value(target), self.value(amount)))
                continue
            if n.get("enable") and n.get("action_type") == "SET_VARIABLE":
                lhs, rhs = n["args_list"]
                if lhs["args_list"][0] == ["FLOAT", "最终时长", "local"]:
                    self.value(rhs)
                    continue
            super().run([n])


@unittest.skipUnless((PROJECT / v.fx.INDEX).exists(), "set Y3_PROJECT to ProjectMonster02")
class SunCe(unittest.TestCase):
    def trigger(self, star):
        doc = v.fx.dc.read_json(PROJECT / f"{v.MAP}/ability/{v.SKILLS[star-1]}.json")
        ts = doc["trigger_dict"]
        if star % 2:
            self.assertTrue(ts["893440004"]["enabled"])
            return ts["893440004"]
        self.assertIn(1051000836, ts["1959489540"]["action"])
        return ts["1051000836"]

    def adjacent(self, obj, kind, offset):
        action, = v.actions(obj, kind)
        path, = [path for path, n in v.walk(obj) if n is action]
        for part in path[:-1]:
            obj = obj[part]
        return obj[path[-1]+offset]

    def check_unit(self, node, key, target):
        self.assertEqual(node["action_type"], v.ATTACH)
        self.assertEqual(node["args_list"][0]["args_list"], [key])
        self.assertEqual(node["args_list"][1], target)

    def test_packages(self):
        v.verify(PROJECT)

    def test_swings(self):
        for star, expected, motion in [(1, [v.SLASH], "技能02"), (3, [v.WATER_RUSH, v.WALL], "技能04"),
                                       (5, [v.CROSS, v.JET], "技能01")]:
            t = self.trigger(star)
            doc = v.fx.dc.read_json(PROJECT / f"{v.MAP}/ability/{v.SKILLS[star-1]}.json")
            self.assertEqual(v.motion_arg(doc)["args_list"], [motion])
            animation, = v.actions(t, "PLAY_ANIMATION")
            self.assertEqual(animation["args_list"][1]["sub_type"], "ad78a5894ddd11f1b6c7c38ad8301641")
            self.assertEqual(animation["args_list"][1]["args_list"][1]["args_list"], [motion])
            if star == 1:
                for index in (1, 2):
                    hand = self.adjacent(t, "PLAY_ANIMATION", index)
                    self.check_unit(hand, v.CAST, animation["args_list"][0])
                    self.assertEqual(hand["args_list"][2]["args_list"], [f"hand{index}"])
            impacts = v.actions(t, v.POINT)
            self.assertEqual([node["args_list"][0]["args_list"][0] for node in impacts], expected)
            for impact in impacts:
                self.assertEqual(impact["args_list"][1]["sub_type"], "UNIT_ENTITY_POINT")
                self.assertEqual(impact["op_arg_enable"][0], star == 3)
                self.assertEqual(impact["args_list"][1], impacts[0]["args_list"][1])

    def test_wave_matches_damage_sector(self):
        t = self.trigger(3)
        scan, = v.actions(t, "PICK_UNIT_DO_ACTION")
        origin, sector = scan["args_list"][0]["args_list"]
        self.assertEqual(origin["args_list"][0]["sub_type"], "ABILITY_OWNER")
        for node in v.actions(t, v.POINT):
            self.assertEqual(node["args_list"][1], origin)
            self.assertEqual(node["op_arg"][0], sector["args_list"][2])
        for path, hit in v.walk(t):
            if hit.get("action_type") == "APPLY_DAMAGE" and hit["enable"]:
                seq = t
                for part in path[:-1]:
                    seq = seq[part]
                self.check_unit(seq[path[-1]-1], v.WATER_HIT, hit["args_list"][2])
        xml = v.fx.inspect_effect(PROJECT, v.WALL, False)[1]
        crest, left, right = v.ET.fromstring(xml).find("Entity/Emitters")

        def trajectory(emitter):
            velocity = emitter.find(".//Entity[@type='ParticleElementInitVelocity']")
            lifetime = emitter.find(".//Entity[@type='ParticleElementInitLife']")
            self.assertEqual(velocity.findtext(".//MinValue"), velocity.findtext(".//MaxValue"))
            return (v.ast.literal_eval(velocity.findtext(".//MinValue")),
                    float(lifetime.findtext(".//MaxValue")))

        speed, duration = trajectory(crest)
        self.assertEqual(float(crest.findtext(".//EmissionDelay")), 0)
        self.assertLessEqual(duration, .35)
        self.assertAlmostEqual(speed[2]*duration, 5.1584, places=3)
        for side, edge in ((-1, left), (1, right)):
            speed, tail = trajectory(edge)
            self.assertGreater(side*speed[0], 0)
            self.assertGreater(speed[2], 0)
            self.assertGreater(tail, duration)
            self.assertLess(float(edge.findtext(".//EmissionDelay")), duration)

    def test_vanished_or_defeated_target(self):
        for key in (v.SKILLS[0], v.SKILLS[4]):
            doc = v.fx.dc.read_json(PROJECT / f"{v.MAP}/ability/{key}.json")
            for case in ("absent", "tag", "dead", "ally", "missing manual", "caster dead"):
                b = SingleCast(doc)
                b.add("old", 10)
                b.add("enemy", 20, "已死亡" if case == "tag" else "", team=int(case != "ally"),
                      alive=case != "dead")
                if case == "caster dead":
                    b.add("self", 0, "已死亡", team=0)
                b.auto = case != "missing manual"
                b.vars["目标单位"] = None if case == "absent" else "old"
                b.target = None if case in ("absent", "missing manual") else "enemy"
                b.run(b.cast_actions)
                self.assertEqual((b.hits, b.fx), ([], []), case)

    def test_current_event_beats_saved_order(self):
        for key, count in [(v.SKILLS[0], 1), (v.SKILLS[4], 2)]:
            doc = v.fx.dc.read_json(PROJECT / f"{v.MAP}/ability/{key}.json")
            for auto, event in [(True, "new"), (True, None), (False, "new")]:
                b = SingleCast(doc)
                b.add("old", 10)
                b.add("new", 20)
                b.vars["目标单位"] = "old"
                b.auto, b.target = auto, event
                b.run(b.cast_actions)
                self.assertEqual([hit[0] for hit in b.hits], [event or "old"])
                self.assertEqual([f[2] for f in b.fx if f[0] == "flash"], [20 if event else 10]*count)

    def test_no_target_after_empty_scan(self):
        for key in (v.SKILLS[0], v.SKILLS[4]):
            doc = v.fx.dc.read_json(PROJECT / f"{v.MAP}/ability/{key}.json")
            t = doc["trigger_dict"]["1959489540"]
            reset = self.adjacent(t, "PICK_UNIT_DO_ACTION", -1)
            scan, = v.actions(t, "PICK_UNIT_DO_ACTION")
            b = SingleCast(doc)
            b.add("old", 900)
            b.add("fallen", 10, "已死亡", "阵型队长")
            b.vars["目标单位"] = "old"
            b.run([reset, scan])
            self.assertIsNone(b.vars["目标单位"])

    def test_dash_start_and_arrival(self):
        t = self.trigger(2)
        mover, = v.actions(t, "CREATE_STRAIGHT_MOVER")
        unit = mover["args_list"][0]
        self.check_unit(self.adjacent(t, "CREATE_STRAIGHT_MOVER", -1), v.RUSH, unit)
        arrival, main, other = v.actions(mover["args_list"][5], v.ATTACH)
        self.check_unit(arrival, v.FOAM, unit)
        main_hit, other_hit = v.actions(mover["args_list"][5], "APPLY_DAMAGE")
        self.check_unit(main, v.FOAM, main_hit["args_list"][2])
        self.check_unit(other, v.FOAM, other_hit["args_list"][2])

    def test_secondary_impact(self):
        for star in (2, 3):
            loop, = v.actions(self.trigger(star), "PICK_UNIT_DO_ACTION")
            hit, = v.actions(loop, "APPLY_DAMAGE")
            target = hit["args_list"][2]
            self.assertEqual(target["sub_type"], "FOR_EACH_SELECTED_UNIT")
            self.check_unit(self.adjacent(loop, "APPLY_DAMAGE", -1), v.WATER_HIT if star == 3 else v.FOAM, target)

    def test_defense_and_refund(self):
        for star, kind, key in [(4, "ADD_MODIFIER", v.ARMOR), (6, "ADD_BUFF_STACK", v.RETURN)]:
            cue = self.adjacent(self.trigger(star), kind, 1)
            self.check_unit(cue, key, dict(arg_type=100006, args_list=[], sub_type="ABILITY_OWNER"))
