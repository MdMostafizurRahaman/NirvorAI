import unittest
from evaluate import evaluate, split, metrics
from ask import answer

def sample(z):
    return dict(ms=5,tokens=64,mass=.9,z=z)

def data():
    return [dict(id=i,group=s,label=1,split=s,low=sample(-.1 if i%2 else 4),high=sample(2))
            for i,s in enumerate(["cal","dev","test"]*4)]

class Tests(unittest.TestCase):
    def test_replay(self):
        res = evaluate(data(),.5)
        for name in ("confidence","gain"):
            self.assertEqual(res[name]["accuracy"],1)
            self.assertEqual(res[name]["mean_ms"],7.5)
            self.assertEqual(res[name]["mean_tokens"],96)
            self.assertEqual(res[name]["fixes"],2)
    def test_budget(self):
        self.assertEqual(evaluate(data(),0)["confidence"]["high_fraction"],0)
    def test_leakage(self):
        rows = data()
        rows[0]["group"]="test"
        self.assertRaises(ValueError,split,rows)
    def test_test_labels_unused(self):
        rows = data()
        pol = evaluate(rows,.5)["gain"]["policy"]
        for r in rows:
            if r["split"]=="test":
                r["label"]=0
        self.assertEqual(evaluate(rows,.5)["gain"]["policy"],pol)
    def test_live(self):
        class Model:
            def score(self, im, q, mode):
                return sample(.1 if mode=="low" else 5)
        p = dict(rule="confidence",temp=dict(low=1,high=1),cut=.8)
        self.assertEqual(answer(Model(),None,"?",p,.8)["answer"],"হ্যাঁ")
        self.assertFalse(answer(Model(),None,"?",p,.8,False)["refined"])
        self.assertIn("নিশ্চিত",answer(Model(),None,"?",p,.8,False)["answer"])
    def test_wrong_confident(self):
        r = data()[0]
        r["label"]=0
        self.assertGreater(metrics([r],["low"],{})["ece"],.95)
