"""Run the real difficulty-preview actions and settlement function, with simulated save data."""
import unittest
from test_y3_military_vault import read,candidate,v
from test_y3_vault_integration import Battle,rows
import y3_vault_stage_rewards as r

subs=read(candidate(r.EVENT))['sub_trigger']
preview=r.actions(subs[r.CLICK]['action'][1])[-2:]
class Game(Battle):
    def select(self,n,ch='1'):
        self.run(preview,{'跳转的关卡':ch,'所选关卡难度编号':str(n)})
        return self.ui[v.uid(r.PANEL),'SET_UI_COMP_VISIBLE']
    def text(self,key):return self.ui[v.uid(key),'SET_UI_COMP_TEXT']
    def receipt(self):return self.ui[r.REPORT,'SET_UI_COMP_TEXT']

class RewardTests(unittest.TestCase):
    def test_preview_all_and_clear(self):
        m=Game()
        for row in rows('通关发券'):
            n,_,_,base,first,gold,stars,high=map(int,row)
            self.assertTrue(m.select(n))
            self.assertEqual(m.text('军藏常规'),f'每次通关 寻宝券×{base}')
            self.assertIn(f'寻宝券×{first}  遗物券×{gold}',m.text('军藏首通'))
            self.assertIn('首次三星' if stars else '高难 0 / 3' if high else '无三星券',m.text('军藏附加'))
        for n,ch in [(0,'1'),(16,'1'),(20,'1'),(2,'2'),(1,'5')]:
            self.assertFalse(m.select(n,ch))
        self.assertFalse(m.debits);self.assertFalse(m.save)
        f=read(candidate(r.REFRESH))
        self.assertEqual(f['action'][0]['args_list'][2]['args_list'],[v.uid(r.PANEL)])
    def test_first_cleared_and_later_three(self):
        m=Game();m.save[9,3,'奖励领取状态']=1;m.select(3)
        self.assertIn('待领取',m.text('军藏首通'))
        m.save[9,3,'奖励领取状态']=2;m.select(3)
        self.assertIn('已领取',m.text('军藏首通'))
        self.assertIn('×1',m.text('军藏附加'))
        m.stage(3,False,2);m.stage(3,True,2,True)
        self.assertEqual((m.get(1),m.get(2)),(4,1))
        m.select(3);self.assertIn('已领取',m.text('军藏附加'))
    def test_claim_and_repeated_callback(self):
        m=Game();m.stage(1)
        self.assertNotIn((r.REPORT,'SET_UI_COMP_TEXT'),m.ui)
        m.stage(1,True,1,True)
        self.assertEqual((m.get(1),m.get(2)),(10,2))
        self.assertIn('寻宝券 +10',m.receipt());self.assertIn('遗物券 +2',m.receipt())
        m.ui.clear()
        m.stage(1,True,2,True)
        self.assertEqual((m.get(1),m.get(2),m.get(1,'待领')),(10,2,0))
        self.assertNotIn((r.REPORT,'SET_UI_COMP_TEXT'),m.ui)
    def test_cross_difficulty_receipt(self):
        m=Game()
        for i,n in enumerate((11,15,13,12,14)):
            m.select(n)
            self.assertIn(f'{i%3} / 3',m.text('军藏附加'))
            if i==2:self.assertIn('本次通关额外获得',m.text('军藏附加'))
            m.stage(n,False,2);m.stage(n,True,2,False)
            self.assertEqual('遗物券 +1' in m.receipt(),i==2)
        self.assertEqual((m.get(2),m.get(5)),(1,2))
