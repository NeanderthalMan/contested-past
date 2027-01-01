import html.parser
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import build_site  # noqa: E402
import graph  # noqa: E402


class Page(html.parser.HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.ids, self.links, self.assets = [], [], []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.append(a["id"])
        if tag == "a":
            self.links.append(a["href"])
        for key in ("src", "href"):
            if tag != "a" and key in a:
                self.assets.append(a[key])


class SiteTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = pathlib.Path(cls.tmp.name).resolve()
        cls.names = build_site.build(ROOT / "data", cls.out)
        cls.pages = {n: Page((cls.out / n).read_text()) for n in cls.names}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_internal_links_resolve(self):
        for name, page in self.pages.items():
            self.assertEqual(len(page.ids), len(set(page.ids)), name)
            for link in page.links + page.assets:
                if link.startswith("https://"):
                    continue
                path, _, anchor = link.partition("#")
                target = ((self.out / name).parent / path).resolve()
                self.assertTrue(target.exists(), f"{name}: {link}")
                if anchor:
                    self.assertIn(anchor, self.pages[str(target.relative_to(self.out))].ids, f"{name}: {link}")

    def test_nothing_loads_from_another_site(self):
        for name, page in self.pages.items():
            self.assertFalse([a for a in page.assets if "//" in a], name)

    def test_every_claim_is_printed_on_its_home_page(self):
        g = graph.load(ROOT / "data")
        site = build_site.Site(g)
        for c in g["claims"]:
            self.assertIn(c["id"], self.pages[f"p/{site.home(c)}.html"].ids)

    def test_every_form_link_has_a_template(self):
        for page in self.pages.values():
            for link in page.links:
                if "template=" in link:
                    name = link.split("template=")[1].split("&")[0]
                    self.assertTrue((ROOT / ".github/ISSUE_TEMPLATE" / name).exists(), name)

    def test_data_is_escaped(self):
        g = graph.load(ROOT / "data")
        g["claims"][0]["quote"] = "<script>x</script>"
        site = build_site.Site(g)
        page = site.proposition(site.props[site.home(g["claims"][0])])
        self.assertNotIn("<script>", page)
        self.assertIn("&lt;script&gt;", page)

    def test_a_dispute_known_only_from_a_summary_is_still_shown(self):
        site = build_site.Site(graph.load(ROOT / "data"))
        self.assertIn("C-surovell-2026", site.side("P-monte-verde-early", "disputes"))
        self.assertIn("Surovell et al. 2026", site.side("P-before-clovis", "supports"))

    def test_same_authors_and_year_are_told_apart(self):
        site = build_site.Site(graph.load(ROOT / "data"))
        names = [site.cite(s) for s in site.sources]
        self.assertEqual(len(names), len(set(names)))

    def test_shared_authors_are_found(self):
        site = build_site.Site(graph.load(ROOT / "data"))
        self.assertIn(("bennett-2021", ["Vance T. Holliday"]), site.shared("holliday-2025"))

    def test_a_topic_without_ages_plots_its_claims_by_year(self):
        g = graph.load(ROOT / "data")
        topic = next(t for t in g["topics"] if t.get("scale") == "published")
        page = build_site.Site(g).timeline(topic)
        ids = {p["id"] for p in g["propositions"] if p["topic"] == topic["id"]}
        self.assertEqual(page.count('class="track"'), len(ids))
        track = page.split('<div class="axis">')[0]
        self.assertEqual(track.count('<i class="dot'), sum(c["target"] in ids for c in g["claims"]))


if __name__ == "__main__":
    unittest.main()
