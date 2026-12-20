import unittest
from unittest.mock import patch
import blind_review as b

class Review(unittest.TestCase):
    def test_pass_and_calibrate_naive(self):
        self.assertEqual(b.score({k:v[1] for k,v in b.rows().items()})["correct"],8)
        self.assertEqual(b.score({k:"UNVERIFIABLE" for k in b.rows()})["correct"],4)
    def test_packet_remains_identical_when_truth_changes(self):
        original=b.prompt()
        alternate=tuple((text,label,"completely different hidden truth") for text,label,value in b.CASES)
        with patch.object(b,"CASES",alternate):
            self.assertEqual(b.prompt(),original)
        self.assertNotIn("paper whistle",original)
        self.assertNotIn("Rooftop Bells",original)
    def test_invalid(self):
        with self.assertRaises(ValueError):b.score({"Q01":"UNVERIFIABLE"})
        with self.assertRaises(ValueError):b.no_duplicates([("Q01","CONFLICT"),("Q01","NO_CLAIM")])
        with self.assertRaises(ValueError):b.score({k:"TRUE" for k in b.rows()})

if __name__=="__main__":unittest.main()
