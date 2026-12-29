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

        def walk_sec(node, sub, selected, template_ref):
            if node.tag == "PartImage":
                resource = node.find("Image").attrib["resource"]
                geom = [int(node.attrib[k]) for k in ("x", "y", "width", "height")]
                return [(resource, geom)]
            self.assertEqual(node.tag, "Condition")
            exprs = node.findall("./Expressions/Expression")
            self.assertEqual(len(exprs), 1)
            m = re.fullmatch(r"(.+)<(\d+)", exprs[0].text.strip())
            self.assertIsNotNone(m, exprs[0].text)
            stem, cut = m.group(1), int(m.group(2))
            if template_ref[0] is None:
                template_ref[0] = stem
            self.assertEqual(stem, template_ref[0])
            return (cut, walk_sec(node.find("Compare")[0], sub, selected, template_ref),
                    walk_sec(node.find("Default")[0], sub, selected, template_ref))

        def eval_sec(tree, sec):
            while isinstance(tree, tuple):
                cut, lo, hi = tree
                tree = lo if sec < cut else hi
            return tree[0]

        sub_trees = {}
        exprs = {e.attrib["name"]: e.text.strip() for e in road.findall("./Expressions/Expression")}
        self.assertEqual(len(exprs), 2)
        template_ref = [None]
        selected = {}
        for br in road.findall("Compare"):
            ex = exprs[br.attrib["expression"]]
            sub = 0 if "<1000" in ex and ">=" not in ex else 1
            sub_trees[sub] = walk_sec(br[0], sub, selected, template_ref)
        sub_trees[2] = walk_sec(road.find("Default")[0], 2, selected, template_ref)
        self.assertEqual(set(sub_trees), {0, 1, 2})

        for sec in range(90):
            for sub in range(3):
                state = sec * 3 + sub
                resource, geom = eval_sec(sub_trees[sub], sec)
                canonical = state - 90 if 95 <= state <= 117 else state
                self.assertEqual(resource, f"runway_road_{canonical}")
                self.assertEqual(geom, bounds[str(canonical)])
                selected[state] = resource

        self.assertEqual(set(selected), set(range(270)))
        self.assertEqual(len(set(selected.values())), 247)


if __name__ == "__main__":
    unittest.main()
