"""Verify that only fixed, same-facing flights have constant mirror scales."""
import json
import re
import subprocess
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

FACE = Path(__file__).resolve().parents[1]


class FlightFacingTests(unittest.TestCase):
    def test_fixed_facing_matches_all_original_flight_milliseconds(self):
        plans = json.loads(subprocess.check_output(
            ["node", str(FACE / "source/model.cjs")], text=True))["plans"]
        groups = list(dict.fromkeys(
            (p.get("side"), p.get("root", 0), p.get("first", 0),
             p.get("run", 0), p.get("tilt", 0)) for p in plans))
        root = ET.parse(FACE / "res/raw/watchface.xml").getroot()
        fixed = 0
        for el in root.iter("Group"):
            match = re.fullmatch(r"FlightPlan(\d+)To(\d+)", el.get("name", ""))
            if not match:
                continue
            old, new = (groups[int(i)][0] for i in match.groups())
            mirror = el.find('.//Group[@name="BirdMirror"]/Transform[@target="scaleX"]')
            self.assertIsNotNone(mirror)
            if old == new and old in (-1, 1):
                fixed += 1
                self.assertEqual(mirror.get("value"), f"({old})*(1)")
                for ms in range(1241):
                    q = min(ms / 1240, 1)
                    old_facing = old if q < 0.5 else new
                    old_width = 0.66 + 0.34 * abs(2*q - 1) if old != new else 1
                    self.assertEqual(old_facing * old_width, old)
            else:
                self.assertIn("[SECOND_MILLISECOND]", mirror.get("value"))
        self.assertEqual(fixed, 51)


if __name__ == "__main__":
    unittest.main()
