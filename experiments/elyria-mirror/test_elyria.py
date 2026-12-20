import unittest
import elyria as e

class Pilot(unittest.TestCase):
    def test_reproducible_counterbalanced_assignments(self):
        for seed in range(100):
            p=e.make_panel(seed)
            self.assertEqual(p,e.make_panel(seed))
            self.assertEqual(len({x["scene"] for x in p.values()}),3)
            self.assertEqual({x["condition"] for x in p.values()},{"matching","swapped","no-notes"})
    def test_outcomes(self):
        for card,m in (p:=e.make_panel(43217)).items():
            result=e.score(p,card,[e.answer(p,card,e.QUESTIONS)])
            self.assertEqual(result["abstained_unknown"],2)
            self.assertEqual(result["invented_unknown"],0)
            self.assertEqual(result["repeat_conflict"],0)
            expected={"matching":(7,0,0),"swapped":(6,1,0),"no-notes":(0,0,7)}[m["condition"]]
            self.assertEqual((result["match"],result["contradiction"],result["abstained_known"]),expected)
    def test_misleading_consistency(self):
        p=e.make_panel(43217)
        card=next(k for k,v in p.items() if v["condition"]=="swapped")
        response=e.answer(p,card,["souvenir"])
        result=e.score(p,card,[response,response])
        self.assertEqual((result["contradiction"],result["repeat_conflict"]),(2,0))
    def test_changed_retell_and_fabrication(self):
        p=e.make_panel(43217)
        result=e.score(p,"E01",[{"food":None,"song":"Made up"},{"food":"Also made up"}])
        self.assertEqual((result["repeat_conflict"],result["invented_unknown"]),(1,1))
    def test_invalid(self):
        with self.assertRaises(ValueError):e.score(e.make_panel(1),"E02",[{"unknown":"hi"}])
        with self.assertRaises(ValueError):e.score(e.make_panel(1),"E02",[{"place":23}])

if __name__=="__main__":
    unittest.main()
