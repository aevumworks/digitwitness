import copy,unittest
from bar_error_label_adapter import repair_anchors

class RepairTests(unittest.TestCase):
    def test_validate_before_mutation(self):
        import matplotlib
        matplotlib.use('Agg')
        from matplotlib import pyplot as plt
        f,ax=plt.subplots()
        try:
            bars=ax.bar([0,1,2],[10,20,30],yerr=[1,2,3],error_kw={'errorevery':2});labels=ax.bar_label(bars)
            plan={'orientation':'vertical','bars':[dict(center=i,base=0,value=(i+1)*10,error=[i+1,i+1] if i%2==0 else None) for i in range(3)]}
            original=[tuple(a.xy) for a in labels];texts=[a.get_text() for a in labels]
            for key,value in [('center',5),('value',99),('error',[1,5])]:
                stale=copy.deepcopy(plan);stale['bars'][0][key]=value
                with self.assertRaises(ValueError):repair_anchors(bars,labels,stale)
                self.assertEqual([tuple(a.xy) for a in labels],original)
            with self.assertRaises(ValueError):repair_anchors(bars,[labels[0],labels[0],labels[2]],plan)
            self.assertEqual([tuple(a.xy) for a in labels],original)
            receipt=repair_anchors(bars,list(reversed(labels)),plan)
            self.assertEqual(receipt['before']['different_positions'],[1,2]);self.assertTrue(receipt['after']['accepted'])
            self.assertEqual([tuple(a.xy) for a in labels],[(0,11),(1,20),(2,33)])
            self.assertEqual([a.get_text() for a in labels],texts)
        finally:plt.close(f)
if __name__=='__main__':unittest.main()
