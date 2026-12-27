"""Native Lua callback replay; optional read-only cross-check against map3."""

import csv
import json
import os
from pathlib import Path
import re
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "tools/y3_audio/battle.lua"
MAP = Path(os.environ.get("Y3_MAP3", "D:/littl/testTempFile/ProjectMonster02/maps/map3"))
SOURCE = MODULE.read_text(encoding="utf-8")

try:
    from lupa.lua54 import LuaRuntime
except ImportError:
    sys.path.insert(0, str(ROOT / "tmp/lua_runtime"))
    try:
        from lupa.lua54 import LuaRuntime
    except ImportError:
        LuaRuntime = None
    finally:
        sys.path.pop(0)


def table(name):
    path = MAP / "tables" / (name + ".json")
    return json.loads(path.read_text(encoding="utf-8-sig"))["table_data"]["data"][2:]


HARNESS = """
handlers, registered, played, ready = {}, {}, {}, {}
time, fighting, role = 0, true, 1
function unit(key, player)
    return {
        api_get_key = function() return key end,
        api_get_role_id = function() return player end,
        api_is_alive = function() return true end,
    }
end
function ability(id, owner)
    return {
        api_get_owner = function() return owner end,
        api_get_ability_id = function() return id end,
    }
end
function buff(id, layers)
    return {
        api_get_modifier_key = function() return id end,
        api_get_modifier_layer = function() return layers end,
    }
end
ally, enemy = unit(134235305, 1), unit(134235305, 31)
soldier, other = unit(134258132, 31), unit(134235305, 2)
GameAPI = {
    get_custom_param = function(d,k) return d[k] end,
    get_client_role = function() return unit(0, role) end,
    get_unit_by_id = function(id) return ({ally, other, enemy})[id] end,
    get_cur_damage_is_miss = function(result) return result == 'miss' end,
}
function play(sound, group, cooldown, volume)
    assert(group and cooldown > 0 and volume > 0 and volume <= 100)
    if time < (ready[group] or 0) then return end
    ready[group] = time + cooldown
    table.insert(played, sound)
end
A = {
    listen = function(id, name, event, fn)
        assert(id >= 50151 and id <= 50169 and not registered[id])
        if type(event)=='table' then assert(event[1]=='ET_EVENT_CUSTOM');event=event[2] end
        assert(name and not handlers[event])
        registered[id], handlers[event] = true, fn
    end,
    play = play, pick = function(pool, ...) play(table.concat(pool, ','), ...) end,
    fighting = function() return fighting end, now = function() return time end,
}
function send(event, data)
    time, played = time + 5, {}
    handlers[event](data)
    return table.concat(played, '/')
end
cast, damage, die = 'ET_ABILITY_SP_END', 'ET_UNIT_BE_HURT_COMPLETE', 'ET_UNIT_DIE'
miss, layer = 'ET_UNIT_BE_HURT_BEFORE_APPLY', 'ET_MODIFIER_LAYER_CHANGE'
function hit(id, src, dst)
    return {__ability=ability(id, src), __source_unit=src, __target_unit=dst,
            __damage={float=function() return 10 end}}
end
"""


class TestBattleConfig(unittest.TestCase):
    def test_audio_index(self):
        path = ROOT / "exports/sanguo-audio-full/音频索引.csv"
        with path.open(encoding="utf-8-sig", newline="") as f:
            sounds = {r["编号"]: r for r in csv.DictReader(f)}
        used = set(re.findall(r"'(S\d+)'", SOURCE))
        self.assertTrue(used <= {s for s, r in sounds.items() if r["循环"] == "否"})
        self.assertEqual(27, len([s for s in used if sounds[s]["用途"] == "武将招牌动作"]))


@unittest.skipUnless(LuaRuntime, "requires lupa.lua54")
class TestBattleReplay(unittest.TestCase):
    def setUp(self):
        self.lua = LuaRuntime()
        self.lua.execute(HARNESS)
        self.lua.execute(SOURCE)(self.lua.globals().A)

    @unittest.skipUnless((MAP / "tables").is_dir(), "set Y3_MAP3 to the map directory")
    def test_active_table(self):
        cast = self.lua.eval("""function(key, id)
            return send(cast, {__ability=ability(id, unit(key, 1))})
        end""")
        active = set()
        for name, key, *skills in table("单位技能配置表"):
            if name == "玩家":
                continue
            for i, skill in enumerate(skills[:8]):
                with self.subTest(hero=name, slot=i + 1):
                    if i < 3:
                        self.assertTrue(cast(key, skill))
                        active.add(skill)
                    else:
                        self.assertEqual("", cast(key, skill))
        self.assertEqual(81, len(active))
        for _, skill, *_ in table("仆从特殊能力表"):
            if skill:
                self.lua.globals().special = skill
                self.lua.execute("""
                    local d = hit(special, ally, enemy)
                    d.__is_normal_hit, d.__damage_result_state = true, 'miss'
                    for _, event in ipairs({cast, damage, miss, die}) do
                        assert(send(event, d) == '')
                    end
                """)

    def test_normal_attack_and_death(self):
        self.lua.execute("""
            local d = hit(134269839, ally, soldier)
            assert(send(cast,d) == 'S28,S29,S84')
            assert(send(damage,d) == 'S37,S38,S88')
            assert(send(die,d) == 'S43,S44')
            d.__damage_result_state = 'miss'
            assert(send(miss,d) == 'S106,S107')
            d.__damage_result_state, d.__damage = 'hit', 0
            assert(send(miss,d) == '' and send(damage,d) == '')
            d.__damage, d.__target_unit = 12, enemy
            assert(send(damage,d) == 'S39,S40,S89')
            d.__is_critical_hit = true
            assert(send(damage,d) == 'S95,S96,S97')
            assert(send(die,d) == 'S46')
            assert(send(die,hit(134269839,enemy,ally)) == 'S45')
            assert(send(die,hit(134221302,soldier,unit(134281982,1))) == 'S43,S44')
            assert(send(damage,hit(134221302,soldier,unit(134236300,1))) == 'S30,S31,S85')
            assert(send(damage,hit(134221302,unit(134247767,31),ally)) == 'S91,S92')
            d = hit(134220019,unit(134281982,1),enemy)
            assert(send(cast,d) == 'S32,S33,S86' and send(damage,d) == 'S34,S35,S87')
            assert(send(cast,hit(134270652,unit(134230636,1),enemy)) == 'S32,S33,S86')
        """)

    def test_scope_and_burst(self):
        self.lua.execute("""
            fighting = false
            for event in pairs(handlers) do
                assert(send(event, hit(134269839,ally,enemy)) == '')
            end
            fighting = true
            for event in pairs(handlers) do
                assert(send(event,nil) == '' and send(event,{}) == '')
                assert(send(event,hit(134269839,other,enemy)) == '')
                local foreign = hit(134269839,ally,other)
                foreign.__ability_target_unit_id = 2
                assert(send(event,foreign) == '')
                assert(send(event,hit(134269839,unit(999,1),enemy)) == '')
            end
            local d = hit(134259221, enemy, ally)
            assert(send(cast,{__ability=ability(134269839,ally), __ability_target_unit_id=3}) == 'S28,S29,S84')
            d.__ability_target_unit_id = 2
            assert(send(cast,d) == '')
            d.__ability_target_unit_id = 1
            assert(send(cast,d) == 'S55')
            for i=1,50 do handlers[cast](d); handlers[damage](d) end
            assert(#played == 1)
            assert(send(cast,hit(134259221,unit(134230636,1),enemy)) == '')
            assert(send(damage,hit(134259221,ally,enemy)) == '')
            assert(send(die,{__target_unit=ally}) == '')
        """)

    def test_passive_signatures(self):
        self.lua.execute("""
            for _, row in ipairs({
                {134259316,134236938,'S125'}, {134283901,134242131,'S136'},
                {134283925,134260498,'S137'}, {134284021,134249677,'S140'},
                {134284011,134256942,'S142'}, {134287016,134287001,'S60'}
            }) do
                local d = hit(row[1],unit(row[2],1),enemy)
                assert(send(cast,d) == '' and send(damage,d) == row[3])
                for i=1,20 do handlers[damage](d) end
                assert(#played == 1)
            end
            assert(send(damage,hit(134287012,unit(134287001,1),enemy)) == '')
            local d = {__owner_unit=unit(134255426,1), __modifier=buff(134283939)}
            assert(send('ET_OBTAIN_MODIFIER',d) == 'S138')
            d.__owner_unit, d.__modifier = unit(134235416,1), buff(134240706)
            assert(send('ET_LOSS_MODIFIER',d) == 'S122')
            d.__owner_unit.api_is_alive = function() return false end
            assert(send('ET_LOSS_MODIFIER',d) == '')
            d.__owner_unit, d.__modifier = unit(134255270,1), buff(134284036,2)
            d.__layer_change_values = -1
            assert(send(layer,d) == '')
            d.__layer_change_values = 1
            assert(send(layer,d) == 'S141')
            d.__owner_unit, d.__modifier = unit(134242131,1), buff(134283902,4)
            assert(send(layer,d) == 'S136')
            for _, r in ipairs({{2099456004,134274301,'S57'},{2099456003,134230459,'S139'}}) do
                d = {__c_param_1=r[1], __c_param_dict={['触发单位']=unit(r[2],1)}}
                assert(send(r[1],d) == r[3])
                d.__c_param_dict['触发单位'] = unit(r[2],2)
                assert(send(r[1],d) == '')
            end
        """)
