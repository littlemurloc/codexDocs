"""Map3 vault display and high-difficulty transition tests, using only memory saves."""
import unittest,copy
import hashlib
import json
from test_y3_military_vault import candidate,read,v,VM,tables
from test_y3_vault_stage_rewards import Game
import y3_vault_feedback as patch

def start():
    m=VM();m.put(1,30);m.put(2,10);m.put(6,2);m.click('入口')
    return m
def text(m,name):return m.ui[v.uid(name),'SET_UI_COMP_TEXT']
def visible(m,name):return m.ui[v.uid(name),'SET_UI_COMP_VISIBLE']
def maxed(m):
    cap={row[0]:int(row[1])for row in read(v.M/'tables/军藏_品质兑换.json')['table_data']['data'][2:]}
    for i,r in enumerate(read(v.M/'tables/军藏_藏品.json')['table_data']['data'][2:],1):
        m.put(i,cap[r[3]],'藏品')
    m.call('汇总属性')
def formatted(x,i):return f'{x/100:.2f}' if i==2 else f'{x/1000:.3f}%'
class Feedback(unittest.TestCase):
    def test_real_delta(self):
        m=start()
        for mode in ('单抽','十连','单抽'):
            before=[m.get(31+j)for j in range(4)]
            m.click(mode)
            for j,x in enumerate(before):
                new=m.get(j+31)
                self.assertEqual(text(m,'收获前后'+str(j)),formatted(x,j)+' → '+formatted(new,j))
                self.assertEqual(text(m,'收获提升'+str(j)),'+'+formatted(new-x,j) if x!=new else '无变化')
            m.click('返回')
        self.assertEqual(m.get(1),18)
    def test_full_and_partial_cap(self):
        m=start();maxed(m);m.click('十连')
        self.assertTrue(all(text(m,'收获提升'+str(j))=='已封顶' for j in range(4)))
        m.click('返回');m.click('切页2')
        old=m.save.copy()
        m.click('加成')
        self.assertEqual([text(m,'累计值'+str(i))for i in range(4)],['8.780%','6.760%','2.02','4.630%'])
        self.assertEqual([text(m,'生效值'+str(i))for i in range(4)],['8.000%','6.000%','2.00','4.000%'])
        self.assertEqual(text(m,'收藏种数'),'藏品已收集  36 / 36')
        self.assertTrue(all(text(m,'进度值'+str(i))=='已封顶' for i in range(4)))
        self.assertEqual(m.save,old)
    def test_display_only(self):
        m=start();m.click('切页2');m.click('加成')
        self.assertTrue(visible(m,'收藏面板'))
        self.assertFalse(visible(m,'收藏进度0'))
        m.click('知道');m.click('切页1');m.click('概率')
        self.assertFalse(visible(m,'收藏面板'))
        self.assertTrue(visible(m,'开箱概率面板'))
        m.click('知道');m.click('节点')
        self.assertFalse(visible(m,'开箱概率面板'))
        self.assertIn('单池',text(m,'说明标题'))
        m.click('知道');m.click('记录')
        self.assertIn('记录',text(m,'说明标题'))
        self.assertFalse(m.debits)
    def test_probabilities(self):
        m=start();m.put(11,100)
        for i,ssr,ur in ((1,'3.00%','0.00%'),(2,'5.00%','0.00%'),(3,'7.00%','1.00%')):
            m.click('选池'+str(i));m.click('概率')
            self.assertEqual((text(m,'开箱SSR率'),text(m,'开箱UR率')),(ssr,ur))
            if i==3:self.assertIn('12.50%',text(m,'开箱规则0'))
            m.click('知道')
        cfg=tables[read(v.M/'tables/军藏_宝箱池.json')['tid']]['3']
        old=cfg['SSR']
        try:
            cfg['SSR']='650';m.click('概率')
            self.assertEqual(text(m,'开箱SSR率'),'6.50%')
        finally:cfg['SSR']=old
    def test_spirit_empty_groups(self):
        m=start()
        for i,r in enumerate(read(v.M/'tables/军藏_遗物.json')['table_data']['data'][2:],1):
            if r[2]=='R':m.put(i,1,'遗物')
        m.click('切页3');m.click('遗概率')
        self.assertEqual([text(m,'英魂'+g+'率')for g in ['R','SR','SSR','UR']],['0.00%','62.22%','28.89%','8.89%'])
        m.click('知道');m.click('切页1')
        for i in range(1,41):m.put(i,1,'遗物')
        m.click('切页3');m.click('遗概率')
        self.assertIn('已全部收集',text(m,'英魂规则0'))
        self.assertEqual(m.get(2),10)
        self.assertFalse(m.debits)
    def test_three_win_legacy(self):
        self.assertEqual(read(candidate(patch.RULE)),read(candidate(patch.OTHER)))
        for initial in (0,1,2,3):
            m=Game();m.put(5,initial)
            m.select(15)
            self.assertEqual(m.get(5),initial)
            self.assertIn('×10',m.text('军藏常规'))
            for count,n in enumerate([15,11,12,14,13,11],1):
                m.stage(n,False,2,True);m.stage(n,True,2,True);m.stage(n,True,2,True)
                self.assertEqual((m.get(2),m.get(5)),divmod(initial+count,3))
    def test_whole_chapter(self):
        m=Game()
        for n in range(1,16):
            m.stage(n);m.stage(n,True,1,n<=8)
        self.assertEqual((m.get(1),m.get(2),m.get(5)),(134,24,2))
        for n in range(46):
            m.stage(11,False,2,True);m.stage(11,True,2,True)
        self.assertEqual((m.get(1),m.get(2),m.get(5)),(502,40,0))
    def test_existing_transaction_unchanged(self):
        # Canonical action tree from the reviewed feedback-v3 release, including
        # its display nodes. Y3 adds this one annotation on editor save.
        actions=read(candidate(patch.CHEST))['action']
        for node in v.walk(actions):
            if node.get('action_type')=='IF_THEN_ELSE' and node.get('fake_op')==[2]:
                del node['fake_op']
        raw=json.dumps(actions,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         '7afc3a5465d4260bc5495f0c6f5227f7b8df81d6eac30a958ae9e89a77260734')
