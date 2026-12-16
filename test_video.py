import math
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock
import cv2
import numpy as np
from video_qa import select_indices,sample,mc_prompt
from video_benchmark import mode_input,load_rows
from video_report import choose_cut,grouped_ci
from detector_audit import iou,match
from live_video import History,verdict,stream

class Sampling(unittest.TestCase):
    def test_all_lengths(self):
        for count in range(1,1001):
            for n in [1,2,4,8]:
                if count>=n:
                    x=select_indices(count,n)
                    self.assertEqual(len(x),n)
                    self.assertEqual(x,sorted(set(x)))
                    self.assertEqual(x[-1],count-1)
                    if n>1:
                        self.assertEqual(x[0],0)
                else:
                    self.assertRaises(ValueError,select_indices,count,n)

    def test_empty(self):
        self.assertRaises(ValueError,select_indices,1,0)
        self.assertRaises(ValueError,select_indices,0,1)

    def test_modes(self):
        x=np.arange(4)
        for name in ("one","two","four","reverse_options"):
            frames,idx,_=mode_input((x,[0,10,20,30],25),name)
            self.assertEqual([int(k)*10 for k in frames],idx)

    def test_invalid_path(self):
        self.assertRaises(FileNotFoundError,sample,"not-present.avi",4)

    def test_prefix(self):
        with TemporaryDirectory() as d:
            f=str(Path(d)/"fixture.avi")
            w=cv2.VideoWriter(f,cv2.VideoWriter_fourcc(*"MJPG"),10,(64,64))
            for i in range(20):
                w.write(np.full((64,64,3),i*10,np.uint8))
            w.release()
            frames,idx,fps=sample(f,4,.95)
            self.assertEqual(idx,[0,3,6,9])
            self.assertLessEqual(int(frames.max()),91)
            self.assertEqual(fps,10)
            for t in [-1,math.nan,math.inf,.05]:
                self.assertRaises(ValueError,sample,f,4,t)

    def test_options(self):
        prompt,chars=mc_prompt("Question?",["yes","no"])
        self.assertIn("B. no",prompt)
        self.assertEqual(chars,"AB")
        for choices in [[],["x"],["x","x"],["","x"],["<image>","x"],list("abcdefghijk")]:
            self.assertRaises(ValueError,mc_prompt,"Q",choices)

    @unittest.skipUnless(Path("data/ucf.json").exists(),"UCF subset not installed")
    def test_split(self):
        rows=load_rows()
        self.assertEqual(len(rows),105)
        self.assertEqual(sum(x["split"]=="test" for x in rows),75)

class ReportTests(unittest.TestCase):
    def test_iou(self):
        box=[0,0,100,100]
        self.assertEqual(iou(box,box),1)
        self.assertEqual(iou(box,[0,0,50,100]),.5)
        self.assertEqual(iou(box,[100,100,200,200]),0)

    def test_duplicate_detections(self):
        box=[0,0,50,50]
        hit=dict(label="cat",xyxy=box,score=.9)
        a,b,c=match([("cat",box),("dog",box)],[hit,hit])
        self.assertEqual((a["cat"],b["cat"],c["dog"]),(1,1,1))

    def test_cut(self):
        rows=[dict(label="x",one=dict(score=s,prediction=p),four=dict(prediction="x"))
              for s,p in [(.15,"y"),(.25,"x"),(.55,"x")]]
        cut=choose_cut(rows)
        self.assertTrue(.15<cut<=.25)

    def test_group_ci(self):
        rows=[{"group":0},{"group":0},{"group":1}]
        self.assertEqual(grouped_ci(rows,[1,1,1]),[1.,1.])
        self.assertEqual(grouped_ci(rows,[0,0,1]),[0.,1.])

class LiveTests(unittest.TestCase):
    def setUp(self):
        self.img=np.zeros((24,32,3),np.uint8)
        self.history=History()
        self.response=dict(score=.9,option_mass=.8,prediction="yes")

    def test_bounded(self):
        for i in range(1000):
            self.history.push(self.img,i/4)
        self.assertEqual(len(self.history.frames),12)
        gen,end,x,idx=self.history.snapshot()
        self.assertEqual(x.shape,(4,288,384,3))
        self.assertEqual(end,999/4)
        self.assertEqual(idx[-1],2750)

    def test_cut(self):
        for i in range(5):
            self.history.push(self.img,i/4)
        self.history.push(255-self.img,1.5)
        self.assertEqual(self.history.generation,1)
        self.assertIsNone(self.history.snapshot())

    def test_gap(self):
        self.history.push(self.img,0)
        self.history.push(self.img,1)
        self.assertEqual(self.history.generation,1)
        self.assertRaises(ValueError,self.history.push,self.img,0)

    def test_deadline(self):
        self.assertEqual(verdict(self.response,100,99,False),"late")
        self.assertEqual(verdict(self.response,99,99,False),"candidate")
        self.assertEqual(verdict(self.response,5,99,True),"scene_changed")

    def test_uncertain(self):
        for k in ["option_mass","score"]:
            self.assertEqual(verdict({**self.response,k:.1},1,100,False),"uncertain")

    def test_no_camera_frames(self):
        cap=Mock()
        cap.read.return_value=(False,None)
        self.assertRaises(ValueError,stream,cap,None,None,"?",["yes","no"],100)

    def test_async_replay(self):
        cap=Mock()
        cap.read.side_effect=[(True,self.img)]*5+[(False,None)]
        model=Mock()
        model.score.return_value=self.response
        det=Mock()
        det.detect.return_value=[]
        stats=stream(cap,model,det,"?",["yes","no"],1000,4,True)
        self.assertEqual(stats["frames"],5)
        self.assertGreaterEqual(stats["submitted"],1)
        self.assertEqual(stats["submitted"],stats["candidate"])
        self.assertEqual(det.detect.call_count,5)

class ExtraTests(unittest.TestCase):
    def test_compare_two_orders(self):
        from try_video import compare
        a={"prediction":"yes","score":.95,"option_mass":.99}
        self.assertIn("নিশ্চিত নই",compare(a,{**a,"prediction":"no"}))
        self.assertIn("নিশ্চিত নই",compare(a,{**a,"option_mass":.01}))
        self.assertIn("সম্ভাব্য",compare(a,a))

    def test_counterbalanced_scores(self):
        from video_reliability import stability,reliability
        from video_benchmark import OPTIONS
        item=dict(prediction=OPTIONS[0],score=1.,option_mass=.95,probabilities=[1.]+[0.]*9)
        rows=[dict(label=OPTIONS[0],four=item,reverse_options={**item,"probabilities":item["probabilities"][::-1]})]
        self.assertEqual(reliability(rows,"reverse_options")["multiclass_brier"],0)
        self.assertEqual(stability(rows)["0.8"]["correct"],1)
        rows[0]["reverse_options"]["prediction"]=OPTIONS[1]
        self.assertIsNone(stability(rows)["0.8"]["selective_accuracy"])

    def test_missing_trace(self):
        from video_report import safe_read
        if not Path("data/ucf.json").exists():
            self.skipTest("UCF subset not installed")
        with TemporaryDirectory() as d:
            p=Path(d)/"incomplete.jsonl"
            p.write_text("")
            self.assertRaises(ValueError,safe_read,p)

class MatchingTests(unittest.TestCase):
    def test_direction(self):
        from mobile_match import Matcher
        m=Matcher.__new__(Matcher)
        m.labels=["cat","dog"]
        m.text=np.eye(2)
        self.assertEqual(m.rank([np.array([0.,1.])])["prediction"],"dog")
        m.text=m.text[::-1]
        m.labels.reverse()
        self.assertEqual(m.rank([np.array([0.,1.])])["prediction"],"dog")

    def test_image(self):
        from mobile_match import prepare_rgb
        for h,w in [(10,20),(512,280),(99,99)]:
            a=prepare_rgb(np.full((h,w,3),255,np.uint8))
            self.assertEqual(a.shape,(1,3,256,256))
            self.assertTrue(np.allclose(a,1.))
        self.assertRaises(ValueError,prepare_rgb,np.zeros((20,20,3)))

    def test_blank_vector(self):
        from mobile_match import unit
        for v in [np.zeros(7),np.array([0,math.nan])]:
            self.assertRaises(ValueError,unit,v)

    def test_no_test_fit(self):
        from mobile_benchmark import choose
        from video_center import fit
        for fn in (fit,choose):
            self.assertRaises(ValueError,fn,[dict(split="test")])
            self.assertRaises(ValueError,fn,[])

    def test_reuse(self):
        from mobile_match import Matcher
        m=Matcher.__new__(Matcher)
        m.labels=["a","b"]
        m.text=np.eye(2)
        m.encode=Mock(side_effect=lambda x:x)
        frames=[np.array([0.,1.])]*3+[np.array([1.,.99])]
        out=m.adaptive(frames,.02)
        self.assertTrue(out["retry"])
        self.assertEqual(out["prediction"],"b")
        self.assertEqual(m.encode.call_count,4)
        m.encode.reset_mock()
        self.assertFalse(m.adaptive(frames,0)["retry"])
        self.assertEqual(m.encode.call_count,1)

    def test_known_gain(self):
        from mobile_benchmark import choose
        rows=[dict(split="val",label="z",one=dict(margin=.01,prediction="a"),four=dict(prediction="z")),
              dict(split="val",label="a",one=dict(margin=.04,prediction="a"),four=dict(prediction="z"))]
        self.assertLessEqual(choose(rows),.04)
        self.assertGreater(choose(rows),.01)

class RollingTests(unittest.TestCase):
    def test_reuse_and_reset(self):
        from rolling import Rolling
        net=Mock()
        net.rank.return_value=dict(prediction="a",cosine=.1,margin=.01)
        h=Rolling(net)
        x=np.zeros((48,64,3),np.uint8)
        for i in range(20):
            r=h.step(x,i*.25)
            self.assertEqual(r["n"],min(i+1,4))
        self.assertEqual(net.encode.call_count,20)
        self.assertEqual(h.step(255-x,5.)["n"],1)
        self.assertEqual(h.step(255-x,6.)["n"],1)
        self.assertRaises(ValueError,h.step,x,6.)

    def test_causal_file(self):
        from rolling import replay
        net=Mock()
        net.rank.return_value=dict(prediction="a",cosine=.1,margin=.01)
        with TemporaryDirectory() as d:
            f=str(Path(d)/"fixture.avi")
            w=cv2.VideoWriter(f,cv2.VideoWriter_fourcc(*"MJPG"),20,(64,64))
            for i in range(40):
                w.write(np.full((64,64,3),i,np.uint8))
            w.release()
            out=replay(net,f)
            self.assertEqual([x["at"] for x in out],[i/4 for i in range(8)])
            self.assertEqual([x["n"] for x in out],[1,2,3,4,4,4,4,4])

    def test_bad_input(self):
        from rolling import replay
        self.assertRaises(ValueError,replay,None,-1)
        self.assertRaises(FileNotFoundError,replay,None,"not-present.avi")
