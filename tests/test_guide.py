import unittest
from copy import deepcopy
from xml.etree import ElementTree as ET
import re
import guide
import tournament as rules


class GuideTests(unittest.TestCase):
    def setUp(self):
        self.s = rules.new_state()
        for i in range(13):
            rules.save_team(
                self.s, f"Team {i+1}", [f"Private {i}-{j}" for j in range(4)]
            )

    def test_guide_readonly_and_private(self):
        before = deepcopy(self.s)
        html = guide.render(self.s)
        self.assertEqual(self.s, before)
        self.assertNotIn("Private", html)
        self.assertIn("6</strong><span>League matches / team", html)
        for text in (
            "10–10",
            "14–14",
            "20–20",
            "15–14",
            "10 minutes",
            "seed 1 vs 4",
            "score entry is optional",
        ):
            self.assertIn(text, html)

    def test_configurable_target(self):
        rules.generate_fixtures(self.s, 4)
        self.assertIn("4</strong><span>League matches / team", guide.render(self.s))

    def test_svg_diagrams_well_formed(self):
        diagrams = re.findall(r"<svg\b.*?</svg>", guide.render(self.s), re.S)
        self.assertEqual(len(diagrams), 6)
        for svg in diagrams:
            node = ET.fromstring(svg)
            self.assertTrue(node.attrib.get("aria-label"))

    def test_empty_roster(self):
        self.assertIn("Registered teams", guide.render(rules.new_state()))


if __name__ == "__main__":
    unittest.main()
