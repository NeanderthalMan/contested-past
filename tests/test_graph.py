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

    def test_summary_claims_are_listed_but_not_counted(self):
        self.assertEqual([c["id"] for c in graph.pending(self.g)], ["c5"])
        self.assertEqual(graph.pending(self.g, 1985), [])
        self.assertEqual(graph.lines(self.g, "P-site", "supports"), {})

    def test_site_support_counts_for_the_general_case_but_doubt_does_not(self):
        self.g["claims"] = [c for c in self.g["claims"] if c["id"] in ("c5", "c6")]
        self.g["claims"][0]["using"] = ["E-tool"]
        self.assertEqual(graph.lines(self.g, "P", "supports"), {"site-a": ["E-tool"]})
        self.assertEqual(graph.lines(self.g, "P", "disputes"), {})
        self.assertEqual(graph.lines(self.g, "P-site", "disputes"), {"site-c": ["E-c"]})

    def test_challenge_to_evidence_shows_on_the_general_case(self):
        self.g["evidence"][3]["bears_on"] = ["P-site"]
        self.assertEqual([c["id"] for c in graph.challenges(self.g, "P")], ["c4"])
        self.assertEqual(graph.challenges(self.g, "P", 1999), [])

    def test_summary_claim_must_say_what_is_missing(self):
        self.g["claims"][4]["evidence_needed"] = ""
        self.assertEqual(len(graph.check(self.g)), 1)

    def test_check_catches_bad_rows(self):
        for field, bad in (("source", "nope"), ("target", "nope"), ("stance", "maybe"),
                           ("quote", ""), ("locator", ""), ("basis", "rumour"), ("using", ["nope"])):
            g = copy.deepcopy(self.g)
            g["claims"][0][field] = bad
            self.assertEqual(len(graph.check(g)), 1, field)


if __name__ == "__main__":
    unittest.main()
