import csv
import io
import math
from pathlib import Path
import unittest
from analyzer import analyze, load_export, estimate, Observation, FIELDS


class AnalyzerTests(unittest.TestCase):
    def test_rejects_unclosed_final_quote(self):
        data = ",".join(FIELDS) + '\ngraded,sample,1,"25'
        with self.assertRaises(csv.Error):
            load_export(io.StringIO(data))

    def test_fixture_detects_rightward_shift(self):
        with Path("examples/competitive.csv").open() as stream:
            result = analyze(stream)
        self.assertEqual(result["model"], "competitive")
        self.assertAlmostEqual(result["second_to_first_ec50_ratio"], 3.8, delta=0.12)
        self.assertTrue(result["training_only"])

    def test_sparse_and_unbracketed(self):
        row = estimate("test", [Observation(1, 2), Observation(100, 3)])
        self.assertIsNone(row.ec50_virtual_nm)
        row = estimate("test", [Observation(x,y) for x,y in zip([.1,1,3,10,30,100,1000],[0,55,45,65,85,98,100])])
        self.assertIsNone(row.ec50_virtual_nm)
        self.assertIn("uniquely", row.reason)

    def test_bad_data_and_empty_file(self):
        head = ",".join(FIELDS) + "\n"
        for suffix in ["", "graded,A,nan,20", "graded,A,10,inf", "graded,A,10,20,extra"]:
            with self.assertRaises(ValueError):
                load_export(io.StringIO(head + suffix))

    def test_exact_midpoint_is_not_double_counted(self):
        row = estimate("test", [Observation(x,y) for x,y in zip([.1,1,3,10,30,100,1000],[0,10,25,50,75,90,100])])
        self.assertTrue(math.isclose(row.ec50_virtual_nm,10))


    def test_mixed_models_are_rejected(self):
        head = ",".join(FIELDS) + "\n"
        with self.assertRaisesRegex(ValueError, "do not mix different models"):
            load_export(io.StringIO(head + "graded,A,1,10\ncompetitive,B,10,20\n"))

    def test_missing_estimates_do_not_become_zero_ratios(self):
        head = ",".join(FIELDS) + "\n"
        result = analyze(io.StringIO(head + "graded,A,1,10\ngraded,B,10,20\n"))
        self.assertIsNone(result["second_to_first_ec50_ratio"])
        self.assertEqual([row["condition"] for row in result["conditions"]], ["A", "B"])
        self.assertTrue(all(row["ec50_virtual_nm"] is None for row in result["conditions"]))


if __name__ == "__main__":
    unittest.main()
