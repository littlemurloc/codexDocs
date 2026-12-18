"""Replay the installed ECA, not merely the effect builder."""
import ast
import math
import unittest
import xml.etree.ElementTree as ET

import test_y3_diaochan as original
import y3_diaochan as dc
from y3_hero_repair_p1_shared import walk


import y3_diaochan_show as show


@unittest.skipUnless((original.PROJECT / dc.ARCHIVE).exists(), "set Y3_PROJECT to ProjectMonster02")
class Show(unittest.TestCase):
    linked = original.Candidate.linked
    unlock = original.Candidate.unlock

    root = original.PROJECT

    def get(self, name):
        return dc.read_json(self.root / dc.MAP / (name + ".json"))

    def test_bundle(self):
        show.verify(self.root)
        for key in show.SOURCES:
            _, raw = show.inspect_effect(self.root, key, key == show.SILK)
            root = ET.fromstring(raw)
            self.assertFalse(list(root.iter("MeshPath")))
            self.assertEqual(len(root.find("Entity/Property/Events")), 0)
            for emitter in root.find("Entity/Emitters"):
                self.assertEqual(emitter.findtext("Root/Entity/Enable"), "true")
                self.assertEqual(emitter.findtext(".//LODGroup"), "Low")
                self.assertGreater(int(emitter.findtext(".//EmissionBurst")), 0)

    def test_sprite_emission_window(self):
        _, raw = show.inspect_effect(self.root, dc.STATUS_FX[dc.WEAK], False)
        template, = [e for e in ET.fromstring(raw).find("Entity/Emitters")
                     if e.findtext("Root/Entity/Name") == "lizi_3"]
        fields = ("EmissionRate", "EmissionDuration")
        native = tuple(float(template.findtext(".//"+k)) for k in fields)
        count = 0
        for key in show.SOURCES.keys() - {show.SILK}:
            _, data = show.inspect_effect(self.root, key, False)
            for layer in ET.fromstring(data).find("Entity/Emitters"):
                count += 1
                self.assertEqual(tuple(float(layer.findtext(".//"+k)) for k in fields), native)
                self.assertGreaterEqual(native[0]*native[1], 1)
                self.assertEqual(layer.findtext(".//MaxParticles"), layer.findtext(".//EmissionBurst"))
                self.assertGreater(float(layer.find(".//Entity[@type='ParticleElementInitLife']")
                                         .findtext(".//MinValue")), native[1])
        self.assertEqual(count, 39)

    def test_socket_assets(self):
        for key in show.SOURCES:
            _, raw = show.inspect_effect(self.root, key, key == show.SILK)
            asset = ET.fromstring(raw)
            if key in show.ATTACHED:
                self.assertEqual(asset.findtext("Entity/Property/FollowEntity"), "true")
            if key == show.SILK:
                for layer in asset.find("Entity/Emitters"):
                    width = show.WIDTHS[layer.findtext("Root/Entity/Name")]
                    size = layer.find(".//Entity[@type='ParticleElementInitSize']")
                    for field in ("MinValue", "MaxValue"):
                        self.assertAlmostEqual(float(size.findtext(".//" + field)), width)
                    self.assertEqual(layer.findtext(".//DepthTest"), "false")

    def layers(self, key):
        _, raw = show.inspect_effect(self.root, key, False)
        return {n.findtext("Root/Entity/Name"): n for n in ET.fromstring(raw).find("Entity/Emitters")}

    def test_polish_lifetimes_and_caps(self):
        limits = {show.GUARD: 9, show.RIPPLE: 9, show.BREAK: 16}
        checked = set()
        for name in (f"ability/{dc.SKILLS[2]}", f"ability/{dc.SKILLS[4]}", f"modifier/{dc.THREAD}"):
            for _, n in walk(self.get(name)):
                kind = n.get("action_type")
                if kind not in ("CREATE_SFX_ON_POINT_NEW", "CREATE_SFX_ON_UNIT_3"):
                    continue
                key = n["args_list"][0]["args_list"][0]
                if key not in limits:
                    continue
                checked.add(key)
                duration = n["op_arg"][1 if kind == "CREATE_SFX_ON_UNIT_3" else 3]["args_list"][0]
                layers = self.layers(key).values()
                self.assertEqual(sum(int(e.findtext(".//MaxParticles")) for e in layers), limits[key])
                for e in layers:
                    life = e.find(".//Entity[@type='ParticleElementInitLife']")
                    end = float(life.findtext(".//MaxValue")) + float(e.findtext(".//EmissionDelay")) + show.WINDOW
                    self.assertLess(end, duration)
        self.assertEqual(checked, set(limits))

    def test_ground_geometry(self):
        for key, prefix, count in ((show.GUARD, "Crescent", 2), (show.GUARD, "Gather", 5),
                                   (show.RIPPLE, "BloomPetal", 6)):
            for i in range(count):
                e = self.layers(key)[prefix+str(i)]
                self.assertEqual(e.findtext(".//Facing"), "Y")
                rotation = e.find(".//Entity[@type='ParticleElementInitRotation']")
                self.assertAlmostEqual(float(rotation.findtext(".//MinValue")), math.tau*i/count)
                points = [ast.literal_eval(p.text) for p in e.find(".//Patch")]
                self.assertEqual(len(points), 8)
                for j, (x, y, u, v) in enumerate(points):
                    self.assertTrue(0 <= u <= 1 and 0 <= v <= 1)
                    a, b = points[j-2], points[j-1]
                    self.assertLess((b[0]-a[0])*(y-b[1]) - (b[1]-a[1])*(x-b[0]), 0)
                sizes = [float(n.text) for n in e.findall(".//SizeCurve/Nodes/Element/Value")]
                self.assertEqual(sizes[0] > sizes[-1], key == show.GUARD)
                self.assertLessEqual(max(sizes) * max(math.hypot(x, y) for x,y,_,_ in points), 3.5)

    def test_snap_opposed_pairs(self):
        layers = self.layers(show.BREAK)
        rays = [ast.literal_eval(layers[f"Snap{i}"].find(
            ".//Entity[@type='ParticleElementInitVelocity']").findtext(".//MinValue")) for i in range(6)]
        for a, b in zip(rays[:3], rays[3:]):
            self.assertEqual((a[0], a[2]), (-b[0], -b[2]))
            self.assertGreater(math.hypot(a[0], a[2]), 5)

    def test_attachment_targets(self):
        count = links = 0
        for name in [f"ability/{k}" for k in dc.SKILLS[::2]] + [f"modifier/{dc.THREAD}"]:
            for _, n in walk(self.get(name)):
                op = n.get("action_type", n.get("sub_type"))
                if op in ("CREATE_LINK_SFX_FROM_UNIT_TO_UNIT", "CREATE_LINK_SFX_FROM_UNIT_TO_UNIT1"):
                    self.assertEqual([a["args_list"] for a in n["args_list"][2::2]], [["chest"], ["chest"]])
                    links += 1
                if op == "CREATE_SFX_ON_POINT_NEW":
                    self.assertIn(n["args_list"][0]["args_list"][0], (show.GUARD, show.DANCE, show.RIPPLE))
                if op != "CREATE_SFX_ON_UNIT_3":
                    continue
                if n["args_list"][0]["args_list"][0] not in show.ATTACHED:
                    continue
                count += 1
                self.assertEqual(n["args_list"][2]["args_list"], ["chest"])
                self.assertTrue(all(n["op_arg_enable"][i] for i in (1, 3, 7, 8, 9, 11)))
                self.assertTrue(n["op_arg"][3]["args_list"][0])
        self.assertEqual((count, links), (23, 6))

    def test_precast(self):
        for key in dc.SKILLS[::2]:
            doc = self.get(f"ability/{key}")
            b = original.Battle(doc)
            b.run(b.events["ABILITY_PS_START"])
            self.assertEqual([x[1] for x in b.fx], [show.CAST])
            self.assertFalse(b.hits)
            self.assertEqual(sum(n.get("action_type") == "PLAY_ANIMATION"
                                 for _, n in walk(b.events["ABILITY_PS_START"])), 1)
            b.add("self", 0, team=0, alive=False)
            b.run(b.events["ABILITY_PS_START"])
            self.assertEqual(len(b.fx), 1)

    def test_two_targets(self):
        b = self.linked()
        self.assertEqual([x[1] for x in b.fx], [show.SILK, show.PIN, show.SILK, show.PIN, show.SILK])
        self.assertEqual([(x[2], x[4]) for x in b.fx if x[0] in ("pulse", "tie")],
                         [("self", "A"), ("self", "B"), ("A", "B")])
        b.expire()
        self.assertIsNone(b.beam)

    def test_solo(self):
        b = self.linked(solo=True)
        self.assertEqual([x[0] for x in b.fx], ["pulse", "badge"])
        self.assertEqual(b.fx[1][2], "A")
        self.assertIsNone(b.beam)

    def test_guard(self):
        b = original.Battle(self.get(f"ability/{dc.SKILLS[0]}"))
        self.unlock(b, 3)
        b.add("ally", 300, "仆从伙伴", team=0)
        b.add("enemy", 350)
        b.hp["ally"] = (50, 100)
        b.cast()
        self.assertFalse(b.fx)
        b.hp["ally"] = (49, 100)
        b.cast()
        self.assertEqual([x[1] for x in b.fx], [dc.GOLD_PULSE, show.GUARD, dc.STATUS_FX[dc.WEAK]])

    def test_dance_and_break(self):
        b = self.linked()
        self.unlock(b, 5)
        b.fx.clear()
        b.cast()
        self.assertEqual([x[1] for x in b.fx[:2]], [show.RIPPLE, show.DANCE])
        self.assertEqual(b.fx[0][2], b.fx[1][2])
        self.assertEqual(len(b.hits), 2)
        self.unlock(b, 6)
        b.attack("A")
        b.attack("B")
        b.remaining = 5
        b.attack("A")
        b.fx.clear()
        b.attack("B")
        self.assertEqual([x[0] for x in b.fx], ["pulse", "badge", "cut", "badge", "badge"])
        self.assertEqual({x[2] for x in b.fx[-2:]}, {"A", "B"})
        self.assertEqual([x[1] for x in b.fx[-2:]], [show.BREAK, show.BREAK])
        self.assertIsNone(b.beam)
