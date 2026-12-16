import unittest
import cv2
from fast import BN, NAMES, Detector, describe, benchmark

class FastTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.net = Detector()
        cls.frame = cv2.imread("sample.png")
        cls.objects = cls.net.detect(cls.frame)

    def test_labels(self):
        self.assertEqual(len(BN),80)
        self.assertEqual(len(NAMES),80)
        self.assertEqual(BN[NAMES.index("remote")],"রিমোট")

    def test_sample(self):
        self.assertEqual({x["position"] for x in self.objects if x["label"]=="cat"},{"বামে","ডানে"})
        self.assertEqual(describe(self.objects,"cat"),describe(self.objects,"বিড়াল"))
        self.assertIn("পারিনি",describe(self.objects,"dog"))

    def test_no_frame_history(self):
        self.assertEqual(self.net.detect(self.frame*0),[])
        self.assertEqual(self.objects,self.net.detect(self.frame))

    def test_portrait(self):
        frame = cv2.rotate(self.frame,cv2.ROTATE_90_CLOCKWISE)
        for d in self.net.detect(frame):
            x,y,r,b = d["xyxy"]
            self.assertTrue(0<=x<r<=480 and 0<=y<b<=640)

    def test_release(self):
        from fast import camera
        from unittest.mock import patch
        with patch("fast.cv2.VideoCapture") as cap:
            cap.return_value.read.side_effect = [(True,self.frame),KeyboardInterrupt()]
            camera(self.net,0,"cat")
            cap.return_value.release.assert_called_once()
