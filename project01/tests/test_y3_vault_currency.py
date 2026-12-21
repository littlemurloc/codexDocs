"""Replay slot-8 migration and public ECA calls using in-memory balances only."""
import unittest
from test_y3_military_vault import VM,candidate,read,v,currency as c,functions

boot=read(candidate(c.BOOT))
steps=c.currency_box(boot)[15:]
def login(m):
    m.role.clear()
    m.run(steps,dict(boot['var_data'][0]['INTEGER']))
def legacy(balances):
    m=VM()
    for i,x in enumerate(balances,1):m.save[20,i,'进度']=x
    m.save[20,1,'藏品']=2
    m.save[8,1,'伙伴材料']=888
    return m
def balances(m):return [m.get(i) for i in (1,2,3)]

class Currency(unittest.TestCase):
    def test_definitions(self):
        camp=read(candidate(c.CAMP))['role_res_types']
        fields,types,initial,*_=read(candidate(c.SLOT))['table_data']['data']
        icons=read(v.PACKAGE/'y3-icons.json')
        for i,(name,key,icon) in v.RESOURCES.items():
            entries=[x['items'][1] for x in camp if x['items'][0]==key]
            self.assertEqual(len(entries),1)
            res=entries[0]
            self.assertEqual((res['name'],res['key'],res['icon_id'],res['default'],res['is_coin']),(name,key,icons['vault_'+icon]['id'],0,True))
            self.assertEqual((fields[12+i],types[12+i],initial[12+i]),(name,'float','0'))
        self.assertEqual((fields[16],types[16],initial[16]),(c.VERSION,'int','0'))
    def test_old_and_zero_defaults(self):
        for default in (False,True):
            m=legacy([854,62,8550])
            orig=m.save.copy()
            if default:
                for k,_,_ in v.RESOURCES.values():m.save[8,1,k]=0
                m.save[8,1,c.VERSION]=0
            login(m);self.assertEqual(balances(m),[854,62,8550])
            self.assertEqual(m.save[8,1,c.VERSION],1)
            after=m.save.copy();login(m);self.assertEqual(m.save,after)
            self.assertEqual({k:m.save[k]for k in orig},orig)
    def test_new_and_partial(self):
        m=legacy([0,0,0]);login(m)
        self.assertEqual(balances(m),[0,0,0])
        m=legacy([854,62,8550]);m.save[8,1,'寻宝券']=844
        login(m);self.assertEqual(balances(m),[844,62,8550])
        self.assertEqual(m.save[8,1,c.VERSION],1)
    def test_zero_no_recredit(self):
        m=legacy([10,1,40]);login(m)
        for i,(_,key,_) in v.RESOURCES.items():
            self.assertTrue(m.invoke(v.PAY,[key,m.get(i),1]))
        self.assertEqual(balances(m),[0,0,0])
        for _ in range(3):
            login(m);self.assertEqual(balances(m),[0,0,0])
        self.assertEqual(m.save[20,3,'进度'],40)
    def test_exact_spend(self):
        m=legacy([11,1,40]);login(m)
        m.put(6,2);m.click('入口')
        m.click('切页2');m.click('格1');m.click('兑换')
        self.assertFalse(m.debits)
        m.click('确定');m.click('确定');m.click('切页1')
        m.click('十连');m.click('返回');m.click('单抽');m.click('返回');m.click('十连')
        m.click('切页3');m.click('寻访');m.click('寻访')
        self.assertEqual(m.debits,[(v.RESOURCES[i][1],amount)for i,amount in [(3,40),(1,10),(1,1),(2,1)]])
        self.assertEqual(balances(m)[:2],[0,0])
        self.assertGreater(m.get(3),0)
        before=m.save.copy();login(m);self.assertEqual(m.save,before)
        self.assertEqual(balances(m)[:2],[0,0])
    def test_denied_debit(self):
        m=legacy([10,1,40]);login(m);m.put(6,2);m.click('入口')
        real=m.invoke
        m.invoke=lambda f,args:False if f==v.PAY else real(f,args)
        before=m.save.copy()
        m.click('十连');m.click('切页3');m.click('寻访')
        m.click('切页2');m.click('格1');m.click('兑换');m.click('确定')
        self.assertEqual(len(m.debits),3)
        self.assertEqual(m.save,before)
    def test_no_live_legacy_currency(self):
        nodes=[x for doc in [*functions.values(),read(candidate(c.cheat.TARGET))] for x in v.walk(doc)]
        for x in nodes:
            if x.get('sub_type') not in ('GET_PLAYER_SAVE_TABLE_VALUE_INTEGER',v.fid('保存数值')):continue
            a=x['args_list']
            if x['sub_type']==v.fid('保存数值'):
                row,col=a[1:3]
            else:
                if a[1]!=v.lit(100247,20):continue
                row,col=a[2],x['op_arg'][0]
            if col==v.T('进度'):self.assertNotIn(row,[v.I(i) for i in (1,2,3)])
if __name__=='__main__':unittest.main()
