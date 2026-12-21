"""Exercise the installed or staged Y3 nodes, including callbacks that arrive after skip."""
import unittest
from test_y3_military_vault import VM,events,tables,v

@unittest.skipUnless('跳过' in events,'requires Jade v2 map3')
class Jade(unittest.TestCase):
    def setUp(self):
        self.m=m=VM()
        m.save[9,1,'奖励领取状态']=1
        m.put(1,100);m.put(2,3);m.put(3,39383)
        m.click('入口')
    def ui(self,k,op='TEXT'):
        return self.m.ui[v.uid(k),'SET_UI_COMP_'+op]
    def visible(self,k):return self.ui(k,'VISIBLE')
    def test_skip_old_timer_and_no_repay(self):
        m=self.m;m.hold=True;m.click('十连')
        self.assertTrue(self.visible('演出层'))
        self.assertEqual(m.kv['军藏_弹窗'],4)
        old=m.timers;m.timers=[]
        before=m.save.copy()
        for k in ('十连','切页2','单抽','返回','前往图鉴','确定','跳过','跳过'):m.click(k)
        self.assertEqual(m.save,before)
        self.assertTrue(self.visible('结果层'))
        self.assertFalse(self.visible('演出层'))
        m.click('返回');m.click('单抽')
        now=m.timers;m.timers=old;m.flush()
        self.assertTrue(self.visible('演出层'))
        self.assertFalse(self.visible('亮相'))
        self.assertFalse(self.visible('结果层'))
        m.timers=now;m.flush()
        self.assertTrue(self.visible('结果层'))
        self.assertTrue(self.visible('单件'))
        self.assertEqual((m.get(1),m.get(11)),(89,11))
        self.assertFalse(self.visible('结果1'))
    def test_new_and_focus(self):
        m=self.m;m.click('单抽')
        self.assertTrue(self.visible('图鉴红点'))
        self.assertTrue(self.visible('首获单'))
        self.assertEqual(self.ui('亮相名'),self.ui('所得名单'))
        m.click('前往图鉴')
        self.assertEqual(m.kv['军藏_藏品'],m.kv['军藏_掉落1'])
        self.assertFalse(self.visible('图鉴红点'))
        self.assertEqual(self.ui('名称'),self.ui('亮相名'))
        self.assertIn('1 / 12',self.ui('收集进度'))
    def test_highest_order_and_points(self):
        m=self.m
        for i in range(1,13):m.put(i,8,'藏品')
        m.put(21,29);m.click('十连')
        drops=[m.kv['军藏_掉落'+str(i)] for i in range(1,11)]
        items=v.load(v.M/'tables/军藏_藏品.json')['table_data']['data'][2:]
        ranks=['N','R','SR','SSR','UR']
        grades=[ranks.index(items[i-1][3])for i in drops]
        self.assertEqual(m.kv['军藏_高亮序号'],grades.index(max(grades))+1)
        self.assertEqual(self.ui('亮相名'),items[drops[0]-1][1])
        points=0
        for j,g in enumerate(grades,1):
            fold=[3,6,12,30,80][g];points+=fold
            self.assertEqual(self.ui('折算'+str(j)),f'折算 +{fold} 积分')
            self.assertFalse(self.visible('首获'+str(j)))
        self.assertIn('累计节点 +50',self.ui('积分明细'))
        self.assertIn('满级折算 +'+str(points),self.ui('积分明细'))
        self.assertEqual(m.get(3)-39383,150+points)
    def test_real_preview_and_caps(self):
        m=self.m;m.put(5,5,'藏品');m.click('切页2');m.click('格5')
        self.assertIn('0.060%',self.ui('收益'));self.assertIn('0.02',self.ui('收益'))
        m.click('兑换')
        self.assertIn('39383 → 39293',self.ui('确认信息'))
        self.assertEqual(self.ui('确认明细'),self.ui('收益'))
        m.click('取消');m.put(31,7998);m.put(33,200);m.click('格5')
        self.assertIn('0.002%',self.ui('收益'));self.assertNotIn('护甲',self.ui('收益'))
        m.put(31,8000);m.click('格5');m.click('兑换')
        self.assertIn('封顶',self.ui('确认明细'))
        m.click('确定');m.click('确定')
        self.assertEqual((m.get(3),m.get(5,'藏品')),(39293,6))
        self.assertFalse(self.ui('兑换','ENABLE'))
        self.assertTrue(self.visible('满级5'))
    def test_lock_progress_and_ur(self):
        m=self.m;m.put(11,71);m.put(12,70);m.put(13,61);m.put(21,12);m.put(4,1);m.click('选池1')
        self.assertIn('18 次',self.ui('保底'));self.assertEqual(self.ui('保底值'),'12 / 30')
        self.assertIn('202',self.ui('累计'));self.assertIn('71 / 100',self.ui('本池累计'))
        m.click('选池3');self.assertIn('或以上',self.ui('保底'))
        m.click('切页2');m.click('格12')
        self.assertEqual(self.ui('收益').count('+'),4)
        self.assertEqual(self.ui('收益').count('\n'),1)
    def test_slots(self):
        m=self.m
        for j in range(1,41):m.put(j,1,'遗物')
        for i,k in enumerate([11,29,19],1):m.put(i,k,'携带')
        m.click('切页3');m.click('遗选2')
        self.assertIn('将替换第 1 槽',self.ui('遗物持有'))
        self.assertFalse(self.ui('寻访','ENABLE'));self.assertEqual(self.ui('寻访字'),'已集齐')
        self.assertTrue(self.visible('遗态11'));self.assertFalse(self.visible('遗态2'))
        m.click('携带');m.click('取消');self.assertEqual(m.get(1,'携带'),11)
        m.click('携带');m.click('确定')
        self.assertEqual(self.ui('编号2'),'1')
        self.assertFalse(self.visible('遗态11'))
        self.assertEqual(self.ui('携带文本'),'卸下')
    def test_failed_payment(self):
        m=self.m;m.put(1,0);m.click('十连')
        self.assertFalse(self.visible('演出层'))
        self.assertEqual(m.kv['军藏_弹窗'],0)
        self.assertEqual(m.get(11),0)
        self.assertFalse(m.timers)
