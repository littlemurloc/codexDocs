"""Replay the emitted developer branch without running Y3 or accessing player accounts."""
import json
import unittest

import y3_dev_hero_preset as dev


class DeveloperRoster(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not dev.TARGET.is_file():
            raise unittest.SkipTest("set Y3_PROJECT to ProjectMonster02")
        cls.doc = json.loads(dev.TARGET.read_bytes())
        dev.verify(cls.doc)
        cls.gate, = [a for a in dev.player_actions(cls.doc) if dev.SWITCH in str(a)]

    def test_only_after_migration(self):
        actions = dev.player_actions(self.doc)
        idx = actions.index(self.gate)
        self.assertGreater(idx, 0)
        self.assertIn("临时伙伴信息-表", str(actions[idx - 1]))
        self.assertTrue(actions[idx - 1]["enable"])
        values, lengths, order = self.doc["var_data"]
        self.assertIs(values["BOOLEAN"][dev.SWITCH], True)
        self.assertEqual(lengths[dev.SWITCH], 0)
        self.assertEqual(order.count(dev.SWITCH), 1)
        left = self.gate["args_list"][0]["args_list"][0]["args_list"][0]
        self.assertEqual(left["args_list"][0]["items"], ["BOOLEAN", dev.SWITCH, "local"])

    def replay(self, row, switch=True):
        def passes(node, val):
            self.assertTrue(node["enable"])
            cond, = node["args_list"][0]["args_list"]
            left, op, rhs = cond["args_list"]
            self.assertTrue(cond["enable"])
            self.assertEqual(node["args_list"][2]["args_list"], [])
            if op["args_list"] == ["=="]:
                return val == rhs["args_list"][0]
            self.assertEqual(op["args_list"], ["<"])
            return val < rhs["args_list"][0]

        if not passes(self.gate, switch):
            return 0
        loop, = self.gate["args_list"][1]["args_list"]
        self.assertEqual(loop["args_list"][0]["args_list"][1]["args_list"], [16])
        count = 0
        for branch in loop["args_list"][1]["args_list"]:
            read = branch["args_list"][0]["args_list"][0]["args_list"][0]
            write, = branch["args_list"][1]["args_list"]
            self.assertEqual(read["args_list"], write["args_list"][:3])
            self.assertEqual(read["op_arg"], write["op_arg"])
            key, = read["op_arg"][0]["args_list"]
            if passes(branch, row[key]):
                row[key], = write["args_list"][3]["args_list"]
                count += 1
        return count

    def test_existing_and_new_accounts(self):
        for source in (dev.ARCHIVE, dev.ROSTER):
            rows = json.loads(source.read_bytes())["table_data"]["data"]
            for values in rows[2:]:
                if not values[0]:
                    continue
                row = dict(zip(rows[0], values))
                row["是否解锁"] = row["是否解锁"] == "true"
                for key in ("当前升星进度", "当前伙伴素材额度"):
                    row[key] = int(row[key])
                self.replay(row)
                self.assertTrue(row["是否解锁"])
                self.assertGreaterEqual(row["当前升星进度"], 6)
                self.assertGreaterEqual(row["当前伙伴素材额度"], 1000)
                self.assertEqual(self.replay(row), 0)

    def test_high_star_and_materials_preserved(self):
        row = dict(dev.FLOORS, 当前升星进度=19, 当前伙伴素材额度=2500, 是否解锁=False)
        self.assertEqual(self.replay(row), 1)
        self.assertEqual(row, dict(dev.FLOORS, 当前升星进度=19, 当前伙伴素材额度=2500))

    def test_future_hero_and_release_switch(self):
        row = dict(key=28, 是否解锁=False, 当前升星进度=0, 当前伙伴素材额度=0)
        self.assertEqual(self.replay(row, False), 0)
        self.assertEqual(self.replay(row), 3)
        self.assertEqual(row, dict(dev.FLOORS, key=28))
