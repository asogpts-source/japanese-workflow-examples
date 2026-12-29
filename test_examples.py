import unittest

from examples import amount_scores, choose_row, citation_check, quantity_gaps


class Checks(unittest.TestCase):
    def test_ocr(self):
        self.assertEqual(amount_scores("1234567890", "1234567898"), (0.9, False))
        self.assertEqual(amount_scores("10", "10"), (1.0, True))
        self.assertEqual(amount_scores("1", "10"), (0.5, False))
        with self.assertRaises(ValueError):
            amount_scores("", "")

    def test_ui(self):
        for rows in ([], ["R1", "R1"], ["R2"]):
            self.assertEqual(choose_row(rows, "R1"), "hold")
        self.assertEqual(choose_row(["R2", "R1"], "R1"), "select")

    def test_rag(self):
        self.assertEqual(citation_check(["a", "b"], "a", "b"), (True, False))
        self.assertEqual(citation_check(["b"], "b", "b"), (True, True))
        self.assertEqual(citation_check(["a"], "b", "b"), (False, False))

    def test_quantity(self):
        self.assertEqual(quantity_gaps([("A", 0)], []), [("A", 0, None)])
        self.assertEqual(quantity_gaps([("A", 10), ("B", 20)], [("B", 18), ("A", 10)]),
                         [("B", 20, 18)])
        with self.assertRaises(ValueError):
            quantity_gaps([], [("B", 1), ("B", 2)])
