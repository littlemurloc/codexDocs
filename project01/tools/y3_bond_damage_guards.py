"""Native before-apply and before-death hooks for cards 42 and 43."""

from copy import deepcopy

import y3_bond_legacy_pilot as market
import y3_bond_recruitment as recruit
import y3_bond_wave_skip as anchors


eca, b, i = market.eca, market.b, market.i
CARDS = {42: '绝处逢生', 43: '列阵固守'}
NAMES = {34: '34_拦截本波首个英雄致死', 35: '35_抵挡前排英雄前三次受伤'}
DEATH_PATH = 'global_trigger/trigger/UI/初始化主要事件处理.json'
PROTECT_BUFF = 134286142
BOUGHT = {n: f'实验羁绊_生存已获卡{n}' for n in CARDS}
WAVE = {n: f'实验羁绊_生存有效波{n}' for n in CARDS}
COUNTS = '实验羁绊_前排本波免伤记录'
TYPE_ID = '547bb2c286b311efb75257af31f12607'


def fighting(f):
    phase = b.n(100002, 6, eca.native.tp(['INTEGER', '当前游戏进程阶段']))
    mirror = b.n(100001, 'VARIABLE', eca.native.tp(['BOOLEAN', '镜像挑战模式']))
    return [f.integer_condition(phase, '==', i(2)), f.no(mirror)]


def hero_filter(f, hero):
    return [f.cond('UNIT_HAS_TAG', hero, b.text('仆从伙伴')),
            f.no(b.n(100001, 'UNIT_HAS_TAG', hero, b.text('已死亡')))]


def player_filter(f, owner, hero, card):
    players = b.n(100027, 14, eca.native.tp(['PLAYER_GROUP', 'playerList']))
    return [f.cond('ROLE_IN_GROUP', owner, players), f.cond('UNIT_IN_GROUP', hero, recruit.team(owner)),
            f.integer_condition(eca.kv(owner, BOUGHT[card], 'INTEGER'), '==', i(1))]


def rescue(template):
    f = eca.DraftFunction(template, 34, [('UNIT_ENTITY', '即将死亡的英雄')],
                          '在原死亡前回调内先加不可死亡及无敌，只救本波首个我方英雄。',
                          name=NAMES[34])
    hero = f.var('UNIT_ENTITY', '即将死亡的英雄')
    owner = f.var('PLAYER', '所属玩家')
    buff = f.var('MODIFIER_ENTITY', '保命效果实例')
    saved = f.var('BOOLEAN', '已拦截')
    wave = eca.wave_number()
    apply = b.n(100076, 'ADD_MODIFIER', hero, b.lit(100046, PROTECT_BUFF),
                op_arg=[None, None, b.f(5), None, None, None],
                op_arg_enable=[False, False, True, False, False, False])
    hp = b.n(100000, 'GET_HP_CUR', hero)
    return f.finish([
        f.set(saved, eca.native.flag(False)),
        f.branch([*fighting(f), f.exists(hero)], [
            f.branch(hero_filter(f, hero), [
                f.set(owner, b.player(hero)),
                f.branch(player_filter(f, owner, hero, 42), [
                    f.branch([f.integer_condition(eca.kv(owner, WAVE[42], 'INTEGER'), '!=', wave)], [
                        f.set(buff, apply),
                        f.branch([f.exists(buff)], [
                            f.setkv(owner, WAVE[42], wave),
                            f.branch([f.compare(hp, '<', b.f(1))], [f.action('SET_CUR_HP', hero, b.f(1))]),
                            f.set(saved, eca.native.flag(True)),
                        ]),
                    ]),
                ]),
            ]),
        ]),
        f.ret('BOOLEAN', saved),
    ])


def block_front_damage(template):
    f = eca.DraftFunction(template, 35, [('UNIT_ENTITY', '受伤英雄')],
                          '按英雄类型在本波记前三次有效受伤；同波重试或重建不清空。',
                          name=NAMES[35])
    hero = f.var('UNIT_ENTITY', '受伤英雄')
    owner = f.var('PLAYER', '所属玩家')
    counts = f.var('TABLE', '免伤记录')
    key = f.var('INTEGER', '英雄类型编号')
    used = f.var('INTEGER', '已免伤次数')
    blocked = f.var('BOOLEAN', '本次免伤')
    wave = eca.wave_number()
    rank = eca.kv(hero, '归属阵型编号', 'INTEGER')
    unit_key = b.n(100116, 'GET_UNIT_KEY_OF_UNIT', hero)
    stable_key = b.n(100002, TYPE_ID, call_rt_index=0, op_arg=[unit_key] + [None] * 7,
                     op_arg_enable=[True] + [False] * 7)
    return f.finish([
        f.set(blocked, eca.native.flag(False)),
        f.branch([*fighting(f), f.exists(hero)], [
            f.branch([*hero_filter(f, hero), f.alive(hero),
                      f.cond('HAS_KV_ANY', hero, b.text('归属阵型编号'))], [
                f.branch([f.integer_condition(rank, '>=', i(1)), f.integer_condition(rank, '<=', i(3))], [
                    f.set(owner, b.player(hero)),
                    f.branch(player_filter(f, owner, hero, 43), [
                        f.branch([f.integer_condition(eca.kv(owner, WAVE[43], 'INTEGER'), '!=', wave)], [
                            f.setkv(owner, WAVE[43], wave),
                            f.setkv(owner, COUNTS, b.n(100011, 'GET_NEW_TABLE')),
                        ]),
                        f.set(counts, eca.kv(owner, COUNTS, 'TABLE')),
                        f.set(key, stable_key), f.set(used, i(0)),
                        f.branch([f.cond('TABLE_HAS_KEY', counts, key)], [
                            f.set(used, b.n(100002, 'GET_INTEGER_TABLE_VAR_1D', counts, key)),
                        ]),
                        f.branch([f.integer_condition(used, '<', i(3))], [
                            f.action('SET_TABLE_VALUE_1D', counts, key, b.n(100002, 'INT_PLUS_ONE', used)),
                            f.set(blocked, eca.native.flag(True)),
                        ]),
                    ]),
                ]),
            ]),
        ]),
        f.ret('BOOLEAN', blocked),
    ])


def hook_death(source):
    doc = deepcopy(source)
    trigger = doc['sub_trigger']['1923104960']
    if (not any(n.get('enable') and 'ET_BEFORE_UNIT_DIE' in str(n) for n in trigger['event'])
            or anchors.node(trigger['action'], 1923104960000241)['action_type'] != 'CALL_TRIGGER_FUNC'):
        raise ValueError('PVE hero before-death anchor changed')
    e = market.builder(trigger)
    victim = b.unit('KILLED_UNIT')
    trigger['action'] = [e.branch([e.no(recruit.exp(100001, 34, victim))], trigger['action'])]
    return doc


def hook_damage(doc, template_id):
    doc_id = 2098676136
    if str(doc_id) in doc['sub_trigger']:
        raise ValueError('Duplicate front rank trigger ID')
    old = doc['sub_trigger'][template_id]
    e = market.builder({'trigger_id': doc_id})
    late = deepcopy(old['event'][0])
    late['element_id'] = e.id()
    label = late['args_list'][0]
    if late['event_type'] != 'GENERIC_UNIT_EVENT' or label['args_list'] != ['ET_UNIT_HURT_OTHER']:
        raise ValueError('Native global damage event shape changed')
    label['args_list'] = ['ET_UNIT_BE_HURT_BEFORE_APPLY']
    hit = b.n(100000, 'HURT_DAMAGE')
    miss = b.n(100001, 'HURT_DAMAGE_IS_MISS')
    victim = b.unit('DAMAGE_TARGET_UNIT')
    child = dict(old, trigger_id=doc_id, trigger_name='实验羁绊_前排受伤抵挡',
                 condition=[e.no(miss), e.compare(hit, '>', b.f(0))], event=[late],
                 action=[e.branch([e.yes(recruit.exp(100001, 35, victim))], [
                     e.action('SET_CUR_DAMAGE', b.f(0)),
                     e.action('SET_CUR_DAMAGE_IS_CRITICAL', eca.native.flag(False)),
                 ])], var_data=[{}, {}, []])
    doc['sub_trigger'][str(doc_id)] = child
    doc['action'][0]['args_list'][1]['args_list'].append(doc_id)
    return doc


FUNCTIONS = {34: rescue, 35: block_front_damage}
