"""Battle-start state for timed experimental effects."""

import y3_bond_legacy_pilot as market
import y3_bond_recruitment as recruit


eca, b, i = market.eca, market.b, market.i
CARDS = {40: '开阵斩将', 44: '得胜振军', 46: '先声夺人'}
NAMES = {25: '25_开启羁绊开场窗口', 26: '26_返回羁绊开场增伤',
         27: '27_首次击杀敌将恢复小队', 28: '28_开场掷骰斩将'}
BOUGHT = '实验羁绊_开场增伤已获得'
WAVE = '实验羁绊_开场增伤已触发波'
BATTLE = '实验羁绊_开场增伤有效场次'
TIMER = '实验羁绊_开场增伤计时器'
HEAL_BOUGHT = '实验羁绊_击杀治疗已获得'
HEAL_WAVE = '实验羁绊_击杀治疗已触发波'
KILL_BOUGHT = '实验羁绊_开场斩将已获得'
KILL_WAVE = '实验羁绊_开场斩将已触发波'
PLAYER_KEYS = (BOUGHT, WAVE, BATTLE, HEAL_BOUGHT, HEAL_WAVE, KILL_BOUGHT, KILL_WAVE)


def battle_id():
    return b.n(100002, 6, eca.native.tp(['INTEGER', '装备战斗场次序号']))


def fighting(f):
    phase = b.n(100002, 6, eca.native.tp(['INTEGER', '当前游戏进程阶段']))
    return f.integer_condition(phase, '==', i(2))


def timer(player):
    return b.n(100181, 'GET_NEW_TIMER_KV', player, b.text(TIMER))


def open_window(template):
    f = eca.DraftFunction(template, 25, [],
                          '实际开战时每波开启一次5秒增伤窗口。计时器只管理自身，不写入新波状态。',
                          name=NAMES[25])
    player = b.n(100025, 'PICKED_PLAYER')
    group = b.n(100027, 14, eca.native.tp(['PLAYER_GROUP', 'playerList']))
    wave = eca.wave_number()
    flag = eca.kv(player, BOUGHT, 'INTEGER')
    seen = eca.kv(player, WAVE, 'INTEGER')
    handle = f.var('NEW_TIMER', '窗口句柄')
    expired = b.n(100181, 'CURRENT_EXPIRED_TIMER')
    cleanup = f.branch([f.cond('IS_TIMER_VALID', expired)], [f.action('DELETE_TIMER', expired)])
    begin = f.action('RUN_ONCE_TIMER', handle, b.f(5), b.n(100022, 1, cleanup))
    begin['local_var'] = eca.native.tp([{}, {}])
    return f.finish([
        f.branch([fighting(f), f.no(b.n(100001, 'VARIABLE', eca.native.tp(['BOOLEAN', '镜像挑战模式'])))], [
            f.action('PICK_PLAYER_DO_ACTION', group, b.n(100022, 1,
                f.branch([f.cond('HAS_KV_ANY', player, b.text(BOUGHT))], [
                    f.branch([f.integer_condition(flag, '==', i(1)),
                              f.integer_condition(seen, '!=', wave)], [
                        f.setkv(player, WAVE, wave),
                        f.setkv(player, BATTLE, battle_id()),
                        begin,
                        f.setkv(player, TIMER, handle),
                    ]),
                ]),
            )),
        ]),
    ])


def damage_bonus(template):
    f = eca.DraftFunction(template, 26, [('PLAYER', '来源玩家')],
                          '只在本次真实开战且5秒未过时返回20；同波重试时旧窗口失效。',
                          name=NAMES[26])
    player = f.var('PLAYER', '来源玩家')
    amount = f.var('FLOAT', '开场增伤百分数')
    return f.finish([
        f.set(amount, b.f(0)),
        f.branch([fighting(f), f.cond('HAS_KV_ANY', player, b.text(TIMER))], [
            f.branch([f.integer_condition(eca.kv(player, WAVE, 'INTEGER'), '==', eca.wave_number()),
                      f.integer_condition(eca.kv(player, BATTLE, 'INTEGER'), '==', battle_id())], [
                f.branch([f.cond('IS_TIMER_VALID', timer(player))], [
                    f.branch([f.compare(b.n(100000, 'GET_TIMER_REMAINING_TIME', timer(player)), '>', b.f(0))],
                             [f.set(amount, b.f(20))]),
                ]),
            ]),
        ]),
        f.ret('FLOAT', amount),
    ])


def first_kill_heal(template):
    f = eca.DraftFunction(template, 27, [('UNIT_ENTITY', '击杀者'), ('UNIT_ENTITY', '阵亡单位')],
                          '认敌方队长组；本波每玩家只触发一次，英雄伪死亡和小兵原生死亡均不治疗。',
                          name=NAMES[27])
    killer = f.var('UNIT_ENTITY', '击杀者')
    killed = f.var('UNIT_ENTITY', '阵亡单位')
    owner = f.var('PLAYER', '击杀所属玩家')
    hero = f.var('UNIT_ENTITY', '待治疗英雄')
    selected = b.unit('FOR_EACH_SELECTED_UNIT')
    wave = eca.wave_number()
    enemies = b.n(100026, 14, eca.native.tp(['UNIT_GROUP', '敌人队伍']))
    players = b.n(100027, 14, eca.native.tp(['PLAYER_GROUP', 'playerList']))
    soldiers = b.n(100026, 'GET_UNIT_GROUP_KV', hero, b.text('带领小队'))

    def living(unit):
        return [f.alive(unit), f.no(b.n(100001, 'UNIT_HAS_TAG', unit, b.text('已死亡')))]

    def heal(unit):
        return f.action('ADD_CUR_HP', unit, b.math(b.attr(unit, 'hp_max'), '*', b.f(0.2)))

    heal_soldiers = f.pick(soldiers, [
        f.branch([f.exists(selected)], [f.branch(living(selected), [heal(selected)])]),
    ])
    heal_team = f.pick(recruit.team(owner), [
        f.set(hero, selected),
        f.branch([f.exists(hero)], [
            f.branch(living(hero), [heal(hero)]),
            f.branch([f.cond('HAS_KV_ANY', hero, b.text('带领小队'))], [
                f.branch([f.exists(soldiers)], [heal_soldiers]),
            ]),
        ]),
    ])
    return f.finish([
        f.branch([fighting(f), f.exists(killer), f.exists(killed)], [
            f.branch([f.cond('UNIT_IN_GROUP', killed, enemies)], [
                f.set(owner, b.player(killer)),
                f.branch([f.cond('ROLE_IN_GROUP', owner, players),
                          f.cond('HAS_KV_ANY', owner, b.text(HEAL_BOUGHT))], [
                    f.branch([f.integer_condition(eca.kv(owner, HEAL_BOUGHT, 'INTEGER'), '==', i(1)),
                              f.integer_condition(eca.kv(owner, HEAL_WAVE, 'INTEGER'), '!=', wave)], [
                        f.setkv(owner, HEAL_WAVE, wave), heal_team,
                    ]),
                ]),
            ]),
        ]),
    ])


def start_kill(template):
    f = eca.DraftFunction(template, 28, [],
                          '每实际开战波独立掷一次10%概率；仅命中当前波活着的NPC队长。',
                          name=NAMES[28])
    player = b.n(100025, 'PICKED_PLAYER')
    players = b.n(100027, 14, eca.native.tp(['PLAYER_GROUP', 'playerList']))
    enemies = b.n(100026, 14, eca.native.tp(['UNIT_GROUP', '敌人队伍']))
    info = b.n(100011, 'VARIABLE', eca.native.tp(['TABLE', '敌人单位信息-表']))
    candidate = b.unit('FOR_EACH_SELECTED_UNIT')
    row = eca.kv(candidate, '敌人单位信息表编号', 'INTEGER')
    target = f.var('UNIT_ENTITY', '本次目标')
    killer = f.var('UNIT_ENTITY', '击杀归属英雄')
    amount = f.var('INTEGER', '候选数')
    wave = f.var('INTEGER', '开战波次')
    pick = f.pick(enemies, [
        f.branch([f.exists(candidate)], [
            f.branch([f.alive(candidate), f.cond('UNIT_HAS_TAG', candidate, b.text('AI单位')),
                      f.no(b.n(100001, 'UNIT_HAS_TAG', candidate, b.text('已死亡'))),
                      f.cond('HAS_KV_ANY', candidate, b.text('敌人单位信息表编号'))], [
                f.branch([f.cond('TABLE_HAS_KEY', info, row)], [
                    f.branch([f.integer_condition(eca.table_int(info, row, '归属波次'), '==', wave)], [
                        f.set(amount, b.n(100002, 'INT_PLUS_ONE', amount)),
                        f.branch([f.integer_condition(b.n(100002, 'RANDOM_INT', i(1), amount), '==', i(1))],
                                 [f.set(target, candidate)]),
                    ]),
                ]),
            ]),
        ]),
    ])
    proc = [
        f.set(killer, recruit.exp(100006, 15, player, eca.native.flag(False))),
        f.branch([f.exists(killer)], [
            f.set(target, b.n(100006, 'NONE_UNIT')), f.set(amount, i(0)), pick,
            f.branch([f.exists(target)], [f.action('KILL_UNIT', target, killer)]),
        ]),
    ]
    return f.finish([
        f.set(wave, eca.wave_number()),
        f.branch([fighting(f), f.no(b.n(100001, 'VARIABLE', eca.native.tp(['BOOLEAN', '镜像挑战模式'])))], [
            f.action('PICK_PLAYER_DO_ACTION', players, b.n(100022, 1,
                f.branch([fighting(f), f.integer_condition(wave, '==', eca.wave_number()),
                          f.cond('HAS_KV_ANY', player, b.text(KILL_BOUGHT))], [
                    f.branch([f.integer_condition(eca.kv(player, KILL_BOUGHT, 'INTEGER'), '==', i(1)),
                              f.integer_condition(eca.kv(player, KILL_WAVE, 'INTEGER'), '!=', wave)], [
                        f.setkv(player, KILL_WAVE, wave),
                        f.branch([f.integer_condition(b.n(100002, 'RANDOM_INT', i(1), i(10)), '==', i(1))], proc),
                    ]),
                ]),
            )),
        ]),
    ])


FUNCTIONS = {25: open_window, 26: damage_bonus, 27: first_kill_heal, 28: start_kill}
