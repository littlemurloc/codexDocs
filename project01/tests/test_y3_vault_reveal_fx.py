"""Registry and per-grade ECA checks. These do not emulate Y3 rendering."""
import unittest
from test_y3_military_vault import VM,read,candidate,timelines,v
import y3_vault_reveal_fx as fx

@unittest.skipUnless(fx.ANIM in timelines(),'requires reveal upgrade')
class Reveal(unittest.TestCase):
    def test_board_and_registry(self):
        board=read(candidate(v.UI))
        timeline=timelines()[fx.ANIM]
        self.assertEqual(board['ui_anims'].count(fx.ANIM),1)
        self.assertEqual(board['anim_data'][fx.ANIM],timeline)
        self.assertEqual(timeline['group'],board['uid'])
        self.assertFalse(timeline['lp'])
        root,=[a for a in v.walk(board)if a.get('uid')==v.uid('演出层')]
        self.assertEqual(root['children'][-1]['uid'],v.uid('跳过'))
        nodes=[a['uid']for a in v.walk(root)if 'uid'in a]
        for row in timeline['dt']:
            self.assertEqual(nodes.count(row['name']),1)
            self.assertNotIn(row['name'],[v.uid('演出层'),v.uid('跳过')])
            for track in row['dt']:
                self.assertIn('0',track['dt'])
                self.assertLessEqual(max(map(int,track['dt'])),timeline['max_frame'])
    def test_five_grades_and_skip(self):
        m=VM();m.hold=True;m.save[9,1,'奖励领取状态']=1;m.put(1,10)
        m.click('入口');m.click('单抽');m.click('跳过');m.click('返回')
        before=m.save.copy()
        for tier in [5,1,2,3,4]:
            m.kv['军藏_最高档']=tier
            m.sequences.clear();m.timelines.clear();m.call('展示结果',1,10,0)
            self.assertEqual(m.timelines,[fx.ANIM])
            self.assertEqual(m.ui[v.uid('品阶光轮'),'SET_UI_COMP_SEQUENCE'],fx.GRADES[tier-1])
            self.assertEqual(m.ui[v.uid('金焰轮'),'SET_UI_COMP_VISIBLE'],tier==5)
            self.assertEqual(len(m.sequences),9 if tier==5 else 8)
            self.assertTrue(all(not repeat and seconds>0 for _,repeat,seconds in m.sequences))
            m.click('跳过');m.click('返回')
        m.flush()
        self.assertEqual(m.save,before)
        self.assertEqual(m.kv['军藏_弹窗'],0)
        self.assertFalse(m.ui[v.uid('演出层'),'SET_UI_COMP_VISIBLE'])
