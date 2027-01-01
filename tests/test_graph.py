import copy
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import graph  # noqa: E402


class GraphTest(unittest.TestCase):
    def setUp(self):
        self.g = graph.load(ROOT / "tests" / "fixture")

    def test_data_files_are_valid(self):
        self.assertEqual(graph.check(self.g), [])
        self.assertEqual(graph.check(graph.load(ROOT / "data")), [])

    def test_same_lineage_counts_once(self):
        self.assertEqual(graph.lines(self.g, "P", "supports"),
                         {"site-a": ["E-date", "E-tool"], "site-b": ["E-b"]})

    def test_as_of_hides_later_claims(self):
        self.assertEqual(list(graph.lines(self.g, "P", "supports", 1985)), ["site-a"])
        self.assertEqual(graph.lines(self.g, "P", "disputes", 1999), {})
        self.assertEqual(graph.disputes(self.g, "E-b", 1999), [])
        self.assertEqual(len(graph.disputes(self.g, "E-b")), 1)

    def test_removal_takes_dependents_with_it(self):
        self.assertEqual(graph.fallen(self.g, "E-layer"), {"E-layer", "E-date", "E-b"})

    def test_fragile_reports_both_sides(self):
        rows = {r[0]: r[1:] for r in graph.fragile(self.g, "P")}
        self.assertEqual(rows, {"E-layer": (1, 1), "E-date": (2, 1), "E-tool": (2, 1),
                                "E-b": (1, 1), "E-c": (2, 0)})

    def test_check_catches_bad_rows(self):
        for field, bad in (("source", "nope"), ("target", "nope"), ("stance", "maybe"),
                           ("quote", ""), ("locator", ""), ("using", ["nope"])):
            g = copy.deepcopy(self.g)
            g["claims"][0][field] = bad
            self.assertEqual(len(graph.check(g)), 1, field)


if __name__ == "__main__":
    unittest.main()
