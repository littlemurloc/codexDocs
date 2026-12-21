"""Replay native map3 events for the fourth-phase military vault presentation."""
import unittest
from unittest.mock import patch

from test_y3_military_vault import VM, events, functions, read, v


@unittest.skipUnless('获取途径' in events, 'requires vault ceremony v4')
class Ceremony(unittest.TestCase):
    def setUp(self):
        self.m = m = VM()
        m.put(6, 2)
        m.put(1, 200)
        m.put(2, 45)
        m.put(3, 555)
        m.click('入口')

    def ui(self, k, op='TEXT'):
        return self.m.ui[v.uid(k), 'SET_UI_COMP_'+op]

    def shown(self, k):
        return self.ui(k, 'VISIBLE')

    def test_global_gate_is_not_a_medal(self):
        m = self.m
        m.put(11, 29)
        m.click('单抽')
        self.assertIn('战功', self.ui('解锁文字'))
        self.assertTrue(self.shown('解锁喜报'))
        m.click('返回')
        m.put(12, 69)
        m.click('选池2')
        m.click('十连')
        self.assertIn('镇军', self.ui('解锁文字'))
        self.assertTrue(self.shown('解锁喜报'))
        self.assertFalse(self.shown('百抽喜报'))
        self.assertEqual(m.get(12), 79)

    def test_skip_preserves_both_then_resets(self):
        m = self.m
        m.put(11, 99)
        m.hold = True
        m.click('十连')
        m.click('跳过')
        m.flush()
        self.assertTrue(self.shown('结果层'))
        self.assertTrue(self.shown('解锁喜报'))
        self.assertIn('镇军', self.ui('解锁文字'))
        self.assertTrue(self.shown('百抽喜报'))
        self.assertIn('粮秣充盈', self.ui('徽记文字'))
        self.assertEqual(m.get(3), 555+100+250)
        m.click('返回')
        m.hold = False
        m.click('单抽')
        self.assertFalse(self.shown('解锁喜报'))
        self.assertFalse(self.shown('百抽喜报'))
        self.assertEqual(m.get(3), 555+100+250+10)

    def test_old_archive_and_medals(self):
        m = self.m
        m.put(11, 100)
        m.put(12, 99)
        m.put(13, 99)
        for i, name in enumerate(('战功赫赫','威震三军'), 2):
            m.click('选池'+str(i))
            before = m.save.copy()
            m.click('节点')
            self.assertTrue(self.shown('徽记页'))
            self.assertTrue(self.shown('已获章1'))
            self.assertTrue(self.shown('未获章'+str(i)))
            self.assertIn('99 / 100', self.ui('徽记进度'+str(i)))
            self.assertIn('还差 1 抽', self.ui('节点态3'))
            self.assertEqual(m.save, before)
            m.click('知道')
            m.click('单抽')
            self.assertIn(name, self.ui('徽记文字'))
            self.assertTrue(self.shown('百抽喜报'))
            self.assertFalse(self.shown('解锁喜报'))
            m.click('返回')
            m.click('节点')
            self.assertTrue(self.shown('已获章'+str(i)))
            self.assertFalse(self.shown('未获章'+str(i)))
            m.click('知道')
            m.click('记录')
            self.assertFalse(self.shown('徽记页'))
            m.click('知道')

    def test_relic_commit_and_slot_confirm(self):
        m = self.m
        m.click('切页3')
        m.click('遗物赏鉴')
        self.assertEqual(m.kv['军藏_弹窗'], 0)
        m.click('寻访')
        self.assertTrue(self.shown('遗获层'))
        first = m.kv['军藏_遗物']
        self.assertEqual(self.ui('遗获名'), self.ui('遗物名称'))
        self.assertEqual(self.ui('遗获图','IMAGE_NEW'), self.ui('遗物特写','IMAGE_NEW'))
        self.assertEqual(m.get(first, '遗物'), 1)
        self.assertEqual(m.get(1, '携带'), 0)
        before = m.save.copy()
        for key in ('获取途径','寻访','切页1','确定','遗物赏鉴','查看关卡'):
            m.click(key)
        self.assertEqual(m.save, before)
        self.assertEqual(m.kv['军藏_页'], 3)
        m.click('遗获携带')
        self.assertEqual(m.get(1, '携带'), first)
        m.click('寻访')
        second = m.kv['军藏_遗物']
        self.assertIn('替换', self.ui('遗获操作'))
        m.click('遗获携带')
        self.assertEqual(m.kv['军藏_弹窗'], 1)
        self.assertEqual(m.get(1, '携带'), first)
        m.click('取消')
        self.assertEqual(m.get(1, '携带'), first)
        m.click('遗物赏鉴')
        m.click('遗获携带')
        m.click('确定')
        self.assertEqual(m.get(1, '携带'), second)
        self.assertEqual(m.get(2), 43)

    def test_last_relic_and_free_view(self):
        m = self.m
        for i in range(1, 40):
            m.put(i, 1, '遗物')
        m.click('切页3')
        m.click('寻访')
        self.assertIn('40 / 40', self.ui('遗获进度'))
        self.assertIn('新获', self.ui('遗获标题'))
        before = m.save.copy()
        m.click('遗获返回')
        m.click('寻访')
        self.assertFalse(self.shown('遗获层'))
        for i in range(1, 41):
            m.click('遗选'+str(i))
            m.click('遗物赏鉴')
            self.assertIn('赏鉴', self.ui('遗获标题'))
            self.assertEqual(self.ui('遗获图','IMAGE_NEW'), self.ui('遗物特写','IMAGE_NEW'))
            self.assertEqual(self.ui('遗获名'), self.ui('遗物名称'))
            m.click('遗获返回')
        self.assertEqual(m.save, before)

    def test_no_balance(self):
        m = self.m
        m.put(2, 0)
        m.click('切页3')
        m.click('寻访')
        self.assertFalse(self.shown('遗获层'))
        self.assertEqual(m.kv['军藏_弹窗'], 0)
        self.assertFalse(m.debits)

    def test_guide_all_pages_and_navigation(self):
        m = self.m
        before = m.save.copy()
        for k in ('切页1','切页2','切页3'):
            m.click(k)
            m.click('获取途径')
            self.assertTrue(self.shown('来源页'))
            self.assertIn('3 胜', self.ui('资源补充2'))
            for i in (1,2,3):
                self.assertIn(str(m.get(i)), self.ui('资源余额'+str(i)))
            m.click('知道')
        m.click('遗记录')
        self.assertFalse(self.shown('来源页'))
        m.click('查看关卡')
        self.assertEqual(m.kv['军藏_开启'],1)
        m.click('知道')
        m.click('获取途径')
        nav = read(v.NAV)
        with patch.dict(functions, {nav['func_id']:nav}):
            m.click('查看关卡')
        self.assertEqual(m.ui_events, [(1, '13a75c64-4def-4296-9ad6-b5b6879ed941', '切页1按钮_0')])
        self.assertFalse(self.shown('军藏宝库'))
        self.assertEqual(m.kv['军藏_开启'],0)
        self.assertEqual(m.save,before)
        self.assertFalse(m.debits)
