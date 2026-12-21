"""Check real reward lists, embedded modifier ECA, and original progression compatibility."""
import unittest
from test_y3_military_vault import candidate,read,tables,v
from test_y3_vault_integration import Battle,dispatch,modifier_actions,reward_name,rows,u

class NativeRewards(unittest.TestCase):
    def test_retired_table_stays_offline(self):
        from y3_vault_install import TARGET, plan, runtime_tables
        raw={p.stem:read(p) for p in TARGET.glob('军藏_*.json')}
        active=runtime_tables(v.P,raw)
        self.assertEqual(set(raw)-set(active),{u.LEGACY})
        self.assertFalse(plan(v.P,{u.LEGACY:raw[u.LEGACY]}))
        for m in (v.M,u.ENTRY):
            self.assertFalse(u.table(m,u.LEGACY).exists())
            tree=str(read(m/'editor/tableeditorgroupinfo.json'))
            self.assertNotIn(raw[u.LEGACY]['tid'],tree)
            self.assertNotIn(u.LEGACY,tree)
            for k in active:
                self.assertTrue(u.table(m,k).is_file())
                self.assertIn(raw[k]['tid'],tree)

    def test_both_maps_and_preview_columns(self):
        for name in [u.NORMAL,u.STARS]:
            doc=read(candidate(u.table(v.M,name)))
            self.assertEqual(doc,read(candidate(u.table(u.ENTRY,name))))
            h,k,*data=doc['table_data']['data']
            self.assertTrue(all(len(row)==len(h)==len(k) for row in data))
            for row in data[15:]:
                self.assertFalse(any(u.MOD<key<=u.TOKEN for key in row if type(key)==int))
        old=read(v.WORK.parents[1]/'deliverables/军藏宝库-v01/tables/军藏_通关发券.json')['tid']
        for path in [u.EVENT,u.AWARD]:
            self.assertNotIn(old,str(read(candidate(path))))
        self.assertNotIn(v.CREDIT,str(read(candidate(u.AWARD))))
    def test_objects(self):
        folders=read(candidate(u.FOLDER))
        folder=u.one(x['items'][2]for x in folders['f']if x['items'][3]=='军藏券')
        idx=read(candidate(u.INDEX))
        ids=set()
        for key in range(u.MOD+1,u.TOKEN+1):
            obj=read(candidate(u.prop(key)))
            self.assertEqual([obj['_ref_'],obj['key'],int(obj['uid'])],[key]*3)
            self.assertEqual(folders['d'][str(key)]['items'][0],folder)
            self.assertEqual(idx[str(obj['name'])]['item_key'],key)
            self.assertEqual(reward_name(key),'遗物券×1' if key==u.TOKEN else '寻宝券×'+str(key-u.MOD))
            doc=read(candidate(u.script(key)))
            self.assertFalse(ids.intersection(doc['trigger_dict']))
            ids.update(doc['trigger_dict'])
            self.assertEqual(set(doc['trigger_dict']),set(doc['local_variable']))
            acts=modifier_actions(key)
            self.assertEqual(acts[-1]['action_type'],'REMOVE_BUFF_INS')
            m=Battle();m.run(acts,{})
            self.assertEqual((m.get(1),m.get(2)),(0,1) if key==u.TOKEN else (key-u.MOD,0))
    def test_old_loot_survives_all_first_clears(self):
        ordinary,stars=[read(candidate(u.table(v.M,k)))['table_data']['data'] for k in [u.NORMAL,u.STARS]]
        for n in range(1,16):
            m=Battle();m.stage(n);m.stage(n,True,1,True)
            legacy=[item for item in ordinary[n+1][7:10]+ordinary[n+1][11:13]+stars[n+1][3:12] if item]
            self.assertEqual([item for item in m.loot if not u.MOD<item<=u.TOKEN],legacy)
            if n==1:
                self.assertEqual((len(legacy),len(m.loot),m.loot.count(u.TOKEN)),(10,14,2))
                self.assertGreaterEqual(dispatch['var_data'][1]['奖励效果数组'],14)
    def test_first_without_star_flag(self):
        for row in rows('通关发券')[8:]:
            n,_,_,base,first,gold,_,_=map(int,row)
            m=Battle();m.stage(n);m.claim_rewards(n,0)
            self.assertEqual((m.get(1),m.get(2)),(base+first,gold))
            m.call('结算发券',n,1,1,0)
            self.assertEqual(m.get(n,'待领'),0)
    def test_old_save_and_duplicate_after_rejoin(self):
        m=Battle();m.put(1,10);m.put(2,6);m.stage(1,False,2,True)
        m.stage(1,True,2,True)
        self.assertEqual((m.get(1),m.get(2)),(12,6))
        again=Battle();again.save=m.save.copy();again.role=m.role.copy()
        again.stage(1,True,2,True)
        self.assertEqual((again.get(1),again.get(2)),(12,6))
    def test_milestone_on_first(self):
        m=Battle();m.put(5,2);m.stage(11);m.stage(11,True,1)
        self.assertEqual((m.get(2),m.get(5)),(2,0))
        self.assertEqual(m.loot.count(u.TOKEN),2)
        m.stage(11,True,2)
        self.assertEqual((m.get(2),m.get(5)),(2,0))
    def test_high_disabled_normal_still_consumed(self):
        rule=tables[read(v.M/'tables/军藏_规则.json')['tid']]['高难每券胜场']
        prev=rule['数值']
        try:
            rule['数值']='0'
            m=Battle();m.stage(11);m.stage(11,True,1)
            self.assertEqual((m.get(2),m.get(5),m.get(11,'待领')),(1,0,0))
            before=m.get(1);m.stage(11,True,2)
            self.assertEqual(m.get(1),before)
        finally:rule['数值']=prev
    def test_no_pending_or_outside_chapter(self):
        for row in (1,15,16,51):
            m=Battle();m.claim_rewards(row,0)
            self.assertFalse(any(u.MOD<item<=u.TOKEN for item in m.loot))
            self.assertFalse(m.save)
