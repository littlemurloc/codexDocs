"""Run the exact pilot branches against a virtual clock, without launching Y3."""
import json
import os
import random
import unittest
from pathlib import Path

import y3_hero_cast_pacing as c

ROOT = Path(os.getenv("Y3_PACING_PROJECT", c.PROJECT))


def scripts(key):
    doc = json.loads((ROOT/f"maps/map3/ability/{key}.json").read_bytes())
    for tid in (c.OBTAIN, c.CAST):
        values, lens, order = doc["trigger_dict"][tid]["var_data"]
        local = doc["local_variable"][tid]
        assert values == local["variable_dict"] and lens == local["variable_length_dict"]
        assert order.count(c.HANDLE) == 1
    auto = doc["trigger_dict"][c.OBTAIN]
    cast = doc["trigger_dict"][c.CAST]
    timer, = [n for _, n in c.walk(auto) if n.get("action_type") == "RUN_LOOP_TIMER" and n["enable"]]
    assert timer["args_list"][1]["args_list"] == [1.0]
    entry, = [n for _, n in c.walk(timer) if n.get("action_type") == "IF_THEN_ELSE"
              and n["args_list"][0]["args_list"][0]["args_list"][0] == c.unit()
              and n["args_list"][0]["args_list"][0].get("condition_type") == "TYPE_IS_EXIST"
              and "UNIT_RELEASE_COMMAND" in str(n)]
    seq, i = c.seq_of(cast, "PLAY_ANIMATION")
    return [entry], seq[i-3:i]


class Clock:
    def __init__(self):
        self.units = {}
        self.epoch = 1
        self.target, self.owner = "enemy", "hero"
        self.time = 0

    def val(self, n):
        op, args = n["sub_type"], n["args_list"]
        if op == 1:
            return args[0]
        if n == c.battle():
            return self.epoch
        if op == "VARIABLE":
            return self.local[args[0]["items"][1]]
        if op == "ABILITY_OWNER":
            return self.owner
        if op == 11:
            return self.target
        if op in ("GET_NEW_TIMER_KV", "GET_INTEGER_KV"):
            return self.units[self.val(args[0])][self.val(args[1])]
        if op == "GET_TIMER_REMAINING_TIME":
            return max(0, self.val(args[0])-self.time)
        raise AssertionError(op)

    def check(self, n):
        kind = n["condition_type"]
        a, *args = map(self.val, n["args_list"])
        if kind == "HAS_KV_ANY":
            return args[0] in self.units.get(a, {})
        if kind == "TYPE_IS_EXIST":
            return a is not None and (not isinstance(a, float) or a > self.time)
        if kind == "IS_UNIT_ALIVE":
            return a != "dead"
        if kind == "IS_ENEMY":
            return a != "ally" and a != self.owner
        if kind == "UNIT_HAS_TAG":
            return a == "fallen" and args == ["已死亡"]
        if kind in ("FLOAT_COMPARE", "BOOL_COMPARE"):
            op, b = args
            assert op in ("==", ">")
            return a == b if op == "==" else a > b
        raise AssertionError(kind)

    def run(self, actions):
        for node in actions:
            assert node["enable"]
            op, args = node["action_type"], node["args_list"]
            if op == "IF_THEN_ELSE":
                yes = all(map(self.check, args[0]["args_list"]))
                self.run(args[1 if yes else 2]["args_list"])
            elif op == "SET_VARIABLE":
                self.local[args[0]["args_list"][0]["items"][1]] = self.val(args[1])
            elif op == "RUN_ONCE_TIMER":
                assert not args[2]["args_list"]
                self.local[args[0]["args_list"][0]["items"][1]] = self.time+self.val(args[1])
            elif op == "SET_ENTITY_KV":
                owner, name, val = map(self.val, args)
                self.units.setdefault(owner, {})[name] = val
            elif op == "UNIT_RELEASE_COMMAND":
                self.orders += 1
            else:
                raise AssertionError(op)

    def step(self, actions, time):
        self.time, self.orders, self.local = time, 0, {}
        self.run(actions)
        return self.orders


class Pilot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.groups = [[scripts(k) for k in keys] for keys in c.HEROES.values()]

    def test_contact_and_first_windows(self):
        for (a, fire), (b, second), (d, _) in self.groups:
            clock = Clock()
            for bad in [None, "fallen", "ally", "dead"]:
                clock.target = bad
                self.assertEqual(clock.step(d, 14), 0)
            self.assertFalse(clock.units)
            clock.target = "enemy"
            self.assertEqual(clock.step(d, 30), 0)
            self.assertEqual(clock.step(a, 30), 1)
            clock.step(fire, 30.2)
            self.assertEqual(clock.step(b, 32.99), 0)
            self.assertEqual(clock.step(b, 33), 1)
            clock.step(second, 33.2)
            self.assertEqual(clock.step(d, 35.99), 0)
            self.assertEqual(clock.step(d, 36), 1)

    def test_same_tick_failure_and_success(self):
        for (a, fire), (b, _), (d, _) in self.groups:
            clock = Clock()
            clock.step(b, 0)
            self.assertEqual(clock.step(b, 7), 1)
            self.assertEqual(clock.step(d, 7), 0)
            self.assertEqual(clock.step(a, 7.5), 1)
            clock.step(fire, 7.7)
            self.assertEqual(clock.step(d, 9.69), 0)
            self.assertEqual(clock.step(d, 9.7), 1)

    def test_hero_isolation_and_retry(self):
        for (a, fire), (b, _), (d, _) in self.groups:
            clock = Clock()
            clock.step(a, 0)
            clock.step(fire, 7)
            clock.owner = "other"
            self.assertEqual(clock.step(b, 7), 0)
            self.assertEqual(clock.step(a, 7), 1)
            clock.owner = "hero"
            clock.epoch += 1
            self.assertEqual(clock.step(d, 7.1), 0)
            self.assertEqual(clock.step(a, 7.1), 1)

    def test_all_timer_orders(self):
        for group in self.groups:
            for seed in range(100):
                rng = random.Random(seed)
                clock = Clock()
                ready = [0, 0, 0]
                casts = []
                for tick in range(45):
                    for i in rng.sample(range(3), 3):
                        auto, fire = group[i]
                        if ready[i] <= tick and clock.step(auto, tick):
                            casts.append((tick, i))
                            ready[i] = tick+.2+[8, 11, 15][i]
                            clock.step(fire, tick+.2)
                            break
                self.assertEqual(casts[:3], [(0, 0), (3, 1), (6, 2)])
                self.assertTrue(all(b[0]-a[0] >= 2 for a,b in zip(casts, casts[1:])))
