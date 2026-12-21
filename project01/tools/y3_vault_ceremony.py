"""Phase 4. Incremental native UI patch over military vault feedback v3."""
import copy
import sys
from collections import Counter

import y3_military_vault as v
import y3_vault_jade_v2 as j
import y3_vault_feedback as feedback
import y3_vault_reveal_fx as fx
from y3_military_vault import (
    M, FD, UI, TR, WORK, uid, load, walk, require, icon, layer, img, txt, block,
    lit, ref, I, field, vis, pic, label, kv, put, call, get, tab, rows, balance,
    add, sub, total, cmp, eq, iff, relic, cat, GREEN, GOLD, MUTE, LIGHT, INK,
)

DEST = WORK / 'ceremony-v4'
DISC = 134231832
FUNC = ['说明与记录', '展示结果', '遗物图鉴', '寻访英魂', '打开宝库', '交互']


def layout(board):
    old = {x['uid']: x for x in walk(board) if 'uid' in x and 'children' in x}
    require(uid('遗获层') not in old, '第四阶段已安装')
    root = old[uid('军藏宝库')]
    # Put the wallet hit area below every modal, including their click blockers.
    wallet = layer(root, '资源入口', True)
    root['children'].remove(wallet)
    root['children'].insert(root['children'].index(old[uid('选池区')]), wallet)
    for key, x, w in [('券余额',1242,214), ('积分余额',1530,247)]:
        v.s.place(old[uid(key)], *v.pos([x, 57, w, 49]))
    txt(wallet, '资源指引', [1225, 108, 510, 31], '查看获取途径  ›', 21, GREEN)
    block(wallet, '获取途径', [1182, 46, 594, 94])

    info = old[uid('说明层')]
    source = layer(info, '来源页')
    for i, (title, key) in enumerate([('寻宝券', 'ticket'), ('遗物券', 'spirit'), ('军藏积分', 'points')]):
        y = 292 + 169*i
        k = str(i+1)
        img(source, '资源图'+k, [413, y+23, 94, 94], icon(key))
        txt(source, '资源名'+k, [512, y+10, 232, 58], title, 32)
        txt(source, '资源余额'+k, [512, y+68, 232, 56], size=28, color=GREEN)
        txt(source, '资源主途径'+k, [751, y+13, 754, 55], size=27)
        txt(source, '资源补充'+k, [751, y+71, 754, 50], size=23, color=MUTE)
        if i < 2:
            j.strip(source, '资源分隔'+k, [408, y+152, 1104, 1])
    j.button(source, '查看关卡', [1196, 824, 274, 82], '查看关卡  ›', size=26)

    medals = layer(info, '徽记页')
    for i, r in enumerate(rows('单池累计奖励')):
        k = str(i)
        x = 377+i*295
        j.sheet(medals, '节点底'+k, [x, 292, 278, 115])
        txt(medals, '节点值'+k, [x+9, 305, 260, 45], size=25)
        txt(medals, '节点态'+k, [x+9, 351, 260, 40], size=22, color=GREEN)
    txt(medals, '节点注', [390, 415, 1140, 53], '本池节点积分自动发放，每种宝箱累计开启 100 次可收藏对应徽记。', 24, MUTE)
    j.strip(medals, '徽记线', [401, 477, 1118, 1])
    for i, mark in enumerate('粮功威', 1):
        k = str(i)
        x = 960+(i-2)*367
        for on in (False, True):
            stem = ('已获章' if on else '未获章')+k
            ring = layer(medals, stem)
            rim = img(ring, stem+'环', [x-90, 493, 180, 180], DISC)
            if not on:
                rim['color'] = [114, 125, 116, 115]
            txt(ring, stem+'字', [x-75, 506, 150, 150], mark, 64, GOLD if on else MUTE)
        txt(medals, '徽记名'+k, [x-172, 671, 344, 53], size=30)
        txt(medals, '徽记进度'+k, [x-178, 727, 356, 53], size=25, color=GREEN)

    result = old[uid('结果层')]
    v.s.place(old[uid('结果标题')], *v.pos([729, 84, 462, 69]))
    unlock = layer(result, '解锁喜报')
    j.sheet(unlock, '解锁底', [300, 88, 420, 61], True)
    txt(unlock, '解锁文字', [316, 88, 388, 61], size=26, color=LIGHT)
    win = layer(result, '百抽喜报')
    img(win, '徽记印', [1203, 83, 73, 73], DISC)
    txt(win, '徽记文字', [1278, 84, 354, 69], size=26, color=GOLD)

    page = old[uid('遗物页')]
    v.s.place(old[uid('遗物名称')], *v.pos([1288, 543, 548, 53]))
    txt(page, '赏鉴入口', [1400, 507, 320, 34], '点击图像赏鉴  ›', 21, GREEN)
    block(page, '遗物赏鉴', [1400, 195, 320, 346])
    a = j.modal(root, '遗获层', [403, 134, 1114, 816])
    v.attach(a, '遗获光轮', v.s.node('遗获光轮', 38, '遗获光轮', 960, 1080-410, 514, 514,
                                 fx_id=fx.GRADES[1], space=.032, visible=True))
    txt(a, '遗获标题', [553, 183, 814, 81], size=46)
    j.frame(a, '遗获图', 843, 293, 234, icon('rel001'), 'R')
    txt(a, '遗获名', [550, 540, 820, 64], size=40)
    txt(a, '遗获定位', [550, 606, 820, 50], size=28, color=GREEN)
    txt(a, '遗获进度', [550, 661, 820, 51], size=27, color=GOLD)
    txt(a, '遗获说明', [540, 717, 840, 48], '仅收藏与携带，遗物机制暂未开放', 23, MUTE)
    j.button(a, '遗获返回', [583, 792, 336, 85], '返回图鉴')
    j.button(a, '遗获携带', [1001, 792, 336, 85], '', 'dark')
    txt(a, '遗获操作', [1015, 792, 308, 85], size=27, color=LIGHT)
    keys = Counter(x['uid'] for x in walk(board) if 'uid' in x and 'children' in x)
    require(all(keys[x['uid']]==1 for x in v.ui_nodes.values()), '控件 UID 冲突')
    return keys


def pool(i):
    return tab('宝箱池', i, '名称', 'STRING')


def medal(i):
    return tab('单池累计奖励', 100, cat(pool(i), '徽记'), 'STRING')


def help_pages(doc):
    mode = ref('INTEGER', '类别')
    seq = doc['action']
    node = seq[13]
    require(node['element_id']==2101219015000043 and node['args_list'][0]['args_list'][0]['args_list'][2]==I(2), '累计页已变化')
    count = get(add(10, kv('池')))
    show = [vis('徽记页', True), label('说明标题', pool(kv('池')), '宝箱 · 单池累计 ', count, ' 抽')]
    for n, r in enumerate(rows('单池累计奖励')):
        k = str(n)
        threshold = int(r[0])
        show.extend([label('节点值'+k, threshold, ' 抽   +', int(r[1]), ' 积分'),
                     iff(cmp(count, '>=', threshold), [label('节点态'+k, '已达成')],
                         [label('节点态'+k, '还差 ', sub(threshold, count), ' 抽')])])
    for i in range(1, 4):
        k = str(i)
        c = get(10+i)
        show.extend([label('徽记名'+k, medal(i)), iff(cmp(c, '>=', 100),
              [vis('已获章'+k, True), vis('未获章'+k, False), label('徽记进度'+k, pool(i), '  ·  已收藏')],
              [vis('已获章'+k, False), vis('未获章'+k, True), label('徽记进度'+k, pool(i), '  ·  ', c, ' / 100')])])
    node['args_list'][1]['args_list'] = show
    seq[9:9] = [put('说明类别', mode), vis('来源页', False), vis('徽记页', False)]
    seq.append(iff(eq(mode, 6), [
        vis('来源页', True), label('说明标题', '军藏资源 · 获取途径'),
        *[label('资源余额'+str(i), '持有 ', balance(i)) for i in range(1, 4)],
        label('资源主途径1', '常规通关、首次通关可获得'),
        label('资源补充1', '用于开启军需、战功和镇军宝箱，奖励数量见关卡页。'),
        label('资源主途径2', '首次通关、指定关卡首次三星及高难胜场可获得'),
        label('资源补充2', '第一章 N11～N15 累计 ', tab('规则', '高难每券胜场', '数值'), ' 胜得 1 张，可跨难度累计。'),
        label('资源主途径3', '开启宝箱、达成单池节点与满级藏品折算可获得'),
        label('资源补充3', '在藏品图鉴中选择藏品，查看所需积分后兑换。')]))


def result_banners(doc):
    draws = ref('INTEGER', '抽数')
    pool_id = kv('池')
    count = get(add(10, pool_id))
    acts = [vis('解锁喜报', False), vis('百抽喜报', False)]
    for i in (2, 3):
        gate = tab('宝箱池', i, '解锁总抽数')
        acts.append(iff([cmp(sub(total(), draws), '<', gate), cmp(total(), '>=', gate)],
                        [label('解锁文字', '已解锁  ·  ', pool(i), '宝箱'), vis('解锁喜报', True)]))
    acts.append(iff([cmp(sub(count, draws), '<', 100), cmp(count, '>=', 100)],
                    [label('徽记文字', '获得徽记  ·  ', medal(pool_id)), vis('百抽喜报', True)]))
    doc['action'][:0] = acts

def relic_detail(doc):
    # Reuse the selected item's real table key, even for a previously completed archive.
    data = {r[0]:r for r in rows('遗物')}
    visited = set()
    for branch in list(walk(doc)):
        if branch.get('arg_type') != 100022:
            continue
        body = branch['args_list']
        if not body or body[0].get('action_type') != 'SET_UI_COMP_IMAGE_NEW' or body[0]['args_list'][1]!=field('遗物特写'):
            continue
        tex = body[0]['args_list'][2]
        code = tex['args_list'][1]['args_list'][0]
        _, name, grade, role, _, _ = data[code]
        visited.add(code)
        body.extend([pic('遗获图', tex), *j.style('遗获图', grade),
                     label('遗获定位', grade, '    ·    ', role),
                     label('遗获名', name), put('赏鉴品级', j.GRADES.index(grade))])
    require(len(visited)==len(data)==40, '遗物详情分支不全')
    slot = kv('槽')
    doc['action'].extend([
        label('遗获进度', '英魂遗物已收藏  ', ref('INTEGER', '已收藏'), ' / 40'),
        iff(eq(relic(kv('遗物')), 1),
            [vis('赏鉴入口', True), vis('遗物赏鉴', True),
             iff(eq(ref('INTEGER','已携带'), 0),
                 [iff(eq(get(slot, '携带'), 0), [label('遗获操作', '携带至第 ', slot, ' 槽')],
                      [label('遗获操作', '替换第 ', slot, ' 槽')])],
                 [label('遗获操作', '卸下遗物')])],
            [vis('赏鉴入口', False), vis('遗物赏鉴', False)])])


def showcase(title):
    tiers = [(i, [v.n.act('SET_UI_COMP_SEQUENCE', v.p, field('遗获光轮'), lit(100295, fx.GRADES[i]))])
             for i in range(1,5)]
    return [put('弹窗', 5), label('遗获标题', title), vis('遗获层', True),
            *v.bykey(kv('赏鉴品级'), tiers),
            v.n.act('PLAY_UI_COMP_SEQUENCE', v.p, field('遗获光轮'),
                    op_arg=[v.boolean(False), lit(100000, .032), None, None],
                    op_arg_enable=[True, True, False, False])]


def acquire(doc):
    seq, = [x['args_list'] for x in walk(doc) if x.get('arg_type')==100022 and
            any(a.get('element_id')==2101219008000481 for a in x['args_list'])]
    require(seq[-1]['args_list'][1]==field('提示') and
            seq[-2]['args_list'][0]['sub_type']==v.fid('写入记录'), '入库路径已变化')
    seq[-1:] = showcase('新获英魂遗物')


def bind(tr, doc):
    subs = tr['sub_trigger']
    nav = subs['2101119107']
    template = subs['2101219381']
    require(nav['trigger_name']=='安全区导航-挑战' and nav['condition'][0]['args_list']==template['condition'][0]['args_list'], '导航条件变化')
    link, = copy.deepcopy(nav['action'])
    target = link['args_list'][0]
    require(target['sub_type']=='9603442f208b54ac8ae6494db8f007ff' and target['args_list'][1]==I(1), '导航目标变化')
    target['args_list'][0] = v.p
    v.renumber(link, v.n)
    def leave():
        return [vis('遗获层',False), put('弹窗',0)]
    def phase(n):
        return eq(kv('弹窗'), n)
    def detail():
        return [eq(kv('页'),3), eq(relic(kv('遗物')),1)]
    routes = {
        '获取途径': ([phase(0)], [put('记录页',0), put('弹窗',3), call('说明与记录',6)]),
        '查看关卡': ([phase(3),eq(kv('说明类别'),6)], [vis('说明层', False), put('弹窗',0),
                 put('开启',0), vis('军藏宝库', False), link]),
        '遗物赏鉴': ([phase(0), *detail()], showcase('英魂遗物赏鉴')),
        '遗获返回': ([phase(5)], leave()),
        '遗获携带': ([phase(5), *detail()], [*leave(),call('管理携带',0)]),
    }
    require(Counter(routes.keys())==Counter(v.events), '按钮与路由不符')
    body = doc['action'][0]['args_list'][1]['args_list']
    require(len(body)==3 and body[-1]['args_list'][2]==I(0),'交互锁变化')
    for i, key in enumerate(v.events, 82):
        number = v.BASEID+300+i
        require(str(number) not in subs, number)
        child = copy.deepcopy(template)
        child.update(trigger_name='军藏_'+key, trigger_id=number)
        child['event'][0]['args_list'][0] = lit(100067,v.ui_nodes[key]['event_list'][0]['name'])
        child['action'][0]['args_list'][0]['args_list'][1] = I(i)
        v.renumber(child, v.Nodes(number))
        subs[str(number)] = child
        tr['action'][0]['args_list'][1]['args_list'].append(number)
        conditions, actions = routes[key]
        body.insert(-1, iff(eq(ref('INTEGER','按钮编号'),i), [iff(conditions,actions)]))


def build():
    v.ui_nodes = {}
    v.events = []
    v.tables = {p.stem:load(p) for p in (M/'tables').glob('军藏_*.json')}
    v.icons = load(v.PACKAGE/'y3-icons.json')
    paths = [FD/('军藏_'+name+'.json') for name in FUNC]
    out = {p:load(p) for p in [UI,TR,*paths]}
    for p, d in out.items():
        require(v.encode(d)==p.read_bytes(), p)
    keys = layout(out[UI])
    for key, node in v.ui_nodes.items():
        w,h = node['size']['items']
        x,y = node['pos_data']['items'][:2]
        require(w/2<=x<=1920-w/2 and h/2<=y<=1080-h/2,key)
    for p, patch in zip(paths, [help_pages, result_banners, relic_detail, acquire, None, None]):
        d = out[p]
        feedback.context(d)
        v.n.serial += 30000
        if patch:
            patch(d)
        elif p==paths[-1]:
            bind(out[TR],d)
        else:
            d['action'][1]['args_list'][1]['args_list'].append(vis('遗获层',False))
        for a in walk(d):
            if a.get('arg_type')==100070 and a.get('sub_type')==1:
                require(keys[a['args_list'][0]]==1,p)
    for p in [TR,*paths]:
        ids = [o['element_id'] for o in walk(out[p]) if 'element_id' in o]
        require(len(ids)==len(set(ids)),p)
    print(len(v.ui_nodes),'controls,',len(v.events),'events')
    return out


if __name__=='__main__':
    j.publish('--install' in sys.argv, build, DEST)
