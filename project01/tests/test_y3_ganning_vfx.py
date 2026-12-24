"""Offline contract tests for the staged or installed Gan Ning package."""
import json
import os
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import y3_ganning_vfx as g
import y3_ganning_flight as f
from y3_ganning_vfx import v, dc

ROOT = Path(os.environ.get("Y3_GANNING_PROJECT", "D:/littl/testTempFile/ProjectMonster02"))
EFFECTS = [*g.SPECS, f.TRAIL]


@unittest.skipUnless((ROOT/v.fx.INDEX).exists(), "set Y3_GANNING_PROJECT")
class GanNing(unittest.TestCase):
    def skills(self):
        for key, spec in g.SKILLS.items():
            yield dc.read_json(ROOT/v.MAP/f"ability/{key}.json"), spec

    def test_bindings(self):
        v.fx.verify_packages(ROOT, EFFECTS)
        for rel in v.CLOUD:
            doc = dc.read_json(ROOT/rel)
            self.assertEqual(doc["editor_icon"]["items"].count(g.ICON), 1)
            for key in EFFECTS:
                self.assertEqual(doc["editor_effect"]["items"].count(key), 1)

    def test_archive_matches_runtime(self):
        for key in EFFECTS:
            file, = (ROOT/"custom/OriginalRes/effect").rglob(f"editor_effect{key}.zip")
            with ZipFile(file) as z:
                items = ET.fromstring(z.read("repo/resource.repository")).find("Items")
                tex, mat, effect = items
                self.assertEqual(tex.findtext("GUID"), g.GUID)
                self.assertEqual(mat.findtext("Deps"), g.GUID)
                self.assertEqual(effect.findtext("Deps"), mat.findtext("GUID"))
                payload = [p for p in z.namelist() if p.startswith("repo/") and not p.endswith(".repository")]
                self.assertEqual(len(payload), 6)
                for p in payload:
                    self.assertEqual(z.read(p), (ROOT/v.fx.REPO/p[5:]).read_bytes())
                desc = json.loads(z.read("describe.json"))[str(key)]
                self.assertEqual(desc["editor_effect"]["deps_info"]["deps"], [["editor_icon", g.ICON]])

    def test_layers_and_lifetimes(self):
        for key in EFFECTS:
            info, raw = v.fx.inspect_effect(ROOT, key, False)
            doc = ET.fromstring(raw)
            self.assertEqual(doc.findtext("Entity/Property/FollowEntity"), "true" if key >= g.SPARK else "false")
            mat = ET.parse(ROOT/(info["runtime"]+".meta")).findtext("Deps")
            layers = ET.parse(ROOT/g.atlas.location("Material", mat)/"resource.xml").find(".//Layers")
            emitters = doc.find("Entity/Emitters")
            self.assertEqual(len(layers), len(emitters))
            for emitter, layer in zip(emitters, layers):
                self.assertEqual(layer.findtext("LayerName"), emitter.findtext("Root/Entity/Name")+"_submat")
                self.assertEqual(emitter.findtext(".//Item[@key='DiffuseTexture']"), g.GUID)
                src = emitter.find(".//Entity[@type='TwParticleElementSource']")
                life = emitter.findtext(".//Entity[@type='ParticleElementInitLife']//MaxValue")
                if key == f.TRAIL:
                    self.assertGreaterEqual(float(life), 1.0)
                else:
                    self.assertLess(float(src.findtext("EmissionDelay"))+float(life)+v.fx.WINDOW, f.LIMIT[key])
                    self.assertAlmostEqual(float(life), f.TIMING[emitter.findtext("Root/Entity/Name")][0])
                self.assertEqual(len(emitter.find(".//Patch")), 4)

    def test_motion_and_ids(self):
        for doc, (motion, *_) in self.skills():
            ids = [n["element_id"] for _, n in v.walk(doc) if "element_id" in n]
            self.assertNotIn(0, ids)
            self.assertEqual(len(ids), len(set(ids)))
            self.assertEqual(v.motion_arg(doc)["args_list"], [motion])
            action, = v.actions(doc, "PLAY_ANIMATION")
            self.assertEqual(action["args_list"][1]["args_list"][1], v.motion_arg(doc))

    def test_powder_snapshot(self):
        for doc, _ in self.skills():
            cast = doc["trigger_dict"][g.CAST]
            self.assertEqual(cast["var_data"][0], doc["local_variable"][g.CAST]["variable_dict"])
            self.assertEqual(cast["var_data"][1], doc["local_variable"][g.CAST]["variable_length_dict"])
            self.assertEqual(cast["var_data"][2].count(g.FLAG), 1)
            self.assertFalse(cast["var_data"][0]["BOOLEAN"][g.FLAG])
            reset, mark = [a for a in v.actions(cast, "SET_VARIABLE") if g.FLAG in str(a)]
            self.assertIs(reset, cast["action"][0])
            self.assertEqual(mark["args_list"][1]["args_list"], [True])
            consume, = v.actions(cast, "SET_BUFF_STACK")
            seq, = [n["args_list"] for _, n in v.walk(cast) if consume in n.get("args_list", [])]
            self.assertIs(seq[seq.index(consume)-1], mark)

    def test_fire_and_arrival(self):
        for doc, (_, muzzle, hit, enhanced) in self.skills():
            cast = doc["trigger_dict"][g.CAST]
            if muzzle == g.BURST:
                cast, = v.actions(cast, "RUN_COUNT_TIMER_NO_SAVE")
                self.assertEqual(cast["args_list"][0]["args_list"], [.3])
                self.assertIn("P2_ganning_shots", str(cast["args_list"][1]))
            mover, = v.actions(cast, "CREATE_CHASING_MOVER")
            damage, = v.actions(mover, "APPLY_DAMAGE")
            launch = v.actions(cast, v.POINT)
            self.assertEqual(len(launch), 2)
            for n in launch:
                self.assertEqual(n["args_list"][0]["args_list"], [muzzle])
                self.assertEqual(n["op_arg"][0]["args_list"][1]["args_list"][0], mover["args_list"][1])
            callback = mover["args_list"][5]["args_list"]
            self.assertGreater(callback.index(damage), 0)
            impact = callback[callback.index(damage)-1]
            full, normal = v.actions(impact, v.ATTACH)
            self.assertIn(f.POWER, str(impact))
            self.assertNotIn("TARGET_UNIT_IN_ABILITY", str(impact))
            self.assertEqual(damage["args_list"][2]["sub_type"], "TARGET_UNIT_IN_ABILITY")
            save, = [n for n in v.actions(cast, "SET_ENTITY_KV") if n["args_list"][1]["args_list"] == [f.TARGET]]
            self.assertEqual(save["args_list"][0:3:2], mover["args_list"][:2])
            for n, key in [(full, enhanced), (normal, hit)]:
                self.assertEqual(n["args_list"][0]["args_list"], [key])
                bound = n["args_list"][1]
                self.assertEqual(bound["sub_type"], "GET_UNIT_ENTITY_KV")
                self.assertEqual(bound["args_list"][0]["sub_type"], "GET_MOVER_OWNER_PROJECTILE")
                self.assertEqual(bound["args_list"][1]["args_list"], [f.TARGET])
                self.assertEqual(n["args_list"][2]["args_list"], ["chest"])
                self.assertEqual(n["op_arg"][1]["args_list"], [f.LIMIT[key]])

    def test_projectile_visuals(self):
        folder = dc.read_json(ROOT/f.FOLDER)["d"]
        for key, bullet in f.AMMO.items():
            self.assertIn(str(bullet), folder)
            doc = dc.read_json(ROOT/v.MAP/f"ability/{key}.json")
            shot, = [n for _, n in v.walk(doc) if n.get("sub_type") == "CREATE_PROJECTILE_NEW"]
            self.assertEqual(shot["args_list"][0]["args_list"], [bullet])
            self.assertNotEqual(bullet, f.SHARED)
            obj = dc.read_json(ROOT/f.projectile(bullet))
            self.assertEqual(obj["key"], bullet)
            for name in ("effect_friend", "effect_foes"):
                obj_fx = obj[name]
                self.assertEqual((obj_fx["items"] if isinstance(obj_fx, dict) else obj_fx)[0], f.TRAIL)

    def test_out_of_order_impacts(self):
        """Interpret only the new KV writes and visual branch, not Y3 rendering."""
        for doc, (_, _, hit, enhanced) in self.skills():
            cast = doc["trigger_dict"][g.CAST]
            mover, = v.actions(cast, "CREATE_CHASING_MOVER")
            path, = [path for path, n in v.walk(cast) if n is mover]
            seq = cast
            for part in path[:-1]:
                seq = seq[part]
            store = seq[path[-1]-2]
            arrival, = [n for n in mover["args_list"][5]["args_list"]
                        if v.actions(n, v.ATTACH)]
            slots, emitted, dead = {1: {}, 2: {}}, [], set()

            def value(n):
                kind, args = n["sub_type"], n["args_list"]
                if kind == 1:
                    return args[0]
                if kind == "GET_MOVER_OWNER_PROJECTILE" or n == mover["args_list"][0]:
                    return bullet
                if n == mover["args_list"][1]:
                    return target
                if kind == "VARIABLE" and g.FLAG in str(n):
                    return full
                if kind in ("GET_UNIT_ENTITY_KV", "GET_BOOLEAN_KV"):
                    return slots[value(args[0])][value(args[1])]
                raise AssertionError(kind)

            def check(n):
                kind = n["condition_type"]
                a, *b = map(value, n["args_list"])
                if kind == "TYPE_IS_EXIST":
                    return a is not None
                if kind == "IS_UNIT_ALIVE":
                    return True  # Project pseudo-death keeps the engine unit alive.
                if kind == "UNIT_HAS_TAG":
                    return a in dead and b == ["已死亡"]
                if kind == "HAS_KV_ANY":
                    return b[0] in slots[a]
                if kind == "BOOL_COMPARE":
                    return b == ["==", a]
                raise AssertionError(kind)

            def run(node):
                kind, args = node["action_type"], node["args_list"]
                self.assertTrue(node["enable"])
                if kind == "IF_THEN_ELSE":
                    yes = all(map(check, args[0]["args_list"]))
                    for child in args[1 if yes else 2]["args_list"]:
                        run(child)
                elif kind == "SET_ENTITY_KV":
                    owner, name, data = map(value, args)
                    slots[owner][name] = data
                elif kind == v.ATTACH:
                    emitted.append(tuple(map(value, args[:2])))
                else:
                    self.assertEqual(kind, "PRINT_MESSAGE_ACTION_TO_DIALOG")

            for bullet, target, full in [(1, "A", False), (2, "B", True)]:
                run(store)
            target, full = "unrelated", False
            for bullet in (2, 1):
                run(arrival)
            self.assertEqual(emitted, [(enhanced, "B"), (hit, "A")])
            emitted.clear()
            dead.add("A")
            run(arrival)
            target = None
            dead.clear()
            run(store)
            run(arrival)
            self.assertEqual(emitted, [])
            target = "C"
            run(store)
            run(arrival)
            self.assertEqual(emitted, [(hit, "C")])
