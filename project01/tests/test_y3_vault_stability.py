"""Offline boundaries of the installed vault. No engine, network or disk save writes."""
import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from test_y3_military_vault import VM, functions, read, v
from test_y3_vault_currency import login
from test_y3_vault_integration import Battle, expected, hero, limits


class Session(VM):
    """Require explicit ownership on every exercised player-scoped operation.

    The client is deliberately different from the remote event's player.
    Each client has its own ephemeral cache. Save dictionaries survive a reload.
    """
    def __init__(self, player, saved=None):
        super().__init__()
        self.player = player
        if saved is not None:
            self.save = copy.deepcopy(saved)
        else:
            self.put(6, 2)
            self.put(1, 60 + player)
            self.put(2, 8 + player)
            self.put(3, 1000 * player)
        login(self)
        self.click('入口')

    def execute(self, node, local):
        kind = node.get('action_type', node.get('sub_type'))
        if kind in ('TRIGGER_PLAYER', 'PICKED_PLAYER'):
            return self.player
        args = node['args_list']
        if (node.get('enable',True) and args and isinstance(args[0],dict)
                and args[0].get('arg_type') == 100025):
            owner = self.execute(args[0], local)
            if owner != self.player:
                raise AssertionError((kind, owner, self.player))
        return super().execute(node,local)

    def invoke(self, fn, args):
        if fn in functions:
            actual = args[2 if fn==v.PAY else 0]
            if actual != self.player:
                raise AssertionError((fn,actual,self.player))
        return super().invoke(fn,args)

    def ui_value(self, key, operation='TEXT'):
        return self.ui[v.uid(key),'SET_UI_COMP_'+operation]

    def snapshot(self):
        return copy.deepcopy((self.save,self.kv,self.ui,self.role,self.debits))


class Stability(unittest.TestCase):
    def test_upgrade_input_uses_latest_manifest_without_candidates(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            work=root/'releases'
            path=root/'maps/map3/fixture.json'
            path.parent.mkdir(parents=True)
            key=path.relative_to(root).as_posix()
            for stage,raw in [('first',b'{"rev":1}'),('next',b'{"rev":2}')]:
                folder=work/stage
                folder.mkdir(parents=True)
                (folder/'manifest.json').write_text(json.dumps({key:[None,v.sha(raw)]}),encoding='utf-8')
            with patch.object(v,'P',root),patch.object(v,'WORK',work):
                path.write_bytes(b'{"rev":2}')
                self.assertEqual(v.verified_input(path,'next','first'),{'rev':2})
                path.write_bytes(b'{"rev":1}')
                with self.assertRaises(ValueError):
                    v.verified_input(path,'next','first')
                with self.assertRaises(ValueError):
                    v.verified_input(path,'missing')

    def test_player_parameters_and_entry_event_links(self):
        board = read(v.UI)
        trigger = read(v.TR)
        links = [x for x in trigger['sub_trigger'].values() if x['trigger_name'].startswith('军藏_')]
        self.assertEqual(len(links),87)
        self.assertEqual(sum(len(x['event']) for x in links),94)
        callbacks = [e['name'] for x in v.walk(board) if 'uid' in x for e in x.get('event_list',[])]
        registered = trigger['action'][0]['args_list'][1]['args_list']
        names = set()
        for link in links:
            self.assertEqual(registered.count(link['trigger_id']),1)
            for event in link['event']:
                key = event['args_list'][0]['args_list'][0]
                self.assertNotIn(key,names)
                names.add(key)
                self.assertEqual(callbacks.count(key),1,key)
            arg = link['action'][0]['args_list'][0]['args_list'][0]
            self.assertEqual(arg['sub_type'],'TRIGGER_PLAYER')
        for path in v.FD.glob('军藏_*.json'):
            for node in v.walk(read(path)):
                if node.get('arg_type')==100025:
                    self.assertEqual(node['sub_type'],'VARIABLE',path.name)
                    self.assertEqual(node['args_list'][0]['items'][:2],['PLAYER','执行玩家'])

    def test_overlapping_draws_and_remote_relic(self):
        a,b = Session(1),Session(2)
        a.hold=b.hold=True
        a.click('十连')
        frozen=a.snapshot()
        b.click('单抽')
        b.click('跳过')
        b.click('返回')
        b.click('切页3')
        b.click('寻访')
        b.flush()
        self.assertEqual(a.snapshot(),frozen)
        self.assertEqual(b.kv['军藏_弹窗'],5)
        second=b.snapshot()
        a.flush()
        a.click('返回')
        a.click('记录')
        self.assertEqual(second,b.snapshot())
        self.assertEqual((a.get(1),a.get(2),a.get(8),a.get(11)),(51,9,1,10))
        self.assertEqual((b.get(1),b.get(2),b.get(8),b.get(11)),(61,9,2,1))
        self.assertEqual(sum(a.get(i,'遗物') for i in range(1,41)),0)
        self.assertEqual(sum(b.get(i,'遗物') for i in range(1,41)),1)
        self.assertIn('×10',a.ui_value('说明0'))

    def test_reopen_during_animation_uses_only_persisted_values(self):
        m=Session(2)
        m.hold=True
        m.click('十连')
        self.assertEqual(m.kv['军藏_弹窗'],4)
        self.assertTrue(m.timers)
        before=m.save.copy()
        restored=Session(2,before)
        self.assertFalse(restored.timers)
        self.assertFalse(restored.ui_value('演出层','VISIBLE'))
        self.assertEqual(restored.kv['军藏_弹窗'],0)
        restored.click('跳过')
        restored.click('确定')
        restored.click('记录')
        self.assertIn('×10',restored.ui_value('说明0'))
        self.assertEqual(restored.save,before)
        self.assertEqual(restored.debits,[])
        self.assertEqual(restored.get(1),52)
        restored.click('知道')
        restored.click('单抽')
        self.assertEqual((restored.get(1),restored.get(11),restored.get(8)),(51,11,2))

    def test_reopen_discards_confirmation_but_keeps_equipment(self):
        m=Session(2)
        m.click('切页3')
        m.click('寻访')
        first=m.kv['军藏_遗物']
        m.click('遗获携带')
        m.click('寻访')
        m.click('遗获携带')
        self.assertEqual(m.kv['军藏_弹窗'],1)
        self.assertEqual(m.get(1,'携带'),first)
        fresh=Session(2,m.save)
        fresh.click('切页3')
        fresh.click('确定')
        self.assertEqual(fresh.save,m.save)
        fresh.click('切页2')
        fresh.click('格1')
        fresh.click('兑换')
        self.assertEqual(fresh.kv['军藏_弹窗'],1)
        restored=Session(2,fresh.save)
        restored.click('切页2')
        restored.click('确定')
        self.assertFalse(restored.debits)
        self.assertEqual(restored.save,m.save)

    def test_reentrant_payment_and_click_bursts(self):
        for button, amount in [('单抽',1),('十连',10),('寻访',1),('确定',40)]:
            with self.subTest(action=button):
                m=Session(2)
                if button=='寻访':
                    m.click('切页3')
                if button=='确定':
                    m.click('切页2')
                    m.click('格1')
                    m.click('兑换')
                real=m.invoke
                def interrupt(fn,args):
                    if fn==v.PAY:
                        self.assertEqual(m.kv['军藏_忙'],1)
                        m.click(button)
                    return real(fn,args)
                m.invoke=interrupt
                m.hold=True
                for _ in range(20):
                    m.click(button)
                m.flush()
                self.assertEqual(m.kv['军藏_忙'],0)
                self.assertEqual([d[1]for d in m.debits],[amount])
                self.assertEqual(m.get(8),1)

    def test_reload_pending_milestone_and_duplicate_receipt(self):
        m=Battle()
        m.put(5,2)
        login(m)
        m.stage(15,False,2,True)
        self.assertGreater(m.get(15,'待领'),0)
        for _ in range(3):
            saved=m.save.copy()
            m=Battle()
            m.save=saved
            login(m)
            m.stage(15,True,2,True)
            self.assertEqual((m.get(1),m.get(2),m.get(5),m.get(15,'待领')),(10,1,0,0))

    def test_two_battle_snapshots_from_real_collections(self):
        game=Battle()
        earned={}
        for player, counts in [(1,{2:1,4:2,12:3}),(2,{1:5,8:1,14:2,27:2,36:1})]:
            m=Session(player)
            for i, qty in counts.items():
                m.put(i,qty,'藏品')
            m.invoke(v.fid('汇总属性'),[player])
            earned[player]=expected(counts)
            game.players[player]=m.save
        game.start()
        for player in (2,1):
            for i in range(4):
                game.players[player][20,31+i,'进度']=0
            for slot in (1,2):
                unit=f'p{player}-{slot}'
                game.spawn(player,unit)
                game.spawn(player,unit)
                values=[(layer,key,number) for uid,layer,key,number in game.adds if uid==unit]
                # Table fractions become percentage points on ATTR_ALL_RATIO.
                # Armour is an absolute ADD_ATTR bonus, with no percent conversion.
                wanted=[]
                for (key,_,den,_),x in zip(limits,earned[player]):
                    if x:
                        flat=key=='defense_phy'
                        wanted.append(('ATTR_BONUS' if flat else 'ATTR_ALL_RATIO',
                                       key,x*(1 if flat else 100)/int(den)))
                self.assertEqual(values,wanted)
        game.start()
        before=list(game.adds)
        game.spawn(1,'next')
        game.spawn(2,'other')
        self.assertEqual(game.adds,before)

    def test_only_captain_creation_applies_snapshot(self):
        users=set()
        for p in v.D.rglob('*.json'):
            raw=p.read_bytes()
            if '军藏_已赋值'.encode() in raw:
                self.assertEqual(p,v.HERO)
            if p!=v.HERO and hero['func_id'].encode() in raw:
                users.add(p.stem)
        self.assertEqual(users,{'universe04','21_发放直接招募武将'})
