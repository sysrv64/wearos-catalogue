"""Independent exhaustive verification of current WFF road resource dispatch."""
import json
import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

FACE = Path(__file__).resolve().parents[1]


class RoadAliasTests(unittest.TestCase):
    def test_every_scheduled_state_has_the_original_resource_and_geometry(self):
        root = ET.parse(FACE / "res/raw/watchface.xml").getroot()
        road = root.find(".//Group[@name='Road']/Condition")
        bounds = json.loads((FACE / "source/road-bounds.json").read_text())
        expressions = {
            el.attrib["name"]: el.text.strip()
            for el in road.findall("./Expressions/Expression")
        }
        selected = {}
        template = None
        for branch in road.findall("Compare"):
            expr = expressions[branch.attrib["expression"]]
            part = branch.find("PartImage")
            image = part.find("Image")
            resource = image.attrib["resource"]
            for clause in expr.split(" || "):
                match = re.fullmatch(r"(.+) == (\d+)", clause)
                self.assertIsNotNone(match)
                stem, state = match.group(1), int(match.group(2))
                if template is None:
                    template = stem
                self.assertEqual(stem, template)
                self.assertNotIn(state, selected)
                canonical = state - 90 if 95 <= state <= 117 else state
                self.assertEqual(resource, f"runway_road_{canonical}")
                self.assertEqual(
                    [int(part.attrib[k]) for k in ("x", "y", "width", "height")],
                    bounds[str(canonical)],
                )
                selected[state] = resource
        self.assertEqual(set(selected), set(range(270)))
        self.assertEqual(len(expressions), 247)
        self.assertEqual(len(set(selected.values())), 247)


if __name__ == "__main__":
    unittest.main()
