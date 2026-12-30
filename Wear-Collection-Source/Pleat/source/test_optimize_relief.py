#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Structural regression proof for native Pleat transform sharing."""
import copy
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

from generate import pleat_xml, user_configs, complication_xml, add, node, BLACK
from optimize_relief import optimize
from native_palette import apply
from share_depth import share


class ReliefTest(unittest.TestCase):
    def test_every_fill_edge_layer_keeps_asset_order_and_placement(self):
        original = ET.Element("WatchFace")
        pleat_xml(ET.SubElement(original, "Scene"))
        optimized = copy.deepcopy(original)
        optimize(optimized)
        old_active = original.find(".//Group[@name='active_pleat']")
        new_active = optimized.find(".//Group[@name='active_pleat']")
        self.assertEqual(
            ET.tostring(original.find(".//Group[@name='ambient_pleat']")),
            ET.tostring(optimized.find(".//Group[@name='ambient_pleat']")),
        )
        old_rows = [row for row in old_active.iter("Group") if row.get("name", "").startswith("numeral_")]
        new_rows = [row for row in new_active.iter("Group") if row.get("name", "").startswith("numeral_")]
        self.assertEqual(len(old_rows), 84)
        self.assertEqual(len(new_rows), 84)
        for old, new in zip(old_rows, new_rows):
            self.assertEqual(old.attrib, new.attrib)
            self.assertEqual(len(old), 33)
            self.assertEqual(len(new), 17)
            for i, group in enumerate(list(new)[:-1]):
                self.assertEqual(group.tag, "Group")
                self.assertEqual(group.get("name"), f"relief_{i:02d}")
                for axis in ("x", "y", "width", "height"):
                    self.assertEqual(group.get(axis), old[2 * i].get(axis))
                for before, after in zip(list(old)[2 * i:2 * i + 2], group.findall("PartImage")):
                    self.assertEqual(after.get("x"), "0")
                    self.assertEqual(after.get("y"), "0")
                    self.assertEqual(before.find("Image").attrib, after.find("Image").attrib)
                    self.assertEqual(before.get("tintColor"), after.get("tintColor"))
                    for axis in ("x", "y"):
                        self.assertIsNone(after.find(f"Transform[@target='{axis}']"))
                        transform = group.find(f"Transform[@target='{axis}']")
                        actual = transform.get("value") if transform is not None else group.get(axis)
                        self.assertEqual(before.find(f"Transform[@target='{axis}']").get("value"), actual)
            self.assertEqual(ET.tostring(old[-1]), ET.tostring(new[-1]))
        self.assertLess(len(list(optimized.iter("Transform"))), len(list(original.iter("Transform"))))

    def test_published_depths_and_full_source_reproduction(self):
        source = Path(__file__).resolve().parents[1] / "res/raw/watchface.xml"
        actual = ET.parse(source).getroot()
        expected = node("WatchFace", width=480, height=480, clipShape="CIRCLE")
        add(expected, "Metadata", key="CLOCK_TYPE", value="DIGITAL")
        add(expected, "Metadata", key="PREVIEW_TIME", value="17:36:29")
        user_configs(expected, "Pleat")
        scene = add(expected, "Scene", backgroundColor=BLACK)
        pleat_xml(scene)
        complication_xml(scene, "Pleat")
        optimize(expected)
        apply(expected)
        share(expected)
        def semantic_tree(root):
            return [
                (el.tag, el.attrib, (el.text or "").strip())
                for el in root.iter()
            ]
        self.assertEqual(semantic_tree(actual), semantic_tree(expected))
        depths = [
            g for g in actual.iter("Group")
            if g.get("name", "").startswith("relief_depth_")
        ]
        self.assertEqual(len(depths), 68)
        self.assertEqual(len(list(actual.iter("Transform"))), 314)
        native = [
            t for t in actual.iter("Transform")
            if "[CONFIGURATION.accent_palette." in t.get("value", "")
        ]
        self.assertEqual(len(native), 70)


if __name__ == "__main__":
    unittest.main()
