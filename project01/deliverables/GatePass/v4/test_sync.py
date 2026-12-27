"""Offline regression tests. No Y3 or network access."""
import unittest,copy,json
import sync
class SyncTest(unittest.TestCase):
    def setUp(self):
        self.rows=copy.deepcopy(list(sync.REFERENCE.values()))
        self.managed={o['name']:o for o in sync.META['placements']}
        self.original=sync.footprint(self.rows,True)
        self.masks={k:32 if k in self.original else 0 for k in sync.CELLS}
        self.before=({},self.managed,self.masks)
    def test_missing_trees(self):
        with self.assertRaises(RuntimeError):sync.verify_trunks(self.rows,self.original)
        _,changes,remove,add=sync.diff(self.before,self.rows)
        self.assertEqual((changes,remove,len(add)),([],[],8))
        self.assertEqual(len(sync.footprint(self.rows)),888)
    def test_non_ground_bit(self):
        self.masks[545,149]=4
        _,_,_,add=sync.diff(self.before,self.rows)
        self.assertIn((545,149),add)
        self.assertEqual(self.masks[545,149],4)
    def test_unexpected_ground(self):
        self.masks[560,125]=32
        with self.assertRaises(RuntimeError):sync.diff(self.before,self.rows)
    def test_changes(self):
        self.masks.update({k:32 for k in sync.footprint(self.rows)})
        sample=json.loads((sync.P/'example.json').read_bytes())['layout']
        _,changed,clear,add=sync.diff(self.before,sample)
        self.assertEqual((changed,len(clear),len(add)),(['G3_Pine','G3_Pine.002'],8,8))
    def test_bad_input(self):
        for index,key,value in [(2,'xyz',[0,0,0]),(5,'xyz',[0,-10,0]),(5,'xyz',[11,-5,0]),(5,'xyz',[11,8,0]),(6,'scale',0),(6,'scale',float('nan')),(6,'name','G3_Pine')]:
            with self.subTest(index=index,key=key,value=value):
                rows=copy.deepcopy(self.rows)
                rows[index][key]=value
                with self.assertRaises(RuntimeError):sync.diff(self.before,rows)
if __name__=='__main__':unittest.main()
