import unittest
from readiness import evaluate_readiness

class TestReadinessEngine(unittest.TestCase):
    def test_approved(self):
        score, approved, msg, details = evaluate_readiness([True, True, True, True], False)
        self.assertTrue(approved)
        self.assertEqual(score, 100.0)

    def test_rejected_score(self):
        score, approved, msg, details = evaluate_readiness([True, False, False, False], False)
        self.assertFalse(approved)
        self.assertEqual(score, 25.0)

    def test_rejected_revenge(self):
        score, approved, msg, details = evaluate_readiness([True, True, True, True], True)
        self.assertFalse(approved)
        self.assertIn("Revenge", msg)

if __name__ == '__main__':
    unittest.main()
