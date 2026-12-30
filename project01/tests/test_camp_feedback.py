"""Check camp feedback against the candidate before release and the installed map after it."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import y3_camp_feedback as c
from y3_camp_feedback import r, e


@unittest.skipUnless(c.RECEIPT.exists() and (r.PROJECT/c.UI).exists(), 'requires Y3 camp project')
class CampFeedback(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        installed = (r.PROJECT/c.FUNC).is_file()
        cls.root = r.PROJECT if installed else c.STAGE
        cls.old = c.BACKUP if installed else r.PROJECT

    def test_icons(self):
        rows = r.load(r.PROJECT/c.ROWS)['table_data']['data'][7:]
        self.assertEqual(len(rows),15)
        for i,kind,_,_,key,*rest in rows:
            self.assertEqual(kind,'子')
            obj = r.load(self.old/c.item(key))
            obj['icon'] = {'attack_phy':134253572,'hp_max':134242906}[rest[-1]]
            self.assertEqual(obj,r.load(self.root/c.item(key)),i)

    def test_dispatch(self):
        fn = r.load(self.root/c.FUNC)
        self.assertEqual(fn['func_id'],c.FID)
        self.assertIn(c.NAME+'.json',r.load(self.root/c.INDEX))
        players = e.ref('PLAYER','执行玩家')
        busy = fn['action'][1]['args_list']
        self.assertEqual(busy[0]['args_list'][0]['args_list'][0],e.kv(players,c.BUSY))
        self.assertEqual(busy[0]['args_list'][0]['args_list'][2],e.integer(0))
        branches = busy[1]['args_list']
        self.assertEqual(len(branches),27)
        for i,branch in enumerate(branches,1):
            cond,yes,no = branch['args_list']
            self.assertEqual(cond['args_list'][0]['args_list'],[
                e.ref('INTEGER','武将行号'),e.lit(100015,'=='),e.integer(i)])
            self.assertFalse(no['args_list'])
            lock,play,timer = yes['args_list']
            key = 134302000+i
            self.assertEqual(lock['args_list'],[players,e.text(c.BUSY),e.integer(1)])
            self.assertEqual(play['action_type'],'PLAY_SOUND_FOR_PLAYER')
            self.assertEqual(play['args_list'],[players,e.lit(100084,key),e.boolean(False)])
            duration = r.load(r.PROJECT/c.BASE/f'editor_table/soundall/{key}.json')['total_time']
            self.assertGreater(timer['args_list'][0]['args_list'][0],duration)
            release, = timer['args_list'][1]['args_list']
            self.assertEqual(release['args_list'],[players,e.text(c.BUSY),e.integer(0)])

    def test_only_accepted_paths(self):
        ui = r.load(self.root/c.UI)
        sub = ui['sub_trigger']
        calls = [a for a in e.walk(ui) if a.get('sub_type')==c.FID]
        self.assertEqual(len(calls),4)
        for trigger in ('1415479820','1549697549'):
            entry = sub[trigger]
            success = entry['action'][1]['args_list'][1]['args_list']
            save,serial,timer = success[-3:]
            self.assertEqual(save['args_list'][1]['sub_type'],'TRIGGER_PLAYER')
            self.assertEqual(serial['args_list'][1],e.kv(e.ref('PLAYER','原声玩家'),c.SERIAL))
            branch, = timer['args_list'][1]['args_list']
            conditions,yes,no = branch['args_list']
            self.assertEqual([t['args_list'][2] for t in conditions['args_list']],
                             [e.ref('INTEGER','原声序号'),e.integer(1)])
            call, = yes['args_list']
            self.assertEqual(call['args_list'][0]['sub_type'],c.FID)
            self.assertEqual(call['args_list'][0]['args_list'][1],e.ref('INTEGER','亮相行号'))
            del success[-3:]
            types, lengths, order = entry['var_data']
            for name,kind in [('原声序号','INTEGER'),('原声玩家','PLAYER')]:
                self.assertEqual(order.pop(),name)
                lengths.pop(name)
                types[kind].pop(name)
                if not types[kind]:
                    del types[kind]
        detail = sub['1868464650']['action']
        self.assertEqual(detail.pop()['args_list'][0]['args_list'],detail[0]['args_list'][0]['args_list'])
        grid = sub['117711631']['action'][0]['args_list'][1]['args_list']
        lookup = grid.pop(1)['args_list'][0]['args_list'][1]
        self.assertEqual(lookup['call_rt_index'],0)
        self.assertEqual(lookup['sub_type'],grid[0]['args_list'][1]['sub_type'])
        original = r.load(self.old/c.UI)
        if self.root == c.STAGE or r.fingerprint(self.root/c.UI) == r.load(c.RECEIPT)['after'][c.UI]:
            self.assertEqual(ui, original)
            return
        # Later camp changes also live in this file. Compare the four affected handlers
        # after stripping the editor's default metadata, retaining every required argument.
        def normalized(node):
            if isinstance(node,list):
                return [normalized(x) for x in node]
            if isinstance(node,dict):
                defaults = {'op_arg':[], 'op_arg_enable':[], 'fake_op':[2]}
                return {k:normalized(v) for k,v in node.items() if k not in defaults or v != defaults[k]}
            return node
        for key in ('1415479820','1549697549','1868464650','117711631'):
            self.assertEqual(normalized(sub[key]),normalized(original['sub_trigger'][key]),key)


if __name__=='__main__':
    unittest.main()
